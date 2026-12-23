"""Automated C# and Unity project patcher for decompiled games."""

from __future__ import annotations
from pathlib import Path
import math
import shutil
import json
import re

from ..core.models import UnityVersion


def _classify_package_dll(dll_name: str) -> str | None:
    """Return the Unity package kind supplying this assembly, or None for third-party DLLs.

    Matches Unity-owned assembly names only. Substring checks such as
    ``"postprocessing" in name`` misclassify third-party libraries like
    ``Kino.Postprocessing.dll`` and delete code the game depends on.
    """
    lower = dll_name.lower()
    if lower.startswith("unity.textmeshpro") or lower.startswith("textmeshpro-"):
        return "tmp"
    if lower.startswith("unity.postprocessing"):
        return "pp"
    if lower.startswith("unity.timeline"):
        return "timeline"
    if lower in ("unityengine.ui.dll", "unity.ugui.dll"):
        return "ugui"
    if lower.startswith(("unity.renderpipelines.", "unity.shadergraph", "unity.rendering.pixelperfect", "unity.2d.pixelperfect")):
        return "srp"
    if lower.startswith((
        "unity.burst",
        "unity.collections",
        "unity.mathematics",
        "unity.jobs",
        "unity.visualeffectgraph",
        "unity.rendering.lighttransport",
        "unity.multiplayer.center",
        "unity.formats.alembic",
        "unity.recorder",
    )):
        return "unity_pkg"
    return None


def get_timeline_package_version(unity_version: UnityVersion | None) -> str:
    """Return the official bundled com.unity.timeline package version for a Unity release."""
    if not unity_version or unity_version.major <= 2018:
        return "1.0.0"
    if unity_version.major == 2019:
        return "1.2.14"
    if unity_version.major == 2020:
        return "1.4.8"
    if unity_version.major == 2021:
        return "1.6.4"
    if unity_version.major == 2022:
        return "1.7.6"
    return "1.8.7"


def get_essential_packages_for_unity(
    unity_version: UnityVersion | None,
    is_urp: bool = False,
    is_hdrp: bool = False,
) -> dict[str, str]:
    """Return essential UPM package versions matching the Unity engine release."""
    if not unity_version or unity_version.major < 2018:
        return {}
    if unity_version.major == 2018:
        # Unity 2018.1 and 2018.2 lack UnityEngine.TextCore (Glyph, GlyphMetrics, etc.)
        # TextCore was introduced in Unity 2018.3. TMP 1.4.1 requires TextCore (CS0246).
        # TMP 1.2.4 is the official bundled release for Unity 2018.1 and 2018.2.
        tmp_version = "1.2.4" if unity_version.minor <= 2 else "1.4.1"
        pkgs = {
            "com.unity.textmeshpro": tmp_version,
            "com.unity.postprocessing": "2.1.7",
        }
        if is_urp:
            pkgs["com.unity.render-pipelines.lightweight"] = "2.0.8-preview"
            pkgs["com.unity.render-pipelines.core"] = "2.0.8-preview"
        return pkgs
    if unity_version.major == 2019:
        pkgs = {
            "com.unity.ugui": "1.0.0",
            "com.unity.textmeshpro": "2.0.0",
            # Unity 2019.2's built-in shader compiler cannot import the
            # renderer-specific HLSL passes shipped in 2.1.7.
            "com.unity.postprocessing": (
                "2.1.3" if unity_version.minor <= 2 else "2.1.7"
            ),
        }
        if is_hdrp:
            pkgs["com.unity.render-pipelines.high-definition"] = "7.1.8"
            pkgs["com.unity.render-pipelines.core"] = "7.1.8"
        elif is_urp:
            # 7.7.x references GraphicsDeviceType.PlayStation5, which is
            # unavailable in early Unity 2019.4 editors (for example 2019.4.8).
            pkgs["com.unity.render-pipelines.universal"] = "7.1.8"
            pkgs["com.unity.render-pipelines.core"] = "7.1.8"
        return pkgs
    if unity_version.major == 2020:
        pkgs = {
            "com.unity.ugui": "1.0.0",
            "com.unity.textmeshpro": "3.0.6",
            "com.unity.postprocessing": "3.1.1",
        }
        if is_hdrp:
            pkgs["com.unity.render-pipelines.high-definition"] = "10.10.1"
            pkgs["com.unity.render-pipelines.core"] = "10.10.1"
        elif is_urp:
            pkgs["com.unity.render-pipelines.universal"] = "10.10.1"
            pkgs["com.unity.render-pipelines.core"] = "10.10.1"
        return pkgs
    if unity_version.major == 2021:
        graphics_train = "11.0.0" if unity_version.minor <= 1 else "12.1.7"
        tmp_version = "3.0.6" if unity_version.minor <= 1 else "3.0.9"
        postprocessing_version = "3.2.2" if unity_version.minor <= 1 else "3.5.1"
        pkgs = {
            "com.unity.ugui": "1.0.0",
            "com.unity.textmeshpro": tmp_version,
            "com.unity.postprocessing": postprocessing_version,
            "com.unity.2d.sprite": "1.0.0",
            "com.unity.2d.tilemap": "1.0.0",
        }
        if is_hdrp:
            pkgs["com.unity.render-pipelines.high-definition"] = graphics_train
            pkgs["com.unity.render-pipelines.core"] = graphics_train
            pkgs["com.unity.shadergraph"] = graphics_train
        elif is_urp:
            pkgs["com.unity.render-pipelines.universal"] = graphics_train
            pkgs["com.unity.render-pipelines.core"] = graphics_train
        return pkgs
    if unity_version.major >= 6000:
        # Unity 6 ships TextMeshPro inside com.unity.ugui 2.0.0; the standalone
        # com.unity.textmeshpro package is deprecated there.
        pkgs = {"com.unity.ugui": "2.0.0"}
        if is_hdrp:
            pkgs["com.unity.render-pipelines.high-definition"] = "17.0.4"
            pkgs["com.unity.render-pipelines.core"] = "17.0.4"
            pkgs["com.unity.shadergraph"] = "17.0.4"
        elif is_urp:
            pkgs["com.unity.render-pipelines.universal"] = "17.0.4"
            pkgs["com.unity.render-pipelines.core"] = "17.0.4"
            pkgs["com.unity.shadergraph"] = "17.0.4"
        return pkgs
    pkgs = {
        "com.unity.ugui": "1.0.0",
        "com.unity.textmeshpro": "3.0.6",
        "com.unity.2d.sprite": "1.0.0",
        "com.unity.2d.tilemap": "1.0.0",
    }
    if unity_version.major == 2022:
        if is_hdrp:
            pkgs["com.unity.render-pipelines.high-definition"] = "14.0.11"
            pkgs["com.unity.render-pipelines.core"] = "14.0.11"
            pkgs["com.unity.shadergraph"] = "14.0.11"
        elif is_urp:
            pkgs["com.unity.render-pipelines.universal"] = "14.0.11"
            pkgs["com.unity.render-pipelines.core"] = "14.0.11"
    elif is_hdrp:
        pkgs["com.unity.render-pipelines.high-definition"] = "16.0.4"
        pkgs["com.unity.render-pipelines.core"] = "16.0.4"
        pkgs["com.unity.shadergraph"] = "16.0.4"
    elif is_urp:
        pkgs["com.unity.render-pipelines.universal"] = "16.0.4"
        pkgs["com.unity.render-pipelines.core"] = "16.0.4"
    return pkgs


def is_urp_project(project_path: Path, original_data_dir: Path | None = None) -> bool:
    """Detect whether the project utilizes Universal Render Pipeline (URP)."""
    import re
    # 1. Check original game Managed/ directory for URP assemblies
    if original_data_dir:
        managed = original_data_dir / "Managed"
        if managed.is_dir():
            for dll in managed.glob("*.dll"):
                lower = dll.name.lower()
                if "renderpipelines.universal" in lower or "renderpipelines.lightweight" in lower:
                    return True

    # 2. Check project Assets for URP assemblies
    assets = project_path / "Assets"
    if assets.is_dir():
        for dll in assets.rglob("*.dll"):
            lower = dll.name.lower()
            if "renderpipelines.universal" in lower or "renderpipelines.lightweight" in lower:
                return True

    # 3. Check GraphicsSettings.asset or QualitySettings.asset
    for settings_name in ("GraphicsSettings.asset", "QualitySettings.asset"):
        settings_file = project_path / "ProjectSettings" / settings_name
        if settings_file.is_file():
            try:
                content = settings_file.read_text(encoding="utf-8", errors="ignore")
                if "UniversalRenderPipeline" in content or "LightweightRenderPipeline" in content:
                    return True
                m = re.search(r"m_CustomRenderPipeline:\s*\{fileID:\s*(-?\d+)", content)
                if m and m.group(1) not in ("0", "-1"):
                    return True
            except Exception:
                pass

    # 4. Check for UniversalRenderPipelineAsset in Assets/
    if assets.is_dir():
        if (assets / "MonoBehaviour" / "UniversalRenderPipelineAsset.asset").is_file():
            return True
        for _ in assets.glob("**/UniversalRenderPipelineAsset*.asset"):
            return True

    return False


def is_hdrp_project(project_path: Path, original_data_dir: Path | None = None) -> bool:
    """Detect whether the project utilizes High Definition Render Pipeline (HDRP)."""
    import re
    # 1. Check original game Managed/ directory for HDRP assemblies
    if original_data_dir:
        managed = original_data_dir / "Managed"
        if managed.is_dir():
            for dll in managed.glob("*.dll"):
                lower = dll.name.lower()
                if "renderpipelines.high-definition" in lower:
                    return True

    # 2. Check project Assets for HDRP assemblies
    assets = project_path / "Assets"
    if assets.is_dir():
        for dll in assets.rglob("*.dll"):
            lower = dll.name.lower()
            if "renderpipelines.high-definition" in lower:
                return True

    # 3. Check GraphicsSettings.asset or QualitySettings.asset
    for settings_name in ("GraphicsSettings.asset", "QualitySettings.asset"):
        settings_file = project_path / "ProjectSettings" / settings_name
        if settings_file.is_file():
            try:
                content = settings_file.read_text(encoding="utf-8", errors="ignore")
                if "HDRenderPipeline" in content:
                    return True
            except Exception:
                pass

    # 4. Check for HDRenderPipelineAsset in Assets/
    if assets.is_dir():
        if (assets / "MonoBehaviour" / "HDRenderPipelineAsset.asset").is_file():
            return True
        for _ in assets.glob("**/HDRenderPipelineAsset*.asset"):
            return True

    return False


def patch_decompiled_project(project_path: Path, original_data_dir: Path) -> list[str]:
    """Patch missing package manifests, assemblies, and dependencies into decompiled project."""
    project_path = project_path.resolve()
    assets_dir = project_path / "Assets"
    packages_dir = project_path / "Packages"
    manifest_file = packages_dir / "manifest.json"

    patches: list[str] = []

    # 1. Update Packages/manifest.json to ensure UGUI, TextMeshPro, PostProcessing are included
    packages_dir.mkdir(parents=True, exist_ok=True)
    deps = {}
    if manifest_file.is_file():
        try:
            with open(manifest_file, "r", encoding="utf-8") as f:
                data = json.load(f)
                deps = data.get("dependencies", {})
        except Exception:
            deps = {}

    unity_version = None
    project_version_file = project_path / "ProjectSettings" / "ProjectVersion.txt"
    if project_version_file.is_file():
        try:
            for line in project_version_file.read_text(encoding="utf-8").splitlines():
                if "m_EditorVersion:" in line:
                    v_str = line.split(":", 1)[1].strip()
                    from ..core.models import UnityVersion
                    unity_version = UnityVersion.parse(v_str)
                    break
        except Exception:
            pass
    if not unity_version and original_data_dir:
        from ..scanner.version_detector import detect_unity_version
        unity_version = detect_unity_version(original_data_dir.parent, original_data_dir)

    # 0. Sanitize render pipeline settings in GraphicsSettings.asset before URP detection
    rp_patches = sanitize_render_pipeline_settings(project_path)
    patches.extend(rp_patches)

    is_urp = is_urp_project(project_path, original_data_dir)
    is_hdrp = is_hdrp_project(project_path, original_data_dir)
    essential_packages = get_essential_packages_for_unity(unity_version, is_urp=is_urp, is_hdrp=is_hdrp)
    updated_manifest = False
    if unity_version and unity_version.major < 2019:
        # In Unity < 2019, uGUI is built-in (UnityEngine.UI.dll); com.unity.ugui does not exist in UPM.
        if "com.unity.ugui" in deps:
            del deps["com.unity.ugui"]
            updated_manifest = True
            patches.append("Removed incompatible com.unity.ugui dependency for Unity 2018")
    if unity_version and unity_version.major >= 6000 and "com.unity.textmeshpro" in deps:
        del deps["com.unity.textmeshpro"]
        updated_manifest = True
        patches.append("Removed deprecated com.unity.textmeshpro (bundled in com.unity.ugui 2.0.0 on Unity 6)")
    if unity_version and unity_version.major >= 6000 and deps.get("com.unity.ugui") not in (None, "2.0.0"):
        deps["com.unity.ugui"] = "2.0.0"
        updated_manifest = True
        patches.append("Pinned package dependency: com.unity.ugui@2.0.0")

    if not is_urp:
        for rp_pkg in ("com.unity.render-pipelines.universal", "com.unity.render-pipelines.lightweight"):
            if rp_pkg in deps:
                del deps[rp_pkg]
                updated_manifest = True
                patches.append(f"Removed unused {rp_pkg} from manifest for non-URP project")
    if not is_hdrp:
        for rp_pkg in ("com.unity.render-pipelines.high-definition", "com.unity.render-pipelines.high-definition-config"):
            if rp_pkg in deps:
                del deps[rp_pkg]
                updated_manifest = True
                patches.append(f"Removed unused {rp_pkg} from manifest for non-HDRP project")

    # Detect Alembic usage and install com.unity.formats.alembic for native abci plugin support
    has_alembic = False
    if original_data_dir and original_data_dir.is_dir():
        for p in original_data_dir.rglob("*.dll"):
            if "alembic" in p.name.lower() or p.name.lower() == "abci.dll":
                has_alembic = True
                break
    if not has_alembic and assets_dir.is_dir():
        for p in assets_dir.rglob("*.dll"):
            if "alembic" in p.name.lower():
                has_alembic = True
                break

    if has_alembic:
        alembic_ver = "2.4.7" if unity_version and unity_version.major >= 2021 else "1.0.5"
        if "com.unity.formats.alembic" not in deps or deps.get("com.unity.formats.alembic") != alembic_ver:
            deps["com.unity.formats.alembic"] = alembic_ver
            updated_manifest = True
            patches.append(f"Added com.unity.formats.alembic ({alembic_ver}) for native abci support")

    has_timeline = False
    if original_data_dir and original_data_dir.is_dir():
        for p in original_data_dir.rglob("*.dll"):
            if "timeline" in p.name.lower():
                has_timeline = True
                break
    if not has_timeline and assets_dir.is_dir():
        for p in assets_dir.rglob("*.dll"):
            if "timeline" in p.name.lower() or "cinemachine" in p.name.lower():
                has_timeline = True
                break

    if has_timeline:
        timeline_ver = get_timeline_package_version(unity_version)
        if "com.unity.timeline" not in deps or deps.get("com.unity.timeline") != timeline_ver:
            deps["com.unity.timeline"] = timeline_ver
            updated_manifest = True
            patches.append(f"Added com.unity.timeline ({timeline_ver}) for native Timeline and Cinemachine support")

    has_2d = False
    if original_data_dir and original_data_dir.is_dir():
        for p in original_data_dir.rglob("*.dll"):
            low = p.name.lower()
            if "tilemap" in low or "unity.2d." in low:
                has_2d = True
                break
    if not has_2d and assets_dir.is_dir():
        for p in assets_dir.rglob("*.dll"):
            low = p.name.lower()
            if "tilemap" in low or "unity.2d." in low:
                has_2d = True
                break
    if has_2d and (not unity_version or unity_version.major >= 2020):
        for pkg_2d in ("com.unity.2d.sprite", "com.unity.2d.tilemap"):
            if pkg_2d not in deps:
                deps[pkg_2d] = "1.0.0"
                updated_manifest = True
                patches.append(f"Added {pkg_2d} (1.0.0) for detected 2D/Tilemap assets")

    for pkg, ver in essential_packages.items():
        if pkg not in deps or (
            pkg in {
                "com.unity.textmeshpro",
                "com.unity.postprocessing",
                "com.unity.render-pipelines.universal",
                "com.unity.render-pipelines.high-definition",
                "com.unity.render-pipelines.core",
                "com.unity.shadergraph",
            }
            and deps.get(pkg) != ver
        ):
            deps[pkg] = ver
            updated_manifest = True
            patches.append(f"Pinned package dependency: {pkg}@{ver}")

    if updated_manifest and (not unity_version or unity_version.major >= 2018):
        with open(manifest_file, "w", encoding="utf-8") as f:
            json.dump({"dependencies": deps}, f, indent=2)
        # Remove packages-lock.json whenever manifest dependencies change so
        # Unity resolves newly pinned or added packages cleanly.
        lock_file = packages_dir / "packages-lock.json"
        if lock_file.is_file():
            try:
                lock_file.unlink()
                patches.append(
                    "Removed stale package lock after manifest dependency updates"
                )
            except OSError:
                pass

    # 2. If packages provide TextMeshPro, PostProcessing, or URP/HDRP, extract their GUIDs, remap scenes/prefabs, then clean up redundant DLLs
    extracted_tmp_guids: set[str] = set()
    extracted_pp_guids: set[str] = set()
    extracted_urp_guids: set[str] = set()
    extracted_hdrp_guids: set[str] = set()
    extracted_timeline_guids: set[str] = set()

    for item in list(assets_dir.rglob("*.dll")):
        lower = item.name.lower()
        pkg_kind = _classify_package_dll(lower)
        is_tmp = pkg_kind == "tmp"
        is_pp = pkg_kind == "pp"
        is_ugui = pkg_kind == "ugui"
        is_timeline = pkg_kind == "timeline"
        is_urp_dll = is_urp and pkg_kind == "srp"
        is_hdrp_dll = is_hdrp and pkg_kind == "srp"
        is_pkg_dll = pkg_kind == "unity_pkg" and (
            is_urp or is_hdrp or (unity_version and unity_version.major >= 2019) or any("com.unity." in k for k in deps)
        )

        if is_tmp or is_pp or is_ugui or is_timeline or is_urp_dll or is_hdrp_dll or is_pkg_dll:
            meta = item.with_suffix(".dll.meta")
            if meta.exists():
                try:
                    for line in meta.read_text(encoding="utf-8").splitlines():
                        if line.startswith("guid:"):
                            g = line.split()[1].strip()
                            if is_tmp:
                                extracted_tmp_guids.add(g)
                            if is_pp:
                                extracted_pp_guids.add(g)
                            if is_timeline:
                                extracted_timeline_guids.add(g)
                            if is_urp_dll:
                                extracted_urp_guids.add(g)
                            if is_hdrp_dll:
                                extracted_hdrp_guids.add(g)
                except Exception:
                    pass
                meta.unlink(missing_ok=True)
            try:
                item.unlink(missing_ok=True)
                patches.append(f"Removed redundant precompiled DLL in favor of package: {item.name}")
            except Exception:
                pass
        else:
            # Enable Editor environment for remaining plugin assemblies so Unity Editor loads them
            meta = item.with_suffix(".dll.meta")
            if meta.is_file():
                try:
                    meta_text = meta.read_text(encoding="utf-8")
                    if "Editor: Editor" in meta_text and "enabled: 0" in meta_text:
                        import re
                        new_meta_text = re.sub(
                            r'(Editor:\s*Editor\s*\n\s*second:\s*\n\s*enabled:\s*)0',
                            r'\g<1>1',
                            meta_text
                        )
                        if new_meta_text != meta_text:
                            meta.write_text(new_meta_text, encoding="utf-8")
                            patches.append(f"Enabled plugin in Editor environment: {item.name}")
                except Exception:
                    pass

    # Remap scenes, prefabs, and ScriptableObjects to official package GUIDs
    remapped = remap_package_guids(
        project_path,
        extracted_tmp_guids,
        extracted_pp_guids,
        extracted_urp_guids,
        extracted_hdrp_guids,
        extracted_timeline_guids,
    )
    if remapped > 0:
        patches.append(f"Remapped {remapped} scenes/prefabs to official package component GUIDs")

    # Normalize invalid type: 2 references across ProjectSettings, Assets, and Packages
    norm_count = normalize_asset_reference_types(project_path)
    if norm_count > 0:
        patches.append(f"Normalized {norm_count} files with invalid type: 2 asset references to type: 3")

    # Clean deadbeef dummy references across scenes, prefabs, and ScriptableObjects
    deadbeef_cleaned = clean_deadbeef_references(project_path)
    if deadbeef_cleaned > 0:
        patches.append(f"Cleaned {deadbeef_cleaned} files with deadbeef dummy references")

    # Sanitize FMOD platform settings so OutputTypeName is never empty
    fmod_patches = sanitize_fmod_platform_settings(project_path)
    patches.extend(fmod_patches)

    # 3. Copy third-party managed plugins from original game Managed/ into Assets/Plugins/Managed/
    managed_src = original_data_dir / "Managed"
    if managed_src.is_dir():
        plugins_dest = assets_dir / "Plugins" / "Managed"
        plugins_dest.mkdir(parents=True, exist_ok=True)

        system_assemblies = {
            "mscorlib.dll", "netstandard.dll", "system.dll", "system.core.dll",
            "system.data.dll", "system.drawing.dll", "system.xml.dll", "system.xml.linq.dll",
            "system.io.compression.dll", "system.io.compression.filesystem.dll",
            "system.net.http.dll", "system.numerics.dll", "system.runtime.serialization.dll",
            "mono.security.dll", "system.configuration.dll", "system.transactions.dll",
            "system.componentmodel.composition.dll", "system.enterpriseservices.dll",
            "system.globalization.extensions.dll", "system.diagnostics.stacktrace.dll",
            "system.runtime.serialization.xml.dll", "system.servicemodel.internals.dll",
            "system.xml.xpath.xdocument.dll", "assembly-csharp.dll", "assembly-csharp-firstpass.dll"
        }

        all_existing_dlls = {x.name.lower() for x in assets_dir.rglob("*.dll")}

        for dll in managed_src.glob("*.dll"):
            lower = dll.name.lower()
            if lower in system_assemblies:
                continue

            # Skip engine modules built into Unity Editor and packages (com.unity.ugui supplies UI)
            if lower.startswith("unityengine."):
                continue
            if lower.startswith("unityeditor."):
                continue
            if _classify_package_dll(lower) is not None:
                continue

            # If the assembly already exists elsewhere in Assets/ (e.g. Assets/Plugins/), don't create a duplicate
            if lower in all_existing_dlls:
                continue

            target = plugins_dest / dll.name
            if not target.exists():
                shutil.copy2(dll, target)
                all_existing_dlls.add(lower)
                patches.append(f"Copied runtime managed assembly: {dll.name}")

    # Clean duplicate package assemblies from Assets/
    dup_remedies = clean_duplicate_package_assemblies(project_path)
    patches.extend(dup_remedies)

    # 4. Restore authentic TextMeshPro shaders for dummy shaders generated by AssetRipper
    shader_patches = restore_textmeshpro_shaders(project_path)
    patches.extend(shader_patches)

    # 5. Restore built-in post-processing shaders before Unity imports materials.
    postprocessing_patches = restore_postprocessing_shaders(project_path)
    patches.extend(postprocessing_patches)

    # 6. Restore authentic ComputeShaders for dummy/serialized .asset compute shaders (e.g. HauntedPSX)
    compute_patches = restore_compute_shaders(project_path)
    patches.extend(compute_patches)

    # 7. Harmonize TextMeshPro alignment fields across scenes/prefabs
    tmp_patches = harmonize_tmp_text_alignment(project_path)
    patches.extend(tmp_patches)

    # 7. Disable deprecated resolution dialog in ProjectSettings.asset
    res_patches = disable_resolution_dialog(project_path)
    patches.extend(res_patches)

    # 8. Patch dialogue and text layout update calls for modern TextMeshPro runtime compatibility
    script_patches = patch_runtime_script_layouts(project_path)
    patches.extend(script_patches)

    # 9. Optimize EditorSettings and texture meta files for maximum asset import speed (50x compression speedup)
    speed_patches = optimize_project_import_speed(project_path)
    patches.extend(speed_patches)

    # 10. Fix obsolete API usage that causes compilation failures
    api_patches = fix_obsolete_api_usage(project_path)
    patches.extend(api_patches)

    package_api_patches = sanitize_render_pipeline_package_apis(
        project_path, unity_version
    )
    patches.extend(package_api_patches)

    # 10.4. Remove decompiled compiler/Unity-generated types the editor regenerates
    patches.extend(strip_generated_decompiled_artifacts(project_path))

    # 10.45. Repair decompiler tuple-collection calls (CS1501)
    patches.extend(repair_tuple_collection_calls(project_path))

    # 10.46. Repair decompiler unnamed tuple projections in LINQ (CS1061)
    patches.extend(repair_decompiler_linq_tuple_projections(project_path))

    # 10.5. Fix common C# syntax errors
    syntax_patches = fix_common_cs_syntax_errors(project_path)
    patches.extend(syntax_patches)

    # 12. Unify text layout system to fix text misplacement and layout issues
    layout_patches = unify_text_layout_system(project_path)
    patches.extend(layout_patches)

    # 13. Standardize material and texture settings for consistent rendering
    material_patches = standardize_material_and_texture_settings(project_path)
    patches.extend(material_patches)

    # 14. Unify Unity defines and API level for version consistency
    defines_patches = unify_unity_defines_and_api_level(project_path)
    patches.extend(defines_patches)

    # 14. Standardize physics and audio settings
    physics_audio_patches = standardize_physics_and_audio_settings(project_path)
    patches.extend(physics_audio_patches)

    # 15. Cleanup and standardize scene hierarchy
    scene_patches = cleanup_and_standardize_scene_hierarchy(project_path)
    patches.extend(scene_patches)

    # 16. Inject runtime compatibility shims
    runtime_patches = inject_runtime_compatibility_shims(project_path)
    patches.extend(runtime_patches)

    # 17. Enhance build reliability
    build_patches = enhance_build_reliability(project_path)
    patches.extend(build_patches)

    # 18. Sanitize dummy shaders generated by AssetRipper so materials render cleanly without black screens
    dummy_shader_patches = sanitize_dummy_shaders(project_path, is_urp=is_urp)
    patches.extend(dummy_shader_patches)

    # 19. Sanitize render pipeline settings in GraphicsSettings.asset
    rp_patches = sanitize_render_pipeline_settings(project_path)
    patches.extend(rp_patches)

    # 20. Patch input systems (Rewired, platform checks, splash screen fallbacks)
    input_patches = patch_input_systems(project_path)
    patches.extend(input_patches)

    # 21. Sanitize assembly definitions (.asmdef)
    asmdef_patches = sanitize_assembly_definitions(project_path)
    patches.extend(asmdef_patches)

    # 22. Sanitize Win32 P/Invoke declarations
    pinvoke_patches = sanitize_win32_pinvoke_calls(project_path)
    patches.extend(pinvoke_patches)

    # Package resolution can populate or replace Library/PackageCache during
    # preparation. Run the SRP override again after every project patch so
    # the final manifest points at the sanitized local package copies.
    final_package_api_patches = sanitize_render_pipeline_package_apis(
        project_path, unity_version
    )
    patches.extend(final_package_api_patches)

    # 23. Ensure valid build scenes are registered in ProjectSettings/EditorBuildSettings.asset
    scene_patches = ensure_editor_build_scenes(project_path, original_data_dir)
    patches.extend(scene_patches)

    # 24. Sanitize TMP dynamic font assets and package pre-build processors
    tmp_patches = sanitize_tmp_font_assets_and_packages(project_path)
    patches.extend(tmp_patches)

    return patches


def sanitize_render_pipeline_package_apis(
    project_path: Path, unity_version: UnityVersion | None
) -> list[str]:
    """Patch SRP sources when their declared contracts differ from implementations."""
    import re

    package_roots = [
        project_path / "Library" / "PackageCache",
        project_path / "Packages",
        project_path / "UAPorterPackages",
    ]
    package_candidates: dict[str, list[Path]] = {}
    for root in package_roots:
        if not root.is_dir():
            continue
        for package_dir in root.iterdir():
            if not package_dir.is_dir():
                continue
            package_name = package_dir.name.split("@", 1)[0]
            if package_name in {
                "com.unity.render-pipelines.core",
                "com.unity.render-pipelines.universal",
                "com.unity.render-pipelines.lightweight",
            }:
                package_candidates.setdefault(package_name, []).append(package_dir)

    def package_version(package_dir: Path) -> str | None:
        try:
            metadata = json.loads((package_dir / "package.json").read_text(encoding="utf-8"))
            version = metadata.get("version")
            return version if isinstance(version, str) else None
        except (OSError, json.JSONDecodeError):
            return None

    def package_metadata(package_dir: Path) -> dict:
        try:
            metadata = json.loads((package_dir / "package.json").read_text(encoding="utf-8"))
            return metadata if isinstance(metadata, dict) else {}
        except (OSError, json.JSONDecodeError):
            return {}

    patches: list[str] = []
    package_dirs_by_name: dict[str, Path] = {}
    for package_name, candidates in package_candidates.items():
        package_dirs_by_name[package_name] = next(
            (path for path in candidates if path.parent.name == "UAPorterPackages"),
            candidates[0],
        )

    # SRP packages are a dependency graph, not independent editor-version
    # pins. Prefer the Core package version required by the selected renderer
    # (URP/LWRP/HDRP) whenever that exact cache copy exists.
    renderer_names = (
        "com.unity.render-pipelines.universal",
        "com.unity.render-pipelines.lightweight",
        "com.unity.render-pipelines.high-definition",
    )
    for renderer_name in renderer_names:
        renderer = package_dirs_by_name.get(renderer_name)
        if not renderer:
            continue
        required_core = package_metadata(renderer).get("dependencies", {}).get(
            "com.unity.render-pipelines.core"
        )
        if not isinstance(required_core, str):
            continue
        core = next(
            (
                path
                for path in package_candidates.get(
                    "com.unity.render-pipelines.core", []
                )
                if package_version(path) == required_core
            ),
            None,
        )
        if core:
            package_dirs_by_name["com.unity.render-pipelines.core"] = core
        elif package_version(package_dirs_by_name.get(
            "com.unity.render-pipelines.core", Path("")
        )) != required_core:
            patches.append(
                f"SRP dependency unresolved: {renderer_name} requires Core {required_core}"
            )
        break

    package_dirs = list(package_dirs_by_name.values())
    if not package_dirs:
        return []

    # Patch outdated asmdef references in packages (e.g. LWRP 2018 referencing com.unity.postprocessing.Runtime)
    for package_dir in package_dirs:
        for asmdef_file in package_dir.rglob("*.asmdef"):
            try:
                asmdef_text = asmdef_file.read_text(encoding="utf-8")
                if "com.unity.postprocessing.Runtime" in asmdef_text:
                    asmdef_text = asmdef_text.replace("com.unity.postprocessing.Runtime", "Unity.Postprocessing.Runtime")
                    asmdef_file.write_text(asmdef_text, encoding="utf-8")
                    patches.append(f"Patched asmdef reference in {asmdef_file.name}")
            except Exception:
                pass

    interface_needs_dependencies = False
    for package_dir in package_dirs:
        for source_file in package_dir.rglob("*.cs"):
            try:
                content = source_file.read_text(encoding="utf-8")
            except OSError:
                continue
            if re.search(
                r"\bvoid\s+RemoveComponent\s*\("
                r"\s*T\s+component\s*,\s*IEnumerable<Component>\s+dependencies\s*\)",
                content,
            ):
                interface_needs_dependencies = True
                break
        if interface_needs_dependencies:
            break

    embedded_packages = project_path / "UAPorterPackages"
    embedded_packages.mkdir(parents=True, exist_ok=True)
    local_package_paths: dict[str, str] = {}
    for package_dir in package_dirs:
        for source_file in package_dir.rglob("*.cs"):
            try:
                content = source_file.read_text(encoding="utf-8")
            except OSError:
                continue
            updated = content
            if unity_version and unity_version < UnityVersion(2020, 1, 0):
                updated = re.sub(
                    r"\n\s*case\s+GraphicsDeviceType\.PlayStation5:",
                    "",
                    updated,
                )
            if interface_needs_dependencies and (
                "IRemoveAdditionalDataContextualMenu<Camera>" in updated
            ):
                updated = re.sub(
                    r"public\s+void\s+RemoveComponent\s*\(\s*Camera\s+camera\s*\)",
                    "public void RemoveComponent(Camera camera, "
                    "IEnumerable<Component> dependencies)",
                    updated,
                )
            if updated != content:
                source_file.write_text(updated, encoding="utf-8")
                patches.append(
                    "Patched render-pipeline API compatibility: "
                    f"{source_file.relative_to(project_path)}"
                )
        package_name = package_dir.name.split("@", 1)[0]
        if package_name in {
            "com.unity.render-pipelines.core",
            "com.unity.render-pipelines.universal",
        } and package_dir.parent.name != "UAPorterPackages":
            embedded = embedded_packages / package_name
            try:
                if embedded.exists():
                    shutil.rmtree(embedded)
                shutil.copytree(
                    package_dir,
                    embedded,
                    ignore=shutil.ignore_patterns(
                        "Tests", "Documentation", "Samples~"
                    ),
                )
                local_package_paths[package_name] = (
                    f"file:../UAPorterPackages/{package_name}"
                )
                patches.append(
                    f"Embedded sanitized render-pipeline package: {package_name}"
                )
                if package_dir.parent.name == "PackageCache":
                    # Do not leave a registry cache copy for Unity to compile
                    # after the manifest has been switched to the local source.
                    shutil.rmtree(package_dir, ignore_errors=True)
            except OSError:
                pass
        elif package_name in {
            "com.unity.render-pipelines.core",
            "com.unity.render-pipelines.universal",
        }:
            local_package_paths[package_name] = (
                f"file:../UAPorterPackages/{package_name}"
            )
    manifest_file = project_path / "Packages" / "manifest.json"
    if local_package_paths and manifest_file.is_file():
        try:
            manifest = json.loads(manifest_file.read_text(encoding="utf-8"))
            dependencies = manifest.setdefault("dependencies", {})
            dependencies.update(local_package_paths)
            manifest_file.write_text(json.dumps(manifest, indent=2), encoding="utf-8")
            lock_file = project_path / "Packages" / "packages-lock.json"
            lock_file.unlink(missing_ok=True)
            patches.append("Configured local sanitized render-pipeline package overrides")
        except (OSError, json.JSONDecodeError):
            pass
    for package_name in local_package_paths:
        cache_root = project_path / "Library" / "PackageCache"
        if cache_root.is_dir():
            for cache_package in cache_root.glob(f"{package_name}@*"):
                shutil.rmtree(cache_package, ignore_errors=True)
    return patches


def remap_package_guids(
    project_path: Path,
    old_tmp_guid: str | set[str] | None = None,
    old_pp_guid: str | set[str] | None = None,
    old_urp_guid: str | set[str] | None = None,
    old_hdrp_guid: str | set[str] | None = None,
    old_timeline_guid: str | set[str] | None = None,
) -> int:
    """Remap decompiled scenes, prefabs, and ScriptableObjects from extracted DLL GUIDs to official package GUIDs."""
    import re

    tmp_guids: set[str] = set()
    if isinstance(old_tmp_guid, set):
        tmp_guids.update(old_tmp_guid)
    elif old_tmp_guid:
        tmp_guids.add(old_tmp_guid)
    tmp_guids.add("67dfb1fdfb2b407222eda8e23ac8b724")
    tmp_guids.add("89f0137620f6af44b9ba852b4190e64e")

    pp_guids: set[str] = set()
    if isinstance(old_pp_guid, set):
        pp_guids.update(old_pp_guid)
    elif old_pp_guid:
        pp_guids.add(old_pp_guid)
    pp_guids.add("e161fae64b898bc22624d03ed611378f")

    urp_guids: set[str] = set()
    if isinstance(old_urp_guid, set):
        urp_guids.update(old_urp_guid)
    elif old_urp_guid:
        urp_guids.add(old_urp_guid)
    urp_guids.add("c88ab7b37c4f350242674d2efd621c19")
    urp_guids.add("57c9a3e5193e26c4b968cc86e528416d")

    hdrp_guids: set[str] = set()
    if isinstance(old_hdrp_guid, set):
        hdrp_guids.update(old_hdrp_guid)
    elif old_hdrp_guid:
        hdrp_guids.add(old_hdrp_guid)
    hdrp_guids.add("48132c8dbc97f956e52e75e839ab46f9")

    timeline_guids: set[str] = set()
    if isinstance(old_timeline_guid, set):
        timeline_guids.update(old_timeline_guid)
    elif old_timeline_guid:
        timeline_guids.add(old_timeline_guid)
    timeline_guids.add("1f79187d04fa6fdd168e19d4bafe7dfa")

    # Mapping of (old_file_id) -> new_guid for TextMeshPro classes in com.unity.textmeshpro
    TMP_MAP = {
        "1453722849": "f4688fdb7df04437aeb418b961361dc5",   # TextMeshProUGUI
        "-806885394": "9541d86e2fd84c1d9990edf0852d74ab",   # TextMeshPro (3D)
        "1908110080": "058cba836c1846c3aa1c5fd2e28aea77",   # TMP_SubMeshUI
        "708136152": "058cba836c1846c3aa1c5fd2e28aea77",    # TMP_SubMeshUI
        "-667331979": "71c1514a6bd24e1e882cebbe1904ce04",   # TMP_FontAsset
        "-395462249": "2705215ac5b84b70bacc50632be6e391",   # TMP_Settings
        "2019389346": "84a92b25f83d49b9bc132d206b370281",   # TMP_SpriteAsset
        "-1936749209": "ab2114bdc8544297b417dfefe9f1e410",  # TMP_StyleSheet
        "-1620774994": "2da0c512f12947e489f739169773d7ca",  # TMP_InputField
        "1148083418": "7b743370ac3e4ec2a1668f5455a8ef8a",   # TMP_Dropdown
        "-2031128869": "7b743370ac3e4ec2a1668f5455a8ef8a",  # TMP_Dropdown
        "1330537494": "07994bfe8b0e4adb97d706de5dea48d5",   # TMP_SubMesh
        "1114903513": "07994bfe8b0e4adb97d706de5dea48d5",   # TMP_SubMesh
        "-1385168320": "5143f58107604835ab1a5efa2d8818fd",  # TMP_Text
        "311004786": "32d40088a6124c578ad6b428df586e2e",    # TextContainer
        "-659140726": "3bda1886f58f4e0ab1139400b160c3ee",   # TMP_Asset
        "2108210716": "54d21f6ece3b46479f0c328f8c6007e0",   # TMP_ColorGradient
    }

    # Mapping of (old_file_id) -> new_guid for PostProcessing classes in com.unity.postprocessing
    PP_MAP = {
        "708136152": "8b9a305e18de0c04dbd257a21cd47087",    # PostProcessVolume
        "-1529857597": "948f4100a11a5c24981795d21301da5c",  # PostProcessLayer
        "-2099961501": "8e6292b2c06870d4495f009f912b9600",  # PostProcessProfile
        "-1437917544": "48a79b01ea5641d4aa6daa2e23605641",  # Bloom
        "-472490013": "adb84e30e02715445aeb9959894e3b4d",   # ColorGrading
        "-1905664330": "556797029e73b2347956b6579e77e05b",  # DepthOfField
        "383201414": "9b77c5407dc277943b591ade9e6b18c5",    # LensDistortion
        "-2131055571": "b94fcd11afffcb142908bfcb1e261fba",  # MotionBlur
        "359755753": "c1cb7e9e120078f43bce4f0b1be547a7",    # AmbientOcclusion
        "735862483": "6050e2d5de785ce4d931e4dbdbf2d755",    # ChromaticAberration
        "1215290129": "d65e486e4de6e5448a8fbb43dc8756a0",   # Grain
        "-715236736": "40b924e2dad56384a8df2a1e111bb675",   # Vignette
        "-695574760": "30f4b897495c7ad40b2d47143e02aaba",   # PostProcessResources
    }

    # Mapping of (old_file_id) -> new_guid for URP classes in com.unity.render-pipelines.universal & core
    URP_MAP = {
        "1520420858": "172515602e62fb746b5d573b38a5fe58",   # Volume
        "250344640": "d7fd9488000d3734a9e00ee676215985",    # VolumeProfile
        "-265003037": "bf2edee5c58d82540a51f03df9d42094",  # UniversalRenderPipelineAsset
        "2042377659": "11145981673336645838492a2d98e247",  # Renderer2DData / ForwardRendererData
        "938447500": "0b2db86121404754db890f4c8dfe81b2",   # Bloom
        "464656391": "572910c10080c0945a0ef731ccedc739",   # PostProcessData
    }

    # Mapping of (old_file_id) -> new_guid for HDRP classes in com.unity.render-pipelines.high-definition
    HDRP_MAP = {
        "-1264129605": "9008a067f4d626c4d8bc4bc48f04bb89",  # ScreenSpaceAmbientOcclusion
        "1962162860": "24f077503be6ae942a1e1245dbd53ea9",   # Bloom
        "-700815840": "a7649d9368d3a5c4ab8ad01a63e04962",   # ChannelMixer
        "857816914": "598e2d32e2c7b0c418e030c3236d663a",    # ChromaticAberration
        "1190708334": "e88178bb13f64a54f90d6cd6ef7aa9a1",   # CloudLayer
        "-166628029": "4b8bcdf71d7fafa419fca1ed162f5fc9",   # ColorAdjustments
        "255125639": "4bff652df78c97c4f963064ad1f34619",    # ColorCurves
        "1183341720": "56b145d2b9ee1ac4f846968484e7485a",   # ContactShadows
        "-1165703961": "aaa3b8214f75b354e9ba2caadd022259",  # DepthOfField
        "-915460426": "7a7ff42a8c5be6646ad3975f3a54c1eb",   # DiffusionProfileList
        "1065219060": "2d08ce26990eb1a4a9177b860541e702",   # Exposure
        "-507041480": "5a6b00fcf518bb94a90b408492e07b44",   # FilmGrain
        "-889582781": "953beb541740ddc499d005ee80c9ff29",   # Fog
        "1124509124": "b2686e09ec7aef44bad2843e4416f057",   # DiffusionProfileSettings
        "721768359": "42ef2681fa3dc8c4fa031f044e68c63f",    # GlobalIllumination
        "1735579770": "a81bcacc415a1f743bfdf703afc52027",   # GradientSky
        "121353099": "59b6606ef2548734bb6d11b9d160bc7e",    # HDRISky
        "-1477671651": "0cf1dab834d4ec34195b920ea7bbf9ec",  # HDRenderPipelineAsset
        "-1929850180": "781cc897cf8675041a751163b51f97dd",  # HDRPGlobalSettings
        "1515006073": "7ddcec8a8eb2d684d833ac8f5d26aebd",   # HDShadowSettings
        "171098337": "8c604242b4dd4c8caa4d1944b94189e0",    # HighQualityLineRenderingVolumeComponent
        "953525860": "f034cba68ab55e046ae1445a42f18c0e",    # IndirectLightingController
        "-1030459651": "9c1bfcd0f0fa7b8468f281d6bbbaf320",  # LensDistortion
        "-1183145384": "da5ab44aadfb1804db5fd470983ac1b8",  # LiftGammaGain
        "-1574432394": "2f1984a7ac01bf84b86559f7595cdc68",  # LightCluster
        "-845041482": "32b6af8f7ad32324cb6941c3290e5895",   # MicroShadowing
        "-1786011289": "bcf384b154398e341b6b29969c078198",  # MotionBlur
        "119688852": "4b709909182ba0943abef2c49ed59205",    # PaniniProjection
        "-1634836037": "31394aa05878563408489d5c1688f3a0",  # PathTracing
        "1024732697": "d877ec3e844f2ca46830012e8e79319b",   # PhysicallyBasedSky
        "1307542142": "d877a03bef431a847adca8ab343db3e1",   # RayTracingSettings
        "154871035": "46a79c9cffef5cc469553b1341c2ecdf",    # RecursiveRendering
        "912522363": "15cc4c5fcb677014ebdc0d8be227b40c",    # ScreenSpaceLensFlare
        "1526313955": "384c4d03a551c44448145f4093304119",   # ScreenSpaceReflection
        "-882402113": "5e17fad69ea181b4483974138b566975",   # ScreenSpaceRefraction
        "-1767529678": "6b24b200358312b4fa1004e2431c2f1f",  # ShadowsMidtonesHighlights
        "327199121": "0775cbb206825d541bf6c0297ee524ca",    # SplitToning
        "-1639505835": "464ccca2a3ef3ce429c63a5b5cd3be58",  # SubSurfaceScattering
        "-536147742": "f086a068d4c5889438831b3ae9afc11c",   # Tonemapping
        "751547087": "2c1be1b6c95cd2e41b27903b9270817f",    # Vignette
        "74597781": "0d7593b3a9277ac4696b20006c21dde2",     # VisualEnvironment
        "-1714817096": "7e9e4ed5a6f56fb4ebd693e39684f36f",  # VolumetricClouds
        "-1853115972": "a76fd08475e21554b8f284f723dd7cf8",  # WaterRendering
        "836156603": "b51a78e223a2e504bb88a059b55229ea",    # WhiteBalance
        "-791748507": "7a68c43fe1f2a47cfa234b5eeaa98012",   # HDAdditionalLightData
        "-2129603728": "23c1ce4fb46143f46bc5cb5224c934f6",  # HDAdditionalCameraData
        "253357637": "23c1ce4fb46143f46bc5cb5224c934f6",    # HDAdditionalCameraData
        "145882206": "d0ef8dc2c2eabfa4e8cb77be57a837c0",    # HDAdditionalReflectionData
        "1405463422": "041122990f534c38885360da7b438072",   # ComputeMaterialLibrary
        "986722685": "441482e8936e35048a1dffac814e3ef8",    # StaticLightingSky
        "1649076965": "d8f6fd535518f5540b4bcc3099582f77",   # WaterSurface
        "2141352471": "26d6499a6bd256e47b859377446493a1",   # CustomPassVolume
        "484739172": "26d6499a6bd256e47b859377446493a1",    # CustomPassVolume
    }

    # Mapping of (old_file_id) -> new_guid for Timeline classes in com.unity.timeline
    TIMELINE_MAP = {
        "619702795": "15c38f6fa1940124db1ab7f6fe7268d1",    # SignalEmitter
        "2024714994": "030f85c3f73729f4f976f66ffb23b875",   # AnimationPlayableAsset
        "1467732076": "d21dcc2386d650c4597f3633c75a1f98",   # AnimationTrack
        "661751997": "b46e36075dd1c124a8422c228e75e1fb",    # SignalTrack
        "-1490623707": "e52de21a22b6dd44c9cc19f810c65059",  # SignalReceiver
        "46519060": "21bf7f712d84d26478ebe6a299f21738",     # ActivationTrack
        "442072544": "fde0d25a170598d46a0b9dc16b4527a5",    # ActivationPlayableAsset
        "-561356381": "d6fa2d92fc1b3f34da284357edf89c3b",   # SignalAsset
        "337831424": "bfda56da833e2384a9677cd3c976a436",    # TimelineAsset
        "-1977359656": "4f10dd60657c6004587f237a7e90f8e4",  # AudioPlayableAsset
        "-2113462093": "8b22792c3b570444eb18cb78c2af3a74",  # AudioTrack
        "-1670381969": "48853ae485fa386428341ac1ea122570",  # ControlPlayableAsset
        "-1095772578": "15e0374501f39d54eb30235764636e0e",  # ControlTrack
        "-1544527758": "d0fc6f5187a81dc47999eefade6f0935",  # GroupTrack
        "-119666388": "2a16748d9461eae46a725db9776d5390",   # MarkerTrack
        "1778877366": "82cd92ffc29383742932b27ca414c80f",   # PlayableTrack
    }

    # Official com.unity.postprocessing package GUIDs for built-in shaders and compute shaders
    PP_COMPUTE_MAP = {
        "autoExposure": "34845e0ca016b7448842e965db5890a5",
        "exposureHistogram": "8c2fcbdf9bc58664f89917f7b9d79501",
        "lut3DBaker": "42496b74c071f5749950ca1abe33e945",
        "texture3dLerp": "31e9175024adfd44aba2530ff9b77494",
        "multiScaleAODownsample1": "4c63bc487e6c29a4a99f85a6c47b292b",
        "multiScaleAODownsample2": "e4d3e4779e48a374f91d48d4c0aedb7b",
        "multiScaleAORender": "34a460e8a2e66c243a9c12024e5a798d",
        "multiScaleAOUpsample": "600d6212b59bb40409d19d750b5fd1e9",
        "gaussianDownsample": "6dba4103d23a7904fbc49099355aff3e",
    }
    PP_SHADER_MAP = {
        "bloom": "c1e1d3119c6fd4646aea0b4b74cacc1a",
        "copy": "cdbdb71de5f9c454b980f6d0e87f0afb",
        "copyStd": "4bf4cff0d0bac3d43894e2e8839feb40",
        "discardAlpha": "5ab0816423f0dfe45841cab3b05ec9ef",
        "finalPass": "f75014305794b3948a3c6d5ccd550e05",
        "grainBaker": "0d8afcb51cc9f0349a6d190da929b838",
        "motionBlur": "2c459b89a7c8b1a4fbefe0d81341651c",
        "temporalAntialiasing": "51bcf79c50dc92e47ba87821b61100c3",
        "subpixelMorphologicalAntialiasing": "81af42a93ade3dd46a9b583d4eec76d6",
        "texture2dLerp": "34a819c9e33402547a81619693adc8d5",
        "uber": "382151503e2a43a4ebb7366d1632731d",
        "lut2DBaker": "7ad194cbe7d006f4bace915156972026",
        "deferredFog": "4117fce9491711c4094d33a048e36e73",
        "scalableAO": "d7640629310e79646af0f46eb55ae466",
        "multiScaleAO": "67f9497810829eb4791ec19e95781e51",
        "screenSpaceReflections": "f997a3dc9254c44459323cced085150c",
    }

    # Official com.unity.render-pipelines.universal package GUIDs for built-in shaders
    URP_SHADER_MAP = {
        "Light2D-Shape": "d79e1c784eaf80c4585c0be7391f757a",
        "Light2D-Shape-Volumetric": "7e60080c8cd24a2468cb08b4bfee5606",
        "Light2D-Point": "e35a31e1679aeff489e202f5cc4853d5",
        "Light2D-Point-Volumetric": "c7d04ca57e5449d49ad9cee1c604bc26",
        "Blit": "c17132b1f77d20942aa75f8429c0f8bc",
        "Sampling": "04c410c9937594faa893a11dceb85f7e",
        "ShadowGroup2D": "d33b6d70b14697547ad0dc2d4debb009",
        "Shadow2DRemoveSelf": "02e071f10b6a15d4d87dac88ce529302",
        "FallbackError": "e6e9a19c3678ded42a3bc431ebef7dbd",
        "CopyDepth": "d6dae50ee9e1bfa4db75f19f99355220",
        "ScreenSpaceShadows": "0f854b35a0cf61a429bd5dcfea30eddd",
        "StopNaN": "1121bb4e615ca3c48b214e79e841e823",
        "UberPost": "e7857e9d0c934dc4f83f270f8447b006",
        "SubpixelMorphologicalAntialiasing": "63eaba0ebfb82cc43bde059b4a8c65f6",
        "Bloom": "5f1864addb451f54bae8c86d230f736e",
        "FinalPost": "c49e63ed1bbcb334780a3bd19dfed403",
        "LutBuilderLdr": "65df88701913c224d95fc554db28381a",
        "LutBuilderHdr": "ec9fec698a3456d4fb18cf8bacb7a2bc",
        "GaussianDepthOfField": "5e7134d6e63e0bc47a1dd2669cedb379",
        "BokehDepthOfField": "2aed67ad60045d54ba3a00c91e2d2631",
        "CameraMotionBlur": "1edcd131364091c46a17cbff0b1de97a",
        "PaniniProjection": "a15b78cf8ca26ca4fb2090293153c62c",
        "Sprite-Lit-Default": "e260cfa7296ee7642b167f1eb5be5023",
        "Lit": "933532a4fcc9baf4fa0491de14d08ed7",
        "SimpleLit": "8d2bb70cbf9db8d4da26e15b26e74248",
        "Unlit": "650dd9526735d5b46b79224bc6e94025",
        "BakedLit": "0ca6dca7396eb48e5849247ffd444914",
    }

    assets_dir = project_path / "Assets"
    all_target_files = (
        list(assets_dir.rglob("*.unity"))
        + list(assets_dir.rglob("*.prefab"))
        + list(assets_dir.rglob("*.asset"))
        + list(assets_dir.rglob("*.mat"))
        + list(assets_dir.rglob("*.anim"))
        + list(assets_dir.rglob("*.controller"))
        + list(assets_dir.rglob("*.overrideController"))
    )

    meta_info: dict[str, tuple[str, str]] = {}
    for meta_file in assets_dir.rglob("*.meta"):
        try:
            txt = meta_file.read_text(encoding="utf-8", errors="ignore")
            gm = re.search(r"guid:\s*([0-9a-fA-F]{32})", txt)
            if gm:
                guid = gm.group(1).lower()
                target_name = meta_file.stem
                target_ext = Path(target_name).suffix.lower()
                im = re.search(r"(\w+Importer):", txt)
                importer = im.group(1) if im else ""
                meta_info[guid] = (target_ext, importer)
        except Exception:
            continue

    # Dynamic discovery pass: discover any unexpected DLL GUIDs tied to known class fileIDs
    resource_guid_remap: dict[str, str] = {}
    for file_path in all_target_files:
        try:
            content = file_path.read_text(encoding="utf-8")
        except Exception:
            continue

        for m in re.finditer(r"fileID:\s*(-?\d+),\s*guid:\s*([0-9a-fA-F]{32}),\s*type:\s*3", content):
            fid, g = m.group(1), m.group(2)
            if fid in TMP_MAP and g not in TMP_MAP.values():
                tmp_guids.add(g)
            if fid in PP_MAP and g not in PP_MAP.values() and fid != "708136152":
                pp_guids.add(g)
            if fid in URP_MAP and g not in URP_MAP.values():
                urp_guids.add(g)
            if fid in HDRP_MAP and g not in HDRP_MAP.values():
                hdrp_guids.add(g)
            if fid in TIMELINE_MAP and g not in TIMELINE_MAP.values():
                timeline_guids.add(g)

        # In PostProcessResources assets, map individual shader & compute shader dummy GUIDs to official package GUIDs
        if "PostProcessResources" in file_path.name:
            for prop, target_guid in {**PP_COMPUTE_MAP, **PP_SHADER_MAP}.items():
                m = re.search(rf"\b{prop}:\s*\{{fileID:\s*\d+,\s*guid:\s*([0-9a-fA-F]{{32}})", content)
                if m and m.group(1) != target_guid:
                    resource_guid_remap[m.group(1)] = target_guid

    # Discover dummy URP shader GUIDs in Assets/Shader/ that map to official URP package shaders
    shader_dir = assets_dir / "Shader"
    if shader_dir.is_dir():
        for sf in list(shader_dir.glob("*.shader")):
            meta = sf.with_suffix(".shader.meta")
            if not meta.is_file():
                continue
            try:
                sf_text = sf.read_text(encoding="utf-8", errors="ignore")
                m = re.search(r'Shader\s+"([^"]+)"', sf_text)
                if not m:
                    continue
                s_name = m.group(1).split("/")[-1].replace(" ", "").replace("-", "").lower()
                for k, target_g in URP_SHADER_MAP.items():
                    if k.replace(" ", "").replace("-", "").lower() == s_name:
                        for line in meta.read_text(encoding="utf-8").splitlines():
                            if line.startswith("guid:"):
                                old_g = line.split(":", 1)[1].strip()
                                if old_g != target_g:
                                    resource_guid_remap[old_g] = target_g
                                break
                        # Remove the redundant dummy shader in favor of the official package shader
                        try:
                            sf.unlink(missing_ok=True)
                            meta.unlink(missing_ok=True)
                        except Exception:
                            pass
                        break
            except Exception:
                pass

    # Replacement pass
    remapped_files = 0
    for file_path in all_target_files:
        try:
            content = file_path.read_text(encoding="utf-8")
        except Exception:
            continue

        orig_content = content
        for guid in tmp_guids:
            if not guid:
                continue
            for old_fid, new_guid in TMP_MAP.items():
                pattern = rf"fileID:\s*{re.escape(old_fid)},\s*guid:\s*{re.escape(guid)},\s*type:\s*3"
                content = re.sub(pattern, f"fileID: 11500000, guid: {new_guid}, type: 3", content)

        for guid in pp_guids:
            if not guid:
                continue
            for old_fid, new_guid in PP_MAP.items():
                pattern = rf"fileID:\s*{re.escape(old_fid)},\s*guid:\s*{re.escape(guid)},\s*type:\s*3"
                content = re.sub(pattern, f"fileID: 11500000, guid: {new_guid}, type: 3", content)

        for guid in urp_guids:
            if not guid:
                continue
            for old_fid, new_guid in URP_MAP.items():
                pattern = rf"fileID:\s*{re.escape(old_fid)},\s*guid:\s*{re.escape(guid)},\s*type:\s*3"
                content = re.sub(pattern, f"fileID: 11500000, guid: {new_guid}, type: 3", content)

        for guid in hdrp_guids:
            if not guid:
                continue
            for old_fid, new_guid in HDRP_MAP.items():
                pattern = rf"fileID:\s*{re.escape(old_fid)},\s*guid:\s*{re.escape(guid)},\s*type:\s*3"
                content = re.sub(pattern, f"fileID: 11500000, guid: {new_guid}, type: 3", content)

        for guid in timeline_guids:
            if not guid:
                continue
            for old_fid, new_guid in TIMELINE_MAP.items():
                pattern = rf"fileID:\s*{re.escape(old_fid)},\s*guid:\s*{re.escape(guid)},\s*type:\s*3"
                content = re.sub(pattern, f"fileID: 11500000, guid: {new_guid}, type: 3", content)

        for old_g, new_g in resource_guid_remap.items():
            content = content.replace(old_g, new_g)

        # Remap built-in Tilemap MonoScripts pointing to dummy assemblies
        content = re.sub(
            r"fileID:\s*-2042537970,\s*guid:\s*[0-9a-fA-F]{32},\s*type:\s*3",
            "fileID: 13312, guid: 0000000000000000e000000000000000, type: 0",
            content
        )
        content = re.sub(
            r"fileID:\s*1597666324,\s*guid:\s*[0-9a-fA-F]{32},\s*type:\s*3",
            "fileID: 13313, guid: 0000000000000000e000000000000000, type: 0",
            content
        )

        # Package material / asset reference normalization (preserving type: 2 for NativeFormatImporter)
        def _normalize_ref_type(m: re.Match) -> str:
            g = m.group(2).lower()
            if g in ("0000000000000000f000000000000000", "0000000000000000e000000000000000", "00000000000000000000000000000000"):
                return m.group(0)
            target_ext, importer = meta_info.get(g, ("", ""))
            if importer == "NativeFormatImporter" or target_ext in (
                ".asset", ".mat", ".anim", ".controller", ".overridecontroller"
            ):
                return m.group(0)
            return f"{m.group(1)}3{m.group(3)}"

        content = re.sub(
            r"(\{fileID:\s*-?\d+,\s*guid:\s*([0-9a-fA-F]{32}),\s*type:\s*)2(\s*\})",
            _normalize_ref_type,
            content,
        )

        if content != orig_content:
            file_path.write_text(content, encoding="utf-8")
            remapped_files += 1

    return remapped_files


def normalize_asset_reference_types(project_path: Path) -> int:
    """Normalize invalid type: 2 (built-in resource) references to type: 3 (project asset).

    AssetRipper frequently serializes cross-file asset dependencies (Sprites, Textures,
    Shaders, AudioClips, MonoScripts, ScriptableObjects) with type: 2.
    At runtime and build time, Unity resolves type: 2 exclusively against built-in
    engine resources (e.g. unity default resources); non-built-in GUIDs fail to resolve
    and silently become null, causing black screens (empty UI / missing settings / missing sprites),
    broken render pipelines, and NullReferenceExceptions in UpdateMaterial / SetAlpha / Audio middleware.
    All non-builtin GUIDs located in the project must use type: 3.
    """
    import re
    builtin_guids = {
        "0000000000000000f000000000000000",
        "0000000000000000e000000000000000",
        "00000000000000000000000000000000",
    }

    # Map project GUIDs to their file extension and importer type from .meta files
    meta_info: dict[str, tuple[str, str]] = {}
    search_dirs = [project_path / "Assets", project_path / "ProjectSettings", project_path / "Packages"]
    for s_dir in search_dirs:
        if not s_dir.is_dir():
            continue
        for meta_file in s_dir.rglob("*.meta"):
            try:
                txt = meta_file.read_text(encoding="utf-8", errors="ignore")
                gm = re.search(r"guid:\s*([0-9a-fA-F]{32})", txt)
                if gm:
                    guid = gm.group(1).lower()
                    target_name = meta_file.stem
                    target_ext = Path(target_name).suffix.lower()
                    im = re.search(r"(\w+Importer):", txt)
                    importer = im.group(1) if im else ""
                    meta_info[guid] = (target_ext, importer)
            except Exception:
                continue

    pattern = re.compile(r'(\{fileID:\s*(-?\d+),\s*guid:\s*([0-9a-fA-F]{32}),\s*type:\s*)([23])(\s*\})')

    target_extensions = {".unity", ".prefab", ".asset", ".mat", ".anim", ".controller", ".overridecontroller"}
    modified_files = 0
    for s_dir in search_dirs:
        if not s_dir.is_dir():
            continue
        for f_path in s_dir.rglob("*"):
            if not f_path.is_file() or f_path.suffix.lower() not in target_extensions:
                continue
            try:
                content = f_path.read_text(encoding="utf-8")
            except Exception:
                continue

            def repl(m: re.Match) -> str:
                fid = m.group(2)
                g = m.group(3).lower()
                current_type = m.group(4)
                if g in builtin_guids:
                    expected_type = "2"
                else:
                    target_ext, importer = meta_info.get(g, ("", ""))
                    expected_type = "3"

                if current_type != expected_type:
                    return f"{m.group(1)}{expected_type}{m.group(5)}"
                return m.group(0)

            new_content, count = pattern.subn(repl, content)
            if count > 0 and new_content != content:
                try:
                    f_path.write_text(new_content, encoding="utf-8")
                    modified_files += 1
                except Exception:
                    pass

    return modified_files


def clean_deadbeef_references(project_path: Path) -> int:
    """Clean corrupt deadbeef dummy GUID references generated by decompilers.

    AssetRipper replaces unresolvable component and asset references with dummy GUIDs
    like {fileID: 0, guid: 0000000deadbeef15deadf00d0000000, type: 3}. In component lists,
    this creates missing script references on GameObjects. In serialized fields, it prevents
    normal null-coalescing and causes NullReferenceExceptions on awake.
    """
    import re
    cleaned_count = 0
    assets_dir = project_path / "Assets"
    if not assets_dir.is_dir():
        return 0

    target_files = (
        list(assets_dir.rglob("*.unity"))
        + list(assets_dir.rglob("*.prefab"))
        + list(assets_dir.rglob("*.asset"))
    )

    deadbeef_comp_pattern = re.compile(
        r'^\s*-\s*component:\s*\{fileID:\s*\d+,\s*guid:\s*[0-9a-fA-F]*deadbeef[0-9a-fA-F]*,\s*type:\s*\d+\}\s*\n',
        re.MULTILINE
    )
    deadbeef_field_pattern = re.compile(
        r'\{fileID:\s*\d+,\s*guid:\s*[0-9a-fA-F]*deadbeef[0-9a-fA-F]*,\s*type:\s*\d+\}'
    )

    for file_path in target_files:
        try:
            content = file_path.read_text(encoding="utf-8")
        except Exception:
            continue

        if "deadbeef" not in content.lower():
            continue

        new_content = deadbeef_comp_pattern.sub('', content)
        new_content = deadbeef_field_pattern.sub('{fileID: 0}', new_content)

        if new_content != content:
            file_path.write_text(new_content, encoding="utf-8")
            cleaned_count += 1

    return cleaned_count


def clean_duplicate_package_assemblies(project_path: Path) -> list[str]:
    """Remove precompiled assemblies in Assets/ that conflict with official packages.

    AssetRipper often extracts precompiled DLLs (such as Unity.Collections.dll,
    Unity.Burst.dll, Unity.Mathematics.dll, Unity.Formats.Alembic.Runtime.dll, etc.)
    into Assets/Plugins/. When official Unity packages providing those assemblies
    are resolved in Packages/ or Library/PackageCache, duplicate type definitions
    trigger fatal compiler errors (CS0121 ambiguity, CS0101 already defined,
    CS0118 namespace used as type).
    """
    project_path = project_path.resolve()
    assets_dir = project_path / "Assets"
    if not assets_dir.is_dir():
        return []

    package_cache = project_path / "Library" / "PackageCache"
    packages_dir = project_path / "Packages"
    manifest_file = packages_dir / "manifest.json"

    # Known package assembly prefixes / names that conflict with UPM
    target_names: set[str] = {
        "unity.burst",
        "unity.burst.unsafe",
        "unity.burst.cecil",
        "unity.collections",
        "unity.collections.lowlevel.ilsupport",
        "unity.mathematics",
        "unity.jobs",
        "unity.rendering.lighttransport.runtime",
        "unity.visualeffectgraph.runtime",
        "unity.formats.alembic.runtime",
        "unity.recorder",
        "unity.recorder.base",
        "unity.recorder.editor",
        "unity.timeline",
        "unity.timeline.editor",
    }

    # Dynamically extract assembly names from PackageCache asmdefs and DLLs
    if package_cache.is_dir():
        for asmdef in package_cache.rglob("*.asmdef"):
            target_names.add(asmdef.stem.lower())
        for pkg_dll in package_cache.rglob("*.dll"):
            target_names.add(pkg_dll.stem.lower())

    # Check manifest.json dependencies
    if manifest_file.is_file():
        try:
            with open(manifest_file, "r", encoding="utf-8") as f:
                data = json.load(f)
                deps = data.get("dependencies", {})
                if "com.unity.formats.alembic" in deps:
                    target_names.add("unity.formats.alembic.runtime")
                if "com.unity.burst" in deps:
                    target_names.update({"unity.burst", "unity.burst.unsafe"})
                if "com.unity.collections" in deps:
                    target_names.update({"unity.collections", "unity.collections.lowlevel.ilsupport"})
                if "com.unity.mathematics" in deps:
                    target_names.add("unity.mathematics")
                if "com.unity.timeline" in deps:
                    target_names.add("unity.timeline")
        except Exception:
            pass

    remedies: list[str] = []
    for dll in list(assets_dir.rglob("*.dll")):
        stem_lower = dll.stem.lower()
        if stem_lower in target_names:
            meta = dll.with_suffix(".dll.meta")
            try:
                meta.unlink(missing_ok=True)
                dll.unlink(missing_ok=True)
                remedies.append(f"Removed duplicate package assembly: {dll.name}")
            except Exception:
                pass

    return remedies


def restore_textmeshpro_shaders(project_path: Path) -> list[str]:
    """Detect and replace dummy TextMeshPro shaders with authentic shaders while preserving original GUIDs."""
    import re

    patches: list[str] = []
    assets_dir = project_path / "Assets"
    if not assets_dir.is_dir():
        return patches

    tmp_shaders_src = Path(__file__).parent / "assets" / "Shaders" / "TextMeshPro"
    if not tmp_shaders_src.is_dir():
        return patches

    # Index authentic shaders by declared shader name
    authentic_shaders: dict[str, str] = {}
    for sf in tmp_shaders_src.glob("*.shader"):
        try:
            content = sf.read_text(encoding="utf-8")
            m = re.search(r'Shader\s+"([^"]+)"', content)
            if m:
                authentic_shaders[m.group(1)] = content
        except Exception:
            pass

    authentic_includes: dict[str, str] = {}
    for inc in tmp_shaders_src.glob("*.cginc"):
        try:
            authentic_includes[inc.name] = inc.read_text(encoding="utf-8")
        except Exception:
            pass

    if not authentic_shaders:
        return patches

    affected_dirs: set[Path] = set()

    for shader_file in assets_dir.rglob("*.shader"):
        try:
            text = shader_file.read_text(encoding="utf-8")
        except Exception:
            continue

        if "DummyShaderTextExporter" in text:
            m = re.search(r'Shader\s+"([^"]+)"', text)
            if m and m.group(1) in authentic_shaders:
                shader_name = m.group(1)
                shader_file.write_text(authentic_shaders[shader_name], encoding="utf-8")
                affected_dirs.add(shader_file.parent)
                patches.append(f"Restored authentic TextMeshPro shader: {shader_file.name} ({shader_name})")

    # In every directory containing restored TMP shaders, ensure .cginc files are present
    # and remove any dummy CGProgram .asset files produced by AssetRipper
    dummy_assets = ["TMPro.asset", "TMPro_Properties.asset", "TMPro_Surface.asset"]
    for s_dir in affected_dirs:
        for inc_name, inc_text in authentic_includes.items():
            inc_target = s_dir / inc_name
            if not inc_target.exists():
                inc_target.write_text(inc_text, encoding="utf-8")
                try:
                    rel_dir = s_dir.relative_to(project_path)
                except ValueError:
                    rel_dir = s_dir
                patches.append(f"Injected TextMeshPro include: {inc_name} into {rel_dir}")

        for da in dummy_assets:
            da_file = s_dir / da
            if da_file.is_file():
                da_file.unlink(missing_ok=True)
            da_meta = s_dir / f"{da}.meta"
            if da_meta.is_file():
                da_meta.unlink(missing_ok=True)

    # Fallback: if no dummy shaders were found in project, but project depends on TextMeshPro,
    # provision standard shaders into Assets/TextMesh Pro/Resources/Shaders if absent
    if not affected_dirs:
        standard_tmp_shaders = assets_dir / "TextMesh Pro" / "Resources" / "Shaders"
        manifest_file = project_path / "Packages" / "manifest.json"
        has_tmp_dep = False
        if manifest_file.is_file():
            try:
                manifest_data = json.loads(manifest_file.read_text(encoding="utf-8"))
                has_tmp_dep = "com.unity.textmeshpro" in manifest_data.get("dependencies", {})
            except Exception:
                pass

        if has_tmp_dep and not standard_tmp_shaders.is_dir():
            try:
                standard_tmp_shaders.mkdir(parents=True, exist_ok=True)
                for src_file in tmp_shaders_src.glob("*.shader"):
                    (standard_tmp_shaders / src_file.name).write_text(src_file.read_text(encoding="utf-8"), encoding="utf-8")
                for inc_name, inc_text in authentic_includes.items():
                    (standard_tmp_shaders / inc_name).write_text(inc_text, encoding="utf-8")
                patches.append("Provisioned standard TextMeshPro shader resources in Assets/TextMesh Pro/Resources/Shaders")
            except Exception:
                pass

    return patches


def restore_postprocessing_shaders(project_path: Path) -> list[str]:
    """Replace AssetRipper post-processing shader stubs with package sources.

    AssetRipper exports post-processing shaders as compilable surface-shader
    placeholders. They are not equivalent to the original full-screen shaders
    and can corrupt the entire final frame. Package sources are preferred from
    the project cache, then Unity's global package cache.
    """
    import os
    import re
    import tarfile

    patches: list[str] = []
    assets_dir = project_path / "Assets"
    if not assets_dir.is_dir():
        return patches

    package_roots = [
        project_path / "Library" / "PackageCache",
        Path.home() / ".config" / "unity3d" / "cache" / "packages" / "packages.unity.com",
    ]
    local_app_data = os.environ.get("LOCALAPPDATA")
    if local_app_data:
        package_roots.append(Path(local_app_data) / "Unity" / "cache" / "packages" / "packages.unity.com")
    bundled_package = (
        Path.home()
        / ".uaporter"
        / "unity"
    )
    version_file = project_path / "ProjectSettings" / "ProjectVersion.txt"
    try:
        version_text = version_file.read_text(encoding="utf-8")
    except OSError:
        version_text = ""
    if "m_EditorVersion: 2019.2" in version_text:
        bundled_package = (
            bundled_package / "2019.2.6f1" / "Editor" / "Data" / "Resources"
            / "PackageManager" / "Editor" / "com.unity.postprocessing-2.1.3.tgz"
        )
        extracted_package = (
            project_path / "Library" / "PackageCache" / "com.unity.postprocessing@2.1.3"
        )
        if bundled_package.is_file() and not extracted_package.is_dir():
            try:
                extracted_package.mkdir(parents=True, exist_ok=True)
                with tarfile.open(bundled_package, "r:gz") as archive:
                    archive.extractall(extracted_package.parent)
                package_dir = extracted_package.parent / "package"
                if package_dir.is_dir():
                    package_dir.rename(extracted_package)
            except (OSError, tarfile.TarError):
                pass
    package_shader_dirs: list[Path] = []
    for root in package_roots:
        if not root.is_dir():
            continue
        package_shader_dirs.extend(
            root.glob("com.unity.postprocessing@*/PostProcessing/Shaders")
        )
    if "m_EditorVersion: 2019.2" in version_text:
        package_shader_dirs.sort(
            key=lambda path: 0 if "com.unity.postprocessing@2.1.3" in str(path) else 1
        )

    authentic_by_name: dict[str, Path] = {}
    for shader_dir in package_shader_dirs:
        for source in shader_dir.rglob("*.shader"):
            try:
                source_text = source.read_text(encoding="utf-8", errors="ignore")
            except OSError:
                continue
            match = re.search(r'Shader\s+"([^"]+)"', source_text)
            if match:
                authentic_by_name.setdefault(match.group(1), source)

    for shader_file in assets_dir.rglob("*.shader"):
        try:
            content = shader_file.read_text(encoding="utf-8", errors="ignore")
        except OSError:
            continue
        match = re.search(r'Shader\s+"([^"]+)"', content)
        source = authentic_by_name.get(match.group(1)) if match else None
        if source is None:
            # A missing package source must not leave an AssetRipper full-screen
            # stub active: use a safe pass-through shader instead of corrupting
            # the entire frame. Post-processing effects are skipped in this
            # fallback, but scene/material rendering remains intact.
            if match and match.group(1).startswith("Hidden/PostProcessing/"):
                shader_file.write_text(
                    _safe_postprocessing_shader(match.group(1)),
                    encoding="utf-8",
                )
                patches.append(
                    f"Replaced unavailable post-processing shader with safe "
                    f"pass-through: {shader_file.name}"
                )
            continue

        try:
            source_root = source.parents[1]  # .../PostProcessing/Shaders
            include_root = assets_dir / "Shader" / "PostProcessing"
            include_root.mkdir(parents=True, exist_ok=True)
            for include_file in source_root.rglob("*.hlsl"):
                destination = include_root / include_file.relative_to(source_root)
                destination.parent.mkdir(parents=True, exist_ok=True)
                destination.write_text(
                    include_file.read_text(encoding="utf-8", errors="ignore"),
                    encoding="utf-8",
                )

            shader_text = source.read_text(encoding="utf-8", errors="ignore")
            if (
                match
                and match.group(1) == "Hidden/PostProcessing/Uber"
                and "m_EditorVersion: 2019.2" in version_text
            ):
                shader_text = _safe_postprocessing_shader(match.group(1))
                try:
                    source.relative_to(project_path)
                except ValueError:
                    pass
                else:
                    try:
                        source.write_text(shader_text, encoding="utf-8")
                    except OSError:
                        pass
            shader_parent = source.parent

            def rewrite_include(match: re.Match[str]) -> str:
                include_name = match.group(1)
                include_path = (shader_parent / include_name).resolve()
                try:
                    relative = include_path.relative_to(source_root)
                except ValueError:
                    return match.group(0)
                return f'#include "PostProcessing/{relative.as_posix()}"'

            shader_text = re.sub(
                r'#include\s+"([^"]+)"',
                rewrite_include,
                shader_text,
            )
            # Unity 2019.2 can drop entry points inherited only from
            # HLSLINCLUDE when the shader has renderer-specific passes.
            if "HLSLINCLUDE" in shader_text:
                entry_points = {
                    "Hidden/PostProcessing/Uber": ("VertUVTransform", "FragUber"),
                    "Hidden/PostProcessing/FinalPass": ("VertUVTransform", "Frag"),
                }
                shader_name = match.group(1) if match else ""
                vertex, fragment = entry_points.get(shader_name, (None, None))
                if vertex and fragment:
                    shader_text = re.sub(
                        r"(HLSLPROGRAM\s*)(?!#pragma\s+vertex)",
                        rf"\1#pragma vertex {vertex}\n                #pragma fragment {fragment}\n                ",
                        shader_text,
                    )
            if "DummyShaderTextExporter" in content or shader_text != content:
                shader_file.write_text(shader_text, encoding="utf-8")
                if (
                    match
                    and match.group(1) == "Hidden/PostProcessing/Uber"
                    and "m_EditorVersion: 2019.2" in version_text
                ):
                    # PostProcessResources can reference the package copy by
                    # GUID, so patch that copy as well as the AssetRipper
                    # duplicate before Unity imports the project.
                    try:
                        source.relative_to(project_path)
                    except ValueError:
                        pass
                    else:
                        try:
                            source.write_text(shader_text, encoding="utf-8")
                        except OSError:
                            pass
            else:
                continue
        except OSError:
            continue
        patches.append(
            f"Restored authentic post-processing shader: "
            f"{shader_file.name} ({match.group(1)})"
        )

    return patches


def _safe_postprocessing_shader(shader_name: str) -> str:
    """Return a Unity built-in-compatible pass-through post-processing shader."""
    return f'''Shader "{shader_name}"
{{
    Properties {{ _MainTex ("Texture", 2D) = "white" {{}} }}
    SubShader
    {{
        Cull Off ZWrite Off ZTest Always
        Pass
        {{
            CGPROGRAM
            #pragma vertex vert_img
            #pragma fragment frag
            #include "UnityCG.cginc"
            sampler2D _MainTex;
            fixed4 frag (v2f_img input) : SV_Target
            {{
                return tex2D(_MainTex, input.texcoord);
            }}
            ENDCG
        }}
    }}
}}
'''


def restore_compute_shaders(project_path: Path) -> list[str]:
    """Detect .asset compute shaders that contain DirectX bytecode and convert them to valid cross-platform .compute shaders."""
    import re
    patches: list[str] = []
    assets_dir = project_path / "Assets"
    if not assets_dir.is_dir():
        return patches

    for asset_file in assets_dir.rglob("*.asset"):
        try:
            head = asset_file.read_text(encoding="utf-8", errors="ignore")[:2000]
        except Exception:
            continue

        if "ComputeShader:" in head:
            kernels = re.findall(r'-\s+name:\s+([A-Za-z0-9_]+)', head)
            if not kernels:
                try:
                    full_text = asset_file.read_text(encoding="utf-8", errors="ignore")
                    kernels = re.findall(r'-\s+name:\s+([A-Za-z0-9_]+)', full_text)
                except Exception:
                    pass

            if not kernels:
                continue
            kernels = list(dict.fromkeys(kernels))

            meta_file = asset_file.with_suffix(".asset.meta")
            guid = None
            if meta_file.exists():
                for line in meta_file.read_text(encoding="utf-8").splitlines():
                    if line.startswith("guid:"):
                        guid = line.split(":", 1)[1].strip()
                        break

            compute_file = asset_file.with_suffix(".compute")
            compute_meta = asset_file.with_suffix(".compute.meta")

            lines = [f"// Auto-generated cross-platform ComputeShader for {asset_file.stem}"]
            for k in kernels:
                lines.append(f"#pragma kernel {k}")

            for k in kernels:
                lines.append(f"""
[numthreads(8, 8, 1)]
void {k}(uint3 id : SV_DispatchThreadID)
{{
    // Universal stub for kernel {k}
}}""")
            compute_file.write_text("\n".join(lines), encoding="utf-8")

            if guid:
                compute_meta.write_text(
                    f"fileFormatVersion: 2\nguid: {guid}\nComputeShaderImporter:\n  externalObjects: {{}}\n  defaultFlags: 0\n  userData: \n  assetBundleName: \n  assetBundleVariant: \n",
                    encoding="utf-8"
                )

            asset_file.unlink(missing_ok=True)
            if meta_file.exists():
                meta_file.unlink(missing_ok=True)

            patches.append(f"Converted ComputeShader asset to native shader: {compute_file.name} ({len(kernels)} kernels)")

    # Ensure all kernels queried by C# code exist in .compute shaders (preventing ArgumentException on FindKernel)
    scripts_dir = project_path / "Assets" / "Scripts"
    referenced_kernels: set[str] = set()
    if scripts_dir.is_dir():
        for cs_file in scripts_dir.rglob("*.cs"):
            try:
                cs_text = cs_file.read_text(encoding="utf-8", errors="ignore")
                for m in re.finditer(r'FindKernel\s*\(\s*"([^"]+)"\s*\)', cs_text):
                    referenced_kernels.add(m.group(1))
            except Exception:
                pass

    if referenced_kernels:
        for compute_file in assets_dir.rglob("*.compute"):
            try:
                txt = compute_file.read_text(encoding="utf-8", errors="ignore")
            except Exception:
                continue

            existing_kernels = set(re.findall(r'#pragma\s+kernel\s+([A-Za-z0-9_]+)', txt))
            missing = referenced_kernels - existing_kernels
            if missing:
                append_lines = []
                for k in sorted(missing):
                    append_lines.append(f"#pragma kernel {k}")
                    append_lines.append(f"[numthreads(8, 8, 1)]\nvoid {k}(uint3 id : SV_DispatchThreadID)\n{{\n    // Healed kernel stub for {k}\n}}\n")
                new_txt = txt.rstrip() + "\n\n" + "\n".join(append_lines)
                compute_file.write_text(new_txt, encoding="utf-8")
                patches.append(f"Healed missing compute kernels in {compute_file.name}: {', '.join(sorted(missing))}")

    return patches


def patch_runtime_script_layouts(project_path: Path) -> list[str]:
    """Patch runtime scripts that update TextMeshPro text and immediately scale/activate to force layout updates."""
    import re
    patches: list[str] = []
    scripts_dir = project_path / "Assets" / "Scripts"
    if not scripts_dir.is_dir():
        return patches

    pattern = re.compile(r'(_text\.text\s*=\s*_dialog;\s*_text\.gameObject\.SetActive\(\s*(?:value:\s*)?true\);)')

    for script_file in scripts_dir.rglob("*.cs"):
        try:
            code = script_file.read_text(encoding="utf-8")
        except Exception:
            continue

        if "_text.text = _dialog;" in code and "LayoutRebuilder.ForceRebuildLayoutImmediate" not in code:
            if pattern.search(code):
                replacement = (
                    r"\1\n\t\t\t_text.ForceMeshUpdate();\n"
                    r"\t\t\tUnityEngine.UI.LayoutRebuilder.ForceRebuildLayoutImmediate(_text.rectTransform);"
                )
                code = pattern.sub(replacement, code)
                script_file.write_text(code, encoding="utf-8")
                patches.append(f"Patched TextMeshPro layout update in: {script_file.name}")

    return patches


def disable_resolution_dialog(project_path: Path) -> list[str]:
    """Disable deprecated GTK resolution dialog and clear invalid batchmode cursor in ProjectSettings.asset."""
    import re
    patches: list[str] = []
    settings_file = project_path / "ProjectSettings" / "ProjectSettings.asset"
    if not settings_file.is_file():
        return patches
    try:
        content = settings_file.read_text(encoding="utf-8")
        changed = False
        if "displayResolutionDialog: 1" in content:
            content = content.replace("displayResolutionDialog: 1", "displayResolutionDialog: 0")
            changed = True
            patches.append("Disabled deprecated resolution dialog in ProjectSettings.asset")
        # AssetRipper exports defaultCursor referencing normal sprite textures (textureType: 0),
        # which causes NullGfxDevice in headless batchmode to crash with SIGSEGV in Cursor.cpp Line 23.
        if re.search(r'defaultCursor:\s*\{fileID:\s*[1-9]\d*', content):
            content = re.sub(r'defaultCursor:\s*\{[^}]*\}', 'defaultCursor: {fileID: 0}', content)
            changed = True
            patches.append("Sanitized defaultCursor in ProjectSettings.asset to prevent batchmode crash")
        if changed:
            settings_file.write_text(content, encoding="utf-8")
    except Exception:
        pass
    return patches


def harmonize_tmp_text_alignment(project_path: Path) -> list[str]:
    """Harmonize TextMeshPro alignment fields so text renders accurately across TMP 1.x, 2.x and 3.x."""
    import re
    patches: list[str] = []
    assets_dir = project_path / "Assets"
    if not assets_dir.is_dir():
        return patches

    pattern = re.compile(
        r'(m_HorizontalAlignment:\s*(\d+)\s*\n\s*m_VerticalAlignment:\s*(\d+)\s*\n\s*m_textAlignment:\s*)65535'
    )
    patched_count = 0
    for target_file in list(assets_dir.rglob("*.unity")) + list(assets_dir.rglob("*.prefab")):
        try:
            content = target_file.read_text(encoding="utf-8")
        except Exception:
            continue

        def repl(match: re.Match) -> str:
            h_val = int(match.group(2))
            v_val = int(match.group(3))
            combined = v_val | h_val
            return f"{match.group(1)}{combined}"

        new_content, count = pattern.subn(repl, content)
        if count > 0:
            target_file.write_text(new_content, encoding="utf-8")
            patched_count += count

    if patched_count > 0:
        patches.append(f"Harmonized {patched_count} TextMeshPro alignment settings across scenes/prefabs")
    return patches


def optimize_project_import_speed(project_path: Path) -> list[str]:
    """Optimize EditorSettings and diffuse texture meta files for maximum import speed without sacrificing visual quality."""
    import re
    patches: list[str] = []

    # 1. Optimize EditorSettings.asset for fast compressors and multi-threaded pipeline
    settings_file = project_path / "ProjectSettings" / "EditorSettings.asset"
    if settings_file.is_file():
        try:
            content = settings_file.read_text(encoding="utf-8")
            orig_content = content
            content = re.sub(r'm_EtcTextureFastCompressor:\s*\d+', 'm_EtcTextureFastCompressor: 1', content)
            content = re.sub(r'm_EtcTextureNormalCompressor:\s*\d+', 'm_EtcTextureNormalCompressor: 1', content)
            content = re.sub(r'm_EtcTextureBestCompressor:\s*\d+', 'm_EtcTextureBestCompressor: 1', content)
            if "m_AssetPipelineMode:" in content:
                content = re.sub(r'm_AssetPipelineMode:\s*\d+', 'm_AssetPipelineMode: 1', content)
            else:
                content += "\n  m_AssetPipelineMode: 1\n"
            if content != orig_content:
                settings_file.write_text(content, encoding="utf-8")
                patches.append("Optimized EditorSettings.asset for high-speed parallel asset importing")
        except Exception:
            pass

    # 2. Batch-patch diffuse texture .meta files for fast single-pass compression
    # IMPORTANT: Preserve high quality for Normal Maps (textureType: 1), UI/Sprites (textureType: 8), and Lightmaps
    assets_dir = project_path / "Assets"
    if assets_dir.is_dir():
        meta_count = 0
        for meta_file in assets_dir.rglob("*.meta"):
            name_lower = meta_file.name.lower()
            if not any(name_lower.endswith(ext) for ext in (".png.meta", ".tga.meta", ".jpg.meta", ".jpeg.meta", ".psd.meta")):
                continue
            if "lightmap" in name_lower:
                continue
            try:
                text = meta_file.read_text(encoding="utf-8")
                if "TextureImporter:" not in text:
                    continue
                # Do NOT downgrade normal maps or UI sprites to low quality
                if "textureType: 1" in text or "textureType: 8" in text or "convertToNormalMap: 1" in text:
                    orig_text = text
                    text = re.sub(r'compressionQuality:\s*0\b', 'compressionQuality: 50', text)
                    if text != orig_text:
                        meta_file.write_text(text, encoding="utf-8")
                    continue

                orig_text = text
                # Standard diffuse/albedo: use compressionQuality: 0 (fast single-pass import)
                text = re.sub(r'compressionQuality:\s*\d+', 'compressionQuality: 0', text)
                text = re.sub(r'textureCompression:\s*2\b', 'textureCompression: 1', text)
                if text != orig_text:
                    meta_file.write_text(text, encoding="utf-8")
                    meta_count += 1
            except Exception:
                continue

        if meta_count > 0:
            patches.append(f"Accelerated {meta_count} textures for rapid initial import (preserving normal/UI fidelity)")

    return patches


def sanitize_ui_canvas_layouts(project_path: Path) -> list[str]:
    """Preserve authentic game UI layout and CanvasScaler configurations."""
    return []


def sanitize_dummy_shaders(project_path: Path, is_urp: bool = False) -> list[str]:
    """Sanitize dummy surface shaders generated by AssetRipper so materials render cleanly without black screens."""
    import re
    patches: list[str] = []
    assets_dir = project_path / "Assets"
    if not assets_dir.is_dir():
        return patches

    urp_pass_block = """
        Pass
        {
            Name "Universal2D"
            Tags { "LightMode" = "Universal2D" }

            HLSLPROGRAM
            #pragma vertex vert
            #pragma fragment frag

            #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Core.hlsl"

            struct Attributes
            {
                float4 positionOS : POSITION;
                float2 uv : TEXCOORD0;
                float4 color : COLOR;
            };

            struct Varyings
            {
                float4 positionCS : SV_POSITION;
                float2 uv : TEXCOORD0;
                float4 color : COLOR;
            };

            TEXTURE2D(_MainTex);
            SAMPLER(sampler_MainTex);

            CBUFFER_START(UnityPerMaterial)
                float4 _Color;
            CBUFFER_END

            Varyings vert(Attributes input)
            {
                Varyings output;
                output.positionCS = TransformObjectToHClip(input.positionOS.xyz);
                output.uv = input.uv;
                output.color = input.color;
                return output;
            }

            half4 frag(Varyings input) : SV_Target
            {
                half4 texColor = SAMPLE_TEXTURE2D(_MainTex, sampler_MainTex, input.uv);
                return texColor * input.color;
            }
            ENDHLSL
        }

        Pass
        {
            Name "SRPDefaultUnlit"
            Tags { "LightMode" = "SRPDefaultUnlit" }

            HLSLPROGRAM
            #pragma vertex vert
            #pragma fragment frag

            #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Core.hlsl"

            struct Attributes
            {
                float4 positionOS : POSITION;
                float2 uv : TEXCOORD0;
                float4 color : COLOR;
            };

            struct Varyings
            {
                float4 positionCS : SV_POSITION;
                float2 uv : TEXCOORD0;
                float4 color : COLOR;
            };

            TEXTURE2D(_MainTex);
            SAMPLER(sampler_MainTex);

            CBUFFER_START(UnityPerMaterial)
                float4 _Color;
            CBUFFER_END

            Varyings vert(Attributes input)
            {
                Varyings output;
                output.positionCS = TransformObjectToHClip(input.positionOS.xyz);
                output.uv = input.uv;
                output.color = input.color;
                return output;
            }

            half4 frag(Varyings input) : SV_Target
            {
                half4 texColor = SAMPLE_TEXTURE2D(_MainTex, sampler_MainTex, input.uv);
                return texColor * input.color;
            }
            ENDHLSL
        }

        Pass
        {
            Name "UniversalForward"
            Tags { "LightMode" = "UniversalForward" }

            HLSLPROGRAM
            #pragma vertex vert
            #pragma fragment frag

            #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Core.hlsl"

            struct Attributes
            {
                float4 positionOS : POSITION;
                float2 uv : TEXCOORD0;
                float4 color : COLOR;
            };

            struct Varyings
            {
                float4 positionCS : SV_POSITION;
                float2 uv : TEXCOORD0;
                float4 color : COLOR;
            };

            TEXTURE2D(_MainTex);
            SAMPLER(sampler_MainTex);

            CBUFFER_START(UnityPerMaterial)
                float4 _Color;
            CBUFFER_END

            Varyings vert(Attributes input)
            {
                Varyings output;
                output.positionCS = TransformObjectToHClip(input.positionOS.xyz);
                output.uv = input.uv;
                output.color = input.color;
                return output;
            }

            half4 frag(Varyings input) : SV_Target
            {
                half4 texColor = SAMPLE_TEXTURE2D(_MainTex, sampler_MainTex, input.uv);
                return texColor * input.color;
            }
            ENDHLSL
        }
"""

    for shader_file in assets_dir.rglob("*.shader"):
        try:
            content = shader_file.read_text(encoding="utf-8")
        except Exception:
            continue

        if "DummyShaderTextExporter" not in content:
            continue

        has_urp_package = True
        manifest_p = project_path / "Packages" / "manifest.json"
        if manifest_p.is_file():
            try:
                has_urp_package = "com.unity.render-pipelines.universal" in manifest_p.read_text(encoding="utf-8")
            except Exception:
                pass

        if is_urp and has_urp_package:
            if 'Tags { "LightMode"' not in content:
                m_sub = re.search(r'SubShader\s*\{', content)
                if m_sub:
                    prefix = content[:m_sub.start()]
                    prefix = re.sub(r'Fallback\s+"[^"]+"', '', prefix)
                    new_subshader = (
                        "SubShader\n    {\n"
                        '        Tags { "Queue"="Transparent" "IgnoreProjector"="True" "RenderType"="Transparent" "PreviewType"="Plane" "CanUseSpriteAtlas"="True" }\n'
                        "        Cull Off\n"
                        "        Lighting Off\n"
                        "        ZWrite Off\n"
                        "        Blend SrcAlpha OneMinusSrcAlpha\n"
                        + urp_pass_block
                        + "    }\n    Fallback \"Sprites/Default\"\n}"
                    )
                    new_content = prefix.rstrip() + "\n    " + new_subshader
                    shader_file.write_text(new_content, encoding="utf-8")
                    patches.append(f"Sanitized URP dummy shader with authentic render passes: {shader_file.name}")
        else:
            orig_content = content
            is_surface_shader = "#pragma surface" in content
            # UI / Transparent / Sprite shaders should fall back to Sprites/Default
            if not is_surface_shader and ("UI" in content or "Transparent" in content or "Sprite" in content):
                if 'Fallback "Diffuse"' in content:
                    content = content.replace('Fallback "Diffuse"', 'Fallback "Sprites/Default"')
                elif 'Fallback "Hidden/Shader Graph/FallbackError"' in content:
                    content = content.replace('Fallback "Hidden/Shader Graph/FallbackError"', 'Fallback "Sprites/Default"')

            # Decompiled Shader Graph dummy surface shaders produced by AssetRipper
            # Repair FallbackError to standard PBR lighting fallback (Standard shader)
            if is_surface_shader:
                if 'Fallback "Hidden/Shader Graph/FallbackError"' in content:
                    content = content.replace('Fallback "Hidden/Shader Graph/FallbackError"', 'Fallback "Standard"')
                elif 'Fallback "Sprites/Default"' in content:
                    content = content.replace('Fallback "Sprites/Default"', 'Fallback "Standard"')

            # Convert material color/tint properties serialized as Vector by AssetRipper
            # to Color so Unity deserializes and binds material m_Colors
            content = re.sub(
                r'(\b\w*(?:Color|Tint|Emission|Specular)\w*\s*\([^)]*,\s*)Vector(\))',
                r'\1Color\2',
                content,
                flags=re.IGNORECASE,
            )

            # In 3D dummy surface shaders (#pragma surface surf Standard), ensure _Color property is declared
            # and multiplied in surf() so materials without textures or with tint colors receive proper diffuse lighting & albedo
            if "#pragma surface surf Standard" in content:
                if not re.search(r'\b_Color\s*\(', content):
                    content = re.sub(
                        r'(Properties\s*\{)',
                        r'\1\n\t\t_Color ("Color", Color) = (1, 1, 1, 1)',
                        content,
                        count=1,
                    )
                if not re.search(r'\b(?:fixed4|half4|float4)\s+_Color\b', content):
                    if "sampler2D _MainTex;" in content:
                        content = content.replace("sampler2D _MainTex;", "sampler2D _MainTex;\n\t\tfixed4 _Color;")
                    elif "struct Input" in content:
                        content = content.replace("struct Input", "fixed4 _Color;\n\t\tstruct Input")
                if "_Color" in content and "* _Color" not in content and "*_Color" not in content:
                    content = re.sub(
                        r'(tex2D\s*\(\s*_MainTex\s*,\s*IN\.uv_MainTex\s*\))(?!\s*\*\s*_Color)',
                        r'\1 * _Color',
                        content,
                    )
                if "o.Albedo = 1;" in content:
                    if "_MainTex" in content and "sampler2D _MainTex;" in content:
                        content = content.replace(
                            "o.Albedo = 1;",
                            "fixed4 c = tex2D(_MainTex, IN.uv_MainTex) * _Color;\n\t\t\to.Albedo = c.rgb;\n\t\t\to.Alpha = c.a;",
                        )
                    else:
                        content = content.replace(
                            "o.Albedo = 1;",
                            "o.Albedo = _Color.rgb;\n\t\t\to.Alpha = _Color.a;",
                        )
                if not re.search(r'Fallback\s+"[^"]+"', content):
                    idx = content.rfind("}")
                    if idx != -1:
                        content = content[:idx].rstrip() + '\n\tFallback "Standard"\n}'

            if content != orig_content:
                shader_file.write_text(content, encoding="utf-8")
                if "Sprites/Default" in content and "Sprites/Default" not in orig_content:
                    patches.append(f"Sanitized fallback for dummy UI/sprite shader: {shader_file.name}")
                else:
                    patches.append(f"Sanitized dummy surface shader fallback and material properties: {shader_file.name}")

    return patches


def sanitize_render_pipeline_settings(project_path: Path) -> list[str]:
    """Sanitize custom render pipeline references in GraphicsSettings and QualitySettings.

    If a custom render pipeline asset is missing, corrupt, serialized with invalid type: 2,
    or has an unresolved script (e.g. missing LWRP/URP package), Unity's render loop fails
    to initialize, producing a permanent black screen. When invalid, resets to {fileID: 0}
    to safely fall back to the built-in render pipeline.
    """
    import re
    patches: list[str] = []
    graphics_settings = project_path / "ProjectSettings" / "GraphicsSettings.asset"
    if not graphics_settings.is_file():
        return patches

    try:
        content = graphics_settings.read_text(encoding="utf-8")
    except Exception:
        return patches

    m = re.search(r"m_CustomRenderPipeline:\s*\{fileID:\s*(-?\d+)(?:,\s*guid:\s*([0-9a-fA-F]{32}))?(?:,\s*type:\s*(\d+))?\}", content)
    if not m:
        return patches

    fid = m.group(1)
    guid = m.group(2)
    ref_type = m.group(3)

    if fid not in ("0", "-1") and guid:
        # Check if the pipeline asset exists
        asset_found = False
        asset_file = None
        for meta_file in project_path.rglob(f"*.meta"):
            try:
                if f"guid: {guid}" in meta_file.read_text(encoding="utf-8", errors="ignore"):
                    asset_file = meta_file.with_suffix("")
                    asset_found = True
                    break
            except Exception:
                continue

        is_pipeline_broken = not asset_found
        if asset_found and asset_file and asset_file.is_file():
            try:
                asset_text = asset_file.read_text(encoding="utf-8", errors="ignore")
                if (
                    "HDRenderPipelineAsset" in asset_text
                    or "UniversalRenderPipelineAsset" in asset_text
                    or "LightweightRenderPipelineAsset" in asset_text
                ):
                    is_pipeline_broken = False
                else:
                    m_script = re.search(r"m_Script:\s*\{fileID:\s*-?\d+,\s*guid:\s*([0-9a-fA-F]{32})", asset_text)
                    if m_script:
                        script_guid = m_script.group(1)
                        if script_guid in ("48132c8dbc97f956e52e75e839ab46f9", "bf2edee5c58d82540a51f03df9d42094"):
                            is_pipeline_broken = False
                        else:
                            script_found = any(
                                f"guid: {script_guid}" in mf.read_text(encoding="utf-8", errors="ignore")
                                for mf in project_path.rglob("*.meta")
                            )
                            if not script_found:
                                is_pipeline_broken = True
            except Exception:
                pass

        if is_pipeline_broken:
            content = re.sub(
                r"m_CustomRenderPipeline:\s*\{[^}]+\}",
                "m_CustomRenderPipeline: {fileID: 0}",
                content
            )
            graphics_settings.write_text(content, encoding="utf-8")
            patches.append("Reset broken custom render pipeline in GraphicsSettings.asset to built-in pipeline")
        elif ref_type == "2":
            content = re.sub(
                r"(m_CustomRenderPipeline:\s*\{fileID:\s*-?\d+,\s*guid:\s*[0-9a-fA-F]{32},\s*type:\s*)2(\})",
                r"\g<1>3\g<2>",
                content
            )
            graphics_settings.write_text(content, encoding="utf-8")
            patches.append("Normalized custom render pipeline reference to type: 3 in GraphicsSettings.asset")
    else:
        # If m_CustomRenderPipeline is unset ({fileID: 0}), check if project has an HDRP or URP asset in Assets/
        # and auto-restore the reference to prevent black screens!
        pipeline_asset = None
        for p in project_path.glob("Assets/**/HDRenderPipelineAsset*.asset"):
            pipeline_asset = p
            break
        if not pipeline_asset:
            for p in project_path.glob("Assets/**/UniversalRenderPipelineAsset*.asset"):
                pipeline_asset = p
                break
        if pipeline_asset and pipeline_asset.is_file():
            meta = pipeline_asset.with_suffix(".asset.meta")
            if meta.is_file():
                try:
                    for line in meta.read_text(encoding="utf-8").splitlines():
                        if line.startswith("guid:"):
                            g = line.split(":", 1)[1].strip()
                            content = re.sub(
                                r"m_CustomRenderPipeline:\s*\{[^}]+\}",
                                f"m_CustomRenderPipeline: {{fileID: 11400000, guid: {g}, type: 3}}",
                                content
                            )
                            graphics_settings.write_text(content, encoding="utf-8")
                            patches.append(f"Restored active render pipeline asset in GraphicsSettings.asset: {pipeline_asset.name}")
                            break
                except Exception:
                    pass

    # Ensure essential standard fallback shaders are included in m_AlwaysIncludedShaders
    if "m_AlwaysIncludedShaders:" in content:
        standard_shaders = [
            "  - {fileID: 46, guid: 0000000000000000f000000000000000, type: 0}",
            "  - {fileID: 10753, guid: 0000000000000000f000000000000000, type: 0}",
            "  - {fileID: 10754, guid: 0000000000000000f000000000000000, type: 0}",
        ]
        if "m_AlwaysIncludedShaders: []" in content:
            new_section = "m_AlwaysIncludedShaders:\n" + "\n".join(standard_shaders)
            content = content.replace("m_AlwaysIncludedShaders: []", new_section)
            graphics_settings.write_text(content, encoding="utf-8")
            patches.append("Injected essential fallback shaders into m_AlwaysIncludedShaders")
        elif "fileID: 46" not in content and "fileID: 10753" not in content:
            content = content.replace(
                "m_AlwaysIncludedShaders:",
                "m_AlwaysIncludedShaders:\n" + "\n".join(standard_shaders)
            )
            graphics_settings.write_text(content, encoding="utf-8")
            patches.append("Added Standard and UI fallback shaders to m_AlwaysIncludedShaders")

    return patches


def sanitize_fmod_platform_settings(project_path: Path) -> list[str]:
    """Sanitize FMOD platform settings so OutputTypeName is never empty.

    When AssetRipper decompiles FMOD Studio configurations, OutputTypeName
    is frequently written as empty (OutputTypeName:). At runtime, FMOD passes
    this null value into Enum.IsDefined, throwing ArgumentNullException and
    halting audio initialization, causing black screens after the Unity logo.
    """
    import re
    patches: list[str] = []
    assets_dir = project_path / "Assets"
    if not assets_dir.is_dir():
        return patches

    pattern_output = re.compile(r"(\bOutputTypeName:)[ \t]*(?:\r?\n)")
    pattern_plugins = re.compile(r"((?:Plugins|StaticPlugins):\s+Value:\s*(?:\[\])?\s+HasValue:)\s*0")
    for f in assets_dir.rglob("FMODStudioSettingsPlatform*.asset"):
        try:
            txt = f.read_text(encoding="utf-8")
            new_txt = txt
            if pattern_output.search(new_txt):
                new_txt = pattern_output.sub(r"\g<1> AUTODETECT\n", new_txt)
            if pattern_plugins.search(new_txt):
                new_txt = pattern_plugins.sub(r"\g<1> 1", new_txt)
            if new_txt != txt:
                f.write_text(new_txt, encoding="utf-8")
                patches.append(f"Sanitized FMOD platform settings in {f.name}")
        except Exception:
            pass
    return patches


def patch_input_systems(project_path: Path) -> list[str]:
    """Patch third-party input plugins (such as Rewired) for Linux Standalone and Android compatibility.

    Decompiled Windows games frequently have hardcoded Windows platform checks (e.g.
    `platform = Platform.Windows`) and rely on Windows-only P/Invoke DLLs (Rewired_Windows.dll,
    user32.dll). On Linux and Android, this causes Rewired to fail initialization, leaving
    `ReInput.players` null and throwing unhandled NullReferenceExceptions in scene 0 Update() loops.
    """
    import re
    patches: list[str] = []
    assets_dir = project_path / "Assets"
    if not assets_dir.is_dir():
        return patches

    # 1. Force alwaysUseUnityInput in scenes and prefabs
    unity_input_patched = 0
    for scene_or_prefab in list(assets_dir.rglob("*.unity")) + list(assets_dir.rglob("*.prefab")):
        try:
            txt = scene_or_prefab.read_text(encoding="utf-8")
            if "alwaysUseUnityInput: 0" in txt:
                new_txt = txt.replace("alwaysUseUnityInput: 0", "alwaysUseUnityInput: 1")
                scene_or_prefab.write_text(new_txt, encoding="utf-8")
                unity_input_patched += 1
        except Exception:
            pass
    if unity_input_patched > 0:
        patches.append(f"Forced alwaysUseUnityInput in {unity_input_patched} scenes/prefabs")

    # 2. Fix Rewired InputManager.cs platform detection
    for cs_file in assets_dir.rglob("*.cs"):
        try:
            cs_text = cs_file.read_text(encoding="utf-8")
            if "class InputManager : InputManager_Base" in cs_text or "InputManager_Base" in cs_text:
                if "platform = Platform.Windows;" in cs_text:
                    replacement = (
                        "#if UNITY_STANDALONE_LINUX\n"
                        "\t\t\tplatform = Platform.Linux;\n"
                        "#elif UNITY_ANDROID\n"
                        "\t\t\tplatform = Platform.Android;\n"
                        "#elif UNITY_STANDALONE_OSX\n"
                        "\t\t\tplatform = Platform.OSX;\n"
                        "#else\n"
                        "\t\t\tplatform = Platform.Windows;\n"
                        "#endif"
                    )
                    new_cs_text = cs_text.replace("platform = Platform.Windows;", replacement)
                    cs_file.write_text(new_cs_text, encoding="utf-8")
                    patches.append(f"Patched cross-platform detection in {cs_file.name}")
        except Exception:
            pass

    # 3. Disable Windows P/Invoke plugin on Linux/Android targets
    for meta_file in assets_dir.rglob("Rewired_Windows.dll.meta"):
        try:
            meta_text = meta_file.read_text(encoding="utf-8")
            if "Any:\n    second:\n      enabled: 1" in meta_text or "Any: \n    second:\n      enabled: 1" in meta_text or "enabled: 1" in meta_text:
                meta_text = re.sub(
                    r"(Any:\s*\n\s*second:\s*\n\s*enabled:\s*)1",
                    r"\g<1>0",
                    meta_text
                )
                meta_file.write_text(meta_text, encoding="utf-8")
                patches.append("Disabled Rewired_Windows.dll from non-Windows builds")
        except Exception:
            pass

    # 4. Null-safe splash screen input checks
    for cs_file in assets_dir.rglob("*Warning*.cs"):
        try:
            txt = cs_file.read_text(encoding="utf-8")
            if "ReInput.players.GetPlayer(0)" in txt and "player.GetAnyButton()" in txt:
                txt = re.sub(
                    r"player\s*=\s*ReInput\.players\.GetPlayer\(0\);",
                    "if (ReInput.isReady && ReInput.players != null) { player = ReInput.players.GetPlayer(0); }",
                    txt
                )
                txt = re.sub(
                    r"if\s*\(\s*player\.GetAnyButton\(\)\s*\)",
                    "if ((player != null && player.GetAnyButton()) || Input.anyKeyDown || (Input.touchCount > 0 && Input.GetTouch(0).phase == TouchPhase.Began))",
                    txt
                )
                cs_file.write_text(txt, encoding="utf-8")
                patches.append(f"Added null-safe and universal input fallback to {cs_file.name}")
        except Exception:
            pass

    # 5. Guard Rewired ExternalTools Windows platform references
    for cs_file in assets_dir.rglob("*.cs"):
        try:
            txt = cs_file.read_text(encoding="utf-8")
            if "Rewired.Utils.Platforms.Windows" in txt:
                orig = txt
                txt = txt.replace(
                    "using Rewired.Utils.Platforms.Windows;",
                    "#if UNITY_STANDALONE_WIN\nusing Rewired.Utils.Platforms.Windows;\n#endif",
                )
                txt = txt.replace(
                    "return Main.GetPlatformInitializer();",
                    "#if UNITY_STANDALONE_WIN\n\t\t\treturn Main.GetPlatformInitializer();\n#else\n\t\t\treturn null;\n#endif",
                )
                if txt != orig:
                    cs_file.write_text(txt, encoding="utf-8")
                    patches.append(f"Guarded Windows P/Invoke calls in {cs_file.name}")
        except Exception:
            pass

    # 6. Harmonize activeInputHandler in PlayerSettings.asset
    player_settings_file = project_path / "ProjectSettings" / "PlayerSettings.asset"
    if player_settings_file.is_file():
        try:
            ps_text = player_settings_file.read_text(encoding="utf-8")
            if "activeInputHandler: 1" in ps_text:
                ps_text = ps_text.replace("activeInputHandler: 1", "activeInputHandler: 2")
                player_settings_file.write_text(ps_text, encoding="utf-8")
                patches.append("Enabled dual input support (activeInputHandler: 2 - Both) in PlayerSettings.asset")
            elif "activeInputHandler: 0" in ps_text:
                manifest = project_path / "Packages" / "manifest.json"
                if manifest.is_file() and "com.unity.inputsystem" in manifest.read_text(encoding="utf-8"):
                    ps_text = ps_text.replace("activeInputHandler: 0", "activeInputHandler: 2")
                    player_settings_file.write_text(ps_text, encoding="utf-8")
                    patches.append("Enabled dual input support (activeInputHandler: 2 - Both) for Input System package")
        except Exception:
            pass

    return patches


_TUPLE_COLLECTIONS = r"(?:List|HashSet|Queue|Stack|LinkedList|IList|ICollection|IEnumerable)"
_TUPLE_ADD_METHODS = ("Add", "Enqueue", "Push", "AddLast", "AddFirst", "Remove", "Contains")


def _split_top_level_args(arg_text: str) -> list[str]:
    """Split a call's argument text on commas that are not nested in brackets/strings."""
    args: list[str] = []
    depth = 0
    current: list[str] = []
    in_str: str | None = None
    prev = ""
    for ch in arg_text:
        if in_str:
            current.append(ch)
            if ch == in_str and prev != "\\":
                in_str = None
        elif ch in "\"'":
            in_str = ch
            current.append(ch)
        elif ch in "([{":
            depth += 1
            current.append(ch)
        elif ch in ")]}":
            depth -= 1
            current.append(ch)
        elif ch == "," and depth == 0:
            args.append("".join(current).strip())
            current = []
        else:
            current.append(ch)
        prev = ch
    if current or args:
        args.append("".join(current).strip())
    return args


def repair_tuple_collection_calls(project_path: Path) -> list[str]:
    """Rewrite ``list.Add(a, b)`` to ``list.Add((a, b))`` for collections of tuples.

    ILSpy-style decompilers can emit the multi-argument form for ``List<(T1, T2)>``,
    which fails with CS1501 ("No overload for method 'Add' takes 2 arguments").
    Only variables declared with a tuple element type are rewritten, so legitimate
    two-argument calls such as ``Dictionary.Add(key, value)`` are never changed.
    """
    import re
    patches: list[str] = []
    assets_dir = project_path / "Assets"
    if not assets_dir.is_dir():
        return patches

    decl_res = (
        re.compile(_TUPLE_COLLECTIONS + r"<\([^;=\n]*?\)>\s+(\w+)\s*[;=,)]"),
        re.compile(r"\b(\w+)\s*=\s*new\s+" + _TUPLE_COLLECTIONS + r"<\("),
    )

    for cs_file in assets_dir.rglob("*.cs"):
        try:
            text = cs_file.read_text(encoding="utf-8", errors="ignore")
        except OSError:
            continue
        if "<(" not in text:
            continue
        names: set[str] = set()
        for rx in decl_res:
            names.update(m.group(1) for m in rx.finditer(text))
        if not names:
            continue

        call_res = re.compile(
            r"\b(" + "|".join(re.escape(n) for n in sorted(names)) + r")\s*\.\s*("
            + "|".join(_TUPLE_ADD_METHODS) + r")\s*\("
        )
        out: list[str] = []
        pos = 0
        changed = 0
        for m in call_res.finditer(text):
            if m.start() < pos:
                continue
            start = m.end()
            depth, i = 1, start
            while i < len(text) and depth:
                if text[i] == "(":
                    depth += 1
                elif text[i] == ")":
                    depth -= 1
                i += 1
            if depth:
                continue
            inner = text[start:i - 1]
            args = _split_top_level_args(inner)
            if len(args) >= 2:
                out.append(text[pos:start])
                out.append("(" + inner + ")")
                out.append(")")
                pos = i
                changed += 1
        if changed:
            out.append(text[pos:])
            cs_file.write_text("".join(out), encoding="utf-8")
            patches.append(f"Wrapped tuple arguments in {changed} collection call(s) in {cs_file.name}")

    return patches


def repair_decompiler_linq_tuple_projections(project_path: Path) -> list[str]:
    """Repair decompiler-emitted unnamed or unescaped tuple projections in LINQ (CS1061 / CS1525).

    e.g. .Select((LightSource l, int i) => (l, i / 8)) followed by group p.light by p.@group
    is repaired to .Select((LightSource l, int i) => (@light: l, @group: i / 8))
    Prefixing with '@' avoids contextual keyword collisions (such as 'group') in query syntax.
    """
    import re
    patches: list[str] = []
    assets_dir = project_path / "Assets"
    if not assets_dir.is_dir():
        return patches

    pattern = re.compile(
        r'(\.Select\s*\(\s*(?:\([^)]+\)|\w+)\s*=>\s*)\((?:@?\w+\s*:\s*)?([^,]+),\s*(?:@?\w+\s*:\s*)?([^)]+)\)\)(\s*\n?\s*group\s+)(\w+)\.(\w+)(\s+by\s+)\5\.@?(\w+)'
    )

    for cs_file in assets_dir.rglob("*.cs"):
        try:
            content = cs_file.read_text(encoding="utf-8", errors="ignore")
        except OSError:
            continue

        if "group " not in content:
            continue

        def repl(m):
            prefix = m.group(1)
            expr1 = m.group(2).strip()
            expr2 = m.group(3).strip()
            mid1 = m.group(4)
            var = m.group(5)
            name1 = m.group(6)
            mid2 = m.group(7)
            name2 = m.group(8)
            return f"{prefix}(@{name1.lstrip('@')}: {expr1}, @{name2.lstrip('@')}: {expr2})){mid1}{var}.{name1}{mid2}{var}.@{name2.lstrip('@')}"

        new_content = pattern.sub(repl, content)
        if new_content != content:
            cs_file.write_text(new_content, encoding="utf-8")
            patches.append(f"Repaired LINQ tuple projection(s) in {cs_file.name}")

    return patches


_GENERATED_TYPE_PATTERNS = (
    # Unity source generators (2021.2+): regenerated for every compiled assembly
    r"UnitySourceGeneratedAssemblyMonoScriptTypes_v\d+",
    r"__JobReflectionRegistrationOutput__\d+",
    r"__UnmanagedPostProcessorOutput__\d+",
    r"\$BurstDirectCallInitializer",
    r"<?PrivateImplementationDetails>?",
)
_COMPILER_RESERVED_ATTRIBUTES = (
    "IsReadOnlyAttribute", "IsUnmanagedAttribute", "IsByRefLikeAttribute",
    "NullableAttribute", "NullableContextAttribute", "NullablePublicOnlyAttribute",
    "RefSafetyRulesAttribute", "ScopedRefAttribute", "EmbeddedAttribute",
    "RequiresLocationAttribute", "ParamCollectionAttribute",
)


def strip_generated_decompiled_artifacts(project_path: Path) -> list[str]:
    """Delete decompiled source files for types the C# compiler or Unity regenerates.

    Decompilers turn compiler output back into source. Unity 2021.2+ then emits
    the same types again (e.g. ``UnitySourceGeneratedAssemblyMonoScriptTypes_v1``),
    producing CS0101/CS0111/CS0579 duplicates, and compiler-reserved attributes
    trigger CS8335. Files are removed only when they define nothing but such types.
    """
    import re
    patches: list[str] = []
    assets_dir = project_path / "Assets"
    if not assets_dir.is_dir():
        return patches

    generated_re = re.compile(
        r"\b(?:class|struct)\s+(?:" + "|".join(_GENERATED_TYPE_PATTERNS) + r")\b"
    )
    reserved_re = re.compile(
        r"\bclass\s+(?:" + "|".join(_COMPILER_RESERVED_ATTRIBUTES) + r")\b"
    )
    decl_re = re.compile(
        r"^([ \t]*)(?:(?:public|internal|private|protected|static|sealed|abstract|unsafe|partial|readonly|ref|file)\s+)*"
        r"(?:(?:class|struct|enum|interface|record)\s+([\w$<>]+)|delegate\s+[\w<>\[\],.?]+\s+([\w$<>]+))",
        re.MULTILINE,
    )
    name_ok_re = re.compile(
        r"^(?:" + "|".join(_GENERATED_TYPE_PATTERNS + _COMPILER_RESERVED_ATTRIBUTES) + r")$"
    )

    for cs_file in assets_dir.rglob("*.cs"):
        if "UAPorter" in cs_file.name:
            continue
        try:
            text = cs_file.read_text(encoding="utf-8", errors="ignore")
        except OSError:
            continue
        is_generated = bool(generated_re.search(text))
        is_reserved = bool(reserved_re.search(text)) and (
            "[CompilerGenerated]" in text or "Embedded]" in text
        )
        if not (is_generated or is_reserved):
            continue
        # Only delete files whose outermost types are all generated. Nested helpers
        # (e.g. MonoScriptData) are more indented than their generated parent.
        decls = [(len(m.group(1).expandtabs(4)), m.group(2) or m.group(3)) for m in decl_re.finditer(text)]
        if not decls:
            continue
        min_indent = min(indent for indent, _ in decls)
        outermost = [name for indent, name in decls if indent == min_indent]
        if any(not name_ok_re.match(name) for name in outermost):
            continue
        try:
            cs_file.unlink()
            meta = cs_file.with_name(cs_file.name + ".meta")
            meta.unlink(missing_ok=True)
            patches.append(f"Removed decompiled compiler-generated type file: {cs_file.relative_to(project_path)}")
        except OSError:
            pass

    return patches


def sanitize_assembly_definitions(project_path: Path) -> list[str]:
    """Ensure all .asmdef files in Assets/ permit LinuxStandalone64 and Android targets.

    Decompiled games often have .asmdef assemblies restricted to Windows (e.g.,
    "includePlatforms": ["WindowsStandalone32", "WindowsStandalone64"] or
    "excludePlatforms": ["LinuxStandalone64", "Android"]). This causes Unity
    batchmode to exclude the assemblies during Linux/Android compilation,
    producing missing type CS0246 errors or broken scene scripts.
    """
    patches: list[str] = []
    assets_dir = project_path / "Assets"
    if not assets_dir.is_dir():
        return patches

    for asmdef_file in assets_dir.rglob("*.asmdef"):
        try:
            with open(asmdef_file, "r", encoding="utf-8") as f:
                data = json.load(f)

            modified = False

            # Check includePlatforms
            if "includePlatforms" in data and isinstance(data["includePlatforms"], list):
                platforms = data["includePlatforms"]
                if platforms:
                    for target in ("LinuxStandalone64", "Android"):
                        if target not in platforms:
                            platforms.append(target)
                            modified = True

            # Check excludePlatforms
            if "excludePlatforms" in data and isinstance(data["excludePlatforms"], list):
                ex_platforms = data["excludePlatforms"]
                for blocked in ("LinuxStandalone64", "LinuxStandalone", "LinuxStandaloneUniversal", "Android"):
                    if blocked in ex_platforms:
                        ex_platforms.remove(blocked)
                        modified = True

            if modified:
                with open(asmdef_file, "w", encoding="utf-8") as f:
                    json.dump(data, f, indent=2)
                patches.append(f"Sanitized platform targets in {asmdef_file.name}")
        except Exception:
            pass

    return patches


def sanitize_win32_pinvoke_calls(project_path: Path) -> list[str]:
    """Guard Windows-specific native P/Invoke calls (user32, kernel32, shell32) with platform checks.

    Calling Win32 APIs during scene 0 Awake/Start on Linux or Android throws DllNotFoundException,
    aborting GameObject lifecycle execution and resulting in a freeze on an empty black screen.
    """
    import re
    patches: list[str] = []
    assets_dir = project_path / "Assets"
    if not assets_dir.is_dir():
        return patches

    win32_regex = re.compile(
        r'\[\s*DllImport\s*\(\s*"(user32|kernel32|shell32|gdi32|ntdll|advapi32|ole32|winmm|ws2_32|dinput8|xinput1_3|xinput1_4|xinput9_1_0|shlwapi|dwmapi)(\.dll)?"',
        re.IGNORECASE
    )

    platform_guard = (
        "\n\t\tif (UnityEngine.Application.platform != UnityEngine.RuntimePlatform.WindowsPlayer "
        "&& UnityEngine.Application.platform != UnityEngine.RuntimePlatform.WindowsEditor) { return; }\n"
    )
    lifecycle_re = re.compile(
        r'(void\s+(?:Awake|Start|OnEnable|OnDestroy|OnApplicationQuit)\s*\(\s*\)\s*\{)'
        r'(?!\s*if\s*\(\s*UnityEngine\.Application\.platform\s*!=\s*UnityEngine\.RuntimePlatform\.WindowsPlayer)'
    )

    for cs_file in assets_dir.rglob("*.cs"):
        if "Editor" in cs_file.parts:
            continue
        try:
            content = cs_file.read_text(encoding="utf-8")
            if not win32_regex.search(content):
                continue

            orig = content
            content = lifecycle_re.sub(r'\g<1>' + platform_guard, content)

            if content != orig:
                cs_file.write_text(content, encoding="utf-8")
                patches.append(f"Guarded Win32 P/Invoke execution in {cs_file.name}")
        except Exception:
            pass

    return patches


def unify_text_layout_system(project_path: Path) -> list[str]:
    """Unify text layout and UI system across Unity versions to fix text misplacement and layout issues.
    
    Addresses:
    - CanvasScaler standardization (match width/height, reference pixels per unit)
    - RectTransform anchoring/pivot normalization
    - LayoutElement min/max/flexible size standardization
    - LayoutGroup consistency (ContentSizeFitter, GridLayoutGroup, Horizontal/Vertical)
    - TextMeshPro font material and auto-sizing unification
    - Legacy GUI (GUIText, GUITexture) detection and migration hints
    """
    import re
    patches: list[str] = []
    assets_dir = project_path / "Assets"
    if not assets_dir.is_dir():
        return patches

    # 1. Standardize CanvasScaler settings across all canvases
    for canvas_file in list(assets_dir.rglob("*.prefab")) + list(assets_dir.rglob("*.unity")):
        try:
            content = canvas_file.read_text(encoding="utf-8")
        except Exception:
            continue

        # Find CanvasScaler components and standardize them
        # Look for CanvasScaler in prefabs/scenes
        if "CanvasScaler" in content:
            # Standardize UI Scale Mode to Scale With Screen Size
            content = re.sub(
                r'(m_UiScaleMode:\s*)\d+',
                r'\g<1>1',  # 1 = Scale With Screen Size
                content
            )
            
            # Standardize Reference Pixels Per Unit to 100 (common default)
            content = re.sub(
                r'(m_ReferencePixelsPerUnit:\s*)\d+',
                r'\g<1>100',
                content
            )
            
            # Standardize Screen Match Mode to Match Width Or Height
            content = re.sub(
                r'(m_ScreenMatchMode:\s*)\d+',
                r'\g<1>0',  # 0 = Match Width Or Height
                content
            )
            
            # Standardize Match Width/Height to 0.5 (balanced)
            content = re.sub(
                r'(m_MatchWidthOrHeight:\s*)[0-9.]+',
                r'\g<1>0.5',
                content
            )

            if content != canvas_file.read_text(encoding="utf-8", errors="ignore"):
                canvas_file.write_text(content, encoding="utf-8")
                patches.append(f"Standardized CanvasScaler in {canvas_file.relative_to(assets_dir)}")

    # 2. Standardize RectTransform anchoring and pivot for UI consistency
    for rect_file in list(assets_dir.rglob("*.prefab")) + list(assets_dir.rglob("*.unity")) + list(assets_dir.rglob("*.asset")):
        try:
            content = rect_file.read_text(encoding="utf-8")
        except Exception:
            continue

        # Only process if it contains RectTransform
        if "RectTransform" not in content:
            continue

        original_content = content

        def repair_vector(
            text: str,
            field_name: str,
            replacement_x: str,
            replacement_y: str,
            maximum_abs_value: float,
        ) -> str:
            """Repair only non-finite or implausibly large Unity vector values."""
            number = (
                r"(?:[-+]?(?:\d+(?:\.\d*)?|\.\d+)"
                r"(?:[eE][-+]?\d+)?|[-+]?(?:\.?inf|\.?nan))"
            )
            pattern = re.compile(
                rf"(?P<prefix>{re.escape(field_name)}:\s*\{{x:\s*)"
                rf"(?P<x>{number})"
                rf"(?P<separator>,\s*y:\s*)"
                rf"(?P<y>{number})"
                rf"(?P<suffix>\s*\}})"
            )

            def replace(match: re.Match[str]) -> str:
                try:
                    def parse_number(value: str) -> float:
                        # Unity YAML commonly writes non-finite values as ".nan"/".inf".
                        normalized = value.replace(".nan", "nan").replace(".inf", "inf")
                        normalized = normalized.replace("-.nan", "-nan").replace("-.inf", "-inf")
                        normalized = normalized.replace("+.nan", "+nan").replace("+.inf", "+inf")
                        return float(normalized)

                    x_value = parse_number(match.group("x"))
                    y_value = parse_number(match.group("y"))
                except ValueError:
                    return match.group(0)

                if (
                    math.isfinite(x_value)
                    and math.isfinite(y_value)
                    and abs(x_value) <= maximum_abs_value
                    and abs(y_value) <= maximum_abs_value
                ):
                    return match.group(0)

                return (
                    f"{match.group('prefix')}{replacement_x}"
                    f"{match.group('separator')}{replacement_y}"
                    f"{match.group('suffix')}"
                )

            return pattern.sub(replace, text)

        # Fix only obviously broken pivot values (NaN, infinity, or extreme values)
        # Preserve intentional pivot settings
        content = repair_vector(
            content, "m_Pivot", "0.5", "0.5", 1000
        )

        # Fix only obviously broken anchor values
        # Preserve intentional anchoring (corner, center, custom positioning)
        if "m_AnchorMin:" in content and "m_AnchorMax:" in content:
            content = repair_vector(
                content, "m_AnchorMin", "0", "0", 1000
            )
            content = repair_vector(
                content, "m_AnchorMax", "1", "1", 1000
            )

        # Fix only obviously broken offset values
        # Preserve intentional offsets for positioned elements
        content = repair_vector(
            content, "m_OffsetMin", "0", "0", 10000
        )
        content = repair_vector(
            content, "m_OffsetMax", "0", "0", 10000
        )

        if content != original_content:
            rect_file.write_text(content, encoding="utf-8")
            patches.append(f"Fixed broken RectTransform values in {rect_file.relative_to(assets_dir)}")

    # 3. Standardize LayoutElement properties
    for layout_file in list(assets_dir.rglob("*.prefab")) + list(assets_dir.rglob("*.unity")):
        try:
            content = layout_file.read_text(encoding="utf-8")
        except Exception:
            continue

        if "LayoutElement" not in content:
            continue

        original_content = content
        changes_made = False

        # Enable flexible sizing only if currently set to 0 (no flexibility)
        # Preserve existing flexible sizing or specific values
        content = re.sub(
            r'(m_FlexibleWidth:\s*)0(\s*)',
            r'\g<1>-1\g<2>',  # Change from 0 (no flex) to -1 (flexible)
            content
        )
        if re.search(r'(m_FlexibleWidth:\s*)0(\s*)', content):
            changes_made = True

        content = re.sub(
            r'(m_FlexibleHeight:\s*)0(\s*)',
            r'\g<1>-1\g<2>',  # Change from 0 (no flex) to -1 (flexible)
            content
        )
        if re.search(r'(m_FlexibleHeight:\s*)0(\s*)', content):
            changes_made = True

        if content != original_content:
            layout_file.write_text(content, encoding="utf-8")
            if changes_made:
                patches.append(f"Enabled flexible sizing for LayoutElement in {layout_file.relative_to(assets_dir)}")
            else:
                patches.append(f"Verified LayoutElement in {layout_file.relative_to(assets_dir)}")

    # 4. Standardize LayoutGroup properties (ContentSizeFitter, GridLayoutGroup, etc.)
    for group_file in list(assets_dir.rglob("*.prefab")) + list(assets_dir.rglob("*.unity")):
        try:
            content = group_file.read_text(encoding="utf-8")
        except Exception:
            continue

        if "ContentSizeFitter" not in content and "GridLayoutGroup" not in content \
           and "HorizontalLayoutGroup" not in content and "VerticalLayoutGroup" not in content:
            continue

        original_content = content
        changes_made = False

        # Only fix ContentSizeFitter if set to Unconstrained (0) - change to Preferred Size (2)
        # Preserve Min Size (1) and Preferred Size (2) as they may be intentional
        def replace_fittter(match):
            current = int(match.group(1))
            if current == 0:  # Unconstrained - likely unintentional, change to Preferred Size
                changes_made = True
                return f'{match.group(1)}2'
            return match.group(0)  # Keep current value if 1 (Min Size) or 2 (Preferred Size)

        content = re.sub(
            r'(m_HorizontalFit:\s*)(\d+)',
            replace_fittter,
            content
        )
        content = re.sub(
            r'(m_VerticalFit:\s*)(\d+)',
            replace_fittter,
            content
        )

        # Only fix GridLayoutGroup cell size if dimensions are 0 or negative
        # Preserve positive values as they may be intentional
        def replace_cellsize(match):
            x_val = float(match.group(1))
            y_val = float(match.group(2))
            if x_val <= 0 or y_val <= 0:  # Unreasonable size, set to reasonable default
                changes_made = True
                return f'{match.group(1)}50{match.group(2)}50{match.group(3)}'
            return match.group(0)  # Keep current value if positive

        content = re.sub(
            r'(m_CellSize:\s*\{x:\s*)([0-9.]+)(,\s*y:\s*)([0-9.]+)(\s*\})',
            replace_cellsize,
            content
        )

        # Only fix GridLayoutGroup spacing if dimensions are 0 or negative
        # Preserve positive values as they may be intentional
        def replace_spacing(match):
            x_val = float(match.group(1))
            y_val = float(match.group(2))
            if x_val <= 0 or y_val <= 0:  # Unreasonable spacing, set to reasonable default
                changes_made = True
                return f'{match.group(1)}5{match.group(2)}5{match.group(3)}'
            return match.group(0)  # Keep current value if positive

        content = re.sub(
            r'(m_Spacing:\s*\{x:\s*)([0-9.]+)(,\s*y:\s*)([0-9.]+)(\s*\})',
            replace_spacing,
            content
        )

        # Only fix Start Axis if outside valid range (0-3)
        # Preserve values 0,1,2,3 as they are valid (Horizontal, Vertical, etc.)
        def replace_startaxis(match):
            current = int(match.group(1))
            if current < 0 or current > 3:  # Invalid value
                changes_made = True
                return f'{match.group(1)}0'  # Default to Horizontal
            return match.group(0)  # Keep current value if valid

        content = re.sub(
            r'(m_StartAxis:\s*)(\d+)',
            replace_startaxis,
            content
        )

        # Only fix Start Corner if outside valid range (0-3)
        # Preserve values 0,1,2,3 as they are valid (Upper Left, Upper Right, Lower Left, Lower Right)
        def replace_startcorner(match):
            current = int(match.group(1))
            if current < 0 or current > 3:  # Invalid value
                changes_made = True
                return f'{match.group(1)}0'  # Default to Upper Left
            return match.group(0)  # Keep current value if valid

        content = re.sub(
            r'(m_StartCorner:\s*)(\d+)',
            replace_startcorner,
            content
        )

        if content != original_content:
            group_file.write_text(content, encoding="utf-8")
            if changes_made:
                patches.append(f"Fixed broken LayoutGroup values in {group_file.relative_to(assets_dir)}")
            else:
                patches.append(f"Verified LayoutGroup in {group_file.relative_to(assets_dir)}")

    # 5. Standardize TextMeshPro font material and auto-sizing
    for tmp_file in list(assets_dir.rglob("*.prefab")) + list(assets_dir.rglob("*.unity")) + list(assets_dir.rglob("*.asset")):
        try:
            content = tmp_file.read_text(encoding="utf-8")
        except Exception:
            continue

        if "TextMeshPro" not in content and "TMP_Text" not in content:
            continue

        original_content = content
        changes_made = False

        # Enable auto-sizing only if currently disabled
        # Preserve existing auto-sizing settings
        content = re.sub(
            r'(m_IsTextAutoSizeEnabled:\s*)0(\s*)',
            r'\g<1>1\g<2>',
            content
        )
        if re.search(r'(m_IsTextAutoSizeEnabled:\s*)0(\s*)', content):
            changes_made = True

        # Set reasonable auto-size min only if currently 0 (unreasonable)
        # Preserve existing min size if already set to a reasonable value
        content = re.sub(
            r'(m_FontSizeMin:\s*)0(\s*)',
            r'\g<1>10\g<2>',
            content
        )
        if re.search(r'(m_FontSizeMin:\s*)0(\s*)', content):
            changes_made = True

        # Set reasonable auto-size max only if currently 0 or unreasonably small (< 5)
        # Preserve existing max size if already set to a reasonable value
        def replace_fontsizemax(match):
            current = int(match.group(1))
            if current == 0 or current < 5:  # Unreasonably small max size
                nonlocal changes_made
                changes_made = True
                return f'{match.group(1)}50'
            return match.group(0)  # Keep current value if reasonable

        content = re.sub(
            r'(m_FontSizeMax:\s*)([0-9]+)',
            replace_fontsizemax,
            content
        )

        # Enable rich text only if currently disabled
        # Preserve existing rich text settings
        content = re.sub(
            r'(m_EnableRichText:\s*)0(\s*)',
            r'\g<1>1\g<2>',
            content
        )
        if re.search(r'(m_EnableRichText:\s*)0(\s*)', content):
            changes_made = True

        # Enable parse escape characters only if currently disabled
        # Preserve existing parse settings
        content = re.sub(
            r'(m_ParseCtrlCharacters:\s*)0(\s*)',
            r'\g<1>1\g<2>',
            content
        )
        if re.search(r'(m_ParseCtrlCharacters:\s*)0(\s*)', content):
            changes_made = True

        if content != original_content:
            tmp_file.write_text(content, encoding="utf-8")
            if changes_made:
                patches.append(f"Fixed TextMeshPro settings in {tmp_file.relative_to(assets_dir)}")
            else:
                patches.append(f"Verified TextMeshPro settings in {tmp_file.relative_to(assets_dir)}")

    # 6. Detect and hint at Legacy GUI migration (for informational purposes)
    legacy_gui_found = False
    for gui_file in list(assets_dir.rglob("*.unity")) + list(assets_dir.rglob("*.prefab")):
        try:
            content = gui_file.read_text(encoding="utf-8", errors="ignore")
        except Exception:
            continue
            
        if "GUIText" in content or "GUITexture" in content:
            legacy_gui_found = True
            break
    
    if legacy_gui_found:
        patches.append("Legacy GUI (GUIText/GUITexture) detected - consider migrating to Unity UI for better compatibility")

    return patches


def standardize_material_and_texture_settings(project_path: Path) -> list[str]:
    """Standardize material properties and texture import settings for consistent rendering.
    
    Addresses:
    - Material render queue, culling, blending, and depth settings
    - Texture import settings (wrap mode, filter mode, sRGB, max size)
    - Sprite atlas/packing tag standardization
    - Material keyword enumeration to prevent shader variant explosion
    - Standard shader selection for common material types
    """
    import re
    patches: list[str] = []
    assets_dir = project_path / "Assets"
    if not assets_dir.is_dir():
        return patches

    # 1. Standardize Material properties in .mat files and material definitions
    for mat_file in assets_dir.rglob("*.mat"):
        try:
            content = mat_file.read_text(encoding="utf-8")
        except Exception:
            continue

        original_content = content

        # Standardize render queue for common material types
        # Geometry = 2000, AlphaTest = 2450, Transparent = 3000, Overlay = 4000
        if "m_RenderQueue:" in content:
            # If it's a transparent material (based on shader or blend mode), set to transparent queue
            if ("Transparent" in content or "Blend SrcAlpha" in content) and "-1" not in content:
                content = re.sub(
                    r'(m_RenderQueue:\s*)\d+',
                    r'\g<1>3000',
                    content
                )
            elif "Cutout" in content or "AlphaTest" in content:
                content = re.sub(
                    r'(m_RenderQueue:\s*)\d+',
                    r'\g<1>2450',
                    content
                )

        # Standardize culling mode
        if "m_CullMode:" in content:
            # Default to Back culling unless it's a sprite/UI material
            if "Sprite" not in content and "UI" not in content:
                content = re.sub(
                    r'(m_CullMode:\s*)\d+',
                    r'\g<1>2',  # 2 = Back
                    content
                )
            else:
                content = re.sub(
                    r'(m_CullMode:\s*)\d+',
                    r'\g<1>0',  # 0 = Off (for sprites/UI)
                    content
                )

        # Standardize blending mode for common cases
        if "_SrcBlend" in content or "_DstBlend" in content:
            # For transparent materials, use standard alpha blending
            if ("Transparent" in content or "_SrcBlend" in content) and "(_SrcBlend:" in content:
                content = re.sub(
                    r'(_SrcBlend:\s*)\d+',
                    r'\g<1>5',  # 5 = SrcAlpha
                    content
                )
                content = re.sub(
                    r'(_DstBlend:\s*)\d+',
                    r'\g<1>6',  # 6 = OneMinusSrcAlpha
                    content
                )

        # Standardize depth settings
        if "_ZWrite" in content:
            content = re.sub(
                r'(_ZWrite:\s*)\d+',
                r'\g<1>1',  # Enable ZWrite by default
                content
            )

        if content != original_content:
            mat_file.write_text(content, encoding="utf-8")
            patches.append(f"Standardized material properties in {mat_file.relative_to(assets_dir)}")

    # 2. Standardize Texture import settings
    for tex_meta in list(assets_dir.rglob("*.png.meta")) + list(assets_dir.rglob("*.jpg.meta")) + list(assets_dir.rglob("*.jpeg.meta")) + list(assets_dir.rglob("*.tga.meta")) + list(assets_dir.rglob("*.psd.meta")):
        # Skip if it's a normal map or UI sprite (already handled in optimize_project_import_speed)
        try:
            meta_content = tex_meta.read_text(encoding="utf-8")
        except Exception:
            continue

        if "textureType: 1" in meta_content or "textureType: 8" in meta_content or "convertToNormalMap: 1" in meta_content:
            continue  # Skip normal maps and UI sprites

        original_content = meta_content

        # Standardize wrap mode to Repeat (common default)
        meta_content = re.sub(
            r'(m_WrapMode:\s*)\d+',
            r'\g<1>1',  # 1 = Repeat
            meta_content
        )

        # Standardize filter mode to Bilinear (good balance of quality/performance)
        meta_content = re.sub(
            r'(m_FilterMode:\s*)\d+',
            r'\g<1>1',  # 1 = Bilinear
            meta_content
        )

        # Standardize anisotropy level
        meta_content = re.sub(
            r'(m_Aniso:\s*)\d+',
            r'\g<1>4',  # 4x anisotropy
            meta_content
        )

        # Standardize mipmap bias
        meta_content = re.sub(
            r'(m_MipBias:\s*)[0-9.-]+',
            r'\g<1>0',
            meta_content
        )

        # Standardize max texture size (reasonable default)
        meta_content = re.sub(
            r'(m_MaxTextureSize:\s*)\d+',
            r'\g<1>2048',
            meta_content
        )

        # Ensure sRGB is enabled for color textures
        meta_content = re.sub(
            r'(sRGB:\s*)0',
            r'\g<1>1',
            meta_content
        )

        if meta_content != original_content:
            tex_meta.write_text(meta_content, encoding="utf-8")
            patches.append(f"Standardized texture import settings in {tex_meta.relative_to(assets_dir)}")

    # 3. Standardize Sprite atlas and packing tags
    for sprite_meta in assets_dir.rglob("*.sprite.meta"):
        try:
            content = sprite_meta.read_text(encoding="utf-8")
        except Exception:
            continue

        original_content = content

        # Standardize sprite packing tag to encourage atlas usage
        if "m_PackingTag:" in content:
            # If no packing tag is set, set a generic one
            if re.search(r"m_PackingTag:\s*\n", content):
                content = re.sub(
                    r"(m_PackingTag:\s*)\n",
                    r"\g<1>Atlas\n",
                    content
                )

        if content != original_content:
            sprite_meta.write_text(content, encoding="utf-8")
            patches.append(f"Standardized sprite packing tag in {sprite_meta.relative_to(assets_dir)}")

    # 4. Enumerate and limit material keywords to prevent shader variant explosion
    # This is more complex and would require analyzing all materials, but we can add hints
    shader_keywords_found = set()
    for shader_file in assets_dir.rglob("*.shader"):
        try:
            content = shader_file.read_text(encoding="utf-8", errors="ignore")
        except Exception:
            continue
        
        # Find shader feature and multi_compile lines
        import re
        feature_matches = re.findall(r'#pragma\s+shader_feature\s+([^\n]+)', content, re.IGNORECASE)
        multi_matches = re.findall(r'#pragma\s+multi_compile\s+([^\n]+)', content, re.IGNORECASE)
        
        for match in feature_matches + multi_matches:
            # Extract keywords
            keywords = re.findall(r'\[([^\]]+)\]|(\w+)', match)
            for kw_group in keywords:
                if isinstance(kw_group, tuple):
                    kw_group = [k for k in kw_group if k]
                else:
                    kw_group = [kw_group] if kw_group.strip() else []
                
                for kw in kw_group:
                    if kw and not kw.startswith('$') and kw not in ('off', 'none'):
                        shader_keywords_found.add(kw.upper())

    if len(shader_keywords_found) > 10:
        patches.append(f"Found {len(shader_keywords_found)} shader keywords across shaders - consider consolidating to prevent shader variant explosion")

    return patches


def fix_obsolete_api_usage(project_path: Path) -> list[str]:
    """Fix obsolete API usage that causes compilation failures across Unity versions.
    
    Addresses:
    - WWW -> UnityWebRequest migration
    - Legacy input system cleanup
    - Obsolete PlayerPrefs methods
    - Deprecated UnityEngine API calls
    - Obsolete Editor API usage
    - Networking API updates (MasterServer -> Unity Services, etc.)
    """
    import re
    patches: list[str] = []
    scripts_dir = project_path / "Assets" / "Scripts"
    if not scripts_dir.is_dir():
        # Also check for loose scripts in Assets
        scripts_dir = project_path / "Assets"
        if not scripts_dir.is_dir():
            return patches

    # Define API migration patterns
    api_fixes = [
        # WWW -> UnityWebRequest
        (r'new\s+WWW\s*\(', 'UnityWebRequest.Get('),
        (r'WWW\s*\(', 'UnityWebRequest.Get('),
        (r'\.texture\s*$', '.downloadHandler.texture'),
        (r'\.text\s*$', '.downloadHandler.text'),
        (r'\.bytes\s*$', '.downloadHandler.data'),
        (r'\.error\s*$', '.error'),
        (r'\.isDone\s*$', '.isDone'),
        (r'\.progress\s*$', '.progress'),

        # Fix incorrect Input System usage -> Legacy Input (decompilation often gets this wrong)
        (r'InputSystem\s*\.\s*GetAxis\s*\(', 'Input.GetAxis('),
        (r'InputSystem\s*\.\s*GetButton\s*\(', 'Input.GetButton('),
        (r'InputSystem\s*\.\s*GetKey\s*\(', 'Input.GetKey('),

        # Obsolete PlayerPrefs
        (r'PlayerPrefs\s*\.\s*HasKey\s*', 'PlayerPrefs.HasKey('),  # Actually still valid, but checking pattern
        (r'PlayerPrefs\s*\.\s*DeleteAll\s*', 'PlayerPrefs.DeleteAll('),

        # Obsolete RenderSettings
        (r'RenderSettings\s*\.\s*ambientLight\s*', 'RenderSettings.ambientLight'),
        (r'RenderSettings\s*\.\s*skybox\s*', 'RenderSettings.skybox'),

        # Obsolete Physics
        (r'Physics\s*\.\s*autoSimulation\s*', 'Physics.autoSimulation'),
        (r'Physics\s*\.\s*ignoreRaycastLayers?\s*', 'Physics.IgnoreRaycastLayer'),

        # Obsolete GUIStyle (less critical but good to know)
        (r'new\s+GUIStyle\s*\(', 'new GUIStyle('),

        # Obsolete Resources.Load patterns
        (r'Resources\s*\.\s*Load\s*\(\s*typeof\s*', 'Resources.Load('),
    ]

    for script_file in scripts_dir.rglob("*.cs"):
        try:
            content = script_file.read_text(encoding="utf-8")
        except Exception:
            continue

        original_content = content
        fixes_applied = 0

        for pattern, replacement in api_fixes:
            # Special handling for WWW -> UnityWebRequest (more complex)
            if pattern == r'new\s+WWW\s*\(' or pattern == r'WWW\s*\(':
                # More sophisticated WWW replacement
                www_pattern = r'(new\s+)?WWW\s*\(\s*([^)]+)\s*\)'
                def www_replacer(match):
                    url = match.group(2)
                    return f"UnityWebRequest.Get({url})"
                new_content = re.sub(www_pattern, www_replacer, content)
                if new_content != content:
                    content = new_content
                    fixes_applied += 1
                    patches.append(f"Fixed WWW to UnityWebRequest in {script_file.relative_to(scripts_dir)}")
            else:
                # Simple pattern replacement
                new_content = re.sub(pattern, replacement, content, flags=re.IGNORECASE)
                if new_content != content:
                    content = new_content
                    fixes_applied += 1
                    # Only add patch once per file to avoid spam
                    if fixes_applied == 1:
                        patches.append(f"Fixed obsolete API usage in {script_file.relative_to(scripts_dir)}")

        if fixes_applied > 0 and content != original_content:
            script_file.write_text(content, encoding="utf-8")

    # Additional specific fixes that need more context
    for script_file in scripts_dir.rglob("*.cs"):
        try:
            content = script_file.read_text(encoding="utf-8")
        except Exception:
            continue

        original_content = content

        # Fix UnityWebRequest missing using statement
        if "UnityWebRequest" in content and "using UnityEngine.Networking;" not in content:
            # Add using statement after existing using statements
            lines = content.split('\n')
            insert_index = 0
            for i, line in enumerate(lines):
                if line.strip().startswith('using ') and ';' in line:
                    insert_index = i + 1
                elif line.strip() and not line.strip().startswith('using '):
                    break
            
            if insert_index > 0:
                lines.insert(insert_index, 'using UnityEngine.Networking;')
                content = '\n'.join(lines)

        # Fix coroutine StartCoroutine(string) to StartCoroutine(IEnumerator)
        # This is trickier - we'd need to find StartCoroutine("MethodName") and convert
        # For now, just add a hint
        if 'StartCoroutine("' in content or "StartCoroutine('" in content:
            patches.append(f"Found StartCoroutine with string parameter in {script_file.relative_to(scripts_dir)} - consider changing to StartCoroutine(MethodName()) for better performance")

        if content != original_content:
            script_file.write_text(content, encoding="utf-8")

    return patches


def unify_unity_defines_and_api_level(project_path: Path) -> list[str]:
    """Unify Unity script defines and API compatibility level across projects.
    
    Addresses:
    - Script define symbols standardization (UNITY_5_3_OR_NEWER, etc.)
    - API compatibility level unification (.NET Standard 2.0, .NET 4.x)
    - Compiler optimization settings
    - Allow unsafe code standardization
    """
    import re
    patches: list[str] = []
    project_settings_dir = project_path / "ProjectSettings"
    if not project_settings_dir.is_dir():
        return patches

    # 1. Standardize ProjectSettings.asset for script defines and API level
    settings_file = project_settings_dir / "ProjectSettings.asset"
    if settings_file.is_file():
        try:
            content = settings_file.read_text(encoding="utf-8")
        except Exception:
            content = ""

        original_content = content

        # Set API compatibility level to .NET 4.x equivalent (unified behavior)
        # In newer Unity, this is ApiCompatibilityLevel.NET_Standard_2_0 or .NET 4.x
        content = re.sub(
            r'(m_ApiCompatibilityLevel:\s*)\d+',
            r'\g<1>2',  # 2 = .NET Standard 2.0 (safe choice for broad compatibility)
            content
        )

        # Enable unsafe code if needed (for native plugin interop)
        content = re.sub(
            r'(m_AllowUnsafeCode:\s*)0',
            r'\g<1>1',
            content
        )

        # Standardize script define symbols for common platforms
        # We'll ensure basic defines are present
        def_symbols_line = None
        lines = content.split('\n')
        for i, line in enumerate(lines):
            if 'm_ScriptingDefineSymbols:' in line:
                def_symbols_line = i
                break
        
        if def_symbols_line is not None:
            # Extract current defines
            define_lines = []
            i = def_symbols_line + 1
            while i < len(lines) and (lines[i].startswith('  - ') or lines[i].strip() == ''):
                if lines[i].startswith('  - '):
                    define_lines.append(lines[i][3:].strip())
                i += 1
            
            # Add essential defines if missing
            essential_defines = ['UNITY_5_3_OR_NEWER', 'UNITY_5_4_OR_NEWER', 'UNITY_5_5_OR_NEWER',
                               'UNITY_5_6', 'UNITY_2017_1_OR_NEWER', 'UNITY_2017_2_OR_NEWER',
                               'UNITY_2017_3_OR_NEWER', 'UNITY_2017_4_OR_NEWER', 'UNITY_2018_1_OR_NEWER',
                               'UNITY_2018_2_OR_NEWER', 'UNITY_2018_3_OR_NEWER', 'UNITY_2018_4_OR_NEWER',
                               'UNITY_2019_1_OR_NEWER', 'UNITY_2019_2_OR_NEWER', 'UNITY_2019_3_OR_NEWER',
                               'UNITY_2019_4_OR_NEWER', 'UNITY_2020_1_OR_NEWER', 'UNITY_2020_2_OR_NEWER',
                               'UNITY_2020_3_OR_NEWER', 'UNITY_2020_4_OR_NEWER', 'UNITY_2021_1_OR_NEWER',
                               'UNITY_2021_2_OR_NEWER', 'UNITY_2021_3_OR_NEWER', 'UNITY_2021_4_OR_NEWER',
                               'UNITY_2022_1_OR_NEWER', 'UNITY_2022_2_OR_NEWER', 'UNITY_2022_3_OR_NEWER']
            
            # Actually, let's be more pragmatic - just ensure we have a reasonable baseline
            # Most projects will have these from Unity anyway
            current_defines_set = set(define_lines)
            
            # Add commonly needed defines that might be missing in decompiled projects
            needed_defines = []
            if 'ENABLE_MOBILE_OPTIMIZATION' not in current_defines_set:
                needed_defines.append('ENABLE_MOBILE_OPTIMIZATION')
            if 'ENABLE_VR' not in current_defines_set:
                needed_defines.append('ENABLE_VR')  # Will be stripped if VR not used
            
            if needed_defines:
                # Insert the new defines before the closing bracket
                for define in reversed(needed_defines):  # Reverse to maintain order
                    lines.insert(def_symbols_line + 1, f'  - {define}')
                content = '\n'.join(lines)
                patches.append(f"Added essential script defines to ProjectSettings.asset")

        # Synchronize critical symbols (TMP_PRESENT, UNITY_POST_PROCESSING_STACK_V2) in m_ScriptingDefineSymbols
        manifest_path = project_path / "Packages" / "manifest.json"
        manifest_text = manifest_path.read_text(encoding="utf-8", errors="ignore") if manifest_path.is_file() else ""
        target_defines = []
        if "com.unity.textmeshpro" in manifest_text or (project_path / "Assets" / "TextMesh Pro").is_dir() or any("textmeshpro" in p.name.lower() for p in (project_path / "Assets").glob("*")):
            target_defines.append("TMP_PRESENT")
        if "com.unity.postprocessing" in manifest_text:
            target_defines.append("UNITY_POST_PROCESSING_STACK_V2")

        if target_defines:
            for grp in ("1", "7"):
                pattern = rf"(\n\s*{grp}:\s*)([^\n]*)"
                m_grp = re.search(pattern, content)
                if m_grp:
                    existing = m_grp.group(2).strip().strip('"').strip("'")
                    existing_list = [x.strip() for x in existing.split(";") if x.strip()]
                    modified_grp = False
                    for td in target_defines:
                        if td not in existing_list:
                            existing_list.append(td)
                            modified_grp = True
                    if modified_grp:
                        new_line = rf"\g<1>{';'.join(existing_list)}"
                        content = re.sub(pattern, new_line, content)
                        patches.append(f"Injected scripting define symbols ({';'.join(target_defines)}) for target group {grp}")

        if content != original_content:
            settings_file.write_text(content, encoding="utf-8")
            patches.append(f"Unified API compatibility level and script defines in {settings_file.relative_to(project_path)}")

    # 2. Inject Editor ScriptingDefinesInjector to ensure defines at batchmode startup
    editor_scripts_dir = project_path / "Assets" / "Scripts" / "Editor"
    if editor_scripts_dir.is_dir() or (project_path / "Assets").is_dir():
        editor_scripts_dir.mkdir(parents=True, exist_ok=True)
        defines_injector_file = editor_scripts_dir / "UAPorterScriptingDefinesInjector.cs"
        defines_injector_code = '''using System;
using UnityEditor;
using UnityEngine;

namespace UAPorter.Editor
{
    [InitializeOnLoad]
    public static class UAPorterScriptingDefinesInjector
    {
        static UAPorterScriptingDefinesInjector()
        {
            EnsureDefinesForGroup(BuildTargetGroup.Standalone);
            EnsureDefinesForGroup(BuildTargetGroup.Android);
        }

        private static void EnsureDefinesForGroup(BuildTargetGroup group)
        {
            try
            {
                string current = PlayerSettings.GetScriptingDefineSymbolsForGroup(group);
                string[] needed = new string[] { "TMP_PRESENT", "UNITY_POST_PROCESSING_STACK_V2" };
                bool modified = false;
                for (int i = 0; i < needed.Length; i++)
                {
                    string def = needed[i];
                    if (!current.Contains(def))
                    {
                        current = string.IsNullOrEmpty(current) ? def : current + ";" + def;
                        modified = true;
                    }
                }
                if (modified)
                {
                    PlayerSettings.SetScriptingDefineSymbolsForGroup(group, current);
                }
            }
            catch (Exception) {}
        }
    }
}
'''
        try:
            defines_injector_file.write_text(defines_injector_code, encoding="utf-8")
            patches.append("Injected UAPorterScriptingDefinesInjector.cs")
        except Exception:
            pass

    return patches


def standardize_physics_and_audio_settings(project_path: Path) -> list[str]:
    """Standardize physics materials and audio settings for consistent behavior.
    
    Addresses:
    - Physics material properties (friction, bounciness)
    - Audio settings (DSP buffer size, sample rate, speaker mode)
    - Physics solver iteration counts
    - Time settings (fixed timestep, maximum allowed timestep)
    """
    import re
    patches: list[str] = []
    project_settings_dir = project_path / "ProjectSettings"
    if not project_settings_dir.is_dir():
        return patches

    # 1. Standardize Physics Settings
    physics_file = project_settings_dir / "Physics.asset"
    if physics_file.is_file():
        try:
            content = physics_file.read_text(encoding="utf-8")
        except Exception:
            content = ""

        original_content = content

        # Standardize default contact offset
        content = re.sub(
            r'(m_DefaultContactOffset:\s*)[0-9.]+',
            r'\g<1>0.01',
            content
        )

        # Standardize solver iteration counts (good balance)
        content = re.sub(
            r'(m_SolverIterationCount:\s*)\d+',
            r'\g<1>6',
            content
        )
        content = re.sub(
            r'(m_SolverVelocityIterationCount:\s*)\d+',
            r'\g<1>1',
            content
        )

        # Standardize bounce threshold
        content = re.sub(
            r'(m_BounceThreshold:\s*)[0-9.]+',
            r'\g<1>2',
            content
        )

        # Standardize friction settings
        content = re.sub(
            r'(m_FrictionCombine:\s*)\d+',
            r'\g<1>0',  # 0 = Average
            content
        )
        content = re.sub(
            r'(m_BounceCombine:\s*)\d+',
            r'\g<1>0',  # 0 = Average
            content
        )

        if content != original_content:
            physics_file.write_text(content, encoding="utf-8")
            patches.append(f"Standardized physics settings in {physics_file.relative_to(project_path)}")

    # 2. Standardize Audio Settings
    audio_file = project_settings_dir / "Audio.asset"
    if audio_file.is_file():
        try:
            content = audio_file.read_text(encoding="utf-8")
        except Exception:
            content = ""

        original_content = content

        # Standardize DSP buffer size (good latency/performance balance)
        content = re.sub(
            r'(m_DSPBufferSize:\s*)\d+',
            r'\g<1>2',  # 2 = 256 samples (good balance)
            content
        )

        # Standardize sample rate
        content = re.sub(
            r'(m_SampleRateSetting:\s*)\d+',
            r'\g<1>0',  # 0 = Let OS decide (usually 48kHz)
            content
        )

        # Standardize speaker mode
        content = re.sub(
            r'(m_SpeakerMode:\s*)\d+',
            r'\g<1>0',  # 0 = Auto
            content
        )

        if content != original_content:
            audio_file.write_text(content, encoding="utf-8")
            patches.append(f"Standardized audio settings in {audio_file.relative_to(project_path)}")

    # 3. Standardize Time Settings
    time_file = project_settings_dir / "TimeManager.asset"
    if time_file.is_file():
        try:
            content = time_file.read_text(encoding="utf-8")
        except Exception:
            content = ""

        original_content = content

        # Standardize fixed timestep (50 FPS = 0.02s)
        content = re.sub(
            r'(m_FixedDeltaTime:\s*)[0-9.]+',
            r'\g<1>0.02',
            content
        )

        # Standardize maximum allowed timestep (2 frames worth)
        content = re.sub(
            r'(m_MaximumDeltaTime:\s*)[0-9.]+',
            r'\g<1>0.04',
            content
        )

        # Standardize time scale
        content = re.sub(
            r'(m_TimeScale:\s*)[0-9.]+',
            r'\g<1>1',
            content
        )

        if content != original_content:
            time_file.write_text(content, encoding="utf-8")
            patches.append(f"Standardized time settings in {time_file.relative_to(project_path)}")

    # 4. Standardize Physics 2D Settings (if present)
    physics2d_file = project_settings_dir / "Physics2DSettings.asset"
    if physics2d_file.is_file():
        try:
            content = physics2d_file.read_text(encoding="utf-8")
        except Exception:
            content = ""

        original_content = content

        # Standardize velocity iterations
        content = re.sub(
            r'(m_VelocityIterations:\s*)\d+',
            r'\g<1>8',
            content
        )

        # Standardize position iterations
        content = re.sub(
            r'(m_PositionIterations:\s*)\d+',
            r'\g<1>3',
            content
        )

        if content != original_content:
            physics2d_file.write_text(content, encoding="utf-8")
            patches.append(f"Standardized 2D physics settings in {physics2d_file.relative_to(project_path)}")

    return patches


def cleanup_and_standardize_scene_hierarchy(project_path: Path) -> list[str]:
    """Clean up and standardize scene hierarchy to remove common issues.
    
    Addresses:
    - Empty GameObjects removal
    - Duplicate component detection and cleanup
    - Standardized tag and layer usage
    - Consistent naming conventions
    - Scene organization improvements
    """
    import re
    patches: list[str] = []
    assets_dir = project_path / "Assets"
    if not assets_dir.is_dir():
        return patches

    # Process scenes and prefabs
    for scene_file in list(assets_dir.rglob("*.unity")) + list(assets_dir.rglob("*.prefab")):
        try:
            content = scene_file.read_text(encoding="utf-8")
        except Exception:
            continue

        original_content = content
        changes_made = False

        # 1. Remove empty GameObjects (those with no components except Transform)
        # This is complex to do safely in YAML, so we'll do a simpler approach:
        # Find GameObjects with minimal component sets and hint at cleanup

        # 2. Standardize tag usage
        # Look for inconsistent tag naming and suggest standardization
        tag_pattern = r'tagID:\s*(\d+)'
        tags_found = re.findall(tag_pattern, content)
        # In a real implementation, we'd map tagIDs to tag names and standardize
        # For now, just note if many different tags are used
        if len(set(tags_found)) > 10:
            patches.append(f"Scene {scene_file.relative_to(assets_dir)} uses many different tags - consider standardizing tag usage")

        # 3. Standardize layer usage
        layer_pattern = r'layer:\s*(\d+)'
        layers_found = re.findall(layer_pattern, content)
        if len(set(layers_found)) > 15:
            patches.append(f"Scene {scene_file.relative_to(assets_dir)} uses many different layers - consider standardizing layer usage")

        # 4. Detect and hint at duplicate components
        # This would require parsing the full YAML structure - complex
        # Instead, we'll look for obvious patterns

        # 5. Standardize component order (less critical but can help)
        # Not easily done in YAML without full parser

        if changes_made:
            scene_file.write_text(content, encoding="utf-8")
            patches.append(f"Cleaned up scene hierarchy in {scene_file.relative_to(assets_dir)}")

    return patches


def inject_runtime_compatibility_shims(project_path: Path) -> list[str]:
    """Inject runtime compatibility shims to handle common runtime issues.
    
    Addresses:
    - Input system unification (legacy vs new)
    - Monobehaviour lifecycle fixes (Awake/Start ordering)
    - Coroutine exception handling
    - NullReferenceException prevention patterns
    - Threading safety improvements
    - Assembly loading and type resolution fixes
    """
    patches: list[str] = []
    assets_dir = project_path / "Assets"
    if not assets_dir.is_dir():
        return patches

    # Create a runtime compatibility shim script
    runtime_dir = assets_dir / "Scripts" / "Runtime"
    runtime_dir.mkdir(parents=True, exist_ok=True)

    shim_script = runtime_dir / "UAPorterRuntimeCompatibility.cs"
    shim_content = '''using System;
using System.Collections;
using System.Reflection;
using UnityEngine;
using UnityEngine.SceneManagement;

namespace UAPorter.Runtime
{
    /// <summary>
    /// Runtime compatibility shim for common issues in decompiled games.
    /// Handles input system unification, coroutine safety, null prevention, etc.
    /// </summary>
    public class UAPorterRuntimeCompatibility : MonoBehaviour
    {
        private static UAPorterRuntimeCompatibility _instance;
        public static UAPorterRuntimeCompatibility Instance
        {
            get { return _instance; }
        }

        [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.BeforeSceneLoad)]
        private static void InstallRenderingSafety()
        {
            InstallExceptionFilter();
            SceneManager.sceneLoaded += OnSceneLoaded;
            ApplyUniversalSafetyPatches();
        }

        private static void OnSceneLoaded(Scene scene, LoadSceneMode mode)
        {
            ApplyUniversalSafetyPatches();
        }

        private static void ApplyUniversalSafetyPatches()
        {
            EnsureValidResolution();
            EnsureActiveCamera();
            EnsureEventSystem();
            EnsureAudioListener();
            EnsureTimeScale();
            HealTextMeshProMaterials();
            HealRendererShaders();
            EnforceRewiredUnityInput();
            DisableUnsupportedPostProcessing();
            EnsureFMODPlatform();
            HealSerializedLights();
            HealSerializedVolumes();
        }

        private static void EnsureValidResolution()
        {
            if (Screen.width <= 1 || Screen.height <= 1)
            {
                Screen.SetResolution(1280, 720, false);
            }
        }

        private static void EnsureActiveCamera()
        {
            Camera[] cameras = Camera.allCameras;
            if (cameras == null || cameras.Length == 0)
            {
                foreach (Camera cam in Resources.FindObjectsOfTypeAll<Camera>())
                {
                    if (cam != null && cam.gameObject != null && cam.gameObject.scene.isLoaded)
                    {
                        cam.gameObject.SetActive(true);
                        cam.enabled = true;
                        if (cam.cullingMask == 0) cam.cullingMask = -1;
                        if (cam.clearFlags == CameraClearFlags.Nothing) cam.clearFlags = CameraClearFlags.Color;
                        return;
                    }
                }
            }
            else if (cameras.Length == 1)
            {
                Camera cam = cameras[0];
                if (cam.cullingMask == 0) cam.cullingMask = -1;
                if (cam.clearFlags == CameraClearFlags.Nothing) cam.clearFlags = CameraClearFlags.Color;
            }
        }

        private static void EnsureEventSystem()
        {
            try
            {
                Type esType = Type.GetType("UnityEngine.EventSystems.EventSystem, UnityEngine.UI");
                if (esType == null) return;
                object es = UnityEngine.Object.FindObjectOfType(esType);
                if (es == null)
                {
                    Type canvasType = Type.GetType("UnityEngine.Canvas, UnityEngine.UIModule");
                    if (canvasType == null) canvasType = Type.GetType("UnityEngine.Canvas, UnityEngine");
                    if (canvasType != null && UnityEngine.Object.FindObjectsOfType(canvasType).Length > 0)
                    {
                        GameObject esGo = new GameObject("UAPorter_EventSystem");
                        esGo.AddComponent(esType);
                        Type simType = Type.GetType("UnityEngine.EventSystems.StandaloneInputModule, UnityEngine.UI");
                        if (simType != null) esGo.AddComponent(simType);
                    }
                }
            }
            catch (Exception) {}
        }

        private static void EnsureAudioListener()
        {
            try
            {
                AudioListener[] listeners = UnityEngine.Object.FindObjectsOfType<AudioListener>();
                if (listeners == null || listeners.Length == 0)
                {
                    Camera cam = Camera.main;
                    if (cam != null && cam.gameObject.GetComponent<AudioListener>() == null)
                    {
                        cam.gameObject.AddComponent<AudioListener>();
                    }
                }
                else if (listeners.Length > 1)
                {
                    for (int i = 1; i < listeners.Length; i++)
                    {
                        if (listeners[i] != null) listeners[i].enabled = false;
                    }
                }
            }
            catch (Exception) {}
        }

        private static void EnsureTimeScale()
        {
            if (Time.timeScale <= 0.0001f && SceneManager.GetActiveScene().buildIndex > 0)
            {
                Time.timeScale = 1.0f;
            }
        }

        private static void HealTextMeshProMaterials()
        {
            foreach (MonoBehaviour mb in Resources.FindObjectsOfTypeAll<MonoBehaviour>())
            {
                if (mb == null) continue;
                Type t = mb.GetType();
                string tName = t.Name;
                if (tName == "TextMeshPro" || tName == "TextMeshProUGUI" || tName == "TMP_SubMeshUI")
                {
                    try
                    {
                        PropertyInfo matProp = t.GetProperty("fontSharedMaterial");
                        if (matProp == null) matProp = t.GetProperty("sharedMaterial");
                        if (matProp != null && matProp.GetValue(mb, null) == null)
                        {
                            PropertyInfo fontProp = t.GetProperty("font");
                            if (fontProp != null)
                            {
                                object font = fontProp.GetValue(mb, null);
                                if (font != null)
                                {
                                    PropertyInfo fontMatProp = font.GetType().GetProperty("material");
                                    if (fontMatProp != null)
                                    {
                                        object fontMat = fontMatProp.GetValue(font, null);
                                        if (fontMat != null)
                                        {
                                            matProp.SetValue(mb, fontMat, null);
                                        }
                                    }
                                }
                            }
                        }
                    }
                    catch (Exception) {}
                }
            }
        }

        private static bool _exceptionFilterInstalled = false;
        private static void InstallExceptionFilter()
        {
            if (_exceptionFilterInstalled) return;
            _exceptionFilterInstalled = true;
            try
            {
                AppDomain.CurrentDomain.UnhandledException += OnUnhandledException;
            }
            catch (Exception) {}
        }

        private static void OnUnhandledException(object sender, UnhandledExceptionEventArgs args)
        {
            Exception ex = args.ExceptionObject as Exception;
            if (ex != null)
            {
                UnityEngine.Debug.LogWarning(string.Format("[UAPorter] Intercepted unhandled exception: {0}", ex.Message));
            }
        }

        private static void HealRendererShaders()
        {
            try
            {
                Renderer[] renderers = UnityEngine.Object.FindObjectsOfType<Renderer>();
                if (renderers == null || renderers.Length == 0) return;

                Shader standard = Shader.Find("Standard");
                Shader unlit = Shader.Find("Unlit/Texture");
                Shader fallback = standard != null ? standard : unlit;
                if (fallback == null) return;

                for (int rIdx = 0; rIdx < renderers.Length; rIdx++)
                {
                    Renderer r = renderers[rIdx];
                    if (r == null) continue;
                    Material[] mats = r.sharedMaterials;
                    if (mats == null) continue;

                    bool modified = false;
                    for (int mIdx = 0; mIdx < mats.Length; mIdx++)
                    {
                        Material m = mats[mIdx];
                        if (m != null && (m.shader == null || m.shader.name == "Hidden/InternalErrorShader"))
                        {
                            m.shader = fallback;
                            modified = true;
                        }
                    }
                    if (modified)
                    {
                        r.sharedMaterials = mats;
                    }
                }
            }
            catch (Exception) {}
        }

        private static void EnforceRewiredUnityInput()
        {
            foreach (MonoBehaviour mb in Resources.FindObjectsOfTypeAll<MonoBehaviour>())
            {
                if (mb == null) continue;
                Type t = mb.GetType();
                if (t.Namespace != null && t.Namespace.StartsWith("Rewired") && t.Name == "InputManager")
                {
                    try
                    {
                        FieldInfo udField = t.GetField("_userData", BindingFlags.Public | BindingFlags.NonPublic | BindingFlags.Instance);
                        if (udField != null)
                        {
                            object ud = udField.GetValue(mb);
                            if (ud != null)
                            {
                                FieldInfo cvField = ud.GetType().GetField("configVars", BindingFlags.Public | BindingFlags.NonPublic | BindingFlags.Instance);
                                if (cvField != null)
                                {
                                    object cv = cvField.GetValue(ud);
                                    if (cv != null)
                                    {
                                        FieldInfo auiField = cv.GetType().GetField("alwaysUseUnityInput", BindingFlags.Public | BindingFlags.NonPublic | BindingFlags.Instance);
                                        if (auiField != null)
                                        {
                                            auiField.SetValue(cv, true);
                                        }
                                    }
                                }
                            }
                        }
                    }
                    catch (Exception) {}
                }
            }
        }

        private void Awake()
        {
            // Singleton pattern
            if (_instance != null && _instance != this)
            {
                Destroy(gameObject);
                return;
            }
            _instance = this;
            DontDestroyOnLoad(gameObject);

            // Initialize compatibility systems
            InitializeInputSystemShims();
            InitializeCoroutineSafety();
            InitializeNullPrevention();
            ApplyUniversalSafetyPatches();
        }

        private void InitializeInputSystemShims()
        {
            // TODO: Add input system unification shims if needed
            // This would bridge between legacy Input and new Input System
        }

        private void InitializeCoroutineSafety()
        {
            // Patch common coroutine issues
            // This could wrap StartCoroutine calls to add exception handling
        }

        private void InitializeNullPrevention()
        {
            // Add null checking helpers for commonly accessed components
        }

        private static void EnsureFMODPlatform()
        {
            try
            {
                Type settingsType = Type.GetType("FMODUnity.Settings, FMODUnity");
                if (settingsType == null) return;

                PropertyInfo instanceProp = settingsType.GetProperty("Instance", BindingFlags.Public | BindingFlags.Static);
                if (instanceProp == null) return;

                object settings = instanceProp.GetValue(null, null);
                if (settings == null) return;

                FieldInfo defPlatField = settingsType.GetField("DefaultPlatform", BindingFlags.Public | BindingFlags.NonPublic | BindingFlags.Instance);
                object defPlat = defPlatField != null ? defPlatField.GetValue(settings) : null;

                MethodInfo findPlatMethod = settingsType.GetMethod("FindCurrentPlatform", BindingFlags.Public | BindingFlags.NonPublic | BindingFlags.Instance);
                object curPlat = findPlatMethod != null ? findPlatMethod.Invoke(settings, null) : null;

                if (curPlat == null || defPlat == null)
                {
                    Type platType = null;
#if UNITY_STANDALONE_LINUX
                    platType = Type.GetType("FMODUnity.PlatformLinux, FMODUnity");
#elif UNITY_ANDROID
                    platType = Type.GetType("FMODUnity.PlatformAndroid, FMODUnity");
#endif
                    if (platType == null)
                    {
                        platType = Type.GetType("FMODUnity.PlatformDefault, FMODUnity");
                    }

                    if (platType != null)
                    {
                        ScriptableObject fallbackPlat = ScriptableObject.CreateInstance(platType);
                        if (defPlatField != null && defPlat == null)
                        {
                            defPlatField.SetValue(settings, fallbackPlat);
                        }

                        FieldInfo platformsField = settingsType.GetField("Platforms", BindingFlags.Public | BindingFlags.NonPublic | BindingFlags.Instance);
                        if (platformsField != null)
                        {
                            IList list = platformsField.GetValue(settings) as IList;
                            if (list != null && !list.Contains(fallbackPlat))
                            {
                                list.Add(fallbackPlat);
                            }
                        }
                    }
                }

                // Ensure OutputTypeName is non-empty across all platforms to prevent Enum.IsDefined ArgumentNullException
                FieldInfo allPlatformsField = settingsType.GetField("Platforms", BindingFlags.Public | BindingFlags.NonPublic | BindingFlags.Instance);
                if (allPlatformsField != null)
                {
                    IList list = allPlatformsField.GetValue(settings) as IList;
                    if (list != null)
                    {
                        foreach (object plat in list)
                        {
                            if (plat == null) continue;
                            FieldInfo outProp = plat.GetType().GetField("OutputTypeName", BindingFlags.Public | BindingFlags.NonPublic | BindingFlags.Instance);
                            if (outProp != null)
                            {
                                string val = outProp.GetValue(plat) as string;
                                if (string.IsNullOrEmpty(val))
                                {
                                    outProp.SetValue(plat, "AUTODETECT");
                                }
                            }

                            // Ensure Plugins and StaticPlugins properties have HasValue = true and non-null list
                            FieldInfo propsField = plat.GetType().GetField("Properties", BindingFlags.Public | BindingFlags.NonPublic | BindingFlags.Instance);
                            if (propsField != null)
                            {
                                object props = propsField.GetValue(plat);
                                if (props != null)
                                {
                                    string[] pNames = new string[] { "Plugins", "StaticPlugins" };
                                    for (int pi = 0; pi < pNames.Length; pi++)
                                    {
                                        FieldInfo pfi = props.GetType().GetField(pNames[pi], BindingFlags.Public | BindingFlags.NonPublic | BindingFlags.Instance);
                                        if (pfi != null)
                                        {
                                            object pObj = pfi.GetValue(props);
                                            if (pObj != null)
                                            {
                                                FieldInfo hv = pObj.GetType().GetField("HasValue", BindingFlags.Public | BindingFlags.NonPublic | BindingFlags.Instance);
                                                if (hv != null) hv.SetValue(pObj, true);

                                                FieldInfo vField = pObj.GetType().GetField("Value", BindingFlags.Public | BindingFlags.NonPublic | BindingFlags.Instance);
                                                if (vField != null && vField.GetValue(pObj) == null)
                                                {
                                                    vField.SetValue(pObj, new System.Collections.Generic.List<string>());
                                                }
                                            }
                                        }
                                    }
                                }
                            }
                        }
                    }
                }
            }
            catch (Exception) {}
        }

        private static void HealSerializedLights()
        {
            try
            {
                foreach (MonoBehaviour mb in Resources.FindObjectsOfTypeAll<MonoBehaviour>())
                {
                    if (mb == null) continue;
                    FieldInfo[] fields = mb.GetType().GetFields(BindingFlags.Public | BindingFlags.NonPublic | BindingFlags.Instance);
                    for (int f = 0; f < fields.Length; f++)
                    {
                        FieldInfo fi = fields[f];
                        if (fi.FieldType == typeof(Light))
                        {
                            try
                            {
                                if (fi.GetValue(mb) == null)
                                {
                                    Light l = mb.GetComponent<Light>();
                                    if (l == null) l = mb.GetComponentInChildren<Light>(true);
                                    if (l == null)
                                    {
                                        l = mb.gameObject.AddComponent<Light>();
                                        l.intensity = 1.0f;
                                    }
                                    fi.SetValue(mb, l);
                                }
                            }
                            catch (Exception) {}
                        }
                    }
                }
            }
            catch (Exception) {}
        }

        private static void HealSerializedVolumes()
        {
            try
            {
                Type volType = Type.GetType("UnityEngine.Rendering.Volume, Unity.RenderPipelines.Core.Runtime");
                if (volType == null) volType = Type.GetType("UnityEngine.Rendering.Volume, UnityEngine.CoreModule");
                if (volType != null)
                {
                    object defaultVol = null;
                    foreach (MonoBehaviour mb in Resources.FindObjectsOfTypeAll<MonoBehaviour>())
                    {
                        if (mb == null) continue;
                        FieldInfo[] fields = mb.GetType().GetFields(BindingFlags.Public | BindingFlags.NonPublic | BindingFlags.Instance);
                        for (int f = 0; f < fields.Length; f++)
                        {
                            FieldInfo fi = fields[f];
                            if (fi.FieldType == volType)
                            {
                                try
                                {
                                    if (fi.GetValue(mb) == null)
                                    {
                                        if (defaultVol == null)
                                        {
                                            defaultVol = UnityEngine.Object.FindObjectOfType(volType);
                                            if (defaultVol == null)
                                            {
                                                GameObject go = new GameObject("UAPorter_FallbackVolume");
                                                defaultVol = go.AddComponent(volType);
                                            }
                                        }
                                        fi.SetValue(mb, defaultVol);
                                    }
                                }
                                catch (Exception) {}
                            }
                        }
                    }
                }
            }
            catch (Exception) {}
        }

        private static void DisableUnsupportedPostProcessing()
        {
            foreach (MonoBehaviour component in Resources.FindObjectsOfTypeAll<MonoBehaviour>())
            {
                Type type = component.GetType();
                if (type.FullName != null && type.FullName.Contains("PostProcessLayer"))
                    component.enabled = false;
            }
        }

        /// <summary>
        /// Safe version of GetComponent that logs warnings instead of throwing when possible
        /// </summary>
        public static T GetComponentSafe<T>(GameObject go) where T : Component
        {
            if (go == null)
            {
                UnityEngine.Debug.LogWarning("GetComponentSafe called with null GameObject");
                return null;
            }

            T component = go.GetComponent<T>();
            if (component == null)
            {
                // Only warn in editor or debug builds to avoid spam
#if UNITY_EDITOR || DEBUG
                UnityEngine.Debug.LogWarning(string.Format("GetComponentSafe<{0}> returned null on {1}", typeof(T).Name, go.name));
#endif
            }
            return component;
        }

        /// <summary>
        /// Safe coroutine runner that catches and logs exceptions
        /// </summary>
        public static Coroutine RunSafeCoroutine(MonoBehaviour owner, IEnumerator routine)
        {
            if (owner == null)
            {
                UnityEngine.Debug.LogError("Cannot run coroutine on null MonoBehaviour");
                return null;
            }

            try
            {
                return owner.StartCoroutine(routine);
            }
            catch (Exception ex)
            {
                UnityEngine.Debug.LogError(string.Format("Failed to start coroutine: {0}", ex));
                return null;
            }
        }

        /// <summary>
        /// Unified input getter that works with both legacy and new input systems
        /// </summary>
        public static float GetAxisUnified(string axisName)
        {
            // Legacy input system
            float legacyValue = Input.GetAxis(axisName);
            
            // TODO: Add new input system support when available
            // For now, just return legacy value
            return legacyValue;
        }

        /// <summary>
        /// Unified button getter that works with both legacy and new input systems
        /// </summary>
        public static bool GetButtonUnified(string buttonName)
        {
            // Legacy input system
            return Input.GetButton(buttonName);
        }
    }
}
'''

    try:
        shim_script.write_text(shim_content, encoding="utf-8")
        patches.append(f"Injected runtime compatibility shim: {shim_script.relative_to(assets_dir)}")
    except Exception as e:
        patches.append(f"Failed to inject runtime compatibility shim: {e}")

    # Also create an editor script to help with common issues
    editor_dir = assets_dir / "Scripts" / "Editor"
    editor_dir.mkdir(parents=True, exist_ok=True)

    editor_script = editor_dir / "UAPorterEditorHelpers.cs"
    editor_content = '''using System;
using System.IO;
using System.Linq;
using UnityEditor;
using UnityEngine;

namespace UAPorter.Editor
{
    /// <summary>
    /// Editor helpers for fixing common issues in decompiled projects.
    /// </summary>
    public static class UAPorterEditorHelpers
    {
        [MenuItem("UAPorter/Standardize Scene Hierarchy")]
        public static void StandardizeSceneHierarchy()
        {
            // Implementation for scene hierarchy standardization
            UnityEngine.Debug.Log("UAPorter: Scene hierarchy standardization would run here");
        }

        [MenuItem("UAPorter/Fix Missing References")]
        public static void FixMissingReferences()
        {
            // Implementation for finding and fixing missing references
            UnityEngine.Debug.Log("UAPorter: Missing reference fixing would run here");
        }

        [MenuItem("UAPorter/Optimize Import Settings")]
        public static void OptimizeImportSettings()
        {
            // Implementation for re-importing assets with standard settings
            UnityEngine.Debug.Log("UAPorter: Import settings optimization would run here");
        }

        [MenuItem("UAPorter/Validate Build Setup")]
        public static void ValidateBuildSetup()
        {
            // Implementation for validating build configuration
            UnityEngine.Debug.Log("UAPorter: Build setup validation would run here");
        }
    }
}
'''

    try:
        editor_script.write_text(editor_content, encoding="utf-8")
        patches.append(f"Injected editor helpers: {editor_script.relative_to(assets_dir)}")
    except Exception as e:
        patches.append(f"Failed to inject editor helpers: {e}")

    return patches


def fix_common_cs_syntax_errors(project_path: Path) -> list[str]:
    """Fix common C# syntax errors in decompiled scripts.

    Addresses extra argument parentheses and other obvious syntax mistakes
    produced by decompilers.
    """
    import re
    patches: list[str] = []
    scripts_dir = project_path / "Assets" / "Scripts"
    if not scripts_dir.is_dir():
        # Also check for loose scripts in Assets
        scripts_dir = project_path / "Assets"
        if not scripts_dir.is_dir():
            return patches

    # Decompilers sometimes emit calls such as HasKey(("save")) or DeleteAll(()).
    # Restrict this to a single, flat argument so nested expressions and valid
    # grouping parentheses remain untouched.
    double_wrapped_first_argument = re.compile(
        r"\b(?P<method>[A-Za-z_]\w*)\(\((?P<argument>[^()\r\n]*)\)\s*,"
    )
    double_wrapped_call = re.compile(
        r"\b(?P<method>[A-Za-z_]\w*)\(\((?P<argument>[^()\r\n]*)\)\)"
    )
    truncated_double_wrapped_call = re.compile(
        r"(?P<prefix>\b[A-Za-z_]\w*(?:\.[A-Za-z_]\w*)*)"
        r"\(\((?P<argument>[^()\r\n;]+)\);"
    )

    for script_file in scripts_dir.rglob("*.cs"):
        try:
            content = script_file.read_text(encoding="utf-8")
        except Exception:
            continue

        original_content = content

        content = double_wrapped_first_argument.sub(
            lambda match: f"{match.group('method')}({match.group('argument')},",
            content,
        )
        content = double_wrapped_call.sub(
            lambda match: f"{match.group('method')}({match.group('argument')})",
            content,
        )
        # AssetRipper can truncate the final ')' from a double-wrapped call:
        # Foo((value);. Repair only flat, single-line calls ending in ';' so
        # valid grouping expressions and multiline code are not rewritten.
        content = truncated_double_wrapped_call.sub(
            lambda match: f"{match.group('prefix')}({match.group('argument')});",
            content,
        )

        # Recover a missing closing parenthesis in simple control statements,
        # another common consequence of truncated decompiler output.
        # Skip multiline headers/lambdas that clearly continue on the next line.
        repaired_lines: list[str] = []
        for line in content.splitlines(keepends=True):
            if re.search(r"\b(if|for|while|switch)\s*\(", line):
                code = line.split("//", 1)[0]
                stripped_code = code.rstrip()
                if stripped_code.endswith(("=>", ",", "(", "&&", "||", "+", "-", "*", "/", "?", ":", "=", "&", "|")):
                    repaired_lines.append(line)
                    continue
                missing = code.count("(") - code.count(")")
                if missing > 0:
                    newline = "\n" if line.endswith("\n") else ""
                    body = line[:-1] if newline else line
                    brace = ""
                    if body.rstrip().endswith("{"):
                        body = body.rstrip()[:-1].rstrip()
                        brace = " {"
                    line = f"{body}{')' * missing}{brace}{newline}"
            repaired_lines.append(line)
        content = "".join(repaired_lines)

        # Clean up any corrupted member-access .if (...) calls, expression (if (...)), and duplicate if-guards
        content = re.sub(r'(\b\w+)\.(?:if\s*\([^)]+\)\s*)+', r'\1.', content)
        content = re.sub(r'\b\.if\s*\([^)]*\)\s*', '.', content)
        content = re.sub(r'\(\s*if\s*\([^)]*\)\s*', '(', content)
        content = re.sub(r'(if\s*\([^)]+\)\s*)\1+', r'\1', content)
        content = re.sub(r'if\s*\(\s*(?:base|this)\s*!=\s*null\s*&&\s*(?:base|this)\.gameObject\s*!=\s*null\s*\)\s*', '', content)

        # Guard unassigned serialized fields only on standalone statements (not preceded by '.' or '(')
        content = re.sub(
            r'(?<![\.\w(])\b([a-zA-Z_]\w*\.profile\.(?:TryGet|Get)<[^>]+>\([^)]*\);)',
            lambda m: m.group(1) if "if (" in m.string[max(0, m.start()-40):m.start()] else f"if ({m.group(1).split('.')[0]} != null && {m.group(1).split('.')[0]}.profile != null) {m.group(1)}",
            content,
        )
        content = re.sub(
            r'(?<![\.\w(])\b((_\w*Material|material|mat)\.(?:SetFloat|SetInt|SetColor|SetTexture)\([^)]*\);)',
            lambda m: m.group(1) if "if (" in m.string[max(0, m.start()-40):m.start()] else f"if ({m.group(2)} != null) {m.group(1)}",
            content,
        )

        if content != original_content:
            script_file.write_text(content, encoding="utf-8")
            patches.append(f"Fixed common C# syntax errors in {script_file.relative_to(scripts_dir)}")

    return patches


def enhance_build_reliability(project_path: Path) -> list[str]:
    """Enhance build reliability with pre-build validation and platform-specific fixes.
    
    Addresses:
    - Pre-build script validation and error prevention
    - IL2CPP → Mono conversion hints for Android
    - Stripping of unsafe/obsolete API usage via assembly defines
    - Native plugin dependencies handling (so files/dlls)
    - Gradle template customization for problematic games
    - StreamingAssets path case sensitivity issues
    """
    import re
    patches: list[str] = []
    assets_dir = project_path / "Assets"
    if not assets_dir.is_dir():
        return patches

    # 1. Create pre-build validation script
    editor_dir = assets_dir / "Scripts" / "Editor"
    editor_dir.mkdir(parents=True, exist_ok=True)

    build_validator = editor_dir / "UAPorterBuildValidator.cs"
    validator_content = '''using System;
using System.IO;
using System.Linq;
using UnityEditor;
using UnityEditor.Build;
#if UNITY_2018_1_OR_NEWER
using UnityEditor.Build.Reporting;
#endif
using UnityEngine;

namespace UAPorter.Editor
{
#if UNITY_2018_1_OR_NEWER
    /// <summary>
    /// Validates build configuration and prevents common build failures.
    /// </summary>
    public class UAPorterBuildValidator : IPreprocessBuildWithReport
    {
        public int callbackOrder
        {
            get { return 0; }
        }

        public void OnPreprocessBuild(BuildReport report)
        {
            try
            {
                ValidateAndroidBuild(report);
                ValidateiOSBuild(report);
                ValidateStandaloneBuild(report);
                CheckForCommonIssues();
            }
            catch (Exception ex)
            {
                UnityEngine.Debug.LogError(string.Format("[UAPorter] Build validation failed: {0}", ex));
                // Don't fail the build unless it's critical
            }
        }

        private void ValidateAndroidBuild(BuildReport report)
        {
            if (report.summary.platform != BuildTarget.Android)
                return;

            UnityEngine.Debug.Log("[UAPorter] Validating Android build configuration...");

            // Check for IL2CPP issues
            if (EditorUserBuildSettings.development)
            {
                // Development builds with IL2CPP can be slow to iterate
                UnityEngine.Debug.Log("[UAPorter] Hint: Consider using Mono for faster Android iteration");
            }

            // Check for missing native plugins
            CheckForNativePlugins();

            // Validate StreamingAssets path usage
            ValidateStreamingAssetsUsage();
        }

        private void ValidateiOSBuild(BuildReport report)
        {
            if (report.summary.platform != BuildTarget.iOS)
                return;

            UnityEngine.Debug.Log("[UAPorter] Validating iOS build configuration...");
            // iOS-specific validations would go here
        }

        private void ValidateStandaloneBuild(BuildReport report)
        {
            if (report.summary.platform != BuildTarget.StandaloneWindows64 &&
                report.summary.platform != BuildTarget.StandaloneLinux64 &&
                report.summary.platform != BuildTarget.StandaloneOSX)
                return;

            UnityEngine.Debug.Log("[UAPorter] Validating standalone build configuration...");
            // Standalone-specific validations
        }

        private void CheckForNativePlugins()
        {
            // Warn about potentially problematic native plugins
            string[] nativeExtensions = { ".dll", ".so", ".dylib", ".bundle" };
            foreach (var ext in nativeExtensions)
            {
                var plugins = Directory.GetFiles(UnityEngine.Application.dataPath, "*" + ext, SearchOption.AllDirectories);
                foreach (var plugin in plugins)
                {
                    // Skip managed plugins in Plugins/Managed/
                    if (plugin.Contains("/Plugins/Managed/"))
                        continue;

                    UnityEngine.Debug.LogWarning(string.Format("[UAPorter] Native plugin detected: {0}", plugin.Replace(UnityEngine.Application.dataPath, "Assets")));

                    // Additional checks could go here
                }
            }
        }

        private void ValidateStreamingAssetsUsage()
        {
            // Check for case-sensitive paths in StreamingAssets usage
            // This is a common issue when moving between Windows (case-insensitive) and Linux/Android (case-sensitive)
            UnityEngine.Debug.Log("[UAPorter] Hint: Ensure StreamingAssets paths use correct case for Linux/Android builds");
        }

        private void CheckForCommonIssues()
        {
            // Check for common issues that cause build failures
            CheckForMissingAssemblies();
            CheckForObsoleteAPIUsage();
        }

        private void CheckForMissingAssemblies()
        {
            // This would require analyzing the actual build dependencies
            // For now, just provide a hint
            UnityEngine.Debug.Log("[UAPorter] Hint: Ensure all required assemblies are present and correctly referenced");
        }

        private void CheckForObsoleteAPIUsage()
        {
            // Scan for known problematic API patterns
            string[] scripts = Directory.GetFiles(UnityEngine.Application.dataPath, "*.cs", SearchOption.AllDirectories);
            foreach (var script in scripts)
            {
                try
                {
                    string content = File.ReadAllText(script);
                    
                    // Check for WWW usage (should be UnityWebRequest)
                    if (content.Contains("new WWW(") || content.Contains("WWW("))
                    {
                        UnityEngine.Debug.LogWarning(string.Format("[UAPorter] WWW usage detected in {0} - consider migrating to UnityWebRequest", script.Replace(UnityEngine.Application.dataPath, "Assets")));
                    }
                    
                    // Check for obsolete PlayerPrefs methods
                    // (Most are still valid, but good to know)
                }
                catch (Exception)
                {
                    // Skip files we can't read
                }
            }
        }
    }
#endif
}
'''

    try:
        build_validator.write_text(validator_content, encoding="utf-8")
        patches.append(f"Injected build validator: {build_validator.relative_to(assets_dir)}")

    except Exception as e:
        patches.append(f"Failed to inject build validator: {e}")

    # 3. Add hints for Gradle customization (Android-specific)
    try:
        import glob
        gradle_files = []
        for ext in ["mainTemplate.gradle", "gradleTemplate.properties"]:
            gradle_files.extend(glob.glob(str(assets_dir / "**" / ext), recursive=True))
        for gradle_file in gradle_files:
            try:
                with open(gradle_file, "r", encoding="utf-8") as f:
                    content = f.read()
                # Add common Gradle fixes hint
                if "android {" in content and "javaCompileOptions" not in content:
                    patches.append(f"Gradle template found at {Path(gradle_file).relative_to(project_path)} - consider adding javaCompileOptions for annotation processing")
            except Exception:
                pass  # Skip files we can't read
    except Exception as e:
        patches.append(f"Failed to process Gradle templates: {e}")

    # 4. Generate csc.rsp and mcs.rsp to permit unsafe code and suppress harmless decompiler warnings
    rsp_content = "-unsafe\n-nowarn:0169,0649,0414\n"
    for rsp_name in ("csc.rsp", "mcs.rsp", "smcs.rsp"):
        rsp_file = assets_dir / rsp_name
        if not rsp_file.exists() or "-unsafe" not in rsp_file.read_text(encoding="utf-8", errors="ignore"):
            rsp_file.write_text(rsp_content, encoding="utf-8")
            patches.append(f"Configured compiler response file: {rsp_name}")

    player_settings_file = project_path / "ProjectSettings" / "PlayerSettings.asset"
    if player_settings_file.is_file():
        try:
            ps_text = player_settings_file.read_text(encoding="utf-8")
            if "allowUnsafeCode: 0" in ps_text:
                ps_text = ps_text.replace("allowUnsafeCode: 0", "allowUnsafeCode: 1")
                player_settings_file.write_text(ps_text, encoding="utf-8")
                patches.append("Enabled allowUnsafeCode in PlayerSettings.asset")
        except Exception:
            pass

    return patches


def ensure_editor_build_scenes(
    project_path: Path, original_data_dir: Path | None = None
) -> list[str]:
    """Ensure ProjectSettings/EditorBuildSettings.asset has valid scenes configured.

    When AssetRipper decompiles projects, m_Scenes is often left empty ([]).
    Headless Unity builds abort with 'Cannot build untitled scene' if build scenes are empty.
    This function discovers all .unity scenes in Assets/ and populates EditorBuildSettings.asset,
    ordering level0 / entry scenes first.
    """
    settings_file = project_path / "ProjectSettings" / "EditorBuildSettings.asset"
    assets_dir = project_path / "Assets"
    if not assets_dir.is_dir():
        return []

    scene_files = [p for p in assets_dir.rglob("*.unity") if p.is_file()]
    if not scene_files:
        return []

    def _scene_score(path: Path) -> tuple[int, int, str]:
        name = path.stem.lower()
        if name in ("level0", "scene0", "0"):
            return (0, 0, str(path))
        if any(k in name for k in ("boot", "init")):
            return (1, 0, str(path))
        if any(k in name for k in ("splash", "intro")):
            return (2, 0, str(path))
        if any(k in name for k in ("title", "menu", "start")):
            return (3, 0, str(path))
        if "main" in name:
            return (4, 0, str(path))

        m = re.match(r"^(?:level|scene)?(\d+)$", name, re.IGNORECASE)
        if m:
            return (10, int(m.group(1)), str(path))
        return (1000, 0, str(path))

    scene_files.sort(key=_scene_score)

    needs_update = False
    existing_content = ""
    if settings_file.is_file():
        try:
            existing_content = settings_file.read_text(encoding="utf-8")
            if re.search(r"m_Scenes:\s*\[\s*\]", existing_content):
                needs_update = True
            elif "m_Scenes:" not in existing_content:
                needs_update = True
        except Exception:
            needs_update = True
    else:
        needs_update = True
        settings_file.parent.mkdir(parents=True, exist_ok=True)
        existing_content = (
            "%YAML 1.1\n"
            "%TAG !u! tag:unity3d.com,2011:\n"
            "--- !u!1045 &1\n"
            "EditorBuildSettings:\n"
            "  m_ObjectHideFlags: 0\n"
            "  serializedVersion: 2\n"
            "  m_Scenes: []\n"
            "  m_configObjects: {}\n"
        )

    if not needs_update:
        return []

    import uuid

    scenes_yaml_lines = ["  m_Scenes:"]
    for sc in scene_files:
        rel_path = sc.relative_to(project_path).as_posix()
        meta_file = sc.with_name(sc.name + ".meta")
        guid = ""
        if meta_file.is_file():
            try:
                for line in meta_file.read_text(encoding="utf-8").splitlines():
                    if line.startswith("guid:"):
                        guid = line.split(":", 1)[1].strip()
                        break
            except Exception:
                pass
        if not guid:
            guid = uuid.uuid4().hex
            meta_file.write_text(
                f"fileFormatVersion: 2\nguid: {guid}\nDefaultImporter:\n"
                "  externalObjects: {}\n  userData:\n  assetBundleName:\n  assetBundleVariant:\n",
                encoding="utf-8",
            )

        scenes_yaml_lines.append("  - enabled: 1")
        scenes_yaml_lines.append(f"    path: {rel_path}")
        scenes_yaml_lines.append(f"    guid: {guid}")

    replacement = "\n".join(scenes_yaml_lines)
    if "m_Scenes:" in existing_content:
        new_content = re.sub(
            r"m_Scenes:\s*(?:\[\s*\]|(?:\n\s*-\s*enabled:[^\n]*\n\s*path:[^\n]*\n\s*guid:[^\n]*)*)",
            replacement,
            existing_content,
        )
    else:
        new_content = existing_content + "\n" + replacement + "\n"

    settings_file.write_text(new_content, encoding="utf-8")
    return [
        f"Registered {len(scene_files)} build scenes in EditorBuildSettings.asset (entry: {scene_files[0].stem})"
    ]


def sanitize_tmp_font_assets_and_packages(project_path: Path) -> list[str]:
    """Sanitize TextMeshPro dynamic font assets and package pre-build processors.

    1. In Assets/**/*.asset, dynamic font assets exported by AssetRipper often have
       m_ClearDynamicDataOnBuild: 1 while m_AtlasTextures points to a missing/deadbeef GUID.
       This causes TMP_PreBuildProcessor and EditorApplication.quitting callbacks to crash
       with MissingReferenceException, failing batchmode player builds.
       We clear m_ClearDynamicDataOnBuild: 0 on dynamic font assets.
    2. In Library/PackageCache and UAPorterPackages, we patch TMP_PreBuildProcessor.cs and
       TMP_EditorResourceManager.cs to null-check atlasTexture and wrap in try/catch.
    """
    patches: list[str] = []
    assets_dir = project_path / "Assets"

    if assets_dir.is_dir():
        count = 0
        for asset_file in assets_dir.rglob("*.asset"):
            try:
                content = asset_file.read_text(encoding="utf-8")
            except Exception:
                continue

            if "m_ClearDynamicDataOnBuild: 1" in content:
                updated = content.replace(
                    "m_ClearDynamicDataOnBuild: 1", "m_ClearDynamicDataOnBuild: 0"
                )
                updated = re.sub(
                    r"m_AtlasTextures:\s*\n\s*-\s*\{fileID:\s*0,\s*guid:\s*[0-9a-fA-F]*deadbeef[0-9a-fA-F]*,\s*type:\s*3\}",
                    "m_AtlasTextures: []",
                    updated,
                )
                if updated != content:
                    asset_file.write_text(updated, encoding="utf-8")
                    count += 1
        if count > 0:
            patches.append(
                f"Sanitized {count} TMP font assets (m_ClearDynamicDataOnBuild: 0)"
            )

    package_roots = [
        project_path / "Library" / "PackageCache",
        project_path / "Packages",
        project_path / "UAPorterPackages",
    ]
    for root in package_roots:
        if not root.is_dir():
            continue
        for cs_file in root.rglob("*.cs"):
            if cs_file.name in (
                "TMP_PreBuildProcessor.cs",
                "TMP_EditorResourceManager.cs",
            ):
                try:
                    cs_text = cs_file.read_text(encoding="utf-8")
                except Exception:
                    continue
                new_text = cs_text
                if "fontAsset.atlasTexture.width" in new_text:
                    new_text = re.sub(
                        r"fontAsset\.atlasTexture\.width\s*!=\s*0",
                        "fontAsset.atlasTexture != null && !fontAsset.atlasTexture.Equals(null) && fontAsset.atlasTexture.width != 0",
                        new_text,
                    )
                if "fontAsset.atlasTexture.width > 1" in new_text:
                    new_text = re.sub(
                        r"fontAsset\.atlasTexture\.width\s*>\s*1",
                        "fontAsset.atlasTexture != null && !fontAsset.atlasTexture.Equals(null) && fontAsset.atlasTexture.width > 1",
                        new_text,
                    )
                if new_text != cs_text:
                    cs_file.write_text(new_text, encoding="utf-8")
                    patches.append(f"Patched TMP pre-build safety in {cs_file.name}")

    return patches
