@echo off
chcp 65001 >nul
rem ============================================================
rem  Fast Downloader Helper - 安装原生桥接（Native Messaging Host）
rem  让扩展点「桌面版」时直接下载到 fast-downloader/downloads，
rem  不需要打开桌面程序。
rem ============================================================
setlocal

set "BASE=%~dp0.."
set "HOST_DIR=%LOCALAPPDATA%\FastDownloaderNativeHost"
set "MANIFEST=%HOST_DIR%\com.fast_downloader.helper.json"

echo.
echo  Fast Downloader Helper - 原生桥接安装
echo  ==========================================
echo.

rem ---- 1. 获取扩展 ID ----
echo  第 1 步：获取扩展 ID
echo  请在浏览器扩展 popup 里点「复制 ID」，然后把 ID 粘贴到这里：
echo.
set /p EXT_ID=扩展 ID: 
if "%EXT_ID%"=="" (
  echo  [错误] 扩展 ID 不能为空
  pause
  exit /b 1
)

rem ---- 2. 生成 manifest ----
echo.
echo  第 2 步：写入 manifest 到 %MANIFEST%
if not exist "%HOST_DIR%" mkdir "%HOST_DIR%"
(
  echo {
  echo   "name": "com.fast_downloader.helper",
  echo   "description": "Fast Downloader Helper native host - download videos to the desktop app folder without opening it",
  echo   "path": "%BASE%\extension\native_host.cmd",
  echo   "type": "stdio",
  echo   "allowed_origins": ["chrome-extension://%EXT_ID%/"]
  echo }
) > "%MANIFEST%"
echo  [OK] manifest 已生成

rem ---- 3. 写注册表（Chrome + Edge）----
echo.
echo  第 3 步：注册到 Chrome 和 Edge
reg add "HKCU\Software\Google\Chrome\NativeMessagingHosts\com.fast_downloader.helper" /ve /t REG_SZ /d "%MANIFEST%" /f >nul
reg add "HKCU\Software\Microsoft\Edge\NativeMessagingHosts\com.fast_downloader.helper" /ve /t REG_SZ /d "%MANIFEST%" /f >nul
echo  [OK] 注册表已写入（Chrome + Edge）

rem ---- 4. 自测 ----
echo.
echo  第 4 步：自测桥接（发送测试消息）
echo  {"url":"ping"} > "%TEMP%\fdl_test_in.bin"
node "%BASE%\extension\native_host.js" < "%TEMP%\fdl_test_in.bin" 2>nul >nul
if %errorlevel%==0 (
  echo  [OK] 桥接可执行
) else (
  echo  [警告] 桥接脚本未能自测（不影响，可能是 node 路径问题）
)

echo.
echo  ==========================================
echo  安装完成！
echo  - 浏览器里点扩展的「桌面版」按钮即可直接下载到：
echo    %BASE%\downloads
echo  - 如果没生效，请重启浏览器再试
echo  ==========================================
pause
