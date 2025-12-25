@echo off
chcp 65001 >nul
echo ========================================
echo   ФИНАЛЬНАЯ УСТАНОВКА БОТА ФОРЧИК
echo ========================================
echo.

cd /d "%~dp0"

echo [ШАГ 1] Проверка Python...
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
        pause
        exit /b 1
    )
    set PYTHON_CMD=py
    echo Python найден через команду: py
) else (
    set PYTHON_CMD=python
    echo Python найден через команду: python
)

echo.
echo [ШАГ 2] Обновление pip...
%PYTHON_CMD% -m pip install --upgrade pip --quiet
if errorlevel 1 (
    echo Предупреждение: не удалось обновить pip, продолжаем...
)

echo.
echo [ШАГ 3] Установка библиотек...
echo.

echo [3.1/4] Установка aiogram 2.25.2...
%PYTHON_CMD% -m pip install aiogram==2.25.2
if errorlevel 1 (
    echo ОШИБКА при установке aiogram
    pause
    exit /b 1
)
echo ✓ aiogram установлен

echo.
echo [3.2/4] Установка aiosqlite...
%PYTHON_CMD% -m pip install aiosqlite==0.19.0
if errorlevel 1 (
    echo ОШИБКА при установке aiosqlite
    pause
    exit /b 1
)
echo ✓ aiosqlite установлен

echo.
echo [3.3/4] Установка python-dotenv...
%PYTHON_CMD% -m pip install python-dotenv==1.0.0
if errorlevel 1 (
    echo ОШИБКА при установке python-dotenv
    pause
    exit /b 1
)
echo ✓ python-dotenv установлен

echo.
echo [3.4/4] Установка aiofiles...
%PYTHON_CMD% -m pip install aiofiles==23.1.0
if errorlevel 1 (
    echo ОШИБКА при установке aiofiles
    pause
    exit /b 1
)
echo ✓ aiofiles установлен

echo.
echo [ШАГ 4] Подготовка файлов...
if exist main.py (
    if not exist main_old.py (
        echo Создание резервной копии main.py...
        copy main.py main_old.py >nul
        echo ✓ Резервная копия создана
    )
)

if exist main_v2.py (
    if not exist main.py.bak (
        echo Подготовка версии для aiogram 2.x...
        echo ✓ Готово к использованию
    )
)

echo.
echo ========================================
echo   УСТАНОВКА ЗАВЕРШЕНА УСПЕШНО!
echo ========================================
echo.
echo Следующие шаги:
echo.
echo 1. Переименуйте файлы:
echo    - main.py → main_old.py (если еще не сделано)
echo    - main_v2.py → main.py
echo.
echo 2. Запустите бота:
echo    %PYTHON_CMD% main.py
echo.
echo Или дважды кликните на ЗАПУСК.bat
echo.
pause

