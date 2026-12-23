"""Android decompilation and project preparation workflow."""

from __future__ import annotations
from pathlib import Path
import time
from rich.console import Console

from ..core.models import ScanReport
from ..toolchain.assetripper import AssetRipperManager
from .injector import inject_android_assets

console = Console()


class DecompilationError(Exception):
    pass


def decompile_game(
    report: ScanReport,
    output_project_path: Path,
    ripper_mgr: AssetRipperManager | None = None,
    is_android: bool = False,
    force_decompile: bool = False,
) -> Path:
    """Decompile a Mono Unity game into a full Unity Editor project directory."""
    if not report.data_dir or not report.data_dir.exists():
        raise FileNotFoundError(f"Data directory not found: {report.data_dir}")

    ripper = ripper_mgr or AssetRipperManager()
    output_project_path = output_project_path.resolve()
    output_project_path.mkdir(parents=True, exist_ok=True)

    existing_project = None
    if not force_decompile:
        # Check if an already decompiled project exists in output_project_path or nested ExportedProject
        candidates = [
            output_project_path,
            output_project_path / "ExportedProject",
            output_project_path / "ExportedProject" / "ExportedProject",
        ]
        for cand in candidates:
            if (cand / "ProjectSettings" / "ProjectVersion.txt").is_file() and (cand / "Assets").is_dir():
                existing_project = cand
                break

    if existing_project:
        console.print(f"[bold green]Reusing existing decompiled Unity project at: {existing_project}[/bold green]")
        console.print("[dim]Skipping AssetRipper extraction (pass --force-decompile to re-extract from scratch).[/dim]")
        output_project_path = existing_project
    else:
        console.print(f"[bold cyan]Decompiling game assets from {report.data_dir.name}...[/bold cyan]")
        success = ripper.decompile(report.data_dir, output_project_path)

        # In synthetic test environments or when AssetRipper output nests files:
        # Check if Assets/ folder exists
        assets_dir = output_project_path / "Assets"
        if not assets_dir.is_dir():
            # Check if AssetRipper created a nested subfolder (e.g. ExportedProject/Assets)
            for nested in output_project_path.rglob("Assets"):
                if nested.is_dir():
                    assets_dir = nested
                    output_project_path = nested.parent
                    break

        if not assets_dir.is_dir():
            if not success:
                detail = ""
                if getattr(ripper, "last_error_summary", ""):
                    detail += f" Details: {ripper.last_error_summary}"
                if getattr(ripper, "last_log_path", None):
                    detail += f" (log: {ripper.last_log_path})"
                if getattr(ripper, "backend_mode", "") == "web_api":
                    detail += " Tip: for very old Unity 5.x-2018 games, retry with --legacy-ripper."
                raise DecompilationError(f"AssetRipper failed to extract Unity project.{detail}")
            # Create Assets directory if empty extraction
            assets_dir.mkdir(parents=True, exist_ok=True)

        console.print("[green]Assets decompiled successfully.[/green]")

    # Patch missing assemblies and dependencies
    from .project_patcher import patch_decompiled_project
    assets_dir = output_project_path / "Assets"
    asset_count = sum(1 for path in assets_dir.rglob("*") if path.is_file())
    console.print(
        f"[cyan]Preparing extracted Unity project ({asset_count:,} files): "
        "analyzing assemblies, packages, scenes, and shaders...[/cyan]"
    )
    patch_started = time.monotonic()
    with console.status(f"[cyan]Patching {asset_count:,} project files (assemblies, packages, scenes, shaders)...[/cyan]"):
        patches = patch_decompiled_project(output_project_path, report.data_dir)
    console.print(
        f"[green]Project preparation finished in "
        f"{time.monotonic() - patch_started:.1f}s.[/green]"
    )
    for p in patches:
        console.print(f"  [dim]• {p}[/dim]")

    # Inject runtime and build scripts
    if is_android:
        console.print("[cyan]Injecting mobile touch overlay and build scripts...[/cyan]")
    else:
        console.print("[cyan]Injecting native build scripts...[/cyan]")
    injected = inject_android_assets(output_project_path, is_android=is_android)
    for item in injected:
        console.print(f"  [dim]+ Injected {item}[/dim]")

    return output_project_path
