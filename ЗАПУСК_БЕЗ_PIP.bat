@echo off
chcp 65001 >nul
echo ========================================
echo   ЗАПУСК БОТА ФОРЧИК (БЕЗ PIP)
echo ========================================
echo.

cd /d "%~dp0"

echo Проверка Python...
python --version >nul 2>&1
if errorlevel 1 (
    echo Python не найден! Пробуем py...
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
        echo После установки перезапустите этот файл.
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

echo Установка зависимостей...
%PYTHON_CMD% -m pip install -r requirements.txt
if errorlevel 1 (
    echo.
    echo ОШИБКА при установке зависимостей
    echo Попробуйте вручную: %PYTHON_CMD% -m pip install -r requirements.txt
    pause
    exit /b 1
)

echo.
echo Запуск бота...
echo Нажмите Ctrl+C для остановки
echo.

%PYTHON_CMD% main.py

if errorlevel 1 (
    echo.
    echo ОШИБКА при запуске бота
    pause
)


