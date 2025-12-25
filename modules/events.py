"""
Модуль событий и календаря
"""
from typing import Dict, Optional, List
from datetime import datetime, timedelta
from database.db import Database


class EventsModule:
    def __init__(self, db: Database):
        self.db = db
    
    async def create_event(self, chat_id: int, creator_id: int, title: str,
                          event_date: str, description: str = None,
                          prize: str = None) -> Dict:
        """Создать событие"""
        try:
            event_datetime = datetime.fromisoformat(event_date.replace(' ', 'T'))
        except:
            return {'error': 'Неверный формат даты. Используйте: YYYY-MM-DD HH:MM'}
        
        if event_datetime < datetime.now():
            return {'error': 'Дата события не может быть в прошлом'}
        
        # В реальной реализации - сохранение в БД
        # Пока упрощенная версия
        event_id = 1  # Заглушка
        
        return {
            'success': True,
            'event_id': event_id,
            'title': title,
            'event_date': event_datetime.isoformat(),
            'description': description,
            'prize': prize
        }
    
    async def get_upcoming_events(self, chat_id: int, limit: int = 10) -> List[Dict]:
        """Получить ближайшие события"""
        # В реальной реализации - запрос к БД
        return []
    
    async def subscribe_to_event(self, chat_id: int, event_id: int, user_id: int) -> Dict:
        """Подписаться на событие"""
        return {
            'success': True,
            'event_id': event_id,
            'user_id': user_id
        }


