@echo off
chcp 65001 >nul
echo ========================================
echo   ФИНАЛЬНОЕ РЕШЕНИЕ ПРОБЛЕМЫ C++
echo ========================================
echo.

cd /d "%~dp0"

python --version >nul 2>&1
if errorlevel 1 (
    py --version >nul 2>&1
    if errorlevel 1 (
        echo Python не найден!
        pause
        exit /b 1
    )
    set PYTHON_CMD=py
) else (
    set PYTHON_CMD=python
)

echo Python найден!
echo.

echo ========================================
echo   ВАРИАНТ 1: Попытка установить готовые пакеты
echo ========================================
echo.

echo Установка aiohttp (только готовые пакеты)...
%PYTHON_CMD% -m pip install --only-binary :all: --prefer-binary aiohttp
if errorlevel 1 (
    echo.
    echo ========================================
    echo   ВАРИАНТ 1 НЕ СРАБОТАЛ
    echo ========================================
    echo.
    echo Для Python 3.14 нет готовых пакетов aiohttp
    echo.
    echo ========================================
    echo   РЕШЕНИЕ: Установить C++ Build Tools
    echo ========================================
    echo.
    echo 1. Откройте в браузере:
    echo    https://visualstudio.microsoft.com/visual-cpp-build-tools/
    echo.
    echo 2. Скачайте "Build Tools for Visual Studio"
    echo.
    echo 3. При установке выберите:
    echo    - C++ build tools
    echo    - Windows 10/11 SDK
    echo.
    echo 4. После установки перезагрузите компьютер
    echo.
    echo 5. Запустите этот скрипт снова
    echo.
    echo ========================================
    echo   АЛЬТЕРНАТИВА: Использовать Python 3.11
    echo ========================================
    echo.
    echo Установите Python 3.11 с python.org
    echo (для него есть готовые пакеты)
    echo.
    pause
    exit /b 1
)

echo ✓ aiohttp установлен!
echo.

echo Установка остальных библиотек...
%PYTHON_CMD% -m pip install aiogram==2.25.2
%PYTHON_CMD% -m pip install aiosqlite==0.19.0
%PYTHON_CMD% -m pip install python-dotenv==1.0.0
%PYTHON_CMD% -m pip install aiofiles==23.1.0

echo.
echo ========================================
echo   УСТАНОВКА ЗАВЕРШЕНА!
echo ========================================
echo.
pause


