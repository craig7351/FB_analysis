@echo off
chcp 65001 >nul
echo ========================================
echo 停止 Facebook Scraper 伺服器
echo ========================================
echo.

cd /d "%~dp0"

REM 查找運行在端口 5003 的進程
echo 正在查找運行在端口 5003 的進程...
for /f "tokens=5" %%a in ('netstat -ano ^| findstr :5003 ^| findstr LISTENING') do (
    set PID=%%a
    echo 找到進程 ID: %%a
    echo 正在終止進程...
    taskkill /F /PID %%a >nul 2>&1
    if errorlevel 1 (
        echo 無法終止進程 %%a，可能需要管理員權限
    ) else (
        echo 成功終止進程 %%a
    )
)

REM 等待一下讓端口釋放
timeout /t 2 /nobreak >nul

REM 檢查是否還有進程在運行
netstat -ano | findstr :5003 >nul
if errorlevel 1 (
    echo.
    echo ✅ 伺服器已成功停止
) else (
    echo.
    echo ⚠️  仍有連接在使用端口 5003，可能是 TIME_WAIT 狀態（會自動釋放）
    echo 或者需要管理員權限來終止進程
)

echo.
pause

