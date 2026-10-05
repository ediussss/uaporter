"""Tests for TextMeshPro shader restoration and dummy shader replacement."""

from pathlib import Path
import json
from uaporter.android.project_patcher import restore_textmeshpro_shaders, patch_decompiled_project


def test_restore_textmeshpro_dummy_shaders(tmp_path: Path):
    """Test that dummy TextMeshPro shaders are replaced with authentic ones and GUIDs are preserved."""
    proj = tmp_path / "TestProject"
    shaders_dir = proj / "Assets" / "Resources" / "shaders"
    shaders_dir.mkdir(parents=True)

    # 1. Create a dummy TextMeshPro Distance Field shader
    dummy_code = (
        'Shader "TextMeshPro/Distance Field" {\n'
        '  //DummyShaderTextExporter\n'
        '  SubShader {\n'
        '    Tags { "RenderType"="Opaque" }\n'
        '    CGPROGRAM\n'
        '    #pragma surface surf Standard\n'
        '    ENDCG\n'
        '  }\n'
        '}\n'
    )
    shader_file = shaders_dir / "TextMeshPro_Distance Field.shader"
    shader_file.write_text(dummy_code, encoding="utf-8")

    meta_file = shaders_dir / "TextMeshPro_Distance Field.shader.meta"
    original_guid = "520a9015d20eec441bc5788509f9898b"
    meta_file.write_text(f"fileFormatVersion: 2\nguid: {original_guid}\n", encoding="utf-8")

    # 2. Create a dummy Mobile Distance Field shader
    mobile_dummy_code = (
        'Shader "TextMeshPro/Mobile/Distance Field" {\n'
        '  //DummyShaderTextExporter\n'
        '  SubShader { Tags { "RenderType"="Opaque" } }\n'
        '}\n'
    )
    mobile_shader_file = shaders_dir / "TextMeshPro_Mobile_Distance Field.shader"
    mobile_shader_file.write_text(mobile_dummy_code, encoding="utf-8")

    mobile_meta_file = shaders_dir / "TextMeshPro_Mobile_Distance Field.shader.meta"
    mobile_guid = "1e70b8c5df1c1134786992f46b370ea2"
    mobile_meta_file.write_text(f"fileFormatVersion: 2\nguid: {mobile_guid}\n", encoding="utf-8")

    # 3. Create a non-dummy custom shader that should NOT be modified
    custom_shader = shaders_dir / "CustomUnlit.shader"
    custom_shader.write_text('Shader "Custom/Unlit" { SubShader {} }', encoding="utf-8")

    # 4. Create dummy CGProgram .asset and .asset.meta
    dummy_asset = shaders_dir / "TMPro.asset"
    dummy_asset.write_text("%YAML 1.1\nCGProgram:", encoding="utf-8")
    dummy_asset_meta = shaders_dir / "TMPro.asset.meta"
    dummy_asset_meta.write_text("guid: 12345\n", encoding="utf-8")

    # Run restoration
    patches = restore_textmeshpro_shaders(proj)

    assert len(patches) >= 2
    # Verify dummy code is gone and replaced with genuine SDF shader
    new_content = shader_file.read_text(encoding="utf-8")
    assert "//DummyShaderTextExporter" not in new_content
    assert "Blend One OneMinusSrcAlpha" in new_content
    assert "_FaceColor" in new_content

    # Verify GUID was strictly preserved
    assert f"guid: {original_guid}" in meta_file.read_text(encoding="utf-8")

    # Verify mobile shader was also restored
    new_mobile_content = mobile_shader_file.read_text(encoding="utf-8")
    assert "//DummyShaderTextExporter" not in new_mobile_content
    assert "Blend One OneMinusSrcAlpha" in new_mobile_content
    assert f"guid: {mobile_guid}" in mobile_meta_file.read_text(encoding="utf-8")

    # Verify custom shader was untouched
    assert custom_shader.read_text(encoding="utf-8") == 'Shader "Custom/Unlit" { SubShader {} }'

    # Verify includes were injected
    assert (shaders_dir / "TMPro.cginc").is_file()
    assert (shaders_dir / "TMPro_Properties.cginc").is_file()
    assert (shaders_dir / "TMPro_Surface.cginc").is_file()

    # Verify dummy .asset and .asset.meta were deleted
    assert not dummy_asset.exists()
    assert not dummy_asset_meta.exists()


def test_restore_standard_tmp_shaders_fallback(tmp_path: Path):
    """Test fallback provisioning when project has TMP dependency but no shaders in Assets."""
    proj = tmp_path / "FallbackProject"
    assets_dir = proj / "Assets"
    assets_dir.mkdir(parents=True)
    pkgs_dir = proj / "Packages"
    pkgs_dir.mkdir(parents=True)
    manifest = pkgs_dir / "manifest.json"
    manifest.write_text(json.dumps({"dependencies": {"com.unity.textmeshpro": "2.0.0"}}), encoding="utf-8")

    patches = restore_textmeshpro_shaders(proj)
    assert any("Provisioned standard TextMeshPro shader resources" in p for p in patches)

    dest = assets_dir / "TextMesh Pro" / "Resources" / "Shaders"
    assert (dest / "TMP_SDF.shader").is_file()
    assert (dest / "TMP_SDF-Mobile.shader").is_file()
    assert (dest / "TMPro.cginc").is_file()

def test_restore_postprocessing_dummy_shaders_from_package_cache(tmp_path: Path):
    from uaporter.android.project_patcher import restore_postprocessing_shaders

    project = tmp_path / "PostProcessingProject"
    shader_dir = project / "Assets" / "Shader"
    package_dir = (
        project / "Library" / "PackageCache" / "com.unity.postprocessing@2.1.7"
        / "PostProcessing" / "Shaders" / "Builtins"
    )
    shader_dir.mkdir(parents=True)
    package_dir.mkdir(parents=True)

    dummy = shader_dir / "Hidden_PostProcessing_Uber.shader"
    dummy.write_text(
        'Shader "Hidden/PostProcessing/Uber" {\n'
        '  //DummyShaderTextExporter\n'
        '  SubShader { }\n'
        '}\n',
        encoding="utf-8",
    )
    meta = dummy.with_suffix(".shader.meta")
    meta.write_text(
        "fileFormatVersion: 2\nguid: 1234567890abcdef1234567890abcdef\n",
        encoding="utf-8",
    )
    (package_dir / "Uber.shader").write_text(
        'Shader "Hidden/PostProcessing/Uber"\n{\n'
        "    HLSLINCLUDE\n"
        "    ENDHLSL\n"
        "}\n",
        encoding="utf-8",
    )
    (package_dir.parent / "StdLib.hlsl").write_text("// support include\n", encoding="utf-8")

    patches = restore_postprocessing_shaders(project)

    assert patches
    assert "DummyShaderTextExporter" not in dummy.read_text(encoding="utf-8")
    assert "HLSLINCLUDE" in dummy.read_text(encoding="utf-8")
    assert "1234567890abcdef1234567890abcdef" in meta.read_text(encoding="utf-8")
    assert (project / "Assets/Shader/PostProcessing/StdLib.hlsl").is_file()


def test_restore_postprocessing_uses_safe_fallback_without_package(tmp_path: Path):
    from uaporter.android.project_patcher import restore_postprocessing_shaders

    shader_dir = tmp_path / "Assets" / "Shader"
    shader_dir.mkdir(parents=True)
    shader = shader_dir / "Hidden_PostProcessing_Unavailable.shader"
    shader.write_text(
        'Shader "Hidden/PostProcessing/Unavailable" {\n'
        "  //DummyShaderTextExporter\n"
        "}\n",
        encoding="utf-8",
    )

    patches = restore_postprocessing_shaders(tmp_path)

    assert patches
    result = shader.read_text(encoding="utf-8")
    assert "DummyShaderTextExporter" not in result
    assert "#pragma vertex vert_img" in result
    assert "tex2D(_MainTex" in result


def test_patch_decompiled_project_integration(tmp_path: Path):
    """Integration test verifying patch_decompiled_project restores shaders alongside DLL and manifest patches."""
    proj = tmp_path / "FullProject"
    assets_dir = proj / "Assets"
    assets_dir.mkdir(parents=True)
    shaders_dir = assets_dir / "Resources" / "shaders"
    shaders_dir.mkdir(parents=True)

    dummy_shader = shaders_dir / "TextMeshPro_Sprite.shader"
    dummy_shader.write_text('Shader "TextMeshPro/Sprite" {\n//DummyShaderTextExporter\n}\n', encoding="utf-8")
    meta = shaders_dir / "TextMeshPro_Sprite.shader.meta"
    meta.write_text("guid: aaabbb111222\n", encoding="utf-8")

    managed_dir = tmp_path / "Game_Data" / "Managed"
    managed_dir.mkdir(parents=True)

    patches = patch_decompiled_project(proj, managed_dir)
    assert any("Restored authentic TextMeshPro shader" in p for p in patches)
    assert "DummyShaderTextExporter" not in dummy_shader.read_text(encoding="utf-8")
    assert "guid: aaabbb111222" in meta.read_text(encoding="utf-8")


def test_patch_unity_2018_manifest_dependencies(tmp_path: Path):
    """Test that Unity 2018 projects do not receive com.unity.ugui and receive textmeshpro 1.4.1."""
    proj = tmp_path / "Unity2018Project"
    proj.mkdir(parents=True)
    ps_dir = proj / "ProjectSettings"
    ps_dir.mkdir()
    (ps_dir / "ProjectVersion.txt").write_text("m_EditorVersion: 2018.4.14f1\n", encoding="utf-8")

    pkgs_dir = proj / "Packages"
    pkgs_dir.mkdir()
    manifest = pkgs_dir / "manifest.json"
    # Pre-populate with stale com.unity.ugui to test removal
    manifest.write_text(json.dumps({"dependencies": {"com.unity.ugui": "1.0.0"}}), encoding="utf-8")

    managed_dir = tmp_path / "Game_Data" / "Managed"
    managed_dir.mkdir(parents=True)

    patches = patch_decompiled_project(proj, managed_dir)
    assert any("Removed incompatible com.unity.ugui dependency for Unity 2018" in p for p in patches)

    data = json.loads(manifest.read_text(encoding="utf-8"))
    deps = data.get("dependencies", {})
    assert "com.unity.ugui" not in deps
    assert deps.get("com.unity.textmeshpro") == "1.4.1"
    assert deps.get("com.unity.postprocessing") == "2.1.7"


def test_restore_compute_shaders(tmp_path: Path):
    """Test that serialized ComputeShader assets are converted to cross-platform .compute files with preserved GUIDs."""
    from uaporter.android.project_patcher import restore_compute_shaders

    proj = tmp_path / "ComputeProject"
    cs_dir = proj / "Assets" / "ComputeShader"
    cs_dir.mkdir(parents=True)

    asset_file = cs_dir / "Compression.asset"
    asset_file.write_text("""%YAML 1.1
ComputeShader:
  m_Name: Compression
  variants:
  - kernels:
    - name: CSMain0
    - name: CSMain1
    - name: CSMain2
""", encoding="utf-8")

    meta_file = cs_dir / "Compression.asset.meta"
    guid = "450871529d525d4488e042c81310bccb"
    meta_file.write_text(f"fileFormatVersion: 2\nguid: {guid}\n", encoding="utf-8")

    patches = restore_compute_shaders(proj)
    assert any("Converted ComputeShader asset to native shader: Compression.compute" in p for p in patches)

    assert not asset_file.exists()
    assert not meta_file.exists()

    compute_file = cs_dir / "Compression.compute"
    compute_meta = cs_dir / "Compression.compute.meta"
    assert compute_file.is_file()
    assert compute_meta.is_file()

    compute_text = compute_file.read_text(encoding="utf-8")
    assert "#pragma kernel CSMain0" in compute_text
    assert "#pragma kernel CSMain1" in compute_text
    assert "#pragma kernel CSMain2" in compute_text
    assert "void CSMain0(uint3 id : SV_DispatchThreadID)" in compute_text
    assert "void CSMain1(uint3 id : SV_DispatchThreadID)" in compute_text
    assert f"guid: {guid}" in compute_meta.read_text(encoding="utf-8")


def test_patch_runtime_script_layouts(tmp_path: Path):
    """Test that runtime scripts with TextMeshPro dialogue updates are patched with ForceMeshUpdate and ForceRebuildLayoutImmediate."""
    from uaporter.android.project_patcher import patch_runtime_script_layouts

    proj = tmp_path / "ScriptProject"
    scripts_dir = proj / "Assets" / "Scripts"
    scripts_dir.mkdir(parents=True)

    dialog_script = scripts_dir / "DialogUI.cs"
    dialog_script.write_text("""using UnityEngine;
public class DialogUI : MonoBehaviour
{
    public void ShowDialog(string dialog)
    {
        _text.text = _dialog;
        _text.gameObject.SetActive(value: true);
        LeanTween.scale(_text.gameObject, Vector3.one, 0.33f);
    }
}
""", encoding="utf-8")

    patches = patch_runtime_script_layouts(proj)
    assert any("Patched TextMeshPro layout update in: DialogUI.cs" in p for p in patches)

    updated_code = dialog_script.read_text(encoding="utf-8")
    assert "_text.ForceMeshUpdate();" in updated_code
    assert "LayoutRebuilder.ForceRebuildLayoutImmediate(_text.rectTransform);" in updated_code


def test_get_essential_packages_for_unity():
    """Test essential packages mapping across Unity versions."""
    from uaporter.core.models import UnityVersion
    from uaporter.android.project_patcher import get_essential_packages_for_unity

    p2018_early = get_essential_packages_for_unity(UnityVersion(2018, 2, 21, "f1"))
    assert "com.unity.ugui" not in p2018_early
    assert p2018_early.get("com.unity.textmeshpro") == "1.2.4"

    p2018 = get_essential_packages_for_unity(UnityVersion(2018, 4, 14, "f1"))
    assert "com.unity.ugui" not in p2018
    assert p2018.get("com.unity.textmeshpro") == "1.4.1"

    p2019 = get_essential_packages_for_unity(UnityVersion(2019, 4, 8, "f1"))
    assert p2019.get("com.unity.ugui") == "1.0.0"
    assert p2019.get("com.unity.textmeshpro") == "2.0.0"
    p2019_urp = get_essential_packages_for_unity(
        UnityVersion(2019, 4, 8, "f1"), is_urp=True
    )
    assert p2019_urp.get("com.unity.render-pipelines.core") == "7.1.8"
    assert p2019_urp.get("com.unity.render-pipelines.universal") == "7.1.8"

    p2020 = get_essential_packages_for_unity(UnityVersion(2020, 3, 48, "f1"))
    assert p2020.get("com.unity.textmeshpro") == "3.0.6"

    p2021 = get_essential_packages_for_unity(UnityVersion(2021, 1, 4, "f1"))
    assert p2021.get("com.unity.textmeshpro") == "3.0.6"
    assert "com.unity.2d.sprite" in p2021

    p2021_lts = get_essential_packages_for_unity(
        UnityVersion(2021, 3, 15, "f1"), is_urp=True
    )
    assert p2021_lts.get("com.unity.textmeshpro") == "3.0.9"
    assert p2021_lts.get("com.unity.postprocessing") == "3.5.1"
    assert p2021_lts.get("com.unity.render-pipelines.core") == "12.1.7"


def test_sanitize_render_pipeline_apis_for_older_editor(tmp_path: Path):
    from uaporter.android.project_patcher import sanitize_render_pipeline_package_apis
    from uaporter.core.models import UnityVersion

    package = (
        tmp_path / "Library" / "PackageCache"
        / "com.unity.render-pipelines.universal@7.1.8" / "Editor"
    )
    package.mkdir(parents=True)
    source = package / "UniversalRenderPipelineCameraEditor.cs"
    source.write_text(
        "using System.Collections.Generic;\n"
        "interface IRemoveAdditionalDataContextualMenu<T> { "
        "void RemoveComponent(T component, IEnumerable<Component> dependencies); }\n"
        "class X : IRemoveAdditionalDataContextualMenu<Camera> {\n"
        "  public void RemoveComponent(Camera camera) {}\n"
        "  case GraphicsDeviceType.PlayStation5:\n"
        "}\n",
        encoding="utf-8",
    )

    patches = sanitize_render_pipeline_package_apis(
        tmp_path, UnityVersion(2019, 4, 8, "f1")
    )

    updated = (
        tmp_path
        / "UAPorterPackages"
        / "com.unity.render-pipelines.universal"
        / "Editor"
        / source.name
    ).read_text(encoding="utf-8")
    assert patches
    assert "RemoveComponent(Camera camera, I" in updated
    assert "GraphicsDeviceType.PlayStation5" not in updated
    assert not (
        tmp_path
        / "Library"
        / "PackageCache"
        / "com.unity.render-pipelines.universal@7.1.8"
    ).exists()


def test_sanitize_render_pipeline_apis_follows_declared_interface(tmp_path: Path):
    from uaporter.android.project_patcher import sanitize_render_pipeline_package_apis
    from uaporter.core.models import UnityVersion

    package = (
        tmp_path / "Packages" / "com.unity.render-pipelines.core@custom"
    )
    package.mkdir(parents=True)
    (package / "ContextualMenuDispatcher.cs").write_text(
        "using System.Collections.Generic;\n"
        "interface IRemoveAdditionalDataContextualMenu<T> { "
        "void RemoveComponent(T component, IEnumerable<Component> dependencies); }\n",
        encoding="utf-8",
    )
    source = package / "CameraEditor.cs"
    source.write_text(
        "class X : IRemoveAdditionalDataContextualMenu<Camera> { "
        "public void RemoveComponent(Camera camera) {} }\n",
        encoding="utf-8",
    )

    sanitize_render_pipeline_package_apis(
        tmp_path, UnityVersion(2022, 3, 0, "f1")
    )

    assert "IEnumerable<Component> dependencies" in source.read_text(
        encoding="utf-8"
    )


def test_sanitize_render_pipeline_apis_preserves_local_override_on_rerun(
    tmp_path: Path,
):
    from uaporter.android.project_patcher import sanitize_render_pipeline_package_apis
    from uaporter.core.models import UnityVersion

    package = tmp_path / "UAPorterPackages" / "com.unity.render-pipelines.universal"
    editor = package / "Editor"
    editor.mkdir(parents=True)
    (editor / "ContextualMenuDispatcher.cs").write_text(
        "using System.Collections.Generic;\n"
        "interface IRemoveAdditionalDataContextualMenu<T> { "
        "void RemoveComponent(T component, IEnumerable<Component> dependencies); }\n",
        encoding="utf-8",
    )
    source = editor / "UniversalRenderPipelineCameraEditor.cs"
    source.write_text(
        "class X : IRemoveAdditionalDataContextualMenu<Camera> { "
        "public void RemoveComponent(Camera camera) {} }\n",
        encoding="utf-8",
    )
    packages = tmp_path / "Packages"
    packages.mkdir()
    manifest = packages / "manifest.json"
    manifest.write_text(
        '{"dependencies": {"com.unity.render-pipelines.universal": "7.1.8"}}',
        encoding="utf-8",
    )
    (packages / "packages-lock.json").write_text("{}", encoding="utf-8")

    sanitize_render_pipeline_package_apis(
        tmp_path, UnityVersion(2019, 4, 8, "f1")
    )

    assert json.loads(manifest.read_text(encoding="utf-8"))["dependencies"][
        "com.unity.render-pipelines.universal"
    ] == "file:../UAPorterPackages/com.unity.render-pipelines.universal"
    assert not (packages / "packages-lock.json").exists()
    assert "IEnumerable<Component> dependencies" in source.read_text(
        encoding="utf-8"
    )


def test_sanitize_render_pipeline_apis_matches_renderer_core_dependency(
    tmp_path: Path,
):
    from uaporter.android.project_patcher import sanitize_render_pipeline_package_apis
    from uaporter.core.models import UnityVersion

    cache = tmp_path / "Library" / "PackageCache"
    urp = cache / "com.unity.render-pipelines.universal@7.1.8"
    core_old = cache / "com.unity.render-pipelines.core@7.1.8"
    core_required = cache / "com.unity.render-pipelines.core@7.3.1"
    for package in (urp, core_old, core_required):
        (package / "Editor").mkdir(parents=True)

    (urp / "package.json").write_text(
        json.dumps({
            "name": "com.unity.render-pipelines.universal",
            "version": "7.1.8",
            "dependencies": {"com.unity.render-pipelines.core": "7.3.1"},
        }),
        encoding="utf-8",
    )
    for package, name, version in (
        (core_old, "com.unity.render-pipelines.core", "7.1.8"),
        (core_required, "com.unity.render-pipelines.core", "7.3.1"),
    ):
        (package / "package.json").write_text(
            json.dumps({"name": name, "version": version}),
            encoding="utf-8",
        )
    (urp / "Editor" / "UniversalRenderPipelineCameraEditor.cs").write_text(
        "class X { public void RemoveComponent(Camera camera) {} }\n",
        encoding="utf-8",
    )

    sanitize_render_pipeline_package_apis(
        tmp_path, UnityVersion(2019, 4, 8, "f1")
    )

    local_core = tmp_path / "UAPorterPackages" / "com.unity.render-pipelines.core"
    assert json.loads((local_core / "package.json").read_text())["version"] == "7.3.1"


def test_disable_resolution_dialog(tmp_path: Path):
    """Test that displayResolutionDialog: 1 is changed to 0 and defaultCursor is sanitized in ProjectSettings.asset."""
    from uaporter.android.project_patcher import disable_resolution_dialog

    proj = tmp_path / "ResProj"
    ps_dir = proj / "ProjectSettings"
    ps_dir.mkdir(parents=True)
    ps_asset = ps_dir / "ProjectSettings.asset"
    ps_asset.write_text(
        "  displayResolutionDialog: 1\n  runInBackground: 1\n  defaultCursor: {fileID: 2800000, guid: abc123def, type: 3}\n",
        encoding="utf-8",
    )

    patches = disable_resolution_dialog(proj)
    assert any("Disabled deprecated resolution dialog" in p for p in patches)
    assert any("Sanitized defaultCursor" in p for p in patches)
    content = ps_asset.read_text(encoding="utf-8")
    assert "displayResolutionDialog: 0" in content
    assert "defaultCursor: {fileID: 0}" in content


def test_harmonize_tmp_text_alignment(tmp_path: Path):
    """Test that TextMeshPro alignment 65535 is harmonized to combined horizontal and vertical flags."""
    from uaporter.android.project_patcher import harmonize_tmp_text_alignment

    proj = tmp_path / "AlignProj"
    scenes_dir = proj / "Assets" / "Scenes"
    scenes_dir.mkdir(parents=True)
    scene_file = scenes_dir / "Main.unity"
    scene_file.write_text("""  m_HorizontalAlignment: 2
  m_VerticalAlignment: 1024
  m_textAlignment: 65535
""", encoding="utf-8")

    patches = harmonize_tmp_text_alignment(proj)
    assert any("Harmonized 1 TextMeshPro alignment" in p for p in patches)
    new_text = scene_file.read_text(encoding="utf-8")
    assert "m_textAlignment: 1026" in new_text


def test_optimize_project_import_speed(tmp_path: Path):
    """Test that EditorSettings and texture meta files are optimized for fast asset importing."""
    from uaporter.android.project_patcher import optimize_project_import_speed

    proj = tmp_path / "SpeedProj"
    ps_dir = proj / "ProjectSettings"
    ps_dir.mkdir(parents=True)
    (ps_dir / "EditorSettings.asset").write_text("""EditorSettings:
  m_EtcTextureFastCompressor: 1
  m_EtcTextureNormalCompressor: 2
  m_EtcTextureBestCompressor: 4
""", encoding="utf-8")

    tex_dir = proj / "Assets" / "Texture2D"
    tex_dir.mkdir(parents=True)
    meta_file = tex_dir / "test.png.meta"
    meta_file.write_text("""TextureImporter:
  compressionQuality: 50
  platformSettings:
  - textureCompression: 2
    compressionQuality: 50
""", encoding="utf-8")

    patches = optimize_project_import_speed(proj)
    assert any("Optimized EditorSettings.asset" in p for p in patches)
    assert any("Accelerated 1 textures" in p for p in patches)

    new_meta = meta_file.read_text(encoding="utf-8")
    assert "compressionQuality: 0" in new_meta
    assert "textureCompression: 1" in new_meta

    new_settings = (ps_dir / "EditorSettings.asset").read_text(encoding="utf-8")
    assert "m_EtcTextureNormalCompressor: 1" in new_settings
    assert "m_AssetPipelineMode: 1" in new_settings


def test_sanitize_ui_canvas_layouts(tmp_path: Path):
    """Test that CanvasScaler and RectTransform layouts are preserved without destructive changes."""
    from uaporter.android.project_patcher import sanitize_ui_canvas_layouts

    proj = tmp_path / "UIPosProj"
    scenes_dir = proj / "Assets" / "Scenes"
    scenes_dir.mkdir(parents=True)

    menu_scene = scenes_dir / "main_menu.unity"
    orig_text = """--- !u!114 &100
MonoBehaviour:
  m_UiScaleMode: 1
  m_ReferenceResolution: {x: 800, y: 600}
  m_ScreenMatchMode: 0
  m_MatchWidthOrHeight: 0
--- !u!224 &200
RectTransform:
  m_AnchorMin: {x: 0, y: 0.5}
  m_AnchorMax: {x: 0, y: 0.5}
  m_AnchoredPosition: {x: -229.2, y: -1.69}
  m_SizeDelta: {x: 400, y: 400}
"""
    menu_scene.write_text(orig_text, encoding="utf-8")

    patches = sanitize_ui_canvas_layouts(proj)
    # Authentic UI layout must be preserved (no-op)
    assert menu_scene.read_text(encoding="utf-8") == orig_text


def test_unify_text_layout_repairs_invalid_rect_transform_vectors(tmp_path: Path):
    """Invalid exported vectors are repaired without changing valid layout values."""
    from uaporter.android.project_patcher import unify_text_layout_system

    proj = tmp_path / "InvalidLayoutProject"
    assets_dir = proj / "Assets"
    assets_dir.mkdir(parents=True)
    scene = assets_dir / "invalid.unity"
    scene.write_text(
        """--- !u!224 &1
RectTransform:
  m_Pivot: {x: .nan, y: 0.5}
  m_AnchorMin: {x: 0, y: 0}
  m_AnchorMax: {x: 1e9, y: 1}
  m_OffsetMin: {x: -10001, y: 2}
  m_OffsetMax: {x: 3, y: .inf}
  m_AnchoredPosition: {x: 12.5, y: -3.25}
""",
        encoding="utf-8",
    )

    patches = unify_text_layout_system(proj)
    result = scene.read_text(encoding="utf-8")

    assert patches
    assert "m_Pivot: {x: 0.5, y: 0.5}" in result
    assert "m_AnchorMin: {x: 0, y: 0}" in result
    assert "m_AnchorMax: {x: 1, y: 1}" in result
    assert "m_OffsetMin: {x: 0, y: 0}" in result
    assert "m_OffsetMax: {x: 0, y: 0}" in result
    assert "m_AnchoredPosition: {x: 12.5, y: -3.25}" in result


def test_fix_common_cs_syntax_errors_normalizes_decompiler_wrapped_calls(tmp_path: Path):
    from uaporter.android.project_patcher import fix_common_cs_syntax_errors

    scripts_dir = tmp_path / "Assets" / "Scripts"
    scripts_dir.mkdir(parents=True)
    script = scripts_dir / "SaveManager.cs"
    script.write_text(
        'if (PlayerPrefs.HasKey(("save")))\n'
        '{\n'
        '    PlayerPrefs.SetString(("save"), value);\n'
        '}',
        encoding="utf-8",
    )

    patches = fix_common_cs_syntax_errors(tmp_path)

    assert patches
    assert script.read_text(encoding="utf-8") == (
        'if (PlayerPrefs.HasKey("save"))\n'
        '{\n'
        '    PlayerPrefs.SetString("save", value);\n'
        '}'
    )


def test_fix_common_cs_syntax_errors_repairs_missing_control_parenthesis(tmp_path: Path):
    from uaporter.android.project_patcher import fix_common_cs_syntax_errors

    scripts_dir = tmp_path / "Assets" / "Scripts"
    scripts_dir.mkdir(parents=True)
    script = scripts_dir / "SaveManager.cs"
    script.write_text('if (PlayerPrefs.HasKey("save")\n{\n}\n', encoding="utf-8")

    fix_common_cs_syntax_errors(tmp_path)

    assert 'if (PlayerPrefs.HasKey("save"))\n' in script.read_text(encoding="utf-8")


def test_fix_common_cs_syntax_errors_repairs_truncated_nested_call(tmp_path: Path):
    from uaporter.android.project_patcher import fix_common_cs_syntax_errors

    scripts_dir = tmp_path / "Assets" / "Scripts"
    scripts_dir.mkdir(parents=True)
    script = scripts_dir / "P3dHelper.cs"
    script.write_text(
        "return PlayerPrefs.HasKey((saveName);\n",
        encoding="utf-8",
    )

    fix_common_cs_syntax_errors(tmp_path)

    assert script.read_text(encoding="utf-8") == (
        "return PlayerPrefs.HasKey(saveName);\n"
    )


def test_runtime_shim_qualifies_unity_debug_api(tmp_path: Path):
    from uaporter.android.project_patcher import inject_runtime_compatibility_shims

    (tmp_path / "Assets").mkdir()
    inject_runtime_compatibility_shims(tmp_path)

    shim = (tmp_path / "Assets/Scripts/Runtime/UAPorterRuntimeCompatibility.cs").read_text(
        encoding="utf-8"
    )
    assert "UnityEngine.Debug.LogWarning" in shim
    assert "UnityEngine.Debug.LogError" in shim
    assert "\n                Debug.LogWarning" not in shim
    assert "\n                Debug.LogError" not in shim


def test_editor_helpers_qualify_unity_debug_api(tmp_path: Path):
    from uaporter.android.project_patcher import inject_runtime_compatibility_shims

    (tmp_path / "Assets").mkdir()
    inject_runtime_compatibility_shims(tmp_path)

    helpers = (tmp_path / "Assets/Scripts/Editor/UAPorterEditorHelpers.cs").read_text(
        encoding="utf-8"
    )
    assert "UnityEngine.Debug.Log(" in helpers
    assert "\n            Debug.Log(" not in helpers


def test_build_validator_qualifies_shadowable_unity_apis(tmp_path: Path):
    from uaporter.android.project_patcher import enhance_build_reliability

    (tmp_path / "Assets").mkdir()
    enhance_build_reliability(tmp_path)

    validator = (tmp_path / "Assets/Scripts/Editor/UAPorterBuildValidator.cs").read_text(
        encoding="utf-8"
    )
    assert "UnityEngine.Debug.Log" in validator
    assert "UnityEngine.Application.dataPath" in validator
    assert "\n                Debug.Log" not in validator


def test_builder_verify_build_success(tmp_path: Path):
    """Test that build verification tolerates exit-teardown signals when the binary exists and was confirmed."""
    from uaporter.android.builder import _verify_build_success

    bin_path = tmp_path / "game.x86_64"
    log_path = tmp_path / "build.log"

    # 1. Output file missing -> False
    assert not _verify_build_success(0, bin_path, log_path)

    # 2. Output file exists and returncode 0 -> True
    bin_path.write_text("ELF binary")
    assert _verify_build_success(0, bin_path, log_path)

    # 3. Output file exists, returncode -6 (SIGABRT), log contains success marker -> True
    log_path.write_text("[UAPorter] Linux Build Succeeded: 12345 bytes")
    assert _verify_build_success(-6, bin_path, log_path, "Linux")

    # 4. Output file exists, returncode -6, but log does not contain success marker -> False
    log_path.write_text("Fatal compile error occurred")
    assert not _verify_build_success(-6, bin_path, log_path, "Linux")


def test_is_urp_project_detection(tmp_path: Path):
    """Test reliable detection of URP across various project indicators."""
    from uaporter.android.project_patcher import is_urp_project

    proj = tmp_path / "URPProject"
    proj.mkdir(parents=True)

    # 1. Empty project -> False
    assert not is_urp_project(proj)

    # 2. Managed DLL indicator
    data_dir = tmp_path / "Game_Data"
    managed = data_dir / "Managed"
    managed.mkdir(parents=True)
    urp_dll = managed / "Unity.RenderPipelines.Universal.Runtime.dll"
    urp_dll.touch()
    assert is_urp_project(proj, data_dir)

    # 3. Assets DLL indicator
    urp_dll.unlink()
    assets_plugins = proj / "Assets" / "Plugins"
    assets_plugins.mkdir(parents=True)
    (assets_plugins / "Unity.RenderPipelines.Universal.Runtime.dll").touch()
    assert is_urp_project(proj)

    # Clean up Assets DLL
    (assets_plugins / "Unity.RenderPipelines.Universal.Runtime.dll").unlink()
    assert not is_urp_project(proj)

    # 4. GraphicsSettings.asset indicator
    settings_dir = proj / "ProjectSettings"
    settings_dir.mkdir(parents=True)
    graphics = settings_dir / "GraphicsSettings.asset"
    graphics.write_text("m_CustomRenderPipeline: {fileID: 11400000, guid: abc123def, type: 2}\n", encoding="utf-8")
    assert is_urp_project(proj)

    # Null custom render pipeline -> False
    graphics.write_text("m_CustomRenderPipeline: {fileID: 0}\n", encoding="utf-8")
    assert not is_urp_project(proj)

    # 5. UniversalRenderPipelineAsset.asset in Assets
    mb_dir = proj / "Assets" / "MonoBehaviour"
    mb_dir.mkdir(parents=True)
    (mb_dir / "UniversalRenderPipelineAsset.asset").touch()
    assert is_urp_project(proj)


def test_sanitize_dummy_shaders(tmp_path: Path):
    """Test sanitization of dummy surface shaders exported by AssetRipper for URP and Built-in pipelines."""
    from uaporter.android.project_patcher import sanitize_dummy_shaders

    proj = tmp_path / "DummyShaderProj"
    shader_dir = proj / "Assets" / "Shader"
    shader_dir.mkdir(parents=True)

    dummy_glow = shader_dir / "Shader Graphs_glow.shader"
    dummy_glow.write_text("""Shader "Shader Graphs/glow" {
    Properties {
        [NoScaleOffset] _MainTex ("_MainTex", 2D) = "white" {}
        _Color ("Color", Color) = (1, 1, 1, 1)
    }
    Fallback "Diffuse"
    //DummyShaderTextExporter
    SubShader{
        Tags { "RenderType"="Opaque" }
        LOD 200
        CGPROGRAM
#pragma surface surf Standard
#pragma target 3.0
        sampler2D _MainTex;
        struct Input { float2 uv_MainTex; };
        void surf (Input IN, inout SurfaceOutputStandard o) {
            fixed4 c = tex2D (_MainTex, IN.uv_MainTex);
            o.Albedo = c.rgb;
            o.Alpha = c.a;
        }
        ENDCG
    }
}
""", encoding="utf-8")

    # 1. Sanitize for URP
    patches = sanitize_dummy_shaders(proj, is_urp=True)
    assert any("Sanitized URP dummy shader with authentic render passes" in p for p in patches)

    content = dummy_glow.read_text(encoding="utf-8")
    assert '//DummyShaderTextExporter' in content
    assert 'Tags { "LightMode" = "Universal2D" }' in content
    assert 'Tags { "LightMode" = "SRPDefaultUnlit" }' in content
    assert 'Tags { "LightMode" = "UniversalForward" }' in content
    assert 'Fallback "Sprites/Default"' in content
    assert '#pragma surface surf Standard' not in content

    # 2. Built-in pipeline sanitization
    dummy_ui = shader_dir / "UI_Custom.shader"
    dummy_ui.write_text("""Shader "UI/Custom" {
    Properties { _MainTex ("Texture", 2D) = "white" {} }
    Fallback "Diffuse"
    //DummyShaderTextExporter
    SubShader { Tags { "Queue"="Transparent" } }
}
""", encoding="utf-8")
    builtin_patches = sanitize_dummy_shaders(proj, is_urp=False)
    assert any("Sanitized fallback for dummy UI/sprite shader" in p for p in builtin_patches)
    assert 'Fallback "Sprites/Default"' in dummy_ui.read_text(encoding="utf-8")


def test_remap_urp_and_tile_guids(tmp_path: Path):
    """Test remapping of URP components, Tilemap MonoScripts, package materials, and ColorGradients."""
    from uaporter.android.project_patcher import remap_package_guids

    proj = tmp_path / "URPRemapProj"
    assets_dir = proj / "Assets"
    scenes_dir = assets_dir / "Scenes"
    mb_dir = assets_dir / "MonoBehaviour"
    scenes_dir.mkdir(parents=True)
    mb_dir.mkdir(parents=True)

    # Scene with Tile MonoScript pointing to dummy assembly and URP Volume
    scene_file = scenes_dir / "Level.unity"
    scene_file.write_text("""--- !u!114 &10
MonoBehaviour:
  m_Script: {fileID: -2042537970, guid: f70555f144d8491a825f0804e09c671c, type: 3}
--- !u!114 &11
MonoBehaviour:
  m_Script: {fileID: 1520420858, guid: 57c9a3e5193e26c4b968cc86e528416d, type: 3}
""", encoding="utf-8")

    # RendererData asset with type: 2 package materials
    renderer_data = mb_dir / "New 2D Renderer Data.asset"
    renderer_data.write_text("""--- !u!114 &11400000
MonoBehaviour:
  m_Script: {fileID: 2042377659, guid: c88ab7b37c4f350242674d2efd621c19, type: 3}
  m_DefaultLitMaterial: {fileID: 2100000, guid: a97c105638bdf8b4a8650670310a4cd3, type: 2}
  m_DefaultUnlitMaterial: {fileID: 2100000, guid: 9dfc825aed78fcd4ba02077103263b40, type: 2}
""", encoding="utf-8")

    # ColorGradient preset with old TMP guid
    gradient_file = mb_dir / "Preset.asset"
    gradient_file.write_text("""--- !u!114 &11400000
MonoBehaviour:
  m_Script: {fileID: 2108210716, guid: 67dfb1fdfb2b407222eda8e23ac8b724, type: 3}
""", encoding="utf-8")

    remapped = remap_package_guids(proj)
    assert remapped == 3

    # Check Tile MonoScript remapping to built-in resources
    scene_text = scene_file.read_text(encoding="utf-8")
    assert "fileID: 13312, guid: 0000000000000000e000000000000000, type: 0" in scene_text
    # Check URP Volume remapping
    assert "guid: 172515602e62fb746b5d573b38a5fe58" in scene_text

    # Check Renderer2DData and package materials type: 3
    renderer_text = renderer_data.read_text(encoding="utf-8")
    assert "guid: 11145981673336645838492a2d98e247" in renderer_text
    assert "guid: a97c105638bdf8b4a8650670310a4cd3, type: 3" in renderer_text
    assert "guid: 9dfc825aed78fcd4ba02077103263b40, type: 3" in renderer_text

    # Check TMP_ColorGradient remapping
    grad_text = gradient_file.read_text(encoding="utf-8")
    assert "guid: 54d21f6ece3b46479f0c328f8c6007e0" in grad_text


def test_patch_decompiled_project_urp_integration(tmp_path: Path):
    """Test full patch_decompiled_project pipeline on a mock URP project."""
    proj = tmp_path / "ExportedURPProject"
    assets_dir = proj / "Assets"
    plugins_dir = assets_dir / "Plugins"
    shader_dir = assets_dir / "Shader"
    settings_dir = proj / "ProjectSettings"
    pkgs_dir = proj / "Packages"

    for d in (plugins_dir, shader_dir, settings_dir, pkgs_dir):
        d.mkdir(parents=True)

    # ProjectVersion: Unity 2021.1.0f1
    (settings_dir / "ProjectVersion.txt").write_text("m_EditorVersion: 2021.1.0f1\n", encoding="utf-8")

    # GraphicsSettings indicates URP
    (settings_dir / "GraphicsSettings.asset").write_text(
        "m_CustomRenderPipeline: {fileID: 11400000, guid: c88ab7b37c4f350242674d2efd621c19, type: 2}\n",
        encoding="utf-8"
    )

    # Redundant URP precompiled DLL
    urp_dll = plugins_dir / "Unity.RenderPipelines.Universal.Runtime.dll"
    urp_dll.touch()
    (plugins_dir / "Unity.RenderPipelines.Universal.Runtime.dll.meta").write_text(
        "fileFormatVersion: 2\nguid: c88ab7b37c4f350242674d2efd621c19\n", encoding="utf-8"
    )

    # Valid game plugin DLL with Editor: Editor enabled: 0
    tilemap_dll = plugins_dir / "Unity.2D.Tilemap.Extras.dll"
    tilemap_dll.touch()
    tilemap_meta = plugins_dir / "Unity.2D.Tilemap.Extras.dll.meta"
    tilemap_meta.write_text("""fileFormatVersion: 2
guid: aacef1ceba662d74a203c134fe7594c3
PluginImporter:
  platformData:
  - first:
      Editor: Editor
    second:
      enabled: 0
""", encoding="utf-8")

    # Dummy shader
    dummy_shader = shader_dir / "Shader Graphs_glow.shader"
    dummy_shader.write_text("""Shader "Shader Graphs/glow" {
    Properties { _MainTex ("Texture", 2D) = "white" {} }
    //DummyShaderTextExporter
    SubShader { Tags { "RenderType"="Opaque" } CGPROGRAM #pragma surface surf Standard ENDCG }
}
""", encoding="utf-8")

    # Original game data dir mock
    orig_data = tmp_path / "OrigGame_Data"
    (orig_data / "Managed").mkdir(parents=True)

    patches = patch_decompiled_project(proj, orig_data)

    # 1. Verify manifest pinned URP packages
    manifest_data = json.loads((pkgs_dir / "manifest.json").read_text(encoding="utf-8"))
    assert manifest_data["dependencies"].get("com.unity.render-pipelines.universal") == "11.0.0"
    assert manifest_data["dependencies"].get("com.unity.render-pipelines.core") == "11.0.0"

    # 2. Verify redundant URP DLL was cleaned up
    assert not urp_dll.exists()
    assert not (plugins_dir / "Unity.RenderPipelines.Universal.Runtime.dll.meta").exists()

    # 3. Verify game plugin DLL had Editor: Editor enabled: 1 fixed
    assert "enabled: 1" in tilemap_meta.read_text(encoding="utf-8")

    # 4. Verify dummy shader was sanitized with URP passes
    shader_text = dummy_shader.read_text(encoding="utf-8")
    assert 'Tags { "LightMode" = "Universal2D" }' in shader_text
    assert 'Fallback "Sprites/Default"' in shader_text


def test_normalize_asset_reference_types(tmp_path: Path):
    """Verify universal normalization of type: 2 references to type: 3 for project assets."""
    from uaporter.android.project_patcher import normalize_asset_reference_types

    proj = tmp_path / "RefProj"
    assets_dir = proj / "Assets"
    anim_dir = assets_dir / "Animations"
    mat_dir = assets_dir / "Materials"
    anim_dir.mkdir(parents=True)
    mat_dir.mkdir(parents=True)

    # 1. Animation clip with type: 2 sprite keyframes
    anim_file = anim_dir / "Walk.anim"
    anim_file.write_text("""%YAML 1.1
%TAG !u! tag:unity3d.com,2011:
--- !u!74 &7400000
AnimationClip:
  m_Curve:
    - {fileID: 21300000, guid: a1b2c3d4e5f67890a1b2c3d4e5f67890, type: 2}
    - {fileID: 10754, guid: 0000000000000000e000000000000000, type: 2}
""", encoding="utf-8")

    # 2. Material with type: 2 texture reference
    mat_file = mat_dir / "Custom.mat"
    mat_file.write_text("""%YAML 1.1
%TAG !u! tag:unity3d.com,2011:
--- !u!21 &2100000
Material:
  m_SavedProperties:
    m_TexEnvs:
    - _MainTex:
        m_Texture: {fileID: 2800000, guid: 1234567890abcdef1234567890abcdef, type: 2}
    - _BumpMap:
        m_Texture: {fileID: 10300, guid: 0000000000000000f000000000000000, type: 2}
""", encoding="utf-8")

    # Add a .asset file (NativeFormatImporter) to verify preservation of type: 2
    data_guid = "99999999999999999999999999999999"
    (proj / "Assets" / "Data.asset").write_text("dummy", encoding="utf-8")
    (proj / "Assets" / "Data.asset.meta").write_text(f"guid: {data_guid}\nNativeFormatImporter:\n", encoding="utf-8")
    scene_file = proj / "Assets" / "Main.unity"
    scene_file.write_text(f"_data: {{fileID: 11400000, guid: {data_guid}, type: 2}}\n", encoding="utf-8")

    # Add a script reference (MonoImporter) to verify normalization to type: 3
    script_guid = "88888888888888888888888888888888"
    (proj / "Assets" / "Game.cs").write_text("class Game {}", encoding="utf-8")
    (proj / "Assets" / "Game.cs.meta").write_text(f"guid: {script_guid}\nMonoImporter:\n", encoding="utf-8")
    scene_file.write_text(
        scene_file.read_text(encoding="utf-8") + f"_script: {{fileID: 11500000, guid: {script_guid}, type: 2}}\n",
        encoding="utf-8",
    )

    modified = normalize_asset_reference_types(proj)
    assert modified == 3

    # Check that file asset GUIDs became type: 3
    anim_text = anim_file.read_text(encoding="utf-8")
    assert "guid: a1b2c3d4e5f67890a1b2c3d4e5f67890, type: 3" in anim_text
    # Check that engine builtin GUIDs remained type: 2
    assert "guid: 0000000000000000e000000000000000, type: 2" in anim_text

    mat_text = mat_file.read_text(encoding="utf-8")
    assert "guid: 1234567890abcdef1234567890abcdef, type: 3" in mat_text
    assert "guid: 0000000000000000f000000000000000, type: 2" in mat_text

    # Check that NativeFormatImporter .asset was normalized to type: 3
    scene_text = scene_file.read_text(encoding="utf-8")
    assert f"guid: {data_guid}, type: 3" in scene_text
    # Check that script became type: 3
    assert f"guid: {script_guid}, type: 3" in scene_text


def test_sanitize_render_pipeline_settings(tmp_path: Path):
    """Verify that broken render pipeline references are reset to built-in pipeline."""
    from uaporter.android.project_patcher import sanitize_render_pipeline_settings

    proj = tmp_path / "PipelineProj"
    settings_dir = proj / "ProjectSettings"
    settings_dir.mkdir(parents=True)

    # GraphicsSettings pointing to nonexistent asset
    gfx_file = settings_dir / "GraphicsSettings.asset"
    gfx_file.write_text(
        "m_CustomRenderPipeline: {fileID: 11400000, guid: deadbeefdeadbeefdeadbeefdeadbeef, type: 2}\n",
        encoding="utf-8"
    )

    patches = sanitize_render_pipeline_settings(proj)
    assert any("Reset broken custom render pipeline" in p for p in patches)
    assert "m_CustomRenderPipeline: {fileID: 0}" in gfx_file.read_text(encoding="utf-8")


def test_patch_input_systems(tmp_path: Path):
    """Verify third-party input system healing (Rewired, platform checks, alwaysUseUnityInput, ExternalTools)."""
    from uaporter.android.project_patcher import patch_input_systems

    proj = tmp_path / "InputProj"
    scenes_dir = proj / "Assets" / "Scenes"
    plugins_dir = proj / "Assets" / "Plugins"
    scripts_dir = proj / "Assets" / "Scripts"
    for d in (scenes_dir, plugins_dir, scripts_dir):
        d.mkdir(parents=True)

    # 1. Scene with alwaysUseUnityInput: 0
    scene = scenes_dir / "Menu.unity"
    scene.write_text("  updateLoop: 1\n  alwaysUseUnityInput: 0\n", encoding="utf-8")

    # 2. Rewired InputManager.cs with hardcoded Windows
    im_cs = scripts_dir / "InputManager.cs"
    im_cs.write_text("""namespace Rewired {
    public sealed class InputManager : InputManager_Base {
        protected override void DetectPlatform() {
            platform = Platform.Windows;
        }
    }
}""", encoding="utf-8")

    # 3. Rewired_Windows.dll.meta
    rw_meta = plugins_dir / "Rewired_Windows.dll.meta"
    rw_meta.write_text("""PluginImporter:
  platformData:
  - first:
      Any: 
    second:
      enabled: 1
""", encoding="utf-8")

    # 4. WarningScreenScript.cs with unsafe player button check
    warn_cs = scripts_dir / "WarningScreenScript.cs"
    warn_cs.write_text("""public class WarningScreenScript : MonoBehaviour {
    Player player;
    void Start() {
        player = ReInput.players.GetPlayer(0);
    }
    void Update() {
        if (player.GetAnyButton()) {
            SceneManager.LoadScene("MainMenu");
        }
    }
}""", encoding="utf-8")

    # 5. ExternalTools.cs with Windows P/Invoke
    ext_cs = scripts_dir / "ExternalTools.cs"
    ext_cs.write_text("""using Rewired.Utils.Platforms.Windows;
public class ExternalTools {
    public object GetPlatformInitializer() {
        return Main.GetPlatformInitializer();
    }
}""", encoding="utf-8")

    patches = patch_input_systems(proj)
    assert len(patches) >= 5

    # Verifications
    assert "alwaysUseUnityInput: 1" in scene.read_text(encoding="utf-8")
    assert "#if UNITY_STANDALONE_LINUX" in im_cs.read_text(encoding="utf-8")
    assert "enabled: 0" in rw_meta.read_text(encoding="utf-8")
    warn_text = warn_cs.read_text(encoding="utf-8")
    assert "ReInput.isReady && ReInput.players != null" in warn_text
    assert "Input.anyKeyDown" in warn_text
    ext_text = ext_cs.read_text(encoding="utf-8")
    assert "#if UNITY_STANDALONE_WIN\nusing Rewired.Utils.Platforms.Windows;\n#endif" in ext_text
    assert "#if UNITY_STANDALONE_WIN\n\t\t\treturn Main.GetPlatformInitializer();\n#else\n\t\t\treturn null;\n#endif" in ext_text


def test_restore_compute_shaders_heals_missing_kernels(tmp_path: Path):
    """Verify compute shader kernel healing when C# calls FindKernel for undeclared kernels."""
    from uaporter.android.project_patcher import restore_compute_shaders

    proj = tmp_path / "ComputeProj"
    assets_dir = proj / "Assets"
    scripts_dir = assets_dir / "Scripts"
    shaders_dir = assets_dir / "Shaders"
    scripts_dir.mkdir(parents=True)
    shaders_dir.mkdir(parents=True)

    # C# code looking for CSMain1
    (scripts_dir / "Pipeline.cs").write_text("""
        int k1 = computeShader.FindKernel("CSMain1");
    """, encoding="utf-8")

    # Compute shader only declaring CSMain
    compute_file = shaders_dir / "PSXCompression.compute"
    compute_file.write_text("""#pragma kernel CSMain
[numthreads(8, 8, 1)]
void CSMain(uint3 id : SV_DispatchThreadID) {}
""", encoding="utf-8")

    patches = restore_compute_shaders(proj)
    assert any("Healed missing compute kernels" in p for p in patches)

    content = compute_file.read_text(encoding="utf-8")
    assert "#pragma kernel CSMain1" in content
    assert "void CSMain1(uint3 id : SV_DispatchThreadID)" in content


def test_patch_input_systems_harmonizes_active_input_handler(tmp_path: Path):
    """Verify that activeInputHandler is harmonized to 2 (Both) in PlayerSettings.asset."""
    from uaporter.android.project_patcher import patch_input_systems

    proj = tmp_path / "InputHarmonizeProj"
    (proj / "Assets").mkdir(parents=True)
    settings_dir = proj / "ProjectSettings"
    settings_dir.mkdir(parents=True)
    ps_file = settings_dir / "PlayerSettings.asset"
    ps_file.write_text("PlayerSettings:\n  activeInputHandler: 1\n", encoding="utf-8")

    patches = patch_input_systems(proj)
    assert any("activeInputHandler: 2" in p for p in patches)
    assert "activeInputHandler: 2" in ps_file.read_text(encoding="utf-8")


def test_enhance_build_reliability_generates_compiler_rsp_and_unsafe(tmp_path: Path):
    """Verify that enhance_build_reliability generates compiler response files and enables allowUnsafeCode."""
    from uaporter.android.project_patcher import enhance_build_reliability

    proj = tmp_path / "ReliabilityProj"
    assets_dir = proj / "Assets"
    assets_dir.mkdir(parents=True)
    settings_dir = proj / "ProjectSettings"
    settings_dir.mkdir(parents=True)
    ps_file = settings_dir / "PlayerSettings.asset"
    ps_file.write_text("PlayerSettings:\n  allowUnsafeCode: 0\n", encoding="utf-8")

    patches = enhance_build_reliability(proj)
    assert any("csc.rsp" in p for p in patches)

    # Verify rsp files
    for rsp_name in ("csc.rsp", "mcs.rsp", "smcs.rsp"):
        rsp_path = assets_dir / rsp_name
        assert rsp_path.is_file()
        assert "-unsafe" in rsp_path.read_text(encoding="utf-8")

    # Verify PlayerSettings.asset
    assert "allowUnsafeCode: 1" in ps_file.read_text(encoding="utf-8")


def test_runtime_shim_camera_eventsystem_and_audio(tmp_path: Path):
    """Verify that UAPorterRuntimeCompatibility.cs includes camera, event system, and audio listener safety."""
    from uaporter.android.project_patcher import inject_runtime_compatibility_shims

    proj = tmp_path / "ShimProj"
    (proj / "Assets").mkdir(parents=True)

    inject_runtime_compatibility_shims(proj)
    shim_path = proj / "Assets" / "Scripts" / "Runtime" / "UAPorterRuntimeCompatibility.cs"
    assert shim_path.is_file()
    content = shim_path.read_text(encoding="utf-8")

    assert "EnsureEventSystem();" in content
    assert "EnsureAudioListener();" in content
    assert "EnsureTimeScale();" in content
    assert "CameraClearFlags.Nothing" in content


def test_sanitize_assembly_definitions(tmp_path: Path):
    """Verify that .asmdef platform exclusions are sanitized for Linux and Android."""
    import json
    from uaporter.android.project_patcher import sanitize_assembly_definitions

    proj = tmp_path / "AsmdefProj"
    scripts_dir = proj / "Assets" / "Scripts"
    scripts_dir.mkdir(parents=True)

    asmdef_file = scripts_dir / "GameLogic.asmdef"
    asmdef_file.write_text(
        json.dumps({
            "name": "GameLogic",
            "includePlatforms": ["WindowsStandalone32", "WindowsStandalone64"],
            "excludePlatforms": ["LinuxStandalone64", "Android"],
        }),
        encoding="utf-8",
    )

    patches = sanitize_assembly_definitions(proj)
    assert any("GameLogic.asmdef" in p for p in patches)

    data = json.loads(asmdef_file.read_text(encoding="utf-8"))
    assert "LinuxStandalone64" in data["includePlatforms"]
    assert "Android" in data["includePlatforms"]
    assert "LinuxStandalone64" not in data["excludePlatforms"]
    assert "Android" not in data["excludePlatforms"]


def test_sanitize_win32_pinvoke_calls(tmp_path: Path):
    """Verify that Win32 P/Invoke Awake/Start calls are guarded with platform checks."""
    from uaporter.android.project_patcher import sanitize_win32_pinvoke_calls

    proj = tmp_path / "PinvokeProj"
    scripts_dir = proj / "Assets" / "Scripts"
    scripts_dir.mkdir(parents=True)

    script_file = scripts_dir / "WindowResizer.cs"
    script_file.write_text(
        'using System;\n'
        'using System.Runtime.InteropServices;\n'
        'using UnityEngine;\n'
        'public class WindowResizer : MonoBehaviour {\n'
        '    [DllImport("user32.dll")]\n'
        '    private static extern IntPtr SetWindowLong(IntPtr hWnd, int nIndex, uint dwNewLong);\n'
        '    void Awake() {\n'
        '        SetWindowLong(IntPtr.Zero, -16, 0x00080000);\n'
        '    }\n'
        '}\n',
        encoding="utf-8",
    )

    patches = sanitize_win32_pinvoke_calls(proj)
    assert any("WindowResizer.cs" in p for p in patches)

    content = script_file.read_text(encoding="utf-8")
    assert "RuntimePlatform.WindowsPlayer" in content


def test_sanitize_render_pipeline_settings_injects_fallback_shaders(tmp_path: Path):
    """Verify that m_AlwaysIncludedShaders in GraphicsSettings.asset gets fallback shaders."""
    from uaporter.android.project_patcher import sanitize_render_pipeline_settings

    proj = tmp_path / "GraphicsProj"
    settings_dir = proj / "ProjectSettings"
    settings_dir.mkdir(parents=True)
    gs_file = settings_dir / "GraphicsSettings.asset"
    gs_file.write_text(
        "GraphicsSettings:\n"
        "  m_CustomRenderPipeline: {fileID: 0}\n"
        "  m_AlwaysIncludedShaders: []\n",
        encoding="utf-8",
    )

    patches = sanitize_render_pipeline_settings(proj)
    assert any("m_AlwaysIncludedShaders" in p for p in patches)

    content = gs_file.read_text(encoding="utf-8")
    assert "fileID: 46" in content
    assert "fileID: 10753" in content


def test_unify_unity_defines_injects_scripting_defines_and_editor_script(tmp_path: Path):
    """Verify that unify_unity_defines_and_api_level injects symbols and creates UAPorterScriptingDefinesInjector.cs."""
    from uaporter.android.project_patcher import unify_unity_defines_and_api_level

    proj = tmp_path / "DefinesProj"
    (proj / "Assets").mkdir(parents=True)
    pkgs_dir = proj / "Packages"
    pkgs_dir.mkdir(parents=True)
    (pkgs_dir / "manifest.json").write_text(
        '{"dependencies": {"com.unity.textmeshpro": "1.4.1", "com.unity.postprocessing": "2.1.7"}}',
        encoding="utf-8",
    )
    settings_dir = proj / "ProjectSettings"
    settings_dir.mkdir(parents=True)
    ps_file = settings_dir / "ProjectSettings.asset"
    ps_file.write_text(
        "PlayerSettings:\n"
        "  m_ApiCompatibilityLevel: 1\n"
        "  m_AllowUnsafeCode: 0\n"
        "  m_ScriptingDefineSymbols:\n"
        "    1: \n"
        "    7: \n",
        encoding="utf-8",
    )

    patches = unify_unity_defines_and_api_level(proj)
    assert any("TMP_PRESENT" in p for p in patches)

    injector_script = proj / "Assets" / "Scripts" / "Editor" / "UAPorterScriptingDefinesInjector.cs"
    assert injector_script.is_file()
    assert "TMP_PRESENT" in injector_script.read_text(encoding="utf-8")


def test_runtime_shim_exception_filter_and_shader_healing(tmp_path: Path):
    """Verify that UAPorterRuntimeCompatibility.cs includes exception filter and renderer shader healing."""
    from uaporter.android.project_patcher import inject_runtime_compatibility_shims

    proj = tmp_path / "ShimProj2"
    (proj / "Assets").mkdir(parents=True)

    inject_runtime_compatibility_shims(proj)
    shim_path = proj / "Assets" / "Scripts" / "Runtime" / "UAPorterRuntimeCompatibility.cs"
    assert shim_path.is_file()
    content = shim_path.read_text(encoding="utf-8")

    assert "InstallExceptionFilter();" in content
    assert "HealRendererShaders();" in content
    assert "Hidden/InternalErrorShader" in content



def test_classify_package_dll_keeps_third_party_postprocessing():
    """Third-party DLLs with package-like names must not be treated as Unity packages."""
    from uaporter.android.project_patcher import _classify_package_dll

    assert _classify_package_dll("Kino.Postprocessing.dll") is None
    assert _classify_package_dll("MyGame.TMProExtensions.dll") is None
    assert _classify_package_dll("Unity.Postprocessing.Runtime.dll") == "pp"
    assert _classify_package_dll("Unity.TextMeshPro.dll") == "tmp"
    assert _classify_package_dll("Unity.RenderPipelines.Universal.Runtime.dll") == "srp"
    assert _classify_package_dll("UnityEngine.UI.dll") == "ugui"


def test_strip_generated_decompiled_artifacts(tmp_path: Path):
    """Source-generated and compiler-reserved types are removed; real scripts are kept."""
    from uaporter.android.project_patcher import strip_generated_decompiled_artifacts

    scripts = tmp_path / "Assets" / "Scripts" / "Assembly-CSharp"
    scripts.mkdir(parents=True)
    gen = scripts / "UnitySourceGeneratedAssemblyMonoScriptTypes_v1.cs"
    gen.write_text(
        "[CompilerGenerated]\ninternal class UnitySourceGeneratedAssemblyMonoScriptTypes_v1\n{\n"
        "\tprivate struct MonoScriptData\n\t{\n\t}\n}\n",
        encoding="utf-8",
    )
    (scripts / "UnitySourceGeneratedAssemblyMonoScriptTypes_v1.cs.meta").write_text("guid: x", encoding="utf-8")
    reserved = scripts / "IsReadOnlyAttribute.cs"
    reserved.write_text(
        "namespace System.Runtime.CompilerServices\n{\n\t[CompilerGenerated]\n\t[Embedded]\n"
        "\tinternal sealed class IsReadOnlyAttribute : Attribute\n\t{\n\t}\n}\n",
        encoding="utf-8",
    )
    real = scripts / "Player.cs"
    real.write_text(
        "namespace Game\n{\n\tpublic class Player : MonoBehaviour\n\t{\n\t}\n}\n", encoding="utf-8"
    )
    mixed = scripts / "Mixed.cs"
    mixed.write_text(
        "internal class UnitySourceGeneratedAssemblyMonoScriptTypes_v2 { }\npublic class Keep { }\n",
        encoding="utf-8",
    )

    patches = strip_generated_decompiled_artifacts(tmp_path)

    assert not gen.exists()
    assert not (scripts / "UnitySourceGeneratedAssemblyMonoScriptTypes_v1.cs.meta").exists()
    assert not reserved.exists()
    assert real.exists()
    assert mixed.exists()
    assert len(patches) == 2


def test_self_heal_restores_missing_assembly(tmp_path: Path):
    """A CS0246 namespace error restores the defining DLL from the original game's Managed/."""
    from uaporter.android.builder import _self_heal_compile_errors

    proj = tmp_path / "Proj"
    (proj / "Assets").mkdir(parents=True)
    data_dir = tmp_path / "Game_Data"
    managed = data_dir / "Managed"
    managed.mkdir(parents=True)
    (managed / "Kino.Postprocessing.dll").write_bytes(b"MZ\x00Kino\x00Glitch\x00")
    (managed / "Other.dll").write_bytes(b"MZ\x00Something\x00")
    log = proj / "build.log"
    log.write_text(
        "Assets/Scripts/PostProcessManager.cs(5,7): error CS0246: The type or namespace name 'Kino' could not be found\n",
        encoding="utf-8",
    )

    remedies = _self_heal_compile_errors(log, proj, data_dir)

    assert any("Kino.Postprocessing.dll" in r for r in remedies)
    assert (proj / "Assets" / "Plugins" / "Managed" / "Kino.Postprocessing.dll").is_file()
    assert not (proj / "Assets" / "Plugins" / "Managed" / "Other.dll").exists()


def test_unity6_packages_use_bundled_textmeshpro():
    """Unity 6 bundles TextMeshPro in com.unity.ugui 2.0.0."""
    from uaporter.android.project_patcher import get_essential_packages_for_unity
    from uaporter.core.models import UnityVersion

    pkgs = get_essential_packages_for_unity(UnityVersion(6000, 0, 58, "f2"))
    assert pkgs == {"com.unity.ugui": "2.0.0"}


def test_repair_tuple_collection_calls(tmp_path: Path):
    """Add(a, b) on List<(A, B)> is wrapped; Dictionary.Add(k, v) is untouched."""
    from uaporter.android.project_patcher import repair_tuple_collection_calls

    scripts = tmp_path / "Assets" / "Scripts"
    scripts.mkdir(parents=True)
    script = scripts / "SoundManager.cs"
    script.write_text(
        "using System.Collections.Generic;\n"
        "public class SoundManager {\n"
        "\tprivate List<(EventInstance, EventReference)> _eventInstances;\n"
        "\tprivate Dictionary<string, int> _map = new Dictionary<string, int>();\n"
        "\tvoid A(EventInstance i, EventReference r) {\n"
        "\t\t_eventInstances = new List<(EventInstance, EventReference)>();\n"
        "\t\t_eventInstances.Add(i, r);\n"
        "\t\t_eventInstances.Add(Make(1, 2), r);\n"
        "\t\t_eventInstances.Add((i, r));\n"
        "\t\t_map.Add(\"a\", 1);\n"
        "\t\tvar local = new List<(int, int)>();\n"
        "\t\tlocal.Add(1, 2);\n"
        "\t}\n}\n",
        encoding="utf-8",
    )

    patches = repair_tuple_collection_calls(tmp_path)
    result = script.read_text(encoding="utf-8")

    assert patches
    assert "_eventInstances.Add((i, r));" in result
    assert "_eventInstances.Add((Make(1, 2), r));" in result
    assert "_eventInstances.Add(((i, r)));" not in result
    assert '_map.Add("a", 1);' in result
    assert "local.Add((1, 2));" in result
    assert repair_tuple_collection_calls(tmp_path) == []


def test_repair_decompiler_linq_tuple_projections(tmp_path: Path):
    """Decompiler-emitted unnamed tuple projections in LINQ query are given named fields matching subsequent member accesses."""
    from uaporter.android.project_patcher import repair_decompiler_linq_tuple_projections

    scripts = tmp_path / "Assets" / "Scripts"
    scripts.mkdir(parents=True)
    script = scripts / "DarknessPP.cs"
    orig_code = (
        "using System.Linq;\n"
        "public class DarknessPP {\n"
        "    void Render() {\n"
        "        foreach (var item in from p in list.Take(10).Select((Light l, int i) => (l, i / 8))\n"
        "            group p.light by p.@group) {\n"
        "        }\n"
        "    }\n"
        "}\n"
    )
    script.write_text(orig_code, encoding="utf-8")

    patches = repair_decompiler_linq_tuple_projections(tmp_path)
    result = script.read_text(encoding="utf-8")

    assert len(patches) == 1
    assert ".Select((Light l, int i) => (@light: l, @group: i / 8))" in result
    assert "group p.light by p.@group" in result
    # Idempotence: running again should make no changes
    assert repair_decompiler_linq_tuple_projections(tmp_path) == []


def test_ensure_editor_build_scenes(tmp_path: Path):
    """Empty m_Scenes in EditorBuildSettings.asset is populated with discovered scenes, ordering level0 first."""
    from uaporter.android.project_patcher import ensure_editor_build_scenes

    proj = tmp_path / "Proj"
    scenes_dir = proj / "Assets" / "Scenes"
    scenes_dir.mkdir(parents=True)
    settings_dir = proj / "ProjectSettings"
    settings_dir.mkdir(parents=True)

    # Create dummy scene files
    (scenes_dir / "level2.unity").write_text("%YAML 1.1\nScene:", encoding="utf-8")
    (scenes_dir / "level0.unity").write_text("%YAML 1.1\nScene:", encoding="utf-8")
    (scenes_dir / "level1.unity").write_text("%YAML 1.1\nScene:", encoding="utf-8")
    (scenes_dir / "level0.unity.meta").write_text("guid: a5bb1a799a129164486148b281f8f38f\n", encoding="utf-8")

    settings_file = settings_dir / "EditorBuildSettings.asset"
    settings_file.write_text(
        "%YAML 1.1\n--- !u!1045 &1\nEditorBuildSettings:\n  m_ObjectHideFlags: 0\n  serializedVersion: 2\n  m_Scenes: []\n  m_configObjects: {}\n",
        encoding="utf-8",
    )

    patches = ensure_editor_build_scenes(proj)
    assert patches
    content = settings_file.read_text(encoding="utf-8")
    assert "Assets/Scenes/level0.unity" in content
    assert "a5bb1a799a129164486148b281f8f38f" in content
    # level0 must appear before level1 and level2
    idx0 = content.find("level0.unity")
    idx1 = content.find("level1.unity")
    idx2 = content.find("level2.unity")
    assert idx0 < idx1 < idx2
    # Second run is idempotent
    assert ensure_editor_build_scenes(proj) == []


def test_sanitize_tmp_font_assets_and_packages(tmp_path: Path):
    """TMP font assets with m_ClearDynamicDataOnBuild: 1 and deadbeef atlas textures are sanitized to 0 and []."""
    from uaporter.android.project_patcher import sanitize_tmp_font_assets_and_packages

    proj = tmp_path / "Proj"
    assets_dir = proj / "Assets" / "Fonts"
    assets_dir.mkdir(parents=True)
    pkg_dir = proj / "Library" / "PackageCache" / "com.unity.ugui@2.0.0" / "Editor" / "TMP"
    pkg_dir.mkdir(parents=True)

    font_file = assets_dir / "NotoSerif.asset"
    font_file.write_text(
        "%YAML 1.1\n"
        "MonoBehaviour:\n"
        "  m_ClearDynamicDataOnBuild: 1\n"
        "  m_AtlasTextures:\n"
        "  - {fileID: 0, guid: 0000000deadbeef15deadf00d0000000, type: 3}\n",
        encoding="utf-8",
    )

    prebuild_cs = pkg_dir / "TMP_PreBuildProcessor.cs"
    prebuild_cs.write_text(
        "if (fontAsset != null && fontAsset.clearDynamicDataOnBuild && fontAsset.atlasTexture.width != 0) {}\n",
        encoding="utf-8",
    )

    patches = sanitize_tmp_font_assets_and_packages(proj)
    assert len(patches) >= 2

    font_res = font_file.read_text(encoding="utf-8")
    assert "m_ClearDynamicDataOnBuild: 0" in font_res
    assert "0000000deadbeef" not in font_res

    cs_res = prebuild_cs.read_text(encoding="utf-8")
    assert "fontAsset.atlasTexture != null" in cs_res


def test_get_timeline_package_version_and_patching(tmp_path: Path):
    """Timeline package version is resolved per Unity version and pinned in manifest."""
    from uaporter.core.models import UnityVersion
    from uaporter.android.project_patcher import get_timeline_package_version, patch_decompiled_project
    import json

    assert get_timeline_package_version(UnityVersion(2018, 4, 0, "f1")) == "1.0.0"
    assert get_timeline_package_version(UnityVersion(2019, 4, 0, "f1")) == "1.2.14"
    assert get_timeline_package_version(UnityVersion(2020, 3, 0, "f1")) == "1.4.8"
    assert get_timeline_package_version(UnityVersion(2021, 3, 8, "f1")) == "1.6.4"
    assert get_timeline_package_version(UnityVersion(2022, 3, 0, "f1")) == "1.7.6"
    assert get_timeline_package_version(UnityVersion(6000, 0, 0, "f1")) == "1.8.7"

    proj = tmp_path / "Proj"
    packages_dir = proj / "Packages"
    packages_dir.mkdir(parents=True)
    manifest_file = packages_dir / "manifest.json"
    manifest_file.write_text(json.dumps({"dependencies": {}}), encoding="utf-8")

    assets_dir = proj / "Assets" / "Plugins"
    assets_dir.mkdir(parents=True)
    cinemachine_dll = assets_dir / "Cinemachine.dll"
    cinemachine_dll.write_text("dummy", encoding="utf-8")

    ps_dir = proj / "ProjectSettings"
    ps_dir.mkdir(parents=True)
    (ps_dir / "ProjectVersion.txt").write_text("m_EditorVersion: 2021.3.8f1\n", encoding="utf-8")

    orig_dir = tmp_path / "OrigData"
    orig_dir.mkdir()

    patches = patch_decompiled_project(proj, orig_dir)
    assert any("Added com.unity.timeline (1.6.4)" in p for p in patches)

    data = json.loads(manifest_file.read_text(encoding="utf-8"))
    assert data["dependencies"].get("com.unity.timeline") == "1.6.4"


def test_normalize_asset_reference_types_local_vs_builtin(tmp_path: Path):
    """Validate that all project-local .mat, .asset, .anim, and .controller files are normalized to type: 3, while built-in resources retain type: 2."""
    from uaporter.android.project_patcher import normalize_asset_reference_types

    proj = tmp_path / "RefNormalizationProj"
    assets_dir = proj / "Assets"
    assets_dir.mkdir(parents=True)

    # 1. Setup project-local assets with .meta files
    mat_guid = "11111111111111111111111111111111"
    asset_guid = "22222222222222222222222222222222"
    anim_guid = "33333333333333333333333333333333"
    ctrl_guid = "44444444444444444444444444444444"

    (assets_dir / "TestMat.mat").write_text("%YAML 1.1\nMaterial:\n", encoding="utf-8")
    (assets_dir / "TestMat.mat.meta").write_text(f"guid: {mat_guid}\nNativeFormatImporter:\n", encoding="utf-8")

    (assets_dir / "TestData.asset").write_text("%YAML 1.1\nMonoBehaviour:\n", encoding="utf-8")
    (assets_dir / "TestData.asset.meta").write_text(f"guid: {asset_guid}\nNativeFormatImporter:\n", encoding="utf-8")

    (assets_dir / "TestClip.anim").write_text("%YAML 1.1\nAnimationClip:\n", encoding="utf-8")
    (assets_dir / "TestClip.anim.meta").write_text(f"guid: {anim_guid}\nNativeFormatImporter:\n", encoding="utf-8")

    (assets_dir / "TestCtrl.controller").write_text("%YAML 1.1\nAnimatorController:\n", encoding="utf-8")
    (assets_dir / "TestCtrl.controller.meta").write_text(f"guid: {ctrl_guid}\nNativeFormatImporter:\n", encoding="utf-8")

    # 2. Scene referencing project-local assets and engine built-in resources with type: 2
    scene_file = assets_dir / "TestScene.unity"
    scene_file.write_text(f"""%YAML 1.1
%TAG !u! tag:unity3d.com,2011:
--- !u!23 &2300000
MeshRenderer:
  m_Materials:
  - {{fileID: 2100000, guid: {mat_guid}, type: 2}}
  - {{fileID: 10300, guid: 0000000000000000f000000000000000, type: 2}}
  - {{fileID: 10754, guid: 0000000000000000e000000000000000, type: 2}}
--- !u!114 &11400000
MonoBehaviour:
  _data: {{fileID: 11400000, guid: {asset_guid}, type: 2}}
--- !u!95 &9500000
Animator:
  m_Controller: {{fileID: 9100000, guid: {ctrl_guid}, type: 2}}
--- !u!74 &7400000
AnimationClip:
  _clip: {{fileID: 7400000, guid: {anim_guid}, type: 2}}
""", encoding="utf-8")

    modified_count = normalize_asset_reference_types(proj)
    assert modified_count >= 1

    scene_content = scene_file.read_text(encoding="utf-8")

    # Local assets must be normalized to type: 3
    assert f"guid: {mat_guid}, type: 3" in scene_content
    assert f"guid: {asset_guid}, type: 3" in scene_content
    assert f"guid: {anim_guid}, type: 3" in scene_content
    assert f"guid: {ctrl_guid}, type: 3" in scene_content

    # Engine built-in resources must retain type: 2
    assert "guid: 0000000000000000f000000000000000, type: 2" in scene_content
    assert "guid: 0000000000000000e000000000000000, type: 2" in scene_content


def test_sanitize_dummy_shader_graph_fallbacks_and_properties(tmp_path: Path):
    """Validate that dummy Shader Graph shaders repair FallbackError to Standard and convert Vector color properties to Color."""
    from uaporter.android.project_patcher import sanitize_dummy_shaders

    proj = tmp_path / "ShaderProj"
    shader_dir = proj / "Assets" / "Shader"
    shader_dir.mkdir(parents=True)

    tv_shader = shader_dir / "Shader Graphs_TV.shader"
    tv_shader.write_text("""Shader "Shader Graphs/TV" {
	Properties {
		_MainTex ("Texture", 2D) = "white" {}
		_Color ("Color", Vector) = (0.5,0.5,0.5,1)
		_Ambient_Occlusion ("Ambient Occlusion", Range(0, 1)) = 0.5
	}
	//DummyShaderTextExporter
	SubShader{
		Tags { "RenderType"="Opaque" }
		LOD 200
		CGPROGRAM
#pragma surface surf Standard
#pragma target 3.0

		sampler2D _MainTex;
		fixed4 _Color;
		struct Input
		{
			float2 uv_MainTex;
		};
		
		void surf(Input IN, inout SurfaceOutputStandard o)
		{
			fixed4 c = tex2D(_MainTex, IN.uv_MainTex) * _Color;
			o.Albedo = c.rgb;
			o.Alpha = c.a;
		}
		ENDCG
	}
	Fallback "Hidden/Shader Graph/FallbackError"
}
""", encoding="utf-8")

    patches = sanitize_dummy_shaders(proj, is_urp=False)
    assert any("Sanitized dummy surface shader" in p for p in patches)

    content = tv_shader.read_text(encoding="utf-8")
    # Verify Fallback was repaired to Standard
    assert 'Fallback "Standard"' in content
    assert 'Fallback "Hidden/Shader Graph/FallbackError"' not in content

    # Verify Vector was converted to Color for _Color property
    assert '_Color ("Color", Color)' in content
    assert '_Color ("Color", Vector)' not in content

    # Verify surface shader Standard PBR lighting pass remains intact
    assert '#pragma surface surf Standard' in content

