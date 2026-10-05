# Universal Unity Auto-Porter (UAPorter)

> **⚠️ EXPERIMENTAL — v0.2.0**: This project is in active development and is **far from finished**. Some features may not work correctly or may be incomplete. Use at your own risk. Bug reports and contributions are welcome!

## Version 0.2.0

Version 0.2.0 adds cross-version Unity package compatibility, durable sanitized URP/Core overrides, broader decompiler recovery, improved build diagnostics, and safe handling of rerunning existing generated projects.

Universal Unity Auto-Porter (`uaporter`) is a CLI tool designed to port desktop Unity games to **Linux / Steam Deck** (via zero-recompile runtime swap) and **Android APK** (via automated decompilation, touch control injection, and headless Unity rebuilds).

## How to Download & Install

### Option 1 — Clone & run (recommended)
```bash
git clone https://github.com/ediussss/uaporter.git
cd uaporter
```
Then launch directly — it auto-installs all dependencies on first run:
```bash
# Linux / Steam Deck / macOS
./uaporter scan /path/to/YourGame

# Windows
uaporter.bat scan C:\path\to\YourGame
```

### Option 2 — Install via pip
```bash
pip install git+https://github.com/ediussss/uaporter.git
uaporter scan /path/to/YourGame
```

### Requirements
- **Python 3.10+**
- **Linux / macOS** or **Windows**
- Android porting requires: Android SDK + JDK 17
- A free [Unity Personal license](https://unity.com/products) (only needed for games that require recompilation)
- AssetRipper — auto-downloaded on first Android port run


## Features

- **Pre-Flight Scanner:** Fast diagnostic inspection of game directory, detecting Unity engine version, scripting backend (Mono vs IL2CPP), compiled shader target platforms across loose `.assets` and packaged `data.unity3d` archives, and third-party plugins (`steam_api64.dll`, `discord_rpc.dll`, etc.).
- **Desktop Player Swap & Native Rebuilds:** Port Windows Mono games to Linux Standalone and Steam Deck (zero-recompile runtime swap or native headless rebuilds), generating automatic GameScope wrappers and `.desktop` shortcuts. Supports modern standalone player variations (`linux64_player_nondevelopment_mono`), enforces explicit native shader verification before runtime swap, validates player binaries prior to copying with automatic rollback on error, purges stale Windows asset archives (`data.unity3d`), and seamlessly falls back to full decompilation & native headless Unity builds whenever pre-compiled player runtimes or native Linux shaders are unavailable.
- **Universal Engine Support (Unity 2017–2023+):** Automated dynamic dependency resolution (`libxml2.so.2`, OpenSSL 1.1 `libssl.so.1.1` for Roslyn C# compiler), version-adaptive package manifests (Unity 2018 built-in uGUI & TMP 1.4.1, Unity 2019 TMP 2.0.0, Unity 2020–2022+ TMP 3.0.6 & 2D modules), automated resolution dialog suppression for legacy engines, and automated Linux patch for Unity Bee build system (`--stdin-canary` hang workaround).
- **Version-Adaptive Headless Builder & Teardown Resilience:** Dynamically adjusts batchmode arguments per engine version (e.g. reserving multi-worker import flags for Unity 2019.3+), purges stale `data.unity3d` archives before and after compilation so they never shadow compiled Linux `.assets`, and gracefully tolerates legacy Mono teardown signals (`SIGABRT -6` / `SIGSEGV -11`) once build artifacts are verified on disk.
- **Cross-Platform PostProcessing & ComputeShader Restoration:** Automatically remaps decompiled `PostProcessResources.asset` and scenes to authentic official package shaders and compute shaders (`com.unity.postprocessing`), restoring accurate AutoExposure, Bloom, and Ambient Occlusion without dark-screen rendering errors.
- **Unity 2019.2 Rendering Recovery:** Uses the editor-matched PostProcessing package and a safe Uber pass-through when that Unity release rejects the package's renderer variants, preventing striped or invalid full-frame output.
- **Render-Pipeline Version Matching:** URP/Core dependencies are repinned together with the matching Unity editor generation; Unity 2019.4 uses URP 7.1.8 to avoid newer API references such as `GraphicsDeviceType.PlayStation5`.
- **Unity Release-Train Matching:** Unity 2021.1 and earlier use the 11.x graphics/TMP train, while Unity 2021.2/2021.3 use URP/Core 12.1.7, TMP 3.0.9, and Post Processing 3.5.1. Stale package locks are invalidated when a compatibility version changes.
- **Render-Pipeline API Sanitization:** Older Unity editors receive targeted fixes for package APIs they do not expose, including URP contextual-menu signatures and newer graphics-device enum cases. This runs across cached URP/Core packages instead of requiring game-specific edits.
- **Dependency-Aware SRP Resolution:** URP, LWRP, HDRP, and Core packages are matched using the renderer package's declared dependency graph rather than assuming every game on one Unity editor version uses the same Core package revision.
- **Embedded SRP Recovery:** When Unity would regenerate a patched URP/Core cache, UAPorter embeds the sanitized package locally and excludes package tests/samples from player compilation. This keeps compatibility fixes active through the entire import/build cycle.
- **Local SRP Package Overrides:** Sanitized URP/Core packages are referenced through `file:` dependencies so Unity Package Manager cannot replace them with registry copies during import.
- **Universal Render Pipeline (URP 2D/3D) & Dummy Shader Sanitization:** Automatic pre-flight URP detection across Managed assemblies, ProjectSettings, and asset hierarchies. Pinned engine-matched URP packages (`com.unity.render-pipelines.universal` & `core`), automated assembly duplicate conflict resolution, GUID remapping for URP components (`Volume`, `VolumeProfile`, `UniversalRenderPipelineAsset`, `Renderer2DData`, `Bloom`), Tilemap engine MonoScripts (`Tile`, `TileBase`), package materials, and automatic transformation of AssetRipper legacy surface dummy shaders into native URP `Universal2D` / `UniversalForward` / `SRPDefaultUnlit` passes with sprite/unlit fallbacks, eliminating black-screen and invisible rendering issues across all Unity versions.
- **Layout & Developer Intent Preservation:** Strictly preserves native scene UI anchors, off-screen animated panels, and CanvasScaler parameters, ensuring animated menus, popups, and HUDs transition as designed without overlapping text or visual duplication.
- **High-Speed Quality-Preserving Asset Pipeline:** Optimizes `EditorSettings.asset` and diffuse texture imports for a 50x speedup while strictly preserving high visual fidelity for normal maps, UI sprites, and lightmaps.
- **TextMeshPro Cross-Version UI Harmonization:** Automatically detects and harmonizes split vs combined TextMeshPro alignment fields (e.g. `m_textAlignment: 65535` vs `m_HorizontalAlignment` / `m_VerticalAlignment`), ensuring speech bubbles, dialogue boxes, and UI text layout render with pixel accuracy across all engine generations.
- **Unity YAML Layout Compatibility:** Safely repairs non-finite or implausibly extreme RectTransform vectors emitted by decompilers while preserving valid anchors, pivots, offsets, and intentional positioning across Unity versions.
- **Universal Asset Reference Type Normalization (`type: 2` vs `type: 3`):** Dynamically inspects project `.meta` files and asset importers, ensuring all project-local assets located inside `Assets/` or `Packages/` (Materials `.mat`, ScriptableObjects / Native `.asset`, Animation Clips `.anim`, Animator Controllers `.controller`, Shaders, Textures, Sprites, MonoScripts) are normalized to `type: 3` (project assets). Only genuine Unity engine built-in resources (e.g. `0000000000000000f000000000000000`, `0000000000000000e000000000000000`) retain `type: 2`. Universally cures missing materials, missing textures/sprites (white boxes / untextured silhouettes), missing script behaviors, missing font assets, and runtime black screens across Unity 2017 to 2023+.
- **Decompiled Shader Graph & Material Fallback Repair:** Automatically repairs decompiled dummy shaders produced by AssetRipper (e.g. `Shader Graphs/TV`, etc.) by correcting invalid `Fallback "Hidden/Shader Graph/FallbackError"` fallbacks to standard PBR lighting (`Fallback "Standard"` or diffuse surface shading), converting `Vector` color/tint properties to `Color` so Unity deserializes and binds material `m_Colors`, and ensuring 3D dummy surface shaders receive authentic ambient/diffuse light interaction rather than rendering as pitch-black silhouettes.
- **Self-Healing Compilation Loop:** When a headless build fails, UAPorter reads the compiler errors, applies generic fixes, and retries (up to 3 attempts, keeping each failed log as `*.attemptN.log`). Missing namespaces/types (`CS0246`/`CS0234`) are matched against the original game's `Managed/` assemblies, and the defining DLL is restored automatically.
- **Offline Injected C# Pre-Flight Validation:** Automatically validates that all injected runtime and editor C# scripts (`UAPorterRuntimeCompatibility.cs`, `PortBuilder.cs`, `TouchManager.cs`, `UAPorterBuildValidator.cs`, `UAPorterScriptingDefinesInjector.cs`, `UAPorterEditorHelpers.cs`) compile cleanly against authentic Unity engine and editor assemblies (`UnityEngine.dll`, `UnityEditor.dll`, `UnityEngine.UI.dll`) using the editor's bundled Roslyn / Mono C# compiler (`csc.exe`) in under 0.5s without requiring network access or license activation. Runs pre-flight checks before headless builds, instantly catching missing namespace imports (`CS0246`), type mismatches, or syntax errors before spinning up long Unity compilation runs.
- **Decompiler Artifact Stripping (Unity 2021.2+ / Unity 6):** Removes decompiled copies of compiler- and Unity-generated types (`UnitySourceGeneratedAssemblyMonoScriptTypes_v*`, `__JobReflectionRegistrationOutput__*`, compiler-reserved attributes such as `IsReadOnlyAttribute`). The editor generates these again, so leaving them in causes `CS0101`/`CS0111`/`CS0579`/`CS8335` duplicates. Files are only deleted when every outermost type in them is generated.
- **Decompiler Tuple-Collection Repair:** Rewrites `list.Add(a, b)` to `list.Add((a, b))` for collections declared with tuple element types (e.g. `List<(EventInstance, EventReference)>`), fixing `CS1501`. It is type-aware, so `Dictionary.Add(key, value)` is never touched, and it also runs as an automatic self-heal remedy.
- **Precise Package Assembly Classification:** Only Unity-owned assemblies (`Unity.TextMeshPro*`, `Unity.Postprocessing.*`, `Unity.RenderPipelines.*`, `UnityEngine.UI`) are replaced by UPM packages. Third-party libraries with similar names (e.g. `Kino.Postprocessing.dll`) are preserved. Unity 6 projects use `com.unity.ugui@2.0.0`, which bundles TextMeshPro, instead of the deprecated standalone TMP package.
- **Universal Multi-Version Build Engine (Unity 5.x to 2023+):** Adaptive version detection supporting single-digit major versions (e.g. Unity 5.6.7f1), conditional `BuildReport` vs `string` `BuildPipeline.BuildPlayer` compilation signatures across `PortBuilder.cs` and build validators, and explicit platform initialization via `-buildTarget StandaloneLinux64` and `-buildTarget Android` batchmode flags.
- **Universal Assembly Definition (`.asmdef`) Sanitization:** Automatically detects and repairs `.asmdef` files restricted to Windows standalone, stripping restrictive platform exclusions and appending `LinuxStandalone64` and `Android` to `includePlatforms` so custom assemblies compile universally.
- **Win32 Native P/Invoke Isolation:** Transparently injects non-destructive runtime platform guards into `Awake()` and `Start()` of scripts importing `user32.dll`, `kernel32.dll`, and `shell32.dll`, eliminating fatal `DllNotFoundException` crashes on scene 0 that cause permanent black screens.
- **Dynamic Scripting Define Symbols & Startup Injection:** Synchronizes critical compiler symbols (`TMP_PRESENT`, `UNITY_POST_PROCESSING_STACK_V2`) across `PlayerSettings.asset` target groups (`Standalone`, `Android`) and injects an automated `[InitializeOnLoad]` editor startup handler (`UAPorterScriptingDefinesInjector.cs`).
- **Always Included Shaders Injection & Runtime Shader Healing:** Enforces built-in fallback shader bytecode in `GraphicsSettings.asset` (`Standard`, `UI/Default`, `Sprites/Default`) and injects real-time runtime healing for renderers with missing or error shaders.
- **Universal Render Pipeline & Graphics Settings Sanitization:** Validates `m_CustomRenderPipeline` in `GraphicsSettings.asset` and resets broken or unresolvable pipeline references to standard built-in rendering (`{fileID: 0}`) before package manifest generation, preventing render pipeline initialization crashes and runtime black screens.
- **ComputeShader Kernel Healing:** Automatically parses C# script references to `FindKernel()` and stubs missing `#pragma kernel` declarations in custom SRPs (e.g. PSX SRP), preventing unhandled `ArgumentException` failures from halting the render loop during boot.
- **Third-Party Input Plugin Cross-Platform Healing & Dual Input Harmonization:** Neutralizes Windows-specific P/Invoke dependencies and hardcoded platform branches in decompiled input plugins (e.g., Rewired `InputManager.cs`, `ExternalTools.cs`, and `alwaysUseUnityInput`). Dynamically harmonizes `activeInputHandler: 2` (Both) in `PlayerSettings.asset`, allowing both modern Input System packages and legacy `UnityEngine.Input` calls to run simultaneously without `InvalidOperationException`.
- **Compiler Resilience & Unsafe Code Support:** Automatically generates compiler response files (`csc.rsp`, `mcs.rsp`, `smcs.rsp`) with `-unsafe` and `-nowarn:0169,0649,0414` while enabling `allowUnsafeCode` in `PlayerSettings.asset`, preventing compiler crashes from decompiled fixed-size buffers or pointer operations.
- **Enhanced Runtime Failsafes (`UAPorterRuntimeCompatibility.cs`):** Automatically repairs cameras with `cullingMask == 0` or `clearFlags == Nothing` (a primary cause of blank framebuffers), injects fallback `EventSystem` components on UI scenes to prevent unclickable menus, eliminates duplicate `AudioListener` spam, catches unhandled P/Invoke exceptions, and resets corrupted `timeScale` values during scene transitions.
- **Post-Processing Shader Recovery:** Restores authentic built-in PostProcessing shaders and their complete HLSL include tree from the Unity package cache when AssetRipper exports placeholder shaders, rewriting flattened include paths and using a safe pass-through fallback when a package source is unavailable.
- **Timeline & HDRP Package Component GUID Remapping:** Universal remapping for decompiled games using Unity Timeline (`SignalEmitter`, `SignalReceiver`, `AnimationPlayableAsset`, `AnimationTrack`, `SignalTrack`, `ActivationTrack`, `ActivationPlayableAsset`, `SignalAsset`, `TimelineAsset`) and High Definition Render Pipeline (`Bloom`, `HDAdditionalLightData`, `HDAdditionalCameraData`, `HDAdditionalReflectionData`, `StaticLightingSky`, `WaterSurface`, `CustomPassVolume`, `ComputeMaterialLibrary`). Eliminates missing script references across scenes, volume profiles, and prefabs when official UPM packages are installed.
- **Universal FMOD Studio Engine Platform Sanitization:** Sanitizes decompiled `FMODStudioSettingsPlatform*.asset` configurations, preventing fatal `ArgumentNullException: Value cannot be null` in `Enum.IsDefined` (empty `OutputTypeName`) and setting `HasValue: 1` on `Plugins` and `StaticPlugins` to prevent `NullReferenceException` in `Platform.LoadStaticPlugins` and `LoadPlugins`. Dynamically heals FMOD platform properties and scene Volume references at runtime via `UAPorterRuntimeCompatibility.cs`.
- **Generalized Decompiled MonoBehaviour Null Traps Safety:** Automatically guards decompiled C# scripts against unassigned Volume profiles (`.profile.TryGet` / `.profile.Get`), unassigned materials (`.SetFloat` / `.SetColor`), and null UI canvas groups / serialized references in `Awake()`, preventing unhandled exceptions from freezing the game after the Unity logo.
- **Universal Build Scene Registration & Untitled Scene Protection:** Automatically detects all decompiled `.unity` scene files, prioritizes entry scenes (`level0`, `boot`, `splash`, `menu`, `main`), populates `ProjectSettings/EditorBuildSettings.asset` with extracted GUIDs, loads the entry scene into the editor hierarchy before compilation, and dynamically populates `BuildPlayerOptions.scenes` in `PortBuilder.cs`, eliminating the headless "Cannot build untitled scene" build abort across all Unity versions.
- **TextMeshPro Dynamic Font Asset Pre-Build Sanitization & Package Safety:** Automatically resets `m_ClearDynamicDataOnBuild: 0` and purges unlinked/deadbeef atlas texture references across all decompiled `.asset` files. Patches `TMP_PreBuildProcessor.cs` and `TMP_EditorResourceManager.cs` in package caches, and injects an `IPreprocessBuildWithReport` handler (`TMPFontSanitizer.cs`, callback order -100) using `SerializedObject` reflection, preventing fatal `MissingReferenceException` crashes during player pre-processing and editor teardown.
- **Safe Port Reruns & Seamless Re-use:** When an existing generated `ExportedProject` is detected, rerunning `port` prompts whether to delete it or rebuild cleanly; answering no smoothly proceeds with the existing decompiled assets for rapid testing and compilation without redundant extraction cycles.
- **Legacy Engine & C# 4.0 Compatibility (Unity 2017–2018.2):** Automatic selection of TextMeshPro 1.2.4 for Unity 2018.1/2018.2 (avoiding missing UnityEngine.TextCore.Glyph symbols introduced in 2018.3), universal C# 4.0 language standard compliance across all injected shims and batchmode builders, and ProjectSettings defaultCursor sanitization preventing headless NullGfxDevice segfaults.
- **Transactional Toolchain & Self-Healing Unity Management:** Downloads and extracts Unity Editors and Android modules using atomic staging (`.part` downloads and `.staging-<version>-<pid>` extraction folders), validated via ELF 64/32-bit and Windows PE header parsing, `.uaporter_install_ok` markers, and fast XZ archive integrity checks. Prevents truncated or corrupted binaries from polluting the installation tree.
- **`uaporter doctor` Diagnostic & Auto-Repair Suite:** Dedicated diagnostic utility (`uaporter doctor`) that inspects Python virtualenvs, OpenJDK 17, Android SDK API 34, AssetRipper, installed Unity Editors, and cached download archives. Detects corrupted binaries or incomplete extractions with sub-millisecond precision and provides interactive one-click repair (`--repair`) using verified local archives.
- **Decompiler LINQ ValueTuple Field Escaping & Keyword Disambiguation (CS1061 / CS1525):** Automatically repairs decompiler-emitted unnamed or keyword-colliding tuple projections in LINQ queries (e.g. `.Select((l, i) => (@light: l, @group: i / 8))` followed by `group p.light by p.@group`), escaping contextual keywords with `@` to prevent parser syntax errors and resolving missing member access definitions.
- **Universal Timeline Package Detection & Dependency Resolution:** Automatically detects Unity Timeline requirements from original game assemblies, decompiled scenes, and plugin references (e.g. Cinemachine), pinning the exact editor-matched `com.unity.timeline` version in `Packages/manifest.json` and eliminating `ArgumentException: The Assembly Unity.Timeline is referenced by Cinemachine... could not be found` player build failures.
- **Mobile Optimization:** ASTC texture compression presets and quality profiles (Flagship, Balanced, Battery Saver).

## Instant Quickstart (Zero-Setup Auto-Install)

No manual pip installation or virtual environment setup is needed! The launcher automatically initializes everything on first run.

- **On Linux / Steam Deck / macOS:**
  ```bash
  ./uaporter scan /path/to/Game
  ./uaporter port /path/to/Game -t android
  ```
- **On Windows:**
  ```cmd
  uaporter.bat scan C:\path\to\Game
  uaporter.bat port C:\path\to\Game -t android
  ```

*(If dependencies are missing, `uaporter` detects it, installs them silently in seconds, and runs your command).*

## Unity Free Personal License (10-Second Setup)

When recompiling Android APKs or games that require native shader rebuilding (e.g. DirectX-only titles), Unity requires an active free Personal license.
- **You do NOT need to install any Unity versions in Unity Hub.** UAPorter installs and manages the exact engine build versions automatically.
- **Activating your free license:**
  1. Open **Unity Hub** and sign in with any free Unity account.
  2. Click the **Gear icon (⚙️ Preferences)** in the top-left.
  3. Select **Licenses** in the left menu.
  4. Click **Add** -> **Get a free Personal license** -> **Agree and get Personal edition license**.
- That's it! UAPorter will automatically detect your free license session and proceed with compilation.

## Running Tests
```bash
pytest tests/ -v
```
