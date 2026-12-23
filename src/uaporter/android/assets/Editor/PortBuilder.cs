using System;
using System.Collections.Generic;
using System.IO;
using System.Text.RegularExpressions;
using UnityEditor;
#if UNITY_2018_1_OR_NEWER
using UnityEditor.Build;
using UnityEditor.Build.Reporting;
#endif
#if UNITY_5_3_OR_NEWER
using UnityEditor.SceneManagement;
#endif
using UnityEngine;
using UnityEngine.Rendering;

namespace UAPorter.Editor
{
    /// <summary>
    /// Headless Android APK Builder executed via Unity batchmode.
    /// </summary>
    public static class PortBuilder
    {
        public static void BuildAndroid()
        {
            string[] args = Environment.GetCommandLineArgs();
            string outputPath = "build/out.apk";

            for (int i = 0; i < args.Length - 1; i++)
            {
                if (args[i] == "-apkOutput")
                {
                    outputPath = args[i + 1];
                    break;
                }
            }

            Directory.CreateDirectory(Path.GetDirectoryName(outputPath) ?? "build");

            UnityEngine.Debug.Log(string.Format("[UAPorter] Starting Headless Android Build -> {0}", outputPath));

            // Configure PlayerSettings for Android
#if UNITY_2018_3_OR_NEWER
            EditorUserBuildSettings.buildAppBundle = false;
#endif
            EditorUserBuildSettings.androidBuildSubtarget = MobileTextureSubtarget.Generic;
            EditorUserBuildSettings.androidBuildSystem = AndroidBuildSystem.Gradle;

#if UNITY_2018_1_OR_NEWER
            // Mono on Android only supports ARMv7 (32-bit); ARM64 strictly requires IL2CPP.
            ScriptingImplementation androidBackend = PlayerSettings.GetScriptingBackend(BuildTargetGroup.Android);
            if (androidBackend == ScriptingImplementation.IL2CPP)
            {
                PlayerSettings.Android.targetArchitectures = AndroidArchitecture.ARM64;
            }
            else
            {
                PlayerSettings.SetScriptingBackend(BuildTargetGroup.Android, ScriptingImplementation.Mono2x);
                PlayerSettings.Android.targetArchitectures = AndroidArchitecture.ARMv7;
                UnityEngine.Debug.Log("[UAPorter] Android Mono backend detected; targeting ARMv7 (ARM64 requires IL2CPP).");
            }
#endif
#if UNITY_5_6_OR_NEWER
            PlayerSettings.Android.minSdkVersion = AndroidSdkVersions.AndroidApiLevel24; // Android 7.0+
#else
            PlayerSettings.Android.minSdkVersion = AndroidSdkVersions.AndroidApiLevel21;
#endif
#if UNITY_2018_1_OR_NEWER
            PlayerSettings.Android.targetSdkVersion = AndroidSdkVersions.AndroidApiLevelAuto;
#endif
#if UNITY_5_5_OR_NEWER
            PlayerSettings.SetUseDefaultGraphicsAPIs(BuildTarget.Android, false);
            PlayerSettings.SetGraphicsAPIs(BuildTarget.Android, new GraphicsDeviceType[] {
                GraphicsDeviceType.OpenGLES3,
                GraphicsDeviceType.Vulkan
            });
#endif
            
            TMPFontSanitizer.SanitizeFonts();
            SanitizeFMODSettings();
            string[] scenePaths = ResolveBuildScenes();
            SanitizeMissingComponentReferences(scenePaths);

            BuildPlayerOptions buildOptions = new BuildPlayerOptions
            {
                scenes = scenePaths,
                locationPathName = outputPath,
                target = BuildTarget.Android,
                options = BuildOptions.None
            };

#if UNITY_2018_1_OR_NEWER
            BuildReport report = BuildPipeline.BuildPlayer(buildOptions);
            BuildSummary summary = report.summary;

            if (summary.result == BuildResult.Succeeded)
            {
                UnityEngine.Debug.Log(string.Format("[UAPorter] Android Build Succeeded: {0} bytes", summary.totalSize));
                EditorApplication.Exit(0);
            }
            else
            {
                UnityEngine.Debug.LogError(string.Format("[UAPorter] Android Build Failed with {0} errors!", summary.totalErrors));
                EditorApplication.Exit(1);
            }
#else
            string error = BuildPipeline.BuildPlayer(buildOptions);
            if (string.IsNullOrEmpty(error))
            {
                UnityEngine.Debug.Log("[UAPorter] Android Build Succeeded");
                EditorApplication.Exit(0);
            }
            else
            {
                UnityEngine.Debug.LogError(string.Format("[UAPorter] Android Build Failed: {0}", error));
                EditorApplication.Exit(1);
            }
#endif
        }

        public static void BuildLinux()
        {
            string[] args = Environment.GetCommandLineArgs();
            string outputPath = "build/out.x86_64";

            for (int i = 0; i < args.Length - 1; i++)
            {
                if (args[i] == "-linuxOutput" || args[i] == "-customBuildPath")
                {
                    outputPath = args[i + 1];
                    break;
                }
            }

            Directory.CreateDirectory(Path.GetDirectoryName(outputPath) ?? "build");

            UnityEngine.Debug.Log(string.Format("[UAPorter] Starting Headless Linux Standalone Build -> {0}", outputPath));

#if UNITY_5_5_OR_NEWER
            PlayerSettings.SetUseDefaultGraphicsAPIs(BuildTarget.StandaloneLinux64, false);
            PlayerSettings.SetGraphicsAPIs(BuildTarget.StandaloneLinux64, new GraphicsDeviceType[] {
                GraphicsDeviceType.OpenGLCore,
                GraphicsDeviceType.Vulkan
            });
#endif

            TMPFontSanitizer.SanitizeFonts();
            SanitizeFMODSettings();
            string[] scenePaths = ResolveBuildScenes();
            SanitizeMissingComponentReferences(scenePaths);

            BuildPlayerOptions buildOptions = new BuildPlayerOptions
            {
                scenes = scenePaths,
                locationPathName = outputPath,
                target = BuildTarget.StandaloneLinux64,
                options = BuildOptions.None
            };

#if UNITY_2018_1_OR_NEWER
            BuildReport report = BuildPipeline.BuildPlayer(buildOptions);
            BuildSummary summary = report.summary;

            if (summary.result == BuildResult.Succeeded)
            {
                UnityEngine.Debug.Log(string.Format("[UAPorter] Linux Build Succeeded: {0} bytes", summary.totalSize));
                EditorApplication.Exit(0);
            }
            else
            {
                UnityEngine.Debug.LogError(string.Format("[UAPorter] Linux Build Failed with {0} errors!", summary.totalErrors));
                EditorApplication.Exit(1);
            }
#else
            string error = BuildPipeline.BuildPlayer(buildOptions);
            if (string.IsNullOrEmpty(error))
            {
                UnityEngine.Debug.Log("[UAPorter] Linux Build Succeeded");
                EditorApplication.Exit(0);
            }
            else
            {
                UnityEngine.Debug.LogError(string.Format("[UAPorter] Linux Build Failed: {0}", error));
                EditorApplication.Exit(1);
            }
#endif
        }

        private static string[] ResolveBuildScenes()
        {
            List<string> activeScenes = new List<string>();
            if (EditorBuildSettings.scenes != null)
            {
                for (int i = 0; i < EditorBuildSettings.scenes.Length; i++)
                {
                    EditorBuildSettingsScene s = EditorBuildSettings.scenes[i];
                    if (s != null && s.enabled && !string.IsNullOrEmpty(s.path) && File.Exists(s.path))
                    {
                        activeScenes.Add(s.path);
                    }
                }
            }

            if (activeScenes.Count == 0)
            {
                string[] guids = AssetDatabase.FindAssets("t:Scene");
                List<string> discovered = new List<string>();
                for (int i = 0; i < guids.Length; i++)
                {
                    string p = AssetDatabase.GUIDToAssetPath(guids[i]);
                    if (!string.IsNullOrEmpty(p) && p.StartsWith("Assets/") && p.EndsWith(".unity") && File.Exists(p))
                    {
                        discovered.Add(p);
                    }
                }

                discovered.Sort(CompareScenes);

                if (discovered.Count > 0)
                {
                    EditorBuildSettingsScene[] newScenes = new EditorBuildSettingsScene[discovered.Count];
                    for (int i = 0; i < discovered.Count; i++)
                    {
                        newScenes[i] = new EditorBuildSettingsScene(discovered[i], true);
                        activeScenes.Add(discovered[i]);
                    }
                    EditorBuildSettings.scenes = newScenes;
                    UnityEngine.Debug.Log(string.Format("[UAPorter] Auto-registered {0} scenes into EditorBuildSettings: {1}",
                        activeScenes.Count, string.Join(", ", activeScenes.ToArray())));
                }
            }

            if (activeScenes.Count > 0)
            {
                try
                {
#if UNITY_5_3_OR_NEWER
                    EditorSceneManager.OpenScene(activeScenes[0]);
#else
                    EditorApplication.OpenScene(activeScenes[0]);
#endif
                }
                catch (Exception ex)
                {
                    UnityEngine.Debug.LogWarning("[UAPorter] Could not open entry scene: " + ex.Message);
                }
            }

            return activeScenes.ToArray();
        }

        private static int CompareScenes(string a, string b)
        {
            int scoreA = GetSceneScore(a);
            int scoreB = GetSceneScore(b);
            if (scoreA != scoreB) return scoreA.CompareTo(scoreB);
            return string.Compare(a, b, StringComparison.OrdinalIgnoreCase);
        }

        private static int GetSceneScore(string path)
        {
            string name = Path.GetFileNameWithoutExtension(path).ToLowerInvariant();
            if (name == "level0" || name == "scene0" || name == "0") return 0;
            if (name.Contains("boot") || name.Contains("init")) return 1;
            if (name.Contains("splash") || name.Contains("intro")) return 2;
            if (name.Contains("title") || name.Contains("menu") || name.Contains("start")) return 3;
            if (name.Contains("main")) return 4;
            Match m = Regex.Match(name, @"^(?:level|scene)?(\d+)$", RegexOptions.IgnoreCase);
            if (m.Success)
            {
                int num;
                if (int.TryParse(m.Groups[1].Value, out num))
                {
                    return 10 + num;
                }
            }
            return 1000;
        }

        private static void SanitizeMissingComponentReferences(string[] scenePaths)
        {
            if (scenePaths == null || scenePaths.Length == 0) return;
            try
            {
                for (int i = 0; i < scenePaths.Length; i++)
                {
                    string scenePath = scenePaths[i];
                    if (string.IsNullOrEmpty(scenePath) || !File.Exists(scenePath)) continue;

#if UNITY_5_3_OR_NEWER
                    UnityEditor.SceneManagement.EditorSceneManager.OpenScene(
                        scenePath,
                        UnityEditor.SceneManagement.OpenSceneMode.Single
                    );

                    bool sceneModified = false;
                    GameObject[] rootObjects = UnityEngine.SceneManagement.SceneManager.GetActiveScene().GetRootGameObjects();

                    for (int r = 0; r < rootObjects.Length; r++)
                    {
                        GameObject root = rootObjects[r];
                        if (root == null) continue;

                        // 1. Ensure any GameObject with HDAdditionalLightData has a valid Light component
                        Component[] allComponents = root.GetComponentsInChildren<Component>(true);
                        for (int c = 0; c < allComponents.Length; c++)
                        {
                            Component comp = allComponents[c];
                            if (comp == null) continue;
                            string compName = comp.GetType().Name;
                            if (compName == "HDAdditionalLightData" || compName == "UniversalAdditionalLightData")
                            {
                                GameObject go = comp.gameObject;
                                if (go.GetComponent<Light>() == null)
                                {
                                    Light l = go.AddComponent<Light>();
                                    l.type = LightType.Point;
                                    l.intensity = 1.0f;
                                    sceneModified = true;
                                }
                            }
                        }

                        // 2. Resolve missing/null serialized Light references on MonoBehaviours
                        MonoBehaviour[] behaviours = root.GetComponentsInChildren<MonoBehaviour>(true);
                        for (int b = 0; b < behaviours.Length; b++)
                        {
                            MonoBehaviour mb = behaviours[b];
                            if (mb == null) continue;

                            SerializedObject so = new SerializedObject(mb);
                            SerializedProperty prop = so.GetIterator();
                            bool objModified = false;

                            while (prop.NextVisible(true))
                            {
                                if (prop.propertyType == SerializedPropertyType.ObjectReference && prop.objectReferenceValue == null)
                                {
                                    string propName = prop.name.ToLower();
                                    string propType = prop.type;
                                    if (propType.IndexOf("Light", StringComparison.OrdinalIgnoreCase) >= 0 ||
                                        propName.IndexOf("light", StringComparison.OrdinalIgnoreCase) >= 0)
                                    {
                                        Light l = mb.GetComponent<Light>();
                                        if (l == null)
                                        {
                                            l = mb.GetComponentInChildren<Light>(true);
                                        }
                                        if (l == null)
                                        {
                                            l = mb.gameObject.AddComponent<Light>();
                                            l.intensity = 1.0f;
                                        }
                                        prop.objectReferenceValue = l;
                                        objModified = true;
                                    }
                                }
                            }

                            if (objModified)
                            {
                                so.ApplyModifiedPropertiesWithoutUndo();
                                sceneModified = true;
                            }
                        }
                    }

                    if (sceneModified)
                    {
                        UnityEditor.SceneManagement.EditorSceneManager.SaveScene(
                            UnityEngine.SceneManagement.SceneManager.GetActiveScene()
                        );
                        UnityEngine.Debug.Log(string.Format("[UAPorter] Healed missing component references in scene: {0}", scenePath));
                    }
#endif
                }
            }
            catch (Exception ex)
            {
                UnityEngine.Debug.LogWarning(string.Format("[UAPorter] Scene reference healing warning: {0}", ex.Message));
            }
        }

        private static void SanitizeFMODSettings()
        {
            try
            {
                UnityEngine.Object settings = Resources.Load("FMODStudioSettings");
                if (settings == null) return;

                SerializedObject so = new SerializedObject(settings);
                SerializedProperty hasPlatProp = so.FindProperty("HasPlatforms");
                if (hasPlatProp != null) hasPlatProp.boolValue = true;

                SerializedProperty platProp = so.FindProperty("Platforms");
                SerializedProperty defPlatProp = so.FindProperty("DefaultPlatform");
                SerializedProperty piePlatProp = so.FindProperty("PlayInEditorPlatform");

                string[] platAssets = AssetDatabase.FindAssets("t:FMODUnity.Platform");
                if (platAssets == null || platAssets.Length == 0)
                {
                    platAssets = AssetDatabase.FindAssets("FMODStudioSettingsPlatform");
                }

                if (platAssets != null && platAssets.Length > 0)
                {
                    bool needsRepopulate = (platProp != null && platProp.arraySize == 0);
                    if (platProp != null && !needsRepopulate)
                    {
                        for (int i = 0; i < platProp.arraySize; i++)
                        {
                            if (platProp.GetArrayElementAtIndex(i).objectReferenceValue == null)
                            {
                                needsRepopulate = true;
                                break;
                            }
                        }
                    }

                    if (needsRepopulate && platProp != null)
                    {
                        platProp.ClearArray();
                        for (int i = 0; i < platAssets.Length; i++)
                        {
                            string p = AssetDatabase.GUIDToAssetPath(platAssets[i]);
                            UnityEngine.Object obj = AssetDatabase.LoadAssetAtPath<UnityEngine.Object>(p);
                            if (obj != null)
                            {
                                int idx = platProp.arraySize;
                                platProp.InsertArrayElementAtIndex(idx);
                                platProp.GetArrayElementAtIndex(idx).objectReferenceValue = obj;
                            }
                        }
                    }

                    for (int i = 0; i < platAssets.Length; i++)
                    {
                        string p = AssetDatabase.GUIDToAssetPath(platAssets[i]);
                        UnityEngine.Object obj = AssetDatabase.LoadAssetAtPath<UnityEngine.Object>(p);
                        if (obj != null)
                        {
                            SerializedObject platSO = new SerializedObject(obj);
                            SerializedProperty outTypeProp = platSO.FindProperty("OutputTypeName");
                            if (outTypeProp != null && string.IsNullOrEmpty(outTypeProp.stringValue))
                            {
                                outTypeProp.stringValue = "AUTODETECT";
                                platSO.ApplyModifiedPropertiesWithoutUndo();
                                EditorUtility.SetDirty(obj);
                            }

                            SerializedProperty staticPlatProp = platSO.FindProperty("StaticPlugins.HasValue");
                            if (staticPlatProp != null && !staticPlatProp.boolValue)
                            {
                                staticPlatProp.boolValue = true;
                                platSO.ApplyModifiedPropertiesWithoutUndo();
                                EditorUtility.SetDirty(obj);
                            }
                            SerializedProperty dynamicPlatProp = platSO.FindProperty("Plugins.HasValue");
                            if (dynamicPlatProp != null && !dynamicPlatProp.boolValue)
                            {
                                dynamicPlatProp.boolValue = true;
                                platSO.ApplyModifiedPropertiesWithoutUndo();
                                EditorUtility.SetDirty(obj);
                            }

                            string typeName = obj.GetType().Name;
                            if (typeName == "PlatformDefault" && defPlatProp != null && defPlatProp.objectReferenceValue == null)
                            {
                                defPlatProp.objectReferenceValue = obj;
                            }
                            else if (typeName == "PlatformPlayInEditor" && piePlatProp != null && piePlatProp.objectReferenceValue == null)
                            {
                                piePlatProp.objectReferenceValue = obj;
                            }
                        }
                    }

                    if (defPlatProp != null && defPlatProp.objectReferenceValue == null && platProp != null && platProp.arraySize > 0)
                    {
                        for (int i = 0; i < platProp.arraySize; i++)
                        {
                            UnityEngine.Object cand = platProp.GetArrayElementAtIndex(i).objectReferenceValue;
                            if (cand != null)
                            {
                                defPlatProp.objectReferenceValue = cand;
                                break;
                            }
                        }
                    }
                }

                so.ApplyModifiedPropertiesWithoutUndo();
                EditorUtility.SetDirty(settings);
                AssetDatabase.SaveAssets();
                UnityEngine.Debug.Log("[UAPorter] SanitizeFMODSettings completed successfully.");
            }
            catch (Exception ex)
            {
                UnityEngine.Debug.LogWarning("[UAPorter] SanitizeFMODSettings warning: " + ex.Message);
            }
        }
    }

#if UNITY_2018_1_OR_NEWER
    [InitializeOnLoad]
    public class TMPFontSanitizer : IPreprocessBuildWithReport
    {
        public int callbackOrder { get { return -100; } }

        static TMPFontSanitizer()
        {
            SanitizeFonts();
        }

        public void OnPreprocessBuild(BuildReport report)
        {
            SanitizeFonts();
        }

        public static void SanitizeFonts()
        {
            try
            {
                string[] guids = AssetDatabase.FindAssets("t:TMP_FontAsset");
                for (int i = 0; i < guids.Length; i++)
                {
                    string path = AssetDatabase.GUIDToAssetPath(guids[i]);
                    if (string.IsNullOrEmpty(path)) continue;

                    UnityEngine.Object fontObj = AssetDatabase.LoadAssetAtPath<UnityEngine.Object>(path);
                    if (fontObj == null) continue;

                    SerializedObject so = new SerializedObject(fontObj);
                    SerializedProperty clearProp = so.FindProperty("m_ClearDynamicDataOnBuild");
                    if (clearProp != null && clearProp.boolValue)
                    {
                        clearProp.boolValue = false;
                        so.ApplyModifiedPropertiesWithoutUndo();
                    }
                }
            }
            catch (Exception ex)
            {
                UnityEngine.Debug.LogWarning("[UAPorter] TMPFontSanitizer caught: " + ex.Message);
            }
        }
    }
#else
    public static class TMPFontSanitizer
    {
        public static void SanitizeFonts()
        {
        }
    }
#endif
}
