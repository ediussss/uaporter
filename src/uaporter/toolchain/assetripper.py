"""AssetRipper manager and orchestrator (supports v2.x headless web API and legacy v0.3.4 CLI)."""

from __future__ import annotations
from pathlib import Path
import os
import platform
import shutil
import socket
import stat
import subprocess
import tarfile
import threading
import time
import zipfile
import httpx
from rich.console import Console

from .cache import CacheManager

console = Console()

ASSETRIPPER_VERSION = "2.0.0"
ASSETRIPPER_BASE_URL = f"https://github.com/AssetRipper/AssetRipper/releases/download/{ASSETRIPPER_VERSION}/"
ASSETRIPPER_LEGACY_BASE_URL = "https://github.com/AssetRipper/AssetRipper/releases/download/0.3.4.0/"


def _find_free_port() -> int:
    """Bind an ephemeral localhost port and return it."""
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.bind(("127.0.0.1", 0))
        return int(s.getsockname()[1])


def _is_web_api_binary(binary_path: Path) -> bool:
    """Return True when the AssetRipper executable uses the v1+/v2+ web API backend."""
    return "gui" in binary_path.name.lower()


def _has_exported_assets(root: Path) -> bool:
    """Return True if an exported Unity Assets directory exists under root."""
    if not root.is_dir():
        return False
    if (root / "Assets").is_dir():
        return True
    if (root / "ExportedProject" / "Assets").is_dir():
        return True
    return any(p.is_dir() for p in root.glob("*/Assets"))


class AssetRipperManager:
    """Manages downloading, caching, and executing AssetRipper across Linux and Windows."""

    def __init__(self, cache_mgr: CacheManager | None = None, legacy: bool = False):
        self.cache_mgr = cache_mgr or CacheManager()
        self.legacy = legacy
        self.ripper_dir = self.cache_mgr.get_assetripper_dir()
        if legacy:
            bin_name = "AssetRipper.exe" if platform.system() == "Windows" else "AssetRipper"
        else:
            bin_name = "AssetRipper.GUI.Free.exe" if platform.system() == "Windows" else "AssetRipper.GUI.Free"
        self.binary_path = self.ripper_dir / bin_name
        self.last_log_path: Path | None = None
        self.last_error_summary: str = ""

    @property
    def backend_mode(self) -> str:
        return "web_api" if _is_web_api_binary(self.binary_path) else "cli"

    def is_installed(self) -> bool:
        if platform.system() == "Windows":
            return self.binary_path.is_file()
        return self.binary_path.is_file() and os.access(self.binary_path, os.X_OK)

    def get_download_url(self) -> tuple[str, str]:
        is_win = platform.system() == "Windows"
        if self.legacy:
            name = "AssetRipper_win_x64.zip" if is_win else "AssetRipper_linux_x64.zip"
            return f"{ASSETRIPPER_LEGACY_BASE_URL}{name}", name
        if is_win:
            name = "AssetRipper_win_x64.zip"
        else:
            name = "AssetRipper_linux_x64.tar.xz"
        return f"{ASSETRIPPER_BASE_URL}{name}", name

    def ensure_installed(self) -> Path:
        """Download and extract AssetRipper if not already present."""
        if self.is_installed():
            return self.binary_path

        download_url, archive_filename = self.get_download_url()
        archive_dest = self.cache_mgr.cache_dir / archive_filename
        part_dest = archive_dest.with_name(f"{archive_dest.name}.part")
        try:
            console.print(f"[cyan]Downloading AssetRipper ({'0.3.4.0' if self.legacy else ASSETRIPPER_VERSION})...[/cyan]")
            with httpx.Client(follow_redirects=True, timeout=180.0) as client:
                with client.stream("GET", download_url) as resp:
                    resp.raise_for_status()
                    with open(part_dest, "wb") as f:
                        for chunk in resp.iter_bytes():
                            f.write(chunk)
            part_dest.replace(archive_dest)

            console.print("[cyan]Extracting AssetRipper...[/cyan]")
            if archive_filename.endswith(".tar.xz"):
                if shutil.which("tar"):
                    subprocess.run(["tar", "-xf", str(archive_dest), "-C", str(self.ripper_dir)], check=True)
                else:
                    with tarfile.open(archive_dest, "r:*") as tf:
                        tf.extractall(self.ripper_dir)
            else:
                with zipfile.ZipFile(archive_dest, "r") as zf:
                    zf.extractall(self.ripper_dir)

            # Some releases bundle a nested AssetRipper.zip
            nested_zip = self.ripper_dir / "AssetRipper.zip"
            if nested_zip.is_file():
                with zipfile.ZipFile(nested_zip, "r") as n_zf:
                    n_zf.extractall(self.ripper_dir)
                nested_zip.unlink(missing_ok=True)

            # Mark binary executable on POSIX systems
            if platform.system() != "Windows" and self.binary_path.exists():
                st = os.stat(self.binary_path)
                os.chmod(self.binary_path, st.st_mode | stat.S_IEXEC | stat.S_IXGRP | stat.S_IXOTH)

            return self.binary_path
        finally:
            if part_dest.exists():
                part_dest.unlink(missing_ok=True)
            if archive_dest.exists():
                archive_dest.unlink(missing_ok=True)

    @staticmethod
    def _update_progress_from_line(line: str, progress, task_id, error_lines: list[str]) -> None:
        """Update Rich progress bar and collect error lines from AssetRipper output."""
        low = line.lower()
        if any(tok in low for tok in ("error", "exception", "fatal", "crash", "failed")):
            error_lines.append(line)
            if len(error_lines) > 12:
                error_lines.pop(0)
        if "Attempting to read files from" in line or "Collecting game files" in line:
            progress.update(task_id, status="Scanning game files...")
        elif "Loaded" in line and ("files" in line or "assets" in line):
            progress.update(task_id, status=line.split(" in ")[0].strip())
        elif "Exporting Project Settings" in line:
            progress.update(task_id, status="Exporting Project Settings...")
        elif "Exporting Engine Assets" in line:
            progress.update(task_id, status="Exporting Engine Assets...")
        elif "Exporting Assets" in line:
            progress.update(task_id, status="Extracting textures, meshes & audio...")
        elif "Exporting Project" in line or "Generating Asset Collections" in line:
            progress.update(task_id, status="Generating Unity project...")
        elif "Moving exported files" in line or "Moving files" in line:
            progress.update(task_id, status="Finalizing project directory...")
        elif "Game file" in line and "found" in line:
            fname = line.split("Game file '")[-1].split("'")[0]
            progress.update(task_id, status=f"Reading {fname}...")

    def decompile(self, game_data_path: Path, output_project_path: Path) -> bool:
        """Run AssetRipper headless to extract a Unity project with live progress updates."""
        exe = self.ensure_installed()
        output_project_path.mkdir(parents=True, exist_ok=True)
        if _is_web_api_binary(exe):
            return self._decompile_web_api(exe, game_data_path, output_project_path)
        return self._decompile_cli(exe, game_data_path, output_project_path)

    def _decompile_web_api(self, exe: Path, game_data_path: Path, output_project_path: Path) -> bool:
        """Drive AssetRipper 2.x in headless web-API mode without opening a browser."""
        from rich.progress import Progress, SpinnerColumn, TextColumn, TimeElapsedColumn

        port = _find_free_port()
        base_url = f"http://127.0.0.1:{port}"
        log_path = output_project_path / "assetripper.log"
        # Export into a staging subfolder so AssetRipper's non-empty directory wipe never
        # deletes our log file, and unwrap AssetRipper's own ExportedProject/ folder afterward.
        export_target = output_project_path / "_assetripper_export"
        final_project = output_project_path / "ExportedProject"
        self.last_log_path = log_path
        self.last_error_summary = ""
        error_lines: list[str] = []

        if log_path.exists():
            log_path.unlink(missing_ok=True)

        cmd = [
            str(exe),
            "--port", str(port),
            "--headless",
            "--log-path", str(log_path),
        ]

        proc = subprocess.Popen(
            cmd,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
        stop_event = threading.Event()
        tail_thread: threading.Thread | None = None

        try:
            with Progress(
                SpinnerColumn(),
                TextColumn("[bold cyan]{task.description}[/bold cyan]"),
                TextColumn("[yellow]{task.fields[status]}[/yellow]"),
                TimeElapsedColumn(),
                console=console,
            ) as progress:
                task_id = progress.add_task(
                    f"Extracting {game_data_path.name}",
                    status="Starting AssetRipper...",
                )

                # Wait for local HTTP server readiness (up to 45s)
                deadline = time.monotonic() + 45.0
                ready = False
                with httpx.Client(timeout=5.0) as probe:
                    while time.monotonic() < deadline:
                        if proc.poll() is not None:
                            break
                        try:
                            r = probe.get(f"{base_url}/")
                            if r.status_code == 200:
                                ready = True
                                break
                        except httpx.HTTPError:
                            pass
                        time.sleep(0.25)

                if not ready:
                    self.last_error_summary = "AssetRipper headless server did not start in time."
                    return False

                def _tail_log() -> None:
                    pos = 0
                    while not stop_event.is_set():
                        if log_path.is_file():
                            try:
                                with open(log_path, "r", encoding="utf-8", errors="replace") as lf:
                                    lf.seek(pos)
                                    chunk = lf.readlines()
                                    pos = lf.tell()
                                for raw_line in chunk:
                                    s = raw_line.strip()
                                    if s:
                                        self._update_progress_from_line(s, progress, task_id, error_lines)
                            except OSError:
                                pass
                        time.sleep(0.25)

                tail_thread = threading.Thread(target=_tail_log, daemon=True)
                tail_thread.start()

                progress.update(task_id, status="Loading game files...")
                with httpx.Client(follow_redirects=False, timeout=httpx.Timeout(1800.0, connect=10.0)) as client:
                    load_resp = client.post(
                        f"{base_url}/LoadFolder",
                        data={"Path": str(game_data_path.resolve())},
                    )
                    if load_resp.status_code not in (200, 302):
                        self.last_error_summary = f"LoadFolder failed with HTTP {load_resp.status_code}"
                        return False

                    progress.update(task_id, status="Exporting Unity project...")
                    export_resp = client.post(
                        f"{base_url}/Export/UnityProject",
                        data={"Path": str(export_target.resolve()), "CreateSubfolder": "false"},
                    )
                    if export_resp.status_code not in (200, 302):
                        self.last_error_summary = f"ExportUnityProject failed with HTTP {export_resp.status_code}"
                        return False

            # Final log flush check
            stop_event.set()
            if tail_thread:
                tail_thread.join(timeout=2.0)

            ok = _has_exported_assets(export_target)
            if ok:
                nested_proj = export_target / "ExportedProject"
                if (nested_proj / "Assets").is_dir():
                    if final_project.exists():
                        shutil.rmtree(final_project, ignore_errors=True)
                    shutil.move(str(nested_proj), str(final_project))
                    shutil.rmtree(export_target, ignore_errors=True)
                elif (export_target / "Assets").is_dir():
                    if final_project.exists():
                        shutil.rmtree(final_project, ignore_errors=True)
                    shutil.move(str(export_target), str(final_project))
            elif error_lines:
                self.last_error_summary = " | ".join(error_lines[-5:])
            return ok
        finally:
            stop_event.set()
            if tail_thread:
                tail_thread.join(timeout=1.0)
            if proc.poll() is None:
                proc.terminate()
                try:
                    proc.wait(timeout=5.0)
                except subprocess.TimeoutExpired:
                    proc.kill()
                    proc.wait(timeout=5.0)

    def _decompile_cli(self, exe: Path, game_data_path: Path, output_project_path: Path) -> bool:
        """Run legacy AssetRipper 0.3.4.0 CLI (-o, -q)."""
        cmd = [
            str(exe),
            str(game_data_path),
            "-o", str(output_project_path),
            "-q"  # Quit after completion
        ]

        from rich.progress import Progress, SpinnerColumn, TextColumn, TimeElapsedColumn

        log_path = output_project_path / "assetripper.log"
        self.last_log_path = log_path
        self.last_error_summary = ""
        error_lines: list[str] = []

        current_status = f"Reading {game_data_path.name}..."
        proc = subprocess.Popen(
            cmd,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,
            encoding="utf-8",
            errors="replace",
            bufsize=1,
            universal_newlines=True,
        )

        with open(log_path, "w", encoding="utf-8", errors="replace") as log_file:
            with Progress(
                SpinnerColumn(),
                TextColumn("[bold cyan]{task.description}[/bold cyan]"),
                TextColumn("[yellow]{task.fields[status]}[/yellow]"),
                TimeElapsedColumn(),
                console=console,
            ) as progress:
                task_id = progress.add_task(f"Extracting {game_data_path.name}", status=current_status)

                if proc.stdout:
                    for raw_line in proc.stdout:
                        log_file.write(raw_line)
                        line = raw_line.strip()
                        if line:
                            self._update_progress_from_line(line, progress, task_id, error_lines)

                proc.wait()

        if proc.returncode != 0 and error_lines:
            self.last_error_summary = " | ".join(error_lines[-5:])
        return proc.returncode == 0
