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
            PlayerSettings.Android.targetArchitectures = AndroidArchitecture.ARM64;
#endif
            PlayerSettings.Android.minSdkVersion = AndroidSdkVersions.AndroidApiLevel24; // Android 7.0+
            
            TMPFontSanitizer.SanitizeFonts();
            string[] scenePaths = ResolveBuildScenes();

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

            TMPFontSanitizer.SanitizeFonts();
            string[] scenePaths = ResolveBuildScenes();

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
