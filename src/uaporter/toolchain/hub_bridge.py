"""Bridge to Unity Hub CLI and installations."""

from __future__ import annotations
from pathlib import Path
import os
import platform
import shutil
import subprocess
from ..core.models import UnityVersion


class UnityHubBridge:
    """Discovers Unity Hub, lists installed editors, and launches builds with user's active Hub session."""

    @staticmethod
    def install_hub(console=None) -> Path | None:
        """Download and install Unity Hub automatically on Windows or Linux."""
        import httpx
        from rich.console import Console
        from .cache import CacheManager

        c = console or Console()
        existing = UnityHubBridge.find_hub_binary()
        if existing:
            return existing

        system = platform.system()
        if system == "Windows":
            from rich.progress import Progress, BarColumn, DownloadColumn, SpinnerColumn, TextColumn, TimeElapsedColumn, TransferSpeedColumn

            url = "https://public-cdn.cloud.unity3d.com/hub/prod/UnityHubSetup-x64.exe"
            cache_mgr = CacheManager()
            installer = cache_mgr.cache_dir / "UnityHubSetup-x64.exe"
            part = installer.with_name(f"{installer.name}.part")
            try:
                with httpx.stream("GET", url, follow_redirects=True, timeout=180.0) as resp:
                    resp.raise_for_status()
                    total = int(resp.headers.get("content-length", 0))
                    with Progress(
                        TextColumn("[bold cyan]{task.description}[/bold cyan]"),
                        BarColumn(),
                        DownloadColumn(),
                        TransferSpeedColumn(),
                        console=c,
                    ) as progress:
                        task = progress.add_task("Downloading Unity Hub", total=total)
                        with open(part, "wb") as f:
                            for chunk in resp.iter_bytes(chunk_size=1024 * 64):
                                f.write(chunk)
                                progress.update(task, advance=len(chunk))
                part.replace(installer)
            finally:
                if part.exists():
                    part.unlink(missing_ok=True)

            with Progress(
                SpinnerColumn(),
                TextColumn("[bold cyan]{task.description}[/bold cyan]"),
                TimeElapsedColumn(),
                console=c,
            ) as progress:
                progress.add_task("Installing Unity Hub silently...")
                try:
                    subprocess.run([str(installer), "/S"], check=True)
                except OSError as exc:
                    if getattr(exc, "winerror", None) != 740:
                        raise
                    progress.stop()
                    c.print("[yellow]Unity Hub installer requires administrator approval (UAC)...[/yellow]")
                    ps_exe = str(installer).replace("'", "''")
                    ps_cmd = (
                        f"$p = Start-Process -FilePath '{ps_exe}' -ArgumentList @('/S') "
                        f"-Verb RunAs -Wait -PassThru; exit $p.ExitCode"
                    )
                    with c.status("[bold cyan]Waiting for elevated Unity Hub installer...[/bold cyan]"):
                        res = subprocess.run(
                            ["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-Command", ps_cmd],
                            check=False,
                        )
                    if res.returncode != 0:
                        raise RuntimeError(f"Unity Hub installer failed or was cancelled (exit code {res.returncode}).")
            return UnityHubBridge.find_hub_binary()

        if system == "Linux":
            if shutil.which("flatpak"):
                c.print("[bold cyan]Installing Unity Hub via Flatpak...[/bold cyan]")
                res = subprocess.run(
                    ["flatpak", "install", "-y", "--user", "flathub", "com.unity.UnityHub"],
                    check=False,
                )
                if res.returncode == 0:
                    return UnityHubBridge.find_hub_binary()
            if shutil.which("apt-get") and shutil.which("curl"):
                c.print("[bold cyan]Installing Unity Hub via official Unity apt repository...[/bold cyan]")
                shell_cmd = (
                    "sudo sh -c '"
                    "install -d -m 0755 /etc/apt/keyrings && "
                    "curl -fsSL https://hub.unity3d.com/linux/keys/public | gpg --dearmor -o /etc/apt/keyrings/unityhub.gpg && "
                    "echo \"deb [signed-by=/etc/apt/keyrings/unityhub.gpg] https://hub.unity3d.com/linux/repos/deb stable main\" "
                    "> /etc/apt/sources.list.d/unityhub.list && "
                    "apt-get update && apt-get install -y unityhub'"
                )
                res = subprocess.run(["sh", "-c", shell_cmd], check=False)
                if res.returncode == 0:
                    return UnityHubBridge.find_hub_binary()
            c.print(
                "[yellow]Could not auto-install Unity Hub on this Linux distribution. "
                "Please install it from https://unity.com/download (or via Flatpak: com.unity.UnityHub).[/yellow]"
            )
            return None

        return None

    @staticmethod
    def find_hub_binary() -> Path | None:
        """Locate unityhub / Unity Hub executable on Linux, Windows, or Mac."""
        system = platform.system()

        # 1. PATH search
        for name in ["unityhub", "unity-hub", "UnityHub.exe"]:
            p = shutil.which(name)
            if p:
                return Path(p)

        # 2. Standard Linux paths
        if system == "Linux":
            candidates = [
                Path.home() / "Applications" / "UnityHub.AppImage",
                Path.home() / ".local" / "bin" / "unityhub",
                Path("/usr/bin/unityhub"),
                Path("/opt/unityhub/unityhub"),
                Path.home() / ".local" / "share" / "flatpak" / "exports" / "bin" / "com.unity.UnityHub",
                Path("/var/lib/flatpak/exports/bin/com.unity.UnityHub"),
            ]
            for c in candidates:
                if c.is_file() and os.access(c, os.X_OK):
                    return c

        # 3. Standard Windows paths
        elif system == "Windows":
            candidates = [
                Path("C:\\Program Files\\Unity Hub\\Unity Hub.exe"),
                Path("C:\\Program Files (x86)\\Unity Hub\\Unity Hub.exe"),
                Path(os.environ.get("LOCALAPPDATA", "")) / "Programs" / "Unity Hub" / "Unity Hub.exe",
            ]
            for c in candidates:
                if c.is_file():
                    return c

        # 4. Standard macOS paths
        elif system == "Darwin":
            mac_p = Path("/Applications/Unity Hub.app/Contents/MacOS/Unity Hub")
            if mac_p.is_file():
                return mac_p

        return None

    @staticmethod
    def _discover_hub_config_editors(system: str, bin_name: str) -> tuple[list[Path], list[tuple[str, Path]]]:
        """Read Unity Hub secondaryInstallPath.json and editors-v2.json for custom install drives."""
        import json

        extra_dirs: list[Path] = []
        extra_editors: list[tuple[str, Path]] = []

        if system == "Windows":
            appdata = os.environ.get("APPDATA", "")
            hub_cfg_dirs = [Path(appdata) / "UnityHub"] if appdata else []
        elif system == "Darwin":
            hub_cfg_dirs = [Path.home() / "Library" / "Application Support" / "UnityHub"]
        else:
            hub_cfg_dirs = [Path.home() / ".config" / "UnityHub"]

        for cfg_dir in hub_cfg_dirs:
            sec_file = cfg_dir / "secondaryInstallPath.json"
            if sec_file.is_file():
                try:
                    raw = json.loads(sec_file.read_text(encoding="utf-8"))
                    if isinstance(raw, str) and raw.strip():
                        extra_dirs.append(Path(raw.strip()))
                except (OSError, json.JSONDecodeError):
                    pass

            editors_v2 = cfg_dir / "editors-v2.json"
            if editors_v2.is_file():
                try:
                    data = json.loads(editors_v2.read_text(encoding="utf-8"))
                    entries = data.get("data", []) if isinstance(data, dict) else []
                    for entry in entries:
                        if not isinstance(entry, dict):
                            continue
                        ver = entry.get("version")
                        locs = entry.get("location")
                        if not ver or not locs:
                            continue
                        if isinstance(locs, str):
                            locs = [locs]
                        for loc in locs:
                            p = Path(loc)
                            if p.is_file() and p.name.lower() == bin_name.lower():
                                extra_editors.append((str(ver), p))
                except (OSError, json.JSONDecodeError):
                    pass

        return extra_dirs, extra_editors

    @staticmethod
    def get_installed_editors() -> list[tuple[str, Path]]:
        """List editors registered with Unity Hub or found in Hub directories."""
        editors: list[tuple[str, Path]] = []
        seen_paths: set[Path] = set()
        system = platform.system()
        bin_name = "Unity.exe" if system == "Windows" else "Unity"

        search_dirs = [
            Path.home() / "Unity" / "Hub" / "Editor",
            Path.home() / ".uaporter" / "unity",
        ]
        if system == "Windows":
            search_dirs.extend([
                Path("C:\\Program Files\\Unity\\Hub\\Editor"),
                Path("C:\\Program Files (x86)\\Unity\\Hub\\Editor"),
            ])
        elif system == "Darwin":
            search_dirs.append(Path("/Applications/Unity/Hub/Editor"))

        extra_dirs, extra_editors = UnityHubBridge._discover_hub_config_editors(system, bin_name)
        search_dirs.extend(extra_dirs)

        # Also honor user-configured custom_unity_path from ~/.uaporter/config.yaml
        try:
            from ..core.config import UserConfig
            custom = UserConfig.load().custom_unity_path.strip()
            if custom:
                cp = Path(custom)
                if cp.is_file() and cp.name.lower() == bin_name.lower():
                    ver_guess = cp.parents[1].name if len(cp.parents) >= 2 else cp.parent.name
                    extra_editors.append((ver_guess, cp))
                elif cp.is_dir():
                    search_dirs.append(cp)
        except Exception:
            pass

        from .unity_manager import UnityManager

        def _register(ver_name: str, editor_bin: Path) -> None:
            resolved = editor_bin.resolve()
            if resolved in seen_paths or not editor_bin.is_file():
                return
            ok, _ = UnityManager.verify_binary_integrity(editor_bin)
            if ok:
                seen_paths.add(resolved)
                editors.append((ver_name, editor_bin))

        for ver_name, editor_bin in extra_editors:
            _register(ver_name, editor_bin)

        for s_dir in search_dirs:
            if not s_dir.is_dir():
                continue
            for ver_dir in s_dir.iterdir():
                if not ver_dir.is_dir():
                    continue
                _register(ver_dir.name, ver_dir / "Editor" / bin_name)

        return editors

    @staticmethod
    def find_exact_editor(target_version: UnityVersion) -> Path | None:
        """Find an exact version match among installed editors."""
        editors = UnityHubBridge.get_installed_editors()
        target_str = str(target_version)
        for ver_str, path in editors:
            if ver_str == target_str:
                return path
        return None

    @staticmethod
    def find_best_installed_editor(target_version: UnityVersion) -> tuple[str, Path] | None:
        """Find the best installed Editor returning (version_string, path)."""
        editors = UnityHubBridge.get_installed_editors()
        if not editors:
            return None

        target_str = str(target_version)
        major_minor = f"{target_version.major}.{target_version.minor}"

        # 1. Exact match (e.g. 2019.2.6f1)
        for ver_str, path in editors:
            if ver_str == target_str:
                return ver_str, path

        # 2. Same major.minor (e.g. 2019.2.x)
        for ver_str, path in editors:
            if ver_str.startswith(major_minor):
                return ver_str, path

        # 3. Same major (e.g. 2019.x)
        for ver_str, path in editors:
            if ver_str.startswith(str(target_version.major)):
                return ver_str, path

        # 4. Fallback to any installed editor
        return editors[0][0], editors[0][1]
