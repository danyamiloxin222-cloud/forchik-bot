"""
Конфигурация бота Форчик
"""
import os
from dotenv import load_dotenv

load_dotenv()

# Токен бота
# Если .env файл не создан, можно указать токен здесь напрямую (не рекомендуется для продакшена)
BOT_TOKEN = os.getenv("BOT_TOKEN", "8511252905:AAEv3tp8p3OV0LwDwIpvuTPUUQXqObWu7Rc")

# ID администраторов (через запятую)
ADMIN_IDS = [int(id.strip()) for id in os.getenv("ADMIN_IDS", "").split(",") if id.strip()]

# Путь к базе данных
DATABASE_PATH = os.getenv("DATABASE_PATH", "forchik_bot.db")

# Уровень логирования
LOG_LEVEL = os.getenv("LOG_LEVEL", "INFO")

# Настройки экономики по умолчанию
ECONOMY_DEFAULT = {
    "base_earn": 10,  # Базовый заработок за сообщение
    "unique_interval": 60,  # Интервал уникальности в секундах
    "daily_double_limit": 10,  # Первые N сообщений с двойной наградой
    "level_multiplier": True,  # Множитель за уровень
    "bonus_long_50": 0.25,  # Бонус за сообщение >50 символов
    "bonus_long_100": 0.50,  # Бонус за сообщение >100 символов
    "bonus_long_200": 1.00,  # Бонус за сообщение >200 символов
    "bonus_question": 0.20,  # Бонус за вопрос
    "bonus_media": 0.30,  # Бонус за медиа с описанием
}

# Настройки модерации по умолчанию
MODERATION_DEFAULT = {
    "auto_ban_warns": 3,  # Автобан после N варнов
    "warn_expire_days": 10,  # Варны истекают через N дней
    "progressive_punishment": True,  # Прогрессивные наказания
}

# Настройки достижений
ACHIEVEMENT_LEVELS = {
    1: {"words": 100, "title": ""},
    2: {"words": 250, "title": ""},
    3: {"words": 500, "title": "Бронзовый"},
    4: {"words": 750, "title": ""},
    5: {"words": 1500, "title": "Серебряный"},
    6: {"words": 2500, "title": ""},
    7: {"words": 5000, "title": "Золотой"},
    8: {"words": 7500, "title": "Платиновый"},
    9: {"words": 15000, "title": "Алмазный"},
    10: {"words": 50000, "title": "Легенда"},
}

# URL для Web App (для управления настройками)
WEB_APP_URL = os.getenv("WEB_APP_URL", "http://localhost:5000/")

# Эмодзи для визуального оформления
EMOJIS = {
    "success": "✅",
    "warning": "⚠️",
    "error": "❌",
    "info": "ℹ️",
    "money": "💰",
    "words": "💵",
    "moderation": "🛡️",
    "ban": "🚫",
    "warn": "⚡",
    "delete": "🗑️",
    "stats": "📊",
    "achievement": "🏆",
    "duel": "⚔️",
    "dice": "🎲",
    "social": "👥",
    "marriage": "💍",
    "clan": "🏰",
    "vip": "💎",
    "settings": "⚙️",
    "help": "❓",
}

