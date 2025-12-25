@echo off
chcp 65001 >nul
echo ========================================
echo   ПРОВЕРКА НАСТРОЙКИ БОТА
echo ========================================
echo.

cd /d "%~dp0"

echo [1] Проверка файла config.py...
if not exist config.py (
    echo ОШИБКА: Файл config.py не найден!
    pause
    exit /b 1
)
echo ✓ config.py найден

echo.
echo [2] Проверка токена...
findstr /C:"BOT_TOKEN" config.py >nul
if errorlevel 1 (
    echo ОШИБКА: Токен не найден в config.py!
    pause
    exit /b 1
)
echo ✓ Токен найден

echo.
echo [3] Проверка базы данных...
if exist forchik_bot.db (
    echo ✓ База данных существует
) else (
    echo ℹ️ База данных будет создана при первом запуске
)

echo.
echo ========================================
echo   ПРОВЕРКА ЗАВЕРШЕНА
echo ========================================
echo.
echo Следующие шаги:
echo.
echo 1. Убедитесь, что бот запущен (python main.py)
echo 2. Добавьте бота в Telegram чат
echo 3. Дайте боту права администратора
echo 4. Отправьте команду: !помощь
echo.
echo Подробная инструкция в файле: КАК_ДОБАВИТЬ_БОТА_В_ЧАТ.md
echo.
pause


