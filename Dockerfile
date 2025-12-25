# Dockerfile для деплоя бота
FROM python:3.11-slim

# Установка рабочей директории
WORKDIR /app

# Копирование файлов зависимостей
COPY requirements.txt .

# Установка зависимостей
RUN pip install --no-cache-dir -r requirements.txt

# Копирование всего кода
COPY . .

# Создание директории для базы данных
RUN mkdir -p /app/data

# Переменная окружения для базы данных
ENV DATABASE_PATH=/app/data/forchik_bot.db

# Запуск бота
CMD ["python", "main.py"]

