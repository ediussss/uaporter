"""Detector for Unity engine version from binary files."""

from __future__ import annotations
from pathlib import Path
import re
from ..core.models import UnityVersion

# Regex pattern for Unity version string, e.g. "5.6.7f1", "2019.3.15f1", "6000.0.23f1"
UNITY_VER_REGEX = re.compile(rb"(\d{1,4}\.\d+\.\d+[fpbacuFPBACU]\d+)")


def _is_plausible_unity_version(ver: UnityVersion | None) -> bool:
    """Filter out false-positive version strings (e.g. zlib/OpenSSL versions) inside binaries."""
    if ver is None:
        return False
    return (3 <= ver.major <= 5) or (2017 <= ver.major <= 2035) or (6000 <= ver.major <= 6999)


def _extract_version_with_unitypy(file_path: Path) -> UnityVersion | None:
    """Read Unity version from compressed archives (e.g. data.unity3d) using UnityPy."""
    try:
        import UnityPy
        env = UnityPy.load(str(file_path))
        candidates = []
        engine_ver = getattr(getattr(env, "file", None), "version_engine", None)
        if isinstance(engine_ver, str):
            candidates.append(engine_ver)
        for fobj in getattr(getattr(env, "file", None), "files", {}).values():
            fv = getattr(fobj, "version_engine", None) or getattr(fobj, "unity_version", None)
            if isinstance(fv, str):
                candidates.append(fv)
        for obj in env.objects:
            ov = getattr(obj, "version", None)
            if isinstance(ov, str):
                candidates.append(ov)
            elif ov is not None and hasattr(ov, "__str__"):
                candidates.append(str(ov))
            break
        for c in candidates:
            parsed = UnityVersion.parse(c)
            if _is_plausible_unity_version(parsed):
                return parsed
    except Exception:
        pass
    return None


def detect_unity_version(game_dir: Path, data_dir: Path | None = None) -> UnityVersion | None:
    """Attempt to detect the Unity version from various files in the game directory.

    Order of checks:
    1. globalgamemanagers / data.unity3d (with UnityPy fallback for compressed archives)
    2. mainData / level0 / resources.assets in Data directory
    3. UnityPlayer.dll / UnityPlayer.so / executables
    """
    candidates: list[Path] = []

    if data_dir and data_dir.exists():
        candidates.extend([
            data_dir / "globalgamemanagers",
            data_dir / "data.unity3d",
            data_dir / "mainData",
            data_dir / "level0",
            data_dir / "resources.assets",
        ])

    if game_dir.exists():
        for name in ("UnityPlayer.dll", "UnityPlayer.so"):
            player_lib = game_dir / name
            if player_lib.exists():
                candidates.append(player_lib)
        for exe in game_dir.glob("*.exe"):
            candidates.append(exe)

    for file_path in candidates:
        if not file_path.is_file():
            continue
        ver = extract_version_from_file(file_path)
        if ver:
            return ver
        if file_path.name in ("data.unity3d", "globalgamemanagers", "mainData", "level0"):
            ver = _extract_version_with_unitypy(file_path)
            if ver:
                return ver

    return None


def extract_version_from_file(file_path: Path, max_bytes: int = 4 * 1024 * 1024) -> UnityVersion | None:
    """Read binary file up to max_bytes and look for a valid Unity version string."""
    try:
        with open(file_path, "rb") as f:
            chunk = f.read(max_bytes)

        for match in UNITY_VER_REGEX.finditer(chunk):
            ver_str = match.group(1).decode("ascii", errors="ignore")
            parsed = UnityVersion.parse(ver_str)
            if _is_plausible_unity_version(parsed):
                return parsed
    except Exception:
        pass
    return None
