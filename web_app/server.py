"""
Flask сервер для Telegram Web App управления настройками
"""
from flask import Flask, request, jsonify, send_from_directory
from flask_cors import CORS
import json
import asyncio
import sys
import os
from pathlib import Path

# Добавляем путь к основному проекту
sys.path.insert(0, str(Path(__file__).parent.parent))

from database.db import Database
from modules.settings import SettingsModule
import config

app = Flask(__name__, static_folder='static', static_url_path='')
CORS(app)

# Глобальные объекты
db = None
settings_module = None

def init_app():
    """Инициализация приложения"""
    global db, settings_module
    try:
        # Создаем event loop для async операций
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
        
        db = Database()
        loop.run_until_complete(db.connect())
        settings_module = SettingsModule(db)
        print("Database initialized successfully")
    except Exception as e:
        print(f"Error initializing database: {e}")
        raise

def run_async(coro):
    """Запустить async функцию"""
    loop = asyncio.new_event_loop()
    asyncio.set_event_loop(loop)
    try:
        return loop.run_until_complete(coro)
    finally:
        loop.close()

@app.route('/')
def index():
    """Главная страница Web App"""
    try:
        with open(Path(__file__).parent / 'static' / 'index.html', 'r', encoding='utf-8') as f:
            return f.read()
    except Exception as e:
        return f"Error loading page: {e}", 500

@app.route('/static/<path:filename>')
def static_files(filename):
    """Сервинг статических файлов"""
    return send_from_directory(app.static_folder, filename)

@app.route('/api/settings', methods=['GET'])
def get_settings():
    """Получить все настройки"""
    try:
        chat_id = request.args.get('chat_id', 0, type=int)
        settings = run_async(settings_module.get_all_settings(chat_id))
        commands = run_async(settings_module.get_command_list())
        return jsonify({
            'success': True,
            'settings': settings,
            'commands': commands
        })
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500

@app.route('/api/settings', methods=['POST'])
def update_settings():
    """Обновить настройки"""
    try:
        data = request.json
        chat_id = data.get('chat_id', 0)
        command_name = data.get('command_name')
        setting_type = data.get('setting_type')
        value = data.get('value')
        
        if not command_name or not setting_type or value is None:
            return jsonify({'success': False, 'error': 'Missing required fields'}), 400
        
        success = False
        if setting_type == 'price':
            success = run_async(
                settings_module.set_command_price(command_name, int(value), chat_id)
            )
        elif setting_type == 'role_requirement':
            success = run_async(
                settings_module.set_command_role_requirement(command_name, str(value), chat_id)
            )
        elif setting_type == 'level_requirement':
            success = run_async(
                settings_module.set_command_level_requirement(command_name, int(value), chat_id)
            )
        elif setting_type == 'benefits':
            success = run_async(
                settings_module.set_setting(chat_id, command_name, 'benefits', value)
            )
        else:
            return jsonify({'success': False, 'error': 'Unknown setting type'}), 400
        
        return jsonify({'success': success})
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500

@app.route('/api/settings/<command_name>', methods=['DELETE'])
def delete_setting(command_name):
    """Удалить настройку"""
    try:
        chat_id = request.args.get('chat_id', 0, type=int)
        setting_type = request.args.get('setting_type')
        
        if not command_name or not setting_type:
            return jsonify({'success': False, 'error': 'Missing required fields'}), 400
        
        success = run_async(
            settings_module.delete_setting(chat_id, command_name, setting_type)
        )
        return jsonify({'success': success})
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500

@app.route('/api/commands', methods=['GET'])
def get_commands():
    """Получить список команд"""
    try:
        commands = run_async(settings_module.get_command_list())
        return jsonify({'success': True, 'commands': commands})
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500

@app.route('/api/vip-benefits', methods=['GET'])
def get_vip_benefits():
    """Получить настройки VIP привилегий"""
    try:
        chat_id = request.args.get('chat_id', 0, type=int)
        benefits = run_async(settings_module.get_vip_benefits(chat_id))
        return jsonify({'success': True, 'benefits': benefits})
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500

@app.route('/api/vip-benefits', methods=['POST'])
def update_vip_benefits():
    """Обновить настройки VIP привилегий"""
    try:
        data = request.json
        chat_id = data.get('chat_id', 0)
        benefits = data.get('benefits')
        
        if not benefits:
            return jsonify({'success': False, 'error': 'Missing benefits data'}), 400
        
        success = run_async(settings_module.set_vip_benefits(benefits, chat_id))
        return jsonify({'success': success})
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500

@app.route('/api/level-benefits/<int:level>', methods=['GET'])
def get_level_benefits(level):
    """Получить привилегии уровня"""
    try:
        chat_id = request.args.get('chat_id', 0, type=int)
        benefits = run_async(settings_module.get_level_benefits(level, chat_id))
        return jsonify({'success': True, 'benefits': benefits})
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500

@app.route('/api/level-benefits/<int:level>', methods=['POST'])
def update_level_benefits(level):
    """Обновить привилегии уровня"""
    try:
        data = request.json
        chat_id = data.get('chat_id', 0)
        benefits = data.get('benefits')
        
        if not benefits:
            return jsonify({'success': False, 'error': 'Missing benefits data'}), 400
        
        success = run_async(settings_module.set_level_benefits(level, benefits, chat_id))
        return jsonify({'success': success})
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500

if __name__ == '__main__':
    init_app()
    port = int(os.getenv('WEB_APP_PORT', 5000))
    app.run(host='0.0.0.0', port=port, debug=True)

