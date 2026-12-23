"""Command-line interface for UAPorter."""

from __future__ import annotations
from pathlib import Path
import sys
import os
import shutil
import click
from rich.console import Console

from . import __version__
from .core.models import ScanReport, TargetPlatform
from .scanner import scan_game_directory, print_scan_report
from .desktop.swapper import swap_to_linux

console = Console()


def _confirm_existing_build_replacement(
    output: Path, source_game_dir: Path
) -> bool:
    """Require an explicit decision before replacing any generated port project."""
    if not output.is_dir() or not (output / "ExportedProject").is_dir():
        return False

    rebuild = click.confirm(
        f"An existing UAPorter project was found at {output}. "
        "Delete it and create a fresh project?",
        default=False,
    )
    if not rebuild:
        console.print(
            "[cyan]Proceeding with existing decompiled project...[/cyan]"
        )
        return False

    resolved_output = output.resolve()
    if resolved_output in {
        Path(resolved_output.anchor),
        Path.home().resolve(),
        source_game_dir.resolve(),
    }:
        raise click.ClickException(
            f"Refusing to delete unsafe output path: {resolved_output}"
        )
    shutil.rmtree(resolved_output)
    console.print(f"[bold yellow]Deleted previous generated project: {resolved_output}[/bold yellow]")
    return True


@click.group(invoke_without_command=True)
@click.option("--version", "-v", is_flag=True, help="Show UAPorter version and exit.")
@click.pass_context
def main(ctx: click.Context, version: bool) -> None:
    """UAPorter - Universal Unity Auto-Porter to Android APK & Linux/Steam Deck."""
    if version:
        console.print(f"[bold cyan]UAPorter[/bold cyan] version [green]{__version__}[/green]")
        return
    if ctx.invoked_subcommand is None:
        console.print("[bold cyan]UAPorter[/bold cyan] - Universal Unity Auto-Porter")
        console.print("Run [bold yellow]uaporter --help[/bold yellow] to see available commands.")


@main.command()
@click.argument("game_dir", type=click.Path(exists=True, file_okay=False, path_type=Path))
def scan(game_dir: Path) -> None:
    """Inspect and diagnose a Unity game directory."""
    try:
        report = scan_game_directory(game_dir)
        print_scan_report(report, console)
    except Exception as e:
        console.print(f"[bold red]Scan error:[/bold red] {e}")
        raise click.Abort()


def ensure_unity_editor(
    target_version: UnityVersion,
    target_desc: str,
    include_android: bool = False,
    include_linux: bool = False,
) -> Path:
    """Resolve, install, or switch Unity Editor version with user confirmation."""
    from .toolchain.unity_manager import UnityManager
    from .toolchain.hub_bridge import UnityHubBridge

    exact_editor = UnityHubBridge.find_exact_editor(target_version)
    if exact_editor:
        if include_linux:
            linux_support = exact_editor.parent / "Data" / "PlaybackEngines" / "LinuxStandaloneSupport"
            if not linux_support.is_dir():
                console.print(f"[yellow]Unity {target_version} is missing Linux Build Support (Mono) module.[/yellow]")
                if click.confirm("Download and install Linux Build Support module now?", default=True):
                    return UnityManager().install_editor(target_version, include_linux=True)
        console.print(f"[bold green]✓ Found matching Unity Editor ({target_version}) at: {exact_editor}[/bold green]")
        return exact_editor

    best_match = UnityHubBridge.find_best_installed_editor(target_version)
    if best_match:
        installed_ver, candidate_path = best_match
        console.print(f"\n[yellow]This port needs Unity [bold]{target_version}[/bold], but you have Unity [bold]{installed_ver}[/bold] installed.[/yellow]")
        console.print(f"[dim]Path: {candidate_path}[/dim]")
        console.print(f"[cyan]For a clean installation and to save disk space, it is recommended to uninstall the previous version ({installed_ver}) first.[/cyan]\n")

        uninstall_old = click.confirm(
            f"Would you like to uninstall the previous version (Unity {installed_ver}) first?",
            default=False,
        )
        if uninstall_old:
            unity_mgr = UnityManager()
            console.print(f"[bold cyan]Uninstalling Unity {installed_ver}...[/bold cyan]")
            unity_mgr.uninstall_editor(installed_ver)
            console.print(f"[bold green]✓ Unity {installed_ver} uninstalled successfully.[/bold green]\n")

        install_new = click.confirm(
            f"Would you like to install the required version (Unity {target_version}) now?",
            default=True,
        )
        if install_new:
            unity_mgr = UnityManager()
            return unity_mgr.install_editor(
                target_version,
                include_android=include_android,
                include_linux=include_linux,
            )
        else:
            if uninstall_old:
                console.print(f"[bold red]An installed Unity Editor is required to compile the {target_desc}.[/bold red]")
                raise click.Abort()
            console.print(f"[bold cyan]Proceeding with installed Unity {installed_ver}...[/bold cyan]")
            return candidate_path

    console.print(f"\n[bold yellow]No Unity Editor was detected on your machine.[/bold yellow]")
    install_now = click.confirm(
        f"Would you like UAPorter to automatically download and install Unity {target_version} now?",
        default=True,
    )
    if not install_now:
        console.print(f"[bold red]An installed Unity Editor is required to compile the {target_desc}.[/bold red]")
        raise click.Abort()
    unity_mgr = UnityManager()
    return unity_mgr.install_editor(
        target_version,
        include_android=include_android,
        include_linux=include_linux,
    )


@main.command()
@click.argument("game_dir", type=click.Path(exists=True, file_okay=False, path_type=Path))
@click.option("--target", "-t", type=click.Choice(["linux", "android"], case_sensitive=False), default="linux", help="Target platform to port to.")
@click.option("--output", "-o", type=click.Path(file_okay=False, path_type=Path), default=None, help="Output destination folder.")
@click.option("--force-decompile", is_flag=True, default=False, help="Force re-decompilation with AssetRipper even if project exists.")
@click.option("--legacy-ripper", is_flag=True, default=False, help="Use legacy AssetRipper 0.3.4.0 CLI (useful fallback for Unity 5.x-2018).")
@click.option("--skip-sign", is_flag=True, default=False, help="Skip debug APK signing (Android target only).")
def port(
    game_dir: Path,
    target: str,
    output: Path | None,
    force_decompile: bool = False,
    legacy_ripper: bool = False,
    skip_sign: bool = False,
) -> None:
    """Port a game to the target platform."""
    report = scan_game_directory(game_dir)
    print_scan_report(report, console)

    if output is None:
        output = game_dir.parent / f"{report.game_name}_{target}"
    output = output.resolve()

    clean_rebuild = _confirm_existing_build_replacement(output, game_dir)
    force_decompile = force_decompile or clean_rebuild

    if target.lower() == "linux":
        if not report.is_linux_supported:
            console.print("[bold red]Cannot port to Linux due to blocking issues.[/bold red]")
            raise click.Abort()

        from .scanner.shader_detector import LINUX_SUPPORTED_SHADER_PLATFORMS

        # Zero-recompile runtime swap requires native Linux shaders (OpenGL/Vulkan).
        # Windows builds default to DirectX, so runtime swap should ONLY be attempted
        # if native Linux shaders are explicitly detected.
        has_native_shaders = bool(report.shader_platforms & LINUX_SUPPORTED_SHADER_PLATFORMS)
        is_directx_only = bool(report.shader_platforms and not has_native_shaders)

        if has_native_shaders and not force_decompile:
            # Game already has native Linux OpenGL / Vulkan shaders; try quick runtime player swap first
            try:
                console.print(f"[bold green]Starting Desktop Linux swap -> {output}[/bold green]")
                res = swap_to_linux(report, output)
                console.print(f"[bold green]Done! Ported build ready at: {res}[/bold green]")
                return
            except Exception as exc:
                console.print(f"\n[bold yellow]Notice: Desktop Linux runtime swap unavailable: {exc}[/bold yellow]")
                console.print("[cyan]Falling back to full project decompilation and native Linux build via Unity...[/cyan]")

        # A full native Linux build via Unity is required when only DirectX shaders exist,
        # when no native Linux shaders are detected, or when runtime swap is unavailable.
        if is_directx_only:
            console.print("\n[bold yellow]Notice: Game only contains DirectX shaders.[/bold yellow]")
            console.print("[cyan]To produce working OpenGL and Vulkan graphics on Linux (avoiding missing/pink shaders), UAPorter will decompile and compile a native Linux build using Unity.[/cyan]")
        elif not has_native_shaders:
            console.print("\n[bold yellow]Notice: No native Linux shaders detected (Windows builds default to DirectX).[/bold yellow]")
            console.print("[cyan]To produce working OpenGL and Vulkan graphics on Linux (avoiding missing/pink shaders), UAPorter will decompile and compile a native Linux build using Unity.[/cyan]")

        # Fall through to full Unity rebuild for DirectX-only Linux games
        from .toolchain.license_manager import UnityLicenseManager

        if not report.unity_version:
            console.print("[bold red]Cannot compile native Linux build: Unity engine version is unknown.[/bold red]")
            return

        editor_path = ensure_unity_editor(
            report.unity_version,
            "native Linux build",
            include_android=False,
            include_linux=(sys.platform == "win32"),
        )

        if not UnityLicenseManager.ensure_valid_license(editor_path, console):
            console.print("[bold red]Valid Unity license is required to proceed.[/bold red]")
            raise click.Abort()

        console.print(f"[bold cyan]Starting project decompilation & preparation -> {output}[/bold cyan]")
        from .android.decompiler import decompile_game
        from .toolchain.assetripper import AssetRipperManager
        ripper_mgr = AssetRipperManager(legacy=True) if legacy_ripper else None
        project_dir = decompile_game(
            report,
            output,
            ripper_mgr=ripper_mgr,
            is_android=False,
            force_decompile=force_decompile,
        )
        console.print(f"[bold green]Unity project ready at: {project_dir}[/bold green]")

        from .android.builder import run_headless_linux_build
        from .desktop.steamdeck import generate_gamescope_wrapper, generate_desktop_entry

        bin_dest = output / f"{report.game_name}.x86_64"
        console.print(f"\n[bold cyan]Compiling native Linux Standalone: {bin_dest}...[/bold cyan]")
        run_headless_linux_build(
            unity_editor_path=editor_path,
            project_path=project_dir,
            output_bin_path=bin_dest,
            original_data_dir=report.data_dir,
        )

        # Copy external configs (e.g. steam_appid.txt, .ini, .cfg) to output directory
        import shutil
        for item in game_dir.iterdir():
            if item.is_file() and (item.name.lower() == "steam_appid.txt" or item.suffix.lower() in (".ini", ".cfg")):
                dest_file = output / item.name
                if not dest_file.exists():
                    shutil.copy2(item, dest_file)

        generate_gamescope_wrapper(output, bin_dest.name)
        generate_desktop_entry(output, report.game_name, bin_dest)
        console.print(f"[bold green]✓ Native Linux build with compiled OpenGL/Vulkan shaders ready at: {output}[/bold green]")

    elif target.lower() == "android":
        if not report.is_android_supported:
            console.print("[bold red]Cannot port to Android: Mono backend is required without blocking issues.[/bold red]")
            raise click.Abort()

        from .toolchain.license_manager import UnityLicenseManager

        if not report.unity_version:
            console.print("[bold red]Cannot compile APK: Unity engine version is unknown.[/bold red]")
            return

        editor_path = ensure_unity_editor(report.unity_version, "Android APK", include_android=True)

        # If running standalone editor without Hub, verify license
        if not UnityLicenseManager.ensure_valid_license(editor_path, console):
            console.print("[bold red]Valid Unity license is required to proceed.[/bold red]")
            raise click.Abort()

        console.print(f"[bold cyan]Starting Android project decompilation & preparation -> {output}[/bold cyan]")
        from .android.decompiler import decompile_game
        from .toolchain.assetripper import AssetRipperManager
        ripper_mgr = AssetRipperManager(legacy=True) if legacy_ripper else None
        project_dir = decompile_game(
            report,
            output,
            ripper_mgr=ripper_mgr,
            is_android=True,
            force_decompile=force_decompile,
        )
        console.print(f"[bold green]Unity project ready with touch controls at: {project_dir}[/bold green]")

        from .android.builder import run_headless_build
        from .android.signer import ensure_debug_keystore, sign_apk
        from .toolchain.cache import CacheManager

        # Compile APK headlessly
        apk_dest = output / f"{report.game_name}.apk"
        console.print(f"\n[bold cyan]Compiling Android APK: {apk_dest}...[/bold cyan]")
        run_headless_build(
            unity_editor_path=editor_path,
            project_path=project_dir,
            output_apk_path=apk_dest,
            original_data_dir=report.data_dir,
        )

        # Sign APK with debug keystore
        if skip_sign:
            console.print(f"[cyan]Skipping APK signing (--skip-sign). Unsigned APK is at {apk_dest}[/cyan]")
        else:
            cache_mgr = CacheManager()
            keystore_path = cache_mgr.root_dir / "debug.keystore"
            try:
                with console.status("[cyan]Signing APK with debug keystore...[/cyan]"):
                    ensure_debug_keystore(keystore_path)
                    sign_apk(apk_dest, keystore_path)
                console.print(f"[bold green]✓ Signed APK ready for sideloading: {apk_dest}[/bold green]")
            except Exception as e:
                console.print(f"[yellow]Note on signing: {e}. Unsigned APK is at {apk_dest}[/yellow]")



@main.command()
@click.option("--username", "-u", prompt="Unity Account Email / Username", help="Unity account email.")
@click.option("--password", "-p", prompt=True, hide_input=True, help="Unity account password.")
@click.option("--serial", "-s", default="", help="Unity Personal or Plus/Pro serial (leave empty for Personal).")
def setup_license(username: str, password: str, serial: str) -> None:
    """Configure your personal Unity license credentials."""
    from .core.config import UserConfig
    from .toolchain.license_manager import UnityLicenseManager
    from .toolchain.unity_manager import UnityManager

    cfg = UserConfig.load()
    cfg.unity_username = username
    cfg.unity_serial = serial
    cfg.save()
    console.print(f"[green]Saved Unity credentials for: {username}[/green]")

    # If any Unity Editor is present locally, attempt immediate activation
    mgr = UnityManager()
    bin_name = "Unity.exe" if sys.platform == "win32" else "Unity"
    editors = list(mgr.editors_dir.glob(f"*/Editor/{bin_name}"))
    if editors:
        target_editor = editors[0]
        console.print(f"[dim]Found local Unity installation at {target_editor}.[/dim]")
        if UnityLicenseManager.is_licensed(target_editor):
            console.print("[bold green]Unity Editor is already licensed![/bold green]")
        else:
            console.print("[yellow]Run 'uaporter port' to activate your free Personal license via Unity Hub or manual .ulf file.[/yellow]")
    else:
        console.print("[dim]No local Unity Editor found yet. Credentials will be used when Unity is downloaded during porting.[/dim]")


@main.command()
@click.option("--repair", is_flag=True, default=False, help="Automatically repair any corrupted Unity editors or toolchain components.")
def doctor(repair: bool) -> None:
    """Diagnose toolchains, SDKs, and Unity editor integrity."""
    from rich.table import Table
    from .toolchain.cache import CacheManager
    from .toolchain.unity_manager import UnityManager
    from .core.models import UnityVersion
    import shutil
    import subprocess

    console.print("\n[bold cyan]UAPorter Doctor Diagnostic Inspection[/bold cyan]\n")

    # 1. System & Toolchains
    sys_table = Table(title="System & Toolchains")
    sys_table.add_column("Component", style="cyan")
    sys_table.add_column("Status", style="bold")
    sys_table.add_column("Details", style="dim")

    # Python venv
    in_venv = hasattr(sys, "real_prefix") or (hasattr(sys, "base_prefix") and sys.base_prefix != sys.prefix)
    sys_table.add_row("Python VirtualEnv", "[green]Active ✅[/green]" if in_venv else "[yellow]System Python ⚠️[/yellow]", sys.prefix)

    # Java 17 (PATH, JAVA_HOME, or Unity-bundled OpenJDK)
    from .android.signer import find_embedded_android_paths
    embedded_jdk, embedded_sdk = find_embedded_android_paths()
    java_bin = shutil.which("java")
    if not java_bin and embedded_jdk:
        cand_java = embedded_jdk / "bin" / ("java.exe" if sys.platform == "win32" else "java")
        if cand_java.is_file():
            java_bin = str(cand_java)
    if java_bin:
        try:
            res = subprocess.run([java_bin, "-version"], stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, timeout=5)
            java_ver = res.stderr.splitlines()[0] if res.stderr else "Installed"
            sys_table.add_row("OpenJDK / Java", "[green]Installed ✅[/green]", f"{java_bin} ({java_ver})")
        except Exception:
            sys_table.add_row("OpenJDK / Java", "[yellow]Error checking[/yellow]", java_bin)
    else:
        sys_table.add_row("OpenJDK / Java", "[red]Missing ❌[/red]", "Install OpenJDK 17, configure JAVA_HOME, or install Unity Android Build Support")

    # Android SDK (env, Unity-bundled SDK, or OS default)
    default_sdk = (
        Path(os.environ.get("LOCALAPPDATA", "")) / "Android" / "Sdk"
        if sys.platform == "win32"
        else Path.home() / ".local" / "share" / "android-toolchain" / "android-sdk"
    )
    android_sdk = os.environ.get("ANDROID_HOME") or os.environ.get("ANDROID_SDK_ROOT") or (str(embedded_sdk) if embedded_sdk else str(default_sdk))
    sdk_path = Path(android_sdk)
    if sdk_path.is_dir() and (sdk_path / "platform-tools").is_dir():
        sys_table.add_row("Android SDK", "[green]Configured ✅[/green]", str(sdk_path))
    else:
        sys_table.add_row("Android SDK", "[yellow]Not detected[/yellow]", str(sdk_path))

    # AssetRipper
    from .toolchain.assetripper import AssetRipperManager
    cache_mgr = CacheManager()
    ripper_mgr = AssetRipperManager(cache_mgr)
    ripper_bin = ripper_mgr.binary_path
    if ripper_bin.is_file():
        sys_table.add_row("AssetRipper", "[green]Installed ✅[/green]", f"{ripper_bin} ({ripper_mgr.backend_mode})")
    else:
        sys_table.add_row("AssetRipper", "[yellow]Will download on demand[/yellow]", f"{ripper_bin} ({ripper_mgr.backend_mode})")

    # Unity License file
    from .toolchain.license_manager import UnityLicenseManager
    lic_file = UnityLicenseManager.get_system_license_file()
    if lic_file:
        sys_table.add_row("Unity License", "[green]Detected ✅[/green]", str(lic_file))
    else:
        sys_table.add_row("Unity License", "[yellow]Not detected[/yellow]", "Activate a free Personal license in Unity Hub")

    # Disk space check
    try:
        free_gb = shutil.disk_usage(Path.home()).free / (1024 ** 3)
        disk_status = "[green]Healthy ✅[/green]" if free_gb >= 10.0 else "[yellow]Low ⚠️[/yellow]"
        sys_table.add_row("Free Disk Space", disk_status, f"{free_gb:.1f} GB available at {Path.home()}")
    except OSError:
        pass

    # Linux archive helpers for .pkg Android modules
    if sys.platform != "win32":
        has_7z = bool(shutil.which("7z") or shutil.which("7zz"))
        has_bsdtar = bool(shutil.which("bsdtar"))
        if has_7z and has_bsdtar:
            sys_table.add_row("PKG Tools (7z/bsdtar)", "[green]Installed ✅[/green]", "Ready for Linux Android .pkg extraction")
        else:
            missing_t = [n for n, ok in (("7z", has_7z), ("bsdtar", has_bsdtar)) if not ok]
            sys_table.add_row("PKG Tools (7z/bsdtar)", "[yellow]Missing ⚠️[/yellow]", f"Missing {', '.join(missing_t)} (p7zip-full / libarchive-tools)")

    console.print(sys_table)
    console.print()

    # 2. Installed Unity Editors
    editor_table = Table(title="Installed Unity Editors")
    editor_table.add_column("Version", style="cyan")
    editor_table.add_column("Path", style="dim")
    editor_table.add_column("Integrity", style="bold")
    editor_table.add_column("Status / Action")

    unity_mgr = UnityManager(cache_mgr)
    corrupted_managed: list[tuple[str, Path, str]] = []

    # Check ~/.uaporter/unity/
    if unity_mgr.editors_dir.is_dir():
        for ver_dir in sorted(unity_mgr.editors_dir.iterdir()):
            if not ver_dir.is_dir() or ver_dir.name.startswith("."):
                continue
            bin_name = "Unity.exe" if sys.platform == "win32" else "Unity"
            editor_bin = ver_dir / "Editor" / bin_name
            if not editor_bin.is_file():
                editor_table.add_row(ver_dir.name, str(ver_dir), "[red]Incomplete ❌[/red]", "Missing Editor binary")
                corrupted_managed.append((ver_dir.name, editor_bin, "Missing Editor binary"))
                continue

            ok, reason = unity_mgr.verify_editor(editor_bin)
            if ok:
                editor_table.add_row(ver_dir.name, str(editor_bin), "[green]Intact ✅[/green]", "Ready for builds")
            else:
                editor_table.add_row(ver_dir.name, str(editor_bin), "[red]Corrupted ❌[/red]", reason)
                corrupted_managed.append((ver_dir.name, editor_bin, reason))

    # Check Unity Hub & custom-drive editors (skip ones already listed under managed ~/.uaporter/unity)
    from .toolchain.hub_bridge import UnityHubBridge
    seen_editor_paths: set[Path] = set()
    if unity_mgr.editors_dir.is_dir():
        for ver_dir in unity_mgr.editors_dir.iterdir():
            if ver_dir.is_dir():
                bin_name = "Unity.exe" if sys.platform == "win32" else "Unity"
                p = ver_dir / "Editor" / bin_name
                if p.is_file():
                    seen_editor_paths.add(p.resolve())

    for hub_ver, editor_bin in UnityHubBridge.get_installed_editors():
        if editor_bin.resolve() in seen_editor_paths:
            continue
        ok, reason = unity_mgr.verify_binary_integrity(editor_bin)
        status = "[green]Intact ✅ (Hub)[/green]" if ok else f"[red]Corrupted ❌ ({reason})[/red]"
        editor_table.add_row(hub_ver, str(editor_bin), status, "Managed by Unity Hub / Custom")

    console.print(editor_table)
    console.print()

    # 3. Cached Download Archives
    archive_table = Table(title="Cached Installation Archives")
    archive_table.add_column("Archive File", style="cyan")
    archive_table.add_column("Size", style="dim")
    archive_table.add_column("Status", style="bold")

    if cache_mgr.cache_dir.is_dir():
        for item in sorted(cache_mgr.cache_dir.glob("Unity-*")):
            if item.is_file():
                size_mb = item.stat().st_size / (1024 * 1024)
                valid = unity_mgr.is_archive_valid(item)
                status_str = "[green]Valid Archive ✅[/green]" if valid else "[red]Corrupted / Incomplete ❌[/red]"
                archive_table.add_row(item.name, f"{size_mb:.1f} MB", status_str)

    console.print(archive_table)
    console.print()

    # Offer repairs if corrupted managed editors were found
    if corrupted_managed:
        console.print(f"[bold yellow]Found {len(corrupted_managed)} corrupted Unity Editor installation(s).[/bold yellow]")
        do_repair = repair
        if not do_repair:
            do_repair = click.confirm("Would you like UAPorter to repair the corrupted editor(s) now?", default=True)

        if do_repair:
            for ver_str, e_path, reason in corrupted_managed:
                console.print(f"\n[bold cyan]Repairing Unity {ver_str}...[/bold cyan]")
                try:
                    v = UnityVersion.parse(ver_str)
                    repaired_path = unity_mgr.install_editor(v)
                    console.print(f"[bold green]✓ Successfully repaired Unity {ver_str} at: {repaired_path}[/bold green]")
                except Exception as ex:
                    console.print(f"[bold red]Failed to repair Unity {ver_str}: {ex}[/bold red]")
        else:
            console.print("[dim]Run 'uaporter doctor --repair' whenever you wish to repair them.[/dim]")
    else:
        console.print("[bold green]✓ All toolchains and editors are in healthy operational condition.[/bold green]")


if __name__ == "__main__":
    main()
