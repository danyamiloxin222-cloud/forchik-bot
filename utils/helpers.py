"""
Вспомогательные функции
"""
from typing import Optional, List
from datetime import datetime, timedelta
import re


def parse_duration(duration_str: str) -> Optional[timedelta]:
    """Парсинг длительности (например, '7д', '1ч', '30м')"""
    if not duration_str:
        return None
    
    duration_str = duration_str.lower().strip()
    
    # Регулярное выражение для парсинга
    pattern = r'(\d+)([дчмс])'
    match = re.match(pattern, duration_str)
    
    if not match:
        return None
    
    value = int(match.group(1))
    unit = match.group(2)
    
    units = {
        'с': 'seconds',
        'м': 'minutes',
        'ч': 'hours',
        'д': 'days'
    }
    
    if unit not in units:
        return None
    
    kwargs = {units[unit]: value}
    return timedelta(**kwargs)


def format_duration(delta: timedelta) -> str:
    """Форматировать timedelta в строку"""
    total_seconds = int(delta.total_seconds())
    
    days = total_seconds // 86400
    hours = (total_seconds % 86400) // 3600
    minutes = (total_seconds % 3600) // 60
    seconds = total_seconds % 60
    
    parts = []
    if days:
        parts.append(f"{days}д")
    if hours:
        parts.append(f"{hours}ч")
    if minutes:
        parts.append(f"{minutes}м")
    if seconds and not parts:
        parts.append(f"{seconds}с")
    
    return " ".join(parts) if parts else "0с"


def parse_user_mention(text: str) -> Optional[int]:
    """Извлечь user_id из упоминания (@username или user_id)"""
    # Попытка найти user_id в тексте
    user_id_match = re.search(r'(\d+)', text)
    if user_id_match:
        return int(user_id_match.group(1))
    return None


async def parse_user_mention_advanced(message, mention_text: str, db) -> Optional[int]:
    """Извлечь user_id из упоминания, используя entities и поиск по username"""
    if not mention_text:
        return None
    
    # Сначала попробуем найти user_id в тексте (если это число)
    user_id = parse_user_mention(mention_text)
    if user_id:
        return user_id
    
    # Если есть entities в сообщении, ищем упоминания
    if hasattr(message, 'entities') and message.entities:
        text = message.text or message.caption or ""
        for entity in message.entities:
            if entity.type == 'text_mention':
                # Это упоминание с user_id (в aiogram 2.x это user)
                if hasattr(entity, 'user') and entity.user:
                    return entity.user.id
            elif entity.type == 'mention':
                # Это упоминание @username - извлекаем username
                start = entity.offset
                length = entity.length
                if start + length <= len(text):
                    mention = text[start:start + length]
                    username = mention.lstrip('@')
                    # Ищем пользователя по username в базе
                    if db and username:
                        try:
                            async with db.conn.cursor() as cursor:
                                await cursor.execute(
                                    "SELECT user_id FROM users WHERE username = ? COLLATE NOCASE LIMIT 1",
                                    (username,)
                                )
                                row = await cursor.fetchone()
                                if row:
                                    return dict(row).get('user_id')
                        except Exception:
                            pass
    
    # Если упоминание в тексте, попробуем найти по username
    # Убираем @ если есть и лишние пробелы
    username = mention_text.strip().lstrip('@')
    if username:
        # Ищем пользователя по username в базе
        if db:
            try:
                async with db.conn.cursor() as cursor:
                    await cursor.execute(
                        "SELECT user_id FROM users WHERE username = ? COLLATE NOCASE LIMIT 1",
                        (username,)
                    )
                    row = await cursor.fetchone()
                    if row:
                        return dict(row).get('user_id')
            except Exception:
                pass
    
    return None


def calculate_message_bonus(text: str, has_media: bool = False) -> dict:
    """Рассчитать бонусы за сообщение"""
    bonuses = {}
    
    # Бонус за длину
    length = len(text)
    if length > 200:
        bonuses['long'] = 1.0  # +100%
    elif length > 100:
        bonuses['long'] = 0.5  # +50%
    elif length > 50:
        bonuses['long'] = 0.25  # +25%
    
    # Бонус за вопрос
    if '?' in text:
        bonuses['question'] = 0.2  # +20%
    
    # Бонус за медиа
    if has_media and len(text) > 20:
        bonuses['media'] = 0.3  # +30%
    
    return bonuses


def calculate_earn_amount(base: int, bonuses: dict) -> int:
    """Рассчитать итоговую сумму заработка"""
    total = base
    for bonus_type, bonus_value in bonuses.items():
        total += int(base * bonus_value)
    return total


def is_valid_role(role: str) -> bool:
    """Проверить валидность роли"""
    valid_roles = [
        "Owner", "Creator", "Admin", "Moderator", 
        "Helper", "VIP", "Veteran", "Active", "Member"
    ]
    return role in valid_roles


async def get_user_chat_role(bot, chat_id: int, user_id: int, db_role: str = 'Member') -> str:
    """Получить реальную роль пользователя в чате через Telegram API"""
    try:
        chat_member = await bot.get_chat_member(chat_id, user_id)
        
        # Определяем роль на основе статуса в чате
        status = chat_member.status
        
        if status == 'creator':
            return 'Creator'  # Владелец чата - самая высокая роль
        elif status == 'administrator':
            # Администратор - проверяем, может ли он управлять чатом
            if hasattr(chat_member, 'can_manage_chat') and chat_member.can_manage_chat:
                return 'Admin'
            else:
                return 'Moderator'
        elif status == 'member':
            # Используем роль из базы данных, если она выше Member
            if db_role in ['Owner', 'Creator', 'Admin', 'Moderator', 'Helper', 'VIP', 'Veteran', 'Active']:
                return db_role
            return 'Member'
        else:
            # Для остальных статусов (left, kicked) возвращаем роль из базы
            return db_role if db_role != 'Member' else 'Member'
    except Exception:
        # В случае ошибки используем роль из базы данных
        # Но если в базе нет роли, а пользователь может быть владельцем, возвращаем Creator
        if db_role == 'Member':
            # Попробуем проверить, может ли это быть владелец
            # В личных чатах или если бот не может получить информацию
            return 'Member'
        return db_role


def check_permission(user_role: str, required_role: str) -> bool:
    """Проверить права доступа"""
    role_hierarchy = {
        "Owner": 10,
        "Creator": 9,
        "Admin": 8,
        "Moderator": 7,
        "Helper": 6,
        "VIP": 5,
        "Veteran": 4,
        "Active": 3,
        "Member": 1
    }
    
    user_level = role_hierarchy.get(user_role, 0)
    required_level = role_hierarchy.get(required_role, 999)
    
    return user_level >= required_level


def format_number(num: int) -> str:
    """Форматировать число с разделителями"""
    return f"{num:,}".replace(",", " ")


def get_achievement_level_name(level: int) -> str:
    """Получить название уровня достижения"""
    names = {
        1: "Бронза",
        2: "Бронза+",
        3: "Серебро",
        4: "Серебро+",
        5: "Золото",
        6: "Золото+",
        7: "Платина",
        8: "Платина+",
        9: "Алмаз",
        10: "Легенда"
    }
    return names.get(level, f"Уровень {level}")


def get_achievement_emoji(level: int) -> str:
    """Получить эмодзи для уровня достижения"""
    emojis = {
        1: "1️⃣", 2: "2️⃣", 3: "3️⃣", 4: "4️⃣", 5: "5️⃣",
        6: "6️⃣", 7: "7️⃣", 8: "8️⃣", 9: "9️⃣", 10: "🔟"
    }
    return emojis.get(level, "🏆")


def is_url(text: str) -> bool:
    """Проверить, является ли текст URL"""
    url_pattern = re.compile(
        r'http[s]?://(?:[a-zA-Z]|[0-9]|[$-_@.&+]|[!*\\(\\),]|(?:%[0-9a-fA-F][0-9a-fA-F]))+'
    )
    return bool(url_pattern.match(text))


def extract_domain(url: str) -> Optional[str]:
    """Извлечь домен из URL"""
    pattern = r'https?://(?:www\.)?([^/]+)'
    match = re.search(pattern, url)
    return match.group(1) if match else None


def count_caps_percentage(text: str) -> float:
    """Посчитать процент заглавных букв"""
    if not text:
        return 0.0
    
    letters = [c for c in text if c.isalpha()]
    if not letters:
        return 0.0
    
    caps = sum(1 for c in letters if c.isupper())
    return (caps / len(letters)) * 100 if letters else 0.0


