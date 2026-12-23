"""Tests for Unity Hub Bridge."""

from pathlib import Path
from unittest.mock import patch
from uaporter.core.models import UnityVersion
from uaporter.toolchain.hub_bridge import UnityHubBridge


def test_hub_editor_matcher():
    mock_editors = [
        ("2019.2.6f1", Path("/opt/unity/2019.2.6f1/Editor/Unity")),
        ("2021.3.16f1", Path("/opt/unity/2021.3.16f1/Editor/Unity")),
    ]
    with patch.object(UnityHubBridge, "get_installed_editors", return_value=mock_editors):
        # Exact match
        res = UnityHubBridge.find_exact_editor(UnityVersion(2019, 2, 6, "f1"))
        assert res == Path("/opt/unity/2019.2.6f1/Editor/Unity")

        # Best installed match
        match = UnityHubBridge.find_best_installed_editor(UnityVersion(2019, 3, 0, "f1"))
        assert match is not None
        ver_str, path = match
        assert ver_str == "2019.2.6f1"
        assert path == Path("/opt/unity/2019.2.6f1/Editor/Unity")


def test_install_hub_windows_downloads_and_elevates_on_uac(tmp_path: Path):
    from unittest.mock import MagicMock

    fake_hub = tmp_path / "Unity Hub.exe"
    fake_hub.touch()

    mock_resp = MagicMock()
    mock_resp.__enter__.return_value = mock_resp
    mock_resp.__exit__.return_value = False
    mock_resp.raise_for_status.return_value = None
    mock_resp.iter_bytes.return_value = [b"MZfake"]

    err = OSError("elevation required")
    err.winerror = 740

    with patch("platform.system", return_value="Windows"), \
         patch.object(UnityHubBridge, "find_hub_binary", side_effect=[None, fake_hub]), \
         patch("httpx.stream", return_value=mock_resp) as stream_mock, \
         patch("subprocess.run", side_effect=[err, MagicMock(returncode=0)]) as run_mock, \
         patch("pathlib.Path.home", return_value=tmp_path):
        res = UnityHubBridge.install_hub()

    assert res == fake_hub
    assert "UnityHubSetup-x64.exe" in stream_mock.call_args[0][1]
    assert run_mock.call_count == 2
    assert "-Verb RunAs" in run_mock.call_args_list[1][0][0][-1]


def test_install_hub_linux_uses_flatpak_when_available(tmp_path: Path):
    from unittest.mock import MagicMock

    fake_hub = tmp_path / "com.unity.UnityHub"
    fake_hub.touch()

    with patch("platform.system", return_value="Linux"), \
         patch.object(UnityHubBridge, "find_hub_binary", side_effect=[None, fake_hub]), \
         patch("shutil.which", side_effect=lambda name: "/usr/bin/flatpak" if name == "flatpak" else None), \
         patch("subprocess.run", return_value=MagicMock(returncode=0)) as run_mock:
        res = UnityHubBridge.install_hub()

    assert res == fake_hub
    cmd = run_mock.call_args[0][0]
    assert cmd[0] == "flatpak" and "com.unity.UnityHub" in cmd

