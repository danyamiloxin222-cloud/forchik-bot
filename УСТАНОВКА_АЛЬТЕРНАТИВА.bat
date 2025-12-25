@echo off
chcp 65001 >nul
echo ========================================
echo   АЛЬТЕРНАТИВНАЯ УСТАНОВКА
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

echo.
echo Попытка 1: Очистка кеша и установка...
%PYTHON_CMD% -m pip cache purge
%PYTHON_CMD% -m pip install --no-cache-dir --upgrade pip

echo.
echo Попытка 2: Установка через разные источники...
echo.

echo Вариант A: Установка самой новой версии aiohttp...
%PYTHON_CMD% -m pip install --only-binary :all: aiohttp
if errorlevel 1 (
    echo.
    echo Вариант B: Установка старой версии aiohttp 3.8.5...
    %PYTHON_CMD% -m pip install --only-binary :all: aiohttp==3.8.5
    if errorlevel 1 (
        echo.
        echo Вариант C: Установка без ограничений (попытка найти готовые)...
        %PYTHON_CMD% -m pip install --prefer-binary aiohttp==3.8.6
        if errorlevel 1 (
            echo.
            echo ========================================
            echo   ВСЕ ВАРИАНТЫ НЕ СРАБОТАЛИ
            echo ========================================
            echo.
            echo Для Python 3.14 действительно нет готовых пакетов.
            echo.
            echo РЕКОМЕНДУЕТСЯ:
            echo 1. Установить Python 3.11 (см. БЫСТРОЕ_РЕШЕНИЕ.txt)
            echo 2. ИЛИ установить C++ Build Tools
            echo.
            pause
            exit /b 1
        )
    )
)

echo.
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


