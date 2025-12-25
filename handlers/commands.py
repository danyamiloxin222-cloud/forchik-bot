"""
Обработчики команд бота
"""
from aiogram import Router, F
from aiogram.types import Message
from aiogram.filters import Command, CommandStart
from typing import Optional
import re

from database.db import Database
from modules.economy import EconomyModule
from modules.moderation import ModerationModule
from modules.achievements import AchievementsModule
from utils.formatters import (
    format_message, format_user_stats, format_achievement,
    format_error, format_success, format_help, format_economy_earn,
    format_moderation_action
)
from utils.helpers import parse_user_mention, parse_duration, format_number, check_permission

router = Router()


def setup_handlers(db: Database, economy: EconomyModule, 
                   moderation: ModerationModule, achievements: AchievementsModule):
    """Настройка обработчиков"""
    
    # Определяем функции-обработчики
    async def cmd_start(message: Message):
        """Команда /start"""
        await message.answer(
            format_message(
                "Добро пожаловать!",
                "🤖 Я Форчик — бот для управления вашим сообществом!\n\n"
                "💡 Используйте /help для списка команд",
                "👋"
            )
        )
    
    async def cmd_help(message: Message):
        """Команда помощи"""
        await message.answer(format_help())
    
    async def cmd_balance(message: Message):
        """Показать баланс"""
        user_id = message.from_user.id
        balance = await economy.get_balance(user_id)
        
        await message.answer(
            format_message(
                "Ваш баланс",
                f"💵 Баланс: {format_number(balance)} Слов",
                "💰"
            )
        )
    
    async def cmd_daily(message: Message):
        """Ежедневный бонус"""
        user_id = message.from_user.id
        chat_id = message.chat.id
        
        result = await economy.daily_bonus(user_id, chat_id)
        
        if 'error' in result:
            await message.answer(format_error(result['error']))
        else:
            await message.answer(
                format_message(
                    "Ежедневный бонус",
                    f"💰 Получено: {format_number(result['amount'])} Слов\n"
                    f"🔥 Серия дней: {result['streak']}\n"
                    f"💵 Баланс: {format_number(result['new_balance'])} Слов",
                    "🎁"
                )
            )
    
    async def cmd_warn(message: Message):
        """Выдать предупреждение"""
        # Проверка прав
        user = await db.get_user(message.from_user.id)
        user_role = user.get('role', 'Member') if user else 'Member'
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
        
        user_id = parse_user_mention(user_mention)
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
            warn_text = f"⚠️ Варн #{result['warn_count']} выдан\n"
            warn_text += f"💬 Причина: {reason}\n"
            if result.get('auto_ban'):
                warn_text += "🚫 Автоматический бан на 1 день"
            
            await message.answer(
                format_moderation_action(
                    "Предупреждение выдано",
                    f"@{user_mention}",
                    f"@{message.from_user.username or message.from_user.first_name}",
                    reason
                )
            )
    
    async def cmd_ban(message: Message):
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
        
        user_id = parse_user_mention(user_mention)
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
    
    async def cmd_award(message: Message):
        """Выдать достижение: !наградить 8 @user причина"""
        # Проверка прав
        user = await db.get_user(message.from_user.id)
        user_role = user.get('role', 'Member') if user else 'Member'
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
        
        user_id = parse_user_mention(user_mention)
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
    
    async def cmd_stats(message: Message):
        """Показать статистику"""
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
        
        await message.answer(format_user_stats(user, message.chat.id))
    
    async def cmd_dossier(message: Message):
        """Показать досье пользователя"""
        # Парсинг: !досье @user или !досье (себя)
        text = message.text or ""
        parts = text.split(maxsplit=1)
        
        if len(parts) > 1:
            user_mention = parts[1]
            user_id = parse_user_mention(user_mention)
            if not user_id:
                await message.answer(format_error("Не удалось найти пользователя"))
                return
        else:
            user_id = message.from_user.id
        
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
                    content += f"  • {warn['reason']} ({warn['created_at'][:10]})\n"
            
            await message.answer(
                format_message("Досье пользователя", content, "📁")
            )
    
    async def cmd_clean(message: Message):
        """Очистить сообщения"""
        # Проверка прав
        user = await db.get_user(message.from_user.id)
        user_role = user.get('role', 'Member') if user else 'Member'
        if not check_permission(user_role, 'Moderator'):
            await message.answer(format_error("Недостаточно прав", "Требуется роль: Модератор"))
            return
        
        # Парсинг: !очистить @user 100
        text = message.text or ""
        parts = text.split()
        
        if len(parts) < 2:
            await message.answer(format_error("Использование: !очистить @user [количество]"))
            return
        
        user_mention = parts[1]
        count = int(parts[2]) if len(parts) > 2 and parts[2].isdigit() else 100
        
        user_id = parse_user_mention(user_mention)
        if not user_id:
            await message.answer(format_error("Не удалось найти пользователя"))
            return
        
        result = await moderation.delete_messages(
            chat_id=message.chat.id,
            user_id=user_id,
            count=count
        )
        
        await message.answer(
            format_success(
                f"Удалено {count} сообщений от @{user_mention}"
            )
        )
    
    # Обработчик команд с префиксом "!"
    @router.message(F.text.startswith("!"))
    async def handle_exclamation_commands(message: Message):
        """Обработка команд с префиксом !"""
        text = message.text or ""
        if not text or len(text) < 2:
            return
        command = text.split()[0][1:].lower()  # Убираем "!" и берем первое слово
        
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
        elif command in ["бан", "ban"]:
            await cmd_ban(message)
        elif command in ["наградить", "award"]:
            await cmd_award(message)
        elif command in ["стата", "stats", "статистика"]:
            await cmd_stats(message)
        elif command in ["досье", "dossier"]:
            await cmd_dossier(message)
        elif command in ["очистить", "clean", "delete"]:
            await cmd_clean(message)
    
    # Обработчик /start
    @router.message(CommandStart())
    async def cmd_start_slash(message: Message):
        await cmd_start(message)
    
    return router

