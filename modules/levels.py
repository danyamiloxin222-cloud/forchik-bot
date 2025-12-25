"""
Модуль системы уровней пользователей
"""
from typing import Dict, Optional
from datetime import datetime
from database.db import Database


class LevelsModule:
    def __init__(self, db: Database):
        self.db = db
    
    async def add_experience(self, user_id: int, amount: int, source: str = "message") -> Dict:
        """Добавить опыт пользователю"""
        user = await self.db.get_user(user_id)
        if not user:
            return {'error': 'Пользователь не найден'}
        
        current_exp = user.get('experience', 0)
        current_level = user.get('level', 1)
        
        new_exp = current_exp + amount
        new_level = self._calculate_level(new_exp)
        
        # Проверить повышение уровня
        level_up = new_level > current_level
        
        await self.db.update_user(user_id, experience=new_exp, level=new_level)
        
        return {
            'success': True,
            'new_experience': new_exp,
            'new_level': new_level,
            'level_up': level_up,
            'levels_gained': new_level - current_level if level_up else 0
        }
    
    def _calculate_level(self, experience: int) -> int:
        """Рассчитать уровень по опыту"""
        # Формула: level = sqrt(experience / 100) + 1
        # Округление вниз
        import math
        level = int(math.sqrt(experience / 100)) + 1
        return min(level, 100)  # Максимум 100 уровень
    
    async def get_level_info(self, user_id: int) -> Dict:
        """Получить информацию об уровне"""
        user = await self.db.get_user(user_id)
        if not user:
            return {'error': 'Пользователь не найден'}
        
        current_exp = user.get('experience', 0)
        current_level = user.get('level', 1)
        
        # Опыт до следующего уровня
        next_level_exp = self._experience_for_level(current_level + 1)
        exp_needed = next_level_exp - current_exp
        
        return {
            'level': current_level,
            'experience': current_exp,
            'exp_needed': exp_needed,
            'exp_for_next': next_level_exp,
            'progress': (current_exp / next_level_exp * 100) if next_level_exp > 0 else 0
        }
    
    def _experience_for_level(self, level: int) -> int:
        """Опыт необходимый для уровня"""
        # Обратная формула: exp = (level - 1)^2 * 100
        return int((level - 1) ** 2 * 100)
    
    async def calculate_earn_multiplier(self, user_id: int) -> float:
        """Рассчитать множитель заработка по уровню"""
        user = await self.db.get_user(user_id)
        if not user:
            return 1.0
        
        level = user.get('level', 1)
        
        # Базовый множитель: +1% за каждые 10 уровней
        multiplier = 1.0 + (level // 10) * 0.01
        
        # Максимум 2.0x (на уровне 100)
        return min(multiplier, 2.0)


