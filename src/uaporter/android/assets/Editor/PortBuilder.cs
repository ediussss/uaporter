using System;
using System.IO;
using UnityEditor;
#if UNITY_2018_1_OR_NEWER
using UnityEditor.Build.Reporting;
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
            
            // Gather all active scenes
            EditorBuildSettingsScene[] scenes = EditorBuildSettings.scenes;
            string[] scenePaths = new string[scenes.Length];
            for (int i = 0; i < scenes.Length; i++)
            {
                scenePaths[i] = scenes[i].path;
            }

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

            // Gather all active scenes
            EditorBuildSettingsScene[] scenes = EditorBuildSettings.scenes;
            string[] scenePaths = new string[scenes.Length];
            for (int i = 0; i < scenes.Length; i++)
            {
                scenePaths[i] = scenes[i].path;
            }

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
    }
}
