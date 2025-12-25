"""
Модуль реакций-донатов
"""
from typing import Dict, Optional, List
from datetime import datetime, timedelta
from database.db import Database


class ReactionsModule:
    def __init__(self, db: Database):
        self.db = db
    
    async def set_reaction_donation(self, chat_id: int, reaction: str, amount: int, 
                                    moderator_id: int) -> Dict:
        """Настроить реакцию для доната"""
        # Проверить права
        user = await self.db.get_user(moderator_id)
        user_role = user.get('role', 'Member') if user else 'Member'
        if user_role not in ['Admin', 'Moderator', 'Owner', 'Creator']:
            return {'error': 'Недостаточно прав'}
        
        # Сохранить настройку
        async with self.db.conn.cursor() as cursor:
            await cursor.execute("""
                INSERT OR REPLACE INTO reaction_donations (chat_id, reaction, amount, daily_limit, enabled)
                VALUES (?, ?, ?, 20, 1)
            """, (chat_id, reaction, amount))
            await self.db.conn.commit()
        
        return {
            'success': True,
            'reaction': reaction,
            'amount': amount,
            'message': f'Реакция {reaction} настроена на {amount} Слов'
        }
    
    async def process_reaction(self, chat_id: int, message_author_id: int, 
                              reaction: str, reactor_id: int) -> Dict:
        """Обработать реакцию (донат)"""
        # Получить настройки реакции
        async with self.db.conn.cursor() as cursor:
            await cursor.execute("""
                SELECT * FROM reaction_donations 
                WHERE chat_id = ? AND reaction = ? AND enabled = 1
            """, (chat_id, reaction))
            row = await cursor.fetchone()
            if not row:
                return {'error': 'Реакция не настроена для доната'}
            
            reaction_config = dict(row)
        
        amount = reaction_config.get('amount', 0)
        if amount <= 0:
            return {'error': 'Сумма доната не настроена'}
        
        # Проверить лимит в день
        daily_limit = reaction_config.get('daily_limit', 20)
        today = datetime.now().date().isoformat()
        
        async with self.db.conn.cursor() as cursor:
            await cursor.execute("""
                SELECT COUNT(*) as count FROM reaction_donations_log
                WHERE chat_id = ? AND reactor_id = ? AND date = ?
            """, (chat_id, reactor_id, today))
            row = await cursor.fetchone()
            count = dict(row).get('count', 0)
            
            if count >= daily_limit:
                return {'error': f'Достигнут дневной лимит реакций ({daily_limit})'}
        
        # Начислить донат
        await self.db.add_balance(message_author_id, amount)
        
        # Записать в лог
        async with self.db.conn.cursor() as cursor:
            await cursor.execute("""
                INSERT INTO reaction_donations_log 
                (chat_id, message_author_id, reactor_id, reaction, amount, date)
                VALUES (?, ?, ?, ?, ?, ?)
            """, (chat_id, message_author_id, reactor_id, reaction, amount, today))
            await self.db.conn.commit()
        
        return {
            'success': True,
            'amount': amount,
            'message_author_id': message_author_id,
            'reactor_id': reactor_id
        }
    
    async def get_reaction_settings(self, chat_id: int) -> List[Dict]:
        """Получить настройки реакций"""
        async with self.db.conn.cursor() as cursor:
            await cursor.execute("""
                SELECT * FROM reaction_donations 
                WHERE chat_id = ? AND enabled = 1
            """, (chat_id,))
            rows = await cursor.fetchall()
            return [dict(row) for row in rows]
    
    async def toggle_reactions(self, chat_id: int, enabled: bool, moderator_id: int) -> Dict:
        """Включить/выключить реакции-донаты"""
        user = await self.db.get_user(moderator_id)
        user_role = user.get('role', 'Member') if user else 'Member'
        if user_role not in ['Admin', 'Moderator', 'Owner', 'Creator']:
            return {'error': 'Недостаточно прав'}
        
        async with self.db.conn.cursor() as cursor:
            await cursor.execute("""
                UPDATE reaction_donations 
                SET enabled = ? 
                WHERE chat_id = ?
            """, (1 if enabled else 0, chat_id))
            await self.db.conn.commit()
        
        return {
            'success': True,
            'enabled': enabled,
            'message': f'Реакции-донаты {"включены" if enabled else "выключены"}'
        }


