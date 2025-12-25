"""
Модуль бизнеса и недвижимости
"""
from typing import Dict, Optional, List
from datetime import datetime, timedelta
from database.db import Database


class BusinessModule:
    def __init__(self, db: Database):
        self.db = db
    
    async def buy_business(self, user_id: int, chat_id: int, business_type: str) -> Dict:
        """Купить бизнес"""
        # Стоимость бизнеса
        costs = {
            "кафе": 50000,
            "магазин": 75000,
            "офис": 100000,
            "ресторан": 150000,
            "завод": 500000
        }
        
        if business_type.lower() not in costs:
            return {'error': f'Неизвестный тип бизнеса. Доступны: {", ".join(costs.keys())}'}
        
        cost = costs[business_type.lower()]
        
        user = await self.db.get_user(user_id)
        if not user or user.get('balance', 0) < cost:
            return {'error': f'Недостаточно средств (требуется {cost} Слов)'}
        
        # Проверить, не владеет ли уже бизнесом
        async with self.db.conn.cursor() as cursor:
            await cursor.execute("""
                SELECT * FROM businesses 
                WHERE user_id = ? AND chat_id = ? AND status = 'active'
            """, (user_id, chat_id))
            existing = await cursor.fetchone()
            if existing:
                return {'error': 'Вы уже владеете бизнесом'}
        
        # Списывать средства
        await self.db.subtract_balance(user_id, cost)
        
        # Создать бизнес
        business_id = await self.db.create_business(chat_id, user_id, business_type.lower(), 1)
        
        # Доходы по типам
        daily_income = {
            "кафе": 100,
            "магазин": 150,
            "офис": 200,
            "ресторан": 300,
            "завод": 1000
        }
        
        return {
            'success': True,
            'business_id': business_id,
            'business_type': business_type,
            'level': 1,
            'daily_income': daily_income.get(business_type.lower(), 0),
            'cost': cost
        }
    
    async def upgrade_business(self, user_id: int, chat_id: int, business_id: int) -> Dict:
        """Улучшить бизнес"""
        business = await self.db.get_business(business_id)
        if not business:
            return {'error': 'Бизнес не найден'}
        
        if business['user_id'] != user_id:
            return {'error': 'Вы не владеете этим бизнесом'}
        
        current_level = business.get('level', 1)
        if current_level >= 4:
            return {'error': 'Максимальный уровень достигнут'}
        
        # Стоимость улучшения
        base_cost = business.get('purchase_cost', 50000)
        upgrade_cost = int(base_cost * (0.5 * current_level))
        
        user = await self.db.get_user(user_id)
        if not user or user.get('balance', 0) < upgrade_cost:
            return {'error': f'Недостаточно средств (требуется {upgrade_cost} Слов)'}
        
        await self.db.subtract_balance(user_id, upgrade_cost)
        await self.db.upgrade_business(business_id, current_level + 1)
        
        return {
            'success': True,
            'business_id': business_id,
            'new_level': current_level + 1,
            'upgrade_cost': upgrade_cost
        }
    
    async def collect_income(self, user_id: int, chat_id: int, business_id: int) -> Dict:
        """Собрать доход с бизнеса"""
        business = await self.db.get_business(business_id)
        if not business:
            return {'error': 'Бизнес не найден'}
        
        if business['user_id'] != user_id:
            return {'error': 'Вы не владеете этим бизнесом'}
        
        # Проверить, когда последний раз собирали доход
        last_collected = business.get('last_income_collected')
        if last_collected:
            last_collected_dt = datetime.fromisoformat(last_collected)
            if datetime.now() - last_collected_dt < timedelta(days=1):
                hours_left = 24 - (datetime.now() - last_collected_dt).total_seconds() / 3600
                return {'error': f'Доход можно собирать раз в день. Осталось: {int(hours_left)} часов'}
        
        # Рассчитать доход
        base_income = business.get('daily_income', 100)
        level = business.get('level', 1)
        income = int(base_income * level)
        
        await self.db.add_balance(user_id, income)
        await self.db.update_business_last_collected(business_id)
        
        return {
            'success': True,
            'income': income,
            'business_type': business.get('business_type', ''),
            'level': level
        }
    
    async def get_user_businesses(self, user_id: int, chat_id: int) -> List[Dict]:
        """Получить бизнесы пользователя"""
        async with self.db.conn.cursor() as cursor:
            await cursor.execute("""
                SELECT * FROM businesses 
                WHERE user_id = ? AND chat_id = ? AND status = 'active'
            """, (user_id, chat_id))
            rows = await cursor.fetchall()
            return [dict(row) for row in rows]


