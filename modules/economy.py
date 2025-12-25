"""
Модуль экономики "Слов"
"""
from typing import Dict, Optional
from datetime import datetime, timedelta
from database.db import Database
from utils.formatters import format_economy_earn, format_balance_change
from utils.helpers import calculate_message_bonus, calculate_earn_amount
import config


class EconomyModule:
    def __init__(self, db: Database):
        self.db = db
    
    async def process_message(self, user_id: int, chat_id: int, 
                            text: str, has_media: bool = False) -> Optional[Dict]:
        """Обработать сообщение и начислить валюту"""
        # Получить пользователя
        user = await self.db.get_user(user_id)
        if not user:
            await self.db.create_user(user_id)
            user = await self.db.get_user(user_id)
        
        # Проверить интервал уникальности
        if user.get('last_message_at'):
            last_msg_time = datetime.fromisoformat(user['last_message_at'])
            time_diff = (datetime.now() - last_msg_time).total_seconds()
            
            if time_diff < config.ECONOMY_DEFAULT['unique_interval']:
                # Слишком часто - не начисляем
                return None
        
        # Получить настройки чата
        chat = await self.db.get_chat(chat_id)
        if not chat or not chat.get('economy_enabled', True):
            return None
        
        # Базовый заработок
        base_earn = config.ECONOMY_DEFAULT['base_earn']
        
        # Применить множитель уровня
        if config.ECONOMY_DEFAULT['level_multiplier']:
            level = user.get('level', 1)
            if level > 1:
                base_earn = int(base_earn * (1 + (level - 1) * 0.05))  # +5% за уровень
        
        # Рассчитать бонусы
        bonuses = calculate_message_bonus(text, has_media)
        
        # Бонус за первые сообщения дня
        daily_messages = user.get('daily_messages_today', 0)
        if daily_messages < config.ECONOMY_DEFAULT['daily_double_limit']:
            bonuses['daily'] = 1.0  # x2
        elif daily_messages < config.ECONOMY_DEFAULT['daily_double_limit'] * 2:
            bonuses['daily'] = 0.5  # x1.5
        
        # Рассчитать итоговую сумму
        total_earn = calculate_earn_amount(base_earn, bonuses)
        
        # Обновить баланс и статистику
        await self.db.add_balance(user_id, total_earn)
        await self.db.update_user(
            user_id,
            last_message_at=datetime.now().isoformat(),
            messages_count=user.get('messages_count', 0) + 1,
            daily_messages_today=daily_messages + 1
        )
        
        # Обновить опыт
        exp_gain = 1
        await self.db.update_user(
            user_id,
            experience=user.get('experience', 0) + exp_gain
        )
        
        # Проверить повышение уровня
        new_level = await self._check_level_up(user_id, user.get('experience', 0) + exp_gain)
        
        return {
            'amount': total_earn,
            'base': base_earn,
            'bonuses': bonuses,
            'new_balance': user.get('balance', 0) + total_earn,
            'level_up': new_level > user.get('level', 1)
        }
    
    async def _check_level_up(self, user_id: int, experience: int) -> int:
        """Проверить повышение уровня"""
        # Формула: уровень = sqrt(опыт / 100)
        import math
        new_level = max(1, int(math.sqrt(experience / 100)) + 1)
        
        user = await self.db.get_user(user_id)
        current_level = user.get('level', 1)
        
        if new_level > current_level:
            await self.db.update_user(user_id, level=new_level)
            return new_level
        
        return current_level
    
    async def daily_bonus(self, user_id: int, chat_id: int) -> Dict:
        """Ежедневный бонус"""
        user = await self.db.get_user(user_id)
        if not user:
            return {'error': 'Пользователь не найден'}
        
        # Проверить, не получал ли уже сегодня
        if user.get('daily_bonus_claimed'):
            return {'error': 'Бонус уже получен сегодня'}
        
        # Базовый бонус
        base_bonus = 50
        
        # Бонус за активность вчера (упрощенная версия)
        yesterday_messages = user.get('daily_messages_today', 0)
        if yesterday_messages >= 51:
            base_bonus += 200
        elif yesterday_messages >= 31:
            base_bonus += 100
        elif yesterday_messages >= 11:
            base_bonus += 50
        elif yesterday_messages >= 1:
            base_bonus += 25
        
        # Бонус за серию дней
        streak = user.get('daily_bonus_streak', 0) + 1
        if streak >= 30:
            base_bonus += 1000
        elif streak >= 14:
            base_bonus += 300
        elif streak >= 7:
            base_bonus += 150
        elif streak >= 3:
            base_bonus += 50
        
        # Начислить бонус
        await self.db.add_balance(user_id, base_bonus)
        await self.db.update_user(
            user_id,
            daily_bonus_claimed=True,
            daily_bonus_streak=streak,
            daily_messages_today=0  # Сброс счетчика
        )
        
        return {
            'amount': base_bonus,
            'streak': streak,
            'new_balance': user.get('balance', 0) + base_bonus
        }
    
    async def transfer(self, from_user_id: int, to_user_id: int, amount: int) -> Dict:
        """Перевод валюты"""
        # Проверить баланс
        from_user = await self.db.get_user(from_user_id)
        if not from_user or from_user.get('balance', 0) < amount:
            return {'error': 'Недостаточно средств'}
        
        # Перевести
        success = await self.db.subtract_balance(from_user_id, amount)
        if not success:
            return {'error': 'Ошибка при переводе'}
        
        await self.db.add_balance(to_user_id, amount)
        
        return {
            'success': True,
            'amount': amount,
            'from_balance': from_user.get('balance', 0) - amount,
            'to_balance': (await self.db.get_user(to_user_id)).get('balance', 0)
        }
    
    async def get_balance(self, user_id: int) -> int:
        """Получить баланс пользователя"""
        user = await self.db.get_user(user_id)
        return user.get('balance', 0) if user else 0

    async def reward_user(self, from_user_id: int, to_user_id: int, amount: int,
                         reason: str = "Награда") -> Dict:
        """Наградить пользователя"""
        if from_user_id == to_user_id:
            return {'error': 'Нельзя наградить самого себя'}
        
        from_user = await self.db.get_user(from_user_id)
        if not from_user or from_user.get('balance', 0) < amount:
            return {'error': 'Недостаточно средств'}
        
        if amount < 10:
            return {'error': 'Минимальная сумма награды: 10 Слов'}
        
        # Перевести средства
        await self.db.subtract_balance(from_user_id, amount)
        await self.db.add_balance(to_user_id, amount)
        
        return {
            'success': True,
            'amount': amount,
            'from_balance': from_user.get('balance', 0) - amount,
            'to_balance': (await self.db.get_user(to_user_id)).get('balance', 0),
            'reason': reason
        }

    async def weekly_bonus(self, chat_id: int) -> Dict:
        """Еженедельный бонус для топ-10 активных"""
        week_ago = (datetime.now() - timedelta(days=7)).isoformat()
        
        async with self.db.conn.cursor() as cursor:
            # Получить топ пользователей по сообщениям (используем счетчик из users)
            await cursor.execute("""
                SELECT user_id, messages_count, username, first_name
                FROM users
                WHERE user_id IN (
                    SELECT DISTINCT user_id FROM warns WHERE chat_id = ?
                    UNION
                    SELECT DISTINCT user_id FROM achievements WHERE chat_id = ?
                )
                ORDER BY messages_count DESC
                LIMIT 10
            """, (chat_id, chat_id))
            rows = await cursor.fetchall()
            
            if not rows:
                return {
                    'success': True,
                    'message': 'Недостаточно активности для расчета бонусов',
                    'awards': []
                }
            
            # Награды по местам
            awards = [
                5000,   # 1 место
                3000,   # 2 место
                2000,   # 3 место
                1500,   # 4 место
                1200,   # 5 место
                1000,   # 6 место
                800,    # 7 место
                600,    # 8 место
                500,    # 9 место
                500     # 10 место
            ]
            
            awarded_users = []
            for idx, row in enumerate(rows[:10]):
                user_id = row['user_id']
                reward = awards[idx] if idx < len(awards) else 500
                await self.db.add_balance(user_id, reward)
                awarded_users.append({
                    'user_id': user_id,
                    'position': idx + 1,
                    'reward': reward,
                    'messages': row['messages_count'] or 0
                })
            
            return {
                'success': True,
                'message': f'Еженедельные бонусы распределены между {len(awarded_users)} участниками',
                'awards': awarded_users
            }

    async def get_top_users(self, chat_id: int, top_type: str = "messages", limit: int = 10) -> Dict:
        """Получить топ пользователей"""
        async with self.db.conn.cursor() as cursor:
            if top_type == "messages":
                # Топ по сообщениям (считаем из message_log для конкретного чата)
                await cursor.execute("""
                    SELECT 
                        u.user_id,
                        COALESCE(COUNT(ml.log_id), 0) as value,
                        u.username,
                        u.first_name
                    FROM users u
                    LEFT JOIN message_log ml ON u.user_id = ml.user_id AND ml.chat_id = ?
                    WHERE u.user_id IN (
                        SELECT DISTINCT user_id FROM warns WHERE chat_id = ?
                        UNION
                        SELECT DISTINCT user_id FROM achievements WHERE chat_id = ?
                        UNION
                        SELECT DISTINCT user_id FROM message_log WHERE chat_id = ?
                    )
                    GROUP BY u.user_id, u.username, u.first_name
                    ORDER BY value DESC
                    LIMIT ?
                """, (chat_id, chat_id, chat_id, chat_id, limit))
            elif top_type == "слова" or top_type == "balance":
                # Топ по балансу (словам)
                await cursor.execute("""
                    SELECT user_id, balance as value, username, first_name
                    FROM users
                    WHERE user_id IN (
                        SELECT DISTINCT user_id FROM warns WHERE chat_id = ?
                        UNION
                        SELECT DISTINCT user_id FROM achievements WHERE chat_id = ?
                        UNION
                        SELECT DISTINCT user_id FROM message_log WHERE chat_id = ?
                    )
                    ORDER BY balance DESC
                    LIMIT ?
                """, (chat_id, chat_id, chat_id, limit))
            elif top_type == "репутация" or top_type == "reputation":
                # Топ по репутации
                await cursor.execute("""
                    SELECT user_id, reputation as value, username, first_name
                    FROM users
                    WHERE user_id IN (
                        SELECT DISTINCT user_id FROM warns WHERE chat_id = ?
                        UNION
                        SELECT DISTINCT user_id FROM achievements WHERE chat_id = ?
                        UNION
                        SELECT DISTINCT user_id FROM message_log WHERE chat_id = ?
                    )
                    ORDER BY reputation DESC
                    LIMIT ?
                """, (chat_id, chat_id, chat_id, limit))
            else:
                # По умолчанию - по сообщениям (считаем из message_log для конкретного чата)
                await cursor.execute("""
                    SELECT 
                        u.user_id,
                        COALESCE(COUNT(ml.log_id), 0) as value,
                        u.username,
                        u.first_name
                    FROM users u
                    LEFT JOIN message_log ml ON u.user_id = ml.user_id AND ml.chat_id = ?
                    WHERE u.user_id IN (
                        SELECT DISTINCT user_id FROM warns WHERE chat_id = ?
                        UNION
                        SELECT DISTINCT user_id FROM achievements WHERE chat_id = ?
                        UNION
                        SELECT DISTINCT user_id FROM message_log WHERE chat_id = ?
                    )
                    GROUP BY u.user_id, u.username, u.first_name
                    ORDER BY value DESC
                    LIMIT ?
                """, (chat_id, chat_id, chat_id, chat_id, limit))
            
            rows = await cursor.fetchall()
            users = []
            for idx, row in enumerate(rows):
                users.append({
                    'position': idx + 1,
                    'user_id': row['user_id'],
                    'value': row['value'],
                    'username': row['username'] or row['first_name'] or f"user_{row['user_id']}"
                })
            
            return {
                'success': True,
                'top_type': top_type,
                'users': users
            }
    
    async def mark_best_answer(self, question_author_id: int, answer_author_id: int, 
                               amount: int, chat_id: int) -> Dict:
        """Отметить лучший ответ на вопрос (!решить)"""
        if question_author_id == answer_author_id:
            return {'error': 'Нельзя отметить свой ответ как лучший'}
        
        question_author = await self.db.get_user(question_author_id)
        if not question_author or question_author.get('balance', 0) < amount:
            return {'error': 'Недостаточно средств для награды'}
        
        if amount < 10:
            return {'error': 'Минимальная сумма награды: 10 Слов'}
        
        # Перевести средства
        await self.db.subtract_balance(question_author_id, amount)
        await self.db.add_balance(answer_author_id, amount)
        
        return {
            'success': True,
            'amount': amount,
            'answer_author_id': answer_author_id,
            'new_balance': (await self.db.get_user(answer_author_id)).get('balance', 0)
        }
    
    async def get_hourly_activity_graph(self, chat_id: int, days: int = 7) -> Dict:
        """Получить график активности по часам (00:00 - 23:59)"""
        from datetime import datetime, timedelta
        
        # Получить данные за последние N дней
        date_from = (datetime.now() - timedelta(days=days)).date().isoformat()
        
        async with self.db.conn.cursor() as cursor:
            await cursor.execute("""
                SELECT hour, COUNT(*) as count
                FROM message_log
                WHERE chat_id = ? AND date >= ?
                GROUP BY hour
                ORDER BY hour
            """, (chat_id, date_from))
            rows = await cursor.fetchall()
            
            # Создать словарь с данными по часам
            hourly_data = {hour: 0 for hour in range(24)}
            for row in rows:
                hour = dict(row)['hour']
                count = dict(row)['count']
                hourly_data[hour] = count
            
            # Найти максимум для масштабирования
            max_count = max(hourly_data.values()) if hourly_data.values() else 1
            
            # Создать текстовую диаграмму
            graph_lines = []
            graph_lines.append("📊 Активность по часам (последние {} дней):\n".format(days))
            graph_lines.append("━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━")
            
            # Создать столбчатую диаграмму
            bar_length = 40  # Максимальная длина столбца
            
            for hour in range(24):
                count = hourly_data[hour]
                # Масштабировать длину столбца
                bar_size = int((count / max_count) * bar_length) if max_count > 0 else 0
                bar = "█" * bar_size
                
                hour_str = f"{hour:02d}:00"
                count_str = str(count)
                
                graph_lines.append(f"{hour_str} │{bar} {count_str}")
            
            graph_lines.append("━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━")
            total = sum(hourly_data.values())
            graph_lines.append(f"📈 Всего сообщений: {total}")
            
            if total > 0:
                max_hour = max(hourly_data, key=hourly_data.get)
                max_count = hourly_data[max_hour]
                graph_lines.append(f"⏰ Самый активный час: {max_hour:02d}:00 ({max_count} сообщ.)")
            else:
                graph_lines.append("⏰ Данных пока недостаточно")
            
            return {
                'success': True,
                'graph_text': '\n'.join(graph_lines),
                'hourly_data': hourly_data,
                'total_messages': total,
                'max_hour': max(hourly_data, key=hourly_data.get) if total > 0 else 0
            }


