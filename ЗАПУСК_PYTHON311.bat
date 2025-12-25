@echo off
chcp 65001 >nul
echo ========================================
echo   ЗАПУСК БОТА (PYTHON 3.11)
echo ========================================
echo.

cd /d "%~dp0"

py -3.11 --version >nul 2>&1
if errorlevel 1 (
    echo Python 3.11 не найден!
    echo Установите Python 3.11 с python.org
    pause
    exit /b 1
)

echo Запуск бота...
echo Нажмите Ctrl+C для остановки
echo.

py -3.11 main.py

if errorlevel 1 (
    echo.
    echo ОШИБКА при запуске
    pause
)


