"""Tests for porting pipeline reliability improvements (Android ABI, diagnostics, AssetRipper logs, Linux module)."""

import json
from pathlib import Path
from unittest.mock import patch

from uaporter.android.builder import _read_build_diagnostics, _self_heal_compile_errors
from uaporter.core.models import UnityVersion
from uaporter.toolchain.unity_manager import UnityManager


def test_port_builder_guards_android_mono_armv7_and_sets_graphics_apis():
    pb = Path(__file__).parents[1] / "src" / "uaporter" / "android" / "assets" / "Editor" / "PortBuilder.cs"
    src = pb.read_text(encoding="utf-8")

    # Android Mono cannot target ARM64 in Unity; must check IL2CPP vs Mono2x.
    assert "ScriptingImplementation.IL2CPP" in src
    assert "AndroidArchitecture.ARMv7" in src
    assert "AndroidArchitecture.ARM64" in src

    # Graphics APIs must be explicitly configured for both targets.
    assert "GraphicsDeviceType.OpenGLES3" in src
    assert "GraphicsDeviceType.OpenGLCore" in src
    assert "GraphicsDeviceType.Vulkan" in src
    assert "SetUseDefaultGraphicsAPIs(BuildTarget.StandaloneLinux64, false)" in src
    assert "SetUseDefaultGraphicsAPIs(BuildTarget.Android, false)" in src


def test_read_build_diagnostics_captures_shader_and_gradle_errors(tmp_path: Path):
    log = tmp_path / "unity_build.log"
    log.write_text(
        "\n".join([
            "Normal log line",
            "Shader error in 'Custom/Water': undeclared identifier",
            "CommandInvokationFailure: Gradle build failed.",
            "DllNotFoundException: abci",
        ]),
        encoding="utf-8",
    )

    diag = _read_build_diagnostics(log)
    assert "Shader error" in diag
    assert "Gradle build failed" in diag
    assert "DllNotFoundException" in diag


def test_self_heal_adds_missing_upm_packages(tmp_path: Path):
    proj = tmp_path / "Project"
    pkg_dir = proj / "Packages"
    pkg_dir.mkdir(parents=True)
    manifest = pkg_dir / "manifest.json"
    manifest.write_text(json.dumps({"dependencies": {"com.unity.ugui": "1.0.0"}}), encoding="utf-8")
    (pkg_dir / "packages-lock.json").write_text("{}", encoding="utf-8")

    log = tmp_path / "build.log"
    log.write_text(
        "ArgumentException: The Assembly Unity.InputSystem is referenced by Foo.dll and could not be found.\n",
        encoding="utf-8",
    )

    remedies = _self_heal_compile_errors(log, proj, None)
    assert any("com.unity.inputsystem" in r for r in remedies)

    updated = json.loads(manifest.read_text(encoding="utf-8"))
    assert "com.unity.inputsystem" in updated["dependencies"]
    assert not (pkg_dir / "packages-lock.json").exists()


def test_resolve_linux_support_url_from_changeset():
    mgr = UnityManager()
    with patch.object(mgr.catalog, "fetch_catalog", return_value={"official": []}):
        url = mgr.resolve_linux_support_url(UnityVersion(2019, 2, 6, "f1"))
    assert url is not None
    assert "fe82a0e88406" in url
    assert "UnitySetup-Linux-Mono-Support-for-Editor-2019.2.6f1.exe" in url
