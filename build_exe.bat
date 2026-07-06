@echo off
chcp 65001 >nul
title 打包 VisualDashboardStudio.exe
pushd "%~dp0"

echo ============================================================
echo   打包單一 exe（前端 + 後端）
echo ============================================================

echo [1/3] 建置前端 (npm run build)...
pushd frontend
if not exist node_modules ( call npm install )
call npm run build
if errorlevel 1 ( popd & echo [錯誤] 前端建置失敗 & pause & exit /b 1 )
popd

echo [2/3] 準備 Python 與 PyInstaller...
pushd backend
set "PY=python"
if exist "venv\Scripts\python.exe" set "PY=venv\Scripts\python.exe"
"%PY%" -m pip install --quiet pyinstaller
if errorlevel 1 ( popd & echo [錯誤] PyInstaller 安裝失敗 & pause & exit /b 1 )

echo [3/3] 打包中（首次較久，含 markitdown/onnx 等，請耐心等候）...
"%PY%" -m PyInstaller --noconfirm --clean --distpath "%~dp0dist_exe" --workpath "%~dp0build_exe" VisualDashboardStudio.spec
if errorlevel 1 ( popd & echo [錯誤] 打包失敗 & pause & exit /b 1 )
popd

echo.
echo ============================================================
echo   完成！exe 位於： dist_exe\VisualDashboardStudio.exe
echo   - 雙擊即可啟動（首次啟動較慢，會自動開瀏覽器）
echo   - .env 會建立在 exe 旁；可用介面「API 設定」填金鑰
echo ============================================================
popd
pause
