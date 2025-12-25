# Инструкция по деплою на Render

## Быстрый старт

1. **Загрузите код на GitHub:**
   ```bash
   git init
   git add .
   git commit -m "Initial commit: Forchik bot"
   git remote add origin https://github.com/YOUR_USERNAME/forchik-bot.git
   git branch -M main
   git push -u origin main
   ```

2. **Создайте аккаунт на Render:**
   - Перейдите на [render.com](https://render.com)
   - Войдите через GitHub

3. **Создайте Background Worker:**
   - Нажмите "New +" → "Background Worker"
   - Подключите ваш GitHub репозиторий
   - Выберите ветку `main`
   - Root Directory: `forchik_bot` (если код в подпапке)

4. **Настройте переменные окружения:**
   - `BOT_TOKEN` - ваш токен бота от @BotFather
   - `DATABASE_PATH` - `forchik_bot.db` (опционально)
   - `LOG_LEVEL` - `INFO` (опционально)

5. **Выберите план:**
   - Free - может засыпать после 15 минут неактивности
   - Starter ($7/мес) - работает 24/7

6. **Нажмите "Create Background Worker"**

## Проверка работы

После деплоя проверьте логи в панели Render. Должны увидеть:
- "Бот Форчик запущен!"
- "Бот подключен: @your_bot"

Протестируйте бота в Telegram командой `/start` или `!помощь`.

## Важные замечания

- На бесплатном плане Render сервис может засыпать. Для 24/7 нужен платный план.
- База данных SQLite на Render может сбрасываться. Для постоянного хранения используйте PostgreSQL (бесплатно на Render).


