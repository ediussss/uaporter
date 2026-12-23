"""Automated Unity Editor and Android module downloader and installer."""

from __future__ import annotations
from pathlib import Path
import os
import stat
import shutil
import tarfile
import subprocess
import struct
import httpx
from rich.console import Console
from rich.progress import Progress, BarColumn, TextColumn, DownloadColumn, TransferSpeedColumn

from ..core.models import UnityVersion
from .cache import CacheManager
from ..desktop.catalog import UnityPlayerCatalog

console = Console()
INSTALL_MARKER_NAME = ".uaporter_install_ok"


class UnityManager:
    """Manages downloading, extracting, and locating Unity Editor versions for Linux."""

    def __init__(self, cache_mgr: CacheManager | None = None):
        self.cache_mgr = cache_mgr or CacheManager()
        self.catalog = UnityPlayerCatalog(self.cache_mgr.cache_dir)
        self.editors_dir = self.cache_mgr.unity_dir

    @classmethod
    def verify_binary_integrity(cls, path: Path) -> tuple[bool, str]:
        """Validate binary file integrity for ELF (Linux), PE (Windows), or Mach-O (macOS)."""
        if not path.is_file():
            return False, "File not found"
        try:
            size = path.stat().st_size
        except OSError as e:
            return False, f"Cannot stat file: {e}"

        if size == 0:
            return False, "File is empty (0 bytes)"

        try:
            with open(path, "rb") as f:
                hdr = f.read(64)
        except OSError as e:
            return False, f"Cannot read file header: {e}"

        # Executable scripts (e.g. mock stubs in tests or wrapper scripts)
        if hdr.startswith(b"#!"):
            return True, "Executable script"

        if size < 64:
            return False, f"Binary file too small ({size} bytes)"

        # 1. ELF binaries (Linux)
        if hdr.startswith(b"\x7fELF"):
            ei_class = hdr[4]
            if ei_class == 2:  # 64-bit ELF
                e_shoff = struct.unpack_from("<Q", hdr, 40)[0]
                e_shentsize = struct.unpack_from("<H", hdr, 58)[0]
                e_shnum = struct.unpack_from("<H", hdr, 60)[0]
                min_expected = (e_shoff + (e_shentsize * e_shnum)) if e_shoff > 0 else 64
                if size < min_expected:
                    return False, f"Truncated 64-bit ELF (size {size} < expected {min_expected} bytes)"
                return True, "Valid 64-bit ELF binary"
            elif ei_class == 1:  # 32-bit ELF
                e_shoff = struct.unpack_from("<I", hdr, 32)[0]
                e_shentsize = struct.unpack_from("<H", hdr, 46)[0]
                e_shnum = struct.unpack_from("<H", hdr, 48)[0]
                min_expected = (e_shoff + (e_shentsize * e_shnum)) if e_shoff > 0 else 52
                if size < min_expected:
                    return False, f"Truncated 32-bit ELF (size {size} < expected {min_expected} bytes)"
                return True, "Valid 32-bit ELF binary"
            return False, f"Unsupported ELF class ({ei_class})"

        # 2. Windows PE binaries (.exe / .dll)
        if hdr.startswith(b"MZ"):
            e_lfanew = struct.unpack_from("<I", hdr, 60)[0] if size >= 64 else 0
            if size < e_lfanew + 4:
                return False, f"Truncated PE binary ({size} bytes)"
            return True, "Valid PE binary"

        # 3. macOS Mach-O binaries
        if hdr[:4] in (b"\xfe\xed\xfa\xce", b"\xfe\xed\xfa\xcf", b"\xce\xfa\xed\xfe", b"\xcf\xfa\xed\xfe", b"\xca\xfe\xba\xbe"):
            return True, "Valid Mach-O binary"

        if os.access(path, os.X_OK):
            return True, "Executable binary"

        return False, "Unrecognized binary format"

    @classmethod
    def verify_editor(cls, editor_path: Path, run_smoke: bool = False) -> tuple[bool, str]:
        """Verify that an editor executable is intact and optionally run a smoke test."""
        ok, reason = cls.verify_binary_integrity(editor_path)
        if not ok:
            return False, reason

        version_dir = editor_path.parents[1] if len(editor_path.parents) >= 2 else editor_path.parent
        marker_file = version_dir / INSTALL_MARKER_NAME

        if marker_file.is_file() and not run_smoke:
            return True, "Verified (marker present)"

        if run_smoke or (not marker_file.is_file() and ".uaporter" in str(version_dir)):
            from .env import get_unity_env
            try:
                res = subprocess.run(
                    [str(editor_path), "-batchmode", "-nographics", "-version"],
                    stdout=subprocess.PIPE,
                    stderr=subprocess.PIPE,
                    timeout=30.0,
                    env=get_unity_env(),
                )
                if res.returncode != 0:
                    err = res.stderr.decode("utf-8", errors="ignore").strip() or f"exit code {res.returncode}"
                    return False, f"Unity -version smoke test failed: {err}"
                if ".uaporter" in str(version_dir):
                    try:
                        marker_file.write_text(f"{editor_path.stat().st_size}\n", encoding="utf-8")
                    except OSError:
                        pass
            except subprocess.TimeoutExpired:
                return False, "Unity -version smoke test timed out after 30s"
            except Exception as e:
                return False, f"Unity smoke execution error: {e}"

        return True, "Verified"

    @classmethod
    def is_archive_valid(cls, archive_path: Path, deep_check: bool = False) -> bool:
        """Check if a downloaded archive (.tar.xz, .pkg, .zip) is structurally intact."""
        if not archive_path.is_file():
            return False
        try:
            size = archive_path.stat().st_size
        except OSError:
            return False
        if size < 1024:
            return False

        name = archive_path.name.lower()
        if name.endswith(".tar.xz"):
            try:
                with open(archive_path, "rb") as f:
                    header = f.read(6)
                if header != b"\xfd7zXZ\x00":
                    return False
                with open(archive_path, "rb") as f:
                    f.seek(-2, os.SEEK_END)
                    footer = f.read(2)
                if footer != b"YZ":
                    return False
            except OSError:
                return False

            if deep_check and shutil.which("xz"):
                try:
                    res = subprocess.run(
                        ["xz", "-t", "-T0", str(archive_path)],
                        stdout=subprocess.DEVNULL,
                        stderr=subprocess.DEVNULL,
                        timeout=60.0,
                    )
                    return res.returncode == 0
                except Exception:
                    return False
            return True

        elif name.endswith(".zip"):
            try:
                import zipfile
                with zipfile.ZipFile(archive_path, "r") as zf:
                    return zf.testzip() is None
            except Exception:
                return False

        return True

    def get_editor_path(self, version: UnityVersion) -> Path | None:
        """Return the path to the Unity binary if installed locally across Linux or Windows."""
        import platform
        ver_str = str(version)
        bin_name = "Unity.exe" if platform.system() == "Windows" else "Unity"
        
        # 1. Check in ~/.uaporter/unity/<version>/Editor/Unity(.exe)
        candidate = self.editors_dir / ver_str / "Editor" / bin_name
        if candidate.is_file():
            ok, reason = self.verify_editor(candidate)
            if ok:
                if platform.system() == "Windows" or os.access(candidate, os.X_OK):
                    self.patch_bee_backend(candidate)
                    return candidate
            else:
                console.print(f"[yellow]Notice: Managed Unity {version} at {candidate} is invalid ({reason}).[/yellow]")

        # 2. Check standard Unity Hub default path: ~/Unity/Hub/Editor/<version>/Editor/Unity(.exe)
        hub_path = Path.home() / "Unity" / "Hub" / "Editor" / ver_str / "Editor" / bin_name
        if hub_path.is_file():
            ok, _ = self.verify_binary_integrity(hub_path)
            if ok:
                if platform.system() == "Windows" or os.access(hub_path, os.X_OK):
                    self.patch_bee_backend(hub_path)
                    return hub_path

        # 3. Check Windows Program Files default path: C:\Program Files\Unity\Hub\Editor\<version>\Editor\Unity.exe
        if platform.system() == "Windows":
            for base in ["C:\\Program Files", "C:\\Program Files (x86)"]:
                p = Path(base) / "Unity" / "Hub" / "Editor" / ver_str / "Editor" / "Unity.exe"
                if p.is_file():
                    ok, _ = self.verify_binary_integrity(p)
                    if ok:
                        return p

        return None

    @staticmethod
    def patch_bee_backend(editor_path: Path) -> None:
        """Patch Unity's bee_backend on Linux to strip --stdin-canary which causes indefinite hangs."""
        import platform
        if platform.system() != "Linux":
            return

        bee_backend = editor_path.parent / "Data" / "bee_backend"
        bee_real = editor_path.parent / "Data" / "bee_backend_real"

        if bee_backend.is_file() and not bee_real.is_file():
            try:
                with open(bee_backend, "rb") as f:
                    header = f.read(2)
                if header != b"#!":
                    shutil.move(str(bee_backend), str(bee_real))
                    wrapper_content = (
                        "#!/bin/bash\n"
                        "args=()\n"
                        "for arg in \"$@\"; do\n"
                        "    if [ \"$arg\" != \"--stdin-canary\" ]; then\n"
                        "        args+=(\"$arg\")\n"
                        "    fi\n"
                        "done\n"
                        "exec \"${0}_real\" \"${args[@]}\"\n"
                    )
                    bee_backend.write_text(wrapper_content, encoding="utf-8")
                    st = os.stat(bee_backend)
                    os.chmod(bee_backend, st.st_mode | stat.S_IEXEC | stat.S_IXGRP | stat.S_IXOTH)
            except Exception:
                pass

    KNOWN_CHANGESETS = {
        "2019.2.6f1": "fe82a0e88406",
        "2019.3.0f6": "27ab2135bccf",
        "2019.3.15f1": "597fa5e3d7ea",
        "2019.4.40f1": "bf95f19e71e6",
        "2020.3.48f1": "1b97110ff716",
        "2021.3.45f1": "65b9319a3b68",
        "2022.3.50f1": "9c1b3f9453fa",
    }

    def find_changeset_online(self, version: str) -> str | None:
        """Query online changesets database if version is missing from KNOWN_CHANGESETS."""
        cache_file = self.cache_mgr.cache_dir / "unity_changesets.tsv"
        if cache_file.is_file():
            try:
                for line in cache_file.read_text(encoding="utf-8").splitlines():
                    parts = line.strip().split("\t")
                    if len(parts) >= 2 and parts[0] == version:
                        self.KNOWN_CHANGESETS[version] = parts[1]
                        return parts[1]
            except Exception:
                pass

        try:
            with httpx.Client(timeout=10.0, follow_redirects=True) as client:
                resp = client.get("https://raw.githubusercontent.com/mob-sakai/unity-changeset/gh_pages/db")
                if resp.status_code == 200:
                    text = resp.text
                    cache_file.write_text(text, encoding="utf-8")
                    for line in text.splitlines():
                        parts = line.strip().split("\t")
                        if len(parts) >= 2 and parts[0] == version:
                            self.KNOWN_CHANGESETS[version] = parts[1]
                            return parts[1]
        except Exception:
            pass

        return None

    def uninstall_editor(self, version: UnityVersion | str) -> bool:
        """Uninstall/delete an existing Unity Editor version from local cache to free disk space."""
        ver_str = str(version)
        target_dir = self.editors_dir / ver_str
        removed = False

        if target_dir.is_dir():
            shutil.rmtree(target_dir, ignore_errors=True)
            removed = True

        # Clean up any leftover cached archive for this version
        for ext in [".tar.xz", ".exe", ".pkg"]:
            archive = self.cache_mgr.cache_dir / f"Unity-{ver_str}{ext}"
            archive.unlink(missing_ok=True)
            android_pkg = self.cache_mgr.cache_dir / f"Unity-Android-{ver_str}{ext}"
            android_pkg.unlink(missing_ok=True)

        return removed

    def resolve_editor_download_url(self, version: UnityVersion) -> tuple[str, str | None] | None:
        """Find the Editor .tar.xz and Android module download URLs from the catalog or known changesets."""
        catalog_data = self.catalog.fetch_catalog()
        ver_str = str(version)

        for release in catalog_data.get("official", []):
            if release.get("version") == ver_str:
                editor_url = release.get("downloadUrl")
                android_url = None
                for mod in release.get("modules", []):
                    if mod.get("id") == "android":
                        android_url = mod.get("downloadUrl")
                return editor_url, android_url

        # Check known changesets fallback or dynamic lookup
        changeset = self.KNOWN_CHANGESETS.get(ver_str)
        if not changeset:
            changeset = self.find_changeset_online(ver_str)

        if changeset:
            import platform
            if platform.system() == "Windows":
                editor_url = f"https://download.unity3d.com/download_unity/{changeset}/Windows64EditorInstaller/UnitySetup64-{ver_str}.exe"
                android_url = f"https://download.unity3d.com/download_unity/{changeset}/TargetSupportInstaller/UnitySetup-Android-Support-for-Editor-{ver_str}.exe"
            else:
                editor_url = f"https://download.unity3d.com/download_unity/{changeset}/LinuxEditorInstaller/Unity.tar.xz"
                android_url = f"https://download.unity3d.com/download_unity/{changeset}/MacEditorTargetInstaller/UnitySetup-Android-Support-for-Editor-{ver_str}.pkg"
            return editor_url, android_url

        return None

    def resolve_linux_support_url(self, version: UnityVersion) -> str | None:
        """Find the Linux Standalone Support (Mono) installer URL for cross-compiling from Windows."""
        catalog_data = self.catalog.fetch_catalog()
        ver_str = str(version)

        for release in catalog_data.get("official", []):
            if release.get("version") == ver_str:
                for mod in release.get("modules", []):
                    if mod.get("id") in ("linux-mono", "linux"):
                        return mod.get("downloadUrl")

        changeset = self.KNOWN_CHANGESETS.get(ver_str) or self.find_changeset_online(ver_str)
        if changeset:
            return (
                f"https://download.unity3d.com/download_unity/{changeset}/"
                f"TargetSupportInstaller/UnitySetup-Linux-Mono-Support-for-Editor-{ver_str}.exe"
            )
        return None

    @staticmethod
    def _dir_size_bytes(path: Path) -> int:
        total = 0
        if not path.is_dir():
            return 0
        for root, _dirs, files in os.walk(path):
            for fname in files:
                try:
                    total += os.path.getsize(os.path.join(root, fname))
                except OSError:
                    pass
        return total

    @staticmethod
    def _run_windows_installer(installer_path: Path, nsis_dest: str) -> None:
        """Run a silent Unity NSIS installer on Windows, elevating via UAC on WinError 740."""
        import time
        from rich.progress import Progress, SpinnerColumn, TextColumn, TimeElapsedColumn

        args = ["/S", f"/D={nsis_dest}"]
        dest_path = Path(nsis_dest)

        def _wait_with_spinner(proc: subprocess.Popen, label: str) -> int:
            with Progress(
                SpinnerColumn(),
                TextColumn("[bold cyan]{task.description}[/bold cyan]"),
                TextColumn("[yellow]{task.fields[status]}[/yellow]"),
                TimeElapsedColumn(),
                console=console,
            ) as progress:
                task_id = progress.add_task(label, status="Starting...")
                while proc.poll() is None:
                    size_gb = UnityManager._dir_size_bytes(dest_path) / (1024 ** 3)
                    progress.update(task_id, status=f"{size_gb:.2f} GB on disk")
                    time.sleep(1.5)
                return proc.returncode

        try:
            proc = subprocess.Popen([str(installer_path), *args])
            rc = _wait_with_spinner(proc, f"Installing {installer_path.name}")
            if rc != 0:
                raise subprocess.CalledProcessError(rc, [str(installer_path), *args])
            return
        except OSError as exc:
            if getattr(exc, "winerror", None) != 740:
                raise

        console.print(
            "[yellow]Unity installer requires administrator privileges (UAC). "
            "Approve the Windows prompt to continue...[/yellow]"
        )
        # Escape single quotes for PowerShell single-quoted string literals.
        ps_exe = str(installer_path).replace("'", "''")
        ps_dest = nsis_dest.replace("'", "''")
        ps_cmd = (
            f"$p = Start-Process -FilePath '{ps_exe}' "
            f"-ArgumentList @('/S', '/D={ps_dest}') "
            f"-Verb RunAs -Wait -PassThru; "
            f"exit $p.ExitCode"
        )
        proc = subprocess.Popen(
            ["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-Command", ps_cmd],
        )
        rc = _wait_with_spinner(proc, f"Installing {installer_path.name} (elevated)")
        if rc != 0:
            raise RuntimeError(
                f"Elevated Unity installer '{installer_path.name}' failed or was cancelled "
                f"(exit code {rc})."
            )

    def install_editor(
        self,
        version: UnityVersion,
        include_android: bool = False,
        include_linux: bool = False,
    ) -> Path:
        """Download and extract Unity Editor and optionally Android/Linux support modules automatically."""
        existing = self.get_editor_path(version)
        if existing:
            existing_root = existing.parents[1] if len(existing.parents) >= 2 else existing.parent
            playback_dir = existing.parent / "Data" / "PlaybackEngines" / "AndroidPlayer"
            linux_playback_dir = existing.parent / "Data" / "PlaybackEngines" / "LinuxStandaloneSupport"
            target_dir = existing_root
        else:
            target_dir = self.editors_dir / str(version)
            playback_dir = target_dir / "Editor" / "Data" / "PlaybackEngines" / "AndroidPlayer"
            linux_playback_dir = target_dir / "Editor" / "Data" / "PlaybackEngines" / "LinuxStandaloneSupport"
        android_ok = (not include_android or playback_dir.is_dir())
        linux_ok = (not include_linux or linux_playback_dir.is_dir())
        if existing and android_ok and linux_ok:
            console.print(f"[green]Using existing Unity Editor {version} at: {existing}[/green]")
            return existing

        urls = self.resolve_editor_download_url(version)
        if not urls or not urls[0]:
            raise RuntimeError(
                f"Could not automatically locate a download URL for Unity {version}. "
                f"Please ensure this version exists in the Unity Linux Hub releases catalog."
            )

        editor_url, android_url = urls
        if not existing:
            target_dir = self.editors_dir / str(version)
        import platform
        is_windows = platform.system() == "Windows"
        bin_name = "Unity.exe" if is_windows else "Unity"

        # Check if target directory has a broken installation
        needs_editor = True
        editor_bin = target_dir / "Editor" / bin_name
        if editor_bin.is_file():
            ok, _ = self.verify_editor(editor_bin)
            if ok:
                needs_editor = False
            else:
                console.print(f"[yellow]Corrupted Unity {version} detected at {target_dir}. Cleaning up...[/yellow]")
                shutil.rmtree(target_dir, ignore_errors=True)

        if is_windows and editor_url.lower().endswith(".exe"):
            nsis_dest = str(target_dir).rstrip("\\/")
            installer_path = self.cache_mgr.cache_dir / f"Unity-{version}.exe"
            if needs_editor:
                if not installer_path.is_file() or not self.is_archive_valid(installer_path):
                    console.print(f"[bold cyan]Downloading Unity Editor {version} Windows installer...[/bold cyan]")
                    self._download_file(editor_url, installer_path)
                console.print(f"[bold cyan]Installing Unity Editor {version} to {target_dir}...[/bold cyan]")
                target_dir.mkdir(parents=True, exist_ok=True)
                self._run_windows_installer(installer_path, nsis_dest)
                ok, reason = self.verify_binary_integrity(editor_bin)
                if not ok:
                    raise RuntimeError(f"Installed Unity binary failed integrity check: {reason}")
                (target_dir / INSTALL_MARKER_NAME).write_text(f"{editor_bin.stat().st_size}\n", encoding="utf-8")

            if include_android and not playback_dir.is_dir() and android_url:
                android_exe = self.cache_mgr.cache_dir / f"Unity-Android-{version}.exe"
                if not android_exe.is_file() or not self.is_archive_valid(android_exe):
                    console.print(f"[bold cyan]Downloading Android Support Module for Unity {version}...[/bold cyan]")
                    self._download_file(android_url, android_exe)
                console.print("[bold cyan]Installing Android Module...[/bold cyan]")
                self._run_windows_installer(android_exe, nsis_dest)

            if include_linux and not linux_playback_dir.is_dir():
                linux_url = self.resolve_linux_support_url(version)
                if linux_url:
                    linux_exe = self.cache_mgr.cache_dir / f"Unity-Linux-{version}.exe"
                    if not linux_exe.is_file() or not self.is_archive_valid(linux_exe):
                        console.print(f"[bold cyan]Downloading Linux Build Support (Mono) for Unity {version}...[/bold cyan]")
                        self._download_file(linux_url, linux_exe)
                    console.print("[bold cyan]Installing Linux Build Support Module...[/bold cyan]")
                    self._run_windows_installer(linux_exe, nsis_dest)

            if editor_bin.is_file():
                console.print(f"[bold green]Unity {version} configured successfully![/bold green]")
                return editor_bin
            raise RuntimeError(f"Unity executable not found after installing to {target_dir}")

        archive_path = self.cache_mgr.cache_dir / f"Unity-{version}.tar.xz"

        if needs_editor:
            # 1. Download Editor if missing or invalid in cache
            if not archive_path.is_file() or not self.is_archive_valid(archive_path):
                if archive_path.is_file():
                    console.print(f"[yellow]Cached archive for Unity {version} is corrupted; re-downloading...[/yellow]")
                    archive_path.unlink(missing_ok=True)
                console.print(f"[bold cyan]Downloading Unity Editor {version} (~1-2 GB)...[/bold cyan]")
                self._download_file(editor_url, archive_path)
            else:
                console.print(f"[green]Using verified cached archive for Unity {version}: {archive_path.name}[/green]")

            # 2. Extract into isolated staging directory
            staging_dir = self.editors_dir / f".staging-{version}-{os.getpid()}"
            if staging_dir.exists():
                shutil.rmtree(staging_dir, ignore_errors=True)
            staging_dir.mkdir(parents=True, exist_ok=True)

            try:
                console.print(f"[bold cyan]Extracting Unity Editor to {target_dir}...[/bold cyan]")
                self._extract_tar_xz(archive_path, staging_dir)
                staging_bin = staging_dir / "Editor" / "Unity"
                if not staging_bin.is_file():
                    raise RuntimeError(f"Unity executable not found in extracted archive at: {staging_bin}")

                st = os.stat(staging_bin)
                os.chmod(staging_bin, st.st_mode | stat.S_IEXEC | stat.S_IXGRP | stat.S_IXOTH)
                self.patch_bee_backend(staging_bin)

                # Verify extracted binary integrity
                ok, reason = self.verify_binary_integrity(staging_bin)
                if not ok:
                    raise RuntimeError(f"Extracted Unity binary failed integrity check: {reason}")

                # Download & extract Android module into staging if requested
                if include_android and android_url:
                    staging_playback = staging_dir / "Editor" / "Data" / "PlaybackEngines" / "AndroidPlayer"
                    ext = ".pkg" if android_url.endswith(".pkg") else ".tar.xz"
                    android_pkg = self.cache_mgr.cache_dir / f"Unity-Android-{version}{ext}"
                    if not android_pkg.is_file() or not self.is_archive_valid(android_pkg):
                        console.print(f"[bold cyan]Downloading Android Support Module for Unity {version}...[/bold cyan]")
                        self._download_file(android_url, android_pkg)
                    console.print(f"[bold cyan]Extracting Android Module...[/bold cyan]")
                    self._extract_android_module(android_pkg, staging_playback)

                # Write install marker into staging
                marker_file = staging_dir / INSTALL_MARKER_NAME
                marker_file.write_text(f"{staging_bin.stat().st_size}\n", encoding="utf-8")

                # Atomic swap into target_dir
                if target_dir.exists():
                    shutil.rmtree(target_dir, ignore_errors=True)
                staging_dir.replace(target_dir)

            finally:
                if staging_dir.exists():
                    shutil.rmtree(staging_dir, ignore_errors=True)

        elif include_android and not playback_dir.is_dir() and android_url:
            # Editor already exists and is healthy; just add Android support
            ext = ".pkg" if android_url.endswith(".pkg") else ".tar.xz"
            android_pkg = self.cache_mgr.cache_dir / f"Unity-Android-{version}{ext}"
            if not android_pkg.is_file() or not self.is_archive_valid(android_pkg):
                console.print(f"[bold cyan]Downloading Android Support Module for Unity {version}...[/bold cyan]")
                self._download_file(android_url, android_pkg)
            console.print(f"[bold cyan]Extracting Android Module...[/bold cyan]")
            self._extract_android_module(android_pkg, playback_dir)

        editor_bin = target_dir / "Editor" / "Unity"
        if editor_bin.is_file():
            st = os.stat(editor_bin)
            os.chmod(editor_bin, st.st_mode | stat.S_IEXEC | stat.S_IXGRP | stat.S_IXOTH)
            self.patch_bee_backend(editor_bin)
            console.print(f"[bold green]Unity {version} configured successfully![/bold green]")
            return editor_bin

        raise RuntimeError(f"Unity executable not found after extracting {target_dir}")

    def _extract_android_module(self, archive: Path, dest_android_player_dir: Path) -> None:
        """Extract Android playback engine module (supports .tar.xz and .pkg formats)."""
        dest_android_player_dir.mkdir(parents=True, exist_ok=True)
        if archive.name.endswith(".pkg"):
            seven_zip = shutil.which("7z") or shutil.which("7zz")
            bsdtar = shutil.which("bsdtar")
            if not seven_zip or not bsdtar:
                missing = []
                if not seven_zip:
                    missing.append("7z (p7zip-full)")
                if not bsdtar:
                    missing.append("bsdtar (libarchive-tools)")
                raise RuntimeError(
                    f"Extracting Unity .pkg Android module requires {', '.join(missing)}. "
                    "Install them and retry."
                )
            tmp_extract = archive.parent / "pkg_temp"
            tmp_extract.mkdir(parents=True, exist_ok=True)
            try:
                subprocess.run([seven_zip, "e", str(archive), "TargetSupport.pkg.tmp/Payload", f"-o{tmp_extract}", "-y"], check=True, stdout=subprocess.DEVNULL)
                payload_file = tmp_extract / "Payload"
                if payload_file.is_file():
                    subprocess.run([bsdtar, "-xf", str(payload_file), "-C", str(dest_android_player_dir)], check=True)
            finally:
                shutil.rmtree(tmp_extract, ignore_errors=True)
        else:
            self._extract_tar_xz(archive, dest_android_player_dir.parent)

    def _download_file(self, url: str, dest: Path) -> None:
        """Stream download file with Rich progress bar to a .part file, then atomically rename."""
        dest.parent.mkdir(parents=True, exist_ok=True)
        part_path = dest.with_name(f"{dest.name}.part")
        if part_path.exists():
            part_path.unlink(missing_ok=True)

        try:
            with httpx.stream("GET", url, follow_redirects=True, timeout=300.0) as response:
                response.raise_for_status()
                total = int(response.headers.get("content-length", 0))

                with Progress(
                    TextColumn("[progress.description]{task.description}"),
                    BarColumn(),
                    DownloadColumn(),
                    TransferSpeedColumn(),
                ) as progress:
                    task = progress.add_task(f"Downloading {dest.name}", total=total)
                    with open(part_path, "wb") as f:
                        for chunk in response.iter_bytes(chunk_size=1024 * 64):
                            f.write(chunk)
                            progress.update(task, advance=len(chunk))

            if total > 0 and part_path.stat().st_size != total:
                raise IOError(f"Incomplete download: expected {total} bytes, got {part_path.stat().st_size}")

            part_path.replace(dest)
        finally:
            if part_path.exists():
                part_path.unlink(missing_ok=True)

    def _extract_tar_xz(self, archive: Path, dest_dir: Path) -> None:
        """Extract tar.xz archive."""
        # Use system tar if available for speed, otherwise tarfile
        if shutil.which("tar"):
            subprocess.run(["tar", "-xf", str(archive), "-C", str(dest_dir)], check=True)
        else:
            with tarfile.open(archive, "r:*") as tar:
                tar.extractall(dest_dir)
