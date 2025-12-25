@echo off
chcp 65001 >nul
echo ========================================
echo   БЫСТРАЯ УСТАНОВКА ЗАВИСИМОСТЕЙ
echo ========================================
echo.

cd /d "%~dp0"

echo Проверка Python...
python --version >nul 2>&1
if errorlevel 1 (
    py --version >nul 2>&1
    if errorlevel 1 (
        echo Python не найден! Установите Python с python.org
        pause
        exit /b 1
    )
    set PYTHON_CMD=py
) else (
    set PYTHON_CMD=python
)

echo Python найден!
echo.

echo Обновление pip...
%PYTHON_CMD% -m pip install --upgrade pip --quiet

echo.
echo Установка необходимых библиотек...
echo.

%PYTHON_CMD% -m pip install aiogram==2.25.2
if errorlevel 1 (
    echo Ошибка при установке aiogram
    pause
    exit /b 1
)

%PYTHON_CMD% -m pip install aiosqlite==0.19.0
if errorlevel 1 (
    echo Ошибка при установке aiosqlite
    pause
    exit /b 1
)

%PYTHON_CMD% -m pip install python-dotenv==1.0.0
if errorlevel 1 (
    echo Ошибка при установке python-dotenv
    pause
    exit /b 1
)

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
echo Теперь можно запустить бота командой:
echo   python main.py
echo.
echo Или дважды кликните на ЗАПУСК.bat
echo.
pause

