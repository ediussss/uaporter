"""Test changeset resolution for known Unity versions."""

from unittest.mock import patch

from uaporter.core.models import UnityVersion
from uaporter.toolchain.unity_manager import UnityManager


def test_resolve_2019_2_6f1():
    mgr = UnityManager()
    with patch("platform.system", return_value="Linux"):
        res = mgr.resolve_editor_download_url(UnityVersion(2019, 2, 6, "f1"))
    assert res is not None
    editor_url, android_url = res
    assert "fe82a0e88406" in editor_url
    assert "LinuxEditorInstaller/Unity.tar.xz" in editor_url


def test_resolve_2019_3_0f6():
    mgr = UnityManager()
    with patch("platform.system", return_value="Linux"):
        res = mgr.resolve_editor_download_url(UnityVersion(2019, 3, 0, "f6"))
    assert res is not None
    editor_url, android_url = res
    assert "27ab2135bccf" in editor_url
    assert "LinuxEditorInstaller/Unity.tar.xz" in editor_url
    assert "MacEditorTargetInstaller" in android_url


def test_dynamic_changeset_lookup():
    mgr = UnityManager()
    # 2018.4.36f1 is not in KNOWN_CHANGESETS, will be resolved dynamically
    with patch("platform.system", return_value="Linux"):
        res = mgr.resolve_editor_download_url(UnityVersion(2018, 4, 36, "f1"))
    assert res is not None
    editor_url, _ = res
    assert "LinuxEditorInstaller/Unity.tar.xz" in editor_url


def test_resolve_windows_2019_2_6f1():
    mgr = UnityManager()
    with patch("platform.system", return_value="Windows"):
        with patch.object(mgr.catalog, "fetch_catalog", return_value={"official": []}):
            res = mgr.resolve_editor_download_url(UnityVersion(2019, 2, 6, "f1"))
    assert res is not None
    editor_url, android_url = res
    assert "fe82a0e88406" in editor_url
    assert "Windows64EditorInstaller/UnitySetup64-2019.2.6f1.exe" in editor_url
    assert android_url is not None and "UnitySetup-Android-Support-for-Editor-2019.2.6f1.exe" in android_url
