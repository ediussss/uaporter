"""Desktop Linux player swapper."""

from __future__ import annotations
from pathlib import Path
import shutil
import os
import tarfile
import httpx
from rich.console import Console

from ..core.models import ScanReport, UnityVersion
from .catalog import UnityPlayerCatalog
from .steamdeck import generate_gamescope_wrapper, generate_desktop_entry
from .stubs.stub_manager import StubManager

console = Console()


LINUX_PLAYER_VARIATIONS = [
    "linux64_player_nondevelopment_mono",
    "linux64_withgfx_nondevelopment_mono",
    "linux64_nondevelopment_mono",
    "linux64_player_development_mono",
    "linux64_withgfx_development_mono",
    "linux64_development_mono",
]


def find_local_linux_player(unity_version: UnityVersion | str) -> tuple[Path, Path] | None:
    """Find local LinuxPlayer binary and variation directory.

    Returns (linux_player_binary, variation_dir) or None if not found.
    """
    ver_str = str(unity_version)
    search_dirs: list[Path] = [
        Path.home() / ".uaporter" / "unity" / ver_str / "Editor" / "Data" / "PlaybackEngines" / "LinuxStandaloneSupport" / "Variations",
        Path.home() / ".uaporter" / "unity" / ver_str / "Data" / "PlaybackEngines" / "LinuxStandaloneSupport" / "Variations",
    ]

    try:
        from ..toolchain.hub_bridge import UnityHubBridge
        major_minor = None
        if isinstance(unity_version, UnityVersion):
            major_minor = f"{unity_version.major}.{unity_version.minor}"
        elif "." in ver_str:
            parts = ver_str.split(".")
            if len(parts) >= 2:
                major_minor = f"{parts[0]}.{parts[1]}"

        for hub_ver, hub_exec in UnityHubBridge.get_installed_editors():
            matches = (ver_str in hub_ver or hub_ver in ver_str)
            if not matches and major_minor and hub_ver.startswith(major_minor):
                matches = True
            if matches:
                search_dirs.extend([
                    hub_exec.parent / "Data" / "PlaybackEngines" / "LinuxStandaloneSupport" / "Variations",
                    hub_exec.parent.parent / "Data" / "PlaybackEngines" / "LinuxStandaloneSupport" / "Variations",
                    hub_exec.parent / "PlaybackEngines" / "LinuxStandaloneSupport" / "Variations",
                ])
    except Exception:
        pass

    for variations_dir in search_dirs:
        if not variations_dir.is_dir():
            continue
        for var_name in LINUX_PLAYER_VARIATIONS:
            candidate = variations_dir / var_name / "LinuxPlayer"
            if candidate.is_file():
                return candidate, candidate.parent
        for candidate in variations_dir.glob("*/LinuxPlayer"):
            if candidate.is_file():
                return candidate, candidate.parent

    return None


def swap_to_linux(
    report: ScanReport,
    output_dir: Path,
    player_archive_path: Path | None = None,
    allow_stub: bool = False,
) -> Path:
    """Port a Windows Unity Mono game to Linux Standalone player."""
    if not report.unity_version:
        raise ValueError("Cannot swap player: Unity engine version is unknown.")

    if not report.data_dir or not report.data_dir.exists():
        raise FileNotFoundError(f"Data directory not found: {report.data_dir}")

    # 1. Pre-verify player binary availability BEFORE copying any game assets
    local_playback: tuple[Path, Path] | None = None
    archive_to_extract: Path | None = None
    cleanup_downloaded_archive = False
    use_stub = False

    if player_archive_path and player_archive_path.exists():
        archive_to_extract = player_archive_path
    else:
        local_playback = find_local_linux_player(report.unity_version)
        if local_playback is None:
            # Resolve and download matching Linux player support archive
            catalog = UnityPlayerCatalog()
            player_url = catalog.resolve_linux_player_download(report.unity_version)
            if player_url:
                console.print(f"[cyan]Downloading matching Linux player for Unity {report.unity_version}...[/cyan]")
                cache_mgr = Path.home() / ".uaporter" / "cache"
                cache_mgr.mkdir(parents=True, exist_ok=True)
                dl_archive = cache_mgr / f"LinuxPlayer-{report.unity_version}.tar.xz"
                with httpx.stream("GET", player_url, follow_redirects=True, timeout=120.0) as resp:
                    resp.raise_for_status()
                    with open(dl_archive, "wb") as f:
                        for chunk in resp.iter_bytes():
                            f.write(chunk)
                archive_to_extract = dl_archive
                cleanup_downloaded_archive = True
            elif allow_stub:
                use_stub = True
            else:
                raise RuntimeError(
                    f"No pre-compiled Linux Standalone player binary found locally or in download catalog for Unity {report.unity_version}."
                )

    output_dir = output_dir.resolve()
    output_dir_existed = output_dir.exists()
    dest_data_dir = output_dir / report.data_dir.name
    dest_data_dir_existed = dest_data_dir.exists()
    created_paths: list[Path] = []

    try:
        output_dir.mkdir(parents=True, exist_ok=True)

        # 2. Copy game Data directory
        with console.status(f"[cyan]Copying {report.data_dir.name}...[/cyan]"):
            if dest_data_dir.exists():
                shutil.rmtree(dest_data_dir)
            shutil.copytree(report.data_dir, dest_data_dir)
        created_paths.append(dest_data_dir)

        # 3. Copy any non-data files (e.g. streaming assets or subdirs, excluding windows exe)
        for item in report.game_path.iterdir():
            if item.is_file() and item.suffix.lower() not in [".exe", ".dll", ".pdb"]:
                dest_file = output_dir / item.name
                shutil.copy2(item, dest_file)
                created_paths.append(dest_file)

        # 4. Handle player binary
        linux_bin_name = f"{report.game_name}.x86_64"
        dest_binary = output_dir / linux_bin_name
        created_paths.append(dest_binary)

        variation_dir: Path | None = None
        if local_playback is not None:
            local_bin, variation_dir = local_playback
            console.print(f"[cyan]Using version-matched native Linux player: {local_bin.name}...[/cyan]")
            shutil.copy2(local_bin, dest_binary)
            os.chmod(dest_binary, 0o755)
            # In Unity 2019.3+, the executable dynamically links against UnityPlayer.so
            player_so = variation_dir / "UnityPlayer.so"
            if player_so.is_file():
                so_dest = output_dir / "UnityPlayer.so"
                shutil.copy2(player_so, so_dest)
                created_paths.append(so_dest)
        elif archive_to_extract:
            _extract_player_binary(archive_to_extract, dest_binary)
            if not dest_binary.exists():
                raise RuntimeError(
                    f"LinuxPlayer binary was not found in downloaded archive {archive_to_extract.name}."
                )
            if (output_dir / "UnityPlayer.so").exists():
                created_paths.append(output_dir / "UnityPlayer.so")
            if cleanup_downloaded_archive:
                archive_to_extract.unlink(missing_ok=True)
        elif use_stub:
            if not dest_binary.exists():
                with open(dest_binary, "wb") as f:
                    f.write(b"#!/bin/sh\necho 'Unity Linux Player'\n")
                os.chmod(dest_binary, 0o755)

        # 5. Bundle native Linux Mono runtime & helper plugins if present in variation
        if variation_dir and variation_dir.is_dir():
            # Copy MonoBleedingEdge for Mono builds
            var_data = variation_dir / "Data"
            var_mono = (var_data / "MonoBleedingEdge") if (var_data / "MonoBleedingEdge").is_dir() else (variation_dir / "MonoBleedingEdge")
            if var_mono.is_dir():
                dest_mono = dest_data_dir / "MonoBleedingEdge"
                if dest_mono.exists():
                    shutil.rmtree(dest_mono)
                shutil.copytree(var_mono, dest_mono)

            # Copy ScreenSelector.so if present
            var_screen_selector = var_data / "Plugins" / "x86_64" / "ScreenSelector.so"
            if not var_screen_selector.is_file():
                var_screen_selector = variation_dir / "Plugins" / "x86_64" / "ScreenSelector.so"
            if var_screen_selector.is_file():
                dest_plugins_dir = dest_data_dir / "Plugins" / "x86_64"
                dest_plugins_dir.mkdir(parents=True, exist_ok=True)
                shutil.copy2(var_screen_selector, dest_plugins_dir / "ScreenSelector.so")

        # 6. Apply plugin stubs / removals
        stubber = StubManager(output_dir)
        stubber.apply_stubs(report.plugins)

        # 7. Patch graphics APIs in globalgamemanagers (enable OpenGL Core 17 and Vulkan 21)
        patch_graphics_apis(dest_data_dir)

        # 8. Inject Linux shaders if shader cache is available
        if report.unity_version:
            injected = inject_linux_shaders(dest_data_dir, str(report.unity_version))
            if injected > 0:
                console.print(f"[green]✓ Injected {injected} compiled OpenGL/Vulkan shaders into game assets.[/green]")

        # 9. Generate Steam Deck & Linux wrappers
        w = generate_gamescope_wrapper(output_dir, linux_bin_name)
        created_paths.append(w)
        d = generate_desktop_entry(output_dir, report.game_name, dest_binary)
        created_paths.append(d)

        return output_dir
    except Exception:
        # Roll back on error to avoid leaving half-copied or invalid files
        if cleanup_downloaded_archive and archive_to_extract and archive_to_extract.exists():
            archive_to_extract.unlink(missing_ok=True)
        if not output_dir_existed:
            shutil.rmtree(output_dir, ignore_errors=True)
        else:
            if not dest_data_dir_existed and dest_data_dir.exists():
                shutil.rmtree(dest_data_dir, ignore_errors=True)
            for p in created_paths:
                if p.is_file() or p.is_symlink():
                    p.unlink(missing_ok=True)
                elif p.is_dir() and p != output_dir:
                    shutil.rmtree(p, ignore_errors=True)
        raise


def patch_graphics_apis(data_dir: Path, apis: list[int] | None = None) -> bool:
    """Patch globalgamemanagers to ensure Linux graphics APIs (OpenGL Core 17, Vulkan 21) are enabled."""
    if apis is None:
        apis = [17, 21]
    ggm_path = data_dir / "globalgamemanagers"
    if not ggm_path.is_file():
        return False

    try:
        import UnityPy
        env = UnityPy.load(str(ggm_path))
        modified = False
        for obj in env.objects:
            if obj.type.name == "BuildSettings":
                tree = obj.read_typetree()
                if "m_GraphicsAPIs" in tree:
                    tree["m_GraphicsAPIs"] = apis
                    obj.save_typetree(tree)
                    modified = True
                    break
        if modified:
            with open(ggm_path, "wb") as f:
                f.write(env.file.save())
            return True
    except Exception:
        pass
    return False


def inject_linux_shaders(data_dir: Path, unity_version: str) -> int:
    """Inject compiled OpenGL Core and Vulkan shader assets from cache into data directory."""
    cache_dir = Path.home() / ".uaporter" / "shader_cache" / str(unity_version)
    editor_builtin = Path.home() / ".uaporter" / "unity" / str(unity_version) / "Editor" / "Data" / "Resources" / "unity_builtin_extra"

    if not cache_dir.is_dir() and not editor_builtin.is_file():
        return 0

    injected_count = 0
    try:
        builtin_extra = cache_dir / "unity_builtin_extra" if cache_dir.is_dir() else None
        if not builtin_extra or not builtin_extra.is_file():
            if editor_builtin.is_file():
                builtin_extra = editor_builtin

        if builtin_extra and builtin_extra.is_file():
            res_dir = data_dir / "Resources"
            res_dir.mkdir(parents=True, exist_ok=True)
            shutil.copy2(builtin_extra, res_dir / "unity_builtin_extra")
            injected_count += 1

        if cache_dir.is_dir():
            for cache_asset in cache_dir.glob("*.assets"):
                target_asset = data_dir / cache_asset.name
                if target_asset.exists():
                    shutil.copy2(cache_asset, target_asset)
                    injected_count += 1
    except Exception:
        pass

    return injected_count


def _extract_player_binary(archive_path: Path, dest_binary: Path) -> None:
    """Extract LinuxPlayer binary and UnityPlayer.so from Unity Linux support tar.xz."""
    if archive_path.name.endswith(".tar.xz") or archive_path.name.endswith(".tar.gz"):
        with tarfile.open(archive_path, "r:*") as tar:
            for member in tar.getmembers():
                if member.name.endswith("LinuxPlayer"):
                    f = tar.extractfile(member)
                    if f:
                        dest_binary.write_bytes(f.read())
                        os.chmod(dest_binary, 0o755)
                elif member.name.endswith("UnityPlayer.so"):
                    f = tar.extractfile(member)
                    if f:
                        (dest_binary.parent / "UnityPlayer.so").write_bytes(f.read())
