@echo off
chcp 65001 >nul
setlocal
title 視覺化儀表板工作室 - 安裝與啟動
pushd "%~dp0"

echo ============================================================
echo   視覺化儀表板工作室 (Visual Dashboard Studio)
echo   環境檢測 - 自動安裝 - 啟動
echo ============================================================
echo.

REM ---------- 檢查 Python ----------
where python >nul 2>nul
if errorlevel 1 (
  echo [錯誤] 找不到 Python。請先安裝 Python 3.11+ 並勾選 "Add to PATH"。
  echo        下載: https://www.python.org/downloads/
  goto :fail
)
for /f "delims=" %%v in ('python --version 2^>^&1') do echo [OK] 偵測到 %%v

REM ---------- 檢查 Node.js ----------
where node >nul 2>nul
if errorlevel 1 (
  echo [錯誤] 找不到 Node.js。請先安裝 Node.js 18+ 並加入 PATH。
  echo        下載: https://nodejs.org/
  goto :fail
)
for /f "delims=" %%v in ('node --version 2^>^&1') do echo [OK] 偵測到 Node.js %%v
echo.

REM ---------- [1/4] 後端虛擬環境與依賴 ----------
echo [1/4] 檢查後端虛擬環境 (backend\venv)...
if not exist "backend\venv\Scripts\python.exe" (
  echo       尚未建立，正在建立 venv 並安裝後端依賴（初次較久，請耐心等候）...
  python -m venv "backend\venv" || goto :fail_venv
  "backend\venv\Scripts\python.exe" -m pip install --upgrade pip
  "backend\venv\Scripts\python.exe" -m pip install -r "backend\requirements.txt" || goto :fail_pip
  echo       後端依賴安裝完成。
) else (
  echo       已存在，略過安裝。
)
echo.

REM ---------- [2/4] 後端 .env ----------
echo [2/4] 檢查後端 .env...
if not exist "backend\.env" (
  copy "backend\.env.example" "backend\.env" >nul
  echo       已由範本建立 backend\.env。
  echo       [提醒] 請開啟 backend\.env 填入你的 GOOGLE_API_KEY，
  echo              未填仍可上傳/解析/瀏覽介面，但「對話出圖」會提示需要金鑰。
) else (
  echo       已存在，略過。
)
echo.

REM ---------- [3/4] 前端依賴 ----------
echo [3/4] 檢查前端依賴 (frontend\node_modules)...
if not exist "frontend\node_modules" (
  echo       尚未安裝，正在執行 npm install（初次較久，請耐心等候）...
  pushd "frontend"
  call npm install || (popd & goto :fail_npm)
  popd
  echo       前端依賴安裝完成。
) else (
  echo       已存在，略過安裝。
)
echo.

REM ---------- [4/4] 啟動服務 ----------
echo [4/4] 啟動後端 (8000) 與前端 (5173)...
start "EDS-Backend"  /D "%~dp0backend"  cmd /k venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8000
start "EDS-Frontend" /D "%~dp0frontend" cmd /k npm run dev -- --port 5173 --strictPort

echo.
echo 等待服務啟動中...
timeout /t 8 /nobreak >nul
start "" http://localhost:5173

echo.
echo ============================================================
echo   已啟動：
echo     前端 (開這個)  http://localhost:5173
echo     後端 API       http://localhost:8000  (/docs 有 Swagger)
echo   停止服務：關閉那兩個新開的 EDS-Backend / EDS-Frontend 視窗，
echo             或執行 stop.bat。
echo ============================================================
echo.
popd
endlocal
exit /b 0

:fail_venv
echo [錯誤] 建立 Python 虛擬環境失敗。
goto :fail
:fail_pip
echo [錯誤] 後端依賴安裝失敗，請檢查網路或 Python 版本 (需 3.11+)。
goto :fail
:fail_npm
echo [錯誤] 前端依賴安裝失敗，請檢查網路或 Node.js 版本 (需 18+)。
goto :fail
:fail
echo.
echo 安裝/啟動未完成。請依上方訊息處理後重新執行 start.bat。
popd
endlocal
pause
exit /b 1
