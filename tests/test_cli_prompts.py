"""Test CLI Unity version prompt and uninstall flow."""

from unittest.mock import patch
from pathlib import Path
import pytest
import click
from uaporter.core.models import UnityVersion
from uaporter.cli import ensure_unity_editor


def test_ensure_unity_editor_exact_found():
    with patch("uaporter.toolchain.hub_bridge.UnityHubBridge.find_exact_editor", return_value=Path("/opt/unity/Editor/Unity")):
        res = ensure_unity_editor(UnityVersion(2019, 3, 0, "f6"), "test")
        assert res == Path("/opt/unity/Editor/Unity")


def test_ensure_unity_editor_prompt_uninstall_and_install():
    installed_path = Path("/home/edi/.uaporter/unity/2019.2.6f1/Editor/Unity")
    with patch("uaporter.toolchain.hub_bridge.UnityHubBridge.find_exact_editor", return_value=None), \
         patch("uaporter.toolchain.hub_bridge.UnityHubBridge.find_best_installed_editor", return_value=("2019.2.6f1", installed_path)), \
         patch("click.confirm", side_effect=[True, True]) as mock_confirm, \
         patch("uaporter.toolchain.unity_manager.UnityManager.uninstall_editor") as mock_uninstall, \
         patch("uaporter.toolchain.unity_manager.UnityManager.install_editor", return_value=Path("/home/edi/.uaporter/unity/2019.3.0f6/Editor/Unity")) as mock_install:

        res = ensure_unity_editor(UnityVersion(2019, 3, 0, "f6"), "test")
        assert res == Path("/home/edi/.uaporter/unity/2019.3.0f6/Editor/Unity")
        mock_uninstall.assert_called_once_with("2019.2.6f1")
        mock_install.assert_called_once_with(UnityVersion(2019, 3, 0, "f6"), include_android=False, include_linux=False)
        assert mock_confirm.call_count == 2


def test_ensure_unity_editor_keep_old_and_proceed():
    installed_path = Path("/home/edi/.uaporter/unity/2019.2.6f1/Editor/Unity")
    with patch("uaporter.toolchain.hub_bridge.UnityHubBridge.find_exact_editor", return_value=None), \
         patch("uaporter.toolchain.hub_bridge.UnityHubBridge.find_best_installed_editor", return_value=("2019.2.6f1", installed_path)), \
         patch("click.confirm", side_effect=[False, False]), \
         patch("uaporter.toolchain.unity_manager.UnityManager.uninstall_editor") as mock_uninstall, \
         patch("uaporter.toolchain.unity_manager.UnityManager.install_editor") as mock_install:

        res = ensure_unity_editor(UnityVersion(2019, 3, 0, "f6"), "test")
        assert res == installed_path
        mock_uninstall.assert_not_called()
        mock_install.assert_not_called()


def test_ensure_unity_editor_uninstall_and_abort():
    installed_path = Path("/home/edi/.uaporter/unity/2019.2.6f1/Editor/Unity")
    with patch("uaporter.toolchain.hub_bridge.UnityHubBridge.find_exact_editor", return_value=None), \
         patch("uaporter.toolchain.hub_bridge.UnityHubBridge.find_best_installed_editor", return_value=("2019.2.6f1", installed_path)), \
         patch("click.confirm", side_effect=[True, False]), \
         patch("uaporter.toolchain.unity_manager.UnityManager.uninstall_editor") as mock_uninstall:

        with pytest.raises(click.Abort):
            ensure_unity_editor(UnityVersion(2019, 3, 0, "f6"), "test")
        mock_uninstall.assert_called_once_with("2019.2.6f1")


def test_port_linux_gating_empty_shaders_does_not_swap(tmp_path: Path):
    from click.testing import CliRunner
    from uaporter.cli import main
    from uaporter.core.models import ScanReport, Backend, UnityVersion

    game_dir = tmp_path / "game"
    game_dir.mkdir()

    fake_report = ScanReport(
        game_path=game_dir,
        game_name="Game",
        data_dir=game_dir / "Game_Data",
        executable_path=game_dir / "Game.exe",
        unity_version=UnityVersion(2021, 3, 8, "f1"),
        backend=Backend.MONO,
        shader_platforms=set(),  # empty
    )

    runner = CliRunner()
    with patch("uaporter.cli.scan_game_directory", return_value=fake_report), \
         patch("uaporter.cli._confirm_existing_build_replacement", return_value=False), \
         patch("uaporter.cli.swap_to_linux") as mock_swap, \
         patch("uaporter.cli.ensure_unity_editor", return_value=Path("/bin/unity")), \
         patch("uaporter.toolchain.license_manager.UnityLicenseManager.ensure_valid_license", return_value=True), \
         patch("uaporter.android.decompiler.decompile_game", return_value=tmp_path / "proj"), \
         patch("uaporter.android.builder.run_headless_linux_build") as mock_build:

        result = runner.invoke(main, ["port", str(game_dir), "--target", "linux"])
        assert mock_swap.call_count == 0
        assert mock_build.call_count == 1


def test_port_linux_gating_native_shaders_attempts_swap(tmp_path: Path):
    from click.testing import CliRunner
    from uaporter.cli import main
    from uaporter.core.models import ScanReport, Backend, UnityVersion

    game_dir = tmp_path / "game"
    game_dir.mkdir()

    fake_report = ScanReport(
        game_path=game_dir,
        game_name="Game",
        data_dir=game_dir / "Game_Data",
        executable_path=game_dir / "Game.exe",
        unity_version=UnityVersion(2021, 3, 8, "f1"),
        backend=Backend.MONO,
        shader_platforms={15},  # OpenGL Core
    )

    runner = CliRunner()
    with patch("uaporter.cli.scan_game_directory", return_value=fake_report), \
         patch("uaporter.cli._confirm_existing_build_replacement", return_value=False), \
         patch("uaporter.cli.swap_to_linux", return_value=tmp_path / "out") as mock_swap:

        result = runner.invoke(main, ["port", str(game_dir), "--target", "linux"])
        assert mock_swap.call_count == 1


def test_port_linux_force_decompile_bypasses_swap(tmp_path: Path):
    from click.testing import CliRunner
    from uaporter.cli import main
    from uaporter.core.models import ScanReport, Backend, UnityVersion

    game_dir = tmp_path / "game"
    game_dir.mkdir()

    fake_report = ScanReport(
        game_path=game_dir,
        game_name="Game",
        data_dir=game_dir / "Game_Data",
        executable_path=game_dir / "Game.exe",
        unity_version=UnityVersion(2021, 3, 8, "f1"),
        backend=Backend.MONO,
        shader_platforms={15},  # OpenGL Core
    )

    runner = CliRunner()
    with patch("uaporter.cli.scan_game_directory", return_value=fake_report), \
         patch("uaporter.cli._confirm_existing_build_replacement", return_value=False), \
         patch("uaporter.cli.swap_to_linux") as mock_swap, \
         patch("uaporter.cli.ensure_unity_editor", return_value=Path("/bin/unity")), \
         patch("uaporter.toolchain.license_manager.UnityLicenseManager.ensure_valid_license", return_value=True), \
         patch("uaporter.android.decompiler.decompile_game", return_value=tmp_path / "proj"), \
         patch("uaporter.android.builder.run_headless_linux_build") as mock_build:

        result = runner.invoke(main, ["port", str(game_dir), "--target", "linux", "--force-decompile"])
        assert mock_swap.call_count == 0
        assert mock_build.call_count == 1

