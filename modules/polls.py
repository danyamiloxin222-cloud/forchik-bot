"""
Модуль опросов
"""
from typing import Dict, Optional, List
from datetime import datetime
from database.db import Database


class PollsModule:
    def __init__(self, db: Database):
        self.db = db
    
    async def create_poll(self, chat_id: int, creator_id: int, question: str,
                         options: List[str], cost: int = 0, min_reputation: int = 0) -> Dict:
        """Создать опрос"""
        # Проверить стоимость
        if cost > 0:
            creator = await self.db.get_user(creator_id)
            if not creator or creator.get('balance', 0) < cost:
                return {'error': 'Недостаточно средств'}
            await self.db.subtract_balance(creator_id, cost)
        
        options_str = "|".join(options)
        poll_id = await self.db.create_poll(
            chat_id, creator_id, question, options_str, cost, min_reputation
        )
        
        return {
            'success': True,
            'poll_id': poll_id,
            'question': question,
            'options': options,
            'cost': cost
        }
    
    async def vote(self, poll_id: int, user_id: int, option_index: int) -> Dict:
        """Проголосовать в опросе"""
        poll = await self.db.get_poll(poll_id)
        if not poll:
            return {'error': 'Опрос не найден'}
        
        if poll['status'] != 'active':
            return {'error': 'Опрос завершен'}
        
        # Проверить минимальную репутацию
        user = await self.db.get_user(user_id)
        if not user:
            return {'error': 'Пользователь не найден'}
        
        if user.get('reputation', 0) < poll['min_reputation']:
            return {'error': f'Недостаточно репутации (требуется {poll["min_reputation"]})'}
        
        # Проверить количество опций
        options = poll['options'].split('|')
        if option_index < 0 or option_index >= len(options):
            return {'error': 'Неверный вариант ответа'}
        
        await self.db.add_poll_vote(poll_id, user_id, option_index)
        
        return {
            'success': True,
            'poll_id': poll_id,
            'option_index': option_index,
            'option': options[option_index]
        }
    
    async def get_results(self, poll_id: int) -> Dict:
        """Получить результаты опроса"""
        poll = await self.db.get_poll(poll_id)
        if not poll:
            return {'error': 'Опрос не найден'}
        
        votes = await self.db.get_poll_votes(poll_id)
        options = poll['options'].split('|')
        
        results = {}
        for i, option in enumerate(options):
            results[i] = {
                'option': option,
                'votes': len([v for v in votes if v['option_index'] == i])
            }
        
        return {
            'success': True,
            'poll_id': poll_id,
            'question': poll['question'],
            'results': results,
            'total_votes': len(votes)
        }


