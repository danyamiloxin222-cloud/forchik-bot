@echo off
chcp 65001 >nul
echo ========================================
echo   ПРОСТАЯ УСТАНОВКА (БЕЗ КОМПИЛЯЦИИ)
echo ========================================
echo.

cd /d "%~dp0"

echo Проверка Python...
python --version >nul 2>&1
if errorlevel 1 (
    py --version >nul 2>&1
    if errorlevel 1 (
        echo Python не найден!
        pause
        exit /b 1
    )
    set PYTHON_CMD=py
    set PIP_CMD=py -m pip
) else (
    set PYTHON_CMD=python
    set PIP_CMD=pip
)

echo Python найден!
echo.

echo Обновление pip...
%PYTHON_CMD% -m pip install --upgrade pip --quiet

echo.
echo Установка библиотек (версии без компиляции)...
echo.

echo [1/4] Установка aiogram 2.25.2...
%PYTHON_CMD% -m pip install aiogram==2.25.2
if errorlevel 1 (
    echo Ошибка при установке aiogram
    pause
    exit /b 1
)

echo [2/4] Установка aiosqlite...
%PYTHON_CMD% -m pip install aiosqlite==0.19.0
if errorlevel 1 (
    echo Ошибка при установке aiosqlite
    pause
    exit /b 1
)

echo [3/4] Установка python-dotenv...
%PYTHON_CMD% -m pip install python-dotenv==1.0.0
if errorlevel 1 (
    echo Ошибка при установке python-dotenv
    pause
    exit /b 1
)

echo [4/4] Установка aiofiles...
%PYTHON_CMD% -m pip install aiofiles==23.1.0
if errorlevel 1 (
    echo Ошибка при установке aiofiles
    pause
    exit /b 1
)

echo.
echo ========================================
echo   УСТАНОВКА ЗАВЕРШЕНА УСПЕШНО!
echo ========================================
echo.
echo Теперь можно запустить бота:
echo   python main.py
echo.
pause

