@echo off
chcp 65001 >nul
echo ========================================
echo Загрузка бота на GitHub
echo ========================================
echo.

REM Проверка наличия Git
where git >nul 2>&1
if %errorlevel% neq 0 (
    echo [ОШИБКА] Git не установлен!
    echo.
    echo Скачайте и установите Git:
    echo https://git-scm.com/download/win
    echo.
    pause
    exit /b 1
)

echo [✓] Git найден
echo.

REM Запрос GitHub username
set /p GITHUB_USERNAME="Введите ваш GitHub username: "
if "%GITHUB_USERNAME%"=="" (
    echo [ОШИБКА] Username не может быть пустым!
    pause
    exit /b 1
)

echo.
echo [1/5] Инициализация Git...
git init
if %errorlevel% neq 0 (
    echo [ОШИБКА] Не удалось инициализировать Git
    pause
    exit /b 1
)

echo [2/5] Добавление файлов...
git add .
if %errorlevel% neq 0 (
    echo [ОШИБКА] Не удалось добавить файлы
    pause
    exit /b 1
)

echo [3/5] Создание коммита...
git commit -m "Initial commit: Forchik bot ready for Render"
if %errorlevel% neq 0 (
    echo [ПРЕДУПРЕЖДЕНИЕ] Коммит не создан (возможно, нет изменений)
)

echo [4/5] Подключение к GitHub...
git remote remove origin 2>nul
git remote add origin https://github.com/%GITHUB_USERNAME%/forchik-bot.git
if %errorlevel% neq 0 (
    echo [ОШИБКА] Не удалось подключиться к GitHub
    pause
    exit /b 1
)

echo [5/5] Переименование ветки и загрузка...
git branch -M main
git push -u origin main
if %errorlevel% neq 0 (
    echo.
    echo [ОШИБКА] Не удалось загрузить на GitHub
    echo.
    echo Возможные причины:
    echo 1. Репозиторий еще не создан на GitHub
    echo 2. Неверный username
    echo 3. Нужна авторизация (используйте Personal Access Token)
    echo.
    echo Создайте репозиторий на GitHub и повторите попытку
    echo Или выполните команды вручную (см. GITHUB_SETUP.md)
    pause
    exit /b 1
)

echo.
echo ========================================
echo [✓] Код успешно загружен на GitHub!
echo ========================================
echo.
echo Следующие шаги:
echo 1. Откройте https://render.com
echo 2. Создайте Background Worker
echo 3. Подключите ваш GitHub репозиторий
echo 4. Настройте переменные окружения
echo.
echo Подробная инструкция в файле DEPLOY.md
echo.
pause


