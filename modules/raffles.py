"""
Модуль розыгрышей
"""
from typing import Dict, Optional, List
from datetime import datetime, timedelta
import random
from database.db import Database


class RafflesModule:
    def __init__(self, db: Database):
        self.db = db
    
    async def create_raffle(self, chat_id: int, creator_id: int, prize: str,
                           duration_minutes: int = 60, min_activity: int = 10) -> Dict:
        """Создать розыгрыш"""
        if duration_minutes <= 0:
            return {'error': 'Длительность должна быть положительной'}
        
        expires_at = datetime.now() + timedelta(minutes=duration_minutes)
        
        # Проверить баланс создателя (для приза в словах)
        creator = await self.db.get_user(creator_id)
        prize_amount = 0
        
        if prize.isdigit():
            prize_amount = int(prize)
            if creator and creator.get('balance', 0) < prize_amount:
                return {'error': f'Недостаточно средств для приза. Требуется: {prize_amount} Слов'}
            # Заблокировать средства
            await self.db.subtract_balance(creator_id, prize_amount)
        
        raffle_id = 1  # Заглушка - в реальности сохранить в БД
        
        return {
            'success': True,
            'raffle_id': raffle_id,
            'prize': prize,
            'prize_amount': prize_amount,
            'expires_at': expires_at.isoformat(),
            'min_activity': min_activity
        }
    
    async def join_raffle(self, chat_id: int, raffle_id: int, user_id: int) -> Dict:
        """Присоединиться к розыгрышу"""
        # Проверить минимальную активность
        user = await self.db.get_user(user_id)
        messages_count = user.get('messages_count', 0) if user else 0
        
        # В реальной реализации - проверка активности за период
        # Пока упрощенная версия
        
        return {
            'success': True,
            'raffle_id': raffle_id,
            'user_id': user_id
        }
    
    async def conduct_raffle(self, chat_id: int, raffle_id: int, 
                            conductor_id: int) -> Dict:
        """Провести розыгрыш"""
        # Проверить права
        conductor = await self.db.get_user(conductor_id)
        conductor_role = conductor.get('role', 'Member') if conductor else 'Member'
        
        # Только модераторы могут проводить
        from utils.helpers import check_permission
        if not check_permission(conductor_role, 'Moderator'):
            return {'error': 'Недостаточно прав для проведения розыгрыша'}
        
        # В реальной реализации - выбор победителя из участников
        # Пока упрощенная версия
        winner_id = None  # Заглушка
        
        return {
            'success': True,
            'raffle_id': raffle_id,
            'winner_id': winner_id
        }


