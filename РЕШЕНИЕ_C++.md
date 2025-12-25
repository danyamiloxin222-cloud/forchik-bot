# 🔧 РЕШЕНИЕ ПРОБЛЕМЫ С C++ КОМПИЛЯТОРОМ

## ❌ Проблема: "Microsoft Visual C++ 14.0 or greater is required"

Ошибка возникает потому, что aiohttp (зависимость aiogram) требует компиляции C++ кода.

---

## ✅ РЕШЕНИЕ 1: Установка только готовых пакетов (РЕКОМЕНДУЕТСЯ)

Дважды кликните на файл **`УСТАНОВКА_БЕЗ_КОМПИЛЯЦИИ.bat`**

Он попробует установить только предкомпилированные пакеты (wheels).

---

## ✅ РЕШЕНИЕ 2: Установка Microsoft C++ Build Tools

Если первое не помогло:

1. Скачайте Microsoft C++ Build Tools:
   https://visualstudio.microsoft.com/visual-cpp-build-tools/

2. Установите с компонентами:
   - C++ build tools
   - Windows 10/11 SDK

3. Перезагрузите компьютер

4. Попробуйте установку снова

---

## ✅ РЕШЕНИЕ 3: Использовать более старую версию aiohttp

В терминале выполните:

```bash
python -m pip install --only-binary :all: aiohttp==3.8.6
python -m pip install aiogram==2.25.2
python -m pip install aiosqlite==0.19.0
python -m pip install python-dotenv==1.0.0
python -m pip install aiofiles==23.1.0
```

---

## ✅ РЕШЕНИЕ 4: Использовать готовые wheels вручную

```bash
python -m pip install --only-binary :all: aiohttp
python -m pip install --only-binary :all: aiogram==2.25.2
python -m pip install aiosqlite==0.19.0
python -m pip install python-dotenv==1.0.0
python -m pip install aiofiles==23.1.0
```

---

## 💡 СОВЕТ

Самый простой способ - использовать **`УСТАНОВКА_БЕЗ_КОМПИЛЯЦИИ.bat`**. Если не поможет, установите C++ Build Tools (решение 2).


