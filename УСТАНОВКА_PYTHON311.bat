@echo off
chcp 65001 >nul
echo ========================================
echo   УСТАНОВКА ДЛЯ PYTHON 3.11
echo ========================================
echo.

cd /d "%~dp0"

echo Проверка Python 3.11...
py -3.11 --version >nul 2>&1
if errorlevel 1 (
    echo.
    echo ========================================
    echo   PYTHON 3.11 НЕ НАЙДЕН
    echo ========================================
    echo.
    echo Установите Python 3.11:
    echo https://www.python.org/downloads/release/python-3110/
    echo.
    echo При установке отметьте "Add Python to PATH"
    echo.
    pause
    exit /b 1
)

echo Python 3.11 найден!
echo.

echo Обновление pip...
py -3.11 -m pip install --upgrade pip --quiet

echo.
echo Установка библиотек...
echo.

echo [1/5] aiohttp...
py -3.11 -m pip install aiohttp
if errorlevel 1 (
    echo ОШИБКА при установке aiohttp
    pause
    exit /b 1
)

echo [2/5] aiogram...
py -3.11 -m pip install aiogram==2.25.2
if errorlevel 1 (
    echo ОШИБКА при установке aiogram
    pause
    exit /b 1
)

echo [3/5] aiosqlite...
py -3.11 -m pip install aiosqlite==0.19.0

echo [4/5] python-dotenv...
py -3.11 -m pip install python-dotenv==1.0.0

echo [5/5] aiofiles...
py -3.11 -m pip install aiofiles==23.1.0

echo.
echo ========================================
echo   УСТАНОВКА ЗАВЕРШЕНА!
echo ========================================
echo.
echo Теперь запускайте бота командой:
echo   py -3.11 main.py
echo.
echo (Сначала переименуйте main_v2.py в main.py)
echo.
pause


