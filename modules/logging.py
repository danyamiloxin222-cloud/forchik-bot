"""
Модуль логирования
"""
from typing import Dict, Optional, List
from datetime import datetime
from database.db import Database


class LoggingModule:
    def __init__(self, db: Database):
        self.db = db
    
    async def add_log(self, chat_id: int, log_type: str, user_id: int, 
                     action: str, details: str = None) -> Dict:
        """Добавить запись в лог"""
        log_id = await self.db.add_log(chat_id, log_type, user_id, action, details)
        return {
            'success': True,
            'log_id': log_id
        }
    
    async def get_logs(self, chat_id: int, log_type: str = None, 
                       limit: int = 100) -> List[Dict]:
        """Получить логи"""
        async with self.db.conn.cursor() as cursor:
            if log_type:
                await cursor.execute("""
                    SELECT * FROM logs 
                    WHERE chat_id = ? AND log_type = ?
                    ORDER BY created_at DESC 
                    LIMIT ?
                """, (chat_id, log_type, limit))
            else:
                await cursor.execute("""
                    SELECT * FROM logs 
                    WHERE chat_id = ?
                    ORDER BY created_at DESC 
                    LIMIT ?
                """, (chat_id, limit))
            
            rows = await cursor.fetchall()
            return [dict(row) for row in rows]
    
    async def set_log_channel(self, chat_id: int, channel_id: int, moderator_id: int) -> Dict:
        """Установить канал для логирования"""
        user = await self.db.get_user(moderator_id)
        user_role = user.get('role', 'Member') if user else 'Member'
        if user_role not in ['Admin', 'Owner', 'Creator']:
            return {'error': 'Недостаточно прав'}
        
        # Сохранить в настройках чата
        async with self.db.conn.cursor() as cursor:
            await cursor.execute("""
                UPDATE chats 
                SET settings = json_set(COALESCE(settings, '{}'), '$.log_channel_id', ?)
                WHERE chat_id = ?
            """, (channel_id, chat_id))
            await self.db.conn.commit()
        
        return {
            'success': True,
            'channel_id': channel_id,
            'message': f'Канал логирования установлен: {channel_id}'
        }
    
    async def enable_log_types(self, chat_id: int, log_types: List[str], 
                              moderator_id: int) -> Dict:
        """Включить типы логирования"""
        user = await self.db.get_user(moderator_id)
        user_role = user.get('role', 'Member') if user else 'Member'
        if user_role not in ['Admin', 'Owner', 'Creator']:
            return {'error': 'Недостаточно прав'}
        
        # Сохранить в настройках
        async with self.db.conn.cursor() as cursor:
            await cursor.execute("""
                UPDATE chats 
                SET settings = json_set(COALESCE(settings, '{}'), '$.enabled_log_types', ?)
                WHERE chat_id = ?
            """, (','.join(log_types), chat_id))
            await self.db.conn.commit()
        
        return {
            'success': True,
            'log_types': log_types,
            'message': f'Включены типы логирования: {", ".join(log_types)}'
        }


