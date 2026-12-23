"""Tests for Unity Editor binary integrity verification, atomic installation, and recovery."""

import struct
from pathlib import Path
from unittest.mock import patch, MagicMock
import pytest

from uaporter.core.models import UnityVersion
from uaporter.toolchain.unity_manager import UnityManager, INSTALL_MARKER_NAME
from uaporter.toolchain.cache import CacheManager
from uaporter.toolchain.hub_bridge import UnityHubBridge
from uaporter.android.builder import _run_build_with_self_healing, UnityBuildError


def _create_mock_elf64(path: Path, expected_size: int, actual_size: int):
    """Create a synthesized 64-bit ELF file with specific header offsets."""
    hdr = bytearray(64)
    hdr[0:4] = b"\x7fELF"
    hdr[4] = 2  # 64-bit
    hdr[5] = 1  # little-endian
    hdr[6] = 1  # version 1
    # e_shoff at offset 40 (8 bytes)
    e_shentsize = 64
    e_shnum = 5
    e_shoff = max(64, expected_size - (e_shentsize * e_shnum))
    struct.pack_into("<Q", hdr, 40, e_shoff)
    struct.pack_into("<H", hdr, 58, e_shentsize)
    struct.pack_into("<H", hdr, 60, e_shnum)

    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "wb") as f:
        f.write(hdr)
        if actual_size > 64:
            f.write(b"\x00" * (actual_size - 64))


def test_verify_binary_integrity_truncated_elf(tmp_path: Path):
    elf_file = tmp_path / "Unity"
    _create_mock_elf64(elf_file, expected_size=10000, actual_size=500)

    ok, reason = UnityManager.verify_binary_integrity(elf_file)
    assert not ok
    assert "Truncated 64-bit ELF" in reason
    assert "500" in reason
    assert "10000" in reason


def test_verify_binary_integrity_valid_elf(tmp_path: Path):
    elf_file = tmp_path / "Unity"
    _create_mock_elf64(elf_file, expected_size=1000, actual_size=1000)

    ok, reason = UnityManager.verify_binary_integrity(elf_file)
    assert ok
    assert "Valid 64-bit ELF" in reason


def test_verify_binary_integrity_empty_or_missing(tmp_path: Path):
    missing_file = tmp_path / "does_not_exist"
    ok, reason = UnityManager.verify_binary_integrity(missing_file)
    assert not ok
    assert "File not found" in reason

    empty_file = tmp_path / "empty"
    empty_file.touch()
    ok, reason = UnityManager.verify_binary_integrity(empty_file)
    assert not ok
    assert "empty" in reason


def test_verify_binary_integrity_scripts_and_pe(tmp_path: Path):
    # Test script stub
    script_file = tmp_path / "script.sh"
    script_file.write_text("#!/bin/bash\necho hello\n")
    ok, reason = UnityManager.verify_binary_integrity(script_file)
    assert ok
    assert "Executable script" in reason

    # Test PE stub
    pe_file = tmp_path / "Unity.exe"
    pe_data = bytearray(512)
    pe_data[0:2] = b"MZ"
    struct.pack_into("<I", pe_data, 60, 128)  # e_lfanew
    pe_file.write_bytes(pe_data)
    ok, reason = UnityManager.verify_binary_integrity(pe_file)
    assert ok
    assert "Valid PE" in reason


def test_verify_editor_marker_cache(tmp_path: Path):
    editor_path = tmp_path / "2021.3.8f1" / "Editor" / "Unity"
    _create_mock_elf64(editor_path, expected_size=500, actual_size=500)

    # Place marker
    marker = tmp_path / "2021.3.8f1" / INSTALL_MARKER_NAME
    marker.write_text("500\n")

    ok, reason = UnityManager.verify_editor(editor_path, run_smoke=False)
    assert ok
    assert "marker present" in reason


def test_hub_bridge_filters_corrupted_editor(tmp_path: Path):
    hub_dir = tmp_path / ".uaporter" / "unity"
    corrupt_editor = hub_dir / "2021.3.8f1" / "Editor" / "Unity"
    _create_mock_elf64(corrupt_editor, expected_size=10000, actual_size=200)

    valid_editor = hub_dir / "2019.4.40f1" / "Editor" / "Unity"
    _create_mock_elf64(valid_editor, expected_size=500, actual_size=500)

    with patch("platform.system", return_value="Linux"):
        with patch.object(Path, "home", return_value=tmp_path):
            editors = UnityHubBridge.get_installed_editors()
            versions = [v for v, p in editors]
            assert "2021.3.8f1" not in versions
            assert "2019.4.40f1" in versions


def test_archive_validity_check(tmp_path: Path):
    archive_xz = tmp_path / "test.tar.xz"
    # XZ header \xfd7zXZ\x00 and footer YZ
    xz_data = b"\xfd7zXZ\x00" + (b"\x00" * 2000) + b"YZ"
    archive_xz.write_bytes(xz_data)

    assert UnityManager.is_archive_valid(archive_xz, deep_check=False)

    # Corrupted footer
    corrupt_xz = tmp_path / "corrupt.tar.xz"
    corrupt_xz.write_bytes(b"\xfd7zXZ\x00" + (b"\x00" * 2000) + b"XX")
    assert not UnityManager.is_archive_valid(corrupt_xz, deep_check=False)


def test_builder_diagnoses_corrupted_editor(tmp_path: Path):
    corrupt_editor = tmp_path / "Unity"
    _create_mock_elf64(corrupt_editor, expected_size=50000, actual_size=1000)

    cmd = [str(corrupt_editor), "-batchmode"]
    project_path = tmp_path / "Project"
    project_path.mkdir(parents=True)
    out_path = tmp_path / "out.x86_64"
    log_path = tmp_path / "build.log"

    mock_proc = MagicMock()
    mock_proc.poll.return_value = -11
    mock_proc.returncode = -11

    with patch("subprocess.Popen", return_value=mock_proc):
        with pytest.raises(UnityBuildError) as exc_info:
            _run_build_with_self_healing(
                cmd=cmd,
                project_path=project_path,
                output_path=out_path,
                log_file_path=log_path,
                build_type="Linux",
                task_title="Test Build",
                original_data_dir=None,
            )

    err = str(exc_info.value)
    assert "is corrupted" in err
    assert "Truncated 64-bit ELF" in err
    assert "uaporter doctor --repair" in err
