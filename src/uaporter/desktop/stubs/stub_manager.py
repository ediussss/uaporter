"""Manager for native library stubs (e.g. Steamworks, Discord)."""

from __future__ import annotations
from pathlib import Path
import shutil
from ...core.models import PluginInfo, PluginStatus


class StubManager:
    """Handles replacing Windows native DLLs with Linux stubs or removing unnecessary ones."""

    def __init__(self, target_game_dir: Path):
        self.target_game_dir = target_game_dir

    def apply_stubs(self, plugins: list[PluginInfo]) -> list[str]:
        """Apply stubs or safe removals for known plugins."""
        actions: list[str] = []

        for p in plugins:
            if p.status != PluginStatus.STUB_SAFE:
                continue

            target_file = self.target_game_dir / p.relative_path
            if not target_file.exists():
                continue

            lower_name = p.name.lower()
            if "discord" in lower_name or "galaxy" in lower_name or "xinput" in lower_name:
                # Safe to remove for Linux standalone
                target_file.unlink()
                actions.append(f"Removed non-essential desktop plugin: {p.name}")
            elif "steam_api" in lower_name:
                # Flagged for Linux libsteam_api.so replacement
                actions.append(f"Flagged {p.name} for Linux libsteam_api.so replacement")

        return actions

    @staticmethod
    def get_stubs_dir() -> Path:
        return Path(__file__).parent / "linux_x86_64"

    def deploy_linux_stubs(self, plugins_dir: Path, plugin_names: list[str]) -> list[str]:
        """Deploy Linux .so stubs for Windows plugins (FMOD, ResonanceAudio, Steam)."""
        actions: list[str] = []
        stubs_dir = self.get_stubs_dir()
        if not stubs_dir.is_dir():
            return actions

        plugins_dir.mkdir(parents=True, exist_ok=True)
        lower_names = [n.lower() for n in plugin_names]

        # Check for FMOD
        if any("fmod" in n for n in lower_names):
            for so_name in ("libfmodstudio.so", "libfmod.so"):
                src_so = stubs_dir / so_name
                if src_so.is_file():
                    dst_so = plugins_dir / so_name
                    if not dst_so.exists() or dst_so.stat().st_size != src_so.stat().st_size:
                        shutil.copy2(src_so, dst_so)
                        actions.append(f"Deployed Linux stub: {so_name}")

        # Check for Resonance Audio
        if any("resonanceaudio" in n for n in lower_names):
            src_so = stubs_dir / "libresonanceaudio.so"
            if src_so.is_file():
                dst_so = plugins_dir / "libresonanceaudio.so"
                if not dst_so.exists() or dst_so.stat().st_size != src_so.stat().st_size:
                    shutil.copy2(src_so, dst_so)
                    actions.append("Deployed Linux stub: libresonanceaudio.so")

        return actions
