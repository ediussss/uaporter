import json
from pathlib import Path
from uaporter.android.project_patcher import (
    is_hdrp_project,
    get_essential_packages_for_unity,
    clean_deadbeef_references,
    remap_package_guids,
    patch_decompiled_project,
    sanitize_render_pipeline_settings,
)
from uaporter.desktop.stubs.stub_manager import StubManager
from uaporter.core.models import UnityVersion


def test_is_hdrp_project_detection(tmp_path: Path):
    project_dir = tmp_path / "project"
    project_dir.mkdir()
    assets = project_dir / "Assets"
    assets.mkdir()
    mb = assets / "MonoBehaviour"
    mb.mkdir()
    (mb / "HDRenderPipelineAsset.asset").write_text("%YAML 1.1\nMonoBehaviour:\n  m_Name: HDRenderPipelineAsset", encoding="utf-8")

    assert is_hdrp_project(project_dir) is True


def test_get_essential_packages_hdrp():
    v_unity6 = UnityVersion(6000, 0, 0)
    pkgs = get_essential_packages_for_unity(v_unity6, is_hdrp=True)
    assert "com.unity.render-pipelines.high-definition" in pkgs
    assert pkgs["com.unity.render-pipelines.high-definition"] == "17.0.4"
    assert "com.unity.render-pipelines.core" in pkgs

    v_2022 = UnityVersion(2022, 3, 0)
    pkgs_2022 = get_essential_packages_for_unity(v_2022, is_hdrp=True)
    assert pkgs_2022["com.unity.render-pipelines.high-definition"] == "14.0.11"


def test_clean_deadbeef_references(tmp_path: Path):
    project_dir = tmp_path / "project"
    assets = project_dir / "Assets"
    assets.mkdir(parents=True)
    scene_file = assets / "test.unity"
    scene_text = (
        "---\n"
        "GameObject:\n"
        "  m_Component:\n"
        "  - component: {fileID: 100}\n"
        "  - component: {fileID: 200000, guid: 0000000deadbeef15deadf00d0000000, type: 3}\n"
        "  - component: {fileID: 300}\n"
        "  matchLight: {fileID: 0, guid: 0000000deadbeef15deadf00d0000000, type: 3}\n"
    )
    scene_file.write_text(scene_text, encoding="utf-8")

    cleaned = clean_deadbeef_references(project_dir)
    assert cleaned == 1
    result = scene_file.read_text(encoding="utf-8")
    assert "deadbeef" not in result
    assert "matchLight: {fileID: 0}" in result
    assert "fileID: 200000" not in result


def test_remap_tmp_dropdown_guid(tmp_path: Path):
    project_dir = tmp_path / "project"
    assets = project_dir / "Assets"
    assets.mkdir(parents=True)
    scene = assets / "scene.unity"
    # TMP_Dropdown with official package conversion fileID 1148083418 and DLL guid
    scene.write_text(
        "m_Script: {fileID: 1148083418, guid: 89f0137620f6af44b9ba852b4190e64e, type: 3}",
        encoding="utf-8"
    )

    count = remap_package_guids(project_dir)
    assert count == 1
    assert "guid: 7b743370ac3e4ec2a1668f5455a8ef8a" in scene.read_text(encoding="utf-8")


def test_stub_manager_deploy_linux_stubs(tmp_path: Path):
    target_dir = tmp_path / "game"
    target_dir.mkdir()
    plugins_dir = target_dir / "Plugins" / "x86_64"

    mgr = StubManager(target_dir)
    actions = mgr.deploy_linux_stubs(plugins_dir, ["fmodstudio.dll", "resonanceaudio.dll"])
    assert len(actions) >= 2
    assert (plugins_dir / "libfmodstudio.so").is_file()
    assert (plugins_dir / "libfmod.so").is_file()
    assert (plugins_dir / "libresonanceaudio.so").is_file()


def test_sanitize_render_pipeline_settings_hdrp_preservation(tmp_path: Path):
    project_dir = tmp_path / "project"
    ps_dir = project_dir / "ProjectSettings"
    ps_dir.mkdir(parents=True)
    assets_dir = project_dir / "Assets" / "MonoBehaviour"
    assets_dir.mkdir(parents=True)

    hdrp_asset = assets_dir / "HDRenderPipelineAsset.asset"
    hdrp_asset.write_text("%YAML 1.1\nMonoBehaviour:\n  m_Name: HDRenderPipelineAsset", encoding="utf-8")
    hdrp_meta = assets_dir / "HDRenderPipelineAsset.asset.meta"
    hdrp_meta.write_text("guid: 68eeeee8be453cb4fb5ddf9719c80c50", encoding="utf-8")

    graphics = ps_dir / "GraphicsSettings.asset"
    # Scenario: previously cleared to fileID 0
    graphics.write_text("m_CustomRenderPipeline: {fileID: 0}", encoding="utf-8")

    patches = sanitize_render_pipeline_settings(project_dir)
    content = graphics.read_text(encoding="utf-8")
    assert "guid: 68eeeee8be453cb4fb5ddf9719c80c50" in content
    assert any("Restored active render pipeline" in p for p in patches)


def test_clean_duplicate_package_assemblies(tmp_path: Path):
    from uaporter.android.project_patcher import clean_duplicate_package_assemblies

    proj = tmp_path / "project"
    assets_plugins = proj / "Assets" / "Plugins"
    assets_plugins.mkdir(parents=True)

    burst_dll = assets_plugins / "Unity.Burst.dll"
    burst_dll.write_text("dummy", encoding="utf-8")
    burst_meta = assets_plugins / "Unity.Burst.dll.meta"
    burst_meta.write_text("guid: dummy", encoding="utf-8")

    custom_dll = assets_plugins / "MyCustomPlugin.dll"
    custom_dll.write_text("keep me", encoding="utf-8")

    removed = clean_duplicate_package_assemblies(proj)
    assert len(removed) >= 1
    assert not burst_dll.exists()
    assert not burst_meta.exists()
    assert custom_dll.exists()


def test_runtime_compatibility_fmod_and_lights(tmp_path: Path):
    from uaporter.android.project_patcher import inject_runtime_compatibility_shims

    proj = tmp_path / "project"
    (proj / "Assets").mkdir(parents=True)

    inject_runtime_compatibility_shims(proj)
    shim_file = proj / "Assets" / "Scripts" / "Runtime" / "UAPorterRuntimeCompatibility.cs"
    assert shim_file.is_file()
    content = shim_file.read_text(encoding="utf-8")
    assert "EnsureFMODPlatform()" in content
    assert "HealSerializedLights()" in content
    assert "FindCurrentPlatform" in content


def test_sanitize_fmod_platform_settings(tmp_path: Path):
    from uaporter.android.project_patcher import sanitize_fmod_platform_settings

    proj = tmp_path / "project"
    res_dir = proj / "Assets" / "Resources"
    res_dir.mkdir(parents=True)

    fmod_plat = res_dir / "FMODStudioSettingsPlatform_0.asset"
    fmod_plat.write_text("""%YAML 1.1
MonoBehaviour:
  identifier: default
  OutputTypeName:
  active: 1
""", encoding="utf-8")

    patches = sanitize_fmod_platform_settings(proj)
    assert len(patches) >= 1
    content = fmod_plat.read_text(encoding="utf-8")
    assert "OutputTypeName: AUTODETECT" in content


def test_remap_hdrp_package_guids(tmp_path: Path):
    from uaporter.android.project_patcher import remap_package_guids

    proj = tmp_path / "project"
    assets_dir = proj / "Assets"
    assets_dir.mkdir(parents=True)

    bloom_asset = assets_dir / "Bloom.asset"
    bloom_asset.write_text("""%YAML 1.1
MonoBehaviour:
  m_Script: {fileID: 1962162860, guid: 48132c8dbc97f956e52e75e839ab46f9, type: 3}
  m_Name: Bloom
""", encoding="utf-8")

    scene_file = assets_dir / "level0.unity"
    scene_file.write_text("""%YAML 1.1
MonoBehaviour:
  m_Script: {fileID: -791748507, guid: 48132c8dbc97f956e52e75e839ab46f9, type: 3}
""", encoding="utf-8")

    remapped = remap_package_guids(proj)
    assert remapped == 2

    bloom_text = bloom_asset.read_text(encoding="utf-8")
    assert "fileID: 11500000, guid: 24f077503be6ae942a1e1245dbd53ea9, type: 3" in bloom_text

    scene_text = scene_file.read_text(encoding="utf-8")
    assert "fileID: 11500000, guid: 7a68c43fe1f2a47cfa234b5eeaa98012, type: 3" in scene_text


def test_remap_timeline_package_guids(tmp_path: Path):
    from uaporter.android.project_patcher import remap_package_guids

    proj = tmp_path / "project"
    assets_dir = proj / "Assets"
    assets_dir.mkdir(parents=True)

    sig_asset = assets_dir / "SignalEmitter.asset"
    sig_asset.write_text("""%YAML 1.1
MonoBehaviour:
  m_Script: {fileID: 619702795, guid: 1f79187d04fa6fdd168e19d4bafe7dfa, type: 3}
""", encoding="utf-8")

    scene_file = assets_dir / "level0.unity"
    scene_file.write_text("""%YAML 1.1
MonoBehaviour:
  m_Script: {fileID: -1490623707, guid: 1f79187d04fa6fdd168e19d4bafe7dfa, type: 3}
""", encoding="utf-8")

    remapped = remap_package_guids(proj)
    assert remapped == 2

    sig_text = sig_asset.read_text(encoding="utf-8")
    assert "fileID: 11500000, guid: 15c38f6fa1940124db1ab7f6fe7268d1, type: 3" in sig_text

    scene_text = scene_file.read_text(encoding="utf-8")
    assert "fileID: 11500000, guid: e52de21a22b6dd44c9cc19f810c65059, type: 3" in scene_text


def test_sanitize_fmod_plugins_has_value(tmp_path: Path):
    from uaporter.android.project_patcher import sanitize_fmod_platform_settings

    proj = tmp_path / "project"
    res_dir = proj / "Assets" / "Resources"
    res_dir.mkdir(parents=True)

    fmod_plat = res_dir / "FMODStudioSettingsPlatform_1.asset"
    fmod_plat.write_text("""%YAML 1.1
MonoBehaviour:
  Plugins:
    Value: []
    HasValue: 0
  StaticPlugins:
    Value: []
    HasValue: 0
""", encoding="utf-8")

    patches = sanitize_fmod_platform_settings(proj)
    assert len(patches) >= 1
    content = fmod_plat.read_text(encoding="utf-8")
    assert "Plugins:\n    Value: []\n    HasValue: 1" in content
    assert "StaticPlugins:\n    Value: []\n    HasValue: 1" in content


