"""
Модуль социальных функций (отношения, браки, кланы)
"""
from typing import Dict, Optional, List
from datetime import datetime, timedelta
from database.db import Database


class SocialModule:
    def __init__(self, db: Database):
        self.db = db
    
    async def create_relationship(self, user1_id: int, user2_id: int, 
                                chat_id: int, rel_type: str = "friend") -> Dict:
        """Создать отношения"""
        if user1_id == user2_id:
            return {'error': 'Нельзя создать отношения с самим собой'}
        
        # Проверить, не существуют ли уже отношения
        # В реальной реализации здесь будет проверка в БД
        
        rel_id = await self.db.create_relationship(user1_id, user2_id, chat_id, rel_type)
        
        return {
            'success': True,
            'relationship_id': rel_id,
            'user1_id': user1_id,
            'user2_id': user2_id,
            'type': rel_type
        }
    
    async def propose_marriage(self, proposer_id: int, target_id: int, 
                              chat_id: int) -> Dict:
        """Предложить брак"""
        if proposer_id == target_id:
            return {'error': 'Нельзя предложить брак самому себе'}
        
        # Проверить баланс для покупки кольца (стоимость 5000 Слов)
        proposer = await self.db.get_user(proposer_id)
        if not proposer or proposer.get('balance', 0) < 5000:
            return {'error': 'Недостаточно средств для покупки кольца (5000 Слов)'}
        
        # Проверить, не состоит ли уже в браке
        # В реальной реализации - проверка в БД
        
        # Списывать средства
        await self.db.subtract_balance(proposer_id, 5000)
        
        return {
            'success': True,
            'proposer_id': proposer_id,
            'target_id': target_id,
            'status': 'pending',
            'ring_cost': 5000
        }
    
    async def accept_marriage(self, user_id: int, proposer_id: int, chat_id: int) -> Dict:
        """Принять предложение брака"""
        # В реальной реализации - сохранение в БД
        return {
            'success': True,
            'user1_id': proposer_id,
            'user2_id': user_id,
            'status': 'married',
            'married_at': datetime.now().isoformat()
        }
    
    async def divorce(self, user1_id: int, user2_id: int, chat_id: int,
                     reason: str = "Не указана") -> Dict:
        """Развод"""
        # В реальной реализации - обновление в БД
        return {
            'success': True,
            'user1_id': user1_id,
            'user2_id': user2_id,
            'divorced_at': datetime.now().isoformat(),
            'reason': reason
        }
    
    async def create_clan(self, creator_id: int, chat_id: int, 
                         tag: str, name: str, description: str = None) -> Dict:
        """Создать клан"""
        # Проверить уникальность тега
        existing = await self.db.get_clan_by_tag(chat_id, tag)
        if existing:
            return {'error': f'Клан с тегом {tag} уже существует'}
        
        # Проверить баланс (создание клана стоит 5000 Слов)
        creator = await self.db.get_user(creator_id)
        if not creator or creator.get('balance', 0) < 5000:
            return {'error': 'Недостаточно средств для создания клана (5000 Слов)'}
        
        # Списисать средства
        await self.db.subtract_balance(creator_id, 5000)
        
        # Создать клан
        clan_id = await self.db.create_clan(chat_id, tag, name, description or "", creator_id)
        
        # Добавить создателя как лидера
        await self.db.add_clan_member(clan_id, creator_id, "Leader")
        
        return {
            'success': True,
            'clan_id': clan_id,
            'tag': tag,
            'name': name,
            'leader_id': creator_id
        }
    
    async def join_clan(self, user_id: int, clan_tag: str, chat_id: int) -> Dict:
        """Вступить в клан"""
        # Найти клан по тегу
        clan = await self.db.get_clan_by_tag(chat_id, clan_tag)
        if not clan:
            return {'error': f'Клан с тегом {clan_tag} не найден'}
        
        # Добавить пользователя в клан
        await self.db.add_clan_member(clan['clan_id'], user_id)
        
        return {
            'success': True,
            'user_id': user_id,
            'clan_id': clan['clan_id'],
            'clan_tag': clan_tag
        }
    
    async def get_relationship(self, user1_id: int, user2_id: int, chat_id: int) -> Dict:
        """Получить уровень отношений"""
        # В реальной реализации - запрос к БД
        return {
            'success': True,
            'level': 0,
            'type': 'stranger',
            'interactions': 0
        }
    
    async def create_circle(self, creator_id: int, chat_id: int, name: str, description: str = None) -> Dict:
        """Создать кружок"""
        circle_id = await self.db.create_circle(chat_id, creator_id, name, description)
        await self.db.add_circle_member(circle_id, creator_id)
        
        return {
            'success': True,
            'circle_id': circle_id,
            'name': name,
            'description': description
        }
    
    async def join_circle(self, user_id: int, circle_name: str, chat_id: int) -> Dict:
        """Вступить в кружок"""
        # Найти кружок по имени
        async with self.db.conn.cursor() as cursor:
            await cursor.execute("""
                SELECT * FROM circles 
                WHERE chat_id = ? AND name = ?
            """, (chat_id, circle_name))
            row = await cursor.fetchone()
            if not row:
                return {'error': f'Кружок {circle_name} не найден'}
            
            circle = dict(row)
            await self.db.add_circle_member(circle['circle_id'], user_id)
            
            return {
                'success': True,
                'circle_id': circle['circle_id'],
                'name': circle_name
            }
    
    async def clan_treasury_deposit(self, user_id: int, clan_tag: str, chat_id: int, amount: int) -> Dict:
        """Пополнить казну клана"""
        clan = await self.db.get_clan_by_tag(chat_id, clan_tag)
        if not clan:
            return {'error': 'Клан не найден'}
        
        user = await self.db.get_user(user_id)
        if not user or user.get('balance', 0) < amount:
            return {'error': 'Недостаточно средств'}
        
        await self.db.subtract_balance(user_id, amount)
        
        # Обновить казну
        async with self.db.conn.cursor() as cursor:
            await cursor.execute("""
                UPDATE clans 
                SET treasury = treasury + ? 
                WHERE clan_id = ?
            """, (amount, clan['clan_id']))
            await self.db.conn.commit()
        
        return {
            'success': True,
            'amount': amount,
            'new_treasury': clan.get('treasury', 0) + amount
        }
    
    async def clan_war_declare(self, clan1_tag: str, clan2_tag: str, chat_id: int, declarer_id: int) -> Dict:
        """Объявить клановую войну"""
        clan1 = await self.db.get_clan_by_tag(chat_id, clan1_tag)
        clan2 = await self.db.get_clan_by_tag(chat_id, clan2_tag)
        
        if not clan1 or not clan2:
            return {'error': 'Один из кланов не найден'}
        
        # Проверить права
        if clan1.get('leader_id') != declarer_id:
            return {'error': 'Только лидер может объявить войну'}
        
        return {
            'success': True,
            'clan1_tag': clan1_tag,
            'clan2_tag': clan2_tag,
            'war_started': datetime.now().isoformat()
        }
    
    async def upgrade_clan(self, user_id: int, clan_tag: str, chat_id: int) -> Dict:
        """Улучшить клан"""
        clan = await self.db.get_clan_by_tag(chat_id, clan_tag)
        if not clan:
            return {'error': 'Клан не найден'}
        
        # Проверить права
        if clan.get('leader_id') != user_id:
            return {'error': 'Только лидер может улучшить клан'}
        
        current_level = clan.get('level', 1)
        next_level = current_level + 1
        
        # Стоимость улучшения: 50000 * уровень
        upgrade_cost = 50000 * current_level
        
        # Проверить баланс казны
        treasury = clan.get('treasury', 0)
        if treasury < upgrade_cost:
            return {'error': f'Недостаточно средств в казне. Требуется {upgrade_cost} Слов'}
        
        # Списывать из казны
        async with self.db.conn.cursor() as cursor:
            await cursor.execute("""
                UPDATE clans 
                SET level = ?, treasury = treasury - ?
                WHERE clan_id = ?
            """, (next_level, upgrade_cost, clan['clan_id']))
            await self.db.conn.commit()
        
        return {
            'success': True,
            'new_level': next_level,
            'cost': upgrade_cost,
            'remaining_treasury': treasury - upgrade_cost
        }
    
    async def give_relationship_gift(self, giver_id: int, receiver_id: int, 
                                   chat_id: int, gift_type: str = "ring") -> Dict:
        """Подарить подарок для отношений"""
        if giver_id == receiver_id:
            return {'error': 'Нельзя подарить подарок самому себе'}
        
        # Стоимость подарков
        gift_costs = {
            'ring': 5000,      # Кольцо
            'flower': 500,     # Цветы
            'gift': 1000       # Обычный подарок
        }
        
        cost = gift_costs.get(gift_type, 1000)
        
        # Проверить баланс
        giver = await self.db.get_user(giver_id)
        if not giver or giver.get('balance', 0) < cost:
            return {'error': f'Недостаточно средств (требуется {cost} Слов)'}
        
        # Списывать средства
        await self.db.subtract_balance(giver_id, cost)
        
        # Получить или создать отношения
        rel = await self.get_relationship(giver_id, receiver_id, chat_id)
        
        # Увеличить уровень отношений
        new_level = rel.get('level', 0) + 1
        new_interactions = rel.get('interactions', 0) + 1
        
        # Обновить отношения в БД
        async with self.db.conn.cursor() as cursor:
            # Проверить существование отношений
            await cursor.execute("""
                SELECT * FROM relationships 
                WHERE ((user1_id = ? AND user2_id = ?) OR (user1_id = ? AND user2_id = ?))
                AND chat_id = ?
            """, (giver_id, receiver_id, receiver_id, giver_id, chat_id))
            existing = await cursor.fetchone()
            
            if existing:
                await cursor.execute("""
                    UPDATE relationships 
                    SET level = ?, interactions = interactions + 1
                    WHERE relationship_id = ?
                """, (new_level, existing['relationship_id']))
            else:
                await cursor.execute("""
                    INSERT INTO relationships (user1_id, user2_id, chat_id, type, level, interactions, started_at)
                    VALUES (?, ?, ?, 'friend', ?, ?, ?)
                """, (giver_id, receiver_id, chat_id, new_level, new_interactions, datetime.now().isoformat()))
            
            await self.db.conn.commit()
        
        return {
            'success': True,
            'gift_type': gift_type,
            'cost': cost,
            'new_level': new_level,
            'interactions': new_interactions
        }
    
    async def get_relationship_extended(self, user1_id: int, user2_id: int, chat_id: int) -> Dict:
        """Получить расширенную информацию об отношениях"""
        async with self.db.conn.cursor() as cursor:
            await cursor.execute("""
                SELECT * FROM relationships 
                WHERE ((user1_id = ? AND user2_id = ?) OR (user1_id = ? AND user2_id = ?))
                AND chat_id = ?
            """, (user1_id, user2_id, user2_id, user1_id, chat_id))
            row = await cursor.fetchone()
            
            if not row:
                return {
                    'success': True,
                    'level': 0,
                    'type': 'stranger',
                    'interactions': 0,
                    'status': 'Незнакомец'
                }
            
            rel = dict(row)
            level = rel.get('level', 0)
            interactions = rel.get('interactions', 0)
            
            # Определить статус отношений
            if level == 0:
                status = 'Незнакомец'
            elif level < 6:
                status = 'Знакомый'
            elif level < 21:
                status = 'Друг'
            elif level < 51:
                status = 'Близкий друг'
            else:
                status = 'Лучший друг'
            
            return {
                'success': True,
                'level': level,
                'type': rel.get('type', 'friend'),
                'interactions': interactions,
                'status': status,
                'started_at': rel.get('started_at')
            }


