"""
Модуль VIP-статуса
"""
from typing import Dict, Optional
from datetime import datetime, timedelta
from database.db import Database


class VIPModule:
    def __init__(self, db: Database, settings_module=None):
        self.db = db
        self.settings_module = settings_module
    
    # Стоимость VIP по умолчанию
    VIP_PRICES = {
        7: 25000,   # 7 дней
        30: 100000,  # 30 дней
        90: 250000   # 90 дней
    }
    
    async def purchase_vip(self, user_id: int, days: int, chat_id: int = 0) -> Dict:
        """Купить VIP-статус"""
        if days not in self.VIP_PRICES:
            return {'error': f'Неверное количество дней. Доступно: {", ".join(map(str, self.VIP_PRICES.keys()))}'}
        
        # Получаем цену из настроек, если доступен модуль настроек
        price = self.VIP_PRICES[days]
        if self.settings_module:
            try:
                custom_price = await self.settings_module.get_command_price(f'vip_purchase_{days}', chat_id)
                if custom_price is not None:
                    price = custom_price
            except Exception:
                pass  # Используем цену по умолчанию при ошибке
        
        # Проверить баланс
        user = await self.db.get_user(user_id)
        if not user:
            return {'error': 'Пользователь не найден'}
        
        balance = user.get('balance', 0)
        if balance < price:
            return {'error': f'Недостаточно средств. Требуется: {price} Слов'}
        
        # Списать средства
        await self.db.subtract_balance(user_id, price)
        
        # Обновить VIP статус
        current_vip_until = user.get('vip_until')
        if current_vip_until:
            current_date = datetime.fromisoformat(current_vip_until)
            if current_date > datetime.now():
                # Продлить существующий VIP
                new_vip_until = current_date + timedelta(days=days)
            else:
                # Начать новый период
                new_vip_until = datetime.now() + timedelta(days=days)
        else:
            # Первая покупка
            new_vip_until = datetime.now() + timedelta(days=days)
        
        await self.db.update_user(user_id, vip_until=new_vip_until.isoformat())
        
        return {
            'success': True,
            'days': days,
            'price': price,
            'vip_until': new_vip_until.isoformat(),
            'new_balance': balance - price
        }
    
    async def check_vip_status(self, user_id: int) -> Dict:
        """Проверить VIP статус"""
        user = await self.db.get_user(user_id)
        if not user:
            return {'is_vip': False}
        
        vip_until = user.get('vip_until')
        if not vip_until:
            return {'is_vip': False}
        
        vip_date = datetime.fromisoformat(vip_until)
        is_vip = vip_date > datetime.now()
        
        return {
            'is_vip': is_vip,
            'vip_until': vip_until,
            'days_left': (vip_date - datetime.now()).days if is_vip else 0
        }
    
    async def calculate_earn_multiplier(self, user_id: int, chat_id: int = 0) -> float:
        """Рассчитать множитель заработка для VIP"""
        vip_status = await self.check_vip_status(user_id)
        if vip_status['is_vip']:
            # Получаем множитель из настроек, если доступен модуль настроек
            multiplier = 1.2  # По умолчанию +20%
            if self.settings_module:
                try:
                    benefits = await self.settings_module.get_vip_benefits(chat_id)
                    multiplier = benefits.get('earn_multiplier', 1.2)
                except Exception:
                    pass
            return multiplier
        return 1.0

