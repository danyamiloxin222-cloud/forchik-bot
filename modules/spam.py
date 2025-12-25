"""
Модуль антиспам и SCAM базы
"""
from typing import Dict, Optional, List
from datetime import datetime
from database.db import Database


class SpamModule:
    def __init__(self, db: Database):
        self.db = db
    
    async def report_spam(self, user_id: int, chat_id: int, reason: str,
                         reporter_id: int, is_global: bool = False) -> Dict:
        """Сообщить о спаме"""
        spam_id = await self.db.add_spam_report(user_id, chat_id, reason, is_global)
        
        # Проверить, нужно ли сделать глобальным
        spam_info = await self.db.get_spam_info(user_id)
        if spam_info and spam_info.get('report_count', 0) >= 3:
            # Если 3+ репорта из разных чатов, сделать глобальным
            async with self.db.conn.cursor() as cursor:
                await cursor.execute("""
                    UPDATE spam_database 
                    SET is_global = 1 
                    WHERE user_id = ? AND report_count >= 3
                """, (user_id,))
                await self.db.conn.commit()
        
        return {
            'success': True,
            'spam_id': spam_id,
            'user_id': user_id,
            'report_count': spam_info.get('report_count', 1) if spam_info else 1,
            'is_global': is_global
        }
    
    async def check_user(self, user_id: int) -> Dict:
        """Проверить пользователя в базе антиспам"""
        spam_info = await self.db.get_spam_info(user_id)
        
        if not spam_info:
            return {
                'success': True,
                'user_id': user_id,
                'is_spam': False,
                'report_count': 0
            }
        
        return {
            'success': True,
            'user_id': user_id,
            'is_spam': spam_info.get('report_count', 0) > 0,
            'report_count': spam_info.get('report_count', 0),
            'is_global': spam_info.get('is_global', 0) == 1,
            'reason': spam_info.get('reason', ''),
            'created_at': spam_info.get('created_at')
        }
    
    async def make_global(self, user_id: int, moderator_id: int) -> Dict:
        """Сделать пользователя глобально помеченным как спам"""
        async with self.db.conn.cursor() as cursor:
            await cursor.execute("""
                UPDATE spam_database 
                SET is_global = 1 
                WHERE user_id = ?
            """, (user_id,))
            await self.db.conn.commit()
        
        return {
            'success': True,
            'user_id': user_id,
            'is_global': True
        }


