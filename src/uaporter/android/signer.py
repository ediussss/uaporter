"""Android APK debug keystore generator and signer."""

from __future__ import annotations
from pathlib import Path
import os
import subprocess
import shutil


def find_embedded_android_paths() -> tuple[Path | None, Path | None]:
    """Return (openjdk_dir, sdk_dir) bundled inside an installed Unity Editor, if present."""
    jdk_dir: Path | None = None
    sdk_dir: Path | None = None
    try:
        from ..toolchain.hub_bridge import UnityHubBridge
        for _ver, editor_bin in UnityHubBridge.get_installed_editors():
            android_root = editor_bin.parent / "Data" / "PlaybackEngines" / "AndroidPlayer"
            if not android_root.is_dir():
                continue
            cand_jdk = android_root / "OpenJDK"
            cand_sdk = android_root / "SDK"
            if jdk_dir is None and cand_jdk.is_dir() and (cand_jdk / "bin").is_dir():
                jdk_dir = cand_jdk
            if sdk_dir is None and cand_sdk.is_dir() and (cand_sdk / "platform-tools").is_dir():
                sdk_dir = cand_sdk
            if jdk_dir and sdk_dir:
                break
    except Exception:
        pass
    return jdk_dir, sdk_dir


def _run_tool(tool_path: str, args: list[str], **kwargs) -> subprocess.CompletedProcess:
    """Invoke a signing tool safely on Windows (.bat/.cmd via cmd.exe /c) and POSIX."""
    if os.name == "nt" and tool_path.lower().endswith((".bat", ".cmd")):
        cmd = ["cmd.exe", "/c", tool_path, *args]
    else:
        cmd = [tool_path, *args]
    return subprocess.run(cmd, **kwargs)


def _find_android_tool(name: str) -> str | None:
    """Locate keytool, jarsigner, or apksigner on PATH, Unity's bundled Android tools, or SDK/JDK homes."""
    found = shutil.which(name)
    if found:
        return found

    exts = (".bat", ".exe", "") if os.name == "nt" else ("",)
    candidates: list[Path] = []

    java_home = os.environ.get("JAVA_HOME")
    if java_home:
        candidates.append(Path(java_home) / "bin")

    embedded_jdk, embedded_sdk = find_embedded_android_paths()
    if embedded_jdk:
        candidates.append(embedded_jdk / "bin")

    sdk_roots = [
        os.environ.get("ANDROID_HOME"),
        os.environ.get("ANDROID_SDK_ROOT"),
        str(embedded_sdk) if embedded_sdk else None,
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

    _run_tool(
        keytool,
        [
            "-genkey", "-v",
            "-keystore", str(keystore_path),
            "-storepass", "android",
            "-alias", "androiddebugkey",
            "-keypass", "android",
            "-keyalg", "RSA",
            "-keysize", "2048",
            "-validity", "10000",
            "-dname", "CN=Android Debug,O=Android,C=US",
        ],
        check=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
    )
    return keystore_path


def sign_apk(apk_path: Path, keystore_path: Path) -> bool:
    """Sign an APK using apksigner or jarsigner."""
    if not apk_path.is_file():
        raise FileNotFoundError(f"Target APK does not exist: {apk_path}")

    apksigner = _find_android_tool("apksigner")
    if apksigner:
        _run_tool(
            apksigner,
            [
                "sign",
                "--ks", str(keystore_path),
                "--ks-pass", "pass:android",
                "--key-pass", "pass:android",
                "--ks-key-alias", "androiddebugkey",
                str(apk_path),
            ],
            check=True,
        )
        return True

    jarsigner = _find_android_tool("jarsigner")
    if jarsigner:
        _run_tool(
            jarsigner,
            [
                "-verbose",
                "-sigalg", "SHA256withRSA",
                "-digestalg", "SHA-256",
                "-keystore", str(keystore_path),
                "-storepass", "android",
                "-keypass", "android",
                str(apk_path),
                "androiddebugkey",
            ],
            check=True,
        )
        return True

    raise RuntimeError("Neither apksigner nor jarsigner found in PATH.")
