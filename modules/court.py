"""
Модуль народного суда (голосование за бан)
"""
from typing import Dict, Optional, List
from datetime import datetime, timedelta
from database.db import Database
from utils.helpers import parse_duration


class CourtModule:
    def __init__(self, db: Database):
        self.db = db
    
    async def create_vote(self, chat_id: int, target_user_id: int, reason: str,
                         creator_id: int, duration_minutes: int = 15, quorum: int = 10,
                         min_reputation: int = 10, min_time_in_chat_days: int = 7,
                         auto_ban_enabled: bool = False) -> Dict:
        """Создать голосование за бан"""
        vote_id = await self.db.create_court_vote(
            chat_id, target_user_id, reason, duration_minutes, quorum,
            min_reputation, min_time_in_chat_days, auto_ban_enabled
        )
        
        return {
            'success': True,
            'vote_id': vote_id,
            'target_user_id': target_user_id,
            'reason': reason,
            'duration_minutes': duration_minutes,
            'quorum': quorum
        }
    
    async def vote(self, vote_id: int, voter_id: int, vote_type: str) -> Dict:
        """Проголосовать"""
        vote = await self.db.get_court_vote(vote_id)
        if not vote:
            return {'error': 'Голосование не найдено'}
        
        if vote['status'] != 'active':
            return {'error': 'Голосование завершено'}
        
        # Проверить время
        expires_at = datetime.fromisoformat(vote['expires_at'])
        if datetime.now() > expires_at:
            return {'error': 'Время голосования истекло'}
        
        # Проверить требования к голосующему
        voter = await self.db.get_user(voter_id)
        if not voter:
            return {'error': 'Пользователь не найден'}
        
        # Проверить минимальную репутацию
        if voter.get('reputation', 0) < vote['min_reputation']:
            return {'error': f'Недостаточно репутации (требуется {vote["min_reputation"]})'}
        
        # Рассчитать вес голоса (на основе репутации)
        weight = max(1, voter.get('reputation', 0) // 10)
        
        await self.db.add_court_vote(vote_id, voter_id, vote_type, weight)
        
        return {
            'success': True,
            'vote_id': vote_id,
            'vote_type': vote_type,
            'weight': weight
        }
    
    async def get_vote_results(self, vote_id: int) -> Dict:
        """Получить результаты голосования"""
        vote = await self.db.get_court_vote(vote_id)
        if not vote:
            return {'error': 'Голосование не найдено'}
        
        votes = await self.db.get_court_vote_votes(vote_id)
        
        ban_votes = sum(v['weight'] for v in votes if v['vote_type'] == 'ban')
        against_votes = sum(v['weight'] for v in votes if v['vote_type'] == 'against')
        total_votes = len(votes)
        total_weight = ban_votes + against_votes
        
        return {
            'success': True,
            'vote_id': vote_id,
            'ban_votes': ban_votes,
            'against_votes': against_votes,
            'total_votes': total_votes,
            'total_weight': total_weight,
            'quorum': vote['quorum'],
            'quorum_reached': total_votes >= vote['quorum'],
            'ban_wins': ban_votes > against_votes
        }
    
    async def update_settings(self, chat_id: int, setting_key: str, setting_value: any) -> Dict:
        """Обновить настройки суда"""
        # Настройки хранятся в settings чата
        chat = await self.db.get_chat(chat_id)
        if not chat:
            return {'error': 'Чат не найден'}
        
        import json
        settings = chat.get('settings', {})
        if isinstance(settings, str):
            try:
                settings = json.loads(settings)
            except:
                settings = {}
        
        court_settings = settings.get('court', {})
        court_settings[setting_key] = setting_value
        settings['court'] = court_settings
        
        await self.db.update_chat(chat_id, settings=json.dumps(settings))
        
        return {
            'success': True,
            'setting_key': setting_key,
            'setting_value': setting_value
        }


