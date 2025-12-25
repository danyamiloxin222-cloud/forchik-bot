"""
Модели базы данных для бота Форчик
"""
from dataclasses import dataclass
from datetime import datetime
from typing import Optional, List, Dict, Any
import json


@dataclass
class User:
    """Модель пользователя"""
    user_id: int
    username: Optional[str] = None
    first_name: Optional[str] = None
    last_name: Optional[str] = None
    balance: int = 0  # Баланс "Слов"
    reputation: int = 0  # Репутация (+/-)
    level: int = 1  # Уровень пользователя
    experience: int = 0  # Опыт
    warns: int = 0  # Количество варнов
    is_banned: bool = False
    ban_until: Optional[datetime] = None
    is_muted: bool = False
    mute_until: Optional[datetime] = None
    vip_until: Optional[datetime] = None
    joined_at: Optional[datetime] = None
    last_message_at: Optional[datetime] = None
    messages_count: int = 0
    daily_bonus_claimed: bool = False
    daily_bonus_streak: int = 0
    daily_messages_today: int = 0
    role: str = "Member"  # Роль пользователя
    custom_title: Optional[str] = None
    profile_bio: Optional[str] = None
    profile_status: Optional[str] = None


@dataclass
class Chat:
    """Модель чата"""
    chat_id: int
    chat_type: str  # group, supergroup
    title: Optional[str] = None
    welcome_message: Optional[str] = None
    goodbye_message: Optional[str] = None
    economy_enabled: bool = True
    moderation_enabled: bool = True
    clans_enabled: bool = True
    games_enabled: bool = True
    settings: Optional[Dict[str, Any]] = None


@dataclass
class Warn:
    """Модель предупреждения"""
    warn_id: int
    user_id: int
    chat_id: int
    moderator_id: int
    reason: str
    category: str = "Общее"
    created_at: datetime = None
    expires_at: Optional[datetime] = None


@dataclass
class Achievement:
    """Модель достижения"""
    achievement_id: int
    user_id: int
    chat_id: int
    level: int  # 1-10
    reason: str
    awarded_by: Optional[int] = None  # ID модератора или None для авто
    words_reward: int = 0
    title: Optional[str] = None
    created_at: datetime = None


@dataclass
class Relationship:
    """Модель отношений"""
    relationship_id: int
    user1_id: int
    user2_id: int
    chat_id: int
    type: str  # friend, dating, engaged, married
    level: int = 0  # Уровень отношений
    started_at: datetime = None
    interactions: int = 0


@dataclass
class Clan:
    """Модель клана"""
    clan_id: int
    chat_id: int
    tag: str
    name: str
    description: Optional[str] = None
    leader_id: int = None
    treasury: int = 0  # Казна клана
    level: int = 1
    created_at: datetime = None


@dataclass
class ClanMember:
    """Модель участника клана"""
    member_id: int
    clan_id: int
    user_id: int
    role: str = "Member"  # Member, Officer, Leader
    joined_at: datetime = None


@dataclass
class Duel:
    """Модель дуэли"""
    duel_id: int
    chat_id: int
    challenger_id: int
    opponent_id: int
    bet: int
    type: str = "random"  # random, rps, quiz, reaction, math
    status: str = "pending"  # pending, active, finished
    winner_id: Optional[int] = None
    created_at: datetime = None
    finished_at: Optional[datetime] = None


@dataclass
class Bookmark:
    """Модель закладки"""
    bookmark_id: int
    user_id: int
    chat_id: int
    message_id: int
    title: Optional[str] = None
    category: Optional[str] = None
    created_at: datetime = None


@dataclass
class Note:
    """Модель заметки"""
    note_id: int
    user_id: int
    chat_id: int
    content: str
    is_public: bool = False
    target_user_id: Optional[int] = None
    created_at: datetime = None


@dataclass
class Timer:
    """Модель таймера"""
    timer_id: int
    chat_id: int
    created_by: int
    duration_minutes: int
    message: str
    status: str = "active"  # active, finished
    created_at: datetime = None
    expires_at: datetime = None


@dataclass
class Guard:
    """Модель стража (автомодерация)"""
    guard_id: int
    chat_id: int
    name: str
    type: str  # caps, links, flood, keywords
    condition: str  # JSON с условиями
    action: str  # JSON с действиями
    exceptions: Optional[str] = None  # JSON с исключениями
    enabled: bool = True
    severity: int = 1  # 1-3


@dataclass
class Report:
    """Модель репорта"""
    report_id: int
    chat_id: int
    reporter_id: int
    reported_user_id: int
    message_id: Optional[int] = None
    reason: str = ""
    status: str = "pending"  # pending, reviewed, resolved
    moderator_id: Optional[int] = None
    created_at: datetime = None
    resolved_at: Optional[datetime] = None



