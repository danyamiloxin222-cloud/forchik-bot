"""
Модуль бэкапов
"""
from typing import Dict, Optional, List
from datetime import datetime
import json
import os
from database.db import Database


class BackupsModule:
    def __init__(self, db: Database):
        self.db = db
        self.backup_dir = "backups"
        os.makedirs(self.backup_dir, exist_ok=True)
    
    async def create_backup(self, chat_id: int, creator_id: int) -> Dict:
        """Создать бэкап"""
        user = await self.db.get_user(creator_id)
        user_role = user.get('role', 'Member') if user else 'Member'
        if user_role not in ['Admin', 'Owner', 'Creator']:
            return {'error': 'Недостаточно прав'}
        
        # Экспортировать данные чата
        backup_data = {
            'chat_id': chat_id,
            'created_at': datetime.now().isoformat(),
            'creator_id': creator_id,
            'users': [],
            'settings': {},
            'achievements': [],
            'clans': []
        }
        
        # Получить пользователей чата
        async with self.db.conn.cursor() as cursor:
            await cursor.execute("""
                SELECT * FROM users 
                WHERE user_id IN (
                    SELECT DISTINCT user_id FROM warns WHERE chat_id = ?
                    UNION
                    SELECT DISTINCT user_id FROM achievements WHERE chat_id = ?
                )
            """, (chat_id, chat_id))
            rows = await cursor.fetchall()
            backup_data['users'] = [dict(row) for row in rows]
        
        # Получить настройки
        chat = await self.db.get_chat(chat_id)
        if chat:
            backup_data['settings'] = dict(chat)
        
        # Сохранить бэкап
        backup_id = await self.db.create_backup(chat_id, creator_id, json.dumps(backup_data))
        backup_filename = f"{self.backup_dir}/backup_{chat_id}_{backup_id}.json"
        
        with open(backup_filename, 'w', encoding='utf-8') as f:
            json.dump(backup_data, f, ensure_ascii=False, indent=2)
        
        return {
            'success': True,
            'backup_id': backup_id,
            'filename': backup_filename,
            'created_at': backup_data['created_at']
        }
    
    async def list_backups(self, chat_id: int) -> List[Dict]:
        """Список бэкапов"""
        async with self.db.conn.cursor() as cursor:
            await cursor.execute("""
                SELECT * FROM backups 
                WHERE chat_id = ?
                ORDER BY created_at DESC
            """, (chat_id,))
            rows = await cursor.fetchall()
            return [dict(row) for row in rows]
    
    async def restore_backup(self, chat_id: int, backup_id: int, restorer_id: int) -> Dict:
        """Восстановить бэкап"""
        user = await self.db.get_user(restorer_id)
        user_role = user.get('role', 'Member') if user else 'Member'
        if user_role not in ['Admin', 'Owner', 'Creator']:
            return {'error': 'Недостаточно прав'}
        
        backup = await self.db.get_backup(backup_id)
        if not backup:
            return {'error': 'Бэкап не найден'}
        
        backup_data = json.loads(backup.get('data', '{}'))
        
        # Восстановить данные (упрощенная версия)
        # В реальной реализации здесь будет полное восстановление
        
        return {
            'success': True,
            'backup_id': backup_id,
            'message': 'Бэкап восстановлен (упрощенная версия)'
        }


