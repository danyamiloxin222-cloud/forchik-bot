"""
Модуль утилит (закладки, заметки, таймеры)
"""
from typing import Dict, Optional, List
from datetime import datetime, timedelta
from database.db import Database


class UtilsModule:
    def __init__(self, db: Database):
        self.db = db
    
    async def add_bookmark(self, user_id: int, chat_id: int, 
                          message_id: int, title: str = None) -> Dict:
        """Добавить закладку"""
        # Проверить лимит закладок (максимум 50)
        bookmarks = await self.db.get_bookmarks(user_id, chat_id)
        if len(bookmarks) >= 50:
            return {'error': 'Достигнут лимит закладок (50)'}
        
        # Добавить закладку в БД
        bookmark_id = await self.db.add_bookmark(
            user_id, chat_id, message_id, 
            title or f"Закладка {message_id}"
        )
        
        return {
            'success': True,
            'bookmark_id': bookmark_id,
            'title': title or f"Закладка {message_id}"
        }
    
    async def get_bookmarks(self, user_id: int, chat_id: int) -> List[Dict]:
        """Получить закладки пользователя"""
        return await self.db.get_bookmarks(user_id, chat_id)
    
    async def add_note(self, user_id: int, chat_id: int, content: str,
                      is_public: bool = False, target_user_id: int = None) -> Dict:
        """Добавить заметку"""
        # Проверить лимит заметок (максимум 100)
        notes = await self.db.get_notes(user_id, chat_id)
        if len(notes) >= 100:
            return {'error': 'Достигнут лимит заметок (100)'}
        
        note_id = await self.db.add_note(
            user_id, chat_id, content, is_public, target_user_id
        )
        
        return {
            'success': True,
            'note_id': note_id,
            'content': content
        }
    
    async def create_timer(self, creator_id: int, chat_id: int,
                          duration_minutes: int, message: str) -> Dict:
        """Создать таймер"""
        if duration_minutes <= 0:
            return {'error': 'Длительность должна быть положительной'}
        
        if duration_minutes > 1440:  # Максимум 24 часа
            return {'error': 'Максимальная длительность: 24 часа (1440 минут)'}
        
        timer_id = await self.db.create_timer(
            chat_id, creator_id, duration_minutes, message
        )
        
        expires_at = (datetime.now() + timedelta(minutes=duration_minutes)).isoformat()
        
        return {
            'success': True,
            'timer_id': timer_id,
            'expires_at': expires_at,
            'message': message
        }
    
    async def search_bookmarks(self, user_id: int, chat_id: int, query: str) -> List[Dict]:
        """Поиск закладок"""
        bookmarks = await self.db.get_bookmarks(user_id, chat_id)
        query_lower = query.lower()
        results = [
            b for b in bookmarks
            if query_lower in (b.get('title', '') or '').lower()
            or query_lower in (b.get('category', '') or '').lower()
        ]
        return results
    
    async def add_bookmark_to_category(self, bookmark_id: int, category: str, 
                                      user_id: int, chat_id: int) -> Dict:
        """Добавить закладку в категорию"""
        bookmarks = await self.db.get_bookmarks(user_id, chat_id)
        bookmark = next((b for b in bookmarks if b.get('bookmark_id') == bookmark_id), None)
        if not bookmark:
            return {'error': 'Закладка не найдена'}
        
        # Обновить категорию в БД
        async with self.db.conn.cursor() as cursor:
            await cursor.execute("""
                UPDATE bookmarks 
                SET category = ? 
                WHERE bookmark_id = ? AND user_id = ? AND chat_id = ?
            """, (category, bookmark_id, user_id, chat_id))
            await self.db.conn.commit()
        
        return {
            'success': True,
            'bookmark_id': bookmark_id,
            'category': category
        }
    
    async def get_bookmark_categories(self, user_id: int, chat_id: int) -> List[str]:
        """Получить список категорий закладок"""
        bookmarks = await self.db.get_bookmarks(user_id, chat_id)
        categories = set(b.get('category') for b in bookmarks if b.get('category'))
        return list(categories)
    
    async def create_note_reminder(self, note_id: int, reminder_time: str, 
                                   user_id: int, chat_id: int) -> Dict:
        """Создать напоминание для заметки"""
        notes = await self.db.get_notes(user_id, chat_id)
        note = next((n for n in notes if n.get('note_id') == note_id), None)
        if not note:
            return {'error': 'Заметка не найдена'}
        
        # В реальной реализации здесь будет сохранение напоминания
        # Для упрощения возвращаем успех
        return {
            'success': True,
            'note_id': note_id,
            'reminder_time': reminder_time
        }
    
    async def get_timers(self, chat_id: int, user_id: int = None) -> List[Dict]:
        """Получить таймеры"""
        async with self.db.conn.cursor() as cursor:
            if user_id:
                await cursor.execute("""
                    SELECT * FROM timers 
                    WHERE chat_id = ? AND created_by = ? AND status = 'active'
                    ORDER BY expires_at ASC
                """, (chat_id, user_id))
            else:
                await cursor.execute("""
                    SELECT * FROM timers 
                    WHERE chat_id = ? AND status = 'active'
                    ORDER BY expires_at ASC
                """, (chat_id,))
            rows = await cursor.fetchall()
            return [dict(row) for row in rows]


