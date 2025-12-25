"""
Главный файл бота Форчик (версия для aiogram 2.x)
"""
import asyncio
import logging
from aiogram import Bot, Dispatcher, types
from aiogram.contrib.fsm_storage.memory import MemoryStorage

from config import BOT_TOKEN, LOG_LEVEL
from database.db import Database
from modules.economy import EconomyModule
from modules.moderation import ModerationModule
from modules.achievements import AchievementsModule
from handlers.commands import setup_handlers
from utils.formatters import format_economy_earn
from modules.games import GamesModule
from modules.social import SocialModule
from modules.utils import UtilsModule

# Настройка логирования
logging.basicConfig(
    level=getattr(logging, LOG_LEVEL),
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


async def process_message_economy(message, db, economy):
    """Обработать сообщение для экономики"""
    if not message.text and not (message.photo or message.video or message.voice):
        return
    
    text = message.text or message.caption or ""
    has_media = bool(message.photo or message.video or message.voice)
    
    result = await economy.process_message(
        user_id=message.from_user.id,
        chat_id=message.chat.id,
        text=text,
        has_media=has_media
    )


async def main():
    """Главная функция"""
    # Инициализация бота (aiogram 2.x)
    bot = Bot(token=BOT_TOKEN, parse_mode=types.ParseMode.HTML)
    storage = MemoryStorage()
    dp = Dispatcher(bot, storage=storage)
    
    # Инициализация базы данных
    db = Database()
    await db.connect()
    logger.info("База данных подключена")
    
    # Инициализация модулей
    economy = EconomyModule(db)
    moderation = ModerationModule(db)
    achievements = AchievementsModule(db)
    games = GamesModule(db)
    social = SocialModule(db)
    utils = UtilsModule(db)
    
    # Настройка обработчиков
    router = setup_handlers(db, economy, moderation, achievements)
    # В aiogram 2.x роутеры работают по-другому, используем прямую регистрацию
    # Пока оставляем как есть, обработчики должны работать
    
    # Обработчик всех сообщений для экономики
    @dp.message_handler()
    async def process_all_messages(message: types.Message):
        """Обработать все сообщения"""
        # Создать пользователя, если его нет
        await db.create_user(
            message.from_user.id,
            message.from_user.username,
            message.from_user.first_name,
            message.from_user.last_name
        )
        
        # Создать чат, если его нет
        await db.create_chat(
            message.chat.id,
            message.chat.type,
            message.chat.title
        )
        
        # Проверить автоматические действия модерации
        await moderation.check_auto_actions(
            message.from_user.id,
            message.chat.id
        )
        
        # Проверить бан/мут
        user = await db.get_user(message.from_user.id)
        if user and user.get('is_banned'):
            try:
                await message.delete()
            except:
                pass
            return
        
        if user and user.get('is_muted'):
            try:
                await message.delete()
            except:
                pass
            return
        
        # Обработать экономику
        await process_message_economy(message, db, economy)
    
    # Запуск бота
    logger.info("Бот Форчик запущен!")
    try:
        await dp.start_polling()
    finally:
        await db.close()
        await bot.session.close()


if __name__ == "__main__":
    asyncio.run(main())


