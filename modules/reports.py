"""
Расширенный модуль репортов
"""
from typing import Dict, Optional, List
from datetime import datetime
from database.db import Database
from modules.moderation import ModerationModule


class ReportsModule:
    def __init__(self, db: Database, moderation: ModerationModule):
        self.db = db
        self.moderation = moderation
    
    async def get_pending_reports(self, chat_id: int) -> Dict:
        """Получить очередь репортов"""
        reports = await self.db.get_pending_reports(chat_id)
        return {
            'success': True,
            'reports': reports,
            'count': len(reports)
        }
    
    async def review_report(self, report_id: int, moderator_id: int, action: str = "review") -> Dict:
        """Разобрать репорт"""
        # Получить репорт
        async with self.db.conn.cursor() as cursor:
            await cursor.execute("SELECT * FROM reports WHERE report_id = ?", (report_id,))
            row = await cursor.fetchone()
            if not row:
                return {'error': 'Репорт не найден'}
            
            report = dict(row)
        
        if report['status'] != 'pending':
            return {'error': 'Репорт уже обработан'}
        
        # Обновить статус
        await self.db.resolve_report(report_id, moderator_id)
        
        return {
            'success': True,
            'report_id': report_id,
            'action': action,
            'reported_user_id': report['reported_user_id'],
            'reason': report['reason']
        }
    
    async def punish_and_close(self, report_id: int, moderator_id: int,
                              punishment_type: str, punishment_data: Dict) -> Dict:
        """Наказать пользователя и закрыть репорт"""
        # Получить репорт
        async with self.db.conn.cursor() as cursor:
            await cursor.execute("SELECT * FROM reports WHERE report_id = ?", (report_id,))
            row = await cursor.fetchone()
            if not row:
                return {'error': 'Репорт не найден'}
            
            report = dict(row)
        
        reported_user_id = report['reported_user_id']
        chat_id = report['chat_id']
        
        # Применить наказание
        if punishment_type == "warn":
            await self.moderation.warn_user(
                reported_user_id, chat_id, moderator_id,
                f"По репорту #{report_id}: {punishment_data.get('reason', report['reason'])}"
            )
        elif punishment_type == "ban":
            await self.moderation.ban_user(
                reported_user_id, chat_id, moderator_id,
                punishment_data.get('duration'),
                f"По репорту #{report_id}: {punishment_data.get('reason', report['reason'])}"
            )
        elif punishment_type == "mute":
            await self.moderation.mute_user(
                reported_user_id, chat_id,
                punishment_data.get('duration', '1ч'),
                f"По репорту #{report_id}: {punishment_data.get('reason', report['reason'])}"
            )
        
        # Закрыть репорт
        await self.db.resolve_report(report_id, moderator_id)
        
        return {
            'success': True,
            'report_id': report_id,
            'punishment_type': punishment_type,
            'reported_user_id': reported_user_id
        }


