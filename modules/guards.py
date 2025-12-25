"""
Модуль "Стражи" - автомодерация
"""
from typing import Dict, Optional, List
from datetime import datetime
from database.db import Database
from utils.helpers import count_caps_percentage, is_url, extract_domain


class GuardsModule:
    def __init__(self, db: Database):
        self.db = db
    
    async def create_guard(self, chat_id: int, name: str, guard_type: str,
                          condition: str, action: str, exceptions: str = None,
                          severity: int = 1, created_by: int = None) -> Dict:
        """Создать стражу"""
        # Проверить валидность типа
        valid_types = ['caps', 'links', 'flood', 'keywords', 'spam', 'media']
        if guard_type.lower() not in valid_types:
            return {'error': f'Неверный тип стражи. Доступные: {", ".join(valid_types)}'}
        
        # Проверить уровень серьезности
        if severity < 1 or severity > 3:
            return {'error': 'Уровень серьезности должен быть от 1 до 3'}
        
        guard_id = await self.db.add_guard(
            chat_id, name, guard_type.lower(), condition, action, exceptions, severity
        )
        
        return {
            'success': True,
            'guard_id': guard_id,
            'name': name,
            'type': guard_type.lower(),
            'severity': severity
        }
    
    async def check_guards(self, chat_id: int, user_id: int, message_text: str,
                          has_media: bool = False) -> Dict:
        """Проверить сообщение на триггеры стражей"""
        guards = await self.db.get_guards(chat_id, enabled_only=True)
        
        # Получить пользователя для проверки исключений
        user = await self.db.get_user(user_id)
        user_role = user.get('role', 'Member') if user else 'Member'
        
        for guard in guards:
            guard_type = guard['type']
            condition = guard.get('condition', '')
            exceptions = guard.get('exceptions', '')
            severity = guard.get('severity', 1)
            
            # Проверить исключения
            if exceptions:
                if user_role in exceptions.split(','):
                    continue
            
            # Проверить условие по типу
            triggered = False
            
            if guard_type == 'caps':
                caps_pct = count_caps_percentage(message_text)
                if 'процент_капс>' in condition:
                    threshold = float(condition.split('процент_капс>')[1].strip())
                    if caps_pct > threshold:
                        triggered = True
            
            elif guard_type == 'links':
                if is_url(message_text):
                    # Проверить белый список
                    if 'белый_список' in condition:
                        allowed_domains = condition.split('белый_список')[1].strip().split(',')
                        domain = extract_domain(message_text)
                        if domain not in [d.strip() for d in allowed_domains]:
                            triggered = True
                    else:
                        triggered = True
            
            elif guard_type == 'flood':
                # Простая проверка флуда (в реальной реализации - более сложная)
                if 'сообщений>' in condition and 'за_' in condition:
                    parts = condition.split('сообщений>')[1].split('за_')
                    if len(parts) == 2:
                        # Здесь нужна проверка истории сообщений
                        # Упрощенная версия
                        pass
            
            elif guard_type == 'keywords':
                keywords = condition.split(',')
                message_lower = message_text.lower()
                for keyword in keywords:
                    if keyword.strip() in message_lower:
                        triggered = True
                        break
            
            elif guard_type == 'spam':
                # Проверка на спам (упрощенная)
                if len(message_text) < 10 and has_media:
                    triggered = True
            
            elif guard_type == 'media':
                if has_media and 'медиа_без_описания' in condition:
                    if len(message_text) < 20:
                        triggered = True
            
            if triggered:
                # Выполнить действие
                action = guard.get('action', '')
                return {
                    'triggered': True,
                    'guard_id': guard['guard_id'],
                    'guard_name': guard['name'],
                    'severity': severity,
                    'action': action
                }
        
        return {'triggered': False}
    
    async def get_guards(self, chat_id: int) -> List[Dict]:
        """Получить список стражей"""
        return await self.db.get_guards(chat_id, enabled_only=False)
    
    async def toggle_guard(self, chat_id: int, guard_id: int, enabled: bool) -> Dict:
        """Включить/выключить стражу"""
        await self.db.toggle_guard_enabled(guard_id, enabled)
        return {
            'success': True,
            'guard_id': guard_id,
            'enabled': enabled
        }

