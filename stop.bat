@echo off
chcp 65001 >nul
title 視覺化儀表板工作室 - 停止服務
echo 正在停止前後端服務...

REM 依視窗標題關閉（start.bat 開啟的兩個視窗）
taskkill /FI "WINDOWTITLE eq EDS-Backend*"  /T /F >nul 2>nul
taskkill /FI "WINDOWTITLE eq EDS-Frontend*" /T /F >nul 2>nul

REM 保險：釋放埠 8000 / 5173 上的行程
for %%p in (8000 5173) do (
  for /f "tokens=5" %%a in ('netstat -ano ^| findstr ":%%p " ^| findstr LISTENING') do (
    taskkill /PID %%a /F >nul 2>nul
  )
)

echo 已停止（若仍有殘留，請手動關閉對應視窗）。
timeout /t 2 /nobreak >nul
