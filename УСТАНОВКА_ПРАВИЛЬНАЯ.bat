@echo off
chcp 65001 >nul
echo ========================================
echo   УСТАНОВКА БОТА ФОРЧИК
echo ========================================
echo.

cd /d "%~dp0"

echo [ШАГ 1] Проверка Python...
python --version >nul 2>&1
if errorlevel 1 (
    py --version >nul 2>&1
    if errorlevel 1 (
        echo Python не найден! Установите Python с python.org
        pause
        exit /b 1
    )
    set PYTHON_CMD=py
    echo Python найден: py
) else (
    set PYTHON_CMD=python
    echo Python найден: python
)

echo.
echo [ШАГ 2] Обновление pip...
%PYTHON_CMD% -m pip install --upgrade pip --quiet

echo.
echo [ШАГ 3] Установка библиотек (только готовые пакеты)...
echo.

echo [1/5] Установка зависимостей aiogram по отдельности...
%PYTHON_CMD% -m pip install --only-binary :all: aiohttp
if errorlevel 1 (
    echo Пробуем установить aiohttp без ограничений...
    %PYTHON_CMD% -m pip install aiohttp
    if errorlevel 1 (
        echo ОШИБКА при установке aiohttp
        pause
        exit /b 1
    )
)

echo [2/5] Установка aiogram 2.25.2...
%PYTHON_CMD% -m pip install --only-binary :all: aiogram==2.25.2
if errorlevel 1 (
    echo Пробуем установить aiogram без ограничений...
    %PYTHON_CMD% -m pip install aiogram==2.25.2
    if errorlevel 1 (
        echo ОШИБКА при установке aiogram
        pause
        exit /b 1
    )
)

echo [3/5] aiosqlite...
%PYTHON_CMD% -m pip install aiosqlite==0.19.0
if errorlevel 1 (
    echo ОШИБКА при установке aiosqlite
    pause
    exit /b 1
)

echo [4/5] python-dotenv...
%PYTHON_CMD% -m pip install python-dotenv==1.0.0
if errorlevel 1 (
    echo ОШИБКА при установке python-dotenv
    pause
    exit /b 1
)

echo [5/5] aiofiles...
%PYTHON_CMD% -m pip install aiofiles==23.1.0
if errorlevel 1 (
    echo ОШИБКА при установке aiofiles
    pause
    exit /b 1
)

echo.
echo ========================================
echo   УСТАНОВКА ЗАВЕРШЕНА!
echo ========================================
echo.
echo Следующие шаги:
echo.
echo 1. Переименуйте main_v2.py в main.py
echo    (если main.py уже есть, сначала переименуйте его в main_old.py)
echo.
echo 2. Запустите бота: %PYTHON_CMD% main.py
echo.
pause

