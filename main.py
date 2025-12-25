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
from modules.admin import AdminModule
from modules.guards import GuardsModule
from modules.levels import LevelsModule
from modules.vip import VIPModule
from modules.events import EventsModule
from modules.raffles import RafflesModule
from modules.catalog import CatalogModule
from handlers.commands_v2 import setup_handlers
from utils.formatters import format_economy_earn
from modules.games import GamesModule
from modules.social import SocialModule
from modules.utils import UtilsModule
from modules.court import CourtModule
from modules.polls import PollsModule
from modules.settings import SettingsModule

# Настройка логирования
logging.basicConfig(
    level=logging.DEBUG,  # Временно включаем DEBUG для диагностики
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
    settings_module = SettingsModule(db)
    economy = EconomyModule(db)
    moderation = ModerationModule(db)
    achievements = AchievementsModule(db)
    admin = AdminModule(db)
    guards = GuardsModule(db)
    levels = LevelsModule(db)
    vip = VIPModule(db, settings_module)
    events = EventsModule(db)
    raffles = RafflesModule(db)
    catalog = CatalogModule(db)
    games = GamesModule(db)
    social = SocialModule(db)
    utils = UtilsModule(db)
    court = CourtModule(db)
    polls = PollsModule(db)
    
    # Настройка обработчиков команд (ПЕРВЫМИ - они имеют приоритет)
    setup_handlers(dp, db, economy, moderation, achievements, admin, guards, levels, vip, events, raffles, catalog, games, social, utils, court, polls, settings_module)
    
    # Логирование важных событий
    async def log_event(chat_id: int, log_type: str, user_id: int, action: str, details: str = None):
        """Логировать событие"""
        await db.add_log(chat_id, log_type, user_id, action, details)
    
    # Обработчик всех сообщений для экономики (после обработчиков команд)
    # Фильтр: не команды (не начинаются с ! или /) и есть текст
    @dp.message_handler(content_types=['text'], regexp=r'^(?![!/])')
    async def process_all_messages(message: types.Message):
        """Обработать все сообщения (кроме команд)"""
        logger.debug(f"Обработка обычного сообщения от {message.from_user.id}: {message.text[:50] if message.text else 'медиа'}")
        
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
        
        # Проверить флуд (антифлуд: 5 сообщений за 5 секунд = мут)
        flood_check = await moderation.check_flood(message.from_user.id, message.chat.id)
        if flood_check.get('flood_detected'):
            # Флуд обнаружен, пользователь уже замучен
            try:
                await message.delete()
            except:
                pass
            # Отправить уведомление в чат
            try:
                username = message.from_user.username or message.from_user.first_name
                await message.answer(
                    f"⚠️ Пользователь @{username} получил мут за флуд"
                )
            except:
                pass
            return
        
        # Проверить стражей (автомодерация)
        text = message.text or message.caption or ""
        guard_check = await guards.check_guards(
            message.chat.id,
            message.from_user.id,
            text,
            has_media=bool(message.photo or message.video or message.voice)
        )
        
        if guard_check.get('triggered'):
            # Удалить сообщение если нужно
            try:
                await message.delete()
            except:
                pass
            
            # Выполнить действие
            action = guard_check.get('action', '')
            if 'варн' in action.lower():
                # Выдать варн
                category = action.split('=')[1] if '=' in action else "Общее"
                await moderation.warn_user(
                    message.from_user.id,
                    message.chat.id,
                    moderator_id=0,  # Автомодерация
                    reason=f"Автомодерация: {guard_check.get('guard_name', 'Нарушение')}",
                    category=category
                )
            return
        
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
        
        # Логировать сообщение для статистики по часам
        try:
            from datetime import datetime
            current_hour = datetime.now().hour
            current_date = datetime.now().date().isoformat()
            async with db.conn.cursor() as cursor:
                await cursor.execute("""
                    INSERT INTO message_log (chat_id, user_id, hour, date, created_at)
                    VALUES (?, ?, ?, ?, ?)
                """, (message.chat.id, message.from_user.id, current_hour, current_date, datetime.now().isoformat()))
                await db.conn.commit()
        except Exception as e:
            logger.debug(f"Ошибка при логировании сообщения: {e}")
        
        # Проверить автоматические достижения (периодически)
        # В реальной реализации здесь будет проверка условий
        if user and user.get('messages_count', 0) % 10 == 0:  # Каждые 10 сообщений
            await achievements.check_auto_achievements(message.from_user.id, message.chat.id)
    
    # Запуск бота
    logger.info("Бот Форчик запущен!")
    logger.info(f"Токен: {BOT_TOKEN[:10]}...")
    
    # Проверка подключения
    try:
        bot_info = await bot.get_me()
        logger.info(f"Бот подключен: @{bot_info.username} ({bot_info.first_name})")
    except Exception as e:
        logger.error(f"Ошибка подключения к Telegram: {e}")
        return
    
    try:
        logger.info("Начинаю polling...")
        await dp.start_polling()
    except Exception as e:
        logger.error(f"Ошибка при запуске: {e}", exc_info=True)
    finally:
        await db.close()
        await bot.session.close()


if __name__ == "__main__":
    asyncio.run(main())

