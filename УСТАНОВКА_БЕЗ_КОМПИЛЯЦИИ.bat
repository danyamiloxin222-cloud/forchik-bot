@echo off
chcp 65001 >nul
echo ========================================
echo   УСТАНОВКА БЕЗ КОМПИЛЯЦИИ C++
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
) else (
    set PYTHON_CMD=python
)

echo Python найден!
echo.

echo Обновление pip...
%PYTHON_CMD% -m pip install --upgrade pip --quiet

echo.
echo Установка только готовых пакетов (без компиляции)...
echo.

echo [1/6] Установка aiohttp (только готовые пакеты)...
%PYTHON_CMD% -m pip install --only-binary :all: aiohttp
if errorlevel 1 (
    echo Пробуем установить более старую версию aiohttp...
    %PYTHON_CMD% -m pip install --only-binary :all: "aiohttp<3.9"
    if errorlevel 1 (
        echo Пробуем установить aiohttp 3.8.6...
        %PYTHON_CMD% -m pip install --only-binary :all: aiohttp==3.8.6
        if errorlevel 1 (
            echo ОШИБКА: Не удалось установить aiohttp без компиляции
            echo.
            echo РЕШЕНИЕ: Установите Microsoft C++ Build Tools
            echo https://visualstudio.microsoft.com/visual-cpp-build-tools/
            echo.
            pause
            exit /b 1
        )
    )
)

echo [2/6] Установка aiogram 2.25.2...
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

echo [3/6] aiosqlite...
%PYTHON_CMD% -m pip install aiosqlite==0.19.0

echo [4/6] python-dotenv...
%PYTHON_CMD% -m pip install python-dotenv==1.0.0

echo [5/6] aiofiles...
%PYTHON_CMD% -m pip install aiofiles==23.1.0

echo [6/6] Дополнительные зависимости...
%PYTHON_CMD% -m pip install --only-binary :all: multidict yarl

echo.
echo ========================================
echo   УСТАНОВКА ЗАВЕРШЕНА!
echo ========================================
echo.
echo Переименуйте main_v2.py в main.py и запустите бота
echo.
pause


