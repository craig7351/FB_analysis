@echo off
chcp 65001 >nul
echo ========================================
echo Facebook Scraper Web UI
echo ========================================
echo.
echo 正在啟動伺服器...
echo 請在瀏覽器中訪問: http://localhost:5001
echo.
echo 按 Ctrl+C 可停止伺服器
echo ========================================
echo.

cd /d "%~dp0"
set PYTHONIOENCODING=utf-8
python app.py

pause

