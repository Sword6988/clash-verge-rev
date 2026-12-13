@echo off
setlocal
set "HERE=%~dp0"

rem Optional: use the WebView2 runtime shipped in this folder instead of the
rem system one. Harmless if the folder is missing.
if exist "%HERE%webview2" set "WEBVIEW2_BROWSER_EXECUTABLE_FOLDER=%HERE%webview2"

start "" "%HERE%clash-verge.exe"
exit /b 0
