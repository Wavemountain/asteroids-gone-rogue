using System;
using System.Collections.Generic;
using System.IO;
using UnityEditor;
using UnityEditor.Build.Reporting;
using UnityEngine;

namespace AsteroidsGoneRogue.EditorTools
{
    public static class StandaloneBuild
    {
        private const string Tag = "[StandaloneBuild]";
        private const string DefaultOutput = "Builds/Win64/AsteroidsGoneRogue.exe";

        [MenuItem("Tools/AGR/Build Windows x64")]
        public static void BuildWin64()
        {
            try
            {
                int exitCode = RunBuild();
                if (!Application.isBatchMode)
                {
                    return;
                }

                if (exitCode == 0)
                {
                    EditorApplication.Exit(0);
                }
                else
                {
                    EditorApplication.Exit(1);
                }
            }
            catch (Exception ex)
            {
                Debug.LogError(Tag + " exception: " + ex);
                if (Application.isBatchMode)
                {
                    EditorApplication.Exit(2);
                }
            }
        }

        private static int RunBuild()
        {
            string projectRoot = ProjectRoot();
            string outputPath = ResolveOutputPath(projectRoot);
            bool development = WantsDevelopment();
            string[] scenes = EnabledScenes();

            Debug.Log(Tag + " start");
            Debug.Log(Tag + " target " + BuildTarget.StandaloneWindows64 + " group " + BuildTargetGroup.Standalone);
            Debug.Log(Tag + " scenes (" + scenes.Length + ") " + string.Join(", ", scenes));
            Debug.Log(Tag + " output " + outputPath);

            if (scenes.Length == 0)
            {
                Debug.LogError(Tag + " no enabled scenes in EditorBuildSettings.scenes");
                return 1;
            }

            string outputFolder = Path.GetDirectoryName(outputPath);
            if (!string.IsNullOrEmpty(outputFolder))
            {
                Directory.CreateDirectory(outputFolder);
            }

            BuildPlayerOptions options = new BuildPlayerOptions();
            options.scenes = scenes;
            options.locationPathName = outputPath;
            options.target = BuildTarget.StandaloneWindows64;
            options.targetGroup = BuildTargetGroup.Standalone;
            options.options = development ? BuildOptions.Development : BuildOptions.None;

            BuildReport report = BuildPipeline.BuildPlayer(options);
            BuildSummary summary = report.summary;
            Debug.Log(
                Tag + " result " + summary.result
                + " totalSize " + summary.totalSize
                + " totalTime " + summary.totalTime
                + " totalErrors " + summary.totalErrors
                + " totalWarnings " + summary.totalWarnings);
            LogStepErrors(report);

            if (summary.result == BuildResult.Succeeded)
            {
                return 0;
            }

            Debug.LogError(Tag + " build failed: " + summary.result);
            return 1;
        }

        private static void LogStepErrors(BuildReport report)
        {
            if (report == null || report.steps == null)
            {
                return;
            }

            BuildStep[] steps = report.steps;
            for (int stepIndex = 0; stepIndex < steps.Length; stepIndex++)
            {
                BuildStepMessage[] messages = steps[stepIndex].messages;
                if (messages == null)
                {
                    continue;
                }

                for (int messageIndex = 0; messageIndex < messages.Length; messageIndex++)
                {
                    BuildStepMessage message = messages[messageIndex];
                    if (message.type != LogType.Error && message.type != LogType.Assert && message.type != LogType.Exception)
                    {
                        continue;
                    }

                    Debug.LogError(Tag + " " + message.content);
                }
            }
        }

        private static string[] EnabledScenes()
        {
            EditorBuildSettingsScene[] configured = EditorBuildSettings.scenes;
            List<string> enabled = new List<string>();
            if (configured == null)
            {
                return new string[0];
            }

            for (int sceneIndex = 0; sceneIndex < configured.Length; sceneIndex++)
            {
                EditorBuildSettingsScene scene = configured[sceneIndex];
                if (scene != null && scene.enabled)
                {
                    enabled.Add(scene.path);
                }
            }

            return enabled.ToArray();
        }

        private static string ProjectRoot()
        {
            DirectoryInfo parent = Directory.GetParent(Application.dataPath);
            if (parent == null)
            {
                throw new InvalidOperationException("Application.dataPath has no parent; cannot resolve the project root.");
            }

            return parent.FullName;
        }

        private static string ResolveOutputPath(string projectRoot)
        {
            string[] args = Environment.GetCommandLineArgs();
            for (int argIndex = 0; argIndex < args.Length - 1; argIndex++)
            {
                if (args[argIndex] != "-buildOutput")
                {
                    continue;
                }

                string given = args[argIndex + 1];
                if (string.IsNullOrEmpty(given) || given[0] == '-')
                {
                    break;
                }

                if (Path.IsPathRooted(given))
                {
                    return Path.GetFullPath(given);
                }

                return Path.GetFullPath(Path.Combine(projectRoot, given));
            }

            return Path.GetFullPath(Path.Combine(projectRoot, DefaultOutput));
        }

        private static bool WantsDevelopment()
        {
            string[] args = Environment.GetCommandLineArgs();
            for (int argIndex = 0; argIndex < args.Length; argIndex++)
            {
                if (args[argIndex] == "-development")
                {
                    return true;
                }
            }

            return false;
        }
    }
}
