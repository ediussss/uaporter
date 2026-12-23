"""Android APK debug keystore generator and signer."""

from __future__ import annotations
from pathlib import Path
import os
import subprocess
import shutil


def _find_android_tool(name: str) -> str | None:
    """Locate keytool, jarsigner, or apksigner on PATH or in Android SDK / JDK homes."""
    found = shutil.which(name)
    if found:
        return found

    exts = (".bat", ".exe", "") if os.name == "nt" else ("",)
    candidates: list[Path] = []

    java_home = os.environ.get("JAVA_HOME")
    if java_home:
        candidates.append(Path(java_home) / "bin")

    sdk_roots = [
        os.environ.get("ANDROID_HOME"),
        os.environ.get("ANDROID_SDK_ROOT"),
        str(Path(os.environ.get("LOCALAPPDATA", "")) / "Android" / "Sdk") if os.name == "nt" else None,
        str(Path.home() / "Android" / "Sdk"),
    ]
    for root_str in sdk_roots:
        if not root_str:
            continue
        bt_dir = Path(root_str) / "build-tools"
        if bt_dir.is_dir():
            for ver_dir in sorted(bt_dir.iterdir(), reverse=True):
                if ver_dir.is_dir():
                    candidates.append(ver_dir)

    for directory in candidates:
        for ext in exts:
            tool = directory / f"{name}{ext}"
            if tool.is_file():
                return str(tool)

    return None


def ensure_debug_keystore(keystore_path: Path) -> Path:
    """Generate a standard debug keystore if not already present."""
    if keystore_path.is_file():
        return keystore_path

    keystore_path.parent.mkdir(parents=True, exist_ok=True)
    
    keytool = _find_android_tool("keytool")
    if not keytool:
        raise RuntimeError("keytool (OpenJDK) is not installed or not in PATH.")

    cmd = [
        keytool,
        "-genkey", "-v",
        "-keystore", str(keystore_path),
        "-storepass", "android",
        "-alias", "androiddebugkey",
        "-keypass", "android",
        "-keyalg", "RSA",
        "-keysize", "2048",
        "-validity", "10000",
        "-dname", "CN=Android Debug,O=Android,C=US"
    ]
    subprocess.run(cmd, check=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    return keystore_path


def sign_apk(apk_path: Path, keystore_path: Path) -> bool:
    """Sign an APK using apksigner or jarsigner."""
    if not apk_path.is_file():
        raise FileNotFoundError(f"Target APK does not exist: {apk_path}")

    apksigner = _find_android_tool("apksigner")
    if apksigner:
        cmd = [
            apksigner, "sign",
            "--ks", str(keystore_path),
            "--ks-pass", "pass:android",
            "--key-pass", "pass:android",
            "--ks-key-alias", "androiddebugkey",
            str(apk_path)
        ]
        subprocess.run(cmd, check=True)
        return True

    jarsigner = _find_android_tool("jarsigner")
    if jarsigner:
        cmd = [
            jarsigner,
            "-verbose",
            "-sigalg", "SHA256withRSA",
            "-digestalg", "SHA-256",
            "-keystore", str(keystore_path),
            "-storepass", "android",
            "-keypass", "android",
            str(apk_path),
            "androiddebugkey"
        ]
        subprocess.run(cmd, check=True)
        return True

    raise RuntimeError("Neither apksigner nor jarsigner found in PATH.")
