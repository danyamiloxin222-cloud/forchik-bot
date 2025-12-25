"""
Модуль реферальной системы
"""
from typing import Dict, Optional, List
from datetime import datetime
from database.db import Database


class ReferralsModule:
    def __init__(self, db: Database):
        self.db = db
    
    async def get_referral_link(self, user_id: int, chat_id: int) -> Dict:
        """Получить реферальную ссылку"""
        # Создать или получить реферальный код
        async with self.db.conn.cursor() as cursor:
            await cursor.execute("""
                SELECT * FROM referrals 
                WHERE referrer_id = ? AND chat_id = ?
            """, (user_id, chat_id))
            row = await cursor.fetchone()
            
            if not row:
                # Создать новый реферальный код
                referral_code = f"REF{user_id}{chat_id}"
                await cursor.execute("""
                    INSERT INTO referrals (chat_id, referrer_id, referral_code, created_at)
                    VALUES (?, ?, ?, ?)
                """, (chat_id, user_id, referral_code, datetime.now().isoformat()))
                await self.db.conn.commit()
            else:
                referral_code = dict(row).get('referral_code', f"REF{user_id}{chat_id}")
        
        return {
            'success': True,
            'referral_code': referral_code,
            'link': f"https://t.me/your_bot?start={referral_code}"
        }
    
    async def register_referral(self, user_id: int, referral_code: str, chat_id: int) -> Dict:
        """Зарегистрировать реферала"""
        # Найти реферера по коду
        async with self.db.conn.cursor() as cursor:
            await cursor.execute("""
                SELECT * FROM referrals 
                WHERE referral_code = ? AND chat_id = ?
            """, (referral_code, chat_id))
            row = await cursor.fetchone()
            
            if not row:
                return {'error': 'Неверный реферальный код'}
            
            referral = dict(row)
            referrer_id = referral.get('referrer_id')
            
            if referrer_id == user_id:
                return {'error': 'Нельзя использовать свою реферальную ссылку'}
            
            # Проверить, не зарегистрирован ли уже
            await cursor.execute("""
                SELECT * FROM referrals 
                WHERE referred_id = ? AND chat_id = ?
            """, (user_id, chat_id))
            existing = await cursor.fetchone()
            if existing:
                return {'error': 'Вы уже зарегистрированы по реферальной ссылке'}
            
            # Зарегистрировать
            await cursor.execute("""
                UPDATE referrals 
                SET referred_id = ?, registered_at = ?
                WHERE referral_code = ?
            """, (user_id, datetime.now().isoformat(), referral_code))
            await self.db.conn.commit()
            
            # Наградить реферера
            reward = 500  # Базовая награда
            await self.db.add_balance(referrer_id, reward)
            
            return {
                'success': True,
                'referrer_id': referrer_id,
                'reward': reward,
                'message': f'Реферал зарегистрирован! Реферер получил {reward} Слов'
            }
    
    async def get_referral_stats(self, user_id: int, chat_id: int) -> Dict:
        """Получить статистику рефералов"""
        async with self.db.conn.cursor() as cursor:
            await cursor.execute("""
                SELECT COUNT(*) as count FROM referrals 
                WHERE referrer_id = ? AND chat_id = ? AND referred_id IS NOT NULL
            """, (user_id, chat_id))
            row = await cursor.fetchone()
            count = dict(row).get('count', 0)
        
        return {
            'success': True,
            'referrals_count': count,
            'user_id': user_id
        }


