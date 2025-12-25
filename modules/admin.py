"""
Модуль администрирования (назначение ролей, настройки)
"""
from typing import Dict, Optional, List
from datetime import datetime
from database.db import Database
from utils.helpers import is_valid_role, check_permission


class AdminModule:
    def __init__(self, db: Database):
        self.db = db
    
    async def set_user_role(self, user_id: int, chat_id: int, 
                           new_role: str, set_by: int) -> Dict:
        """Назначить роль пользователю"""
        # Проверить права того, кто назначает
        setter = await self.db.get_user(set_by)
        if not setter:
            return {'error': 'Пользователь не найден'}
        
        setter_role = setter.get('role', 'Member')
        
        # Только Owner, Creator или Admin могут назначать роли
        if not check_permission(setter_role, 'Admin'):
            return {'error': 'Недостаточно прав для назначения ролей'}
        
        # Проверить валидность роли
        if not is_valid_role(new_role):
            return {'error': f'Неверная роль: {new_role}'}
        
        # Нельзя понизить роль Owner или Creator
        target_user = await self.db.get_user(user_id)
        if target_user:
            current_role = target_user.get('role', 'Member')
            if current_role in ['Owner', 'Creator'] and not check_permission(setter_role, 'Owner'):
                return {'error': 'Нельзя изменить роль Owner или Creator'}
        
        # Назначить роль
        await self.db.update_user(user_id, role=new_role)
        
        return {
            'success': True,
            'user_id': user_id,
            'old_role': target_user.get('role', 'Member') if target_user else 'Member',
            'new_role': new_role
        }
    
    async def get_chat_settings(self, chat_id: int) -> Dict:
        """Получить настройки чата"""
        chat = await self.db.get_chat(chat_id)
        if not chat:
            return {'error': 'Чат не найден'}
        
        settings = chat.get('settings')
        if settings:
            try:
                import json
                settings_dict = json.loads(settings)
            except:
                settings_dict = {}
        else:
            settings_dict = {}
        
        return {
            'success': True,
            'chat_id': chat_id,
            'economy_enabled': chat.get('economy_enabled', 1),
            'moderation_enabled': chat.get('moderation_enabled', 1),
            'clans_enabled': chat.get('clans_enabled', 1),
            'games_enabled': chat.get('games_enabled', 1),
            'welcome_message': chat.get('welcome_message'),
            'goodbye_message': chat.get('goodbye_message'),
            'settings': settings_dict
        }
    
    async def update_chat_setting(self, chat_id: int, setting_key: str, 
                                  setting_value: any, set_by: int) -> Dict:
        """Обновить настройку чата"""
        # Проверить права
        setter = await self.db.get_user(set_by)
        if not setter:
            return {'error': 'Пользователь не найден'}
        
        setter_role = setter.get('role', 'Member')
        if not check_permission(setter_role, 'Moderator'):
            return {'error': 'Недостаточно прав'}
        
        chat = await self.db.get_chat(chat_id)
        if not chat:
            return {'error': 'Чат не найден'}
        
        # Обновить настройку
        if setting_key in ['economy_enabled', 'moderation_enabled', 
                          'clans_enabled', 'games_enabled']:
            await self.db.update_chat(chat_id, **{setting_key: 1 if setting_value else 0})
        elif setting_key in ['welcome_message', 'goodbye_message']:
            await self.db.update_chat(chat_id, **{setting_key: str(setting_value)})
        else:
            # Обновить в JSON settings
            import json
            settings = chat.get('settings', '{}')
            try:
                settings_dict = json.loads(settings) if settings else {}
            except:
                settings_dict = {}
            
            settings_dict[setting_key] = setting_value
            await self.db.update_chat(chat_id, settings=json.dumps(settings_dict))
        
        return {
            'success': True,
            'chat_id': chat_id,
            'setting_key': setting_key,
            'setting_value': setting_value
        }
    
    async def get_chat_statistics(self, chat_id: int) -> Dict:
        """Получить статистику чата"""
        try:
            async with self.db.conn.cursor() as cursor:
                # Количество уникальных пользователей в чате
                # Используем основные таблицы, которые точно существуют
                await cursor.execute("""
                    SELECT COUNT(DISTINCT user_id) as count 
                    FROM (
                        SELECT user_id FROM warns WHERE chat_id = ?
                        UNION
                        SELECT user_id FROM achievements WHERE chat_id = ?
                        UNION
                        SELECT user_id FROM message_log WHERE chat_id = ?
                    )
                """, (chat_id, chat_id, chat_id))
                row = await cursor.fetchone()
                users_count = dict(row).get('count', 0) if row else 0
                
                # Общее количество сообщений в чате (из message_log)
                await cursor.execute("""
                    SELECT COUNT(*) as total 
                    FROM message_log 
                    WHERE chat_id = ?
                """, (chat_id,))
                row = await cursor.fetchone()
                messages_count = dict(row).get('total', 0) if row else 0
                
                # Если message_log пуст, используем альтернативный метод
                # Суммируем messages_count для всех пользователей, которые есть в чате
                if messages_count == 0:
                    await cursor.execute("""
                        SELECT COALESCE(SUM(u.messages_count), 0) as total 
                        FROM users u
                        WHERE u.user_id IN (
                            SELECT DISTINCT user_id FROM warns WHERE chat_id = ?
                            UNION
                            SELECT DISTINCT user_id FROM achievements WHERE chat_id = ?
                        )
                    """, (chat_id, chat_id))
                    row = await cursor.fetchone()
                    messages_count = dict(row).get('total', 0) if row else 0
                
                # Общее количество Слов (баланс всех пользователей чата)
                await cursor.execute("""
                    SELECT COALESCE(SUM(u.balance), 0) as total 
                    FROM users u
                    WHERE u.user_id IN (
                        SELECT DISTINCT user_id FROM warns WHERE chat_id = ?
                        UNION
                        SELECT DISTINCT user_id FROM achievements WHERE chat_id = ?
                        UNION
                        SELECT DISTINCT user_id FROM message_log WHERE chat_id = ?
                    )
                """, (chat_id, chat_id, chat_id))
                row = await cursor.fetchone()
                total_words = dict(row).get('total', 0) if row else 0
                
                # Количество варнов
                await cursor.execute("""
                    SELECT COUNT(*) as count FROM warns WHERE chat_id = ?
                """, (chat_id,))
                row = await cursor.fetchone()
                warns_count = dict(row).get('count', 0) if row else 0
                
                # Количество достижений
                await cursor.execute("""
                    SELECT COUNT(*) as count FROM achievements WHERE chat_id = ?
                """, (chat_id,))
                row = await cursor.fetchone()
                achievements_count = dict(row).get('count', 0) if row else 0
                
                return {
                    'success': True,
                    'chat_id': chat_id,
                    'users_count': users_count,
                    'messages_count': messages_count or 0,
                    'total_words': total_words or 0,
                    'warns_count': warns_count,
                    'achievements_count': achievements_count
                }
        except Exception as e:
            return {'error': f'Ошибка при получении статистики: {str(e)}'}

    async def create_role(self, chat_id: int, role_name: str, permissions: str, set_by: int) -> Dict:
        """Создать роль с правами"""
        # Проверить права
        setter = await self.db.get_user(set_by)
        if not setter:
            return {'error': 'Пользователь не найден'}
        
        setter_role = setter.get('role', 'Member')
        if not check_permission(setter_role, 'Admin'):
            return {'error': 'Недостаточно прав для создания ролей'}
        
        role_id = await self.db.create_role(chat_id, role_name, permissions)
        return {
            'success': True,
            'role_id': role_id,
            'role_name': role_name,
            'permissions': permissions
        }

    async def set_role_permissions(self, chat_id: int, role_name: str, permissions: str, set_by: int) -> Dict:
        """Установить права роли"""
        setter = await self.db.get_user(set_by)
        if not setter:
            return {'error': 'Пользователь не найден'}
        
        setter_role = setter.get('role', 'Member')
        if not check_permission(setter_role, 'Admin'):
            return {'error': 'Недостаточно прав'}
        
        role = await self.db.get_role_permissions(chat_id, role_name)
        if not role:
            # Создать роль, если её нет
            role_id = await self.db.create_role(chat_id, role_name, permissions)
        else:
            # Обновить права
            await self.db.create_role(chat_id, role_name, permissions)
        
        return {
            'success': True,
            'role_name': role_name,
            'permissions': permissions
        }

    async def assign_role_auto(self, chat_id: int, role_name: str, condition: str, set_by: int) -> Dict:
        """Настроить автоматическое назначение роли"""
        setter = await self.db.get_user(set_by)
        if not setter:
            return {'error': 'Пользователь не найден'}
        
        setter_role = setter.get('role', 'Member')
        if not check_permission(setter_role, 'Admin'):
            return {'error': 'Недостаточно прав'}
        
        # Обновить роль с условием
        role = await self.db.get_role_permissions(chat_id, role_name)
        if role:
            permissions = role.get('permissions', '{}')
            import json
            try:
                perms = json.loads(permissions) if permissions else {}
            except:
                perms = {}
            perms['auto_assign_condition'] = condition
            await self.db.create_role(chat_id, role_name, json.dumps(perms))
        
        return {
            'success': True,
            'role_name': role_name,
            'condition': condition
        }

    async def get_all_roles(self, chat_id: int) -> Dict:
        """Получить все роли чата"""
        roles = await self.db.get_all_roles(chat_id)
        return {
            'success': True,
            'roles': roles
        }

