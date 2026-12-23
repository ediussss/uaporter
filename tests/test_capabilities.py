"""Tests for embedded Unity Android tools, .bat signing, Win32 guards, CS8632 healing, and CLI flags."""

import struct
from pathlib import Path
from unittest.mock import MagicMock, patch

from click.testing import CliRunner

from uaporter.android.builder import _self_heal_compile_errors
from uaporter.android.project_patcher import sanitize_win32_pinvoke_calls
from uaporter.android.signer import _find_android_tool, _run_tool, find_embedded_android_paths
from uaporter.cli import main
from uaporter.core.config import UserConfig
from uaporter.core.models import Backend
from uaporter.scanner.report import scan_game_directory
from uaporter.toolchain.hub_bridge import UnityHubBridge


def _write_pe(path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    buf = bytearray(512)
    buf[0:2] = b"MZ"
    struct.pack_into("<I", buf, 60, 128)
    path.write_bytes(buf)


def test_signer_finds_embedded_unity_jdk_and_sdk_and_wraps_bat(tmp_path: Path):
    editor_bin = tmp_path / "2022.3.10f1" / "Editor" / "Unity.exe"
    _write_pe(editor_bin)
    android_root = editor_bin.parent / "Data" / "PlaybackEngines" / "AndroidPlayer"
    (android_root / "OpenJDK" / "bin").mkdir(parents=True)
    keytool = android_root / "OpenJDK" / "bin" / "keytool.exe"
    keytool.touch()
    (android_root / "SDK" / "platform-tools").mkdir(parents=True)
    bt = android_root / "SDK" / "build-tools" / "34.0.0"
    bt.mkdir(parents=True)
    apksigner = bt / "apksigner.bat"
    apksigner.touch()

    with patch("uaporter.toolchain.hub_bridge.UnityHubBridge.get_installed_editors", return_value=[("2022.3.10f1", editor_bin)]), \
         patch("shutil.which", return_value=None), \
         patch.dict("os.environ", {"JAVA_HOME": "", "ANDROID_HOME": "", "ANDROID_SDK_ROOT": "", "LOCALAPPDATA": str(tmp_path / "none")}, clear=False):
        jdk, sdk = find_embedded_android_paths()
        assert jdk == android_root / "OpenJDK"
        assert sdk == android_root / "SDK"
        found_kt = _find_android_tool("keytool")
        found_as = _find_android_tool("apksigner")
        assert found_kt and Path(found_kt) == keytool
        assert found_as and Path(found_as) == apksigner

    with patch("os.name", "nt"), patch("subprocess.run", return_value=MagicMock(returncode=0)) as run_mock:
        _run_tool(str(apksigner), ["sign", "app.apk"], check=True)
        cmd = run_mock.call_args[0][0]
        assert cmd[0] == "cmd.exe" and cmd[1] == "/c" and cmd[2] == str(apksigner)


def test_hub_bridge_honors_custom_unity_path(tmp_path: Path):
    custom_bin = tmp_path / "Portable" / "2021.3.45f1" / "Editor" / "Unity.exe"
    _write_pe(custom_bin)
    cfg = UserConfig(custom_unity_path=str(custom_bin))

    with patch("platform.system", return_value="Windows"), \
         patch("uaporter.core.config.UserConfig.load", return_value=cfg), \
         patch.object(Path, "home", return_value=tmp_path / "empty_home"):
        editors = UnityHubBridge.get_installed_editors()

    assert any(p.resolve() == custom_bin.resolve() for _, p in editors)


def test_sanitize_win32_pinvoke_guards_extra_dlls_and_lifecycle_methods(tmp_path: Path):
    scripts = tmp_path / "Assets" / "Scripts"
    scripts.mkdir(parents=True)
    cs = scripts / "WinInput.cs"
    cs.write_text(
        'using System.Runtime.InteropServices;\n'
        'public class WinInput {\n'
        '    [DllImport("winmm.dll")] static extern uint timeBeginPeriod(uint ms);\n'
        '    void Awake() { if (UnityEngine.Application.platform != UnityEngine.RuntimePlatform.WindowsPlayer) return; }\n'
        '    void OnEnable() { timeBeginPeriod(1); }\n'
        '    void OnDestroy() { timeBeginPeriod(0); }\n'
        '}\n',
        encoding="utf-8",
    )

    patches = sanitize_win32_pinvoke_calls(tmp_path)
    assert patches
    updated = cs.read_text(encoding="utf-8")
    assert updated.count("RuntimePlatform.WindowsPlayer") == 3


def test_self_heal_cs8632_adds_nullable_enable_preserving_bom(tmp_path: Path):
    proj = tmp_path / "Project"
    cs = proj / "Assets" / "Scripts" / "Foo.cs"
    cs.parent.mkdir(parents=True)
    cs.write_text("\ufeffpublic class Foo { string? name; }\n", encoding="utf-8")

    log = tmp_path / "build.log"
    log.write_text(
        "Assets/Scripts/Foo.cs(1,28): error CS8632: The annotation for nullable reference types should only be used in code within a '#nullable' annotations context.\n",
        encoding="utf-8",
    )

    remedies = _self_heal_compile_errors(log, proj, None)
    assert any("CS8632" in r for r in remedies)
    content = cs.read_text(encoding="utf-8")
    assert content.startswith("\ufeff#nullable enable\n")

    # Running again must be idempotent
    assert _self_heal_compile_errors(log, proj, None) == []


def test_scan_warns_clearly_for_il2cpp_with_directx_shaders(tmp_path: Path):
    game_dir = tmp_path / "Game"
    data_dir = game_dir / "Game_Data"
    data_dir.mkdir(parents=True)
    (game_dir / "GameAssembly.dll").write_bytes(b"MZ")

    with patch("uaporter.scanner.report.detect_unity_version", return_value=None), \
         patch("uaporter.scanner.report.detect_backend", return_value=Backend.IL2CPP), \
         patch("uaporter.scanner.report.detect_shader_platforms", return_value={4}):
        rep = scan_game_directory(game_dir)

    assert any("cannot recover IL2CPP C# method bodies" in w for w in rep.warnings)


def test_cli_exposes_legacy_ripper_and_skip_sign_flags():
    runner = CliRunner()
    res = runner.invoke(main, ["port", "--help"])
    assert res.exit_code == 0
    assert "--legacy-ripper" in res.output
    assert "--skip-sign" in res.output


def test_run_windows_installer_elevates_on_winerror_740(tmp_path: Path):
    from uaporter.toolchain.unity_manager import UnityManager

    installer = tmp_path / "Unity-2022.3.62f3.exe"
    installer.touch()

    err = OSError("elevation required")
    err.winerror = 740
    mock_proc = MagicMock(returncode=0)
    mock_proc.poll.return_value = 0

    with patch("subprocess.Popen", side_effect=[err, mock_proc]) as popen_mock:
        UnityManager._run_windows_installer(installer, str(tmp_path / "Unity"))

    assert popen_mock.call_count == 2
    ps_cmd = popen_mock.call_args_list[1][0][0]
    assert ps_cmd[0] == "powershell"
    assert "-Verb RunAs" in ps_cmd[-1]
