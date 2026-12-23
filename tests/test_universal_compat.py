"""Tests for AssetRipper 2.x web API, Windows Hub/license discovery, and Unity 5-6 compatibility."""

import json
import struct
from pathlib import Path
from unittest.mock import MagicMock, patch

import pytest

from uaporter.core.models import UnityVersion
from uaporter.scanner.version_detector import detect_unity_version, extract_version_from_file
from uaporter.toolchain.assetripper import AssetRipperManager
from uaporter.toolchain.cache import CacheManager
from uaporter.toolchain.hub_bridge import UnityHubBridge
from uaporter.toolchain.license_manager import UnityLicenseManager
from uaporter.toolchain.unity_manager import UnityManager


def _write_valid_pe(path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    buf = bytearray(512)
    buf[0:2] = b"MZ"
    struct.pack_into("<I", buf, 60, 128)
    path.write_bytes(buf)


def test_assetripper_download_urls_v2_and_legacy(tmp_path: Path):
    cache = CacheManager(root_dir=tmp_path / ".uaporter")
    with patch("platform.system", return_value="Windows"):
        mgr = AssetRipperManager(cache_mgr=cache)
        url, fname = mgr.get_download_url()
        assert "2.0.0" in url and fname == "AssetRipper_win_x64.zip"
        assert mgr.binary_path.name == "AssetRipper.GUI.Free.exe"
        assert mgr.backend_mode == "web_api"

        legacy = AssetRipperManager(cache_mgr=cache, legacy=True)
        lurl, lfname = legacy.get_download_url()
        assert "0.3.4.0" in lurl and lfname == "AssetRipper_win_x64.zip"
        assert legacy.backend_mode == "cli"

    with patch("platform.system", return_value="Linux"):
        mgr_lin = AssetRipperManager(cache_mgr=cache)
        url, fname = mgr_lin.get_download_url()
        assert "2.0.0" in url and fname == "AssetRipper_linux_x64.tar.xz"
        assert mgr_lin.binary_path.name == "AssetRipper.GUI.Free"


def test_assetripper_web_api_flow_and_cleanup(tmp_path: Path):
    cache = CacheManager(root_dir=tmp_path / ".uaporter")
    mgr = AssetRipperManager(cache_mgr=cache)
    mgr.binary_path = tmp_path / "AssetRipper.GUI.Free.exe"
    mgr.binary_path.touch()

    game_data = tmp_path / "Game_Data"
    game_data.mkdir()
    out_dir = tmp_path / "Out"

    mock_proc = MagicMock()
    mock_proc.poll.return_value = None

    posted_calls: list[tuple[str, dict]] = []

    def _fake_post(url: str, data: dict):
        posted_calls.append((url, data))
        if url.endswith("/Export/UnityProject"):
            # Simulate AssetRipper creating Assets/ inside ExportedProject
            (Path(data["Path"]) / "Assets").mkdir(parents=True, exist_ok=True)
        resp = MagicMock()
        resp.status_code = 302
        return resp

    mock_client = MagicMock()
    mock_client.__enter__.return_value = mock_client
    mock_client.__exit__.return_value = False
    mock_client.get.return_value = MagicMock(status_code=200)
    mock_client.post.side_effect = _fake_post

    with patch("subprocess.Popen", return_value=mock_proc) as popen_mock, \
         patch("httpx.Client", return_value=mock_client):
        ok = mgr.decompile(game_data, out_dir)

    assert ok is True
    assert any("--headless" in a for a in popen_mock.call_args[0][0])
    assert any(u.endswith("/LoadFolder") for u, _ in posted_calls)
    assert any(u.endswith("/Export/UnityProject") for u, _ in posted_calls)
    mock_proc.terminate.assert_called_once()


def test_version_detector_filters_false_positives_and_supports_unity6(tmp_path: Path):
    bad = tmp_path / "globalgamemanagers"
    bad.write_bytes(b"zlib 1.2.3a4 something 6000.0.23f1 trailer")
    assert extract_version_from_file(bad) == UnityVersion(6000, 0, 23, "f1")

    legacy = tmp_path / "mainData"
    legacy.write_bytes(b"\x00\x005.6.7f1\x00")
    assert extract_version_from_file(legacy) == UnityVersion(5, 6, 7, "f1")


def test_version_detector_unitypy_fallback_for_compressed_bundle(tmp_path: Path):
    game_dir = tmp_path / "Game"
    data_dir = game_dir / "Game_Data"
    data_dir.mkdir(parents=True)
    (data_dir / "data.unity3d").write_bytes(b"UnityFS\x00compressed_no_raw_version")

    mock_env = MagicMock()
    mock_env.file.version_engine = "2022.3.12f1"
    mock_env.file.files = {}
    mock_env.objects = []

    with patch("UnityPy.load", return_value=mock_env):
        assert detect_unity_version(game_dir, data_dir) == UnityVersion(2022, 3, 12, "f1")


def test_hub_bridge_reads_secondary_and_editors_v2(tmp_path: Path):
    appdata = tmp_path / "AppData" / "Roaming"
    hub_cfg = appdata / "UnityHub"
    hub_cfg.mkdir(parents=True)

    sec_root = tmp_path / "D_Unity_Editors"
    sec_editor = sec_root / "2022.3.10f1" / "Editor" / "Unity.exe"
    _write_valid_pe(sec_editor)
    (hub_cfg / "secondaryInstallPath.json").write_text(json.dumps(str(sec_root)), encoding="utf-8")

    custom_editor = tmp_path / "Custom" / "6000.0.23f1" / "Editor" / "Unity.exe"
    _write_valid_pe(custom_editor)
    (hub_cfg / "editors-v2.json").write_text(
        json.dumps({"data": [{"version": "6000.0.23f1", "location": [str(custom_editor)]}]}),
        encoding="utf-8",
    )

    with patch("platform.system", return_value="Windows"), \
         patch.dict("os.environ", {"APPDATA": str(appdata)}), \
         patch.object(Path, "home", return_value=tmp_path):
        found = UnityHubBridge.get_installed_editors()

    found_versions = {v for v, _ in found}
    assert "2022.3.10f1" in found_versions
    assert "6000.0.23f1" in found_versions


def test_license_manager_detects_entitlement_xml_and_programdata(tmp_path: Path):
    local_app = tmp_path / "LocalAppData"
    xml_path = local_app / "Unity" / "licenses" / "UnityEntitlementLicense.xml"
    xml_path.parent.mkdir(parents=True)
    xml_path.write_text("<License/>", encoding="utf-8")

    with patch.object(Path, "home", return_value=tmp_path), \
         patch.dict("os.environ", {"LOCALAPPDATA": str(local_app), "PROGRAMDATA": str(tmp_path / "ProgramData")}):
        assert UnityLicenseManager.get_system_license_file() == xml_path


def test_unity_manager_pkg_missing_tools_message(tmp_path: Path):
    mgr = UnityManager(cache_mgr=CacheManager(root_dir=tmp_path / ".uaporter"))
    pkg = tmp_path / "UnitySetup-Android.pkg"
    pkg.write_bytes(b"fake")

    with patch("shutil.which", return_value=None):
        with pytest.raises(RuntimeError, match="p7zip-full"):
            mgr._extract_android_module(pkg, tmp_path / "AndroidPlayer")


def test_project_patcher_skips_manifest_on_unity5_and_adds_2d_on_unity6(tmp_path: Path):
    from uaporter.android.project_patcher import get_essential_packages_for_unity, patch_decompiled_project

    u6_pkgs = get_essential_packages_for_unity(UnityVersion(6000, 0, 23, "f1"), is_urp=True)
    assert u6_pkgs["com.unity.ugui"] == "2.0.0"

    # Unity 6 project referencing Tilemap should receive 2D packages on demand
    proj6 = tmp_path / "Unity6_2D"
    (proj6 / "Assets").mkdir(parents=True)
    (proj6 / "ProjectSettings").mkdir(parents=True)
    (proj6 / "ProjectSettings" / "ProjectVersion.txt").write_text("m_EditorVersion: 6000.0.23f1\n", encoding="utf-8")
    data6 = tmp_path / "Game6_Data"
    (data6 / "Managed").mkdir(parents=True)
    (data6 / "Managed" / "Unity.2D.Tilemap.Extras.dll").write_bytes(b"")
    patch_decompiled_project(proj6, data6)
    manifest6 = json.loads((proj6 / "Packages" / "manifest.json").read_text(encoding="utf-8"))
    assert "com.unity.2d.sprite" in manifest6["dependencies"]
    assert "com.unity.2d.tilemap" in manifest6["dependencies"]

    proj = tmp_path / "Legacy56"
    (proj / "Assets").mkdir(parents=True)
    (proj / "ProjectSettings").mkdir(parents=True)
    (proj / "ProjectSettings" / "ProjectVersion.txt").write_text("m_EditorVersion: 5.6.7f1\n", encoding="utf-8")
    data_dir = tmp_path / "Game_Data"
    data_dir.mkdir()

    patch_decompiled_project(proj, data_dir)
    assert not (proj / "Packages" / "manifest.json").exists()


def test_touch_manager_guards_legacy_input():
    tm = Path(__file__).parents[1] / "src" / "uaporter" / "android" / "assets" / "Runtime" / "TouchManager.cs"
    src = tm.read_text(encoding="utf-8")
    assert "ENABLE_LEGACY_INPUT_MANAGER" in src
