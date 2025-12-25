"""
Модуль управления настройками команд и привилегий
"""
from typing import Dict, Optional, List
import json
from datetime import datetime
from database.db import Database


class SettingsModule:
    def __init__(self, db: Database):
        self.db = db
    
    async def get_command_price(self, command_name: str, chat_id: int = 0) -> Optional[int]:
        """Получить цену команды"""
        setting = await self.get_setting(chat_id, command_name, 'price')
        if setting:
            return setting.get('price', None)
        return None
    
    async def get_command_role_requirement(self, command_name: str, chat_id: int = 0) -> Optional[str]:
        """Получить требуемую роль для команды"""
        setting = await self.get_setting(chat_id, command_name, 'role_requirement')
        if setting:
            return setting.get('role', None)
        return None
    
    async def get_command_level_requirement(self, command_name: str, chat_id: int = 0) -> Optional[int]:
        """Получить требуемый уровень для команды"""
        setting = await self.get_setting(chat_id, command_name, 'level_requirement')
        if setting:
            return setting.get('level', None)
        return None
    
    async def set_command_price(self, command_name: str, price: int, chat_id: int = 0) -> bool:
        """Установить цену команды"""
        return await self.set_setting(
            chat_id, 
            command_name, 
            'price', 
            {'price': price}
        )
    
    async def set_command_role_requirement(self, command_name: str, role: str, chat_id: int = 0) -> bool:
        """Установить требуемую роль"""
        return await self.set_setting(
            chat_id,
            command_name,
            'role_requirement',
            {'role': role}
        )
    
    async def set_command_level_requirement(self, command_name: str, level: int, chat_id: int = 0) -> bool:
        """Установить требуемый уровень"""
        return await self.set_setting(
            chat_id,
            command_name,
            'level_requirement',
            {'level': level}
        )
    
    async def get_setting(self, chat_id: int, command_name: str, setting_type: str) -> Optional[Dict]:
        """Получить настройку (сначала ищет для конкретного чата, потом глобальную)"""
        async with self.db.conn.cursor() as cursor:
            # Сначала ищем настройку для конкретного чата
            await cursor.execute("""
                SELECT value FROM command_settings
                WHERE chat_id = ? AND command_name = ? AND setting_type = ?
                LIMIT 1
            """, (chat_id, command_name, setting_type))
            row = await cursor.fetchone()
            if row:
                return json.loads(row['value'])
            
            # Если не найдено, ищем глобальную настройку (chat_id = 0)
            await cursor.execute("""
                SELECT value FROM command_settings
                WHERE chat_id = 0 AND command_name = ? AND setting_type = ?
                LIMIT 1
            """, (command_name, setting_type))
            row = await cursor.fetchone()
            if row:
                return json.loads(row['value'])
        
        return None
    
    async def set_setting(self, chat_id: int, command_name: str, setting_type: str, value: Dict) -> bool:
        """Установить настройку"""
        value_json = json.dumps(value, ensure_ascii=False)
        now = datetime.now().isoformat()
        try:
            async with self.db.conn.cursor() as cursor:
                await cursor.execute("""
                    INSERT INTO command_settings (chat_id, command_name, setting_type, value, created_at, updated_at)
                    VALUES (?, ?, ?, ?, ?, ?)
                    ON CONFLICT(chat_id, command_name, setting_type) 
                    DO UPDATE SET value = excluded.value, updated_at = excluded.updated_at
                """, (chat_id, command_name, setting_type, value_json, now, now))
                await self.db.conn.commit()
            return True
        except Exception as e:
            print(f"Error setting setting: {e}")
            return False
    
    async def get_all_settings(self, chat_id: int = 0) -> Dict:
        """Получить все настройки для Web App"""
        async with self.db.conn.cursor() as cursor:
            await cursor.execute("""
                SELECT command_name, setting_type, value, chat_id
                FROM command_settings
                WHERE chat_id = ? OR chat_id = 0
                ORDER BY chat_id DESC, command_name, setting_type
            """, (chat_id,))
            rows = await cursor.fetchall()
            
            settings = {}
            seen_commands = set()
            
            for row in rows:
                cmd = row['command_name']
                stype = row['setting_type']
                cmd_chat_id = row['chat_id']
                
                # Приоритет настройкам конкретного чата
                if cmd_chat_id == chat_id or (cmd_chat_id == 0 and cmd not in seen_commands):
                    if cmd not in settings:
                        settings[cmd] = {}
                    settings[cmd][stype] = json.loads(row['value'])
                    if cmd_chat_id == chat_id:
                        seen_commands.add(cmd)
            
            return settings
    
    async def get_vip_benefits(self, chat_id: int = 0) -> Dict:
        """Получить настройки привилегий VIP"""
        setting = await self.get_setting(chat_id, 'vip', 'benefits')
        return setting or {
            'earn_multiplier': 1.2,
            'discount_percent': 10,
            'free_commands': []
        }
    
    async def set_vip_benefits(self, benefits: Dict, chat_id: int = 0) -> bool:
        """Установить привилегии VIP"""
        return await self.set_setting(chat_id, 'vip', 'benefits', benefits)
    
    async def get_level_benefits(self, level: int, chat_id: int = 0) -> Dict:
        """Получить привилегии уровня"""
        setting = await self.get_setting(chat_id, f'level_{level}', 'benefits')
        return setting or {}
    
    async def set_level_benefits(self, level: int, benefits: Dict, chat_id: int = 0) -> bool:
        """Установить привилегии уровня"""
        return await self.set_setting(chat_id, f'level_{level}', 'benefits', benefits)
    
    async def delete_setting(self, chat_id: int, command_name: str, setting_type: str) -> bool:
        """Удалить настройку"""
        try:
            async with self.db.conn.cursor() as cursor:
                await cursor.execute("""
                    DELETE FROM command_settings
                    WHERE chat_id = ? AND command_name = ? AND setting_type = ?
                """, (chat_id, command_name, setting_type))
                await self.db.conn.commit()
            return True
        except Exception as e:
            print(f"Error deleting setting: {e}")
            return False
    
    async def get_command_list(self) -> List[Dict]:
        """Получить список всех команд с их описаниями"""
        commands = [
            {
                'name': 'vip_purchase',
                'display_name': 'Покупка VIP',
                'category': 'VIP',
                'default_price': 25000,
                'description': 'Покупка VIP статуса',
                'default_role': 'Member',
                'default_level': 1
            },
            {
                'name': 'warn_remove',
                'display_name': 'Снятие варна',
                'category': 'Модерация',
                'default_price': 3500,
                'description': 'Снятие одного предупреждения',
                'default_role': 'Member',
                'default_level': 1
            },
            {
                'name': 'ring_purchase',
                'display_name': 'Покупка кольца',
                'category': 'Социальные',
                'default_price': 5000,
                'description': 'Покупка обручального кольца',
                'default_role': 'Member',
                'default_level': 1
            },
            {
                'name': 'business_create',
                'display_name': 'Создание бизнеса',
                'category': 'Бизнес',
                'default_price': 50000,
                'description': 'Создание нового бизнеса',
                'default_role': 'Member',
                'default_level': 1
            },
            {
                'name': 'poll_create',
                'display_name': 'Создание опроса',
                'category': 'Опросы',
                'default_price': 0,
                'description': 'Создание опроса (опциональная плата)',
                'default_role': 'Member',
                'default_level': 1
            },
            {
                'name': 'clan_upgrade',
                'display_name': 'Улучшение клана',
                'category': 'Кланы',
                'default_price': 50000,
                'description': 'Улучшение уровня клана',
                'default_role': 'Member',
                'default_level': 1
            },
            {
                'name': 'gift_send',
                'display_name': 'Отправка подарка',
                'category': 'Социальные',
                'default_price': 1000,
                'description': 'Отправка подарка пользователю',
                'default_role': 'Member',
                'default_level': 1
            },
            # Команды модерации
            {
                'name': 'warn',
                'display_name': 'Выдать варн',
                'category': 'Модерация',
                'default_price': 0,
                'description': 'Выдать предупреждение пользователю',
                'default_role': 'Moderator',
                'default_level': 1
            },
            {
                'name': 'ban',
                'display_name': 'Забанить',
                'category': 'Модерация',
                'default_price': 0,
                'description': 'Забанить пользователя',
                'default_role': 'Moderator',
                'default_level': 1
            },
            {
                'name': 'mute',
                'display_name': 'Замутить',
                'category': 'Модерация',
                'default_price': 0,
                'description': 'Замутить пользователя',
                'default_role': 'Moderator',
                'default_level': 1
            },
            {
                'name': 'kick',
                'display_name': 'Кикнуть',
                'category': 'Модерация',
                'default_price': 0,
                'description': 'Кикнуть пользователя',
                'default_role': 'Moderator',
                'default_level': 1
            },
            {
                'name': 'unban',
                'display_name': 'Разбанить',
                'category': 'Модерация',
                'default_price': 0,
                'description': 'Разбанить пользователя',
                'default_role': 'Moderator',
                'default_level': 1
            },
            {
                'name': 'unmute',
                'display_name': 'Размутить',
                'category': 'Модерация',
                'default_price': 0,
                'description': 'Размутить пользователя',
                'default_role': 'Moderator',
                'default_level': 1
            },
            # Команды администратора
            {
                'name': 'role',
                'display_name': 'Назначить роль',
                'category': 'Администратор',
                'default_price': 0,
                'description': 'Назначить роль пользователю',
                'default_role': 'Admin',
                'default_level': 1
            },
            {
                'name': 'settings',
                'display_name': 'Настройки',
                'category': 'Администратор',
                'default_price': 0,
                'description': 'Настройки чата',
                'default_role': 'Admin',
                'default_level': 1
            },
            # Команды экономики
            {
                'name': 'balance',
                'display_name': 'Баланс',
                'category': 'Экономика',
                'default_price': 0,
                'description': 'Просмотр баланса',
                'default_role': 'Member',
                'default_level': 1
            },
            {
                'name': 'daily',
                'display_name': 'Ежедневный бонус',
                'category': 'Экономика',
                'default_price': 0,
                'description': 'Получить ежедневный бонус',
                'default_role': 'Member',
                'default_level': 1
            },
            {
                'name': 'transfer',
                'display_name': 'Перевод',
                'category': 'Экономика',
                'default_price': 0,
                'description': 'Перевести деньги пользователю',
                'default_role': 'Member',
                'default_level': 1
            },
            # Социальные команды
            {
                'name': 'marry',
                'display_name': 'Пожениться',
                'category': 'Социальные',
                'default_price': 0,
                'description': 'Пожениться на пользователе',
                'default_role': 'Member',
                'default_level': 1
            },
            {
                'name': 'divorce',
                'display_name': 'Развестись',
                'category': 'Социальные',
                'default_price': 0,
                'description': 'Развестись',
                'default_role': 'Member',
                'default_level': 1
            },
            {
                'name': 'profile',
                'display_name': 'Профиль',
                'category': 'Социальные',
                'default_price': 0,
                'description': 'Просмотр профиля',
                'default_role': 'Member',
                'default_level': 1
            },
            # Игровые команды
            {
                'name': 'dice',
                'display_name': 'Кубик',
                'category': 'Игры',
                'default_price': 0,
                'description': 'Бросить кубик',
                'default_role': 'Member',
                'default_level': 1
            },
            {
                'name': 'duel',
                'display_name': 'Дуэль',
                'category': 'Игры',
                'default_price': 0,
                'description': 'Вызвать на дуэль',
                'default_role': 'Member',
                'default_level': 1
            },
        ]
        return commands
    
    async def get_all_commands_with_access(self, chat_id: int = 0) -> Dict[str, Dict]:
        """Получить все команды с их текущими настройками доступа"""
        commands_list = await self.get_command_list()
        result = {}
        
        for cmd in commands_list:
            cmd_name = cmd['name']
            role_req = await self.get_command_role_requirement(cmd_name, chat_id)
            level_req = await self.get_command_level_requirement(cmd_name, chat_id)
            price = await self.get_command_price(cmd_name, chat_id)
            
            result[cmd_name] = {
                'display_name': cmd['display_name'],
                'category': cmd['category'],
                'description': cmd['description'],
                'role_requirement': role_req if role_req else cmd.get('default_role', 'Member'),
                'level_requirement': level_req if level_req else cmd.get('default_level', 1),
                'price': price if price is not None else cmd.get('default_price', 0),
                'has_custom_role': role_req is not None,
                'has_custom_level': level_req is not None
            }
        
        return result
    
    async def check_command_access(self, command_name: str, user_role: str, user_level: int, chat_id: int = 0) -> tuple[bool, Optional[str]]:
        """Проверить доступ к команде. Возвращает (доступ_разрешен, причина_отказа)"""
        # Получить требования
        role_req = await self.get_command_role_requirement(command_name, chat_id)
        level_req = await self.get_command_level_requirement(command_name, chat_id)
        
        # Если требований нет, проверяем значения по умолчанию
        commands_list = await self.get_command_list()
        cmd_info = next((c for c in commands_list if c['name'] == command_name), None)
        
        if not cmd_info:
            # Если команда не найдена в списке настроек, доступ разрешен
            return True, None
        
        # Используем требования из настроек или значения по умолчанию
        final_role_req = role_req if role_req else cmd_info.get('default_role', 'Member')
        final_level_req = level_req if level_req else cmd_info.get('default_level', 1)
        
        # Проверка роли
        if final_role_req:
            from utils.helpers import check_permission
            if not check_permission(user_role, final_role_req):
                return False, f"Требуется роль: {final_role_req}"
        
        # Проверка уровня
        if final_level_req and user_level < final_level_req:
            return False, f"Требуется уровень: {final_level_req}"
        
        return True, None
    
    async def remove_command_role_requirement(self, command_name: str, chat_id: int = 0) -> bool:
        """Удалить требование роли для команды (вернуть к значению по умолчанию)"""
        return await self.delete_setting(chat_id, command_name, 'role_requirement')
    
    async def remove_command_level_requirement(self, command_name: str, chat_id: int = 0) -> bool:
        """Удалить требование уровня для команды (вернуть к значению по умолчанию)"""
        return await self.delete_setting(chat_id, command_name, 'level_requirement')

