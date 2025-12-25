"""
Модуль модерации
"""
from typing import Dict, Optional, List
from datetime import datetime, timedelta
from database.db import Database
from utils.formatters import format_moderation_action, format_success, format_error
from utils.helpers import parse_duration, format_duration, parse_user_mention
import config
import asyncio


class ModerationModule:
    def __init__(self, db: Database):
        self.db = db
        # Хранилище для отслеживания флуда: {(user_id, chat_id): [timestamps]}
        self._flood_tracker = {}
        # Настройки антифлуда
        self.flood_config = {
            'max_messages': 5,  # Максимум сообщений
            'time_window': 5,   # За сколько секунд
            'mute_duration': '5м'  # Длительность мута
        }
    
    async def ban_user(self, user_id: int, chat_id: int, moderator_id: int,
                      duration: str = None, reason: str = "Не указана") -> Dict:
        """Забанить пользователя"""
        ban_until = None
        if duration:
            delta = parse_duration(duration)
            if delta:
                ban_until = (datetime.now() + delta).isoformat()
        
        await self.db.update_user(
            user_id,
            is_banned=True,
            ban_until=ban_until
        )
        
        return {
            'success': True,
            'user_id': user_id,
            'duration': duration,
            'reason': reason,
            'ban_until': ban_until
        }
    
    async def unban_user(self, user_id: int, chat_id: int) -> Dict:
        """Разбанить пользователя"""
        await self.db.update_user(
            user_id,
            is_banned=False,
            ban_until=None
        )
        
        return {'success': True, 'user_id': user_id}
    
    async def warn_user(self, user_id: int, chat_id: int, moderator_id: int,
                       reason: str = "Не указана", category: str = "Общее") -> Dict:
        """Выдать предупреждение"""
        warn_id = await self.db.add_warn(user_id, chat_id, moderator_id, reason, category)
        
        # Получить количество варнов
        warns = await self.db.get_warns(user_id, chat_id)
        warn_count = len(warns)
        
        # Проверить автобан
        auto_ban = False
        if warn_count >= config.MODERATION_DEFAULT['auto_ban_warns']:
            # Автобан на 1 день
            ban_until = (datetime.now() + timedelta(days=1)).isoformat()
            await self.db.update_user(
                user_id,
                is_banned=True,
                ban_until=ban_until,
                warns=0  # Сброс варнов после бана
            )
            auto_ban = True
        
        return {
            'success': True,
            'warn_id': warn_id,
            'warn_count': warn_count,
            'auto_ban': auto_ban
        }
    
    async def mute_user(self, user_id: int, chat_id: int, duration: str,
                       reason: str = "Не указана", moderator_id: int = 0) -> Dict:
        """Замутить пользователя"""
        mute_until = None
        if duration:
            delta = parse_duration(duration)
            if delta:
                mute_until = (datetime.now() + delta).isoformat()
        
        await self.db.update_user(
            user_id,
            is_muted=True,
            mute_until=mute_until
        )
        
        return {
            'success': True,
            'user_id': user_id,
            'duration': duration,
            'mute_until': mute_until
        }
    
    async def check_flood(self, user_id: int, chat_id: int) -> Dict:
        """Проверить флуд и замутить если нужно"""
        key = (user_id, chat_id)
        now = datetime.now()
        
        # Получить список временных меток для этого пользователя
        if key not in self._flood_tracker:
            self._flood_tracker[key] = []
        
        timestamps = self._flood_tracker[key]
        
        # Удалить старые метки (старше окна времени)
        time_window_seconds = self.flood_config['time_window']
        cutoff_time = now - timedelta(seconds=time_window_seconds)
        timestamps[:] = [ts for ts in timestamps if ts > cutoff_time]
        
        # Добавить текущую метку
        timestamps.append(now)
        
        # Проверить превышение лимита
        max_messages = self.flood_config['max_messages']
        if len(timestamps) >= max_messages:
            # Флуд обнаружен! Выдать мут
            mute_duration = self.flood_config['mute_duration']
            
            # Очистить трекер для этого пользователя
            self._flood_tracker[key] = []
            
            # Замутить пользователя
            result = await self.mute_user(
                user_id,
                chat_id,
                mute_duration,
                reason=f"Автомодерация: Флуд (более {max_messages} сообщений за {time_window_seconds} секунд)",
                moderator_id=0
            )
            
            return {
                'flood_detected': True,
                'muted': True,
                'message_count': len(timestamps),
                'mute_result': result
            }
        
        return {
            'flood_detected': False,
            'message_count': len(timestamps),
            'remaining': max_messages - len(timestamps)
        }
    
    async def unmute_user(self, user_id: int, chat_id: int) -> Dict:
        """Размутить пользователя"""
        await self.db.update_user(
            user_id,
            is_muted=False,
            mute_until=None
        )
        
        return {'success': True, 'user_id': user_id}
    
    async def remove_warn(self, user_id: int, chat_id: int, warn_id: int = None) -> Dict:
        """Снять предупреждение"""
        if warn_id:
            # Удалить конкретный варн по ID
            removed = await self.db.remove_warn(warn_id, chat_id)
            if not removed:
                return {'error': 'Варн не найден'}
        else:
            # Удалить последний варн
            removed = await self.db.remove_last_warn(user_id, chat_id)
            if not removed:
                return {'error': 'У пользователя нет варнов'}
        
        # Получить обновленное количество варнов
        warns = await self.db.get_warns(user_id, chat_id)
        warn_count = len(warns)
        
        return {
            'success': True,
            'user_id': user_id,
            'warn_count': warn_count,
            'warn_id': warn_id if warn_id else None
        }
    
    async def get_user_dossier(self, user_id: int, chat_id: int) -> Dict:
        """Получить досье пользователя"""
        user = await self.db.get_user(user_id)
        if not user:
            return {'error': 'Пользователь не найден'}
        
        warns = await self.db.get_warns(user_id, chat_id)
        achievements = await self.db.get_achievements(user_id, chat_id)
        
        return {
            'user': user,
            'warns': warns,
            'achievements': achievements,
            'warn_count': len(warns)
        }
    
    async def delete_messages(self, chat_id: int, user_id: int = None,
                             count: int = None, period: str = None,
                             keyword: str = None, filter_type: str = None,
                             date_from: str = None, date_to: str = None) -> Dict:
        """Удалить сообщения с различными фильтрами"""
        # В реальной реализации здесь будет вызов Telegram API для удаления
        # Пока возвращаем информацию о том, что будет удалено
        
        filters = []
        if user_id:
            filters.append(f"пользователь: {user_id}")
        if count:
            filters.append(f"количество: {count}")
        if period:
            filters.append(f"период: {period}")
        if keyword:
            filters.append(f"ключевое слово: {keyword}")
        if filter_type:
            filters.append(f"тип: {filter_type}")
        if date_from and date_to:
            filters.append(f"период: {date_from} - {date_to}")
        
        return {
            'success': True,
            'deleted_count': count or 0,
            'user_id': user_id,
            'filters': filters,
            'message': f"Будет удалено {count or 'все'} сообщений с фильтрами: {', '.join(filters)}"
        }
    
    async def mass_warn(self, user_ids: List[int], chat_id: int, moderator_id: int,
                       count: int, reason: str) -> Dict:
        """Массовая выдача варнов"""
        results = []
        for user_id in user_ids:
            for _ in range(count):
                result = await self.warn_user(user_id, chat_id, moderator_id, reason)
                results.append(result)
        
        return {
            'success': True,
            'total_warns': len(results),
            'results': results
        }
    
    async def check_auto_actions(self, user_id: int, chat_id: int):
        """Проверить автоматические действия (бан, мут)"""
        user = await self.db.get_user(user_id)
        if not user:
            return
        
        now = datetime.now()
        
        # Проверить истечение бана
        if user.get('is_banned') and user.get('ban_until'):
            ban_until = datetime.fromisoformat(user['ban_until'])
            if now > ban_until:
                await self.unban_user(user_id, chat_id)
        
        # Проверить истечение мута
        if user.get('is_muted') and user.get('mute_until'):
            mute_until = datetime.fromisoformat(user['mute_until'])
            if now > mute_until:
                await self.unmute_user(user_id, chat_id)

    async def create_warn_category(self, chat_id: int, category_name: str,
                                   words_penalty: int = 0, auto_ban_count: int = 0) -> Dict:
        """Создать категорию варнов"""
        category_id = await self.db.create_warn_category(
            chat_id, category_name, words_penalty, auto_ban_count
        )
        return {
            'success': True,
            'category_id': category_id,
            'category_name': category_name,
            'words_penalty': words_penalty,
            'auto_ban_count': auto_ban_count
        }

    async def get_warn_category(self, chat_id: int, category_name: str) -> Dict:
        """Получить категорию варнов"""
        category = await self.db.get_warn_category(chat_id, category_name)
        if not category:
            return {'error': 'Категория не найдена'}
        return {'success': True, 'category': category}

    async def warn_user_with_category(self, user_id: int, chat_id: int, moderator_id: int,
                                     reason: str, category: str = "Общее") -> Dict:
        """Выдать предупреждение с категорией"""
        # Получить категорию
        category_info = await self.db.get_warn_category(chat_id, category)
        
        # Выдать варн
        result = await self.warn_user(user_id, chat_id, moderator_id, reason, category)
        
        # Применить штраф слов, если есть
        if category_info and category_info.get('words_penalty', 0) > 0:
            await self.db.subtract_balance(user_id, category_info['words_penalty'])
            result['words_penalty'] = category_info['words_penalty']
        
        # Проверить автобан по категории
        if category_info and category_info.get('auto_ban_count', 0) > 0:
            warns_in_category = len([w for w in await self.db.get_warns(user_id, chat_id) 
                                    if w.get('category') == category])
            if warns_in_category >= category_info['auto_ban_count']:
                ban_until = (datetime.now() + timedelta(days=1)).isoformat()
                await self.db.update_user(user_id, is_banned=True, ban_until=ban_until)
                result['auto_ban'] = True
        
        return result

    async def mass_ban(self, user_ids: List[int], chat_id: int, moderator_id: int,
                      duration: str = None, reason: str = "Массовый бан") -> Dict:
        """Массовый бан"""
        results = []
        for user_id in user_ids:
            result = await self.ban_user(user_id, chat_id, moderator_id, duration, reason)
            results.append(result)
        return {
            'success': True,
            'total_banned': len(results),
            'results': results
        }

    async def mass_mute(self, user_ids: List[int], chat_id: int, moderator_id: int,
                       duration: str, reason: str = "Массовый мут") -> Dict:
        """Массовый мут"""
        results = []
        for user_id in user_ids:
            result = await self.mute_user(user_id, chat_id, duration, reason)
            results.append(result)
        return {
            'success': True,
            'total_muted': len(results),
            'results': results
        }

    async def get_user_dossier_extended(self, user_id: int, chat_id: int, brief: bool = False) -> Dict:
        """Получить расширенное досье пользователя"""
        dossier = await self.get_user_dossier(user_id, chat_id)
        if 'error' in dossier:
            return dossier
        
        # Добавить заметки модераторов
        dossier['notes'] = await self.db.get_dossier_notes(user_id, chat_id)
        
        if brief:
            # Краткая версия
            return {
                'user_id': user_id,
                'warn_count': dossier['warn_count'],
                'achievements_count': len(dossier['achievements']),
                'balance': dossier['user'].get('balance', 0),
                'reputation': dossier['user'].get('reputation', 0),
                'level': dossier['user'].get('level', 1)
            }
        
        return dossier
    
    async def add_dossier_note(self, user_id: int, chat_id: int, moderator_id: int, note: str) -> Dict:
        """Добавить заметку в досье"""
        note_id = await self.db.add_dossier_note(user_id, chat_id, moderator_id, note)
        return {
            'success': True,
            'note_id': note_id,
            'user_id': user_id,
            'note': note
        }
    
    async def export_dossier(self, user_id: int, chat_id: int) -> Dict:
        """Экспортировать досье в текстовый формат"""
        dossier = await self.get_user_dossier_extended(user_id, chat_id, brief=False)
        if 'error' in dossier:
            return dossier
        
        user = dossier['user']
        export_text = f"ДОСЬЕ ПОЛЬЗОВАТЕЛЯ\n"
        export_text += f"{'='*50}\n\n"
        export_text += f"ID: {user_id}\n"
        export_text += f"Имя: {user.get('first_name', 'Неизвестно')}\n"
        export_text += f"Username: @{user.get('username', 'нет')}\n"
        export_text += f"Баланс: {user.get('balance', 0)} Слов\n"
        export_text += f"Репутация: {user.get('reputation', 0)}\n"
        export_text += f"Уровень: {user.get('level', 1)}\n"
        export_text += f"Варнов: {dossier['warn_count']}\n"
        export_text += f"Достижений: {len(dossier['achievements'])}\n\n"
        
        if dossier['warns']:
            export_text += "ПРЕДУПРЕЖДЕНИЯ:\n"
            for warn in dossier['warns']:
                export_text += f"  - {warn.get('reason', '')} ({warn.get('created_at', '')[:10]})\n"
            export_text += "\n"
        
        if dossier.get('notes'):
            export_text += "ЗАМЕТКИ МОДЕРАТОРОВ:\n"
            for note in dossier['notes']:
                export_text += f"  - {note.get('note', '')} ({note.get('created_at', '')[:10]})\n"
        
        return {
            'success': True,
            'export_text': export_text,
            'user_id': user_id
        }
    
    async def find_messages(self, chat_id: int, user_id: int = None, keyword: str = None,
                           period: str = None, filter_type: str = None) -> Dict:
        """Найти сообщения по критериям"""
        # В реальной реализации здесь будет поиск в истории сообщений
        # Пока возвращаем заглушку
        filters = []
        if user_id:
            filters.append(f"пользователь: {user_id}")
        if keyword:
            filters.append(f"ключевое слово: {keyword}")
        if period:
            filters.append(f"период: {period}")
        if filter_type:
            filters.append(f"тип: {filter_type}")
        
        return {
            'success': True,
            'filters': filters,
            'message': f"Поиск будет выполнен с фильтрами: {', '.join(filters)}"
        }
    
    async def get_user_activity(self, user_id: int, chat_id: int, period_days: int = 7) -> Dict:
        """Получить статистику активности пользователя"""
        user = await self.db.get_user(user_id)
        if not user:
            return {'error': 'Пользователь не найден'}
        
        # В реальной реализации здесь будет подсчет активности за период
        return {
            'success': True,
            'user_id': user_id,
            'period_days': period_days,
            'messages_count': user.get('messages_count', 0),
            'last_message_at': user.get('last_message_at'),
            'daily_messages': user.get('daily_messages_today', 0)
        }
    
    async def set_user_limit(self, user_id: int, chat_id: int, limit_type: str,
                            limit_value: int, period_type: str) -> Dict:
        """Установить лимит пользователю"""
        expires_at = None
        if period_type == "day":
            from datetime import timedelta
            expires_at = (datetime.now() + timedelta(days=1)).isoformat()
        
        await self.db.set_user_limit(user_id, chat_id, limit_type, limit_value, period_type, expires_at)
        
        return {
            'success': True,
            'user_id': user_id,
            'limit_type': limit_type,
            'limit_value': limit_value,
            'period_type': period_type
        }
    
    async def remove_user_limit(self, user_id: int, chat_id: int, limit_type: str) -> Dict:
        """Снять лимит с пользователя"""
        # Удалить лимит из БД
        async with self.db.conn.cursor() as cursor:
            await cursor.execute("""
                DELETE FROM user_limits 
                WHERE user_id = ? AND chat_id = ? AND limit_type = ?
            """, (user_id, chat_id, limit_type))
            await self.db.conn.commit()
        
        return {
            'success': True,
            'user_id': user_id,
            'limit_type': limit_type
        }
    
    async def apply_template(self, chat_id: int, template_name: str, user_id: int, moderator_id: int) -> Dict:
        """Применить шаблон модерации"""
        template = await self.db.get_moderation_template(chat_id, template_name)
        if not template:
            return {'error': 'Шаблон не найден'}
        
        action_type = template['action_type']
        duration = template.get('duration')
        reason = template.get('reason', 'По шаблону')
        
        if action_type == "ban":
            return await self.ban_user(user_id, chat_id, moderator_id, duration, reason)
        elif action_type == "warn":
            return await self.warn_user(user_id, chat_id, moderator_id, reason)
        elif action_type == "mute":
            return await self.mute_user(user_id, chat_id, duration, reason)
        
        return {'error': 'Неизвестный тип действия'}


