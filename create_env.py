"""Скрипт для создания .env файла"""
with open('.env', 'w', encoding='utf-8') as f:
    f.write('BOT_TOKEN=8511252905:AAEv3tp8p3OV0LwDwIpvuTPUUQXqObWu7Rc\n')
    f.write('ADMIN_IDS=\n')
    f.write('DATABASE_PATH=forchik_bot.db\n')
    f.write('LOG_LEVEL=INFO\n')
print("Файл .env создан успешно!")



