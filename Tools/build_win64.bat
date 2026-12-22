@echo off
setlocal
rem Unity 6000.6.0f1: EditorApplication.Exit sets the process code (0 succeeded,
rem 1 build failed, 2 exception) and -quit does not replace that code with 0.
rem -quit stays so the editor still closes if BuildWin64 never runs.
if not defined UNITY_EXE set "UNITY_EXE=C:\Program Files\Unity\Hub\Editor\6000.6.0f1\Editor\Unity.exe"
cd /d "%~dp0.."
if not exist "Builds" mkdir "Builds"
"%UNITY_EXE%" -batchmode -nographics -quit -projectPath "%CD%" -buildTarget Win64 -executeMethod AsteroidsGoneRogue.EditorTools.StandaloneBuild.BuildWin64 -logFile Builds\build_win64.log
set "EXITCODE=%ERRORLEVEL%"
echo Exit code: %EXITCODE%
exit /b %EXITCODE%
