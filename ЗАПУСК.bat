@echo off
chcp 65001 >nul
echo ========================================
echo   ЗАПУСК БОТА ФОРЧИК
echo ========================================
echo.

cd /d "%~dp0"

echo [1/4] Проверка Python...
python --version >nul 2>&1
if errorlevel 1 (
    echo Python не найден, пробуем py...
    py --version >nul 2>&1
    if errorlevel 1 (
        echo.
        echo ========================================
        echo   ОШИБКА: PYTHON НЕ УСТАНОВЛЕН
        echo ========================================
        echo.
        echo Установите Python с https://www.python.org/downloads/
        echo При установке ОБЯЗАТЕЛЬНО отметьте "Add Python to PATH"
        echo.
        echo Откройте файл УСТАНОВКА_PYTHON.md для подробной инструкции
        echo.
        pause
        exit /b 1
    )
    set PYTHON_CMD=py
) else (
    set PYTHON_CMD=python
)

echo Python найден!
echo.

echo [2/4] Установка зависимостей...
echo Пробуем установить основные библиотеки...
%PYTHON_CMD% -m pip install aiogram==2.25.2 aiosqlite==0.19.0 python-dotenv==1.0.0 aiofiles==23.1.0
if errorlevel 1 (
    echo.
    echo Пробуем установить через requirements.txt...
    %PYTHON_CMD% -m pip install -r requirements.txt
    if errorlevel 1 (
        echo.
        echo ОШИБКА: Не удалось установить зависимости
        echo Попробуйте вручную: %PYTHON_CMD% -m pip install aiogram==2.25.2 aiosqlite==0.19.0 python-dotenv==1.0.0 aiofiles==23.1.0
        pause
        exit /b 1
    )
)

echo [3/4] Запуск бота...
echo.
echo Бот запускается... Нажмите Ctrl+C для остановки
echo.

%PYTHON_CMD% main.py

if errorlevel 1 (
    echo.
    echo ОШИБКА при запуске бота
    echo Проверьте, что все зависимости установлены
    pause
)


