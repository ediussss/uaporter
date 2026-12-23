"""Headless Unity batchmode build orchestrator."""

from __future__ import annotations
from pathlib import Path
import subprocess
from rich.console import Console

from ..core.models import UnityVersion

console = Console()


class UnityBuildError(Exception):
    pass


import time
from rich.progress import Progress, SpinnerColumn, TextColumn, TimeElapsedColumn

def _monitor_build_process(proc: subprocess.Popen, log_file_path: Path, task_title: str) -> int:
    """Monitor Unity build log in real-time, showing animated live progress spinner and status messages."""
    current_status = "Initializing Unity engine..."
    
    with Progress(
        SpinnerColumn(),
        TextColumn("[bold cyan]{task.description}[/bold cyan]"),
        TextColumn("[yellow]{task.fields[status]}[/yellow]"),
        TimeElapsedColumn(),
        console=console,
    ) as progress:
        task_id = progress.add_task(task_title, status=current_status)
        
        last_pos = 0
        while proc.poll() is None:
            time.sleep(0.5)
            if log_file_path.exists():
                try:
                    with open(log_file_path, "r", encoding="utf-8", errors="ignore") as f:
                        f.seek(last_pos)
                        new_lines = f.readlines()
                        last_pos = f.tell()

                    for line in new_lines:
                        line = line.strip()
                        if "DisplayProgressbar:" in line:
                            sub = line.split("DisplayProgressbar:")[-1].strip()
                            if sub:
                                current_status = sub
                                progress.update(task_id, status=current_status)
                        elif "[UAPorter]" in line:
                            sub = line.split("[UAPorter]")[-1].strip()
                            if sub:
                                current_status = sub
                                progress.update(task_id, status=current_status)
                        elif "Compiling shader" in line:
                            current_status = line
                            progress.update(task_id, status=current_status)
                        elif "Opening scene" in line or "Loaded scene" in line:
                            current_status = line
                            progress.update(task_id, status=current_status)
                        elif "Start importing" in line:
                            asset_name = line.split("Start importing")[-1].split("using Guid")[0].strip()
                            current_status = f"Importing {Path(asset_name).name}"
                            progress.update(task_id, status=current_status)
                        elif line.startswith("Updating Assets/") or line.startswith("Updating Packages/"):
                            parts = line.split(" - GUID:")[0]
                            asset_file = parts.split("Updating ", 1)[-1].strip()
                            current_status = f"Importing {Path(asset_file).name}"
                            progress.update(task_id, status=current_status)
                        elif "Starting:" in line and "bee_backend" in line:
                            current_status = "Compiling project scripts (Bee)..."
                            progress.update(task_id, status=current_status)
                        elif "Tundra build success" in line:
                            current_status = "Script compilation succeeded"
                            progress.update(task_id, status=current_status)
                        elif "BuildPlayer: start building" in line or "Building player" in line:
                            current_status = "Compiling player binary & shaders..."
                            progress.update(task_id, status=current_status)
                        elif "Begin MonoManager ReloadAssembly" in line:
                            current_status = "Reloading assemblies..."
                            progress.update(task_id, status=current_status)
                        elif "[Package Manager]" in line:
                            current_status = "Resolving packages..."
                            progress.update(task_id, status=current_status)
                except Exception:
                    pass

        return proc.returncode


def _get_project_unity_version(project_path: Path) -> UnityVersion | None:
    """Extract Unity engine version from ProjectVersion.txt if present."""
    import re
    ver_file = project_path / "ProjectSettings" / "ProjectVersion.txt"
    if ver_file.is_file():
        try:
            content = ver_file.read_text(encoding="utf-8")
            match = re.search(r"m_EditorVersion:\s*([^\s]+)", content)
            if match:
                return UnityVersion.parse(match.group(1))
        except Exception:
            pass
    return None


def _verify_build_success(
    returncode: int,
    output_path: Path,
    log_file_path: Path,
    build_type: str = "Linux",
) -> bool:
    """Verify if the build artifact was created and succeeded, tolerating post-build shutdown crashes."""
    if not output_path.exists():
        return False
    if returncode == 0:
        return True
    if returncode in (-6, -11, 134, 139) and log_file_path.is_file():
        try:
            log_content = log_file_path.read_text(encoding="utf-8", errors="ignore")
            success_marker = f"{build_type} Build Succeeded"
            if success_marker in log_content or "Build Succeeded:" in log_content:
                console.print(f"[yellow]Notice: Unity exited with code {returncode} during shutdown, but {build_type} build completed successfully.[/yellow]")
                return True
        except Exception:
            pass
    return False


_DIAGNOSTIC_MARKERS = (
    "error CS",
    "Shader error",
    "Build Failed",
    "BUILD FAILED",
    "Scripts have compiler errors",
    "DllNotFoundException",
    "ArgumentException:",
    "is referenced by",
    "could not be found",
    "not supported on this platform",
    "Gradle build failed",
    "Android SDK",
    "NDK",
    "No valid Unity",
)


def _read_build_diagnostics(log_file_path: Path, limit: int = 12) -> str:
    """Return the most useful compiler, shader, or build error lines from a Unity log."""
    if not log_file_path.is_file():
        return ""
    try:
        lines = log_file_path.read_text(encoding="utf-8", errors="ignore").splitlines()
    except OSError:
        return ""

    diagnostics = [
        line.strip()
        for line in lines
        if any(marker in line for marker in _DIAGNOSTIC_MARKERS)
    ]
    if not diagnostics:
        return ""
    return " Build diagnostics: " + " | ".join(diagnostics[-limit:])


def _clean_stale_locks(project_path: Path) -> None:
    """Clean up stale lockfiles and orphaned temporary sockets from previous aborted runs."""
    import glob
    import sys

    lock = project_path / "Temp" / "UnityLockfile"
    if lock.exists():
        try:
            lock.unlink()
        except OSError:
            pass

    if sys.platform != "win32":
        for sock in glob.glob("/tmp/Y9t*"):
            try:
                Path(sock).unlink(missing_ok=True)
            except OSError:
                pass


MAX_BUILD_ATTEMPTS = 3

_SKIP_MANAGED_PREFIXES = ("system.", "unityengine.", "unityeditor.", "mono.", "microsoft.")
_SKIP_MANAGED_NAMES = {"mscorlib.dll", "netstandard.dll", "system.dll", "assembly-csharp.dll", "assembly-csharp-firstpass.dll"}


def _find_assembly_defining(name: str, managed_dir: Path, present: set[str]) -> Path | None:
    """Locate a game assembly whose metadata string heap contains ``name``.

    Matches ``\\0Name\\0`` (namespace or type) or ``\\0Name.`` (namespace prefix).
    Returns a unique hit, or among several hits the DLL whose file name contains
    the symbol; otherwise None, to avoid copying unrelated assemblies.
    """
    from .project_patcher import _classify_package_dll

    needle = name.encode("utf-8")
    exact, prefix = b"\x00" + needle + b"\x00", b"\x00" + needle + b"."
    ns_hits: list[Path] = []
    for dll in sorted(managed_dir.glob("*.dll")):
        lower = dll.name.lower()
        if lower in present or lower in _SKIP_MANAGED_NAMES or lower.startswith(_SKIP_MANAGED_PREFIXES):
            continue
        if _classify_package_dll(lower) is not None:
            continue
        try:
            data = dll.read_bytes()
        except OSError:
            continue
        if prefix in data or exact in data:
            ns_hits.append(dll)
    if len(ns_hits) == 1:
        return ns_hits[0]
    # Several candidates: prefer the DLL whose file name contains the symbol.
    for dll in ns_hits:
        if name.lower() in dll.name.lower():
            return dll
    return None


def _self_heal_compile_errors(log_file_path: Path, project_path: Path, original_data_dir: Path | None) -> list[str]:
    """Apply generic remedies for compiler errors found in a failed Unity build log."""
    import re
    import shutil
    from .project_patcher import (
        fix_common_cs_syntax_errors,
        repair_decompiler_linq_tuple_projections,
        repair_tuple_collection_calls,
        strip_generated_decompiled_artifacts,
    )

    if not log_file_path.is_file():
        return []
    log = log_file_path.read_text(encoding="utf-8", errors="ignore")
    remedies: list[str] = []

    # 1. Duplicates of source-generated types -> remove decompiled copies.
    if "Unity.SourceGenerators" in log or "error CS8335" in log:
        remedies.extend(strip_generated_decompiled_artifacts(project_path))

    # 2. Decompiler emitted Add(a, b) on collections of tuples -> wrap the tuple.
    if "error CS1501" in log:
        remedies.extend(repair_tuple_collection_calls(project_path))

    # 2b. Decompiler emitted unnamed or unescaped tuple projections in LINQ -> name tuple fields (CS1061 / CS1525).
    if any(err in log for err in ("error CS1061", "error CS1525", "error CS1002", "error CS1513")):
        remedies.extend(repair_decompiler_linq_tuple_projections(project_path))

    # 2c. Syntax errors / decompiler artifacts -> fix syntax errors.
    if any(err in log for err in ("error CS1513", "error CS1525", "error CS1002", "error CS0175")):
        remedies.extend(fix_common_cs_syntax_errors(project_path))

    # 3. Missing namespaces/types -> restore the assembly that defines them.
    managed_dir = original_data_dir / "Managed" if original_data_dir else None
    if managed_dir and managed_dir.is_dir():
        missing: list[str] = []
        for m in re.finditer(r"error CS0246: The type or namespace name '([\w.]+)", log):
            missing.append(m.group(1))
        for m in re.finditer(r"error CS0234: The type or namespace name '(\w+)' does not exist in the namespace '([\w.]+)'", log):
            missing.append(f"{m.group(2)}.{m.group(1)}")
        assets_dir = project_path / "Assets"
        present = {p.name.lower() for p in assets_dir.rglob("*.dll")}
        dest_dir = assets_dir / "Plugins" / "Managed"
        for name in dict.fromkeys(missing):
            dll = _find_assembly_defining(name, managed_dir, present)
            if dll is None:
                continue
            dest_dir.mkdir(parents=True, exist_ok=True)
            shutil.copy2(dll, dest_dir / dll.name)
            present.add(dll.name.lower())
            remedies.append(f"Restored assembly {dll.name} providing '{name}'")

    # 4. Empty scene list ("Cannot build untitled scene")
    if "Cannot build untitled scene" in log or "untitled scene" in log.lower():
        from .project_patcher import ensure_editor_build_scenes
        remedies.extend(ensure_editor_build_scenes(project_path, original_data_dir))

    # 5. TMP Font asset missing reference exception
    if "m_AtlasTextures of TMP_FontAsset" in log:
        from .project_patcher import sanitize_tmp_font_assets_and_packages
        remedies.extend(sanitize_tmp_font_assets_and_packages(project_path))

    # 6. Ambiguous calls or duplicate package definitions (CS0121, CS0101, CS0118, CS0433)
    if any(err in log for err in ("error CS0121", "error CS0101", "error CS0118", "error CS0433")):
        from .project_patcher import clean_duplicate_package_assemblies
        remedies.extend(clean_duplicate_package_assemblies(project_path))

    # 7. Native Alembic abci P/Invoke missing -> add official package
    if re.search(r"DllNotFoundException:\s*abci\b", log):
        manifest_file = project_path / "Packages" / "manifest.json"
        if manifest_file.is_file():
            try:
                import json
                data = json.loads(manifest_file.read_text(encoding="utf-8"))
                deps = data.get("dependencies", {})
                if "com.unity.formats.alembic" not in deps:
                    deps["com.unity.formats.alembic"] = "2.4.7"
                    manifest_file.write_text(json.dumps(data, indent=2), encoding="utf-8")
                    remedies.append("Added com.unity.formats.alembic package for native Linux abci support")
                from .project_patcher import clean_duplicate_package_assemblies
                remedies.extend(clean_duplicate_package_assemblies(project_path))
            except Exception:
                pass

    # 8. Missing Unity.Timeline referenced by plugins (e.g. Cinemachine)
    if (
        re.search(r"The Assembly Unity\.Timeline (?:is referenced by|could not be found)", log)
        or re.search(r"error CS0246:.*'Unity\.Timeline", log)
    ):
        manifest_file = project_path / "Packages" / "manifest.json"
        if manifest_file.is_file():
            try:
                import json
                data = json.loads(manifest_file.read_text(encoding="utf-8"))
                deps = data.get("dependencies", {})
                if "com.unity.timeline" not in deps:
                    from .project_patcher import get_timeline_package_version
                    pv_file = project_path / "ProjectSettings" / "ProjectVersion.txt"
                    u_ver = None
                    if pv_file.is_file():
                        from ..core.models import UnityVersion
                        u_ver = UnityVersion.parse(pv_file.read_text(encoding="utf-8"))
                    tl_ver = get_timeline_package_version(u_ver)
                    deps["com.unity.timeline"] = tl_ver
                    manifest_file.write_text(json.dumps(data, indent=2), encoding="utf-8")
                    lock_file = project_path / "Packages" / "packages-lock.json"
                    lock_file.unlink(missing_ok=True)
                    remedies.append(f"Added com.unity.timeline@{tl_ver} for native Timeline assembly support")
                from .project_patcher import clean_duplicate_package_assemblies
                remedies.extend(clean_duplicate_package_assemblies(project_path))
            except Exception:
                pass

    # 9. Other commonly referenced UPM packages missing from manifest.json
    known_missing_pkgs = {
        "Unity.InputSystem": ("com.unity.inputsystem", "1.7.0"),
        "Unity.Burst": ("com.unity.burst", "1.8.12"),
        "Unity.Mathematics": ("com.unity.mathematics", "1.2.6"),
        "Unity.Collections": ("com.unity.collections", "2.1.4"),
        "Unity.AI.Navigation": ("com.unity.ai.navigation", "1.1.5"),
        "Unity.Addressables": ("com.unity.addressables", "1.21.19"),
        "Cinemachine": ("com.unity.cinemachine", "2.9.7"),
    }
    missing_pkg_hits = [
        (asm, pkg_id, pkg_ver)
        for asm, (pkg_id, pkg_ver) in known_missing_pkgs.items()
        if re.search(rf"The Assembly {re.escape(asm)} (?:is referenced by|could not be found)", log)
        or re.search(rf"error CS0246: The type or namespace name '{re.escape(asm)}(?:'|\.)", log)
    ]
    if missing_pkg_hits:
        manifest_file = project_path / "Packages" / "manifest.json"
        if manifest_file.is_file():
            try:
                import json
                data = json.loads(manifest_file.read_text(encoding="utf-8"))
                deps = data.get("dependencies", {})
                added_any = False
                for asm, pkg_id, pkg_ver in missing_pkg_hits:
                    if pkg_id not in deps:
                        deps[pkg_id] = pkg_ver
                        remedies.append(f"Added {pkg_id}@{pkg_ver} for missing assembly '{asm}'")
                        added_any = True
                if added_any:
                    manifest_file.write_text(json.dumps(data, indent=2), encoding="utf-8")
                    (project_path / "Packages" / "packages-lock.json").unlink(missing_ok=True)
                    from .project_patcher import clean_duplicate_package_assemblies
                    remedies.extend(clean_duplicate_package_assemblies(project_path))
            except Exception:
                pass

    # 10. Nullable reference annotations outside #nullable context (CS8632)
    if "error CS8632" in log:
        cs8632_files: set[str] = set()
        for m in re.finditer(r"([^\r\n:(]+\.cs)\(\d+,\d+\):\s*error CS8632", log):
            cs8632_files.add(m.group(1).strip())
        for rel_or_abs in sorted(cs8632_files):
            cs_path = Path(rel_or_abs)
            if not cs_path.is_absolute():
                cs_path = project_path / rel_or_abs
            if not cs_path.is_file():
                continue
            try:
                text = cs_path.read_text(encoding="utf-8")
                if text.lstrip("\ufeff").startswith("#nullable"):
                    continue
                bom = "\ufeff" if text.startswith("\ufeff") else ""
                body = text[len(bom):]
                cs_path.write_text(f"{bom}#nullable enable\n{body}", encoding="utf-8")
                remedies.append(f"Enabled #nullable context in {cs_path.name} (CS8632)")
            except OSError:
                continue

    return remedies


def _run_build_with_self_healing(
    cmd: list[str],
    project_path: Path,
    output_path: Path,
    log_file_path: Path,
    build_type: str,
    task_title: str,
    original_data_dir: Path | None,
) -> None:
    """Run Unity batchmode, retrying after generic compiler-error remedies."""
    from ..toolchain.env import get_unity_env

    for attempt in range(1, MAX_BUILD_ATTEMPTS + 1):
        if log_file_path.exists():
            log_file_path.unlink()
        _clean_stale_locks(project_path)
        proc = subprocess.Popen(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, env=get_unity_env())
        returncode = _monitor_build_process(proc, log_file_path, task_title)
        if _verify_build_success(returncode, output_path, log_file_path, build_type):
            return

        # Check if Unity crashed immediately before creating a log file (corrupted binary or missing libs)
        if returncode in (-11, -6, 134, 139) and not log_file_path.exists():
            editor_path = Path(cmd[0])
            from ..toolchain.unity_manager import UnityManager
            ok, reason = UnityManager.verify_binary_integrity(editor_path)
            if not ok:
                err_msg = (
                    f"Unity editor binary at '{editor_path}' is corrupted ({reason}) and crashed with exit code {returncode}. "
                    "Run 'uaporter doctor --repair' or re-run the port command to repair the installation."
                )
                raise UnityBuildError(err_msg)
            else:
                err_msg = (
                    f"Unity headless {build_type} build crashed immediately with exit code {returncode} before initializing logs. "
                    "Check system library dependencies or run 'uaporter doctor'."
                )
                raise UnityBuildError(err_msg)

        remedies = _self_heal_compile_errors(log_file_path, project_path, original_data_dir) if attempt < MAX_BUILD_ATTEMPTS else []
        if not remedies:
            err_msg = f"Unity headless {build_type} build failed with exit code {returncode}."
            err_msg += _read_build_diagnostics(log_file_path)
            if log_file_path.exists():
                err_msg += f" See log: {log_file_path}"
            raise UnityBuildError(err_msg)

        failed_log = log_file_path.with_name(f"{log_file_path.stem}.attempt{attempt}.log")
        log_file_path.replace(failed_log)
        console.print(f"[yellow]Build attempt {attempt} failed; applied {len(remedies)} automatic fix(es) (log: {failed_log.name}):[/yellow]")
        for remedy in remedies:
            console.print(f"  [yellow]• {remedy}[/yellow]")


def run_headless_build(
    unity_editor_path: Path,
    project_path: Path,
    output_apk_path: Path,
    log_file_path: Path | None = None,
    original_data_dir: Path | None = None,
) -> Path:
    """Invoke Unity in headless batchmode to compile the Android APK."""
    if not unity_editor_path.is_file():
        raise FileNotFoundError(f"Unity Editor executable not found at: {unity_editor_path}")

    project_path = project_path.resolve()
    output_apk_path = output_apk_path.resolve()
    output_apk_path.parent.mkdir(parents=True, exist_ok=True)

    if log_file_path is None:
        log_file_path = project_path / "unity_build.log"

    if log_file_path.exists():
        log_file_path.unlink()

    _clean_stale_locks(project_path)

    from ..toolchain.unity_manager import UnityManager
    UnityManager.patch_bee_backend(unity_editor_path)

    unity_version = _get_project_unity_version(project_path)
    # Package resolution may recreate Library/PackageCache after the project
    # patch phase. Sanitize resolved SRP sources immediately before Unity
    # starts compiling assemblies.
    from .project_patcher import (
        clean_duplicate_package_assemblies,
        repair_tuple_collection_calls,
        sanitize_render_pipeline_package_apis,
        strip_generated_decompiled_artifacts,
    )
    with console.status("[cyan]Running pre-flight checks & offline C# validation...[/cyan]"):
        clean_duplicate_package_assemblies(project_path)
        sanitize_render_pipeline_package_apis(project_path, unity_version)
        strip_generated_decompiled_artifacts(project_path)
        repair_tuple_collection_calls(project_path)

        # Pre-flight verify that injected C# scripts compile offline against engine assemblies
        try:
            from ..toolchain.csharp_compiler import UnityCSharpCompiler
            _preflight_compiler = UnityCSharpCompiler.from_editor_path(unity_editor_path)
            if _preflight_compiler:
                _rt_res, _ed_res = _preflight_compiler.compile_project_injected_scripts(project_path, is_android=True)
                if not _rt_res.success:
                    raise UnityBuildError(f"Injected runtime C# script failed compilation:\n{_rt_res.summary()}")
                if _ed_res and not _ed_res.success:
                    raise UnityBuildError(f"Injected editor C# script failed compilation:\n{_ed_res.summary()}")
        except UnityBuildError:
            raise
        except Exception as _pf_exc:
            console.print(f"[dim]Pre-flight C# check skipped: {_pf_exc}[/dim]")

    cmd = [
        str(unity_editor_path),
        "-batchmode",
        "-nographics",
        "-buildTarget", "Android",
        "-quit",
        "-projectPath", str(project_path),
        "-executeMethod", "UAPorter.Editor.PortBuilder.BuildAndroid",
        "-logFile", str(log_file_path),
        "-apkOutput", str(output_apk_path),
        "-disable-assembly-updater",
    ]

    # -projectImportWorkerCount and -assetServerUseLocal were introduced in Unity 2019.3
    if unity_version is None or unity_version >= UnityVersion(2019, 3, 0):
        import os
        cpu_workers = str(max(2, os.cpu_count() or 4))
        cmd.extend(["-projectImportWorkerCount", cpu_workers, "-assetServerUseLocal"])

    console.print(f"[bold cyan]Launching Unity headless build...[/bold cyan]")

    _run_build_with_self_healing(
        cmd, project_path, output_apk_path, log_file_path,
        "Android", "Compiling Android APK", original_data_dir,
    )

    console.print(f"[bold green]APK built successfully at: {output_apk_path}[/bold green]")
    return output_apk_path


def _purge_stale_data_unity3d(output_dir: Path, game_data_dir: Path) -> None:
    """Purge any stale data.unity3d archive in the target _Data directory or output root so it never shadows compiled Linux assets."""
    archives_to_check: list[Path] = [
        game_data_dir / "data.unity3d",
        output_dir / "data.unity3d",
    ]
    if output_dir.is_dir():
        for d in output_dir.glob("*_Data"):
            if d.is_dir():
                archives_to_check.append(d / "data.unity3d")

    seen: set[Path] = set()
    for arch in archives_to_check:
        if arch not in seen:
            seen.add(arch)
            if arch.is_file() or arch.is_symlink():
                try:
                    arch.unlink(missing_ok=True)
                    console.print(f"[cyan][UAPorter][/cyan] Purged stale data.unity3d from {arch.parent.name}.")
                except OSError:
                    pass


def run_headless_linux_build(
    unity_editor_path: Path,
    project_path: Path,
    output_bin_path: Path,
    log_file_path: Path | None = None,
    original_data_dir: Path | None = None,
) -> Path:
    """Invoke Unity in headless batchmode to compile a native Linux Standalone build."""
    if not unity_editor_path.is_file():
        raise FileNotFoundError(f"Unity Editor executable not found at: {unity_editor_path}")

    project_path = project_path.resolve()
    output_bin_path = output_bin_path.resolve()
    output_bin_path.parent.mkdir(parents=True, exist_ok=True)

    if log_file_path is None:
        log_file_path = project_path / "unity_linux_build.log"

    if log_file_path.exists():
        log_file_path.unlink()

    _clean_stale_locks(project_path)

    from ..toolchain.unity_manager import UnityManager
    UnityManager.patch_bee_backend(unity_editor_path)

    unity_version = _get_project_unity_version(project_path)
    from .project_patcher import (
        clean_duplicate_package_assemblies,
        repair_tuple_collection_calls,
        sanitize_render_pipeline_package_apis,
        strip_generated_decompiled_artifacts,
    )
    with console.status("[cyan]Running pre-flight checks & offline C# validation...[/cyan]"):
        clean_duplicate_package_assemblies(project_path)
        sanitize_render_pipeline_package_apis(project_path, unity_version)
        strip_generated_decompiled_artifacts(project_path)
        repair_tuple_collection_calls(project_path)

        # Pre-flight verify that injected C# scripts compile offline against engine assemblies
        try:
            from ..toolchain.csharp_compiler import UnityCSharpCompiler
            _preflight_compiler = UnityCSharpCompiler.from_editor_path(unity_editor_path)
            if _preflight_compiler:
                _rt_res, _ed_res = _preflight_compiler.compile_project_injected_scripts(project_path, is_android=False)
                if not _rt_res.success:
                    raise UnityBuildError(f"Injected runtime C# script failed compilation:\n{_rt_res.summary()}")
                if _ed_res and not _ed_res.success:
                    raise UnityBuildError(f"Injected editor C# script failed compilation:\n{_ed_res.summary()}")
        except UnityBuildError:
            raise
        except Exception as _pf_exc:
            console.print(f"[dim]Pre-flight C# check skipped: {_pf_exc}[/dim]")

    # Collect plugin names from original game and project
    from ..desktop.stubs.stub_manager import StubManager
    stub_mgr = StubManager(output_bin_path.parent)
    detected_plugins: list[str] = []
    if original_data_dir:
        for p in original_data_dir.rglob("*.dll"):
            detected_plugins.append(p.name)
    for p in (project_path / "Assets").rglob("*.dll"):
        detected_plugins.append(p.name)

    # Pre-deploy Linux stubs into Assets/Plugins/x86_64
    proj_plugins_64 = project_path / "Assets" / "Plugins" / "x86_64"
    pre_actions = stub_mgr.deploy_linux_stubs(proj_plugins_64, detected_plugins)
    for act in pre_actions:
        console.print(f"[cyan][UAPorter][/cyan] {act} (project Assets/Plugins/x86_64)")

    game_data_dir = output_bin_path.parent / f"{output_bin_path.stem}_Data"

    # Pre-build: purge any stale data.unity3d so it cannot shadow compiled assets
    _purge_stale_data_unity3d(output_bin_path.parent, game_data_dir)

    cmd = [
        str(unity_editor_path),
        "-batchmode",
        "-nographics",
        "-buildTarget", "StandaloneLinux64",
        "-quit",
        "-projectPath", str(project_path),
        "-executeMethod", "UAPorter.Editor.PortBuilder.BuildLinux",
        "-logFile", str(log_file_path),
        "-linuxOutput", str(output_bin_path),
        "-disable-assembly-updater",
    ]

    # -projectImportWorkerCount and -assetServerUseLocal were introduced in Unity 2019.3
    if unity_version is None or unity_version >= UnityVersion(2019, 3, 0):
        import os
        cpu_workers = str(max(2, os.cpu_count() or 4))
        cmd.extend(["-projectImportWorkerCount", cpu_workers, "-assetServerUseLocal"])

    console.print(f"[bold cyan]Compiling native Linux Standalone (compiling OpenGL & Vulkan shaders)...[/bold cyan]")

    _run_build_with_self_healing(
        cmd, project_path, output_bin_path, log_file_path,
        "Linux", "Compiling Linux Standalone", original_data_dir,
    )

    # Post-build: ensure no stale data.unity3d was left behind or copied
    _purge_stale_data_unity3d(output_bin_path.parent, game_data_dir)

    # Post-deploy Linux stubs into build output Data/Plugins/
    if game_data_dir.is_dir():
        post_actions_64 = stub_mgr.deploy_linux_stubs(game_data_dir / "Plugins" / "x86_64", detected_plugins)
        post_actions_root = stub_mgr.deploy_linux_stubs(game_data_dir / "Plugins", detected_plugins)
        for act in set(post_actions_64 + post_actions_root):
            console.print(f"[cyan][UAPorter][/cyan] {act} (build output Plugins/)")

    console.print(f"[bold green]Linux Standalone built successfully at: {output_bin_path}[/bold green]")
    return output_bin_path
