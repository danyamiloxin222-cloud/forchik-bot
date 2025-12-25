@echo off
chcp 65001 >nul
echo ========================================
echo   ПОШАГОВАЯ УСТАНОВКА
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
echo ШАГ 1: Попытка установить готовые пакеты aiohttp...
%PYTHON_CMD% -m pip install --only-binary :all: --prefer-binary aiohttp
if errorlevel 1 (
    echo.
    echo Готовых пакетов нет. Пробуем установить с компиляцией...
    echo (Если не получится - нужно установить C++ Build Tools)
    echo.
    %PYTHON_CMD% -m pip install aiohttp==3.8.6
    if errorlevel 1 (
        echo.
        echo ========================================
        echo   ОШИБКА: ТРЕБУЕТСЯ C++ КОМПИЛЯТОР
        echo ========================================
        echo.
        echo Для Python 3.14 нет готовых пакетов.
        echo.
        echo Установите Microsoft C++ Build Tools:
        echo https://visualstudio.microsoft.com/visual-cpp-build-tools/
        echo.
        echo ИЛИ используйте Python 3.11 (см. файл ВАЖНО_ПРОБЛЕМА_PYTHON_314.txt)
        echo.
        pause
        exit /b 1
    )
)

echo.
echo ШАГ 2: Установка aiogram...
%PYTHON_CMD% -m pip install aiogram==2.25.2

echo.
echo ШАГ 3: Установка остальных библиотек...
%PYTHON_CMD% -m pip install aiosqlite==0.19.0
%PYTHON_CMD% -m pip install python-dotenv==1.0.0
%PYTHON_CMD% -m pip install aiofiles==23.1.0

echo.
echo ========================================
echo   УСТАНОВКА ЗАВЕРШЕНА!
echo ========================================
echo.
pause

