"""
Модуль достижений
"""
from typing import Dict, Optional, List
from datetime import datetime
from database.db import Database
from utils.formatters import format_achievement
from utils.helpers import get_achievement_level_name, get_achievement_emoji
import config


class AchievementsModule:
    def __init__(self, db: Database):
        self.db = db
    
    async def award_achievement(self, user_id: int, chat_id: int, level: int,
                                reason: str, awarded_by: int = None) -> Dict:
        """Выдать достижение"""
        if level < 1 or level > 10:
            return {'error': 'Уровень должен быть от 1 до 10'}
        
        # Получить награду по уровню
        reward_config = config.ACHIEVEMENT_LEVELS.get(level, {})
        words_reward = reward_config.get('words', 0)
        title = reward_config.get('title', '')
        
        # Выдать достижение
        achievement_id = await self.db.add_achievement(
            user_id=user_id,
            chat_id=chat_id,
            level=level,
            reason=reason,
            awarded_by=awarded_by,
            words_reward=words_reward,
            title=title if title else None
        )
        
        # Начислить награду
        if words_reward > 0:
            await self.db.add_balance(user_id, words_reward)
        
        # Обновить титул, если есть
        if title:
            user = await self.db.get_user(user_id)
            current_title = user.get('custom_title', '')
            if not current_title or level >= 7:  # Высокие уровни перезаписывают
                await self.db.update_user(user_id, custom_title=title)
        
        # Получить общее количество достижений
        achievements = await self.db.get_achievements(user_id, chat_id)
        
        return {
            'success': True,
            'achievement_id': achievement_id,
            'level': level,
            'words_reward': words_reward,
            'title': title,
            'total_achievements': len(achievements)
        }
    
    async def get_user_achievements(self, user_id: int, chat_id: int) -> List[Dict]:
        """Получить достижения пользователя"""
        return await self.db.get_achievements(user_id, chat_id)
    
    async def get_achievement_stats(self, chat_id: int) -> Dict:
        """Получить статистику достижений в чате"""
        # В реальной реализации здесь будет запрос к БД
        return {
            'total_achievements': 0,
            'by_level': {},
            'top_users': []
        }
    
    async def create_auto_achievement(self, chat_id: int, name: str, condition: str, level: int) -> Dict:
        """Создать автоматическое достижение"""
        auto_achievement_id = await self.db.create_auto_achievement(chat_id, name, condition, level)
        return {
            'success': True,
            'auto_achievement_id': auto_achievement_id,
            'name': name,
            'condition': condition,
            'level': level
        }
    
    async def get_auto_achievements(self, chat_id: int) -> List[Dict]:
        """Получить список автоматических достижений"""
        return await self.db.get_auto_achievements(chat_id)
    
    async def check_auto_achievements(self, user_id: int, chat_id: int) -> List[Dict]:
        """Проверить условия автоматических достижений"""
        auto_achievements = await self.db.get_auto_achievements(chat_id)
        user = await self.db.get_user(user_id)
        if not user:
            return []
        
        awarded = []
        
        for auto_ach in auto_achievements:
            condition = auto_ach.get('condition', '')
            level = auto_ach.get('achievement_level', 1)
            
            # Простая проверка условий (можно расширить)
            if '100_сообщений' in condition:
                if user.get('messages_count', 0) >= 100:
                    result = await self.award_achievement(
                        user_id, chat_id, level, f"Автоматическое: {auto_ach.get('name', '')}", None
                    )
                    if 'success' in result:
                        awarded.append(result)
            
            elif '1000_сообщений' in condition:
                if user.get('messages_count', 0) >= 1000:
                    result = await self.award_achievement(
                        user_id, chat_id, level, f"Автоматическое: {auto_ach.get('name', '')}", None
                    )
                    if 'success' in result:
                        awarded.append(result)
            
            elif 'уровень_50' in condition:
                if user.get('level', 1) >= 50:
                    result = await self.award_achievement(
                        user_id, chat_id, level, f"Автоматическое: {auto_ach.get('name', '')}", None
                    )
                    if 'success' in result:
                        awarded.append(result)
        
        return awarded


