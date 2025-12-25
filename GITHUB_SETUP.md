# Инструкция по загрузке на GitHub

## Шаг 1: Установка Git (если еще не установлен)

1. Скачайте Git: https://git-scm.com/download/win
2. Установите с настройками по умолчанию
3. Перезапустите терминал (PowerShell или CMD)

## Шаг 2: Создание репозитория на GitHub

1. Откройте https://github.com
2. Войдите в аккаунт (или создайте новый)
3. Нажмите "+" в правом верхнем углу → "New repository"
4. Заполните:
   - **Repository name**: `forchik-bot` (или другое название)
   - **Description**: "Telegram бот Форчик"
   - Выберите **Private** или **Public**
   - **НЕ** ставьте галочки на "Add a README file", ".gitignore", "license"
5. Нажмите "Create repository"

## Шаг 3: Загрузка кода

Откройте PowerShell или CMD в папке `forchik_bot` и выполните:

```bash
# Инициализация Git
git init

# Добавление всех файлов
git add .

# Первый коммит
git commit -m "Initial commit: Forchik bot ready for Render"

# Подключение к GitHub (ЗАМЕНИТЕ YOUR_USERNAME на ваш GitHub username!)
git remote add origin https://github.com/YOUR_USERNAME/forchik-bot.git

# Переименование ветки в main
git branch -M main

# Загрузка на GitHub
git push -u origin main
```

**Важно:** Замените `YOUR_USERNAME` на ваш реальный GitHub username!

Если Git попросит авторизацию:
- Используйте Personal Access Token вместо пароля
- Создайте токен: GitHub → Settings → Developer settings → Personal access tokens → Generate new token
- Права: `repo` (полный доступ к репозиториям)

## Готово!

После выполнения команд ваш код будет на GitHub. Переходите к настройке Render (см. DEPLOY.md)


