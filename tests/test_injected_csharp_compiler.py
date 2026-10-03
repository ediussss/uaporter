"""Tests for offline compilation of all injected Unity C# scripts.

Verifies that every C# file UAPorter injects compiles against real Unity engine
and editor assemblies, across installed Unity editor versions, and catches
compile regressions like missing imports (CS0246) or syntax errors.
"""

from __future__ import annotations

from pathlib import Path
import pytest

from uaporter.toolchain.csharp_compiler import (
    UnityCSharpCompiler,
    compute_unity_version_defines,
)
from uaporter.android.injector import inject_android_assets
from uaporter.android.project_patcher import (
    inject_runtime_compatibility_shims,
    enhance_build_reliability,
    unify_unity_defines_and_api_level,
)


def _setup_mock_decompiled_project(proj: Path, is_android: bool = False) -> list[Path]:
    """Populate a dummy project with all injected UAPorter C# scripts."""
    (proj / "Assets").mkdir(parents=True, exist_ok=True)
    (proj / "ProjectSettings").mkdir(parents=True, exist_ok=True)

    inject_runtime_compatibility_shims(proj)
    enhance_build_reliability(proj)
    unify_unity_defines_and_api_level(proj)
    inject_android_assets(proj, is_android=is_android)

    cs_files = sorted(list((proj / "Assets").rglob("*.cs")))
    assert cs_files, "Expected injected C# scripts in project"
    return cs_files


def test_compute_unity_version_defines():
    """Verify standard defines generated for different Unity versions."""
    d2020 = compute_unity_version_defines("2020.3.15f1")
    assert "UNITY_2020" in d2020
    assert "UNITY_2020_3" in d2020
    assert "UNITY_2018_1_OR_NEWER" in d2020
    assert "UNITY_2020_3_OR_NEWER" in d2020

    d6000 = compute_unity_version_defines("6000.0.58f2")
    assert "UNITY_6000" in d6000
    assert "UNITY_2021_1_OR_NEWER" in d6000
    assert "UNITY_2022_1_OR_NEWER" in d6000


def test_injected_csharp_compiles_on_all_installed_editors(tmp_path: Path):
    """Compile every injected script for Linux and Android targets against real Unity assemblies."""
    compilers = UnityCSharpCompiler.discover_installed()
    if not compilers:
        pytest.skip("No installed Unity editors found under ~/.uaporter/unity/ or Unity Hub.")

    for compiler in compilers:
        ver_tag = str(compiler.unity_version or "unknown").replace(".", "_")

        for is_android in (False, True):
            platform_tag = "android" if is_android else "linux"
            proj = tmp_path / f"proj_{ver_tag}_{platform_tag}"
            _setup_mock_decompiled_project(proj, is_android=is_android)

            rt_res, ed_res = compiler.compile_project_injected_scripts(
                proj,
                is_android=is_android,
                output_dir=proj / "build",
            )

            assert rt_res.success, (
                f"[{compiler.unity_version}] [{platform_tag}] Injected runtime C# failed to compile:\n"
                f"{rt_res.summary()}"
            )
            assert ed_res is not None and ed_res.success, (
                f"[{compiler.unity_version}] [{platform_tag}] Injected editor C# failed to compile:\n"
                f"{ed_res.summary() if ed_res else 'Editor assembly not compiled'}"
            )


def test_offline_compiler_catches_cs0246_missing_generic_collections(tmp_path: Path):
    """Verify that removing System.Collections.Generic qualification triggers CS0246."""
    compilers = UnityCSharpCompiler.discover_installed()
    if not compilers:
        pytest.skip("No installed Unity editors found for compilation test.")

    compiler = compilers[0]
    proj = tmp_path / "proj_cs0246_test"
    _setup_mock_decompiled_project(proj, is_android=False)

    # Intentionally revert the fix to unqualified new List<string>()
    shim = proj / "Assets" / "Scripts" / "Runtime" / "UAPorterRuntimeCompatibility.cs"
    original = shim.read_text(encoding="utf-8")
    assert "System.Collections.Generic.List<string>" in original
    broken = original.replace("System.Collections.Generic.List<string>", "List<string>")
    shim.write_text(broken, encoding="utf-8")

    rt_res, _ = compiler.compile_project_injected_scripts(
        proj,
        is_android=False,
        output_dir=proj / "build",
    )

    assert not rt_res.success, "Compiler must reject unqualified List<string> without import"
    assert "CS0246" in rt_res.raw_output, f"Expected CS0246 in compiler output: {rt_res.raw_output}"
    assert "List" in rt_res.raw_output


def test_offline_compiler_catches_syntax_error(tmp_path: Path):
    """Verify that an intentional syntax error in an injected template is caught and names the file."""
    compilers = UnityCSharpCompiler.discover_installed()
    if not compilers:
        pytest.skip("No installed Unity editors found for compilation test.")

    compiler = compilers[0]
    proj = tmp_path / "proj_syntax_error_test"
    _setup_mock_decompiled_project(proj, is_android=False)

    # Corrupt an editor script with a syntax error
    validator = proj / "Assets" / "Scripts" / "Editor" / "UAPorterBuildValidator.cs"
    corrupt = validator.read_text(encoding="utf-8") + "\nthis is deliberate syntax error;;\n"
    validator.write_text(corrupt, encoding="utf-8")

    rt_res, ed_res = compiler.compile_project_injected_scripts(
        proj,
        is_android=False,
        output_dir=proj / "build",
    )

    assert rt_res.success, "Runtime assembly should compile cleanly"
    assert ed_res is not None and not ed_res.success, "Editor assembly must fail with syntax error"
    assert "UAPorterBuildValidator.cs" in ed_res.raw_output
