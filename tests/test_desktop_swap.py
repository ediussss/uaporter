"""Tests for desktop player swap and Steam Deck wrappers."""

from pathlib import Path
from uaporter.core.models import Backend, ScanReport, UnityVersion
from uaporter.desktop.steamdeck import generate_gamescope_wrapper, generate_desktop_entry
from uaporter.desktop.swapper import swap_to_linux


def test_gamescope_wrapper_generation(tmp_path: Path):
    wrapper = generate_gamescope_wrapper(tmp_path, "Karlson.x86_64")
    assert wrapper.exists()
    content = wrapper.read_text()
    assert "gamescope -W 1280 -H 800" in content
    assert "-force-vulkan" in content
    assert "Karlson.x86_64" in content


def test_desktop_entry_generation(tmp_path: Path):
    exe_path = tmp_path / "Karlson.x86_64"
    exe_path.touch()
    desktop_file = generate_desktop_entry(tmp_path, "Karlson", exe_path)
    assert desktop_file.exists()
    content = desktop_file.read_text()
    assert "Name=Karlson" in content
    assert f"Exec=\"{exe_path.resolve()}\"" in content


def test_swap_to_linux(tmp_path: Path):
    game_dir = tmp_path / "src_game"
    game_dir.mkdir()
    (game_dir / "Karlson.exe").touch()
    data_dir = game_dir / "Karlson_Data"
    data_dir.mkdir()
    (data_dir / "data.unity3d").touch()

    out_dir = tmp_path / "linux_out"

    report = ScanReport(
        game_path=game_dir,
        game_name="Karlson",
        data_dir=data_dir,
        executable_path=game_dir / "Karlson.exe",
        unity_version=UnityVersion(2019, 3, 15, "f1"),
        backend=Backend.MONO,
    )

    swap_to_linux(report, out_dir, allow_stub=True)

    assert (out_dir / "Karlson_Data").is_dir()
    assert (out_dir / "Karlson_Data" / "data.unity3d").is_file()
    assert (out_dir / "Karlson.x86_64").is_file()
    assert (out_dir / "run_Karlson.x86_64.sh").is_file()
    assert (out_dir / "Karlson.desktop").is_file()


def test_swap_to_linux_fails_fast_when_no_player(tmp_path: Path):
    import pytest
    game_dir = tmp_path / "src_game"
    game_dir.mkdir()
    (game_dir / "Karlson.exe").touch()
    data_dir = game_dir / "Karlson_Data"
    data_dir.mkdir()
    (data_dir / "data.unity3d").touch()

    out_dir = tmp_path / "linux_out"

    report = ScanReport(
        game_path=game_dir,
        game_name="Karlson",
        data_dir=data_dir,
        executable_path=game_dir / "Karlson.exe",
        unity_version=UnityVersion(9999, 0, 0, "f1"),
        backend=Backend.MONO,
    )

    with pytest.raises(RuntimeError, match="No pre-compiled Linux Standalone player binary found"):
        swap_to_linux(report, out_dir, allow_stub=False)

    # Output directory must not have copied data_dir
    assert not (out_dir / "Karlson_Data").exists()


def test_swap_to_linux_rollback_on_error(tmp_path: Path):
    from unittest.mock import patch
    import pytest
    game_dir = tmp_path / "src_game"
    game_dir.mkdir()
    (game_dir / "Karlson.exe").touch()
    data_dir = game_dir / "Karlson_Data"
    data_dir.mkdir()
    (data_dir / "data.unity3d").touch()

    out_dir = tmp_path / "linux_out"

    report = ScanReport(
        game_path=game_dir,
        game_name="Karlson",
        data_dir=data_dir,
        executable_path=game_dir / "Karlson.exe",
        unity_version=UnityVersion(2019, 3, 15, "f1"),
        backend=Backend.MONO,
    )

    with patch("uaporter.desktop.swapper.patch_graphics_apis", side_effect=RuntimeError("Graphics patch failure")):
        with pytest.raises(RuntimeError, match="Graphics patch failure"):
            swap_to_linux(report, out_dir, allow_stub=True)

    # Rollback must have cleaned up the output directory
    assert not out_dir.exists() or not (out_dir / "Karlson_Data").exists()


def test_find_local_linux_player_modern_variation(tmp_path: Path):
    from unittest.mock import patch
    from uaporter.desktop.swapper import find_local_linux_player

    fake_unity = tmp_path / ".uaporter" / "unity" / "2021.3.8f1"
    var_dir = fake_unity / "Editor" / "Data" / "PlaybackEngines" / "LinuxStandaloneSupport" / "Variations" / "linux64_player_nondevelopment_mono"
    var_dir.mkdir(parents=True)
    fake_player = var_dir / "LinuxPlayer"
    fake_player.touch()

    with patch("pathlib.Path.home", return_value=tmp_path):
        res = find_local_linux_player(UnityVersion(2021, 3, 8, "f1"))
        assert res is not None
        assert res[0] == fake_player
        assert res[1] == var_dir


def test_purge_stale_data_unity3d(tmp_path: Path):
    from uaporter.android.builder import _purge_stale_data_unity3d

    out_dir = tmp_path / "build_output"
    data_dir = out_dir / "Game_Data"
    data_dir.mkdir(parents=True)
    stale_archive = data_dir / "data.unity3d"
    stale_archive.touch()

    # Also test output root data.unity3d and another _Data folder
    root_archive = out_dir / "data.unity3d"
    root_archive.touch()
    other_data = out_dir / "Extra_Data"
    other_data.mkdir()
    other_archive = other_data / "data.unity3d"
    other_archive.touch()

    assert stale_archive.is_file()
    assert root_archive.is_file()
    assert other_archive.is_file()

    _purge_stale_data_unity3d(out_dir, data_dir)
    assert not stale_archive.exists()
    assert not root_archive.exists()
    assert not other_archive.exists()


def test_find_local_linux_player_major_minor_hub_match(tmp_path: Path):
    from unittest.mock import patch
    from uaporter.desktop.swapper import find_local_linux_player

    hub_editor_dir = tmp_path / "Hub" / "2021.3.8f1" / "Editor"
    var_dir = hub_editor_dir / "Data" / "PlaybackEngines" / "LinuxStandaloneSupport" / "Variations" / "linux64_player_nondevelopment_mono"
    var_dir.mkdir(parents=True)
    fake_player = var_dir / "LinuxPlayer"
    fake_player.touch()
    hub_bin = hub_editor_dir / "Unity"
    hub_bin.touch()

    with patch("uaporter.toolchain.hub_bridge.UnityHubBridge.get_installed_editors", return_value=[("2021.3.8f1", hub_bin)]):
        # Target game has 2021.3.16f1; should match 2021.3.8f1 playback engines by major.minor
        res = find_local_linux_player(UnityVersion(2021, 3, 16, "f1"))
        assert res is not None
        assert res[0] == fake_player
        assert res[1] == var_dir


def test_swap_to_linux_extraction_missing_binary_raises_and_rolls_back(tmp_path: Path):
    import pytest
    import tarfile
    from uaporter.desktop.swapper import swap_to_linux

    game_dir = tmp_path / "src_game"
    game_dir.mkdir()
    (game_dir / "Game.exe").touch()
    data_dir = game_dir / "Game_Data"
    data_dir.mkdir()
    (data_dir / "data.unity3d").touch()

    # Create dummy tar.xz without LinuxPlayer
    archive_file = tmp_path / "empty_player.tar.xz"
    with tarfile.open(archive_file, "w:xz") as tar:
        pass

    out_dir = tmp_path / "out"

    report = ScanReport(
        game_path=game_dir,
        game_name="Game",
        data_dir=data_dir,
        executable_path=game_dir / "Game.exe",
        unity_version=UnityVersion(2021, 3, 8, "f1"),
        backend=Backend.MONO,
    )

    with pytest.raises(RuntimeError, match="LinuxPlayer binary was not found"):
        swap_to_linux(report, out_dir, player_archive_path=archive_file, allow_stub=False)

    # Rollback must leave no data dir in out_dir
    assert not out_dir.exists() or not (out_dir / "Game_Data").exists()

