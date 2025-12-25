# ⚡ Быстрый деплой за 5 минут

## 🎯 Самый простой способ - Render.com

### Шаг 1: Загрузите на GitHub (2 минуты)

```bash
cd forchik_bot
git init
git add .
git commit -m "Initial commit"
git remote add origin https://github.com/YOUR_USERNAME/forchik-bot.git
git branch -M main
git push -u origin main
```

**Замените `YOUR_USERNAME` на ваш GitHub username!**

### Шаг 2: Создайте аккаунт на Render (1 минута)

1. Откройте [render.com](https://render.com)
2. Войдите через GitHub
3. Подтвердите email

### Шаг 3: Создайте Background Worker (2 минуты)

1. Нажмите **"New +"** → **"Background Worker"**
2. Подключите ваш GitHub репозиторий
3. Настройки:
   - **Root Directory:** `forchik_bot`
   - **Build Command:** `pip install -r requirements.txt`
   - **Start Command:** `python main.py`
4. В **Environment Variables** добавьте:
   - `BOT_TOKEN` = ваш токен от @BotFather
5. Нажмите **"Create Background Worker"**

### Готово! ✅

Через 2-3 минуты бот будет работать онлайн 24/7!

**Проверка:**
- Откройте "Logs" в Render
- Должны увидеть: "Бот Форчик запущен!"
- Протестируйте в Telegram: `/start`

---

## ⚠️ Важно

- **Бесплатный план Render** может засыпать после 15 минут неактивности
- Для стабильной работы 24/7 нужен **Starter план ($7/мес)**
- Или используйте [UptimeRobot](https://uptimerobot.com) для keep-alive

---

## 📚 Подробная инструкция

См. [DEPLOY_FREE.md](DEPLOY_FREE.md) для детальной информации и альтернативных платформ.

