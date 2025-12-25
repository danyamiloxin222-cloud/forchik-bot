"""
Работа с базой данных SQLite
"""
import aiosqlite
import json
from datetime import datetime, timedelta
from typing import Optional, List, Dict, Any
from pathlib import Path
import config


class Database:
    def __init__(self, db_path: str = config.DATABASE_PATH):
        self.db_path = db_path
        self.conn: Optional[aiosqlite.Connection] = None

    async def connect(self):
        """Подключение к базе данных"""
        self.conn = await aiosqlite.connect(self.db_path)
        self.conn.row_factory = aiosqlite.Row
        await self.init_tables()

    async def close(self):
        """Закрытие соединения"""
        if self.conn:
            await self.conn.close()

    async def init_tables(self):
        """Инициализация таблиц"""
        async with self.conn.cursor() as cursor:
            # Пользователи
            await cursor.execute("""
                CREATE TABLE IF NOT EXISTS users (
                    user_id INTEGER PRIMARY KEY,
                    username TEXT,
                    first_name TEXT,
                    last_name TEXT,
                    balance INTEGER DEFAULT 0,
                    reputation INTEGER DEFAULT 0,
                    level INTEGER DEFAULT 1,
                    experience INTEGER DEFAULT 0,
                    warns INTEGER DEFAULT 0,
                    is_banned INTEGER DEFAULT 0,
                    ban_until TEXT,
                    is_muted INTEGER DEFAULT 0,
                    mute_until TEXT,
                    vip_until TEXT,
                    joined_at TEXT,
                    last_message_at TEXT,
                    messages_count INTEGER DEFAULT 0,
                    daily_bonus_claimed INTEGER DEFAULT 0,
                    daily_bonus_streak INTEGER DEFAULT 0,
                    daily_messages_today INTEGER DEFAULT 0,
                    role TEXT DEFAULT 'Member',
                    custom_title TEXT,
                    profile_bio TEXT,
                    profile_status TEXT
                )
            """)

            # Чаты
            await cursor.execute("""
                CREATE TABLE IF NOT EXISTS chats (
                    chat_id INTEGER PRIMARY KEY,
                    chat_type TEXT,
                    title TEXT,
                    welcome_message TEXT,
                    goodbye_message TEXT,
                    economy_enabled INTEGER DEFAULT 1,
                    moderation_enabled INTEGER DEFAULT 1,
                    clans_enabled INTEGER DEFAULT 1,
                    games_enabled INTEGER DEFAULT 1,
                    settings TEXT
                )
            """)

            # Предупреждения
            await cursor.execute("""
                CREATE TABLE IF NOT EXISTS warns (
                    warn_id INTEGER PRIMARY KEY AUTOINCREMENT,
                    user_id INTEGER,
                    chat_id INTEGER,
                    moderator_id INTEGER,
                    reason TEXT,
                    category TEXT DEFAULT 'Общее',
                    created_at TEXT,
                    expires_at TEXT,
                    FOREIGN KEY (user_id) REFERENCES users(user_id),
                    FOREIGN KEY (chat_id) REFERENCES chats(chat_id)
                )
            """)

            # Достижения
            await cursor.execute("""
                CREATE TABLE IF NOT EXISTS achievements (
                    achievement_id INTEGER PRIMARY KEY AUTOINCREMENT,
                    user_id INTEGER,
                    chat_id INTEGER,
                    level INTEGER,
                    reason TEXT,
                    awarded_by INTEGER,
                    words_reward INTEGER,
                    title TEXT,
                    created_at TEXT,
                    FOREIGN KEY (user_id) REFERENCES users(user_id),
                    FOREIGN KEY (chat_id) REFERENCES chats(chat_id)
                )
            """)

            # Отношения
            await cursor.execute("""
                CREATE TABLE IF NOT EXISTS relationships (
                    relationship_id INTEGER PRIMARY KEY AUTOINCREMENT,
                    user1_id INTEGER,
                    user2_id INTEGER,
                    chat_id INTEGER,
                    type TEXT,
                    level INTEGER DEFAULT 0,
                    started_at TEXT,
                    interactions INTEGER DEFAULT 0,
                    FOREIGN KEY (user1_id) REFERENCES users(user_id),
                    FOREIGN KEY (user2_id) REFERENCES users(user_id),
                    FOREIGN KEY (chat_id) REFERENCES chats(chat_id)
                )
            """)

            # Кланы
            await cursor.execute("""
                CREATE TABLE IF NOT EXISTS clans (
                    clan_id INTEGER PRIMARY KEY AUTOINCREMENT,
                    chat_id INTEGER,
                    tag TEXT UNIQUE,
                    name TEXT,
                    description TEXT,
                    leader_id INTEGER,
                    treasury INTEGER DEFAULT 0,
                    level INTEGER DEFAULT 1,
                    created_at TEXT,
                    FOREIGN KEY (chat_id) REFERENCES chats(chat_id),
                    FOREIGN KEY (leader_id) REFERENCES users(user_id)
                )
            """)

            # Участники кланов
            await cursor.execute("""
                CREATE TABLE IF NOT EXISTS clan_members (
                    member_id INTEGER PRIMARY KEY AUTOINCREMENT,
                    clan_id INTEGER,
                    user_id INTEGER,
                    role TEXT DEFAULT 'Member',
                    joined_at TEXT,
                    FOREIGN KEY (clan_id) REFERENCES clans(clan_id),
                    FOREIGN KEY (user_id) REFERENCES users(user_id),
                    UNIQUE(clan_id, user_id)
                )
            """)

            # Дуэли
            await cursor.execute("""
                CREATE TABLE IF NOT EXISTS duels (
                    duel_id INTEGER PRIMARY KEY AUTOINCREMENT,
                    chat_id INTEGER,
                    challenger_id INTEGER,
                    opponent_id INTEGER,
                    bet INTEGER,
                    type TEXT DEFAULT 'random',
                    status TEXT DEFAULT 'pending',
                    winner_id INTEGER,
                    created_at TEXT,
                    finished_at TEXT,
                    FOREIGN KEY (chat_id) REFERENCES chats(chat_id),
                    FOREIGN KEY (challenger_id) REFERENCES users(user_id),
                    FOREIGN KEY (opponent_id) REFERENCES users(user_id)
                )
            """)
            
            # Турниры
            await cursor.execute("""
                CREATE TABLE IF NOT EXISTS tournaments (
                    tournament_id INTEGER PRIMARY KEY AUTOINCREMENT,
                    chat_id INTEGER,
                    creator_id INTEGER,
                    name TEXT,
                    prize_pool INTEGER,
                    entry_fee INTEGER,
                    status TEXT DEFAULT 'registration',
                    created_at TEXT,
                    FOREIGN KEY (chat_id) REFERENCES chats(chat_id),
                    FOREIGN KEY (creator_id) REFERENCES users(user_id)
                )
            """)
            
            # Участники турниров
            await cursor.execute("""
                CREATE TABLE IF NOT EXISTS tournament_participants (
                    participant_id INTEGER PRIMARY KEY AUTOINCREMENT,
                    tournament_id INTEGER,
                    user_id INTEGER,
                    joined_at TEXT,
                    FOREIGN KEY (tournament_id) REFERENCES tournaments(tournament_id),
                    FOREIGN KEY (user_id) REFERENCES users(user_id),
                    UNIQUE(tournament_id, user_id)
                )
            """)

            # Закладки
            await cursor.execute("""
                CREATE TABLE IF NOT EXISTS bookmarks (
                    bookmark_id INTEGER PRIMARY KEY AUTOINCREMENT,
                    user_id INTEGER,
                    chat_id INTEGER,
                    message_id INTEGER,
                    title TEXT,
                    category TEXT,
                    created_at TEXT,
                    FOREIGN KEY (user_id) REFERENCES users(user_id),
                    FOREIGN KEY (chat_id) REFERENCES chats(chat_id)
                )
            """)

            # Заметки
            await cursor.execute("""
                CREATE TABLE IF NOT EXISTS notes (
                    note_id INTEGER PRIMARY KEY AUTOINCREMENT,
                    user_id INTEGER,
                    chat_id INTEGER,
                    content TEXT,
                    is_public INTEGER DEFAULT 0,
                    target_user_id INTEGER,
                    created_at TEXT,
                    FOREIGN KEY (user_id) REFERENCES users(user_id),
                    FOREIGN KEY (chat_id) REFERENCES chats(chat_id)
                )
            """)

            # Таймеры
            await cursor.execute("""
                CREATE TABLE IF NOT EXISTS timers (
                    timer_id INTEGER PRIMARY KEY AUTOINCREMENT,
                    chat_id INTEGER,
                    created_by INTEGER,
                    duration_minutes INTEGER,
                    message TEXT,
                    status TEXT DEFAULT 'active',
                    created_at TEXT,
                    expires_at TEXT,
                    FOREIGN KEY (chat_id) REFERENCES chats(chat_id),
                    FOREIGN KEY (created_by) REFERENCES users(user_id)
                )
            """)

            # Стражи (автомодерация)
            await cursor.execute("""
                CREATE TABLE IF NOT EXISTS guards (
                    guard_id INTEGER PRIMARY KEY AUTOINCREMENT,
                    chat_id INTEGER,
                    name TEXT,
                    type TEXT,
                    condition TEXT,
                    action TEXT,
                    exceptions TEXT,
                    enabled INTEGER DEFAULT 1,
                    severity INTEGER DEFAULT 1,
                    FOREIGN KEY (chat_id) REFERENCES chats(chat_id)
                )
            """)

            # Репорты
            await cursor.execute("""
                CREATE TABLE IF NOT EXISTS reports (
                    report_id INTEGER PRIMARY KEY AUTOINCREMENT,
                    chat_id INTEGER,
                    reporter_id INTEGER,
                    reported_user_id INTEGER,
                    message_id INTEGER,
                    reason TEXT,
                    status TEXT DEFAULT 'pending',
                    moderator_id INTEGER,
                    created_at TEXT,
                    resolved_at TEXT,
                    FOREIGN KEY (chat_id) REFERENCES chats(chat_id),
                    FOREIGN KEY (reporter_id) REFERENCES users(user_id),
                    FOREIGN KEY (reported_user_id) REFERENCES users(user_id)
                )
            """)

            # Досье (заметки модераторов)
            await cursor.execute("""
                CREATE TABLE IF NOT EXISTS dossier_notes (
                    note_id INTEGER PRIMARY KEY AUTOINCREMENT,
                    user_id INTEGER,
                    chat_id INTEGER,
                    moderator_id INTEGER,
                    note TEXT,
                    created_at TEXT,
                    FOREIGN KEY (user_id) REFERENCES users(user_id),
                    FOREIGN KEY (chat_id) REFERENCES chats(chat_id)
                )
            """)

            # События
            await cursor.execute("""
                CREATE TABLE IF NOT EXISTS events (
                    event_id INTEGER PRIMARY KEY AUTOINCREMENT,
                    chat_id INTEGER,
                    creator_id INTEGER,
                    title TEXT,
                    event_date TEXT,
                    description TEXT,
                    prize TEXT,
                    status TEXT DEFAULT 'upcoming',
                    created_at TEXT,
                    FOREIGN KEY (chat_id) REFERENCES chats(chat_id),
                    FOREIGN KEY (creator_id) REFERENCES users(user_id)
                )
            """)

            # Розыгрыши
            await cursor.execute("""
                CREATE TABLE IF NOT EXISTS raffles (
                    raffle_id INTEGER PRIMARY KEY AUTOINCREMENT,
                    chat_id INTEGER,
                    creator_id INTEGER,
                    prize TEXT,
                    prize_amount INTEGER DEFAULT 0,
                    duration_minutes INTEGER,
                    expires_at TEXT,
                    status TEXT DEFAULT 'active',
                    winner_id INTEGER,
                    min_activity INTEGER DEFAULT 10,
                    created_at TEXT,
                    FOREIGN KEY (chat_id) REFERENCES chats(chat_id),
                    FOREIGN KEY (creator_id) REFERENCES users(user_id),
                    FOREIGN KEY (winner_id) REFERENCES users(user_id)
                )
            """)

            # Участники розыгрышей
            await cursor.execute("""
                CREATE TABLE IF NOT EXISTS raffle_participants (
                    participant_id INTEGER PRIMARY KEY AUTOINCREMENT,
                    raffle_id INTEGER,
                    user_id INTEGER,
                    joined_at TEXT,
                    FOREIGN KEY (raffle_id) REFERENCES raffles(raffle_id),
                    FOREIGN KEY (user_id) REFERENCES users(user_id),
                    UNIQUE(raffle_id, user_id)
                )
            """)

            # Каталог знаний
            await cursor.execute("""
                CREATE TABLE IF NOT EXISTS catalog (
                    entry_id INTEGER PRIMARY KEY AUTOINCREMENT,
                    chat_id INTEGER,
                    creator_id INTEGER,
                    title TEXT,
                    url TEXT,
                    description TEXT,
                    category TEXT,
                    created_at TEXT,
                    FOREIGN KEY (chat_id) REFERENCES chats(chat_id),
                    FOREIGN KEY (creator_id) REFERENCES users(user_id)
                )
            """)

            # Роли с правами
            await cursor.execute("""
                CREATE TABLE IF NOT EXISTS role_permissions (
                    role_id INTEGER PRIMARY KEY AUTOINCREMENT,
                    chat_id INTEGER,
                    role_name TEXT,
                    permissions TEXT,
                    auto_assign_condition TEXT,
                    created_at TEXT,
                    UNIQUE(chat_id, role_name)
                )
            """)

            # Категории варнов
            await cursor.execute("""
                CREATE TABLE IF NOT EXISTS warn_categories (
                    category_id INTEGER PRIMARY KEY AUTOINCREMENT,
                    chat_id INTEGER,
                    category_name TEXT,
                    words_penalty INTEGER DEFAULT 0,
                    auto_ban_count INTEGER DEFAULT 0,
                    created_at TEXT,
                    UNIQUE(chat_id, category_name)
                )
            """)

            # Народный суд (голосование за бан)
            await cursor.execute("""
                CREATE TABLE IF NOT EXISTS court_votes (
                    vote_id INTEGER PRIMARY KEY AUTOINCREMENT,
                    chat_id INTEGER,
                    target_user_id INTEGER,
                    reason TEXT,
                    duration_minutes INTEGER DEFAULT 15,
                    quorum INTEGER DEFAULT 10,
                    min_reputation INTEGER DEFAULT 10,
                    min_time_in_chat_days INTEGER DEFAULT 7,
                    auto_ban_enabled INTEGER DEFAULT 0,
                    status TEXT DEFAULT 'active',
                    created_at TEXT,
                    expires_at TEXT,
                    FOREIGN KEY (chat_id) REFERENCES chats(chat_id),
                    FOREIGN KEY (target_user_id) REFERENCES users(user_id)
                )
            """)

            # Голоса в народном суде
            await cursor.execute("""
                CREATE TABLE IF NOT EXISTS court_vote_votes (
                    vote_vote_id INTEGER PRIMARY KEY AUTOINCREMENT,
                    vote_id INTEGER,
                    voter_id INTEGER,
                    vote_type TEXT,
                    weight INTEGER DEFAULT 1,
                    created_at TEXT,
                    FOREIGN KEY (vote_id) REFERENCES court_votes(vote_id),
                    FOREIGN KEY (voter_id) REFERENCES users(user_id),
                    UNIQUE(vote_id, voter_id)
                )
            """)

            # База антиспам
            await cursor.execute("""
                CREATE TABLE IF NOT EXISTS spam_database (
                    spam_id INTEGER PRIMARY KEY AUTOINCREMENT,
                    user_id INTEGER,
                    chat_id INTEGER,
                    report_count INTEGER DEFAULT 1,
                    reason TEXT,
                    is_global INTEGER DEFAULT 0,
                    created_at TEXT,
                    FOREIGN KEY (user_id) REFERENCES users(user_id)
                )
            """)

            # Лимиты пользователей
            await cursor.execute("""
                CREATE TABLE IF NOT EXISTS user_limits (
                    limit_id INTEGER PRIMARY KEY AUTOINCREMENT,
                    user_id INTEGER,
                    chat_id INTEGER,
                    limit_type TEXT,
                    limit_value INTEGER,
                    period_type TEXT,
                    expires_at TEXT,
                    FOREIGN KEY (user_id) REFERENCES users(user_id),
                    FOREIGN KEY (chat_id) REFERENCES chats(chat_id),
                    UNIQUE(user_id, chat_id, limit_type)
                )
            """)

            # Шаблоны модерации
            await cursor.execute("""
                CREATE TABLE IF NOT EXISTS moderation_templates (
                    template_id INTEGER PRIMARY KEY AUTOINCREMENT,
                    chat_id INTEGER,
                    template_name TEXT,
                    action_type TEXT,
                    duration TEXT,
                    reason TEXT,
                    created_at TEXT,
                    UNIQUE(chat_id, template_name)
                )
            """)

            # Массовые операции
            await cursor.execute("""
                CREATE TABLE IF NOT EXISTS mass_operations (
                    operation_id INTEGER PRIMARY KEY AUTOINCREMENT,
                    chat_id INTEGER,
                    creator_id INTEGER,
                    operation_name TEXT,
                    action_type TEXT,
                    user_ids TEXT,
                    status TEXT DEFAULT 'pending',
                    created_at TEXT,
                    FOREIGN KEY (chat_id) REFERENCES chats(chat_id),
                    FOREIGN KEY (creator_id) REFERENCES users(user_id)
                )
            """)

            # Опросы
            await cursor.execute("""
                CREATE TABLE IF NOT EXISTS polls (
                    poll_id INTEGER PRIMARY KEY AUTOINCREMENT,
                    chat_id INTEGER,
                    creator_id INTEGER,
                    question TEXT,
                    options TEXT,
                    cost INTEGER DEFAULT 0,
                    min_reputation INTEGER DEFAULT 0,
                    status TEXT DEFAULT 'active',
                    created_at TEXT,
                    FOREIGN KEY (chat_id) REFERENCES chats(chat_id),
                    FOREIGN KEY (creator_id) REFERENCES users(user_id)
                )
            """)

            # Голоса в опросах
            await cursor.execute("""
                CREATE TABLE IF NOT EXISTS poll_votes (
                    poll_vote_id INTEGER PRIMARY KEY AUTOINCREMENT,
                    poll_id INTEGER,
                    user_id INTEGER,
                    option_index INTEGER,
                    created_at TEXT,
                    FOREIGN KEY (poll_id) REFERENCES polls(poll_id),
                    FOREIGN KEY (user_id) REFERENCES users(user_id),
                    UNIQUE(poll_id, user_id)
                )
            """)

            # Бизнес
            await cursor.execute("""
                CREATE TABLE IF NOT EXISTS businesses (
                    business_id INTEGER PRIMARY KEY AUTOINCREMENT,
                    chat_id INTEGER,
                    owner_id INTEGER,
                    business_type TEXT,
                    business_name TEXT,
                    level INTEGER DEFAULT 1,
                    daily_income INTEGER DEFAULT 0,
                    created_at TEXT,
                    FOREIGN KEY (chat_id) REFERENCES chats(chat_id),
                    FOREIGN KEY (owner_id) REFERENCES users(user_id)
                )
            """)

            # Кружки
            await cursor.execute("""
                CREATE TABLE IF NOT EXISTS circles (
                    circle_id INTEGER PRIMARY KEY AUTOINCREMENT,
                    chat_id INTEGER,
                    creator_id INTEGER,
                    name TEXT,
                    description TEXT,
                    created_at TEXT,
                    FOREIGN KEY (chat_id) REFERENCES chats(chat_id),
                    FOREIGN KEY (creator_id) REFERENCES users(user_id),
                    UNIQUE(chat_id, name)
                )
            """)

            # Участники кружков
            await cursor.execute("""
                CREATE TABLE IF NOT EXISTS circle_members (
                    member_id INTEGER PRIMARY KEY AUTOINCREMENT,
                    circle_id INTEGER,
                    user_id INTEGER,
                    joined_at TEXT,
                    FOREIGN KEY (circle_id) REFERENCES circles(circle_id),
                    FOREIGN KEY (user_id) REFERENCES users(user_id),
                    UNIQUE(circle_id, user_id)
                )
            """)

            # Автоматические достижения
            await cursor.execute("""
                CREATE TABLE IF NOT EXISTS auto_achievements (
                    auto_achievement_id INTEGER PRIMARY KEY AUTOINCREMENT,
                    chat_id INTEGER,
                    name TEXT,
                    condition TEXT,
                    achievement_level INTEGER,
                    created_at TEXT,
                    UNIQUE(chat_id, name)
                )
            """)

            # Реакции-донаты
            await cursor.execute("""
                CREATE TABLE IF NOT EXISTS reaction_donations (
                    donation_id INTEGER PRIMARY KEY AUTOINCREMENT,
                    chat_id INTEGER,
                    reaction_emoji TEXT,
                    words_amount INTEGER,
                    daily_limit INTEGER DEFAULT 20,
                    enabled INTEGER DEFAULT 0,
                    UNIQUE(chat_id, reaction_emoji)
                )
            """)
            
            # Лог реакций-донатов
            await cursor.execute("""
                CREATE TABLE IF NOT EXISTS reaction_donations_log (
                    log_id INTEGER PRIMARY KEY AUTOINCREMENT,
                    chat_id INTEGER,
                    message_author_id INTEGER,
                    reactor_id INTEGER,
                    reaction TEXT,
                    amount INTEGER,
                    date TEXT,
                    created_at TEXT,
                    FOREIGN KEY (chat_id) REFERENCES chats(chat_id),
                    FOREIGN KEY (message_author_id) REFERENCES users(user_id),
                    FOREIGN KEY (reactor_id) REFERENCES users(user_id)
                )
            """)

            # Логи
            await cursor.execute("""
                CREATE TABLE IF NOT EXISTS logs (
                    log_id INTEGER PRIMARY KEY AUTOINCREMENT,
                    chat_id INTEGER,
                    log_type TEXT,
                    user_id INTEGER,
                    action TEXT,
                    details TEXT,
                    created_at TEXT,
                    FOREIGN KEY (chat_id) REFERENCES chats(chat_id),
                    FOREIGN KEY (user_id) REFERENCES users(user_id)
                )
            """)

            # Бэкапы
            await cursor.execute("""
                CREATE TABLE IF NOT EXISTS backups (
                    backup_id INTEGER PRIMARY KEY AUTOINCREMENT,
                    chat_id INTEGER,
                    backup_type TEXT,
                    backup_data TEXT,
                    created_at TEXT,
                    FOREIGN KEY (chat_id) REFERENCES chats(chat_id)
                )
            """)

            # Рефералы
            await cursor.execute("""
                CREATE TABLE IF NOT EXISTS referrals (
                    referral_id INTEGER PRIMARY KEY AUTOINCREMENT,
                    referrer_id INTEGER,
                    referred_id INTEGER,
                    chat_id INTEGER,
                    referral_code TEXT,
                    reward_claimed INTEGER DEFAULT 0,
                    created_at TEXT,
                    registered_at TEXT,
                    FOREIGN KEY (referrer_id) REFERENCES users(user_id),
                    FOREIGN KEY (referred_id) REFERENCES users(user_id),
                    FOREIGN KEY (chat_id) REFERENCES chats(chat_id),
                    UNIQUE(referrer_id, referred_id, chat_id)
                )
            """)

            # Квесты
            await cursor.execute("""
                CREATE TABLE IF NOT EXISTS quests (
                    quest_id INTEGER PRIMARY KEY AUTOINCREMENT,
                    chat_id INTEGER,
                    creator_id INTEGER,
                    quest_name TEXT,
                    tasks TEXT,
                    reward_words INTEGER,
                    status TEXT DEFAULT 'active',
                    created_at TEXT,
                    FOREIGN KEY (chat_id) REFERENCES chats(chat_id),
                    FOREIGN KEY (creator_id) REFERENCES users(user_id)
                )
            """)

            # Прогресс квестов
            await cursor.execute("""
                CREATE TABLE IF NOT EXISTS quest_progress (
                    progress_id INTEGER PRIMARY KEY AUTOINCREMENT,
                    quest_id INTEGER,
                    user_id INTEGER,
                    tasks_completed TEXT,
                    completed INTEGER DEFAULT 0,
                    created_at TEXT,
                    FOREIGN KEY (quest_id) REFERENCES quests(quest_id),
                    FOREIGN KEY (user_id) REFERENCES users(user_id),
                    UNIQUE(quest_id, user_id)
                )
            """)

            # Рейтинги сезонов
            await cursor.execute("""
                CREATE TABLE IF NOT EXISTS rating_seasons (
                    season_id INTEGER PRIMARY KEY AUTOINCREMENT,
                    chat_id INTEGER,
                    season_name TEXT,
                    start_date TEXT,
                    end_date TEXT,
                    status TEXT DEFAULT 'active',
                    created_at TEXT,
                    FOREIGN KEY (chat_id) REFERENCES chats(chat_id)
                )
            """)

            # Рейтинги пользователей
            await cursor.execute("""
                CREATE TABLE IF NOT EXISTS user_ratings (
                    rating_id INTEGER PRIMARY KEY AUTOINCREMENT,
                    season_id INTEGER,
                    user_id INTEGER,
                    points INTEGER DEFAULT 0,
                    rank INTEGER,
                    FOREIGN KEY (season_id) REFERENCES rating_seasons(season_id),
                    FOREIGN KEY (user_id) REFERENCES users(user_id),
                    UNIQUE(season_id, user_id)
                )
            """)
            
            # Лог репутации
            await cursor.execute("""
                CREATE TABLE IF NOT EXISTS reputation_log (
                    log_id INTEGER PRIMARY KEY AUTOINCREMENT,
                    from_user_id INTEGER,
                    to_user_id INTEGER,
                    type TEXT,
                    date TEXT,
                    created_at TEXT,
                    FOREIGN KEY (from_user_id) REFERENCES users(user_id),
                    FOREIGN KEY (to_user_id) REFERENCES users(user_id)
                )
            """)
            
            # Лог сообщений для статистики по часам
            await cursor.execute("""
                CREATE TABLE IF NOT EXISTS message_log (
                    log_id INTEGER PRIMARY KEY AUTOINCREMENT,
                    chat_id INTEGER,
                    user_id INTEGER,
                    hour INTEGER,
                    date TEXT,
                    created_at TEXT,
                    FOREIGN KEY (chat_id) REFERENCES chats(chat_id),
                    FOREIGN KEY (user_id) REFERENCES users(user_id)
                )
            """)

            # Настройки команд (цены, требования к ролям/уровням)
            await cursor.execute("""
                CREATE TABLE IF NOT EXISTS command_settings (
                    setting_id INTEGER PRIMARY KEY AUTOINCREMENT,
                    chat_id INTEGER DEFAULT 0,
                    command_name TEXT NOT NULL,
                    setting_type TEXT NOT NULL,
                    value TEXT NOT NULL,
                    created_at TEXT,
                    updated_at TEXT,
                    UNIQUE(chat_id, command_name, setting_type)
                )
            """)

            await self.conn.commit()

    # Методы для работы с пользователями
    async def get_user(self, user_id: int) -> Optional[Dict]:
        """Получить пользователя"""
        async with self.conn.cursor() as cursor:
            await cursor.execute("SELECT * FROM users WHERE user_id = ?", (user_id,))
            row = await cursor.fetchone()
            return dict(row) if row else None

    async def create_user(self, user_id: int, username: str = None, 
                         first_name: str = None, last_name: str = None):
        """Создать пользователя"""
        async with self.conn.cursor() as cursor:
            await cursor.execute("""
                INSERT OR IGNORE INTO users 
                (user_id, username, first_name, last_name, joined_at)
                VALUES (?, ?, ?, ?, ?)
            """, (user_id, username, first_name, last_name, datetime.now().isoformat()))
            await self.conn.commit()

    async def update_user(self, user_id: int, **kwargs):
        """Обновить пользователя"""
        if not kwargs:
            return
        set_clause = ", ".join([f"{k} = ?" for k in kwargs.keys()])
        values = list(kwargs.values()) + [user_id]
        async with self.conn.cursor() as cursor:
            await cursor.execute(f"UPDATE users SET {set_clause} WHERE user_id = ?", values)
            await self.conn.commit()

    async def add_balance(self, user_id: int, amount: int):
        """Добавить баланс"""
        async with self.conn.cursor() as cursor:
            await cursor.execute(
                "UPDATE users SET balance = balance + ? WHERE user_id = ?",
                (amount, user_id)
            )
            await self.conn.commit()

    async def subtract_balance(self, user_id: int, amount: int) -> bool:
        """Вычесть баланс (возвращает True если успешно)"""
        async with self.conn.cursor() as cursor:
            await cursor.execute(
                "SELECT balance FROM users WHERE user_id = ?",
                (user_id,)
            )
            row = await cursor.fetchone()
            if row and row['balance'] >= amount:
                await cursor.execute(
                    "UPDATE users SET balance = balance - ? WHERE user_id = ?",
                    (amount, user_id)
                )
                await self.conn.commit()
                return True
            return False

    # Методы для работы с чатами
    async def get_chat(self, chat_id: int) -> Optional[Dict]:
        """Получить чат"""
        async with self.conn.cursor() as cursor:
            await cursor.execute("SELECT * FROM chats WHERE chat_id = ?", (chat_id,))
            row = await cursor.fetchone()
            if row:
                chat = dict(row)
                if chat.get('settings'):
                    chat['settings'] = json.loads(chat['settings'])
                return chat
            return None

    async def create_chat(self, chat_id: int, chat_type: str, title: str = None):
        """Создать чат"""
        async with self.conn.cursor() as cursor:
            await cursor.execute("""
                INSERT OR IGNORE INTO chats (chat_id, chat_type, title)
                VALUES (?, ?, ?)
            """, (chat_id, chat_type, title))
            await self.conn.commit()

    async def update_chat(self, chat_id: int, **kwargs):
        """Обновить чат"""
        if not kwargs:
            return
        if 'settings' in kwargs and isinstance(kwargs['settings'], dict):
            kwargs['settings'] = json.dumps(kwargs['settings'])
        set_clause = ", ".join([f"{k} = ?" for k in kwargs.keys()])
        values = list(kwargs.values()) + [chat_id]
        async with self.conn.cursor() as cursor:
            await cursor.execute(f"UPDATE chats SET {set_clause} WHERE chat_id = ?", values)
            await self.conn.commit()

    # Методы для работы с предупреждениями
    async def add_warn(self, user_id: int, chat_id: int, moderator_id: int, 
                      reason: str, category: str = "Общее"):
        """Добавить предупреждение"""
        async with self.conn.cursor() as cursor:
            await cursor.execute("""
                INSERT INTO warns 
                (user_id, chat_id, moderator_id, reason, category, created_at)
                VALUES (?, ?, ?, ?, ?, ?)
            """, (user_id, chat_id, moderator_id, reason, category, datetime.now().isoformat()))
            await cursor.execute(
                "UPDATE users SET warns = warns + 1 WHERE user_id = ?",
                (user_id,)
            )
            await self.conn.commit()
            return cursor.lastrowid

    async def get_warns(self, user_id: int, chat_id: int) -> List[Dict]:
        """Получить предупреждения пользователя"""
        async with self.conn.cursor() as cursor:
            await cursor.execute("""
                SELECT * FROM warns 
                WHERE user_id = ? AND chat_id = ?
                ORDER BY created_at DESC
            """, (user_id, chat_id))
            rows = await cursor.fetchall()
            return [dict(row) for row in rows]
    
    async def remove_warn(self, warn_id: int, chat_id: int) -> bool:
        """Удалить предупреждение по ID"""
        async with self.conn.cursor() as cursor:
            await cursor.execute("""
                DELETE FROM warns 
                WHERE warn_id = ? AND chat_id = ?
            """, (warn_id, chat_id))
            await self.conn.commit()
            return cursor.rowcount > 0
    
    async def remove_last_warn(self, user_id: int, chat_id: int) -> bool:
        """Удалить последнее предупреждение пользователя"""
        async with self.conn.cursor() as cursor:
            await cursor.execute("""
                DELETE FROM warns 
                WHERE warn_id = (
                    SELECT warn_id FROM warns 
                    WHERE user_id = ? AND chat_id = ?
                    ORDER BY created_at DESC 
                    LIMIT 1
                )
            """, (user_id, chat_id))
            await self.conn.commit()
            if cursor.rowcount > 0:
                # Обновить счетчик варнов
                await cursor.execute(
                    "UPDATE users SET warns = warns - 1 WHERE user_id = ? AND warns > 0",
                    (user_id,)
                )
                await self.conn.commit()
            return cursor.rowcount > 0

    # Методы для работы с достижениями
    async def add_achievement(self, user_id: int, chat_id: int, level: int,
                             reason: str, awarded_by: int = None,
                             words_reward: int = 0, title: str = None):
        """Добавить достижение"""
        async with self.conn.cursor() as cursor:
            await cursor.execute("""
                INSERT INTO achievements
                (user_id, chat_id, level, reason, awarded_by, words_reward, title, created_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """, (user_id, chat_id, level, reason, awarded_by, words_reward, title,
                  datetime.now().isoformat()))
            await self.conn.commit()
            return cursor.lastrowid

    async def get_achievements(self, user_id: int, chat_id: int) -> List[Dict]:
        """Получить достижения пользователя"""
        async with self.conn.cursor() as cursor:
            await cursor.execute("""
                SELECT * FROM achievements
                WHERE user_id = ? AND chat_id = ?
                ORDER BY level DESC, created_at DESC
            """, (user_id, chat_id))
            rows = await cursor.fetchall()
            return [dict(row) for row in rows]

    # Методы для работы с кланами
    async def create_clan(self, chat_id: int, tag: str, name: str, 
                         description: str, leader_id: int):
        """Создать клан"""
        async with self.conn.cursor() as cursor:
            await cursor.execute("""
                INSERT INTO clans (chat_id, tag, name, description, leader_id, created_at)
                VALUES (?, ?, ?, ?, ?, ?)
            """, (chat_id, tag, name, description, leader_id, datetime.now().isoformat()))
            await self.conn.commit()
            return cursor.lastrowid
    
    async def get_clan_by_tag(self, chat_id: int, tag: str) -> Optional[Dict]:
        """Получить клан по тегу"""
        async with self.conn.cursor() as cursor:
            await cursor.execute(
                "SELECT * FROM clans WHERE chat_id = ? AND tag = ?",
                (chat_id, tag)
            )
            row = await cursor.fetchone()
            return dict(row) if row else None
    
    async def add_clan_member(self, clan_id: int, user_id: int, role: str = "Member"):
        """Добавить участника в клан"""
        async with self.conn.cursor() as cursor:
            await cursor.execute("""
                INSERT OR REPLACE INTO clan_members (clan_id, user_id, role, joined_at)
                VALUES (?, ?, ?, ?)
            """, (clan_id, user_id, role, datetime.now().isoformat()))
            await self.conn.commit()
    
    # Методы для работы с отношениями
    async def create_relationship(self, user1_id: int, user2_id: int, 
                                chat_id: int, rel_type: str):
        """Создать отношения"""
        async with self.conn.cursor() as cursor:
            await cursor.execute("""
                INSERT INTO relationships (user1_id, user2_id, chat_id, type, started_at)
                VALUES (?, ?, ?, ?, ?)
            """, (user1_id, user2_id, chat_id, rel_type, datetime.now().isoformat()))
            await self.conn.commit()
            return cursor.lastrowid
    
    # Методы для работы с дуэлями
    async def create_duel(self, chat_id: int, challenger_id: int, opponent_id: int,
                         bet: int, duel_type: str = "random"):
        """Создать дуэль"""
        async with self.conn.cursor() as cursor:
            await cursor.execute("""
                INSERT INTO duels (chat_id, challenger_id, opponent_id, bet, type, created_at, status)
                VALUES (?, ?, ?, ?, ?, ?, 'pending')
            """, (chat_id, challenger_id, opponent_id, bet, duel_type, datetime.now().isoformat()))
            await self.conn.commit()
            return cursor.lastrowid
    
    async def finish_duel(self, duel_id: int, winner_id: int):
        """Завершить дуэль"""
        async with self.conn.cursor() as cursor:
            await cursor.execute("""
                UPDATE duels 
                SET status = 'finished', winner_id = ?, finished_at = ?
                WHERE duel_id = ?
            """, ('finished', winner_id, datetime.now().isoformat(), duel_id))
            await self.conn.commit()
    
    # Методы для работы с закладками
    async def add_bookmark(self, user_id: int, chat_id: int, message_id: int,
                          title: str = None, category: str = None):
        """Добавить закладку"""
        async with self.conn.cursor() as cursor:
            await cursor.execute("""
                INSERT INTO bookmarks (user_id, chat_id, message_id, title, category, created_at)
                VALUES (?, ?, ?, ?, ?, ?)
            """, (user_id, chat_id, message_id, title, category, datetime.now().isoformat()))
            await self.conn.commit()
            return cursor.lastrowid
    
    async def get_bookmarks(self, user_id: int, chat_id: int) -> List[Dict]:
        """Получить закладки пользователя"""
        async with self.conn.cursor() as cursor:
            await cursor.execute("""
                SELECT * FROM bookmarks 
                WHERE user_id = ? AND chat_id = ?
                ORDER BY created_at DESC
            """, (user_id, chat_id))
            rows = await cursor.fetchall()
            return [dict(row) for row in rows]
    
    # Методы для работы с заметками
    async def add_note(self, user_id: int, chat_id: int, content: str,
                      is_public: bool = False, target_user_id: int = None):
        """Добавить заметку"""
        async with self.conn.cursor() as cursor:
            await cursor.execute("""
                INSERT INTO notes (user_id, chat_id, content, is_public, target_user_id, created_at)
                VALUES (?, ?, ?, ?, ?, ?)
            """, (user_id, chat_id, content, 1 if is_public else 0, target_user_id, 
                  datetime.now().isoformat()))
            await self.conn.commit()
            return cursor.lastrowid
    
    async def get_notes(self, user_id: int, chat_id: int, is_public: bool = None) -> List[Dict]:
        """Получить заметки"""
        async with self.conn.cursor() as cursor:
            if is_public is None:
                await cursor.execute("""
                    SELECT * FROM notes 
                    WHERE (user_id = ? OR target_user_id = ?) AND chat_id = ?
                    ORDER BY created_at DESC
                """, (user_id, user_id, chat_id))
            else:
                await cursor.execute("""
                    SELECT * FROM notes 
                    WHERE (user_id = ? OR target_user_id = ?) AND chat_id = ? AND is_public = ?
                    ORDER BY created_at DESC
                """, (user_id, user_id, chat_id, 1 if is_public else 0))
            rows = await cursor.fetchall()
            return [dict(row) for row in rows]
    
    # Методы для работы с таймерами
    async def create_timer(self, chat_id: int, created_by: int, duration_minutes: int,
                          message: str):
        """Создать таймер"""
        expires_at = (datetime.now() + timedelta(minutes=duration_minutes)).isoformat()
        async with self.conn.cursor() as cursor:
            await cursor.execute("""
                INSERT INTO timers (chat_id, created_by, duration_minutes, message, 
                                  created_at, expires_at, status)
                VALUES (?, ?, ?, ?, ?, ?, 'active')
            """, (chat_id, created_by, duration_minutes, message, 
                  datetime.now().isoformat(), expires_at))
            await self.conn.commit()
            return cursor.lastrowid
    
    # Методы для работы с репортами
    async def create_report(self, chat_id: int, reporter_id: int, reported_user_id: int,
                           message_id: int, reason: str):
        """Создать репорт"""
        async with self.conn.cursor() as cursor:
            await cursor.execute("""
                INSERT INTO reports (chat_id, reporter_id, reported_user_id, message_id, 
                                   reason, status, created_at)
                VALUES (?, ?, ?, ?, ?, 'pending', ?)
            """, (chat_id, reporter_id, reported_user_id, message_id, reason, 
                  datetime.now().isoformat()))
            await self.conn.commit()
            return cursor.lastrowid
    
    async def get_pending_reports(self, chat_id: int) -> List[Dict]:
        """Получить ожидающие репорты"""
        async with self.conn.cursor() as cursor:
            await cursor.execute("""
                SELECT * FROM reports 
                WHERE chat_id = ? AND status = 'pending'
                ORDER BY created_at ASC
            """, (chat_id,))
            rows = await cursor.fetchall()
            return [dict(row) for row in rows]
    
    async def resolve_report(self, report_id: int, moderator_id: int):
        """Закрыть репорт"""
        async with self.conn.cursor() as cursor:
            await cursor.execute("""
                UPDATE reports 
                SET status = 'resolved', moderator_id = ?, resolved_at = ?
                WHERE report_id = ?
            """, ('resolved', moderator_id, datetime.now().isoformat(), report_id))
            await self.conn.commit()
    
    # Методы для работы со стражами (автомодерация)
    async def add_guard(self, chat_id: int, name: str, guard_type: str, condition: str,
                       action: str, exceptions: str = None, severity: int = 1):
        """Добавить стражу"""
        async with self.conn.cursor() as cursor:
            await cursor.execute("""
                INSERT INTO guards (chat_id, name, type, condition, action, exceptions, severity, enabled)
                VALUES (?, ?, ?, ?, ?, ?, ?, 1)
            """, (chat_id, name, guard_type, condition, action, exceptions, severity))
            await self.conn.commit()
            return cursor.lastrowid
    
    async def get_guards(self, chat_id: int, enabled_only: bool = True) -> List[Dict]:
        """Получить стражей"""
        async with self.conn.cursor() as cursor:
            if enabled_only:
                await cursor.execute("""
                    SELECT * FROM guards 
                    WHERE chat_id = ? AND enabled = 1
                    ORDER BY severity DESC
                """, (chat_id,))
            else:
                await cursor.execute("""
                    SELECT * FROM guards 
                    WHERE chat_id = ?
                    ORDER BY severity DESC
                """, (chat_id,))
            rows = await cursor.fetchall()
            return [dict(row) for row in rows]
    
    async def toggle_guard_enabled(self, guard_id: int, enabled: bool):
        """Включить/выключить стражу"""
        async with self.conn.cursor() as cursor:
            await cursor.execute("""
                UPDATE guards SET enabled = ? WHERE guard_id = ?
            """, (1 if enabled else 0, guard_id))
            await self.conn.commit()

    # Методы для работы с ролями и правами
    async def create_role(self, chat_id: int, role_name: str, permissions: str):
        """Создать роль с правами"""
        async with self.conn.cursor() as cursor:
            await cursor.execute("""
                INSERT OR REPLACE INTO role_permissions 
                (chat_id, role_name, permissions, created_at)
                VALUES (?, ?, ?, ?)
            """, (chat_id, role_name, permissions, datetime.now().isoformat()))
            await self.conn.commit()
            return cursor.lastrowid

    async def get_role_permissions(self, chat_id: int, role_name: str) -> Optional[Dict]:
        """Получить права роли"""
        async with self.conn.cursor() as cursor:
            await cursor.execute("""
                SELECT * FROM role_permissions 
                WHERE chat_id = ? AND role_name = ?
            """, (chat_id, role_name))
            row = await cursor.fetchone()
            return dict(row) if row else None

    async def get_all_roles(self, chat_id: int) -> List[Dict]:
        """Получить все роли чата"""
        async with self.conn.cursor() as cursor:
            await cursor.execute("""
                SELECT * FROM role_permissions WHERE chat_id = ?
            """, (chat_id,))
            rows = await cursor.fetchall()
            return [dict(row) for row in rows]

    # Методы для работы с категориями варнов
    async def create_warn_category(self, chat_id: int, category_name: str, 
                                   words_penalty: int = 0, auto_ban_count: int = 0):
        """Создать категорию варнов"""
        async with self.conn.cursor() as cursor:
            await cursor.execute("""
                INSERT OR REPLACE INTO warn_categories 
                (chat_id, category_name, words_penalty, auto_ban_count, created_at)
                VALUES (?, ?, ?, ?, ?)
            """, (chat_id, category_name, words_penalty, auto_ban_count, datetime.now().isoformat()))
            await self.conn.commit()
            return cursor.lastrowid

    async def get_warn_category(self, chat_id: int, category_name: str) -> Optional[Dict]:
        """Получить категорию варнов"""
        async with self.conn.cursor() as cursor:
            await cursor.execute("""
                SELECT * FROM warn_categories 
                WHERE chat_id = ? AND category_name = ?
            """, (chat_id, category_name))
            row = await cursor.fetchone()
            return dict(row) if row else None

    async def get_warn_categories(self, chat_id: int) -> List[Dict]:
        """Получить все категории варнов"""
        async with self.conn.cursor() as cursor:
            await cursor.execute("""
                SELECT * FROM warn_categories WHERE chat_id = ?
            """, (chat_id,))
            rows = await cursor.fetchall()
            return [dict(row) for row in rows]

    # Методы для работы с народным судом
    async def create_court_vote(self, chat_id: int, target_user_id: int, reason: str,
                               duration_minutes: int = 15, quorum: int = 10,
                               min_reputation: int = 10, min_time_in_chat_days: int = 7,
                               auto_ban_enabled: bool = False):
        """Создать голосование за бан"""
        expires_at = (datetime.now() + timedelta(minutes=duration_minutes)).isoformat()
        async with self.conn.cursor() as cursor:
            await cursor.execute("""
                INSERT INTO court_votes 
                (chat_id, target_user_id, reason, duration_minutes, quorum,
                 min_reputation, min_time_in_chat_days, auto_ban_enabled, 
                 status, created_at, expires_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, 'active', ?, ?)
            """, (chat_id, target_user_id, reason, duration_minutes, quorum,
                 min_reputation, min_time_in_chat_days, 1 if auto_ban_enabled else 0,
                 datetime.now().isoformat(), expires_at))
            await self.conn.commit()
            return cursor.lastrowid

    async def add_court_vote(self, vote_id: int, voter_id: int, vote_type: str, weight: int = 1):
        """Добавить голос в народный суд"""
        async with self.conn.cursor() as cursor:
            await cursor.execute("""
                INSERT OR REPLACE INTO court_vote_votes 
                (vote_id, voter_id, vote_type, weight, created_at)
                VALUES (?, ?, ?, ?, ?)
            """, (vote_id, voter_id, vote_type, weight, datetime.now().isoformat()))
            await self.conn.commit()

    async def get_court_vote(self, vote_id: int) -> Optional[Dict]:
        """Получить голосование"""
        async with self.conn.cursor() as cursor:
            await cursor.execute("SELECT * FROM court_votes WHERE vote_id = ?", (vote_id,))
            row = await cursor.fetchone()
            return dict(row) if row else None

    async def get_court_vote_votes(self, vote_id: int) -> List[Dict]:
        """Получить голоса в голосовании"""
        async with self.conn.cursor() as cursor:
            await cursor.execute("""
                SELECT * FROM court_vote_votes WHERE vote_id = ?
            """, (vote_id,))
            rows = await cursor.fetchall()
            return [dict(row) for row in rows]

    # Методы для работы с антиспам базой
    async def add_spam_report(self, user_id: int, chat_id: int, reason: str, is_global: bool = False):
        """Добавить репорт в антиспам базу"""
        async with self.conn.cursor() as cursor:
            # Проверить существующий репорт
            await cursor.execute("""
                SELECT * FROM spam_database 
                WHERE user_id = ? AND chat_id = ?
            """, (user_id, chat_id))
            existing = await cursor.fetchone()
            
            if existing:
                await cursor.execute("""
                    UPDATE spam_database 
                    SET report_count = report_count + 1, reason = ?
                    WHERE user_id = ? AND chat_id = ?
                """, (reason, user_id, chat_id))
            else:
                await cursor.execute("""
                    INSERT INTO spam_database 
                    (user_id, chat_id, report_count, reason, is_global, created_at)
                    VALUES (?, ?, 1, ?, ?, ?)
                """, (user_id, chat_id, reason, 1 if is_global else 0, datetime.now().isoformat()))
            await self.conn.commit()
            return cursor.lastrowid

    async def get_spam_info(self, user_id: int) -> Optional[Dict]:
        """Получить информацию об антиспам"""
        async with self.conn.cursor() as cursor:
            await cursor.execute("""
                SELECT * FROM spam_database WHERE user_id = ?
            """, (user_id,))
            row = await cursor.fetchone()
            return dict(row) if row else None

    # Методы для работы с лимитами
    async def set_user_limit(self, user_id: int, chat_id: int, limit_type: str,
                            limit_value: int, period_type: str, expires_at: str = None):
        """Установить лимит пользователю"""
        async with self.conn.cursor() as cursor:
            await cursor.execute("""
                INSERT OR REPLACE INTO user_limits 
                (user_id, chat_id, limit_type, limit_value, period_type, expires_at)
                VALUES (?, ?, ?, ?, ?, ?)
            """, (user_id, chat_id, limit_type, limit_value, period_type, expires_at))
            await self.conn.commit()

    async def get_user_limit(self, user_id: int, chat_id: int, limit_type: str) -> Optional[Dict]:
        """Получить лимит пользователя"""
        async with self.conn.cursor() as cursor:
            await cursor.execute("""
                SELECT * FROM user_limits 
                WHERE user_id = ? AND chat_id = ? AND limit_type = ?
            """, (user_id, chat_id, limit_type))
            row = await cursor.fetchone()
            return dict(row) if row else None

    # Методы для работы с шаблонами модерации
    async def create_moderation_template(self, chat_id: int, template_name: str,
                                        action_type: str, duration: str = None, reason: str = None):
        """Создать шаблон модерации"""
        async with self.conn.cursor() as cursor:
            await cursor.execute("""
                INSERT OR REPLACE INTO moderation_templates 
                (chat_id, template_name, action_type, duration, reason, created_at)
                VALUES (?, ?, ?, ?, ?, ?)
            """, (chat_id, template_name, action_type, duration, reason, datetime.now().isoformat()))
            await self.conn.commit()
            return cursor.lastrowid

    async def get_moderation_template(self, chat_id: int, template_name: str) -> Optional[Dict]:
        """Получить шаблон модерации"""
        async with self.conn.cursor() as cursor:
            await cursor.execute("""
                SELECT * FROM moderation_templates 
                WHERE chat_id = ? AND template_name = ?
            """, (chat_id, template_name))
            row = await cursor.fetchone()
            return dict(row) if row else None

    # Методы для работы с опросами
    async def create_poll(self, chat_id: int, creator_id: int, question: str,
                         options: str, cost: int = 0, min_reputation: int = 0):
        """Создать опрос"""
        async with self.conn.cursor() as cursor:
            await cursor.execute("""
                INSERT INTO polls 
                (chat_id, creator_id, question, options, cost, min_reputation, status, created_at)
                VALUES (?, ?, ?, ?, ?, ?, 'active', ?)
            """, (chat_id, creator_id, question, options, cost, min_reputation, datetime.now().isoformat()))
            await self.conn.commit()
            return cursor.lastrowid

    async def add_poll_vote(self, poll_id: int, user_id: int, option_index: int):
        """Добавить голос в опрос"""
        async with self.conn.cursor() as cursor:
            await cursor.execute("""
                INSERT OR REPLACE INTO poll_votes 
                (poll_id, user_id, option_index, created_at)
                VALUES (?, ?, ?, ?)
            """, (poll_id, user_id, option_index, datetime.now().isoformat()))
            await self.conn.commit()

    async def get_poll(self, poll_id: int) -> Optional[Dict]:
        """Получить опрос"""
        async with self.conn.cursor() as cursor:
            await cursor.execute("SELECT * FROM polls WHERE poll_id = ?", (poll_id,))
            row = await cursor.fetchone()
            return dict(row) if row else None

    async def get_poll_votes(self, poll_id: int) -> List[Dict]:
        """Получить голоса в опросе"""
        async with self.conn.cursor() as cursor:
            await cursor.execute("SELECT * FROM poll_votes WHERE poll_id = ?", (poll_id,))
            rows = await cursor.fetchall()
            return [dict(row) for row in rows]

    # Методы для работы с бизнесом
    async def create_business(self, chat_id: int, owner_id: int, business_type: str,
                             business_name: str, level: int = 1, daily_income: int = 0):
        """Создать бизнес"""
        async with self.conn.cursor() as cursor:
            await cursor.execute("""
                INSERT INTO businesses 
                (chat_id, owner_id, business_type, business_name, level, daily_income, created_at)
                VALUES (?, ?, ?, ?, ?, ?, ?)
            """, (chat_id, owner_id, business_type, business_name, level, daily_income, datetime.now().isoformat()))
            await self.conn.commit()
            return cursor.lastrowid

    async def get_user_businesses(self, user_id: int, chat_id: int) -> List[Dict]:
        """Получить бизнесы пользователя"""
        async with self.conn.cursor() as cursor:
            await cursor.execute("""
                SELECT * FROM businesses 
                WHERE owner_id = ? AND chat_id = ?
            """, (user_id, chat_id))
            rows = await cursor.fetchall()
            return [dict(row) for row in rows]

    # Методы для работы с кружками
    async def create_circle(self, chat_id: int, creator_id: int, name: str, description: str = None):
        """Создать кружок"""
        async with self.conn.cursor() as cursor:
            await cursor.execute("""
                INSERT OR REPLACE INTO circles 
                (chat_id, creator_id, name, description, created_at)
                VALUES (?, ?, ?, ?, ?)
            """, (chat_id, creator_id, name, description, datetime.now().isoformat()))
            await self.conn.commit()
            return cursor.lastrowid

    async def add_circle_member(self, circle_id: int, user_id: int):
        """Добавить участника в кружок"""
        async with self.conn.cursor() as cursor:
            await cursor.execute("""
                INSERT OR REPLACE INTO circle_members 
                (circle_id, user_id, joined_at)
                VALUES (?, ?, ?)
            """, (circle_id, user_id, datetime.now().isoformat()))
            await self.conn.commit()

    # Методы для работы с автоматическими достижениями
    async def create_auto_achievement(self, chat_id: int, name: str, condition: str, achievement_level: int):
        """Создать автоматическое достижение"""
        async with self.conn.cursor() as cursor:
            await cursor.execute("""
                INSERT OR REPLACE INTO auto_achievements 
                (chat_id, name, condition, achievement_level, created_at)
                VALUES (?, ?, ?, ?, ?)
            """, (chat_id, name, condition, achievement_level, datetime.now().isoformat()))
            await self.conn.commit()
            return cursor.lastrowid

    async def get_auto_achievements(self, chat_id: int) -> List[Dict]:
        """Получить автоматические достижения"""
        async with self.conn.cursor() as cursor:
            await cursor.execute("SELECT * FROM auto_achievements WHERE chat_id = ?", (chat_id,))
            rows = await cursor.fetchall()
            return [dict(row) for row in rows]

    # Методы для работы с реакциями-донатами
    async def set_reaction_donation(self, chat_id: int, reaction_emoji: str,
                                   words_amount: int, daily_limit: int = 20, enabled: bool = True):
        """Настроить реакцию-донат"""
        async with self.conn.cursor() as cursor:
            await cursor.execute("""
                INSERT OR REPLACE INTO reaction_donations 
                (chat_id, reaction_emoji, words_amount, daily_limit, enabled)
                VALUES (?, ?, ?, ?, ?)
            """, (chat_id, reaction_emoji, words_amount, daily_limit, 1 if enabled else 0))
            await self.conn.commit()

    async def get_reaction_donations(self, chat_id: int) -> List[Dict]:
        """Получить реакции-донаты"""
        async with self.conn.cursor() as cursor:
            await cursor.execute("""
                SELECT * FROM reaction_donations 
                WHERE chat_id = ? AND enabled = 1
            """, (chat_id,))
            rows = await cursor.fetchall()
            return [dict(row) for row in rows]

    # Методы для работы с логами
    async def add_log(self, chat_id: int, log_type: str, user_id: int, action: str, details: str = None):
        """Добавить лог"""
        async with self.conn.cursor() as cursor:
            await cursor.execute("""
                INSERT INTO logs 
                (chat_id, log_type, user_id, action, details, created_at)
                VALUES (?, ?, ?, ?, ?, ?)
            """, (chat_id, log_type, user_id, action, details, datetime.now().isoformat()))
            await self.conn.commit()

    # Методы для работы с досье заметками
    async def add_dossier_note(self, user_id: int, chat_id: int, moderator_id: int, note: str):
        """Добавить заметку в досье"""
        async with self.conn.cursor() as cursor:
            await cursor.execute("""
                INSERT INTO dossier_notes 
                (user_id, chat_id, moderator_id, note, created_at)
                VALUES (?, ?, ?, ?, ?)
            """, (user_id, chat_id, moderator_id, note, datetime.now().isoformat()))
            await self.conn.commit()
            return cursor.lastrowid

    async def get_dossier_notes(self, user_id: int, chat_id: int) -> List[Dict]:
        """Получить заметки досье"""
        async with self.conn.cursor() as cursor:
            await cursor.execute("""
                SELECT * FROM dossier_notes 
                WHERE user_id = ? AND chat_id = ?
                ORDER BY created_at DESC
            """, (user_id, chat_id))
            rows = await cursor.fetchall()
            return [dict(row) for row in rows]


