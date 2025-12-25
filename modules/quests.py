"""
Модуль квестов
"""
from typing import Dict, Optional, List
from datetime import datetime
import json
from database.db import Database


class QuestsModule:
    def __init__(self, db: Database):
        self.db = db
    
    async def create_quest(self, chat_id: int, creator_id: int, name: str, 
                          tasks: List[str], reward_words: int = 0) -> Dict:
        """Создать квест"""
        user = await self.db.get_user(creator_id)
        user_role = user.get('role', 'Member') if user else 'Member'
        if user_role not in ['Admin', 'Moderator', 'Owner', 'Creator']:
            return {'error': 'Недостаточно прав'}
        
        quest_id = await self.db.create_quest(
            chat_id, creator_id, name, json.dumps(tasks), reward_words
        )
        
        return {
            'success': True,
            'quest_id': quest_id,
            'name': name,
            'tasks': tasks,
            'reward_words': reward_words
        }
    
    async def get_active_quests(self, chat_id: int) -> List[Dict]:
        """Получить активные квесты"""
        async with self.db.conn.cursor() as cursor:
            await cursor.execute("""
                SELECT * FROM quests 
                WHERE chat_id = ? AND status = 'active'
                ORDER BY created_at DESC
            """, (chat_id,))
            rows = await cursor.fetchall()
            return [dict(row) for row in rows]
    
    async def start_quest(self, user_id: int, quest_id: int) -> Dict:
        """Начать квест"""
        quest = await self.db.get_quest(quest_id)
        if not quest:
            return {'error': 'Квест не найден'}
        
        # Проверить, не начат ли уже
        async with self.db.conn.cursor() as cursor:
            await cursor.execute("""
                SELECT * FROM quest_progress 
                WHERE user_id = ? AND quest_id = ?
            """, (user_id, quest_id))
            existing = await cursor.fetchone()
            if existing:
                return {'error': 'Квест уже начат'}
            
            # Начать квест
            tasks = json.loads(quest.get('tasks', '[]'))
            await cursor.execute("""
                INSERT INTO quest_progress (user_id, quest_id, tasks_completed, status)
                VALUES (?, ?, ?, 'in_progress')
            """, (user_id, quest_id, json.dumps([False] * len(tasks))))
            await self.db.conn.commit()
        
        return {
            'success': True,
            'quest_id': quest_id,
            'message': f'Квест "{quest.get("name", "")}" начат!'
        }
    
    async def complete_task(self, user_id: int, quest_id: int, task_index: int) -> Dict:
        """Выполнить задачу квеста"""
        progress = await self.db.get_quest_progress(user_id, quest_id)
        if not progress:
            return {'error': 'Квест не начат'}
        
        quest = await self.db.get_quest(quest_id)
        tasks = json.loads(quest.get('tasks', '[]'))
        completed = json.loads(progress.get('tasks_completed', '[]'))
        
        if task_index < 0 or task_index >= len(completed):
            return {'error': 'Неверный индекс задачи'}
        
        completed[task_index] = True
        
        # Обновить прогресс
        await self.db.update_quest_progress(user_id, quest_id, json.dumps(completed))
        
        # Проверить, все ли задачи выполнены
        if all(completed):
            # Выдать награду
            reward = quest.get('reward_words', 0)
            if reward > 0:
                await self.db.add_balance(user_id, reward)
            
            # Завершить квест
            await self.db.complete_quest(user_id, quest_id)
            
            return {
                'success': True,
                'quest_completed': True,
                'reward': reward,
                'message': f'Квест завершен! Награда: {reward} Слов'
            }
        
        return {
            'success': True,
            'task_completed': True,
            'remaining_tasks': len([t for t in completed if not t])
        }


