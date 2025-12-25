"""
Модуль игр (дуэли, кубы, розыгрыши)
"""
from typing import Dict, Optional
from datetime import datetime
import random
from database.db import Database


class GamesModule:
    def __init__(self, db: Database):
        self.db = db
    
    async def create_duel(self, challenger_id: int, opponent_id: int, 
                        chat_id: int, bet: int, duel_type: str = "random") -> Dict:
        """Создать дуэль"""
        if challenger_id == opponent_id:
            return {'error': 'Нельзя вызвать самого себя'}
        
        # Проверить баланс
        challenger = await self.db.get_user(challenger_id)
        if not challenger or challenger.get('balance', 0) < bet:
            return {'error': 'Недостаточно средств'}
        
        opponent = await self.db.get_user(opponent_id)
        if not opponent or opponent.get('balance', 0) < bet:
            return {'error': 'У противника недостаточно средств'}
        
        # Заблокировать ставки
        await self.db.subtract_balance(challenger_id, bet)
        await self.db.subtract_balance(opponent_id, bet)
        
        # Создать дуэль в БД
        duel_id = await self.db.create_duel(chat_id, challenger_id, opponent_id, bet, duel_type)
        
        return {
            'success': True,
            'duel_id': duel_id,
            'challenger_id': challenger_id,
            'opponent_id': opponent_id,
            'bet': bet,
            'type': duel_type
        }
    
    async def process_duel(self, duel_id: int, result: str = None) -> Dict:
        """Обработать дуэль (определить победителя)"""
        # В реальной реализации здесь будет логика игры
        # Упрощенная версия - случайный выбор
        winner_id = random.choice([1, 2])  # Заглушка
        
        return {
            'success': True,
            'winner_id': winner_id,
            'prize': 0  # Будет рассчитано
        }
    
    async def roll_dice(self, user_id: int, bet: int) -> Dict:
        """Игра в кубы"""
        # Проверить баланс
        user = await self.db.get_user(user_id)
        if not user or user.get('balance', 0) < bet:
            return {'error': 'Недостаточно средств'}
        
        # Заблокировать ставку
        await self.db.subtract_balance(user_id, bet)
        
        # Бросок кубиков
        user_roll = random.randint(1, 6)
        bot_roll = random.randint(1, 6)
        
        if user_roll > bot_roll:
            # Победа
            win_amount = bet * 2
            await self.db.add_balance(user_id, win_amount)
            result = 'win'
            message = f"🎲 Вы: {user_roll} 🆚 Бот: {bot_roll}\n✅ Победа! +{win_amount} Слов"
        elif user_roll < bot_roll:
            # Проигрыш
            result = 'lose'
            message = f"🎲 Вы: {user_roll} 🆚 Бот: {bot_roll}\n❌ Проигрыш! -{bet} Слов"
        else:
            # Ничья - возврат ставки
            await self.db.add_balance(user_id, bet)
            result = 'draw'
            message = f"🎲 Вы: {user_roll} 🆚 Бот: {bot_roll}\n🤝 Ничья! Ставка возвращена"
        
        return {
            'success': True,
            'result': result,
            'user_roll': user_roll,
            'bot_roll': bot_roll,
            'message': message
        }
    
    async def create_raffle(self, creator_id: int, chat_id: int, 
                           prize: str, duration_minutes: int = 60) -> Dict:
        """Создать розыгрыш"""
        # В реальной реализации здесь будет создание розыгрыша в БД
        expires_at = (datetime.now().timestamp() + duration_minutes * 60)
        
        return {
            'success': True,
            'raffle_id': 1,  # Заглушка
            'prize': prize,
            'expires_at': expires_at
        }
    
    async def create_duel_rps(self, challenger_id: int, opponent_id: int,
                              chat_id: int, bet: int) -> Dict:
        """Создать дуэль камень-ножницы-бумага"""
        return await self.create_duel(challenger_id, opponent_id, chat_id, bet, "rps")
    
    async def create_duel_quiz(self, challenger_id: int, opponent_id: int,
                               chat_id: int, bet: int, topic: str = None) -> Dict:
        """Создать дуэль-викторину"""
        return await self.create_duel(challenger_id, opponent_id, chat_id, bet, "quiz")
    
    async def create_duel_reaction(self, challenger_id: int, opponent_id: int,
                                   chat_id: int, bet: int) -> Dict:
        """Создать дуэль на скорость реакции"""
        return await self.create_duel(challenger_id, opponent_id, chat_id, bet, "reaction")
    
    async def create_duel_math(self, challenger_id: int, opponent_id: int,
                               chat_id: int, bet: int) -> Dict:
        """Создать дуэль-математику"""
        return await self.create_duel(challenger_id, opponent_id, chat_id, bet, "math")
    
    async def get_duel_stats(self, user_id: int, chat_id: int) -> Dict:
        """Получить статистику дуэлей"""
        # В реальной реализации - запрос к БД
        return {
            'success': True,
            'wins': 0,
            'losses': 0,
            'draws': 0,
            'total_earned': 0
        }
    
    async def create_tournament(self, creator_id: int, chat_id: int,
                               name: str, prize_pool: int, entry_fee: int) -> Dict:
        """Создать турнир"""
        # Проверить баланс для призового фонда
        creator = await self.db.get_user(creator_id)
        if not creator or creator.get('balance', 0) < prize_pool:
            return {'error': 'Недостаточно средств для призового фонда'}
        
        await self.db.subtract_balance(creator_id, prize_pool)
        
        # Создать турнир в БД
        async with self.db.conn.cursor() as cursor:
            await cursor.execute("""
                INSERT INTO tournaments (chat_id, creator_id, name, prize_pool, entry_fee, status, created_at)
                VALUES (?, ?, ?, ?, ?, 'registration', ?)
            """, (chat_id, creator_id, name, prize_pool, entry_fee, datetime.now().isoformat()))
            await self.db.conn.commit()
            tournament_id = cursor.lastrowid
        
        return {
            'success': True,
            'tournament_id': tournament_id,
            'name': name,
            'prize_pool': prize_pool,
            'entry_fee': entry_fee
        }
    
    async def join_tournament(self, user_id: int, tournament_id: int) -> Dict:
        """Присоединиться к турниру"""
        # Получить турнир
        async with self.db.conn.cursor() as cursor:
            await cursor.execute("SELECT * FROM tournaments WHERE tournament_id = ?", (tournament_id,))
            row = await cursor.fetchone()
            if not row:
                return {'error': 'Турнир не найден'}
            
            tournament = dict(row)
            if tournament['status'] != 'registration':
                return {'error': 'Регистрация закрыта'}
            
            entry_fee = tournament['entry_fee']
            user = await self.db.get_user(user_id)
            if not user or user.get('balance', 0) < entry_fee:
                return {'error': f'Недостаточно средств для участия (требуется {entry_fee} Слов)'}
            
            # Проверить, не участвует ли уже
            await cursor.execute("""
                SELECT * FROM tournament_participants 
                WHERE tournament_id = ? AND user_id = ?
            """, (tournament_id, user_id))
            if await cursor.fetchone():
                return {'error': 'Вы уже участвуете в этом турнире'}
            
            # Взнос
            await self.db.subtract_balance(user_id, entry_fee)
            await self.db.conn.commit()
            
            # Добавить участника
            await cursor.execute("""
                INSERT INTO tournament_participants (tournament_id, user_id, joined_at)
                VALUES (?, ?, ?)
            """, (tournament_id, user_id, datetime.now().isoformat()))
            await self.db.conn.commit()
        
        return {
            'success': True,
            'tournament_id': tournament_id,
            'entry_fee': entry_fee
        }


