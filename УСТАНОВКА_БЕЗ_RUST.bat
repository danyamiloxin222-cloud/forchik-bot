@echo off
chcp 65001 >nul
echo ========================================
echo   УСТАНОВКА БЕЗ КОМПИЛЯЦИИ RUST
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
echo Установка только предкомпилированных пакетов...
echo.

echo Попытка 1: Установка aiogram 3.0.0 (только wheels)...
%PYTHON_CMD% -m pip install --only-binary :all: aiogram==3.0.0
if errorlevel 1 (
    echo.
    echo Попытка 2: Установка aiogram 2.25.2 (старая версия)...
    %PYTHON_CMD% -m pip install aiogram==2.25.2
    if errorlevel 1 (
        echo Ошибка при установке aiogram
        pause
        exit /b 1
    )
)

echo.
echo Установка остальных библиотек...
%PYTHON_CMD% -m pip install aiosqlite==0.19.0
%PYTHON_CMD% -m pip install python-dotenv==1.0.0
%PYTHON_CMD% -m pip install "aiofiles>=23.1.0,<24.0.0"

echo.
echo ========================================
echo   УСТАНОВКА ЗАВЕРШЕНА!
echo ========================================
echo.
echo Теперь можно запустить бота:
echo   python main.py
echo.
pause

