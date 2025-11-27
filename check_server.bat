@echo off
chcp 65001 >nul
echo ========================================
echo 檢查 Facebook Scraper 伺服器狀態
echo ========================================
echo.

cd /d "%~dp0"

REM 檢查端口 5003 是否在使用中
echo 正在檢查端口 5003 的狀態...
echo.

netstat -ano | findstr :5003 >nul
if errorlevel 1 (
    echo ✅ 端口 5003 未被使用
    echo 伺服器未運行
) else (
    echo ⚠️  端口 5003 正在使用中
    echo.
    echo 詳細連接資訊：
    netstat -ano | findstr :5003
    echo.
    
    REM 查找進程資訊
    for /f "tokens=5" %%a in ('netstat -ano ^| findstr :5003 ^| findstr LISTENING') do (
        set PID=%%a
        echo 進程 ID: %%a
        tasklist /FI "PID eq %%a" 2>nul | findstr /I python >nul
        if errorlevel 1 (
            echo 進程類型: 未知
        ) else (
            echo 進程類型: Python
            tasklist /FI "PID eq %%a" /FO LIST | findstr /I "Image Name"
        )
    )
    echo.
    echo 伺服器正在運行中
    echo 訪問地址: http://localhost:5003
)

echo.
echo ========================================
pause

