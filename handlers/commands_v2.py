"""
Обработчики команд бота (версия для aiogram 2.x)
"""
from aiogram import types, Dispatcher
from aiogram.dispatcher.filters import Command, Text
from typing import Optional
import re
from datetime import datetime

from database.db import Database
from modules.economy import EconomyModule
from modules.moderation import ModerationModule
from modules.achievements import AchievementsModule
from utils.formatters import (
    format_message, format_user_stats, format_achievement,
    format_error, format_success, format_help, format_economy_earn,
    format_moderation_action
)
from utils.helpers import parse_user_mention, parse_user_mention_advanced, parse_duration, format_number, check_permission, get_user_chat_role


def setup_handlers(dp: Dispatcher, db: Database, economy: EconomyModule, 
                   moderation: ModerationModule, achievements: AchievementsModule,
                   admin: 'AdminModule' = None, guards: 'GuardsModule' = None,
                   levels: 'LevelsModule' = None, vip: 'VIPModule' = None,
                   events: 'EventsModule' = None, raffles: 'RafflesModule' = None,
                   catalog: 'CatalogModule' = None, games: 'GamesModule' = None, 
                   social: 'SocialModule' = None, utils: 'UtilsModule' = None,
                   court: 'CourtModule' = None, polls: 'PollsModule' = None,
                   settings: 'SettingsModule' = None):
    """Настройка обработчиков для aiogram 2.x"""
    import logging
    logger = logging.getLogger(__name__)
    logger.info("Регистрация обработчиков команд...")
    
    # Сохраняем bot и settings для использования в функциях
    bot = dp.bot
    settings_module = settings  # Сохраняем для использования в обработчиках
    
    async def get_user_role_with_chat_status(user_id: int, chat_id: int) -> str:
        """Получить роль пользователя с учетом его реального статуса в чате"""
        user = await db.get_user(user_id)
        db_role = user.get('role', 'Member') if user else 'Member'
        # Получаем реальную роль из чата (владелец/администратор имеют приоритет)
        try:
            real_role = await get_user_chat_role(bot, chat_id, user_id, db_role)
            # Если пользователь - владелец чата, автоматически обновляем роль в базе
            if real_role == 'Creator' and db_role != 'Creator':
                await db.update_user(user_id, role='Creator')
            return real_role
        except Exception:
            # В случае ошибки используем роль из базы
            return db_role
    
    # Импорты модулей
    from modules.admin import AdminModule
    from modules.guards import GuardsModule
    from modules.levels import LevelsModule
    from modules.vip import VIPModule
    from modules.events import EventsModule
    from modules.raffles import RafflesModule
    from modules.catalog import CatalogModule
    from modules.games import GamesModule
    from modules.social import SocialModule
    from modules.utils import UtilsModule
    from modules.court import CourtModule
    from modules.polls import PollsModule
    
    # Определяем функции-обработчики (должны быть определены до использования)
    async def cmd_start(message: types.Message):
        """Команда /start"""
        await message.answer(
            format_message(
                "Добро пожаловать!",
                "🤖 Я Форчик — бот для управления вашим сообществом!\n\n"
                "💡 Используйте !помощь для списка команд",
                "👋"
            )
        )
    
    async def cmd_help(message: types.Message):
        """Команда помощи: !помощь [категория]"""
        from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton
        
        text = message.text or ""
        parts = text.split(maxsplit=1)
        
        # Если указана категория - показать детальную справку
        if len(parts) > 1:
            category = parts[1].lower()
            help_text = format_help(category)
            # Создать кнопку "Назад"
            keyboard = InlineKeyboardMarkup()
            keyboard.add(InlineKeyboardButton("⬅️ Назад к меню", callback_data="help_main"))
            await message.answer(help_text, reply_markup=keyboard, parse_mode='HTML')
        else:
            # Главное меню с кнопками
            help_text = format_help()
            keyboard = InlineKeyboardMarkup(row_width=2)
            keyboard.add(
                InlineKeyboardButton("🛡️ Модерация", callback_data="help_модерация"),
                InlineKeyboardButton("💰 Экономика", callback_data="help_экономика"),
                InlineKeyboardButton("👥 Социальное", callback_data="help_социальное"),
                InlineKeyboardButton("🎮 Игры", callback_data="help_игры"),
                InlineKeyboardButton("🏆 Достижения", callback_data="help_достижения"),
                InlineKeyboardButton("🛠️ Утилиты", callback_data="help_утилиты"),
                InlineKeyboardButton("⚙️ Администрирование", callback_data="help_администрирование"),
                InlineKeyboardButton("💎 VIP", callback_data="help_vip"),
                InlineKeyboardButton("📊 Статистика", callback_data="help_статистика")
            )
            await message.answer(help_text, reply_markup=keyboard, parse_mode='HTML')
    
    async def handle_help_callback(callback_query: types.CallbackQuery):
        """Обработчик callback для помощи"""
        from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton
        
        data = callback_query.data
        
        if data == "help_main":
            # Вернуться в главное меню
            help_text = format_help()
            keyboard = InlineKeyboardMarkup(row_width=2)
            keyboard.add(
                InlineKeyboardButton("🛡️ Модерация", callback_data="help_модерация"),
                InlineKeyboardButton("💰 Экономика", callback_data="help_экономика"),
                InlineKeyboardButton("👥 Социальное", callback_data="help_социальное"),
                InlineKeyboardButton("🎮 Игры", callback_data="help_игры"),
                InlineKeyboardButton("🏆 Достижения", callback_data="help_достижения"),
                InlineKeyboardButton("🛠️ Утилиты", callback_data="help_утилиты"),
                InlineKeyboardButton("⚙️ Администрирование", callback_data="help_администрирование"),
                InlineKeyboardButton("💎 VIP", callback_data="help_vip"),
                InlineKeyboardButton("📊 Статистика", callback_data="help_статистика")
            )
            await callback_query.message.edit_text(help_text, reply_markup=keyboard, parse_mode='HTML')
        elif data.startswith("help_"):
            # Показать категорию
            category = data.replace("help_", "")
            help_text = format_help(category)
            keyboard = InlineKeyboardMarkup()
            keyboard.add(InlineKeyboardButton("⬅️ Назад к меню", callback_data="help_main"))
            await callback_query.message.edit_text(help_text, reply_markup=keyboard, parse_mode='HTML')
        
        await callback_query.answer()
    
    async def cmd_balance(message: types.Message):
        """Показать баланс"""
        from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton
        
        user_id = message.from_user.id
        balance = await economy.get_balance(user_id)
        
        keyboard = InlineKeyboardMarkup(row_width=2)
        keyboard.add(
            InlineKeyboardButton("🎁 Ежедневный бонус", callback_data=f"daily_{message.chat.id}"),
            InlineKeyboardButton("🏆 Топ", callback_data=f"top_words_{message.chat.id}"),
            InlineKeyboardButton("💸 Перевести", callback_data=f"transfer_menu_{message.from_user.id}"),
            InlineKeyboardButton("📊 Статистика", callback_data=f"stats_{message.from_user.id}")
        )
        
        await message.answer(
            format_message(
                "Ваш баланс",
                f"💵 Баланс: {format_number(balance)} Слов",
                "💰"
            ),
            reply_markup=keyboard
        )
    
    async def cmd_daily(message: types.Message):
        """Ежедневный бонус"""
        from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton
        
        user_id = message.from_user.id
        chat_id = message.chat.id
        
        result = await economy.daily_bonus(user_id, chat_id)
        
        if 'error' in result:
            await message.answer(format_error(result['error']))
        else:
            keyboard = InlineKeyboardMarkup(row_width=2)
            keyboard.add(
                InlineKeyboardButton("💰 Баланс", callback_data=f"balance_{user_id}"),
                InlineKeyboardButton("🏆 Топ", callback_data=f"top_words_{chat_id}"),
                InlineKeyboardButton("📊 Статистика", callback_data=f"stats_{user_id}")
            )
            await message.answer(
                format_message(
                    "Ежедневный бонус",
                    f"💰 Получено: {format_number(result['amount'])} Слов\n"
                    f"🔥 Серия дней: {result['streak']}\n"
                    f"💵 Баланс: {format_number(result['new_balance'])} Слов",
                    "🎁"
                ),
                reply_markup=keyboard
            )
    
    async def cmd_warn(message: types.Message):
        """Выдать предупреждение"""
        # Проверка прав с учетом реального статуса в чате
        user_role = await get_user_role_with_chat_status(message.from_user.id, message.chat.id)
        if not check_permission(user_role, 'Moderator'):
            await message.answer(format_error("Недостаточно прав", "Требуется роль: Модератор"))
            return
        
        # Парсинг команды: !варн @user причина
        text = message.text or ""
        parts = text.split(maxsplit=2)
        
        if len(parts) < 2:
            await message.answer(format_error("Использование: !варн @user причина"))
            return
        
        user_mention = parts[1]
        reason = parts[2] if len(parts) > 2 else "Не указана"
        
        user_id = await parse_user_mention_advanced(message, user_mention, db)
        if not user_id:
            await message.answer(format_error("Не удалось найти пользователя"))
            return
        
        result = await moderation.warn_user(
            user_id=user_id,
            chat_id=message.chat.id,
            moderator_id=message.from_user.id,
            reason=reason
        )
        
        if 'error' in result:
            await message.answer(format_error(result['error']))
        else:
            await message.answer(
                format_moderation_action(
                    "Предупреждение выдано",
                    f"@{user_mention}",
                    f"@{message.from_user.username or message.from_user.first_name}",
                    reason
                )
            )
    
    async def cmd_mute(message: types.Message):
        """Замутить пользователя: !мут @user [период] причина или ответ на сообщение с !мут"""
        # Проверка прав
        user_role = await get_user_role_with_chat_status(message.from_user.id, message.chat.id)
        if not check_permission(user_role, 'Moderator'):
            await message.answer(format_error("Недостаточно прав", "Требуется роль: Модератор"))
            return
        
        # Быстрый мут при ответе на сообщение
        if message.reply_to_message:
            user_id = message.reply_to_message.from_user.id
            duration = "1ч"  # По умолчанию 1 час
            reason = "Быстрый мут"
            
            # Проверяем, есть ли период в команде
            text = message.text or ""
            parts = text.split()
            if len(parts) > 1:
                # Проверяем, является ли второй параметр периодом
                if any(c in parts[1] for c in "дчмс"):
                    duration = parts[1]
                    reason = " ".join(parts[2:]) if len(parts) > 2 else "Быстрый мут"
                else:
                    reason = " ".join(parts[1:])
            
            result = await moderation.mute_user(
                user_id=user_id,
                chat_id=message.chat.id,
                duration=duration,
                reason=reason
            )
            
            if 'error' in result:
                await message.answer(format_error(result['error']))
            else:
                username = message.reply_to_message.from_user.username or message.reply_to_message.from_user.first_name
                await message.answer(
                    format_moderation_action(
                        "Пользователь замучен",
                        f"@{username}",
                        f"@{message.from_user.username or message.from_user.first_name}",
                        reason,
                        duration
                    )
                )
            return
        
        # Обычный мут: !мут @user [период] причина
        text = message.text or ""
        parts = text.split(maxsplit=3)
        
        if len(parts) < 2:
            await message.answer(format_error("Использование: !мут @user [период] причина\nИли ответ на сообщение: !мут [период]"))
            return
        
        user_mention = parts[1]
        duration = parts[2] if len(parts) > 2 and any(c in parts[2] for c in "дчмс") else "1ч"
        reason = parts[3] if len(parts) > 3 else (parts[2] if not any(c in parts[2] for c in "дчмс") else "Не указана")
        
        user_id = await parse_user_mention_advanced(message, user_mention, db)
        if not user_id:
            await message.answer(format_error("Не удалось найти пользователя"))
            return
        
        result = await moderation.mute_user(
            user_id=user_id,
            chat_id=message.chat.id,
            duration=duration,
            reason=reason
        )
        
        if 'error' in result:
            await message.answer(format_error(result['error']))
        else:
            await message.answer(
                format_moderation_action(
                    "Пользователь замучен",
                    f"@{user_mention}",
                    f"@{message.from_user.username or message.from_user.first_name}",
                    reason,
                    duration
                )
            )
    
    async def cmd_unmute(message: types.Message):
        """Снять мут: !снять мут @user"""
        # Проверка прав
        user_role = await get_user_role_with_chat_status(message.from_user.id, message.chat.id)
        if not check_permission(user_role, 'Moderator'):
            await message.answer(format_error("Недостаточно прав", "Требуется роль: Модератор"))
            return
        
        text = message.text or ""
        parts = text.split(maxsplit=2)
        
        if len(parts) < 3:
            await message.answer(format_error("Использование: !снять мут @user"))
            return
        
        user_mention = parts[2]
        user_id = await parse_user_mention_advanced(message, user_mention, db)
        if not user_id:
            await message.answer(format_error("Не удалось найти пользователя"))
            return
        
        result = await moderation.unmute_user(user_id, message.chat.id)
        
        if 'error' in result:
            await message.answer(format_error(result['error']))
        else:
            await message.answer(
                format_success(
                    f"🔊 Мут снят с @{user_mention}"
                )
            )
    
    async def cmd_unban(message: types.Message):
        """Разбанить пользователя: !разбан @user"""
        # Проверка прав
        user_role = await get_user_role_with_chat_status(message.from_user.id, message.chat.id)
        if not check_permission(user_role, 'Moderator'):
            await message.answer(format_error("Недостаточно прав", "Требуется роль: Модератор"))
            return
        
        text = message.text or ""
        parts = text.split(maxsplit=1)
        
        if len(parts) < 2:
            await message.answer(format_error("Использование: !разбан @user"))
            return
        
        user_mention = parts[1]
        user_id = await parse_user_mention_advanced(message, user_mention, db)
        if not user_id:
            await message.answer(format_error("Не удалось найти пользователя"))
            return
        
        result = await moderation.unban_user(user_id, message.chat.id)
        
        if 'error' in result:
            await message.answer(format_error(result['error']))
        else:
            await message.answer(
                format_success(
                    f"✅ Пользователь @{user_mention} разбанен"
                )
            )
    
    async def cmd_ban(message: types.Message):
        """Забанить пользователя"""
        # Проверка прав
        user = await db.get_user(message.from_user.id)
        user_role = user.get('role', 'Member') if user else 'Member'
        if not check_permission(user_role, 'Moderator'):
            await message.answer(format_error("Недостаточно прав", "Требуется роль: Модератор"))
            return
        
        # Парсинг: !бан @user 7д причина
        text = message.text or ""
        parts = text.split(maxsplit=3)
        
        if len(parts) < 2:
            await message.answer(format_error("Использование: !бан @user [период] причина"))
            return
        
        user_mention = parts[1]
        duration = parts[2] if len(parts) > 2 and any(c in parts[2] for c in "дчмс") else None
        reason = parts[3] if len(parts) > 3 else (parts[2] if not duration else "Не указана")
        
        user_id = await parse_user_mention_advanced(message, user_mention, db)
        if not user_id:
            await message.answer(format_error("Не удалось найти пользователя"))
            return
        
        result = await moderation.ban_user(
            user_id=user_id,
            chat_id=message.chat.id,
            moderator_id=message.from_user.id,
            duration=duration,
            reason=reason
        )
        
        await message.answer(
            format_moderation_action(
                "Пользователь забанен",
                f"@{user_mention}",
                f"@{message.from_user.username or message.from_user.first_name}",
                reason,
                duration or "Навсегда"
            )
        )
    
    async def cmd_award(message: types.Message):
        """Выдать достижение: !наградить 8 @user причина"""
        # Проверка прав с учетом реального статуса в чате
        user_role = await get_user_role_with_chat_status(message.from_user.id, message.chat.id)
        if not check_permission(user_role, 'Moderator'):
            await message.answer(format_error("Недостаточно прав", "Требуется роль: Модератор"))
            return
        
        # Парсинг: !наградить 8 @user причина
        text = message.text or ""
        parts = text.split(maxsplit=3)
        
        if len(parts) < 3:
            await message.answer(format_error("Использование: !наградить [1-10] @user причина"))
            return
        
        try:
            level = int(parts[1])
            if level < 1 or level > 10:
                raise ValueError
        except ValueError:
            await message.answer(format_error("Уровень должен быть от 1 до 10"))
            return
        
        user_mention = parts[2]
        reason = parts[3] if len(parts) > 3 else "Не указана"
        
        user_id = await parse_user_mention_advanced(message, user_mention, db)
        if not user_id:
            await message.answer(format_error("Не удалось найти пользователя"))
            return
        
        result = await achievements.award_achievement(
            user_id=user_id,
            chat_id=message.chat.id,
            level=level,
            reason=reason,
            awarded_by=message.from_user.id
        )
        
        if 'error' in result:
            await message.answer(format_error(result['error']))
        else:
            user_achievements = await achievements.get_user_achievements(user_id, message.chat.id)
            
            await message.answer(
                format_achievement(
                    user_mention=f"@{user_mention}",
                    level=level,
                    reason=reason,
                    words_reward=result['words_reward'],
                    title=result.get('title'),
                    total_achievements=len(user_achievements)
                )
            )
    
    async def cmd_stats(message: types.Message):
        """Показать статистику: !стата [чат|топ|график|@user]"""
        from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton
        
        text = message.text or ""
        parts = text.split()
        
        if len(parts) > 1 and parts[1].lower() == "чат":
            # Статистика чата
            if not admin:
                await message.answer(format_error("Модуль администрирования не инициализирован"))
                return
            
            stats = await admin.get_chat_statistics(message.chat.id)
            if 'error' in stats:
                await message.answer(format_error(stats['error']))
            else:
                content = f"📊 Статистика чата\n\n"
                content += f"👥 Пользователей: {format_number(stats.get('users_count', 0))}\n"
                content += f"💬 Сообщений: {format_number(stats.get('messages_count', 0))}\n"
                content += f"💰 Всего Слов: {format_number(stats.get('total_words', 0))}\n"
                content += f"⚡ Варнов: {format_number(stats.get('warns_count', 0))}\n"
                content += f"🏆 Достижений: {format_number(stats.get('achievements_count', 0))}\n"
                keyboard = InlineKeyboardMarkup(row_width=2)
                keyboard.add(
                    InlineKeyboardButton("🏆 Топ", callback_data=f"top_messages_{message.chat.id}"),
                    InlineKeyboardButton("📈 График", callback_data=f"graph_7_{message.chat.id}")
                )
                await message.answer(format_message("Статистика чата", content, "📊"), reply_markup=keyboard)
        elif len(parts) > 1 and parts[1].lower() == "топ":
            # Топы через !стата топ [тип]
            # Создаем временное сообщение с правильным форматом для cmd_top
            top_type = parts[2] if len(parts) > 2 else "messages"
            # Формируем текст как для команды !топ
            original_text = message.text
            message.text = f"!топ {top_type}"
            await cmd_top(message)
            message.text = original_text  # Восстанавливаем оригинальный текст
        elif len(parts) > 1 and parts[1].lower() == "график":
            # График активности по часам
            days = int(parts[2]) if len(parts) > 2 and parts[2].isdigit() else 7
            result = await economy.get_hourly_activity_graph(message.chat.id, days)
            if 'error' in result:
                await message.answer(format_error(result['error']))
            else:
                # Отправить график как код для лучшей читаемости
                keyboard = InlineKeyboardMarkup(row_width=2)
                keyboard.add(
                    InlineKeyboardButton("7 дней", callback_data=f"graph_7_{message.chat.id}"),
                    InlineKeyboardButton("30 дней", callback_data=f"graph_30_{message.chat.id}")
                )
                await message.answer(f"<pre>{result['graph_text']}</pre>", parse_mode='HTML', reply_markup=keyboard)
        elif len(parts) > 1:
            # Статистика другого пользователя
            user_mention = parts[1]
            user_id = await parse_user_mention_advanced(message, user_mention, db)
            if not user_id:
                await message.answer(format_error("Не удалось найти пользователя"))
                return
            
            user = await db.get_user(user_id)
            if not user:
                await message.answer(format_error("Пользователь не найден в базе данных"))
                return
            
            # Получить достижения
            achievements_list = await achievements.get_user_achievements(user_id, message.chat.id)
            user['achievements_count'] = len(achievements_list)
            
            keyboard = InlineKeyboardMarkup(row_width=2)
            keyboard.add(
                InlineKeyboardButton("📁 Досье", callback_data=f"dossier_full_{user_id}_{message.chat.id}"),
                InlineKeyboardButton("🏆 Награды", callback_data=f"achievements_{user_id}_{message.chat.id}"),
                InlineKeyboardButton("⚡ Варны", callback_data=f"warns_{user_id}_{message.chat.id}")
            )
            await message.answer(format_user_stats(user, message.chat.id), reply_markup=keyboard)
        else:
            # Личная статистика
            user_id = message.from_user.id
            user = await db.get_user(user_id)
            
            if not user:
                await db.create_user(user_id, 
                                   message.from_user.username,
                                   message.from_user.first_name,
                                   message.from_user.last_name)
                user = await db.get_user(user_id)
            
            # Получить достижения
            achievements_list = await achievements.get_user_achievements(user_id, message.chat.id)
            user['achievements_count'] = len(achievements_list)
            
            keyboard = InlineKeyboardMarkup(row_width=2)
            keyboard.add(
                InlineKeyboardButton("📁 Досье", callback_data=f"dossier_full_{user_id}_{message.chat.id}"),
                InlineKeyboardButton("🏆 Награды", callback_data=f"achievements_{user_id}_{message.chat.id}"),
                InlineKeyboardButton("⚡ Варны", callback_data=f"warns_{user_id}_{message.chat.id}"),
                InlineKeyboardButton("💵 Баланс", callback_data=f"balance_{user_id}")
            )
            await message.answer(format_user_stats(user, message.chat.id), reply_markup=keyboard)
    
    async def cmd_dossier(message: types.Message):
        """Показать досье пользователя: !досье [@user] [кратко|экспорт|заметка]"""
        from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton
        
        text = message.text or ""
        parts = text.split(maxsplit=2)
        
        user_id = message.from_user.id
        action = None
        
        if len(parts) > 1:
            # Проверить, это действие или пользователь
            if parts[1].lower() in ["кратко", "экспорт", "заметка"]:
                action = parts[1].lower()
                if len(parts) > 2:
                    user_mention = parts[2]
                    user_id = await parse_user_mention_advanced(message, user_mention, db)
                    if not user_id:
                        await message.answer(format_error("Не удалось найти пользователя"))
                        return
            else:
                user_mention = parts[1]
                user_id = await parse_user_mention_advanced(message, user_mention, db)
                if not user_id:
                    await message.answer(format_error("Не удалось найти пользователя"))
                    return
                if len(parts) > 2:
                    action = parts[2].lower()
        
        if action == "кратко":
            dossier = await moderation.get_user_dossier_extended(user_id, message.chat.id, brief=True)
            if 'error' in dossier:
                await message.answer(format_error(dossier['error']))
            else:
                content = f"👤 ID: {user_id}\n"
                content += f"⚡ Варнов: {dossier['warn_count']}\n"
                content += f"🏆 Достижений: {dossier['achievements_count']}\n"
                content += f"💰 Баланс: {format_number(dossier['balance'])} Слов\n"
                content += f"⭐ Репутация: {dossier['reputation']}\n"
                content += f"📊 Уровень: {dossier['level']}"
                keyboard = InlineKeyboardMarkup(row_width=2)
                keyboard.add(
                    InlineKeyboardButton("📋 Полное", callback_data=f"dossier_full_{user_id}_{message.chat.id}"),
                    InlineKeyboardButton("📄 Экспорт", callback_data=f"dossier_export_{user_id}_{message.chat.id}")
                )
                await message.answer(format_message("Досье (кратко)", content, "📁"), reply_markup=keyboard)
        elif action == "экспорт":
            dossier = await moderation.export_dossier(user_id, message.chat.id)
            if 'error' in dossier:
                await message.answer(format_error(dossier['error']))
            else:
                # Отправить как код для лучшей читаемости
                await message.answer(f"<code>{dossier['export_text']}</code>", parse_mode='HTML')
        elif action == "заметка":
            # Добавить заметку в досье
            user = await db.get_user(message.from_user.id)
            user_role = user.get('role', 'Member') if user else 'Member'
            if not check_permission(user_role, 'Moderator'):
                await message.answer(format_error("Недостаточно прав", "Требуется роль: Модератор"))
                return
            
            if len(parts) < 3:
                await message.answer(format_error("Использование: !досье заметка @user [текст заметки]"))
                return
            
            note_text = parts[2] if len(parts) > 2 else "Заметка"
            result = await moderation.add_dossier_note(user_id, message.chat.id, message.from_user.id, note_text)
            if 'error' in result:
                await message.answer(format_error(result['error']))
            else:
                await message.answer(format_success(f"Заметка добавлена в досье пользователя"))
        else:
            # Полное досье
            dossier = await moderation.get_user_dossier(user_id, message.chat.id)
            if 'error' in dossier:
                await message.answer(format_error(dossier['error']))
            else:
                content = f"👤 Пользователь: ID {user_id}\n"
                content += f"⚡ Варнов: {dossier['warn_count']}\n"
                content += f"🏆 Достижений: {len(dossier['achievements'])}\n"
                content += f"💰 Баланс: {format_number(dossier['user'].get('balance', 0))} Слов\n"
                
                if dossier['warns']:
                    content += "\n📋 История предупреждений:\n"
                    for warn in dossier['warns'][:5]:  # Последние 5
                        content += f"  • {warn['reason']} ({warn.get('created_at', '')[:10] if warn.get('created_at') else ''})\n"
                
                keyboard = InlineKeyboardMarkup(row_width=2)
                keyboard.add(
                    InlineKeyboardButton("📝 Кратко", callback_data=f"dossier_brief_{user_id}_{message.chat.id}"),
                    InlineKeyboardButton("📄 Экспорт", callback_data=f"dossier_export_{user_id}_{message.chat.id}")
                )
                await message.answer(
                    format_message("Досье пользователя", content, "📁"),
                    reply_markup=keyboard
                )
    
    async def cmd_clean(message: types.Message):
        """Очистить сообщения: !очистить @user [количество|период|медиа|стикеры|ссылки|все]"""
        # Проверка прав
        user = await db.get_user(message.from_user.id)
        user_role = user.get('role', 'Member') if user else 'Member'
        if not check_permission(user_role, 'Moderator'):
            await message.answer(format_error("Недостаточно прав", "Требуется роль: Модератор"))
            return
        
        # Парсинг: !очистить @user [параметры]
        text = message.text or ""
        parts = text.split()
        
        if len(parts) < 2:
            await message.answer(format_error("Использование: !очистить @user [количество|период|медиа|стикеры|ссылки|все]"))
            return
        
        user_mention = parts[1]
        user_id = await parse_user_mention_advanced(message, user_mention, db)
        if not user_id:
            await message.answer(format_error("Не удалось найти пользователя"))
            return
        
        filter_type = None
        count = None
        period = None
        keyword = None
        
        if len(parts) > 2:
            param = parts[2].lower()
            if param == "все":
                count = None  # Все сообщения
            elif param in ["медиа", "стикеры", "ссылки"]:
                filter_type = param
            elif any(c in param for c in "дчмс"):
                period = param
            elif "содержит" in param and len(parts) > 3:
                keyword = parts[3]
            elif param.isdigit():
                count = int(param)
        
        result = await moderation.delete_messages(
            chat_id=message.chat.id,
            user_id=user_id,
            count=count,
            period=period,
            keyword=keyword,
            filter_type=filter_type
        )
        
        default_msg = f'Удалено {count or "все"} сообщений от @{user_mention}'
        await message.answer(
            format_success(
                f"🗑 {result.get('message', default_msg)}"
            )
        )
    
    async def cmd_find(message: types.Message):
        """Найти сообщения: !найти @user [период|текст|медиа]"""
        user = await db.get_user(message.from_user.id)
        user_role = user.get('role', 'Member') if user else 'Member'
        if not check_permission(user_role, 'Moderator'):
            await message.answer(format_error("Недостаточно прав", "Требуется роль: Модератор"))
            return
        
        text = message.text or ""
        parts = text.split(maxsplit=3)
        
        if len(parts) < 2:
            await message.answer(format_error("Использование: !найти @user [период|текст \"ключевое слово\"|медиа]"))
            return
        
        user_mention = parts[1]
        user_id = await parse_user_mention_advanced(message, user_mention, db)
        if not user_id:
            await message.answer(format_error("Не удалось найти пользователя"))
            return
        
        period = None
        keyword = None
        filter_type = None
        
        if len(parts) > 2:
            if parts[2].lower() == "текст" and len(parts) > 3:
                keyword = parts[3].strip('"\'')
            elif parts[2].lower() == "медиа":
                filter_type = "медиа"
            elif any(c in parts[2] for c in "дчмс"):
                period = parts[2]
        
        result = await moderation.find_messages(
            message.chat.id, user_id, keyword, period, filter_type
        )
        
        await message.answer(format_message("Поиск сообщений", result.get('message', ''), "🔍"))
    
    async def cmd_activity(message: types.Message):
        """Активность пользователя: !активность @user [период]"""
        text = message.text or ""
        parts = text.split()
        
        user_id = message.from_user.id
        period_days = 7
        
        if len(parts) > 1:
            user_mention = parts[1]
            user_id = await parse_user_mention_advanced(message, user_mention, db)
            if not user_id:
                await message.answer(format_error("Не удалось найти пользователя"))
                return
            
            if len(parts) > 2:
                # Парсинг периода
                period_str = parts[2]
                if 'д' in period_str:
                    period_days = int(period_str.replace('д', ''))
        
        result = await moderation.get_user_activity(user_id, message.chat.id, period_days)
        if 'error' in result:
            await message.answer(format_error(result['error']))
        else:
            content = f"📊 Активность за {period_days} дней:\n\n"
            content += f"💬 Сообщений: {result['messages_count']}\n"
            content += f"📅 Сегодня: {result['daily_messages']}\n"
            if result.get('last_message_at'):
                content += f"⏰ Последнее сообщение: {result['last_message_at'][:16]}"
            await message.answer(format_message("Активность", content, "📊"))
    
    async def cmd_limit(message: types.Message):
        """Установить лимит: !лимит @user [тип] [значение] [период] или !лимит @user снять"""
        user = await db.get_user(message.from_user.id)
        user_role = user.get('role', 'Member') if user else 'Member'
        if not check_permission(user_role, 'Moderator'):
            await message.answer(format_error("Недостаточно прав", "Требуется роль: Модератор"))
            return
        
        text = message.text or ""
        parts = text.split()
        
        if len(parts) < 2:
            await message.answer(format_error("Использование: !лимит @user [тип] [значение] [период] или !лимит @user снять [тип]"))
            return
        
        user_mention = parts[1]
        user_id = await parse_user_mention_advanced(message, user_mention, db)
        if not user_id:
            await message.answer(format_error("Не удалось найти пользователя"))
            return
        
        if len(parts) > 2 and parts[2].lower() == "снять":
            limit_type = parts[3] if len(parts) > 3 else None
            if not limit_type:
                await message.answer(format_error("Укажите тип лимита для снятия"))
                return
            result = await moderation.remove_user_limit(user_id, message.chat.id, limit_type)
            await message.answer(format_success(f"Лимит {limit_type} снят с пользователя"))
        else:
            if len(parts) < 4:
                await message.answer(format_error("Использование: !лимит @user [сообщения|команды] [значение] [в_час|в_день]"))
                return
            
            limit_type = parts[2]
            try:
                limit_value = int(parts[3])
            except ValueError:
                await message.answer(format_error("Значение должно быть числом"))
                return
            
            period_type = parts[4] if len(parts) > 4 else "day"
            if "час" in period_type:
                period_type = "hour"
            else:
                period_type = "day"
            
            result = await moderation.set_user_limit(user_id, message.chat.id, limit_type, limit_value, period_type)
            await message.answer(format_success(
                f"Лимит установлен: {limit_type} = {limit_value} в {period_type}"
            ))
    
    async def cmd_reports_queue(message: types.Message):
        """Очередь репортов: !репорты очередь"""
        user = await db.get_user(message.from_user.id)
        user_role = user.get('role', 'Member') if user else 'Member'
        if not check_permission(user_role, 'Moderator'):
            await message.answer(format_error("Недостаточно прав", "Требуется роль: Модератор"))
            return
        
        # Инициализируем модуль репортов
        from modules.reports import ReportsModule
        reports_module = ReportsModule(db, moderation)
        
        result = await reports_module.get_pending_reports(message.chat.id)
        if 'error' in result:
            await message.answer(format_error(result['error']))
        else:
            reports = result.get('reports', [])
            if not reports:
                await message.answer(format_message("Очередь репортов", "📢 Репортов в очереди нет", "📢"))
            else:
                content = f"📢 Очередь репортов ({len(reports)}):\n\n"
                for report in reports[:10]:
                    content += f"#{report['report_id']} - @user{report['reported_user_id']}\n"
                    content += f"  Причина: {report.get('reason', 'Не указана')[:50]}\n\n"
                await message.answer(format_message("Очередь репортов", content, "📢"))
    
    async def cmd_check_spam(message: types.Message):
        """Проверить пользователя в базе антиспам: !проверить @user"""
        user = await db.get_user(message.from_user.id)
        user_role = user.get('role', 'Member') if user else 'Member'
        if not check_permission(user_role, 'Moderator'):
            await message.answer(format_error("Недостаточно прав", "Требуется роль: Модератор"))
            return
        
        text = message.text or ""
        parts = text.split()
        
        if len(parts) < 2:
            await message.answer(format_error("Использование: !проверить @user"))
            return
        
        user_mention = parts[1]
        user_id = await parse_user_mention_advanced(message, user_mention, db)
        if not user_id:
            await message.answer(format_error("Не удалось найти пользователя"))
            return
        
        from modules.spam import SpamModule
        spam_module = SpamModule(db)
        
        result = await spam_module.check_user(user_id)
        if 'error' in result:
            await message.answer(format_error(result['error']))
        else:
            if result['is_spam']:
                content = f"🚫 Пользователь найден в базе антиспам!\n\n"
                content += f"📊 Репортов: {result['report_count']}\n"
                content += f"🌐 Глобальный: {'Да' if result['is_global'] else 'Нет'}\n"
                content += f"💬 Причина: {result.get('reason', 'Не указана')}"
            else:
                content = "✅ Пользователь не найден в базе антиспам"
            await message.answer(format_message("Проверка антиспам", content, "🔍"))
    
    async def cmd_template(message: types.Message):
        """Шаблоны модерации: !шаблон создать/применить [название]"""
        user = await db.get_user(message.from_user.id)
        user_role = user.get('role', 'Member') if user else 'Member'
        if not check_permission(user_role, 'Moderator'):
            await message.answer(format_error("Недостаточно прав", "Требуется роль: Модератор"))
            return
        
        text = message.text or ""
        parts = text.split(maxsplit=3)
        
        if len(parts) < 2:
            await message.answer(format_error("Использование: !шаблон [создать|применить] [название] ..."))
            return
        
        action = parts[1].lower()
        
        if action == "создать":
            if len(parts) < 4:
                await message.answer(format_error("Использование: !шаблон создать [название] [действие=бан период=1д]"))
                return
            
            template_name = parts[2]
            params = parts[3]
            
            action_type = "warn"
            duration = None
            if "бан" in params:
                action_type = "ban"
            elif "мут" in params:
                action_type = "mute"
            
            if "период=" in params:
                duration = params.split("период=")[1].split()[0]
            
            await db.create_moderation_template(
                message.chat.id, template_name, action_type, duration, "По шаблону"
            )
            await message.answer(format_success(f"Шаблон {template_name} создан"))
        
        elif action == "применить":
            if len(parts) < 4:
                await message.answer(format_error("Использование: !шаблон применить [название] @user"))
                return
            
            template_name = parts[2]
            user_mention = parts[3]
            user_id = await parse_user_mention_advanced(message, user_mention, db)
            if not user_id:
                await message.answer(format_error("Не удалось найти пользователя"))
                return
            
            result = await moderation.apply_template(
                message.chat.id, template_name, user_id, message.from_user.id
            )
            if 'error' in result:
                await message.answer(format_error(result['error']))
            else:
                await message.answer(format_success(f"Шаблон {template_name} применен к @{user_mention}"))
    
    async def cmd_restore(message: types.Message):
        """Восстановить: !восстановить @user [сообщения|баланс|варн]"""
        user = await db.get_user(message.from_user.id)
        user_role = user.get('role', 'Member') if user else 'Member'
        if not check_permission(user_role, 'Admin'):
            await message.answer(format_error("Недостаточно прав", "Требуется роль: Admin"))
            return
        
        text = message.text or ""
        parts = text.split()
        
        if len(parts) < 3:
            await message.answer(format_error("Использование: !восстановить @user [сообщения|баланс|варн] [параметры]"))
            return
        
        user_mention = parts[1]
        user_id = await parse_user_mention_advanced(message, user_mention, db)
        if not user_id:
            await message.answer(format_error("Не удалось найти пользователя"))
            return
        
        action = parts[2].lower()
        
        if action == "баланс":
            if len(parts) < 4:
                await message.answer(format_error("Использование: !восстановить @user баланс [сумма]"))
                return
            try:
                amount = int(parts[3])
                await db.add_balance(user_id, amount)
                await message.answer(format_success(f"Баланс восстановлен: +{format_number(amount)} Слов"))
            except ValueError:
                await message.answer(format_error("Сумма должна быть числом"))
        elif action == "варн":
            if len(parts) < 4:
                await message.answer(format_error("Использование: !восстановить @user варн [ID]"))
                return
            try:
                warn_id = int(parts[3])
                # Удалить варн из БД
                async with db.conn.cursor() as cursor:
                    await cursor.execute("DELETE FROM warns WHERE warn_id = ?", (warn_id,))
                    await cursor.execute("UPDATE users SET warns = warns - 1 WHERE user_id = ?", (user_id,))
                    await db.conn.commit()
                await message.answer(format_success(f"Варн #{warn_id} удален"))
            except ValueError:
                await message.answer(format_error("ID должен быть числом"))
        else:
            await message.answer(format_error("Использование: !восстановить @user [баланс|варн] [параметры]"))
    
    # Дополнительные команды (определяем перед обработчиком)
    async def cmd_set_role(message: types.Message):
        """Назначить роль: !роль @user Moderator"""
        if not admin:
            await message.answer(format_error("Модуль администрирования не инициализирован"))
            return
        
        user = await db.get_user(message.from_user.id)
        user_role = user.get('role', 'Member') if user else 'Member'
        if not check_permission(user_role, 'Admin'):
            await message.answer(format_error("Недостаточно прав", "Требуется роль: Admin"))
            return
        
        text = message.text or ""
        parts = text.split(maxsplit=2)
        
        if len(parts) < 3:
            await message.answer(format_error("Использование: !роль @user [роль]\nРоли: Owner, Creator, Admin, Moderator, Helper, VIP, Veteran, Active, Member"))
            return
        
        user_mention = parts[1]
        new_role = parts[2]
        
        user_id = await parse_user_mention_advanced(message, user_mention, db)
        if not user_id:
            await message.answer(format_error("Не удалось найти пользователя"))
            return
        
        result = await admin.set_user_role(user_id, message.chat.id, new_role, message.from_user.id)
        
        if 'error' in result:
            await message.answer(format_error(result['error']))
        else:
            await message.answer(
                format_success(
                    f"Роль изменена: @{user_mention}\n"
                    f"Было: {result['old_role']}\n"
                    f"Стало: {result['new_role']}"
                )
            )
    
    async def cmd_settings(message: types.Message):
        """Настройки чата: !настройки [модуль|приветствие|команды|ключ] [значение]"""
        if not admin:
            await message.answer(format_error("Модуль администрирования не инициализирован"))
            return
        
        user = await db.get_user(message.from_user.id)
        user_role = user.get('role', 'Member') if user else 'Member'
        if not check_permission(user_role, 'Moderator'):
            await message.answer(format_error("Недостаточно прав", "Требуется роль: Модератор"))
            return
        
        text = message.text or ""
        parts = text.split(maxsplit=3)
        
        if len(parts) < 2:
            # Показать текущие настройки
            settings = await admin.get_chat_settings(message.chat.id)
            if 'error' in settings:
                await message.answer(format_error(settings['error']))
            else:
                content = f"⚙️ Настройки чата:\n\n"
                content += f"💰 Экономика: {'✅' if settings['economy_enabled'] else '❌'}\n"
                content += f"🛡️ Модерация: {'✅' if settings['moderation_enabled'] else '❌'}\n"
                content += f"🏰 Кланы: {'✅' if settings['clans_enabled'] else '❌'}\n"
                content += f"🎮 Игры: {'✅' if settings['games_enabled'] else '❌'}\n"
                await message.answer(format_message("Настройки", content, "⚙️"))
            return
        
        subcommand = parts[1].lower()
        
        if subcommand == "модуль":
            if len(parts) < 4:
                await message.answer(format_error("Использование: !настройки модуль [название] [включить|выключить]"))
                return
            module_name = parts[2].lower()
            action = parts[3].lower()
            
            enabled = action in ['включить', 'вкл', 'on', '1', 'true', 'да']
            setting_map = {
                'экономика': 'economy_enabled',
                'модерация': 'moderation_enabled',
                'кланы': 'clans_enabled',
                'игры': 'games_enabled'
            }
            
            if module_name not in setting_map:
                await message.answer(format_error(f"Неизвестный модуль. Доступны: {', '.join(setting_map.keys())}"))
                return
            
            result = await admin.update_chat_setting(
                message.chat.id, setting_map[module_name], enabled, message.from_user.id
            )
            if 'error' in result:
                await message.answer(format_error(result['error']))
            else:
                await message.answer(format_success(f"Модуль '{module_name}' {'включен' if enabled else 'выключен'}"))
        
        elif subcommand == "приветствие":
            if len(parts) < 3:
                await message.answer(format_error("Использование: !настройки приветствие [включить|выключить|текст \"...\"]"))
                return
            action = parts[2].lower()
            if action == "включить":
                await db.update_chat(message.chat.id, welcome_message="Добро пожаловать, {username}!")
                await message.answer(format_success("Приветствие включено"))
            elif action == "выключить":
                await db.update_chat(message.chat.id, welcome_message=None)
                await message.answer(format_success("Приветствие выключено"))
            elif action == "текст" and len(parts) > 3:
                welcome_text = parts[3].strip('"\'')
                await db.update_chat(message.chat.id, welcome_message=welcome_text)
                await message.answer(format_success(f"Текст приветствия установлен: {welcome_text}"))
            else:
                await message.answer(format_error("Использование: !настройки приветствие [включить|выключить|текст \"...\"]"))
        
        else:
            # Старый формат для обратной совместимости
            setting_key = parts[1]
            setting_value = parts[2] if len(parts) > 2 else None
            
            if setting_value is None:
                await message.answer(format_error("Использование: !настройки [модуль|приветствие|ключ] [значение]"))
                return
            
            # Преобразовать значение
            if setting_value.lower() in ['1', 'true', 'вкл', 'on', 'да', 'включить']:
                setting_value = True
            elif setting_value.lower() in ['0', 'false', 'выкл', 'off', 'нет', 'выключить']:
                setting_value = False
            
            result = await admin.update_chat_setting(
                message.chat.id, setting_key, setting_value, message.from_user.id
            )
            
            if 'error' in result:
                await message.answer(format_error(result['error']))
            else:
                await message.answer(
                    format_success(
                        f"Настройка обновлена:\n{setting_key} = {setting_value}"
                    )
                )
    
    async def cmd_settings_panel(message: types.Message):
        """Открыть панель настроек бота: !настройки-бота"""
        # Используем новый модуль настроек через inline-кнопки
        if settings_module:
            from handlers.settings_commands import SettingsCommands
            settings_cmd = SettingsCommands(db, settings_module)
            await settings_cmd.cmd_settings_menu(message)
        else:
            await message.answer(format_error("Модуль настроек не инициализирован"))
    
    async def cmd_dice(message: types.Message):
        """Игра в кубы: !куб [ставка]"""
        if not games:
            await message.answer(format_error("Модуль игр не инициализирован"))
            return
        
        text = message.text or ""
        parts = text.split()
        
        if len(parts) < 2:
            await message.answer(format_error("Использование: !куб [ставка]"))
            return
        
        try:
            bet = int(parts[1])
            if bet <= 0:
                raise ValueError
        except ValueError:
            await message.answer(format_error("Ставка должна быть положительным числом"))
            return
        
        result = await games.roll_dice(message.from_user.id, bet)
        
        if 'error' in result:
            await message.answer(format_error(result['error']))
        else:
            await message.answer(
                format_message(
                    "Игра в кубы",
                    result['message'],
                    "🎲"
                )
            )
    
    async def cmd_duel(message: types.Message):
        """Дуэль: !дуэль @user [ставка]"""
        if not games:
            await message.answer(format_error("Модуль игр не инициализирован"))
            return
        
        text = message.text or ""
        parts = text.split()
        
        if len(parts) < 2:
            await message.answer(format_error("Использование: !дуэль @user [ставка]"))
            return
        
        user_mention = parts[1]
        bet = int(parts[2]) if len(parts) > 2 and parts[2].isdigit() else 100
        
        user_id = await parse_user_mention_advanced(message, user_mention, db)
        if not user_id:
            await message.answer(format_error("Не удалось найти пользователя"))
            return
        
        result = await games.create_duel(
            message.from_user.id, user_id, message.chat.id, bet
        )
        
        if 'error' in result:
            await message.answer(format_error(result['error']))
        else:
            from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton
            keyboard = InlineKeyboardMarkup(row_width=2)
            keyboard.add(
                InlineKeyboardButton("✅ Принять", callback_data=f"duel_accept_{result.get('duel_id', 0)}_{user_id}"),
                InlineKeyboardButton("❌ Отклонить", callback_data=f"duel_decline_{result.get('duel_id', 0)}_{user_id}")
            )
            await message.answer(
                format_message(
                    "Дуэль создана",
                    f"⚔️ Вызов от @{message.from_user.username or message.from_user.first_name}\n"
                    f"Противник: @{user_mention}\n"
                    f"Ставка: {format_number(bet)} Слов",
                    "⚔️"
                ),
                reply_markup=keyboard
            )
    
    async def cmd_report(message: types.Message):
        """Репорт: !репорт @user причина (или реплай на сообщение)"""
        text = message.text or ""
        parts = text.split(maxsplit=2)
        
        if message.reply_to_message:
            # Репорт по реплаю
            reported_user_id = message.reply_to_message.from_user.id
            reason = parts[1] if len(parts) > 1 else "Не указана"
        else:
            if len(parts) < 2:
                await message.answer(format_error("Использование: !репорт @user причина\nИли реплай на сообщение: !репорт причина"))
                return
            
            user_mention = parts[1]
            reason = parts[2] if len(parts) > 2 else "Не указана"
            
            reported_user_id = await parse_user_mention_advanced(message, user_mention, db)
            if not reported_user_id:
                await message.answer(format_error("Не удалось найти пользователя"))
                return
        
        report_id = await db.create_report(
            message.chat.id,
            message.from_user.id,
            reported_user_id,
            message.reply_to_message.message_id if message.reply_to_message else None,
            reason
        )
        
        await message.answer(
            format_success(
                f"Репорт создан (#{report_id})\n"
                f"Модераторы будут уведомлены"
            )
        )
    
    async def cmd_reputation_plus(message: types.Message):
        """Плюс репутации: + @user"""
        text = message.text or ""
        parts = text.split(maxsplit=1)
        
        if len(parts) < 2:
            await message.answer(format_error("Использование: + @user"))
            return
        
        user_mention = parts[1]
        user_id = await parse_user_mention_advanced(message, user_mention, db)
        if not user_id:
            await message.answer(format_error("Не удалось найти пользователя"))
            return
        
        if user_id == message.from_user.id:
            await message.answer(format_error("Нельзя повысить репутацию самому себе"))
            return
        
        # Проверить лимит (можно улучшить)
        target_user = await db.get_user(user_id)
        current_rep = target_user.get('reputation', 0) if target_user else 0
        await db.update_user(user_id, reputation=current_rep + 1)
        
        await message.answer(
            format_success(
                f"Репутация повышена: @{user_mention}\n"
                f"+1 к репутации"
            )
        )
    
    async def cmd_reputation_minus(message: types.Message):
        """Минус репутации: - @user"""
        user_role = await get_user_role_with_chat_status(message.from_user.id, message.chat.id)
        if not check_permission(user_role, 'Moderator'):
            await message.answer(format_error("Недостаточно прав", "Требуется роль: Модератор"))
            return
        
        text = message.text or ""
        parts = text.split(maxsplit=1)
        
        if len(parts) < 2:
            await message.answer(format_error("Использование: - @user"))
            return
        
        user_mention = parts[1]
        user_id = await parse_user_mention_advanced(message, user_mention, db)
        if not user_id:
            await message.answer(format_error("Не удалось найти пользователя"))
            return
        
        # Записать в лог
        today = datetime.now().date().isoformat()
        async with db.conn.cursor() as cursor:
            await cursor.execute("""
                INSERT INTO reputation_log (from_user_id, to_user_id, type, date, created_at)
                VALUES (?, ?, 'minus', ?, ?)
            """, (message.from_user.id, user_id, today, datetime.now().isoformat()))
            await db.conn.commit()
        
        target_user = await db.get_user(user_id)
        current_rep = target_user.get('reputation', 0) if target_user else 0
        await db.update_user(user_id, reputation=max(0, current_rep - 1))
        
        await message.answer(
            format_success(
                f"⭐ Репутация понижена: @{user_mention}\n"
                f"-1 к репутации (текущая: {max(0, current_rep - 1)})"
            )
        )
    
    async def cmd_reputation_top(message: types.Message):
        """Топ по репутации: !репутация топ"""
        result = await economy.get_top_users(message.chat.id, "reputation", 10)
        if 'error' in result:
            await message.answer(format_error(result['error']))
        else:
            if not result.get('users'):
                await message.answer(format_message("Топ по репутации", "Пользователей пока нет", "⭐"))
            else:
                content = "⭐ Топ-10 по репутации:\n\n"
                medals = ["🥇", "🥈", "🥉"]
                for user in result['users']:
                    medal = medals[user['position'] - 1] if user['position'] <= 3 else f"{user['position']}."
                    content += f"{medal} @{user['username']}: {user['value']}\n"
                await message.answer(format_message("Топ по репутации", content, "⭐"))
    
    async def cmd_reputation_info(message: types.Message):
        """Информация о репутации: !репутация [@user]"""
        text = message.text or ""
        parts = text.split(maxsplit=1)
        
        user_id = message.from_user.id
        if len(parts) > 1:
            user_mention = parts[1]
            user_id = await parse_user_mention_advanced(message, user_mention, db)
            if not user_id:
                await message.answer(format_error("Не удалось найти пользователя"))
                return
        
        user = await db.get_user(user_id)
        if not user:
            await message.answer(format_error("Пользователь не найден"))
            return
        
        # Посчитать плюсы и минусы
        async with db.conn.cursor() as cursor:
            await cursor.execute("""
                SELECT type, COUNT(*) as count 
                FROM reputation_log 
                WHERE to_user_id = ?
                GROUP BY type
            """, (user_id,))
            rows = await cursor.fetchall()
            plus_count = 0
            minus_count = 0
            for row in rows:
                if dict(row)['type'] == 'plus':
                    plus_count = dict(row)['count']
                elif dict(row)['type'] == 'minus':
                    minus_count = dict(row)['count']
        
        content = f"⭐ Репутация пользователя\n\n"
        content += f"📊 Текущая репутация: {user.get('reputation', 0)}\n"
        content += f"➕ Получено плюсов: {plus_count}\n"
        content += f"➖ Получено минусов: {minus_count}\n"
        
        await message.answer(format_message("Репутация", content, "⭐"))
    
    async def cmd_achievements_list(message: types.Message):
        """Показать список наград: !награды [@user]"""
        text = message.text or ""
        parts = text.split(maxsplit=1)
        
        user_id = message.from_user.id
        if len(parts) > 1:
            user_mention = parts[1]
            user_id = await parse_user_mention_advanced(message, user_mention, db)
            if not user_id:
                await message.answer(format_error("Не удалось найти пользователя"))
                return
        
        user = await db.get_user(user_id)
        if not user:
            await message.answer(format_error("Пользователь не найден"))
            return
        
        achievements_list = await achievements.get_user_achievements(user_id, message.chat.id)
        
        if not achievements_list:
            username = user.get('username') or user.get('first_name', 'Пользователь')
            await message.answer(format_message("Награды", f"🏆 У @{username} пока нет наград", "🏆"))
        else:
            username = user.get('username') or user.get('first_name', 'Пользователь')
            content = f"🏆 Награды @{username}:\n\n"
            
            level_names = {
                1: "Бронза", 2: "Бронза+", 3: "Серебро", 4: "Серебро+", 5: "Золото",
                6: "Золото+", 7: "Платина", 8: "Платина+", 9: "Алмаз", 10: "Легенда"
            }
            
            for idx, achievement in enumerate(achievements_list[:20], 1):  # Показываем до 20
                level = achievement.get('level', 1)
                level_name = level_names.get(level, f"Уровень {level}")
                reason = achievement.get('reason', 'Не указана')
                created_at = achievement.get('created_at', '')
                date_str = created_at[:10] if created_at else 'Неизвестно'
                
                content += f"{idx}. {level_name} ({level}⭐)\n"
                content += f"   💬 {reason}\n"
                if achievement.get('title'):
                    content += f"   👑 Титул: {achievement['title']}\n"
                content += f"   📅 {date_str}\n\n"
            
            if len(achievements_list) > 20:
                content += f"... и еще {len(achievements_list) - 20} наград"
            
            await message.answer(format_message("Награды", content, "🏆"))
    
    async def cmd_warns_list(message: types.Message):
        """Показать список варнов: !варны [@user]"""
        text = message.text or ""
        parts = text.split(maxsplit=1)
        
        user_id = message.from_user.id
        if len(parts) > 1:
            user_mention = parts[1]
            user_id = await parse_user_mention_advanced(message, user_mention, db)
            if not user_id:
                await message.answer(format_error("Не удалось найти пользователя"))
                return
        
        user = await db.get_user(user_id)
        if not user:
            await message.answer(format_error("Пользователь не найден"))
            return
        
        warns_list = await db.get_warns(user_id, message.chat.id)
        
        if not warns_list:
            username = user.get('username') or user.get('first_name', 'Пользователь')
            await message.answer(format_message("Варны", f"⚡ У @{username} нет варнов", "⚡"))
        else:
            username = user.get('username') or user.get('first_name', 'Пользователь')
            content = f"⚡ Варны @{username} (всего: {len(warns_list)}):\n\n"
            
            for idx, warn in enumerate(warns_list[:20], 1):  # Показываем до 20
                warn_id = warn.get('warn_id', idx)
                reason = warn.get('reason', 'Не указана')
                category = warn.get('category', 'Общее')
                created_at = warn.get('created_at', '')
                date_str = created_at[:10] if created_at else 'Неизвестно'
                
                content += f"{idx}. ID: {warn_id}\n"
                content += f"   💬 {reason}\n"
                content += f"   📂 Категория: {category}\n"
                content += f"   📅 {date_str}\n\n"
            
            if len(warns_list) > 20:
                content += f"... и еще {len(warns_list) - 20} варнов"
            
            await message.answer(format_message("Варны", content, "⚡"))
    
    async def cmd_remove_warn(message: types.Message):
        """Снять варн: !снять варн @user [ID варна]"""
        user_role = await get_user_role_with_chat_status(message.from_user.id, message.chat.id)
        if not check_permission(user_role, 'Moderator'):
            await message.answer(format_error("Недостаточно прав", "Требуется роль: Модератор"))
            return
        
        text = message.text or ""
        parts = text.split(maxsplit=3)
        
        if len(parts) < 3:
            await message.answer(format_error("Использование: !снять варн @user [ID варна]\nЕсли ID не указан, будет снят последний варн"))
            return
        
        user_mention = parts[2]
        user_id = await parse_user_mention_advanced(message, user_mention, db)
        if not user_id:
            await message.answer(format_error("Не удалось найти пользователя"))
            return
        
        # Проверяем, есть ли ID варна
        warn_id = None
        if len(parts) > 3:
            try:
                warn_id = int(parts[3])
            except ValueError:
                await message.answer(format_error("ID варна должен быть числом"))
                return
        
        result = await moderation.remove_warn(user_id, message.chat.id, warn_id)
        
        if 'error' in result:
            await message.answer(format_error(result['error']))
        else:
            username = user_mention.lstrip('@')
            await message.answer(format_success(
                f"⚡ Варн снят с @{username}\n"
                f"Осталось варнов: {result['warn_count']}"
            ))
    
    async def cmd_buy_warn_remove(message: types.Message):
        """Снять варн за деньги: !снять пред [ID варна] или !снять пред"""
        user_id = message.from_user.id
        chat_id = message.chat.id
        
        # Получаем цену из настроек, если доступен модуль настроек
        WARN_REMOVE_COST = 3500  # Цена по умолчанию
        if settings_module:
            try:
                custom_cost = await settings_module.get_command_price('warn_remove', chat_id)
                if custom_cost is not None:
                    WARN_REMOVE_COST = custom_cost
            except Exception:
                pass  # Используем цену по умолчанию при ошибке
        
        # Проверяем баланс
        balance = await economy.get_balance(user_id)
        if balance < WARN_REMOVE_COST:
            await message.answer(format_error(
                f"Недостаточно средств",
                f"Для снятия варна нужно {format_number(WARN_REMOVE_COST)} Слов, у вас {format_number(balance)} Слов"
            ))
            return
        
        # Получаем варны пользователя
        warns_list = await db.get_warns(user_id, chat_id)
        if not warns_list:
            await message.answer(format_error("У вас нет варнов для снятия"))
            return
        
        # Парсим команду
        text = message.text or ""
        parts = text.split()
        
        warn_id = None
        if len(parts) > 2:
            try:
                warn_id = int(parts[2])
            except ValueError:
                await message.answer(format_error("ID варна должен быть числом"))
                return
        
        # Если ID не указан, берем последний варн
        if not warn_id:
            target_warn = warns_list[0]  # Первый в списке (самый последний по времени)
            warn_id = target_warn.get('warn_id')
        else:
            # Проверяем, что варн принадлежит пользователю
            warn_found = False
            for warn in warns_list:
                if warn.get('warn_id') == warn_id:
                    warn_found = True
                    break
            if not warn_found:
                await message.answer(format_error(f"Варн #{warn_id} не найден или не принадлежит вам"))
                return
        
        # Списываем средства
        await db.subtract_balance(user_id, WARN_REMOVE_COST)
        
        # Удаляем варн
        result = await moderation.remove_warn(user_id, chat_id, warn_id)
        
        if 'error' in result:
            # Возвращаем деньги при ошибке
            await db.add_balance(user_id, WARN_REMOVE_COST)
            await message.answer(format_error(result['error']))
        else:
            new_balance = await economy.get_balance(user_id)
            await message.answer(format_success(
                f"⚡ Варн #{warn_id} снят!\n"
                f"💰 Потрачено: {format_number(WARN_REMOVE_COST)} Слов\n"
                f"💵 Остаток баланса: {format_number(new_balance)} Слов\n"
                f"📊 Осталось варнов: {result['warn_count']}"
            ))
    
    async def cmd_fine(message: types.Message):
        """Штраф: !штраф @user [сумма] причина"""
        user = await db.get_user(message.from_user.id)
        user_role = user.get('role', 'Member') if user else 'Member'
        if not check_permission(user_role, 'Moderator'):
            await message.answer(format_error("Недостаточно прав", "Требуется роль: Модератор"))
            return
        
        text = message.text or ""
        parts = text.split(maxsplit=3)
        
        if len(parts) < 3:
            await message.answer(format_error("Использование: !штраф @user [сумма] причина"))
            return
        
        user_mention = parts[1]
        try:
            amount = int(parts[2])
        except ValueError:
            await message.answer(format_error("Сумма должна быть числом"))
            return
        
        reason = parts[3] if len(parts) > 3 else "Штраф за нарушение правил"
        
        user_id = await parse_user_mention_advanced(message, user_mention, db)
        if not user_id:
            await message.answer(format_error("Не удалось найти пользователя"))
            return
        
        # Списывать средства
        target_user = await db.get_user(user_id)
        if not target_user:
            await message.answer(format_error("Пользователь не найден"))
            return
        
        balance = target_user.get('balance', 0)
        if balance < amount:
            # Если недостаточно средств, списать всё что есть
            await db.update_user(user_id, balance=0)
            actual_amount = balance
        else:
            await db.subtract_balance(user_id, amount)
            actual_amount = amount
        
        await message.answer(format_success(
            f"💰 Штраф наложен на @{user_mention}\n"
            f"💵 Сумма: {format_number(actual_amount)} Слов\n"
            f"💬 Причина: {reason}\n"
            f"💵 Остаток баланса: {format_number(max(0, balance - actual_amount))} Слов"
        ))
    
    async def cmd_vip(message: types.Message):
        """VIP команды: !вип купить/статус"""
        if not vip:
            await message.answer(format_error("Модуль VIP не инициализирован"))
            return
        
        text = message.text or ""
        parts = text.split()
        
        if len(parts) < 2:
            await message.answer(format_error("Использование: !вип [купить|статус]"))
            return
        
        action = parts[1].lower()
        
        if action == "купить":
            if len(parts) < 3:
                await message.answer(format_error("Использование: !вип купить [7|30|90]"))
                return
            try:
                days = int(parts[2])
            except ValueError:
                await message.answer(format_error("Количество дней должно быть числом"))
                return
            
            result = await vip.purchase_vip(message.from_user.id, days, message.chat.id)
            if 'error' in result:
                await message.answer(format_error(result['error']))
            else:
                await message.answer(format_success(
                    f"💎 VIP статус куплен на {days} дней!\n"
                    f"💰 Стоимость: {format_number(result['price'])} Слов\n"
                    f"💵 Остаток: {format_number(result['new_balance'])} Слов\n"
                    f"⏰ Действует до: {result['vip_until'][:16]}"
                ))
        
        elif action == "статус":
            result = await vip.check_vip_status(message.from_user.id)
            if result['is_vip']:
                await message.answer(format_message(
                    "VIP Статус",
                    f"💎 Статус: Активен\n"
                    f"⏰ Действует до: {result['vip_until'][:16]}\n"
                    f"📅 Осталось дней: {result['days_left']}",
                    "💎"
                ))
            else:
                await message.answer(format_message(
                    "VIP Статус",
                    "💎 Статус: Не активен\n"
                    "💰 Купить: !вип купить [7|30|90]",
                    "💎"
                ))
    
    async def cmd_profile(message: types.Message):
        """Профиль: !профиль [@user]"""
        from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton
        
        text = message.text or ""
        parts = text.split(maxsplit=1)
        
        if len(parts) > 1:
            user_mention = parts[1]
            user_id = await parse_user_mention_advanced(message, user_mention, db)
            if not user_id:
                await message.answer(format_error("Не удалось найти пользователя"))
                return
        else:
            user_id = message.from_user.id
        
        user = await db.get_user(user_id)
        if not user:
            await message.answer(format_error("Пользователь не найден"))
            return
        
        achievements_list = await achievements.get_user_achievements(user_id, message.chat.id)
        
        content = f"👤 Пользователь: {user.get('first_name', 'Неизвестно')}\n"
        content += f"💵 Баланс: {format_number(user.get('balance', 0))} Слов\n"
        content += f"⭐ Репутация: {user.get('reputation', 0)}\n"
        content += f"📊 Уровень: {user.get('level', 1)}\n"
        content += f"🏆 Достижений: {len(achievements_list)}\n"
        content += f"👑 Роль: {user.get('role', 'Member')}\n"
        
        if user.get('custom_title'):
            content += f"💎 Титул: {user.get('custom_title', '')}\n"
        
        keyboard = InlineKeyboardMarkup(row_width=2)
        keyboard.add(
            InlineKeyboardButton("📊 Статистика", callback_data=f"stats_{user_id}"),
            InlineKeyboardButton("📁 Досье", callback_data=f"dossier_full_{user_id}_{message.chat.id}"),
            InlineKeyboardButton("🏆 Награды", callback_data=f"achievements_{user_id}_{message.chat.id}"),
            InlineKeyboardButton("⚡ Варны", callback_data=f"warns_{user_id}_{message.chat.id}")
        )
        
        await message.answer(
            format_message("Профиль пользователя", content, "👤"),
            reply_markup=keyboard
        )
    
    async def cmd_create_clan(message: types.Message):
        """Создать клан: !кланосновать [тег] [название]"""
        if not social:
            await message.answer(format_error("Модуль социальных функций не инициализирован"))
            return
        
        text = message.text or ""
        parts = text.split(maxsplit=2)
        
        if len(parts) < 3:
            await message.answer(format_error("Использование: !кланосновать [тег] [название]"))
            return
        
        tag = parts[1]
        name = parts[2]
        
        result = await social.create_clan(message.from_user.id, message.chat.id, tag, name)
        
        if 'error' in result:
            await message.answer(format_error(result['error']))
        else:
            await message.answer(
                format_success(
                    f"Клан создан!\n"
                    f"Тег: {tag}\n"
                    f"Название: {name}"
                )
            )
    
    async def cmd_bookmark(message: types.Message):
        """Закладка: !закладка [добавить|список|поиск|категория] [параметры]"""
        if not utils:
            await message.answer(format_error("Модуль утилит не инициализирован"))
            return
        
        text = message.text or ""
        parts = text.split(maxsplit=3)
        
        if len(parts) < 2:
            await message.answer(format_error("Использование: !закладка [добавить|список|поиск|категория]"))
            return
        
        action = parts[1].lower()
        
        if action == "добавить":
            if not message.reply_to_message:
                await message.answer(format_error("Ответьте на сообщение для добавления в закладки"))
                return
            
            title = parts[2] if len(parts) > 2 else None
            category = parts[3] if len(parts) > 3 else None
            
            result = await utils.add_bookmark(
                message.from_user.id,
                message.chat.id,
                message.reply_to_message.message_id,
                title
            )
            
            if 'error' in result:
                await message.answer(format_error(result['error']))
            else:
                if category:
                    await utils.add_bookmark_to_category(
                        result['bookmark_id'], category,
                        message.from_user.id, message.chat.id
                    )
                await message.answer(format_success(f"Закладка сохранена: {result['title']}"))
        
        elif action == "список":
            bookmarks = await utils.get_bookmarks(message.from_user.id, message.chat.id)
            if not bookmarks:
                await message.answer(format_message("Закладки", "У вас нет закладок", "📌"))
            else:
                content = "📌 Ваши закладки:\n\n"
                for bm in bookmarks[:20]:
                    content += f"• {bm.get('title', 'Без названия')}"
                    if bm.get('category'):
                        content += f" ({bm['category']})"
                    content += "\n"
                await message.answer(format_message("Закладки", content, "📌"))
        
        elif action == "поиск":
            if len(parts) < 3:
                await message.answer(format_error("Использование: !закладка поиск [запрос]"))
                return
            query = parts[2]
            results = await utils.search_bookmarks(message.from_user.id, message.chat.id, query)
            if not results:
                await message.answer(format_message("Поиск закладок", f"По запросу '{query}' ничего не найдено", "🔍"))
            else:
                content = f"🔍 Результаты поиска '{query}':\n\n"
                for bm in results[:10]:
                    content += f"• {bm.get('title', 'Без названия')}\n"
                await message.answer(format_message("Поиск закладок", content, "🔍"))
        
        elif action == "категория":
            if len(parts) < 3:
                await message.answer(format_error("Использование: !закладка категория список или !закладка категория [ID] [название]"))
                return
            if parts[2].lower() == "список":
                categories = await utils.get_bookmark_categories(message.from_user.id, message.chat.id)
                if not categories:
                    await message.answer(format_message("Категории закладок", "У вас нет категорий", "📌"))
                else:
                    content = "📌 Категории закладок:\n\n"
                    for cat in categories:
                        content += f"• {cat}\n"
                    await message.answer(format_message("Категории закладок", content, "📌"))
            else:
                if len(parts) < 4:
                    await message.answer(format_error("Использование: !закладка категория [ID] [название]"))
                    return
                try:
                    bookmark_id = int(parts[2])
                    category = parts[3]
                    result = await utils.add_bookmark_to_category(
                        bookmark_id, category, message.from_user.id, message.chat.id
                    )
                    if 'error' in result:
                        await message.answer(format_error(result['error']))
                    else:
                        await message.answer(format_success(f"Категория '{category}' добавлена к закладке"))
                except ValueError:
                    await message.answer(format_error("ID должен быть числом"))
    
    async def cmd_note(message: types.Message):
        """Заметка: !заметка создать/список/напоминание [параметры]"""
        if not utils:
            await message.answer(format_error("Модуль утилит не инициализирован"))
            return
        
        text = message.text or ""
        parts = text.split(maxsplit=3)
        
        if len(parts) < 2:
            # Если нет подкоманды, создаем заметку (для обратной совместимости)
            if len(text.split(maxsplit=1)) < 2:
                await message.answer(format_error("Использование: !заметка [создать|список|напоминание] или !заметка [текст]"))
                return
            content = text.split(maxsplit=1)[1]
            result = await utils.add_note(message.from_user.id, message.chat.id, content)
            if 'error' in result:
                await message.answer(format_error(result['error']))
            else:
                await message.answer(format_success("Заметка сохранена"))
            return
        
        action = parts[1].lower()
        
        if action == "создать":
            if len(parts) < 3:
                await message.answer(format_error("Использование: !заметка создать [текст]"))
                return
            content = parts[2]
            is_public = len(parts) > 3 and parts[3].lower() == "публичная"
            
            result = await utils.add_note(
                message.from_user.id, message.chat.id, content, is_public=is_public
            )
            if 'error' in result:
                await message.answer(format_error(result['error']))
            else:
                await message.answer(format_success(f"Заметка сохранена: {content[:50]}"))
        
        elif action == "список":
            async with db.conn.cursor() as cursor:
                await cursor.execute("""
                    SELECT * FROM notes 
                    WHERE user_id = ? AND chat_id = ?
                    ORDER BY created_at DESC LIMIT 20
                """, (message.from_user.id, message.chat.id))
                rows = await cursor.fetchall()
                notes = [dict(row) for row in rows]
            
            if not notes:
                await message.answer(format_message("Заметки", "У вас нет заметок", "📝"))
            else:
                content = "📝 Ваши заметки:\n\n"
                for note in notes:
                    content += f"• {note.get('content', '')[:50]}\n"
                await message.answer(format_message("Заметки", content, "📝"))
        
        elif action == "напоминание":
            if len(parts) < 4:
                await message.answer(format_error("Использование: !заметка напоминание [ID] [время]"))
                return
            try:
                note_id = int(parts[2])
                reminder_time = parts[3]
                result = await utils.create_note_reminder(
                    note_id, reminder_time, message.from_user.id, message.chat.id
                )
                if 'error' in result:
                    await message.answer(format_error(result['error']))
                else:
                    await message.answer(format_success(f"Напоминание создано на {reminder_time}"))
            except ValueError:
                await message.answer(format_error("ID должен быть числом"))
    
    async def cmd_timer(message: types.Message):
        """Таймер: !таймер создать/список/удалить [параметры]"""
        if not utils:
            await message.answer(format_error("Модуль утилит не инициализирован"))
            return
        
        text = message.text or ""
        parts = text.split(maxsplit=3)
        
        if len(parts) < 2:
            await message.answer(format_error("Использование: !таймер [создать|список|удалить] или !таймер [минуты] [сообщение]"))
            return
        
        action = parts[1].lower()
        
        # Для обратной совместимости: если первая часть - число, то это старая команда
        try:
            minutes = int(parts[1])
            if len(parts) >= 3:
                timer_message = parts[2]
                result = await utils.create_timer(message.from_user.id, message.chat.id, minutes, timer_message)
                if 'error' in result:
                    await message.answer(format_error(result['error']))
                else:
                    await message.answer(format_success(f"Таймер создан на {minutes} минут\nСообщение: {timer_message}"))
                return
        except ValueError:
            pass  # Это не число, продолжаем с новой логикой
        
        if action == "создать":
            if len(parts) < 4:
                await message.answer(format_error("Использование: !таймер создать [минуты] [сообщение]"))
                return
            try:
                minutes = int(parts[2])
                if minutes <= 0:
                    raise ValueError
            except ValueError:
                await message.answer(format_error("Количество минут должно быть положительным числом"))
                return
            timer_message = parts[3]
            result = await utils.create_timer(message.from_user.id, message.chat.id, minutes, timer_message)
            if 'error' in result:
                await message.answer(format_error(result['error']))
            else:
                await message.answer(format_success(f"Таймер создан на {minutes} минут: {timer_message}"))
        
        elif action == "список":
            timers = await utils.get_timers(message.chat.id, message.from_user.id)
            if not timers:
                await message.answer(format_message("Таймеры", "Активных таймеров нет", "⏰"))
            else:
                content = "⏰ Активные таймеры:\n\n"
                for timer in timers[:10]:
                    content += f"• ID: {timer.get('timer_id', '')} - {timer.get('message', '')[:30]}\n"
                await message.answer(format_message("Таймеры", content, "⏰"))
        
        elif action == "удалить":
            if len(parts) < 3:
                await message.answer(format_error("Использование: !таймер удалить [ID]"))
                return
            try:
                timer_id = int(parts[2])
                async with db.conn.cursor() as cursor:
                    await cursor.execute("""
                        UPDATE timers SET status = 'finished' 
                        WHERE timer_id = ? AND created_by = ?
                    """, (timer_id, message.from_user.id))
                    await db.conn.commit()
                await message.answer(format_success("Таймер удален"))
            except ValueError:
                await message.answer(format_error("ID должен быть числом"))
    
    async def cmd_marriage(message: types.Message):
        """Брак: !брак предложить @user, !брак принять @user, !брак развод @user"""
        if not social:
            await message.answer(format_error("Модуль социальных функций не инициализирован"))
            return
        
        text = message.text or ""
        parts = text.split(maxsplit=2)
        
        if len(parts) < 2:
            await message.answer(format_error("Использование: !брак [предложить|принять|развод] @user"))
            return
        
        action = parts[1].lower()
        
        if action == "предложить":
            if len(parts) < 3:
                await message.answer(format_error("Использование: !брак предложить @user"))
                return
            
            user_mention = parts[2]
            user_id = await parse_user_mention_advanced(message, user_mention, db)
            if not user_id:
                await message.answer(format_error("Не удалось найти пользователя"))
                return
            
            result = await social.propose_marriage(
                message.from_user.id, user_id, message.chat.id
            )
            
            if 'error' in result:
                await message.answer(format_error(result['error']))
            else:
                await message.answer(
                    format_message(
                        "💍 Предложение брака",
                        f"👤 @{message.from_user.username or message.from_user.first_name} "
                        f"предлагает брак @{user_mention}\n"
                        f"💰 Потрачено на кольцо: {format_number(result['ring_cost'])} Слов\n"
                        f"💬 Ожидается ответ...",
                        "💍"
                    )
                )
        
        elif action == "принять":
            if len(parts) < 3:
                await message.answer(format_error("Использование: !брак принять @user"))
                return
            
            user_mention = parts[2]
            proposer_id = await parse_user_mention_advanced(message, user_mention, db)
            if not proposer_id:
                await message.answer(format_error("Не удалось найти пользователя"))
                return
            
            result = await social.accept_marriage(
                message.from_user.id, proposer_id, message.chat.id
            )
            
            if 'error' in result:
                await message.answer(format_error(result['error']))
            else:
                await message.answer(
                    format_message(
                        "💒 Бракосочетание!",
                        f"👰 @{user_mention} 💒 @{message.from_user.username or message.from_user.first_name}\n"
                        f"🎉 Поздравляем с бракосочетанием!\n"
                        f"💍 Брак зарегистрирован",
                        "💒"
                    )
                )
        
        elif action == "развод":
            if len(parts) < 3:
                await message.answer(format_error("Использование: !брак развод @user [причина]"))
                return
            
            user_mention = parts[2]
            partner_id = await parse_user_mention_advanced(message, user_mention, db)
            if not partner_id:
                await message.answer(format_error("Не удалось найти пользователя"))
                return
            
            reason = parts[3] if len(parts) > 3 else "Не указана"
            
            result = await social.divorce(
                message.from_user.id, partner_id, message.chat.id, reason
            )
            
            if 'error' in result:
                await message.answer(format_error(result['error']))
            else:
                await message.answer(
                    format_success(
                        f"Развод оформлен\n"
                        f"👤 @{user_mention} и @{message.from_user.username or message.from_user.first_name}\n"
                        f"💬 Причина: {reason}"
                    )
                )
        
        else:
            await message.answer(format_error("Использование: !брак [предложить|принять|развод] @user"))
    
    async def cmd_event(message: types.Message):
        """Событие: !событие создать [название] [дата] [описание]"""
        if not events:
            await message.answer(format_error("Модуль событий не инициализирован"))
            return
        
        text = message.text or ""
        parts = text.split(maxsplit=4)
        
        if len(parts) < 2:
            await message.answer(format_error("Использование: !событие создать [название] [дата YYYY-MM-DD HH:MM] [описание]"))
            return
        
        if parts[1].lower() == "создать":
            if len(parts) < 4:
                await message.answer(format_error("Использование: !событие создать [название] [дата YYYY-MM-DD HH:MM]"))
                return
            
            title = parts[2]
            event_date = parts[3]
            description = parts[4] if len(parts) > 4 else None
            
            result = await events.create_event(
                message.chat.id,
                message.from_user.id,
                title,
                event_date,
                description
            )
            
            if 'error' in result:
                await message.answer(format_error(result['error']))
            else:
                await message.answer(
                    format_success(
                        f"Событие создано!\n"
                        f"📅 Название: {title}\n"
                        f"⏰ Дата: {event_date}"
                    )
                )
        
        elif parts[1].lower() == "календарь":
            events_list = await events.get_upcoming_events(message.chat.id)
            
            if not events_list:
                await message.answer(format_message("Календарь событий", "📅 Событий пока нет", "📅"))
            else:
                content = "📅 Ближайшие события:\n\n"
                for event in events_list[:10]:
                    content += f"• {event.get('title', 'Без названия')}\n"
                    content += f"  ⏰ {event.get('event_date', '')[:16]}\n\n"
                
                await message.answer(format_message("Календарь событий", content, "📅"))
        
        else:
            await message.answer(format_error("Использование: !событие [создать|календарь]"))
    
    async def cmd_raffle(message: types.Message):
        """Розыгрыш: !розыгрыш создать [приз] [длительность_минут]"""
        if not raffles:
            await message.answer(format_error("Модуль розыгрышей не инициализирован"))
            return
        
        text = message.text or ""
        parts = text.split(maxsplit=3)
        
        if len(parts) < 2:
            await message.answer(format_error("Использование: !розыгрыш [создать|участвовать|провести]"))
            return
        
        action = parts[1].lower()
        
        if action == "создать":
            if len(parts) < 3:
                await message.answer(format_error("Использование: !розыгрыш создать [приз] [длительность_минут]"))
                return
            
            prize = parts[2]
            duration = int(parts[3]) if len(parts) > 3 and parts[3].isdigit() else 60
            
            result = await raffles.create_raffle(
                message.chat.id,
                message.from_user.id,
                prize,
                duration
            )
            
            if 'error' in result:
                await message.answer(format_error(result['error']))
            else:
                from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton
                keyboard = InlineKeyboardMarkup(row_width=2)
                keyboard.add(
                    InlineKeyboardButton("🎲 Участвовать", callback_data=f"raffle_join_{result['raffle_id']}_{message.chat.id}"),
                    InlineKeyboardButton("📊 Участники", callback_data=f"raffle_participants_{result['raffle_id']}_{message.chat.id}")
                )
                user_role = await get_user_role_with_chat_status(message.from_user.id, message.chat.id)
                if check_permission(user_role, 'Moderator'):
                    keyboard.add(InlineKeyboardButton("🏆 Провести", callback_data=f"raffle_conduct_{result['raffle_id']}_{message.chat.id}"))
                
                await message.answer(
                    format_message(
                        "🎁 Розыгрыш создан",
                        f"🎁 Приз: {prize}\n"
                        f"⏰ Длительность: {duration} минут\n"
                        f"🆔 ID: {result['raffle_id']}",
                        "🎁"
                    ),
                    reply_markup=keyboard
                )
        
        elif action == "участвовать":
            raffle_id = int(parts[2]) if len(parts) > 2 and parts[2].isdigit() else 1
            
            result = await raffles.join_raffle(
                message.chat.id,
                raffle_id,
                message.from_user.id
            )
            
            if 'error' in result:
                await message.answer(format_error(result['error']))
            else:
                await message.answer(
                    format_success(
                        f"Вы участвуете в розыгрыше!\n"
                        f"🎁 Розыгрыш #{raffle_id}"
                    )
                )
        
        elif action == "провести":
            raffle_id = int(parts[2]) if len(parts) > 2 and parts[2].isdigit() else 1
            
            result = await raffles.conduct_raffle(
                message.chat.id,
                raffle_id,
                message.from_user.id
            )
            
            if 'error' in result:
                await message.answer(format_error(result['error']))
            else:
                await message.answer(
                    format_success(
                        f"Розыгрыш проведен!\n"
                        f"🏆 Победитель определен"
                    )
                )
        
        else:
            await message.answer(format_error("Использование: !розыгрыш [создать|участвовать|провести]"))
    
    async def cmd_role_advanced(message: types.Message):
        """Расширенные команды ролей: !роль создать, !роль права, !роль авто, !роль список"""
        if not admin:
            await message.answer(format_error("Модуль администрирования не инициализирован"))
            return
        
        text = message.text or ""
        parts = text.split(maxsplit=3)
        
        if len(parts) < 2:
            await message.answer(format_error("Использование: !роль [создать|права|авто|список] ..."))
            return
        
        action = parts[1].lower()
        
        if action == "создать":
            if len(parts) < 3:
                await message.answer(format_error("Использование: !роль создать [название]"))
                return
            role_name = parts[2]
            result = await admin.create_role(message.chat.id, role_name, "{}", message.from_user.id)
            if 'error' in result:
                await message.answer(format_error(result['error']))
            else:
                await message.answer(format_success(f"Роль {role_name} создана"))
        
        elif action == "права":
            if len(parts) < 4:
                await message.answer(format_error("Использование: !роль права [роль] [права в JSON]"))
                return
            role_name = parts[2]
            permissions = parts[3]
            result = await admin.set_role_permissions(message.chat.id, role_name, permissions, message.from_user.id)
            if 'error' in result:
                await message.answer(format_error(result['error']))
            else:
                await message.answer(format_success(f"Права роли {role_name} обновлены"))
        
        elif action == "авто":
            if len(parts) < 4:
                await message.answer(format_error("Использование: !роль авто [роль] [условие]"))
                return
            role_name = parts[2]
            condition = parts[3]
            result = await admin.assign_role_auto(message.chat.id, role_name, condition, message.from_user.id)
            if 'error' in result:
                await message.answer(format_error(result['error']))
            else:
                await message.answer(format_success(f"Автоназначение роли {role_name} настроено"))
        
        elif action == "список":
            result = await admin.get_all_roles(message.chat.id)
            if 'error' in result:
                await message.answer(format_error(result['error']))
            else:
                roles_text = "\n".join([r.get('role_name', '') for r in result.get('roles', [])])
                await message.answer(format_message("Роли чата", roles_text or "Ролей нет", "👑"))
    
    async def cmd_warn_category(message: types.Message):
        """Команды категорий варнов: !варн категория создать, !варн категория [название] [параметры]"""
        user = await db.get_user(message.from_user.id)
        user_role = user.get('role', 'Member') if user else 'Member'
        if not check_permission(user_role, 'Moderator'):
            await message.answer(format_error("Недостаточно прав", "Требуется роль: Модератор"))
            return
        
        text = message.text or ""
        parts = text.split(maxsplit=4)
        
        if len(parts) < 3:
            await message.answer(format_error("Использование: !варн категория [создать|список] ..."))
            return
        
        if parts[2].lower() == "создать":
            if len(parts) < 4:
                await message.answer(format_error("Использование: !варн категория создать [название] штраф_слов=50 автобан=5"))
                return
            
            category_name = parts[3]
            words_penalty = 0
            auto_ban_count = 0
            
            # Парсинг параметров
            if len(parts) > 4:
                params = parts[4]
                if "штраф_слов=" in params:
                    try:
                        words_penalty = int(params.split("штраф_слов=")[1].split()[0])
                    except:
                        pass
                if "автобан=" in params:
                    try:
                        auto_ban_count = int(params.split("автобан=")[1].split()[0])
                    except:
                        pass
            
            result = await moderation.create_warn_category(
                message.chat.id, category_name, words_penalty, auto_ban_count
            )
            if 'error' in result:
                await message.answer(format_error(result['error']))
            else:
                await message.answer(format_success(
                    f"Категория {category_name} создана\n"
                    f"Штраф: {words_penalty} Слов\n"
                    f"Автобан: {auto_ban_count} варнов"
                ))
        else:
            await message.answer(format_error("Использование: !варн категория [создать|список]"))
    
    async def cmd_court(message: types.Message):
        """Народный суд: !суд создать, !суд настройка, !суд голосовать"""
        from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton
        
        if not court:
            await message.answer(format_error("Модуль народного суда не инициализирован"))
            return
        
        text = message.text or ""
        parts = text.split(maxsplit=3)
        
        if len(parts) < 2:
            await message.answer(format_error("Использование: !суд [создать|настройка|голосовать] ..."))
            return
        
        action = parts[1].lower()
        
        if action == "создать":
            if len(parts) < 3:
                await message.answer(format_error("Использование: !суд создать @user причина"))
                return
            
            user_mention = parts[2]
            reason = parts[3] if len(parts) > 3 else "Нарушение правил"
            
            user_id = await parse_user_mention_advanced(message, user_mention, db)
            if not user_id:
                await message.answer(format_error("Не удалось найти пользователя"))
                return
            
            result = await court.create_vote(
                message.chat.id, user_id, reason, message.from_user.id
            )
            if 'error' in result:
                await message.answer(format_error(result['error']))
            else:
                keyboard = InlineKeyboardMarkup(row_width=2)
                keyboard.add(
                    InlineKeyboardButton("✅ За", callback_data=f"court_vote_{result['vote_id']}_ban"),
                    InlineKeyboardButton("❌ Против", callback_data=f"court_vote_{result['vote_id']}_against")
                )
                await message.answer(format_message(
                    "⚖️ Голосование создано",
                    f"👤 Цель: @{user_mention}\n"
                    f"💬 Причина: {reason}\n"
                    f"⏰ Длительность: {result['duration_minutes']} минут\n"
                    f"📊 Кворум: {result['quorum']} голосов",
                    "⚖️"
                ), reply_markup=keyboard)
        
        elif action == "голосовать":
            if len(parts) < 4:
                await message.answer(format_error("Использование: !суд голосовать [ID] [за|против]"))
                return
            
            try:
                vote_id = int(parts[2])
                vote_type = "ban" if parts[3].lower() in ["за", "yes", "да"] else "against"
            except ValueError:
                await message.answer(format_error("Неверный ID голосования"))
                return
            
            result = await court.vote(vote_id, message.from_user.id, vote_type)
            if 'error' in result:
                await message.answer(format_error(result['error']))
            else:
                await message.answer(format_success(f"Ваш голос учтен (вес: {result['weight']})"))
    
    async def cmd_poll(message: types.Message):
        """Опросы: !опрос создать, !опрос голосовать, !опрос результаты"""
        from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton
        
        if not polls:
            await message.answer(format_error("Модуль опросов не инициализирован"))
            return
        
        text = message.text or ""
        parts = text.split(maxsplit=4)
        
        if len(parts) < 2:
            await message.answer(format_error("Использование: !опрос [создать|голосовать|результаты] ..."))
            return
        
        action = parts[1].lower()
        
        if action == "создать":
            if len(parts) < 4:
                await message.answer(format_error("Использование: !опрос создать [вопрос] [вариант1|вариант2|...]"))
                return
            
            question = parts[2]
            options_str = parts[3]
            options = options_str.split('|')
            
            if len(options) < 2:
                await message.answer(format_error("Нужно минимум 2 варианта ответа"))
                return
            
            result = await polls.create_poll(
                message.chat.id, message.from_user.id, question, options
            )
            if 'error' in result:
                await message.answer(format_error(result['error']))
            else:
                # Создаем кнопки для голосования
                keyboard = InlineKeyboardMarkup(row_width=1)
                for idx, option in enumerate(options):
                    keyboard.add(InlineKeyboardButton(
                        f"{idx + 1}. {option}",
                        callback_data=f"poll_vote_{result['poll_id']}_{idx}"
                    ))
                keyboard.add(InlineKeyboardButton("📊 Результаты", callback_data=f"poll_results_{result['poll_id']}"))
                
                await message.answer(format_success(
                    f"Опрос создан!\n"
                    f"📊 Вопрос: {question}\n"
                    f"💬 Варианты: {', '.join(options)}"
                ), reply_markup=keyboard)
        
        elif action == "голосовать":
            if len(parts) < 4:
                await message.answer(format_error("Использование: !опрос голосовать [ID] [номер_варианта]"))
                return
            
            try:
                poll_id = int(parts[2])
                option_index = int(parts[3]) - 1  # Пользователь вводит 1, 2, 3...
            except ValueError:
                await message.answer(format_error("Неверный ID или номер варианта"))
                return
            
            result = await polls.vote(poll_id, message.from_user.id, option_index)
            if 'error' in result:
                await message.answer(format_error(result['error']))
            else:
                await message.answer(format_success(f"Вы проголосовали за: {result['option']}"))
        
        elif action == "результаты":
            if len(parts) < 3:
                await message.answer(format_error("Использование: !опрос результаты [ID]"))
                return
            
            try:
                poll_id = int(parts[2])
            except ValueError:
                await message.answer(format_error("Неверный ID опроса"))
                return
            
            result = await polls.get_results(poll_id)
            if 'error' in result:
                await message.answer(format_error(result['error']))
            else:
                results_text = f"📊 {result['question']}\n\n"
                for idx, res in result['results'].items():
                    results_text += f"{idx + 1}. {res['option']}: {res['votes']} голосов\n"
                results_text += f"\nВсего голосов: {result['total_votes']}"
                await message.answer(format_message("Результаты опроса", results_text, "📊"))
    
    async def cmd_reward(message: types.Message):
        """Наградить пользователя: !наградить @user [сумма] причина"""
        text = message.text or ""
        parts = text.split(maxsplit=3)
        
        if len(parts) < 3:
            await message.answer(format_error("Использование: !наградить @user [сумма] причина"))
            return
        
        user_mention = parts[1]
        try:
            amount = int(parts[2])
        except ValueError:
            await message.answer(format_error("Сумма должна быть числом"))
            return
        
        reason = parts[3] if len(parts) > 3 else "Награда"
        
        user_id = await parse_user_mention_advanced(message, user_mention, db)
        if not user_id:
            await message.answer(format_error("Не удалось найти пользователя"))
            return
        
        result = await economy.reward_user(message.from_user.id, user_id, amount, reason)
        if 'error' in result:
            await message.answer(format_error(result['error']))
        else:
            await message.answer(format_success(
                f"🎁 Пользователь @{user_mention} награжден!\n"
                f"💰 Сумма: {format_number(amount)} Слов\n"
                f"💬 Причина: {reason}"
            ))
    
    async def cmd_weekly(message: types.Message):
        """Еженедельный бонус: !недельный"""
        user = await db.get_user(message.from_user.id)
        user_role = user.get('role', 'Member') if user else 'Member'
        if not check_permission(user_role, 'Admin'):
            await message.answer(format_error("Недостаточно прав", "Требуется роль: Администратор"))
            return
        
        result = await economy.weekly_bonus(message.chat.id)
        if 'error' in result:
            await message.answer(format_error(result['error']))
        else:
            if result.get('awards'):
                content = f"📆 Еженедельные бонусы распределены!\n\n"
                for award in result['awards'][:10]:
                    user_data = await db.get_user(award['user_id'])
                    username = user_data.get('username') or user_data.get('first_name') or f"user_{award['user_id']}"
                    content += f"{award['position']}. @{username}: {format_number(award['reward'])} Слов\n"
                await message.answer(format_message("Еженедельный бонус", content, "📆"))
            else:
                await message.answer(format_message("Еженедельный бонус", result.get('message', ''), "📆"))
    
    async def cmd_top(message: types.Message):
        """Топ пользователей: !топ [сообщения|слова|репутация|активность]"""
        from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton
        
        text = message.text or ""
        parts = text.split()
        
        top_type_raw = parts[1] if len(parts) > 1 else "messages"
        
        # Преобразование русских названий в английские
        type_mapping = {
            "сообщения": "messages",
            "сообщений": "messages",
            "messages": "messages",
            "слова": "слова",
            "слов": "слова",
            "balance": "слова",
            "репутация": "репутация",
            "reputation": "репутация"
        }
        
        top_type = type_mapping.get(top_type_raw.lower(), "messages")
        
        result = await economy.get_top_users(message.chat.id, top_type, 10)
        if 'error' in result:
            await message.answer(format_error(result['error']))
        else:
            if not result.get('users'):
                keyboard = InlineKeyboardMarkup(row_width=2)
                keyboard.add(
                    InlineKeyboardButton("💬 Сообщения", callback_data=f"top_messages_{message.chat.id}"),
                    InlineKeyboardButton("💰 Слова", callback_data=f"top_words_{message.chat.id}"),
                    InlineKeyboardButton("⭐ Репутация", callback_data=f"top_reputation_{message.chat.id}")
                )
                await message.answer(format_message("Топ пользователей", "Пользователей пока нет", "🏆"), reply_markup=keyboard)
            else:
                # Определяем название и эмодзи для типа топа
                type_names = {
                    "messages": ("сообщениям", "💬", "сообщений"),
                    "слова": ("балансу", "💰", "Слов"),
                    "balance": ("балансу", "💰", "Слов"),
                    "репутация": ("репутации", "⭐", ""),
                    "reputation": ("репутации", "⭐", "")
                }
                
                type_name, emoji, unit = type_names.get(top_type, ("сообщениям", "💬", "сообщений"))
                title = f"Топ-10 по {type_name}"
                
                content = f"{emoji} {title}:\n\n"
                medals = ["🥇", "🥈", "🥉"]
                
                for user in result['users']:
                    medal = medals[user['position'] - 1] if user['position'] <= 3 else f"{user['position']}."
                    username = user.get('username', f"user_{user['user_id']}")
                    value = user.get('value', 0)
                    
                    # Форматирование значения в зависимости от типа
                    if top_type in ["слова", "balance"]:
                        value_str = format_number(value)
                        content += f"{medal} @{username}: {value_str} {unit}\n"
                    elif top_type in ["репутация", "reputation"]:
                        if value > 0:
                            value_str = f"+{value}"
                        elif value < 0:
                            value_str = str(value)
                        else:
                            value_str = "0"
                        content += f"{medal} @{username}: {value_str}\n"
                    else:  # messages
                        value_str = format_number(value)
                        content += f"{medal} @{username}: {value_str} {unit}\n"
                
                keyboard = InlineKeyboardMarkup(row_width=2)
                keyboard.add(
                    InlineKeyboardButton("💬 Сообщения", callback_data=f"top_messages_{message.chat.id}"),
                    InlineKeyboardButton("💰 Слова", callback_data=f"top_words_{message.chat.id}"),
                    InlineKeyboardButton("⭐ Репутация", callback_data=f"top_reputation_{message.chat.id}")
                )
                await message.answer(format_message(title, content, "🏆"), reply_markup=keyboard)
    
    async def cmd_mass_warn(message: types.Message):
        """Массовая выдача варнов: !массварн @user1 @user2 ... [количество] причина"""
        user = await db.get_user(message.from_user.id)
        user_role = user.get('role', 'Member') if user else 'Member'
        if not check_permission(user_role, 'Moderator'):
            await message.answer(format_error("Недостаточно прав", "Требуется роль: Модератор"))
            return
        
        text = message.text or ""
        parts = text.split()
        
        if len(parts) < 3:
            await message.answer(format_error("Использование: !массварн @user1 @user2 ... [количество] причина"))
            return
        
        # Найти пользователей и причину
        user_ids = []
        count = 1
        reason = "Массовый варн"
        
        for part in parts[1:]:
            user_id = await parse_user_mention_advanced(message, part, db)
            if user_id:
                user_ids.append(user_id)
            elif part.isdigit():
                count = int(part)
            else:
                reason = " ".join(parts[parts.index(part):])
                break
        
        if not user_ids:
            await message.answer(format_error("Не найдено пользователей"))
            return
        
        result = await moderation.mass_warn(user_ids, message.chat.id, message.from_user.id, count, reason)
        await message.answer(format_success(f"Выдано {result['total_warns']} варнов {len(user_ids)} пользователям"))
    
    async def cmd_mass_mute(message: types.Message):
        """Массовый мут: !массмут @user1 @user2 ... [период] причина"""
        user = await db.get_user(message.from_user.id)
        user_role = user.get('role', 'Member') if user else 'Member'
        if not check_permission(user_role, 'Moderator'):
            await message.answer(format_error("Недостаточно прав", "Требуется роль: Модератор"))
            return
        
        text = message.text or ""
        parts = text.split()
        
        if len(parts) < 3:
            await message.answer(format_error("Использование: !массмут @user1 @user2 ... [период] причина"))
            return
        
        user_ids = []
        duration = "1ч"
        reason = "Массовый мут"
        
        for part in parts[1:]:
            user_id = await parse_user_mention_advanced(message, part, db)
            if user_id:
                user_ids.append(user_id)
            elif any(c in part for c in "дчмс"):
                duration = part
            else:
                reason = " ".join(parts[parts.index(part):])
                break
        
        if not user_ids:
            await message.answer(format_error("Не найдено пользователей"))
            return
        
        result = await moderation.mass_mute(user_ids, message.chat.id, message.from_user.id, duration, reason)
        await message.answer(format_success(f"Замучено {result['total_muted']} пользователей"))
    
    async def cmd_mass_ban(message: types.Message):
        """Массовый бан: !массбан @user1 @user2 ... [период] причина"""
        user = await db.get_user(message.from_user.id)
        user_role = user.get('role', 'Member') if user else 'Member'
        if not check_permission(user_role, 'Moderator'):
            await message.answer(format_error("Недостаточно прав", "Требуется роль: Модератор"))
            return
        
        text = message.text or ""
        parts = text.split()
        
        if len(parts) < 3:
            await message.answer(format_error("Использование: !массбан @user1 @user2 ... [период] причина"))
            return
        
        user_ids = []
        duration = None
        reason = "Массовый бан"
        
        for part in parts[1:]:
            user_id = await parse_user_mention_advanced(message, part, db)
            if user_id:
                user_ids.append(user_id)
            elif any(c in part for c in "дчмс"):
                duration = part
            else:
                reason = " ".join(parts[parts.index(part):])
                break
        
        if not user_ids:
            await message.answer(format_error("Не найдено пользователей"))
            return
        
        result = await moderation.mass_ban(user_ids, message.chat.id, message.from_user.id, duration, reason)
        await message.answer(format_success(f"Забанено {result['total_banned']} пользователей"))
    
    async def cmd_relationship(message: types.Message):
        """Отношения: !отношения @user, !отношения подарок @user [тип]"""
        if not social:
            await message.answer(format_error("Модуль социальных функций не инициализирован"))
            return
        
        text = message.text or ""
        parts = text.split(maxsplit=3)
        
        if len(parts) < 2:
            await message.answer(format_error("Использование: !отношения @user или !отношения подарок @user [тип]"))
            return
        
        if parts[1].lower() == "подарок":
            if len(parts) < 3:
                await message.answer(format_error("Использование: !отношения подарок @user [Кольцо|Букет|Подарок]"))
                return
            
            user_mention = parts[2]
            gift_type_str = parts[3] if len(parts) > 3 else "Подарок"
            
            # Преобразовать тип подарка
            gift_map = {"Кольцо": "ring", "Букет": "flower", "Подарок": "gift"}
            gift_type = gift_map.get(gift_type_str, "gift")
            
            user_id = await parse_user_mention_advanced(message, user_mention, db)
            if not user_id:
                await message.answer(format_error("Не удалось найти пользователя"))
                return
            
            result = await social.give_relationship_gift(
                message.from_user.id, user_id, message.chat.id, gift_type
            )
            
            if 'error' in result:
                await message.answer(format_error(result['error']))
            else:
                await message.answer(format_success(
                    f"💝 Подарок {gift_type_str} отправлен @{user_mention}!\n"
                    f"💰 Стоимость: {format_number(result['cost'])} Слов\n"
                    f"💕 Новый уровень отношений: {result['new_level']} ({result.get('status', 'Друг')})"
                ))
        else:
            user_mention = parts[1]
            user_id = await parse_user_mention_advanced(message, user_mention, db)
            if not user_id:
                await message.answer(format_error("Не удалось найти пользователя"))
                return
            
            result = await social.get_relationship_extended(message.from_user.id, user_id, message.chat.id)
            if 'error' in result:
                await message.answer(format_error(result['error']))
            else:
                level_names = {
                    0: "Незнакомец",
                    1: "Знакомый",
                    2: "Друг",
                    3: "Близкий друг",
                    4: "Лучший друг"
                }
                level_name = level_names.get(result.get('level', 0), "Незнакомец")
                await message.answer(format_message(
                    "Отношения",
                    f"👤 @{user_mention}\n"
                    f"💕 Уровень: {level_name}\n"
                    f"📊 Взаимодействий: {result.get('interactions', 0)}",
                    "💕"
                ))
    
    async def cmd_clan_advanced(message: types.Message):
        """Расширенные команды кланов: !клан вступить, !клан казна, !клан война"""
        if not social:
            await message.answer(format_error("Модуль социальных функций не инициализирован"))
            return
        
        text = message.text or ""
        parts = text.split(maxsplit=3)
        
        if len(parts) < 2:
            await message.answer(format_error("Использование: !клан [вступить|казна|война] ..."))
            return
        
        action = parts[1].lower()
        
        if action == "вступить":
            if len(parts) < 3:
                await message.answer(format_error("Использование: !клан вступить [TAG]"))
                return
            
            clan_tag = parts[2]
            result = await social.join_clan(message.from_user.id, clan_tag, message.chat.id)
            if 'error' in result:
                await message.answer(format_error(result['error']))
            else:
                await message.answer(format_success(f"Вы вступили в клан {clan_tag}"))
        
        elif action == "казна":
            if len(parts) < 3:
                await message.answer(format_error("Использование: !клан казна [пополнить|снять|история] ..."))
                return
            
            sub_action = parts[2].lower()
            if sub_action == "пополнить":
                if len(parts) < 4:
                    await message.answer(format_error("Использование: !клан казна пополнить [TAG] [сумма]"))
                    return
                
                clan_tag = parts[3]
                try:
                    amount = int(parts[4]) if len(parts) > 4 else 0
                except ValueError:
                    await message.answer(format_error("Сумма должна быть числом"))
                    return
                
                result = await social.clan_treasury_deposit(message.from_user.id, clan_tag, message.chat.id, amount)
                if 'error' in result:
                    await message.answer(format_error(result['error']))
                else:
                    await message.answer(format_success(f"Казна пополнена на {format_number(amount)} Слов"))
        
        elif action == "война":
            if len(parts) < 3:
                await message.answer(format_error("Использование: !клан война объявить [TAG1] [TAG2]"))
                return
            
            if parts[2].lower() == "объявить":
                if len(parts) < 4:
                    await message.answer(format_error("Использование: !клан война объявить [TAG1] [TAG2]"))
                    return
                
                clan1_tag = parts[3]
                clan2_tag = parts[4] if len(parts) > 4 else None
                if not clan2_tag:
                    await message.answer(format_error("Укажите тег второго клана"))
                    return
                
                result = await social.clan_war_declare(clan1_tag, clan2_tag, message.chat.id, message.from_user.id)
                if 'error' in result:
                    await message.answer(format_error(result['error']))
                else:
                    await message.answer(format_message(
                        "⚔️ Клановая война объявлена",
                        f"🏰 {clan1_tag} 🆚 {clan2_tag}\n"
                        f"⏰ Начало: {result['war_started'][:16]}",
                        "⚔️"
                    ))
        
        elif action == "улучшение" or action == "улучшить":
            if len(parts) < 3:
                await message.answer(format_error("Использование: !клан улучшить [TAG]"))
                return
            
            clan_tag = parts[2]
            result = await social.upgrade_clan(message.from_user.id, clan_tag, message.chat.id)
            if 'error' in result:
                await message.answer(format_error(result['error']))
            else:
                await message.answer(format_success(
                    f"🏰 Клан {clan_tag} улучшен до уровня {result['new_level']}!\n"
                    f"💰 Потрачено: {format_number(result['cost'])} Слов\n"
                    f"💵 Остаток в казне: {format_number(result['remaining_treasury'])} Слов"
                ))
    
    async def cmd_circle(message: types.Message):
        """Кружки: !кружок создать, !кружок вступить"""
        if not social:
            await message.answer(format_error("Модуль социальных функций не инициализирован"))
            return
        
        text = message.text or ""
        parts = text.split(maxsplit=3)
        
        if len(parts) < 2:
            await message.answer(format_error("Использование: !кружок [создать|вступить] ..."))
            return
        
        action = parts[1].lower()
        
        if action == "создать":
            if len(parts) < 3:
                await message.answer(format_error("Использование: !кружок создать [название] [описание]"))
                return
            
            name = parts[2]
            description = parts[3] if len(parts) > 3 else None
            
            result = await social.create_circle(message.from_user.id, message.chat.id, name, description)
            if 'error' in result:
                await message.answer(format_error(result['error']))
            else:
                await message.answer(format_success(f"Кружок {name} создан"))
        
        elif action == "вступить":
            if len(parts) < 3:
                await message.answer(format_error("Использование: !кружок вступить [название]"))
                return
            
            circle_name = parts[2]
            result = await social.join_circle(message.from_user.id, circle_name, message.chat.id)
            if 'error' in result:
                await message.answer(format_error(result['error']))
            else:
                await message.answer(format_success(f"Вы вступили в кружок {circle_name}"))
    
    async def cmd_duel_rps(message: types.Message):
        """Дуэль камень-ножницы-бумага: !дуэлькнб @user [ставка]"""
        if not games:
            await message.answer(format_error("Модуль игр не инициализирован"))
            return
        
        text = message.text or ""
        parts = text.split()
        
        if len(parts) < 2:
            await message.answer(format_error("Использование: !дуэлькнб @user [ставка]"))
            return
        
        user_mention = parts[1]
        bet = int(parts[2]) if len(parts) > 2 and parts[2].isdigit() else 100
        
        user_id = await parse_user_mention_advanced(message, user_mention, db)
        if not user_id:
            await message.answer(format_error("Не удалось найти пользователя"))
            return
        
        result = await games.create_duel_rps(message.from_user.id, user_id, message.chat.id, bet)
        if 'error' in result:
            await message.answer(format_error(result['error']))
        else:
            await message.answer(format_message(
                "Дуэль КНБ создана",
                f"⚔️ Вызов от @{message.from_user.username or message.from_user.first_name}\n"
                f"Противник: @{user_mention}\n"
                f"Ставка: {format_number(bet)} Слов\n"
                f"🎮 Тип: Камень-Ножницы-Бумага",
                "⚔️"
            ))
    
    async def cmd_duel_quiz(message: types.Message):
        """Дуэль-викторина: !дуэльвикторина @user [ставка] [тема]"""
        if not games:
            await message.answer(format_error("Модуль игр не инициализирован"))
            return
        
        text = message.text or ""
        parts = text.split()
        
        if len(parts) < 2:
            await message.answer(format_error("Использование: !дуэльвикторина @user [ставка] [тема]"))
            return
        
        user_mention = parts[1]
        bet = int(parts[2]) if len(parts) > 2 and parts[2].isdigit() else 2000
        topic = parts[3] if len(parts) > 3 else "Общее"
        
        user_id = await parse_user_mention_advanced(message, user_mention, db)
        if not user_id:
            await message.answer(format_error("Не удалось найти пользователя"))
            return
        
        result = await games.create_duel_quiz(message.from_user.id, user_id, message.chat.id, bet, topic)
        if 'error' in result:
            await message.answer(format_error(result['error']))
        else:
            await message.answer(format_message(
                "Дуэль-викторина создана",
                f"⚔️ Вызов от @{message.from_user.username or message.from_user.first_name}\n"
                f"Противник: @{user_mention}\n"
                f"Ставка: {format_number(bet)} Слов\n"
                f"📚 Тема: {topic}",
                "⚔️"
            ))
    
    async def cmd_duel_reaction(message: types.Message):
        """Дуэль на скорость реакции: !дуэльреакция @user [ставка]"""
        if not games:
            await message.answer(format_error("Модуль игр не инициализирован"))
            return
        
        text = message.text or ""
        parts = text.split()
        
        if len(parts) < 2:
            await message.answer(format_error("Использование: !дуэльреакция @user [ставка]"))
            return
        
        user_mention = parts[1]
        bet = int(parts[2]) if len(parts) > 2 and parts[2].isdigit() else 1000
        
        user_id = await parse_user_mention_advanced(message, user_mention, db)
        if not user_id:
            await message.answer(format_error("Не удалось найти пользователя"))
            return
        
        result = await games.create_duel_reaction(message.from_user.id, user_id, message.chat.id, bet)
        if 'error' in result:
            await message.answer(format_error(result['error']))
        else:
            await message.answer(format_message(
                "Дуэль на реакцию создана",
                f"⚔️ Вызов от @{message.from_user.username or message.from_user.first_name}\n"
                f"Противник: @{user_mention}\n"
                f"Ставка: {format_number(bet)} Слов\n"
                f"⚡ Тип: Скорость реакции",
                "⚔️"
            ))
    
    async def cmd_duel_math(message: types.Message):
        """Дуэль-математика: !дуэльматематика @user [ставка]"""
        if not games:
            await message.answer(format_error("Модуль игр не инициализирован"))
            return
        
        text = message.text or ""
        parts = text.split()
        
        if len(parts) < 2:
            await message.answer(format_error("Использование: !дуэльматематика @user [ставка]"))
            return
        
        user_mention = parts[1]
        bet = int(parts[2]) if len(parts) > 2 and parts[2].isdigit() else 1500
        
        user_id = await parse_user_mention_advanced(message, user_mention, db)
        if not user_id:
            await message.answer(format_error("Не удалось найти пользователя"))
            return
        
        result = await games.create_duel_math(message.from_user.id, user_id, message.chat.id, bet)
        if 'error' in result:
            await message.answer(format_error(result['error']))
        else:
            await message.answer(format_message(
                "Дуэль-математика создана",
                f"⚔️ Вызов от @{message.from_user.username or message.from_user.first_name}\n"
                f"Противник: @{user_mention}\n"
                f"Ставка: {format_number(bet)} Слов\n"
                f"🔢 Тип: Математика",
                "⚔️"
            ))
    
    async def cmd_auto_achievement(message: types.Message):
        """Автоматические достижения: !ачивка авто создать/список"""
        user = await db.get_user(message.from_user.id)
        user_role = user.get('role', 'Member') if user else 'Member'
        if not check_permission(user_role, 'Moderator'):
            await message.answer(format_error("Недостаточно прав", "Требуется роль: Модератор"))
            return
        
        text = message.text or ""
        parts = text.split(maxsplit=4)
        
        if len(parts) < 2:
            await message.answer(format_error("Использование: !ачивка авто [создать|список] ..."))
            return
        
        if parts[1].lower() == "создать":
            if len(parts) < 5:
                await message.answer(format_error("Использование: !ачивка авто создать [название] [условие] [уровень]"))
                return
            
            name = parts[2]
            condition = parts[3]
            try:
                level = int(parts[4])
                if level < 1 or level > 10:
                    raise ValueError
            except ValueError:
                await message.answer(format_error("Уровень должен быть от 1 до 10"))
                return
            
            result = await achievements.create_auto_achievement(
                message.chat.id, name, condition, level
            )
            if 'error' in result:
                await message.answer(format_error(result['error']))
            else:
                await message.answer(format_success(
                    f"Автоматическое достижение создано:\n"
                    f"📛 Название: {name}\n"
                    f"📋 Условие: {condition}\n"
                    f"🏆 Уровень: {level}"
                ))
        
        elif parts[1].lower() == "список":
            result = await achievements.get_auto_achievements(message.chat.id)
            if not result:
                await message.answer(format_message("Автоматические достижения", "📋 Автоматических достижений нет", "🏆"))
            else:
                content = "📋 Автоматические достижения:\n\n"
                for ach in result:
                    content += f"• {ach.get('name', '')}\n"
                    content += f"  Условие: {ach.get('condition', '')}\n"
                    content += f"  Уровень: {ach.get('achievement_level', 1)}\n\n"
                await message.answer(format_message("Автоматические достижения", content, "🏆"))
    
    async def cmd_solve_best_answer(message: types.Message):
        """Отметить лучший ответ: !решить @user [сумма]"""
        if not message.reply_to_message:
            await message.answer(format_error("Ответьте на сообщение, которое хотите отметить как лучший ответ"))
            return
        
        text = message.text or ""
        parts = text.split()
        
        user_mention = parts[1] if len(parts) > 1 else None
        try:
            amount = int(parts[2]) if len(parts) > 2 and parts[2].isdigit() else 500
        except ValueError:
            amount = 500
        
        if not user_mention:
            # Использовать автора реплая
            answered_user_id = message.reply_to_message.from_user.id
        else:
            answered_user_id = await parse_user_mention_advanced(message, user_mention, db)
            if not answered_user_id:
                await message.answer(format_error("Не удалось найти пользователя"))
                return
        
        # Использовать метод из модуля экономики
        result = await economy.mark_best_answer(
            message.from_user.id,
            answered_user_id,
            amount,
            message.chat.id
        )
        
        if 'error' in result:
            await message.answer(format_error(result['error']))
        else:
            await message.answer(format_success(
                f"✅ Лучший ответ отмечен!\n"
                f"💰 Награда: {format_number(amount)} Слов\n"
                f"👤 Получатель: @{user_mention or 'автор сообщения'}"
            ))
    
    async def cmd_economy_reactions(message: types.Message):
        """Настройка реакций-донатов: !экономика реакции включить/сумма"""
        from modules.reactions import ReactionsModule
        reactions_module = ReactionsModule(db)
        
        user = await db.get_user(message.from_user.id)
        user_role = user.get('role', 'Member') if user else 'Member'
        if not check_permission(user_role, 'Moderator'):
            await message.answer(format_error("Недостаточно прав", "Требуется роль: Модератор"))
            return
        
        text = message.text or ""
        # Используем maxsplit чтобы правильно обработать реакцию с пробелами и кавычками
        parts = text.split(maxsplit=4)
        
        if len(parts) < 3:
            await message.answer(format_error("Использование: !экономика реакции [включить|выключить|сумма \"🔥\" 5]"))
            return
        
        action = parts[2].lower()
        
        if action == "включить":
            result = await reactions_module.toggle_reactions(message.chat.id, True, message.from_user.id)
            if 'error' in result:
                await message.answer(format_error(result['error']))
            else:
                await message.answer(format_success("Реакции-донаты включены"))
        elif action == "выключить":
            result = await reactions_module.toggle_reactions(message.chat.id, False, message.from_user.id)
            if 'error' in result:
                await message.answer(format_error(result['error']))
            else:
                await message.answer(format_success("Реакции-донаты выключены"))
        elif action == "сумма":
            if len(parts) < 5:
                await message.answer(format_error("Использование: !экономика реакции сумма \"🔥\" 5"))
                return
            reaction = parts[3].strip('"\'')
            try:
                amount = int(parts[4])
            except ValueError:
                await message.answer(format_error("Сумма должна быть числом"))
                return
            
            result = await reactions_module.set_reaction_donation(message.chat.id, reaction, amount, message.from_user.id)
            if 'error' in result:
                await message.answer(format_error(result['error']))
            else:
                await message.answer(format_success(f"Реакция {reaction} настроена на {amount} Слов"))
    
    async def cmd_business(message: types.Message):
        """Команды бизнеса: !бизнес купить/доход/список"""
        from modules.business import BusinessModule
        business_module = BusinessModule(db)
        
        text = message.text or ""
        parts = text.split()
        
        if len(parts) < 2:
            await message.answer(format_error("Использование: !бизнес [купить|доход|список|улучшить]"))
            return
        
        action = parts[1].lower()
        
        if action == "купить":
            if len(parts) < 3:
                await message.answer(format_error("Использование: !бизнес купить [кафе|магазин|офис|ресторан]"))
                return
            business_type = parts[2].lower()
            result = await business_module.buy_business(message.from_user.id, message.chat.id, business_type)
            if 'error' in result:
                await message.answer(format_error(result['error']))
            else:
                await message.answer(format_success(f"Бизнес {business_type} куплен!"))
        elif action == "доход":
            result = await business_module.collect_income(message.from_user.id, message.chat.id, 0)
            if 'error' in result:
                await message.answer(format_error(result['error']))
            else:
                await message.answer(format_success(f"Получен доход: {format_number(result.get('income', 0))} Слов"))
        elif action == "список":
            businesses = await business_module.get_user_businesses(message.from_user.id, message.chat.id)
            if not businesses:
                await message.answer(format_message("Ваши бизнесы", "У вас пока нет бизнеса", "🏪"))
            else:
                content = "🏪 Ваши бизнесы:\n\n"
                for biz in businesses:
                    content += f"• {biz.get('business_type', '')} (Уровень {biz.get('level', 1)})\n"
                    content += f"  Доход: {biz.get('daily_income', 0)} Слов/день\n\n"
                await message.answer(format_message("Ваши бизнесы", content, "🏪"))
        elif action == "улучшить":
            if len(parts) < 3:
                await message.answer(format_error("Использование: !бизнес улучшить [ID]"))
                return
            try:
                business_id = int(parts[2])
            except ValueError:
                await message.answer(format_error("ID должен быть числом"))
                return
            result = await business_module.upgrade_business(message.from_user.id, message.chat.id, business_id)
            if 'error' in result:
                await message.answer(format_error(result['error']))
            else:
                await message.answer(format_success("Бизнес улучшен!"))
    
    async def cmd_quest(message: types.Message):
        """Команды квестов: !квест создать/активные/выполнить"""
        from modules.quests import QuestsModule
        quests_module = QuestsModule(db)
        
        text = message.text or ""
        parts = text.split(maxsplit=3)
        
        if len(parts) < 2:
            await message.answer(format_error("Использование: !квест [создать|активные|выполнить]"))
            return
        
        action = parts[1].lower()
        
        if action == "создать":
            user = await db.get_user(message.from_user.id)
            user_role = user.get('role', 'Member') if user else 'Member'
            if not check_permission(user_role, 'Moderator'):
                await message.answer(format_error("Недостаточно прав"))
                return
            
            if len(parts) < 3:
                await message.answer(format_error("Использование: !квест создать [название] [задачи через |] [награда]"))
                return
            
            name = parts[2]
            tasks_str = parts[3] if len(parts) > 3 else ""
            tasks = tasks_str.split("|") if tasks_str else []
            reward = 1000  # По умолчанию
            
            result = await quests_module.create_quest(message.chat.id, message.from_user.id, name, tasks, reward)
            if 'error' in result:
                await message.answer(format_error(result['error']))
            else:
                await message.answer(format_success(f"Квест '{name}' создан!"))
        elif action == "активные":
            quests = await quests_module.get_active_quests(message.chat.id)
            if not quests:
                await message.answer(format_message("Активные квесты", "Активных квестов нет", "🎯"))
            else:
                content = "🎯 Активные квесты:\n\n"
                for quest in quests:
                    content += f"• {quest.get('quest_name', '')}\n"
                await message.answer(format_message("Активные квесты", content, "🎯"))
    
    async def cmd_referral(message: types.Message):
        """Команды рефералов: !реферал ссылка/статистика"""
        from modules.referrals import ReferralsModule
        referrals_module = ReferralsModule(db)
        
        text = message.text or ""
        parts = text.split()
        
        if len(parts) < 2:
            await message.answer(format_error("Использование: !реферал [ссылка|статистика]"))
            return
        
        action = parts[1].lower()
        
        if action == "ссылка":
            result = await referrals_module.get_referral_link(message.from_user.id, message.chat.id)
            if 'error' in result:
                await message.answer(format_error(result['error']))
            else:
                await message.answer(format_message(
                    "Реферальная ссылка",
                    f"🔗 Ваша ссылка: {result['link']}\n"
                    f"📝 Код: {result['referral_code']}",
                    "👥"
                ))
        elif action == "статистика":
            result = await referrals_module.get_referral_stats(message.from_user.id, message.chat.id)
            if 'error' in result:
                await message.answer(format_error(result['error']))
            else:
                await message.answer(format_message(
                    "Реферальная статистика",
                    f"👥 Приглашено рефералов: {result['referrals_count']}",
                    "👥"
                ))
    
    async def cmd_logging(message: types.Message):
        """Команды логирования: !логи включить/канал/экспорт"""
        from modules.logging import LoggingModule
        logging_module = LoggingModule(db)
        
        user = await db.get_user(message.from_user.id)
        user_role = user.get('role', 'Member') if user else 'Member'
        if not check_permission(user_role, 'Admin'):
            await message.answer(format_error("Недостаточно прав", "Требуется роль: Администратор"))
            return
        
        text = message.text or ""
        parts = text.split()
        
        if len(parts) < 2:
            await message.answer(format_error("Использование: !логи [канал|события|экспорт]"))
            return
        
        action = parts[1].lower()
        
        if action == "канал":
            if len(parts) < 3:
                await message.answer(format_error("Использование: !логи канал [ID канала]"))
                return
            try:
                channel_id = int(parts[2])
            except ValueError:
                await message.answer(format_error("ID канала должен быть числом"))
                return
            result = await logging_module.set_log_channel(message.chat.id, channel_id, message.from_user.id)
            if 'error' in result:
                await message.answer(format_error(result['error']))
            else:
                await message.answer(format_success(f"Канал логирования установлен: {channel_id}"))
        elif action == "события":
            if len(parts) < 3:
                await message.answer(format_error("Использование: !логи события [бан,варн,дуэль,...]"))
                return
            log_types = parts[2].split(",")
            result = await logging_module.enable_log_types(message.chat.id, log_types, message.from_user.id)
            if 'error' in result:
                await message.answer(format_error(result['error']))
            else:
                await message.answer(format_success(f"Типы логирования включены: {', '.join(log_types)}"))
        elif action == "экспорт":
            logs = await logging_module.get_logs(message.chat.id, limit=100)
            if not logs:
                await message.answer(format_message("Логи", "Логов нет", "📋"))
            else:
                content = f"📋 Последние {len(logs)} записей:\n\n"
                for log in logs[:20]:
                    content += f"• {log.get('log_type', '')}: {log.get('action', '')}\n"
                await message.answer(format_message("Логи", content, "📋"))
    
    async def cmd_tournament(message: types.Message):
        """Команды турниров: !турнир создать/вступить/список"""
        if not games:
            await message.answer(format_error("Модуль игр не инициализирован"))
            return
        
        text = message.text or ""
        parts = text.split(maxsplit=4)
        
        if len(parts) < 2:
            await message.answer(format_error("Использование: !турнир [создать|вступить|список]"))
            return
        
        action = parts[1].lower()
        
        if action == "создать":
            if len(parts) < 5:
                await message.answer(format_error("Использование: !турнир создать [название] [призовой_фонд] [взнос]"))
                return
            
            name = parts[2]
            try:
                prize_pool = int(parts[3])
                entry_fee = int(parts[4])
            except ValueError:
                await message.answer(format_error("Призовой фонд и взнос должны быть числами"))
                return
            
            result = await games.create_tournament(
                message.from_user.id, message.chat.id, name, prize_pool, entry_fee
            )
            if 'error' in result:
                await message.answer(format_error(result['error']))
            else:
                await message.answer(format_success(
                    f"🏆 Турнир '{name}' создан!\n"
                    f"💰 Призовой фонд: {format_number(prize_pool)} Слов\n"
                    f"🎫 Взнос: {format_number(entry_fee)} Слов\n"
                    f"💬 Используйте !турнир вступить {result['tournament_id']}"
                ))
        
        elif action == "вступить":
            if len(parts) < 3:
                await message.answer(format_error("Использование: !турнир вступить [ID]"))
                return
            try:
                tournament_id = int(parts[2])
            except ValueError:
                await message.answer(format_error("ID должен быть числом"))
                return
            
            result = await games.join_tournament(message.from_user.id, tournament_id)
            if 'error' in result:
                await message.answer(format_error(result['error']))
            else:
                await message.answer(format_success(
                    f"✅ Вы зарегистрированы на турнир!\n"
                    f"💰 Взнос: {format_number(result['entry_fee'])} Слов"
                ))
        
        elif action == "список":
            async with db.conn.cursor() as cursor:
                await cursor.execute("""
                    SELECT * FROM tournaments 
                    WHERE chat_id = ? AND status = 'registration'
                    ORDER BY created_at DESC LIMIT 10
                """, (message.chat.id,))
                rows = await cursor.fetchall()
                tournaments = [dict(row) for row in rows]
            
            if not tournaments:
                await message.answer(format_message("Турниры", "Активных турниров нет", "🏆"))
            else:
                content = "🏆 Активные турниры:\n\n"
                for t in tournaments:
                    content += f"• ID: {t['tournament_id']} - {t['name']}\n"
                    content += f"  Приз: {format_number(t['prize_pool'])} Слов\n"
                    content += f"  Взнос: {format_number(t['entry_fee'])} Слов\n\n"
                await message.answer(format_message("Турниры", content, "🏆"))
    
    async def cmd_backup(message: types.Message):
        """Команды бэкапов: !бэкап создать/список/восстановить"""
        from modules.backups import BackupsModule
        backups_module = BackupsModule(db)
        
        user = await db.get_user(message.from_user.id)
        user_role = user.get('role', 'Member') if user else 'Member'
        if not check_permission(user_role, 'Admin'):
            await message.answer(format_error("Недостаточно прав", "Требуется роль: Администратор"))
            return
        
        text = message.text or ""
        parts = text.split()
        
        if len(parts) < 2:
            await message.answer(format_error("Использование: !бэкап [создать|список|восстановить]"))
            return
        
        action = parts[1].lower()
        
        if action == "создать":
            result = await backups_module.create_backup(message.chat.id, message.from_user.id)
            if 'error' in result:
                await message.answer(format_error(result['error']))
            else:
                await message.answer(format_success(f"Бэкап создан! ID: {result['backup_id']}"))
        elif action == "список":
            backups = await backups_module.list_backups(message.chat.id)
            if not backups:
                await message.answer(format_message("Бэкапы", "Бэкапов нет", "💾"))
            else:
                content = "💾 Бэкапы:\n\n"
                for backup in backups[:10]:
                    content += f"• ID: {backup.get('backup_id', '')} ({backup.get('created_at', '')[:16]})\n"
                await message.answer(format_message("Бэкапы", content, "💾"))
        elif action == "восстановить":
            if len(parts) < 3:
                await message.answer(format_error("Использование: !бэкап восстановить [ID]"))
                return
            try:
                backup_id = int(parts[2])
            except ValueError:
                await message.answer(format_error("ID должен быть числом"))
                return
            result = await backups_module.restore_backup(message.chat.id, backup_id, message.from_user.id)
            if 'error' in result:
                await message.answer(format_error(result['error']))
            else:
                await message.answer(format_success("Бэкап восстановлен!"))
    
    async def cmd_catalog(message: types.Message):
        """Каталог: !каталог добавить [название] [ссылка] [описание]"""
        if not catalog:
            await message.answer(format_error("Модуль каталога не инициализирован"))
            return
        
        text = message.text or ""
        parts = text.split(maxsplit=3)
        
        if len(parts) < 2:
            await message.answer(format_error("Использование: !каталог [добавить|поиск|категории]"))
            return
        
        action = parts[1].lower()
        
        if action == "добавить":
            if len(parts) < 4:
                await message.answer(format_error("Использование: !каталог добавить [название] [ссылка] [описание]"))
                return
            
            title = parts[2]
            url = parts[3]
            description = parts[4] if len(parts) > 4 else None
            
            result = await catalog.add_entry(
                message.chat.id,
                message.from_user.id,
                title,
                url,
                description
            )
            
            if 'error' in result:
                await message.answer(format_error(result['error']))
            else:
                await message.answer(
                    format_success(
                        f"Запись добавлена в каталог!\n"
                        f"📚 Название: {title}\n"
                        f"🔗 Ссылка: {url}"
                    )
                )
        
        elif action == "поиск":
            if len(parts) < 3:
                await message.answer(format_error("Использование: !каталог поиск [запрос]"))
                return
            
            query = parts[2]
            results = await catalog.search_entries(message.chat.id, query)
            
            if not results:
                await message.answer(format_message("Поиск в каталоге", f"📚 По запросу '{query}' ничего не найдено", "📚"))
            else:
                content = f"📚 Результаты поиска '{query}':\n\n"
                for entry in results[:10]:
                    content += f"• {entry.get('title', 'Без названия')}\n"
                    content += f"  🔗 {entry.get('url', '')}\n\n"
                
                await message.answer(format_message("Поиск в каталоге", content, "📚"))
        
        elif action == "категории":
            categories = await catalog.get_categories(message.chat.id)
            
            if not categories:
                await message.answer(format_message("Категории каталога", "📚 Категорий пока нет", "📚"))
            else:
                content = "📚 Категории каталога:\n\n"
                for cat in categories:
                    content += f"• {cat}\n"
                
                await message.answer(format_message("Категории каталога", content, "📚"))
        
        else:
            await message.answer(format_error("Использование: !каталог [добавить|поиск|категории]"))
    
    # Обработчик команд с префиксом "!" (ВАЖНО: регистрируем ПЕРЕД обработчиком /start)
    @dp.message_handler(lambda message: message.text and message.text.startswith("!"))
    async def handle_exclamation_commands(message: types.Message):
        """Обработка команд с префиксом !"""
        logger.info(f"Получена команда: {message.text} от {message.from_user.id}")
        
        # Проверка флуда для команд тоже (если модуль модерации доступен)
        try:
            flood_check = await moderation.check_flood(message.from_user.id, message.chat.id)
            if flood_check.get('flood_detected'):
                # Флуд обнаружен, пользователь уже замучен
                try:
                    await message.delete()
                except:
                    pass
                return  # Не обрабатываем команду при флуде
        except Exception:
            pass  # Если ошибка - продолжаем обработку команды
        
        text = message.text or ""
        if not text or len(text) < 2:
            logger.warning("Пустая команда")
            return
        command = text.split()[0][1:].lower()
        
        # Проверка доступа к команде через модуль настроек
        if settings_module:
            try:
                user = await db.get_user(message.from_user.id)
                user_role = user.get('role', 'Member') if user else 'Member'
                user_level = user.get('level', 1) if user else 1
                
                # Проверяем доступ к команде
                has_access, reason = await settings_module.check_command_access(
                    command, user_role, user_level, message.chat.id
                )
                
                if not has_access:
                    await message.answer(format_error("Доступ запрещен", reason or "Недостаточно прав"))
                    return
            except Exception as e:
                logger.debug(f"Ошибка проверки доступа к команде {command}: {e}")
                # Продолжаем выполнение при ошибке проверки доступа
        
        logger.info(f"Обработка команды: {command}")
        
        # Перенаправление на соответствующие обработчики
        if command in ["start", "старт"]:
            await cmd_start(message)
        elif command in ["help", "помощь"]:
            await cmd_help(message)
        elif command in ["баланс", "balance"]:
            await cmd_balance(message)
        elif command in ["ежедневный", "daily"]:
            await cmd_daily(message)
        elif command in ["варн", "warn"]:
            await cmd_warn(message)
        elif command in ["мут", "mute"]:
            await cmd_mute(message)
        elif command in ["бан", "ban"]:
            await cmd_ban(message)
        elif command in ["наградить", "award"] and len(text.split()) > 1 and text.split()[1].isdigit():
            # Награждение достижением (с уровнем)
            await cmd_award(message)
        elif command in ["стата", "stats", "статистика"]:
            await cmd_stats(message)
        elif command in ["досье", "dossier"]:
            await cmd_dossier(message)
        elif command in ["очистить", "clean", "delete"]:
            await cmd_clean(message)
        elif command in ["роль", "role", "назначить"]:
            await cmd_set_role(message)
        elif command in ["настройки", "settings", "настройка"]:
            await cmd_settings(message)
        elif command in ["настройки-бота", "настройкибота", "settings-panel", "settingspanel"]:
            await cmd_settings_panel(message)
        elif command in ["цена", "price"] and len(text.split()) > 2:
            if settings_module:
                from handlers.settings_commands import SettingsCommands
                settings_cmd = SettingsCommands(db, settings_module)
                await settings_cmd.cmd_set_price(message)
        elif command in ["роль-команды", "command-role"] and len(text.split()) > 2:
            if settings_module:
                from handlers.settings_commands import SettingsCommands
                settings_cmd = SettingsCommands(db, settings_module)
                await settings_cmd.cmd_set_role(message)
        elif command in ["уровень-команды", "command-level", "level-command"] and len(text.split()) > 2:
            if settings_module:
                from handlers.settings_commands import SettingsCommands
                settings_cmd = SettingsCommands(db, settings_module)
                await settings_cmd.cmd_set_level(message)
        elif command in ["вип", "vip"] and len(text.split()) > 1 and text.split()[1].lower() in ["множитель", "multiplier"]:
            if settings_module:
                from handlers.settings_commands import SettingsCommands
                settings_cmd = SettingsCommands(db, settings_module)
                await settings_cmd.cmd_vip_multiplier(message)
        elif command in ["куб", "dice", "кубик"]:
            await cmd_dice(message)
        elif command in ["дуэль", "duel"]:
            await cmd_duel(message)
        elif command in ["репорт", "report", "жалоба"]:
            await cmd_report(message)
        elif command in ["+", "плюс", "plus"]:
            await cmd_reputation_plus(message)
        elif command in ["-", "минус", "minus"]:
            await cmd_reputation_minus(message)
        elif command in ["профиль", "profile", "анкета"]:
            await cmd_profile(message)
        elif command in ["кланосновать", "createclan"]:
            await cmd_create_clan(message)
        elif command in ["закладка", "bookmark"]:
            await cmd_bookmark(message)
        elif command in ["заметка", "note"]:
            await cmd_note(message)
        elif command in ["таймер", "timer"]:
            await cmd_timer(message)
        elif command in ["страж", "guard"]:
            # Заглушка для команды страж
            await message.answer(format_error("Команда !страж будет реализована в следующей версии"))
        elif command in ["уровень", "level"]:
            # Заглушка для команды уровень
            user = await db.get_user(message.from_user.id)
            if user:
                level = user.get('level', 1)
                exp = user.get('experience', 0)
                await message.answer(format_message(
                    "Уровень",
                    f"📊 Уровень: {level}\n💎 Опыт: {format_number(exp)}",
                    "📈"
                ))
        elif command in ["вип", "vip"]:
            await cmd_vip(message)
        elif command in ["штраф", "fine"]:
            await cmd_fine(message)
        elif command in ["перевести", "transfer", "перевод"]:
            # Команда перевода
            text = message.text or ""
            parts = text.split(maxsplit=2)
            if len(parts) < 3:
                await message.answer(format_error("Использование: !перевести @user [сумма]"))
                return
            user_mention = parts[1]
            try:
                amount = int(parts[2])
            except ValueError:
                await message.answer(format_error("Сумма должна быть числом"))
                return
            user_id = await parse_user_mention_advanced(message, user_mention, db)
            if not user_id:
                await message.answer(format_error("Не удалось найти пользователя"))
                return
            result = await economy.transfer(message.from_user.id, user_id, amount)
            if 'error' in result:
                await message.answer(format_error(result['error']))
            else:
                await message.answer(format_success(
                    f"💰 Переведено {format_number(amount)} Слов пользователю @{user_mention}"
                ))
        elif command in ["брак", "marriage"]:
            await cmd_marriage(message)
        elif command in ["событие", "event"]:
            await cmd_event(message)
        elif command in ["розыгрыш", "raffle"]:
            await cmd_raffle(message)
        elif command in ["каталог", "catalog"]:
            await cmd_catalog(message)
        elif command in ["роль", "role"] and len(text.split()) > 2:
            await cmd_role_advanced(message)
        elif command in ["варн", "warn"] and "категория" in text.lower():
            await cmd_warn_category(message)
        elif command in ["суд", "court"]:
            await cmd_court(message)
        elif command in ["опрос", "poll"]:
            await cmd_poll(message)
        elif command in ["наградить", "reward"] and (len(text.split()) <= 1 or not text.split()[1].isdigit()):
            # Награждение словами (без уровня)
            await cmd_reward(message)
        elif command in ["недельный", "weekly"]:
            await cmd_weekly(message)
        elif command in ["топ", "top"]:
            await cmd_top(message)
        elif command in ["массварн", "masswarn"]:
            await cmd_mass_warn(message)
        elif command in ["массмут", "massmute"]:
            await cmd_mass_mute(message)
        elif command in ["массбан", "massban"]:
            await cmd_mass_ban(message)
        elif command in ["найти", "find"]:
            await cmd_find(message)
        elif command in ["активность", "activity"]:
            await cmd_activity(message)
        elif command in ["лимит", "limit"]:
            await cmd_limit(message)
        elif command in ["репорты", "reports"]:
            await cmd_reports_queue(message)
        elif command in ["проверить", "check"]:
            await cmd_check_spam(message)
        elif command in ["шаблон", "template"]:
            await cmd_template(message)
        elif command in ["восстановить", "restore"]:
            await cmd_restore(message)
        elif command in ["отношения", "relationship"]:
            await cmd_relationship(message)
        elif command in ["клан", "clan"]:
            await cmd_clan_advanced(message)
        elif command in ["кружок", "circle"]:
            await cmd_circle(message)
        elif command in ["дуэлькнб", "duelrps"]:
            await cmd_duel_rps(message)
        elif command in ["дуэльвикторина", "duelquiz"]:
            await cmd_duel_quiz(message)
        elif command in ["дуэльреакция", "duelreaction"]:
            await cmd_duel_reaction(message)
        elif command in ["дуэльматематика", "duelmath"]:
            await cmd_duel_math(message)
        elif command in ["ачивка", "achievement"]:
            await cmd_auto_achievement(message)
        elif command in ["решить", "solve"]:
            await cmd_solve_best_answer(message)
        elif command == "экономика" and len(text.split()) > 1 and text.split()[1].lower() == "реакции":
            await cmd_economy_reactions(message)
        elif command in ["бизнес", "business"]:
            await cmd_business(message)
        elif command in ["квест", "quest"]:
            await cmd_quest(message)
        elif command in ["реферал", "referral"]:
            await cmd_referral(message)
        elif command in ["награды", "achievements", "awards"]:
            await cmd_achievements_list(message)
        elif command in ["варны", "warns"]:
            await cmd_warns_list(message)
        elif command in ["снять"] and len(text.split()) > 1 and text.split()[1].lower() in ["варн", "warn"]:
            await cmd_remove_warn(message)
        elif command in ["снять"] and len(text.split()) > 1 and text.split()[1].lower() in ["мут", "mute"]:
            await cmd_unmute(message)
        elif command in ["снять"] and len(text.split()) > 1 and text.split()[1].lower() in ["пред"]:
            await cmd_buy_warn_remove(message)
        elif command in ["разбан", "unban"]:
            await cmd_unban(message)
        elif command in ["логи", "logs"]:
            await cmd_logging(message)
        elif command in ["бэкап", "backup"]:
            await cmd_backup(message)
        elif command in ["турнир", "tournament"]:
            await cmd_tournament(message)
        else:
            logger.info(f"Неизвестная команда: {command}")
    
    # Обработчик /start
    @dp.message_handler(Command("start"))
    async def cmd_start_slash(message: types.Message):
        logger.info(f"Получена команда /start от {message.from_user.id}")
        await cmd_start(message)
    
    # Регистрация обработчика callback для помощи
    @dp.callback_query_handler(lambda c: c.data and c.data.startswith("help_"))
    async def help_callback_handler(callback_query: types.CallbackQuery):
        await handle_help_callback(callback_query)
    
    # Универсальный обработчик callback для всех инлайн-кнопок
    @dp.callback_query_handler(lambda c: c.data)
    async def handle_all_callbacks(callback_query: types.CallbackQuery):
        """Обработка всех callback запросов от инлайн-кнопок"""
        from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton
        
        data = callback_query.data
        user_id = callback_query.from_user.id
        chat_id = callback_query.message.chat.id
        
        try:
            # Обработка настроек (должен быть ПЕРВЫМ, чтобы перехватывать все settings_*, price_*, role_*, vip_*)
            if data.startswith("settings_") or data.startswith("price_") or data.startswith("role_") or data.startswith("vip_mult_"):
                if settings_module:
                    from handlers.settings_commands import SettingsCommands
                    settings_cmd = SettingsCommands(db, settings_module)
                    await settings_cmd.handle_settings_callback(callback_query)
                else:
                    await callback_query.answer("Модуль настроек не инициализирован", show_alert=True)
                return
            
            # Обработка топов
            if data.startswith("top_"):
                parts = data.split("_")
                if len(parts) >= 3:
                    top_type = parts[1]  # messages, words, reputation
                    top_chat_id = int(parts[2])
                    
                    type_mapping = {
                        "messages": "messages",
                        "words": "слова",
                        "reputation": "репутация"
                    }
                    mapped_type = type_mapping.get(top_type, "messages")
                    
                    result = await economy.get_top_users(top_chat_id, mapped_type, 10)
                    if not result.get('error'):
                        # Форматируем как в cmd_top
                        type_names = {
                            "messages": ("сообщениям", "💬", "сообщений"),
                            "слова": ("балансу", "💰", "Слов"),
                            "репутация": ("репутации", "⭐", "")
                        }
                        type_name, emoji, unit = type_names.get(mapped_type, ("сообщениям", "💬", "сообщений"))
                        title = f"Топ-10 по {type_name}"
                        
                        content = f"{emoji} {title}:\n\n"
                        medals = ["🥇", "🥈", "🥉"]
                        
                        for user in result['users']:
                            medal = medals[user['position'] - 1] if user['position'] <= 3 else f"{user['position']}."
                            username = user.get('username', f"user_{user['user_id']}")
                            value = user.get('value', 0)
                            
                            if mapped_type in ["слова"]:
                                value_str = format_number(value)
                                content += f"{medal} @{username}: {value_str} {unit}\n"
                            elif mapped_type == "репутация":
                                value_str = f"+{value}" if value > 0 else str(value) if value < 0 else "0"
                                content += f"{medal} @{username}: {value_str}\n"
                            else:
                                value_str = format_number(value)
                                content += f"{medal} @{username}: {value_str} {unit}\n"
                        
                        keyboard = InlineKeyboardMarkup(row_width=2)
                        keyboard.add(
                            InlineKeyboardButton("💬 Сообщения", callback_data=f"top_messages_{top_chat_id}"),
                            InlineKeyboardButton("💰 Слова", callback_data=f"top_words_{top_chat_id}"),
                            InlineKeyboardButton("⭐ Репутация", callback_data=f"top_reputation_{top_chat_id}")
                        )
                        await callback_query.message.edit_text(format_message(title, content, "🏆"), reply_markup=keyboard, parse_mode='HTML')
                        await callback_query.answer()
                        return
            
            # Обработка досье
            elif data.startswith("dossier_"):
                parts = data.split("_")
                if len(parts) >= 3:
                    action = parts[1]  # full, brief, export
                    target_user_id = int(parts[2])
                    dossier_chat_id = int(parts[3]) if len(parts) > 3 else chat_id
                    
                    if action == "brief":
                        dossier = await moderation.get_user_dossier_extended(target_user_id, dossier_chat_id, brief=True)
                        if not dossier.get('error'):
                            content = f"👤 ID: {target_user_id}\n"
                            content += f"⚡ Варнов: {dossier['warn_count']}\n"
                            content += f"🏆 Достижений: {dossier['achievements_count']}\n"
                            content += f"💰 Баланс: {format_number(dossier['balance'])} Слов\n"
                            content += f"⭐ Репутация: {dossier['reputation']}\n"
                            content += f"📊 Уровень: {dossier['level']}"
                            keyboard = InlineKeyboardMarkup(row_width=2)
                            keyboard.add(
                                InlineKeyboardButton("📋 Полное", callback_data=f"dossier_full_{target_user_id}_{dossier_chat_id}"),
                                InlineKeyboardButton("📄 Экспорт", callback_data=f"dossier_export_{target_user_id}_{dossier_chat_id}")
                            )
                            await callback_query.message.edit_text(format_message("Досье (кратко)", content, "📁"), reply_markup=keyboard, parse_mode='HTML')
                            await callback_query.answer()
                            return
                    elif action == "full":
                        dossier = await moderation.get_user_dossier(target_user_id, dossier_chat_id)
                        if not dossier.get('error'):
                            content = f"👤 Пользователь: ID {target_user_id}\n"
                            content += f"⚡ Варнов: {dossier['warn_count']}\n"
                            content += f"🏆 Достижений: {len(dossier['achievements'])}\n"
                            content += f"💰 Баланс: {format_number(dossier['user'].get('balance', 0))} Слов\n"
                            if dossier['warns']:
                                content += "\n📋 История предупреждений:\n"
                                for warn in dossier['warns'][:5]:
                                    content += f"  • {warn['reason']} ({warn.get('created_at', '')[:10] if warn.get('created_at') else ''})\n"
                            keyboard = InlineKeyboardMarkup(row_width=2)
                            keyboard.add(
                                InlineKeyboardButton("📝 Кратко", callback_data=f"dossier_brief_{target_user_id}_{dossier_chat_id}"),
                                InlineKeyboardButton("📄 Экспорт", callback_data=f"dossier_export_{target_user_id}_{dossier_chat_id}")
                            )
                            await callback_query.message.edit_text(format_message("Досье пользователя", content, "📁"), reply_markup=keyboard, parse_mode='HTML')
                            await callback_query.answer()
                            return
            
            # Обработка баланса и ежедневного бонуса
            elif data.startswith("daily_"):
                chat_id_param = int(data.split("_")[1])
                result = await economy.daily_bonus(user_id, chat_id_param)
                if 'error' in result:
                    await callback_query.answer(result['error'], show_alert=True)
                else:
                    await callback_query.answer(
                        f"Получено {format_number(result['amount'])} Слов! Серия: {result['streak']}",
                        show_alert=True
                    )
                return
            
            # Обработка розыгрышей
            elif data.startswith("raffle_"):
                parts = data.split("_")
                if len(parts) >= 3:
                    action = parts[1]  # join, conduct, participants
                    raffle_id = int(parts[2])
                    raffle_chat_id = int(parts[3]) if len(parts) > 3 else chat_id
                    
                    if action == "join":
                        result = await raffles.join_raffle(raffle_chat_id, raffle_id, user_id)
                        if 'error' in result:
                            await callback_query.answer(result['error'], show_alert=True)
                        else:
                            await callback_query.answer("Вы участвуете в розыгрыше!", show_alert=False)
                        return
            
            # Обработка опросов
            elif data.startswith("poll_"):
                parts = data.split("_")
                if len(parts) >= 3:
                    action = parts[1]  # vote, results
                    poll_id = int(parts[2])
                    
                    if action == "vote" and len(parts) >= 4:
                        option_index = int(parts[3])
                        result = await polls.vote(poll_id, user_id, option_index)
                        if 'error' in result:
                            await callback_query.answer(result['error'], show_alert=True)
                        else:
                            await callback_query.answer(f"Вы проголосовали за: {result['option']}", show_alert=False)
                        return
                    elif action == "results":
                        result = await polls.get_results(poll_id)
                        if not result.get('error'):
                            results_text = f"📊 {result['question']}\n\n"
                            for idx, res in result['results'].items():
                                results_text += f"{idx + 1}. {res['option']}: {res['votes']} голосов\n"
                            results_text += f"\nВсего голосов: {result['total_votes']}"
                            await callback_query.message.edit_text(format_message("Результаты опроса", results_text, "📊"), parse_mode='HTML')
                            await callback_query.answer()
                            return
            
            # Обработка суда
            elif data.startswith("court_"):
                parts = data.split("_")
                if len(parts) >= 4:
                    action = parts[1]  # vote
                    vote_id = int(parts[2])
                    vote_type = parts[3]  # ban, against
                    
                    if action == "vote":
                        result = await court.vote(vote_id, user_id, vote_type)
                        if 'error' in result:
                            await callback_query.answer(result['error'], show_alert=True)
                        else:
                            await callback_query.answer(f"Ваш голос учтен (вес: {result['weight']})", show_alert=False)
                        return
            
            # Обработка статистики
            elif data.startswith("stats_"):
                target_user_id = int(data.split("_")[1])
                user = await db.get_user(target_user_id)
                if user:
                    achievements_list = await achievements.get_user_achievements(target_user_id, chat_id)
                    user['achievements_count'] = len(achievements_list)
                    keyboard = InlineKeyboardMarkup(row_width=2)
                    keyboard.add(
                        InlineKeyboardButton("📁 Досье", callback_data=f"dossier_full_{target_user_id}_{chat_id}"),
                        InlineKeyboardButton("🏆 Награды", callback_data=f"achievements_{target_user_id}_{chat_id}"),
                        InlineKeyboardButton("⚡ Варны", callback_data=f"warns_{target_user_id}_{chat_id}")
                    )
                    await callback_query.message.edit_text(format_user_stats(user, chat_id), reply_markup=keyboard, parse_mode='HTML')
                    await callback_query.answer()
                    return
            
            # Обработка достижений
            elif data.startswith("achievements_"):
                parts = data.split("_")
                if len(parts) >= 3:
                    target_user_id = int(parts[1])
                    achievements_chat_id = int(parts[2]) if len(parts) > 2 else chat_id
                    achievements_list = await achievements.get_user_achievements(target_user_id, achievements_chat_id)
                    
                    if not achievements_list:
                        await callback_query.answer("У пользователя нет достижений", show_alert=True)
                    else:
                        user = await db.get_user(target_user_id)
                        username = user.get('username') or user.get('first_name', 'Пользователь') if user else 'Пользователь'
                        content = f"🏆 Награды @{username}:\n\n"
                        
                        level_names = {
                            1: "Бронза", 2: "Бронза+", 3: "Серебро", 4: "Серебро+", 5: "Золото",
                            6: "Золото+", 7: "Платина", 8: "Платина+", 9: "Алмаз", 10: "Легенда"
                        }
                        
                        for idx, achievement in enumerate(achievements_list[:20], 1):
                            level = achievement.get('level', 1)
                            level_name = level_names.get(level, f"Уровень {level}")
                            reason = achievement.get('reason', 'Не указана')
                            created_at = achievement.get('created_at', '')
                            date_str = created_at[:10] if created_at else 'Неизвестно'
                            
                            content += f"{idx}. {level_name} ({level}⭐)\n"
                            content += f"   💬 {reason}\n"
                            if achievement.get('title'):
                                content += f"   👑 Титул: {achievement['title']}\n"
                            content += f"   📅 {date_str}\n\n"
                        
                        if len(achievements_list) > 20:
                            content += f"... и еще {len(achievements_list) - 20} наград"
                        
                        await callback_query.message.edit_text(format_message("Награды", content, "🏆"), parse_mode='HTML')
                        await callback_query.answer()
                        return
            
            # Обработка варнов
            elif data.startswith("warns_"):
                parts = data.split("_")
                if len(parts) >= 3:
                    target_user_id = int(parts[1])
                    warns_chat_id = int(parts[2]) if len(parts) > 2 else chat_id
                    warns_list = await db.get_warns(target_user_id, warns_chat_id)
                    
                    if not warns_list:
                        await callback_query.answer("У пользователя нет варнов", show_alert=True)
                    else:
                        user = await db.get_user(target_user_id)
                        username = user.get('username') or user.get('first_name', 'Пользователь') if user else 'Пользователь'
                        content = f"⚡ Варны @{username} (всего: {len(warns_list)}):\n\n"
                        
                        for idx, warn in enumerate(warns_list[:20], 1):
                            warn_id = warn.get('warn_id', idx)
                            reason = warn.get('reason', 'Не указана')
                            category = warn.get('category', 'Общее')
                            created_at = warn.get('created_at', '')
                            date_str = created_at[:10] if created_at else 'Неизвестно'
                            
                            content += f"{idx}. ID: {warn_id}\n"
                            content += f"   💬 {reason}\n"
                            content += f"   📂 Категория: {category}\n"
                            content += f"   📅 {date_str}\n\n"
                        
                        if len(warns_list) > 20:
                            content += f"... и еще {len(warns_list) - 20} варнов"
                        
                        await callback_query.message.edit_text(format_message("Варны", content, "⚡"), parse_mode='HTML')
                        await callback_query.answer()
                        return
            
            # Обработка баланса
            elif data.startswith("balance_"):
                target_user_id = int(data.split("_")[1])
                balance = await economy.get_balance(target_user_id)
                keyboard = InlineKeyboardMarkup(row_width=2)
                keyboard.add(
                    InlineKeyboardButton("🎁 Ежедневный бонус", callback_data=f"daily_{chat_id}"),
                    InlineKeyboardButton("🏆 Топ", callback_data=f"top_words_{chat_id}"),
                    InlineKeyboardButton("💸 Перевести", callback_data=f"transfer_menu_{target_user_id}"),
                    InlineKeyboardButton("📊 Статистика", callback_data=f"stats_{target_user_id}")
                )
                await callback_query.message.edit_text(
                    format_message("Ваш баланс", f"💵 Баланс: {format_number(balance)} Слов", "💰"),
                    reply_markup=keyboard,
                    parse_mode='HTML'
                )
                await callback_query.answer()
                return
            
            # Обработка графика
            elif data.startswith("graph_"):
                parts = data.split("_")
                if len(parts) >= 3:
                    days = int(parts[1])
                    graph_chat_id = int(parts[2])
                    result = await economy.get_hourly_activity_graph(graph_chat_id, days)
                    if not result.get('error'):
                        keyboard = InlineKeyboardMarkup(row_width=2)
                        keyboard.add(
                            InlineKeyboardButton("7 дней", callback_data=f"graph_7_{graph_chat_id}"),
                            InlineKeyboardButton("30 дней", callback_data=f"graph_30_{graph_chat_id}")
                        )
                        await callback_query.message.edit_text(f"<pre>{result['graph_text']}</pre>", parse_mode='HTML', reply_markup=keyboard)
                        await callback_query.answer()
                        return
            
        except Exception as e:
            logger.error(f"Ошибка обработки callback {data}: {e}", exc_info=True)
            await callback_query.answer("Произошла ошибка", show_alert=True)
        else:
            await callback_query.answer()
    
    logger.info("Обработчики команд зарегистрированы")
    

