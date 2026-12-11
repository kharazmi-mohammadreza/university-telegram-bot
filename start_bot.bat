@echo off
chcp 65001 >nul
title University Smart Helpdesk Bot (Telegram)

setlocal

set "BOT_DIR=%~dp0"
cd /d "%BOT_DIR%"

:: Use Python 3.12 (pre-installed with dependencies)
set "PYTHON=%USERPROFILE%\AppData\Local\Programs\Python\Python312\python.exe"

:: Check for .env file
if not exist ".env" (
    echo [ERROR] File .env nashel. Lotfan avval .env ra sakht konid va BOT_TOKEN ra vizhe konid.
    echo.
    echo Baraye rahnamaei, be .env.example nazar konid.
    pause
    exit /b 1
)

echo [*] Barresi dependencies...
"%PYTHON%" -c "import aiogram, aiosqlite, docx, openpyxl" >nul 2>&1
if errorlevel 1 (
    echo [*] Dependencies nashel. Dar hali ke nasi ast...
    "%PYTHON%" -m pip install -r requirements.txt
    if errorlevel 1 (
        echo [ERROR] Install shodan nashel.
        pause
        exit /b 1
    )
)

echo [*] Shoroo-e University Smart Helpdesk Bot (Telegram)...
echo [*] Baraye toqif, Ctrl+C ra feshar dahid.
echo.

set "PYTHONPATH=%BOT_DIR%"
"%PYTHON%" -m app.main

endlocal
pause

