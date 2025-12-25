# 🔧 РЕШЕНИЕ ПРОБЛЕМЫ С RUST

## ❌ Проблема: pydantic-core требует компиляции Rust

Ошибка возникает потому, что некоторые библиотеки требуют компиляции из исходников, что сложно на Windows.

---

## ✅ РЕШЕНИЕ 1: Использовать старую версию aiogram (РЕКОМЕНДУЕТСЯ)

Дважды кликните на файл **`УСТАНОВКА_ПРОСТАЯ.bat`**

Он установит aiogram 2.25.2, который не требует компиляции.

---

## ✅ РЕШЕНИЕ 2: Установка только предкомпилированных пакетов

Дважды кликните на файл **`УСТАНОВКА_БЕЗ_RUST.bat`**

Он попробует установить только готовые пакеты (wheels).

---

## ✅ РЕШЕНИЕ 3: Ручная установка старой версии

Откройте терминал и выполните:

```bash
pip install aiogram==2.25.2
pip install aiosqlite==0.19.0
pip install python-dotenv==1.0.0
pip install aiofiles==23.1.0
```

---

## ⚠️ ВАЖНО: Изменения в коде

Если вы используете aiogram 2.25.2, код нужно немного изменить.

Откройте файл `main.py` и замените:

**Было (aiogram 3.x):**
```python
from aiogram.client.default import DefaultBotProperties
from aiogram.enums import ParseMode

bot = Bot(
    token=BOT_TOKEN,
    default=DefaultBotProperties(parse_mode=ParseMode.HTML)
)
```

**Стало (aiogram 2.x):**
```python
bot = Bot(token=BOT_TOKEN, parse_mode=types.ParseMode.HTML)
```

И добавьте в начало:
```python
from aiogram import types
```

---

## 🚀 ПОСЛЕ УСТАНОВКИ

Запустите бота:

```bash
python main.py
```

---

## 💡 СОВЕТ

Самый простой способ - использовать **`УСТАНОВКА_ПРОСТАЯ.bat`** и затем обновить код под aiogram 2.x.

