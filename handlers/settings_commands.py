"""
Обработчики команд для управления настройками через inline-кнопки
Альтернатива Web App - работает без внешних зависимостей
"""
from aiogram import types
from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton, CallbackQuery
from typing import Optional
from utils.formatters import format_message, format_error, format_success
from utils.helpers import check_permission, format_number


class SettingsCommands:
    def __init__(self, db, settings_module):
        self.db = db
        self.settings = settings_module
    
    async def cmd_settings_menu(self, message: types.Message = None, callback_query: types.CallbackQuery = None):
        """Главное меню настроек: !настройки-бота"""
        if message:
            user = await self.db.get_user(message.from_user.id)
            user_id = message.from_user.id
            msg = message
        elif callback_query:
            user = await self.db.get_user(callback_query.from_user.id)
            user_id = callback_query.from_user.id
            msg = callback_query.message
        else:
            return
        
        user_role = user.get('role', 'Member') if user else 'Member'
        
        if not check_permission(user_role, 'Admin'):
            if message:
                await message.answer(format_error("Недостаточно прав", "Требуется роль: Администратор"))
            elif callback_query:
                await callback_query.answer("Недостаточно прав", show_alert=True)
            return
        
        keyboard = InlineKeyboardMarkup(row_width=2)
        keyboard.add(
            InlineKeyboardButton("💰 Цены команд", callback_data="settings_prices"),
            InlineKeyboardButton("🔐 Доступ к командам", callback_data="settings_access"),
        )
        keyboard.add(
            InlineKeyboardButton("🛡️ Требования к ролям", callback_data="settings_roles"),
            InlineKeyboardButton("⭐ VIP привилегии", callback_data="settings_vip"),
        )
        keyboard.add(
            InlineKeyboardButton("📊 Все настройки", callback_data="settings_all"),
        )
        
        text = format_message(
            "⚙️ Панель управления настройками",
            "Выберите раздел для настройки:\n\n"
            "💰 Цены команд - настройка стоимости команд\n"
            "🔐 Доступ к командам - управление ролью и уровнем\n"
            "🛡️ Требования к ролям - быстрая настройка ролей\n"
            "⭐ VIP привилегии - настройка бонусов VIP\n"
            "📊 Все настройки - просмотр всех настроек",
            "⚙️"
        )
        
        if message:
            await message.answer(text, reply_markup=keyboard, parse_mode='HTML')
        elif callback_query:
            await callback_query.message.edit_text(text, reply_markup=keyboard, parse_mode='HTML')
    
    async def handle_settings_callback(self, callback_query: CallbackQuery):
        """Обработка callback от inline-кнопок настроек"""
        data = callback_query.data
        chat_id = callback_query.message.chat.id
        user_id = callback_query.from_user.id
        
        # Проверка прав
        user = await self.db.get_user(user_id)
        user_role = user.get('role', 'Member') if user else 'Member'
        if not check_permission(user_role, 'Admin'):
            await callback_query.answer("Недостаточно прав", show_alert=True)
            return
        
        if data == "settings_prices":
            await self._show_prices_menu(callback_query, chat_id)
        elif data == "settings_access":
            await self._show_access_menu(callback_query, chat_id)
        elif data == "settings_roles":
            await self._show_roles_menu(callback_query, chat_id)
        elif data == "settings_vip":
            await self._show_vip_menu(callback_query, chat_id)
        elif data == "settings_all":
            await self._show_all_settings(callback_query, chat_id)
        elif data.startswith("price_edit_"):
            command_name = data.replace("price_edit_", "")
            await self._edit_price(callback_query, chat_id, command_name)
        elif data.startswith("price_set_"):
            parts = data.split("_")
            command_name = "_".join(parts[2:-1])
            new_price = int(parts[-1])
            await self._set_price(callback_query, chat_id, command_name, new_price)
        elif data.startswith("role_edit_"):
            command_name = data.replace("role_edit_", "")
            # Проверяем, откуда пришли - из access или из roles
            await self._edit_role(callback_query, chat_id, command_name)
        elif data.startswith("level_edit_"):
            command_name = data.replace("level_edit_", "")
            await self._show_level_menu(callback_query, chat_id, command_name)
        elif data.startswith("role_set_"):
            parts = data.split("_")
            command_name = "_".join(parts[2:-1])
            role = parts[-1]
            await self._set_role(callback_query, chat_id, command_name, role)
        elif data.startswith("vip_mult_"):
            multiplier = float(data.replace("vip_mult_", ""))
            await self._set_vip_multiplier(callback_query, chat_id, multiplier)
        elif data.startswith("access_edit_"):
            command_name = data.replace("access_edit_", "")
            await self._edit_command_access(callback_query, chat_id, command_name)
        elif data.startswith("level_set_"):
            parts = data.split("_")
            # Обрабатываем команды с подчеркиванием в названии
            if len(parts) > 3:
                # Ищем последний элемент как уровень
                level = int(parts[-1])
                command_name = "_".join(parts[2:-1])
            else:
                command_name = parts[2]
                level = int(parts[3])
            await self._set_level(callback_query, chat_id, command_name, level)
        elif data.startswith("level_remove_"):
            command_name = data.replace("level_remove_", "")
            await self._remove_level_requirement(callback_query, chat_id, command_name)
        elif data.startswith("level_manual_"):
            command_name = data.replace("level_manual_", "")
            # Для ручного ввода можно показать подсказку
            all_commands = await self.settings.get_all_commands_with_access(chat_id)
            cmd_data = all_commands.get(command_name)
            if cmd_data:
                display_name = cmd_data['display_name']
                await callback_query.answer(
                    f"Используйте команду: !уровень-команды {command_name} [уровень]",
                    show_alert=True
                )
            else:
                await callback_query.answer("Команда не найдена", show_alert=True)
        elif data.startswith("role_remove_"):
            command_name = data.replace("role_remove_", "")
            await self._remove_role_requirement(callback_query, chat_id, command_name)
        elif data == "settings_back":
            await self.cmd_settings_menu(callback_query=callback_query)
        
        await callback_query.answer()
    
    async def _show_prices_menu(self, callback_query: CallbackQuery, chat_id: int):
        """Показать меню цен команд"""
        commands_list = await self.settings.get_command_list()
        current_settings = await self.settings.get_all_settings(chat_id)
        
        keyboard = InlineKeyboardMarkup(row_width=1)
        
        text = "💰 <b>Настройка цен команд</b>\n\n"
        
        for cmd in commands_list[:10]:  # Показываем первые 10
            cmd_name = cmd['name']
            current_price = current_settings.get(cmd_name, {}).get('price', {}).get('price')
            default_price = cmd.get('default_price', 0)
            price = current_price if current_price is not None else default_price
            
            display_name = cmd.get('display_name', cmd_name)
            text += f"<b>{display_name}</b>\n"
            text += f"   Цена: {format_number(price)} Слов\n"
            text += f"   <code>!цена {cmd_name} [сумма]</code>\n\n"
            
            keyboard.add(InlineKeyboardButton(
                f"💰 {display_name}: {format_number(price)}",
                callback_data=f"price_edit_{cmd_name}"
            ))
        
        keyboard.add(InlineKeyboardButton("⬅️ Назад", callback_data="settings_back"))
        
        await callback_query.message.edit_text(text, reply_markup=keyboard, parse_mode='HTML')
    
    async def _edit_price(self, callback_query: CallbackQuery, chat_id: int, command_name: str):
        """Показать варианты цены для команды"""
        commands_list = await self.settings.get_command_list()
        cmd_info = next((c for c in commands_list if c['name'] == command_name), None)
        
        if not cmd_info:
            await callback_query.answer("Команда не найдена", show_alert=True)
            return
        
        current_settings = await self.settings.get_all_settings(chat_id)
        current_price = current_settings.get(command_name, {}).get('price', {}).get('price')
        default_price = cmd_info.get('default_price', 0)
        current_price = current_price if current_price is not None else default_price
        
        keyboard = InlineKeyboardMarkup(row_width=3)
        
        # Предустановленные варианты цен
        price_options = [
            int(default_price * 0.5),  # -50%
            int(default_price * 0.75), # -25%
            default_price,              # По умолчанию
            int(default_price * 1.25), # +25%
            int(default_price * 1.5),  # +50%
            int(default_price * 2),    # +100%
        ]
        
        # Убираем дубликаты и сортируем
        price_options = sorted(list(set(price_options)))
        
        row = []
        for price in price_options[:6]:
            row.append(InlineKeyboardButton(
                format_number(price),
                callback_data=f"price_set_{command_name}_{price}"
            ))
            if len(row) == 3:
                keyboard.add(*row)
                row = []
        if row:
            keyboard.add(*row)
        
        # Кнопка для ручного ввода
        keyboard.add(InlineKeyboardButton(
            "✏️ Ввести вручную",
            callback_data=f"price_manual_{command_name}"
        ))
        keyboard.add(InlineKeyboardButton("⬅️ Назад", callback_data="settings_prices"))
        
        display_name = cmd_info.get('display_name', command_name)
        text = f"💰 <b>Настройка цены: {display_name}</b>\n\n"
        text += f"Текущая цена: <b>{format_number(current_price)}</b> Слов\n"
        text += f"Цена по умолчанию: {format_number(default_price)} Слов\n\n"
        text += "Выберите новую цену:\n"
        text += f"Или используйте: <code>!цена {command_name} [сумма]</code>"
        
        await callback_query.message.edit_text(text, reply_markup=keyboard, parse_mode='HTML')
    
    async def _set_price(self, callback_query: CallbackQuery, chat_id: int, command_name: str, price: int):
        """Установить цену команды"""
        success = await self.settings.set_command_price(command_name, price, chat_id)
        
        if success:
            commands_list = await self.settings.get_command_list()
            cmd_info = next((c for c in commands_list if c['name'] == command_name), None)
            display_name = cmd_info.get('display_name', command_name) if cmd_info else command_name
            
            await callback_query.message.edit_text(
                format_success(f"Цена для '{display_name}' установлена: {format_number(price)} Слов"),
                parse_mode='HTML'
            )
            await callback_query.answer("Цена сохранена! ✅")
        else:
            await callback_query.answer("Ошибка сохранения", show_alert=True)
    
    async def _show_roles_menu(self, callback_query: CallbackQuery, chat_id: int):
        """Показать меню требований к ролям"""
        commands_list = await self.settings.get_command_list()
        current_settings = await self.settings.get_all_settings(chat_id)
        
        keyboard = InlineKeyboardMarkup(row_width=1)
        
        text = "🛡️ <b>Требования к ролям для команд</b>\n\n"
        text += "Нажмите на команду для изменения требуемой роли:\n\n"
        
        for cmd in commands_list[:10]:
            cmd_name = cmd['name']
            current_role = current_settings.get(cmd_name, {}).get('role_requirement', {}).get('role', 'Member')
            
            display_name = cmd.get('display_name', cmd_name)
            
            keyboard.add(InlineKeyboardButton(
                f"🛡️ {display_name}: {current_role}",
                callback_data=f"role_edit_{cmd_name}"
            ))
        
        keyboard.add(InlineKeyboardButton("⬅️ Назад", callback_data="settings_back"))
        
        await callback_query.message.edit_text(text, reply_markup=keyboard, parse_mode='HTML')
    
    async def _edit_role(self, callback_query: CallbackQuery, chat_id: int, command_name: str):
        """Показать выбор роли для команды"""
        commands_list = await self.settings.get_command_list()
        cmd_info = next((c for c in commands_list if c['name'] == command_name), None)
        
        if not cmd_info:
            await callback_query.answer("Команда не найдена", show_alert=True)
            return
        
        current_settings = await self.settings.get_all_settings(chat_id)
        current_role = current_settings.get(command_name, {}).get('role_requirement', {}).get('role', 'Member')
        
        roles = ['Owner', 'Creator', 'Admin', 'Moderator', 'Helper', 'VIP', 'Veteran', 'Active', 'Member']
        
        keyboard = InlineKeyboardMarkup(row_width=2)
        
        for role in roles:
            emoji = "✅" if role == current_role else ""
            keyboard.add(InlineKeyboardButton(
                f"{emoji} {role}",
                callback_data=f"role_set_{command_name}_{role}"
            ))
        
        # Кнопка "Назад" - возвращаемся в меню доступа или ролей в зависимости от контекста
        # Проверяем, есть ли эта команда в access меню
        all_commands = await self.settings.get_all_commands_with_access(chat_id)
        if command_name in all_commands:
            keyboard.add(InlineKeyboardButton("⬅️ Назад", callback_data=f"access_edit_{command_name}"))
        else:
            keyboard.add(InlineKeyboardButton("⬅️ Назад", callback_data="settings_roles"))
        
        display_name = cmd_info.get('display_name', command_name)
        text = f"🛡️ <b>Настройка роли: {display_name}</b>\n\n"
        text += f"Текущая роль: <b>{current_role}</b>\n\n"
        text += "Выберите требуемую роль:"
        
        await callback_query.message.edit_text(text, reply_markup=keyboard, parse_mode='HTML')
    
    async def _set_role(self, callback_query: CallbackQuery, chat_id: int, command_name: str, role: str):
        """Установить требуемую роль для команды"""
        success = await self.settings.set_command_role_requirement(command_name, role, chat_id)
        
        if success:
            commands_list = await self.settings.get_command_list()
            cmd_info = next((c for c in commands_list if c['name'] == command_name), None)
            display_name = cmd_info.get('display_name', command_name) if cmd_info else command_name
            
            # После сохранения роли возвращаемся в меню доступа, если команда там есть
            all_commands = await self.settings.get_all_commands_with_access(chat_id)
            if command_name in all_commands:
                await self._edit_command_access(callback_query, chat_id, command_name)
            else:
                await callback_query.message.edit_text(
                    format_success(f"Роль для '{display_name}' установлена: {role}"),
                    parse_mode='HTML'
                )
            await callback_query.answer("Роль сохранена! ✅")
        else:
            await callback_query.answer("Ошибка сохранения", show_alert=True)
    
    async def _show_vip_menu(self, callback_query: CallbackQuery, chat_id: int):
        """Показать меню VIP привилегий"""
        benefits = await self.settings.get_vip_benefits(chat_id)
        
        keyboard = InlineKeyboardMarkup(row_width=3)
        
        multipliers = [1.0, 1.1, 1.2, 1.3, 1.5, 2.0]
        row = []
        for mult in multipliers:
            emoji = "✅" if abs(mult - benefits.get('earn_multiplier', 1.2)) < 0.01 else ""
            row.append(InlineKeyboardButton(
                f"{emoji} {mult}x",
                callback_data=f"vip_mult_{mult}"
            ))
            if len(row) == 3:
                keyboard.add(*row)
                row = []
        if row:
            keyboard.add(*row)
        
        keyboard.add(InlineKeyboardButton("⬅️ Назад", callback_data="settings_back"))
        
        current_mult = benefits.get('earn_multiplier', 1.2)
        discount = benefits.get('discount_percent', 10)
        
        text = "⭐ <b>VIP Привилегии</b>\n\n"
        text += f"Текущий множитель заработка: <b>{current_mult}x</b>\n"
        text += f"Скидка на команды: <b>{discount}%</b>\n\n"
        text += "Выберите множитель заработка для VIP:\n"
        text += "Или используйте: <code>!вип множитель [число]</code>"
        
        await callback_query.message.edit_text(text, reply_markup=keyboard, parse_mode='HTML')
    
    async def _set_vip_multiplier(self, callback_query: CallbackQuery, chat_id: int, multiplier: float):
        """Установить множитель заработка VIP"""
        benefits = await self.settings.get_vip_benefits(chat_id)
        benefits['earn_multiplier'] = multiplier
        
        success = await self.settings.set_vip_benefits(benefits, chat_id)
        
        if success:
            await callback_query.message.edit_text(
                format_success(f"Множитель заработка VIP установлен: {multiplier}x"),
                parse_mode='HTML'
            )
            await callback_query.answer("Настройка сохранена! ✅")
        else:
            await callback_query.answer("Ошибка сохранения", show_alert=True)
    
    async def _show_all_settings(self, callback_query: CallbackQuery, chat_id: int):
        """Показать все настройки"""
        settings = await self.settings.get_all_settings(chat_id)
        commands_list = await self.settings.get_command_list()
        vip_benefits = await self.settings.get_vip_benefits(chat_id)
        
        text = "📊 <b>Все настройки</b>\n\n"
        
        text += "💰 <b>Цены команд:</b>\n"
        for cmd in commands_list:
            cmd_name = cmd['name']
            price_setting = settings.get(cmd_name, {}).get('price', {}).get('price')
            default_price = cmd.get('default_price', 0)
            price = price_setting if price_setting is not None else default_price
            
            display_name = cmd.get('display_name', cmd_name)
            text += f"  {display_name}: {format_number(price)} Слов\n"
        
        text += "\n🛡️ <b>Требования к ролям:</b>\n"
        for cmd in commands_list:
            cmd_name = cmd['name']
            role_setting = settings.get(cmd_name, {}).get('role_requirement', {}).get('role')
            role = role_setting if role_setting else "Member (по умолчанию)"
            
            display_name = cmd.get('display_name', cmd_name)
            text += f"  {display_name}: {role}\n"
        
        text += "\n⭐ <b>VIP привилегии:</b>\n"
        text += f"  Множитель заработка: {vip_benefits.get('earn_multiplier', 1.2)}x\n"
        text += f"  Скидка: {vip_benefits.get('discount_percent', 10)}%\n"
        
        keyboard = InlineKeyboardMarkup()
        keyboard.add(InlineKeyboardButton("⬅️ Назад", callback_data="settings_back"))
        
        await callback_query.message.edit_text(text, reply_markup=keyboard, parse_mode='HTML')
    
    async def cmd_set_price(self, message: types.Message):
        """Установить цену команды: !цена [команда] [сумма]"""
        user = await self.db.get_user(message.from_user.id)
        user_role = user.get('role', 'Member') if user else 'Member'
        
        if not check_permission(user_role, 'Admin'):
            await message.answer(format_error("Недостаточно прав", "Требуется роль: Администратор"))
            return
        
        text = message.text or ""
        parts = text.split()
        
        if len(parts) < 3:
            await message.answer(format_error(
                "Использование",
                "!цена [название_команды] [сумма]\n\n"
                "Примеры:\n"
                "!цена warn_remove 5000\n"
                "!цена vip_purchase 30000"
            ))
            return
        
        command_name = parts[1]
        try:
            price = int(parts[2])
            if price < 0:
                raise ValueError
        except ValueError:
            await message.answer(format_error("Сумма должна быть положительным числом"))
            return
        
        chat_id = message.chat.id
        success = await self.settings.set_command_price(command_name, price, chat_id)
        
        if success:
            await message.answer(format_success(
                f"Цена для команды '{command_name}' установлена: {format_number(price)} Слов"
            ))
        else:
            await message.answer(format_error("Ошибка сохранения цены"))
    
    async def cmd_set_role(self, message: types.Message):
        """Установить требуемую роль: !роль-команды [команда] [роль]"""
        user = await self.db.get_user(message.from_user.id)
        user_role = user.get('role', 'Member') if user else 'Member'
        
        if not check_permission(user_role, 'Admin'):
            await message.answer(format_error("Недостаточно прав", "Требуется роль: Администратор"))
            return
        
        text = message.text or ""
        parts = text.split()
        
        if len(parts) < 3:
            await message.answer(format_error(
                "Использование",
                "!роль-команды [название_команды] [роль]\n\n"
                "Роли: Owner, Creator, Admin, Moderator, Helper, VIP, Veteran, Active, Member\n\n"
                "Примеры:\n"
                "!роль-команды warn_remove VIP\n"
                "!роль-команды vip_purchase Member"
            ))
            return
        
        command_name = parts[1]
        role = parts[2]
        
        valid_roles = ['Owner', 'Creator', 'Admin', 'Moderator', 'Helper', 'VIP', 'Veteran', 'Active', 'Member']
        if role not in valid_roles:
            await message.answer(format_error(
                f"Неверная роль. Доступны: {', '.join(valid_roles)}"
            ))
            return
        
        chat_id = message.chat.id
        success = await self.settings.set_command_role_requirement(command_name, role, chat_id)
        
        if success:
            await message.answer(format_success(
                f"Роль для команды '{command_name}' установлена: {role}"
            ))
        else:
            await message.answer(format_error("Ошибка сохранения роли"))
    
    async def _show_access_menu(self, callback_query: CallbackQuery, chat_id: int):
        """Показать меню управления доступом к командам"""
        all_commands = await self.settings.get_all_commands_with_access(chat_id)
        
        keyboard = InlineKeyboardMarkup(row_width=1)
        
        text = "🔐 <b>Управление доступом к командам</b>\n\n"
        text += "Выберите команду для настройки доступа (роль и уровень):\n\n"
        
        # Группируем по категориям
        categories = {}
        for cmd_name, cmd_data in all_commands.items():
            category = cmd_data['category']
            if category not in categories:
                categories[category] = []
            categories[category].append((cmd_name, cmd_data))
        
        for category in sorted(categories.keys()):
            text += f"<b>{category}:</b>\n"
            for cmd_name, cmd_data in sorted(categories[category], key=lambda x: x[1]['display_name']):
                role = cmd_data['role_requirement']
                level = cmd_data['level_requirement']
                has_custom = cmd_data.get('has_custom_role') or cmd_data.get('has_custom_level')
                custom_mark = "⚙️" if has_custom else ""
                
                display_name = cmd_data['display_name']
                text += f"  {custom_mark} {display_name}: {role} (ур.{level})\n"
                
                keyboard.add(InlineKeyboardButton(
                    f"{custom_mark} {display_name} | {role} (ур.{level})",
                    callback_data=f"access_edit_{cmd_name}"
                ))
        
        keyboard.add(InlineKeyboardButton("⬅️ Назад", callback_data="settings_back"))
        
        await callback_query.message.edit_text(text, reply_markup=keyboard, parse_mode='HTML')
    
    async def _edit_command_access(self, callback_query: CallbackQuery, chat_id: int, command_name: str):
        """Редактировать доступ к конкретной команде"""
        all_commands = await self.settings.get_all_commands_with_access(chat_id)
        cmd_data = all_commands.get(command_name)
        
        if not cmd_data:
            await callback_query.answer("Команда не найдена", show_alert=True)
            return
        
        current_role = cmd_data['role_requirement']
        current_level = cmd_data['level_requirement']
        display_name = cmd_data['display_name']
        description = cmd_data.get('description', '')
        
        keyboard = InlineKeyboardMarkup(row_width=2)
        
        # Кнопки для выбора роли
        keyboard.add(InlineKeyboardButton("🛡️ Изменить роль", callback_data=f"role_edit_{command_name}"))
        keyboard.add(InlineKeyboardButton("⭐ Изменить уровень", callback_data=f"level_edit_{command_name}"))
        
        # Кнопки для сброса
        if cmd_data.get('has_custom_role'):
            keyboard.add(InlineKeyboardButton("❌ Сбросить роль", callback_data=f"role_remove_{command_name}"))
        if cmd_data.get('has_custom_level'):
            keyboard.add(InlineKeyboardButton("❌ Сбросить уровень", callback_data=f"level_remove_{command_name}"))
        
        keyboard.add(InlineKeyboardButton("⬅️ Назад", callback_data="settings_access"))
        
        text = f"🔐 <b>Доступ к команде: {display_name}</b>\n\n"
        if description:
            text += f"<i>{description}</i>\n\n"
        text += f"<b>Текущие требования:</b>\n"
        text += f"🛡️ Роль: <b>{current_role}</b>\n"
        text += f"⭐ Уровень: <b>{current_level}</b>\n\n"
        
        if cmd_data.get('has_custom_role') or cmd_data.get('has_custom_level'):
            text += "⚙️ Настроено индивидуально\n"
        else:
            text += "📝 Используются значения по умолчанию\n"
        
        await callback_query.message.edit_text(text, reply_markup=keyboard, parse_mode='HTML')
    
    async def _show_level_menu(self, callback_query: CallbackQuery, chat_id: int, command_name: str):
        """Показать меню выбора уровня для команды"""
        all_commands = await self.settings.get_all_commands_with_access(chat_id)
        cmd_data = all_commands.get(command_name)
        
        if not cmd_data:
            await callback_query.answer("Команда не найдена", show_alert=True)
            return
        
        current_level = cmd_data['level_requirement']
        display_name = cmd_data['display_name']
        
        keyboard = InlineKeyboardMarkup(row_width=4)
        
        # Варианты уровней
        level_options = [1, 5, 10, 15, 20, 25, 30, 50]
        row = []
        for level in level_options:
            emoji = "✅" if level == current_level else ""
            row.append(InlineKeyboardButton(
                f"{emoji}{level}",
                callback_data=f"level_set_{command_name}_{level}"
            ))
            if len(row) == 4:
                keyboard.add(*row)
                row = []
        if row:
            keyboard.add(*row)
        
        # Кнопка для ручного ввода
        keyboard.add(InlineKeyboardButton("✏️ Ввести вручную", callback_data=f"level_manual_{command_name}"))
        keyboard.add(InlineKeyboardButton("⬅️ Назад", callback_data=f"access_edit_{command_name}"))
        
        text = f"⭐ <b>Настройка уровня: {display_name}</b>\n\n"
        text += f"Текущий требуемый уровень: <b>{current_level}</b>\n\n"
        text += "Выберите требуемый уровень:\n"
        text += "Или используйте: <code>!уровень-команды {command_name} [уровень]</code>"
        
        await callback_query.message.edit_text(text, reply_markup=keyboard, parse_mode='HTML')
    
    async def _set_level(self, callback_query: CallbackQuery, chat_id: int, command_name: str, level: int):
        """Установить требуемый уровень для команды"""
        success = await self.settings.set_command_level_requirement(command_name, level, chat_id)
        
        if success:
            # После сохранения возвращаемся в меню доступа
            await self._edit_command_access(callback_query, chat_id, command_name)
            await callback_query.answer("Уровень сохранен! ✅")
        else:
            await callback_query.answer("Ошибка сохранения", show_alert=True)
    
    async def _remove_level_requirement(self, callback_query: CallbackQuery, chat_id: int, command_name: str):
        """Удалить требование уровня (вернуть к значению по умолчанию)"""
        success = await self.settings.remove_command_level_requirement(command_name, chat_id)
        
        if success:
            await callback_query.answer("Требование уровня сброшено! ✅")
            await self._edit_command_access(callback_query, chat_id, command_name)
        else:
            await callback_query.answer("Ошибка", show_alert=True)
    
    async def _remove_role_requirement(self, callback_query: CallbackQuery, chat_id: int, command_name: str):
        """Удалить требование роли (вернуть к значению по умолчанию)"""
        success = await self.settings.remove_command_role_requirement(command_name, chat_id)
        
        if success:
            await callback_query.answer("Требование роли сброшено! ✅")
            await self._edit_command_access(callback_query, chat_id, command_name)
        else:
            await callback_query.answer("Ошибка", show_alert=True)
    
    async def cmd_set_level(self, message: types.Message):
        """Установить требуемый уровень: !уровень-команды [команда] [уровень]"""
        user = await self.db.get_user(message.from_user.id)
        user_role = user.get('role', 'Member') if user else 'Member'
        
        if not check_permission(user_role, 'Admin'):
            await message.answer(format_error("Недостаточно прав", "Требуется роль: Администратор"))
            return
        
        text = message.text or ""
        parts = text.split()
        
        if len(parts) < 3:
            await message.answer(format_error(
                "Использование",
                "!уровень-команды [название_команды] [уровень]\n\n"
                "Примеры:\n"
                "!уровень-команды warn_remove 5\n"
                "!уровень-команды vip_purchase 10"
            ))
            return
        
        command_name = parts[1]
        try:
            level = int(parts[2])
            if level < 1 or level > 100:
                raise ValueError
        except ValueError:
            await message.answer(format_error("Уровень должен быть числом от 1 до 100"))
            return
        
        chat_id = message.chat.id
        success = await self.settings.set_command_level_requirement(command_name, level, chat_id)
        
        if success:
            await message.answer(format_success(
                f"Уровень для команды '{command_name}' установлен: {level}"
            ))
        else:
            await message.answer(format_error("Ошибка сохранения уровня"))
    
    async def cmd_vip_multiplier(self, message: types.Message):
        """Установить множитель VIP: !вип множитель [число]"""
        user = await self.db.get_user(message.from_user.id)
        user_role = user.get('role', 'Member') if user else 'Member'
        
        if not check_permission(user_role, 'Admin'):
            await message.answer(format_error("Недостаточно прав", "Требуется роль: Администратор"))
            return
        
        text = message.text or ""
        parts = text.split()
        
        if len(parts) < 3:
            await message.answer(format_error(
                "Использование",
                "!вип множитель [число]\n\n"
                "Пример: !вип множитель 1.5 (VIP получают в 1.5 раза больше)"
            ))
            return
        
        try:
            multiplier = float(parts[2])
            if multiplier < 1.0 or multiplier > 3.0:
                raise ValueError
        except ValueError:
            await message.answer(format_error("Множитель должен быть числом от 1.0 до 3.0"))
            return
        
        chat_id = message.chat.id
        benefits = await self.settings.get_vip_benefits(chat_id)
        benefits['earn_multiplier'] = multiplier
        
        success = await self.settings.set_vip_benefits(benefits, chat_id)
        
        if success:
            await message.answer(format_success(
                f"Множитель заработка VIP установлен: {multiplier}x"
            ))
        else:
            await message.answer(format_error("Ошибка сохранения"))

