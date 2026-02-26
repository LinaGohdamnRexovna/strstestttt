# MINIAPP Stars Shop (Этап 0 + 1)

Мини-приложение для Telegram: покупка звёзд. Backend (FastAPI + SQLite) и frontend (Vite + React + TypeScript).

**Сейчас:** весь функционал делаем **без реальных платежек** — тестовая работа (профиль, заказы, история, цены). Платёжные системы (FreeKassa, CryptoBot и т.д.) подключаем **в самый последний момент**, когда всё остальное готово.

## Структура

```
main_miniapp/
├── backend/
│   ├── main.py         # API: profile, purchases, stars/price, stars/order
│   ├── config.py      # .env: ADMIN_IDS, STAR_PRICES, FreeKassa
│   ├── database.py    # users, balance, stars_purchases, star_orders
│   ├── payment.py     # FreeKassa: карта, СБП
│   ├── services/stars.py  # заглушка отправки звёзд (Fragment — позже)
│   └── requirements.txt
├── frontend/          # Vite + React + TypeScript
├── .env               # секреты (не коммитить), см. .env.example
└── README.md
```

## Требования

- Python 3.10+
- Node.js 18+

## Запуск

### 1. Переменные окружения

Из корня `main_miniapp`:

```bash
cp .env.example .env
# Отредактировать .env, подставить свои значения (BOT_TOKEN и т.д.)
```

### 2. Backend

```bash
cd main_miniapp/backend
python -m venv venv
# Windows:
venv\Scripts\activate
# macOS/Linux:
# source venv/bin/activate

pip install -r requirements.txt
uvicorn main:app --reload --host 0.0.0.0 --port 8000
```

API: http://localhost:8000  
Документация: http://localhost:8000/docs  

**Эндпоинты (Этап 1–2):**
- `GET /health` — проверка сервиса
- `GET /profile`, `GET /purchases`, `GET /stars/price`, `GET /stars/prices`
- `POST /stars/order` — создать заказ (без платежек — тестовый режим, `payment_url` пустой)
- `GET /stars/order/{order_id}/status` — статус заказа
- `GET /admin/ids` — список админов
- `PUT /admin/stars/prices?user_id=...` — обновить цены (только админ)
- `POST /admin/orders/{order_id}/complete?user_id=...` — пометить заказ оплаченным и отправить звёзды (тест, только админ)

### 3. Frontend

```bash
cd main_miniapp/frontend
npm install
npm run dev
```

Открыть http://localhost:5173

### 4. Сборка фронта (продакшен)

```bash
cd main_miniapp/frontend
npm run build
```

Статика будет в `frontend/dist/`.

## Переменные окружения

Для **тестовой работы** достаточно: `ADMIN_IDS` (опционально), `STAR_PRICES` (опционально, есть значения по умолчанию). Платёжные ключи **не нужны** до финального подключения.

**Подключение платежек (в последнюю очередь):** когда весь функционал и UI готовы, в `.env` добавляются  
`FREEKASSA_SHOP_ID`, `FREEKASSA_API_KEY`, `FREEKASSA_SECRET_WORD2` (и/или другие системы). До этого заказы и сценарии проверяем без реальной оплаты.

## Frontend (Этап 2)

В `frontend/`: Telegram WebApp SDK, экраны — главная (меню), профиль, мои покупки, покупка звёзд (шаги: количество → username → способ оплаты → создание заказа), админка (редактирование диапазонов цен). Языки RU/EN. Для разработки без Telegram подставляется тестовый пользователь. API URL задаётся через `VITE_API_URL` (по умолчанию `http://localhost:8000`).

## Деплой (Этап 3)

### Backend на Render.com

1. Создать аккаунт на [Render](https://render.com), подключить репозиторий.
2. **New → Web Service**, выбрать репо. **Root Directory** указать `main_miniapp/backend`.
3. **Runtime**: Docker (Dockerfile уже в `backend/`).
4. В **Environment** добавить: `ADMIN_IDS`, при необходимости `CORS_ORIGINS` (например `https://your-frontend.pages.dev` или оставить пусто для `*`). Для постоянной БД на платном плане — добавить **Disk** (mount path `/app/data`) и переменную `DB_PATH=/app/data/main_miniapp.db`.
5. Деплой. URL API будет вида `https://miniapp-stars-api.onrender.com`.

### Frontend на GitHub Pages

В корне репо есть workflow **.github/workflows/deploy-pages.yml**: при пуше в `main` собирается фронт и публикуется в Pages.

1. **Settings → Pages** → Source = **GitHub Actions**.
2. **Секреты репозитория**: `VITE_API_URL` = URL бэкенда (например `https://miniapp-stars-api.onrender.com`). Если приложение в подпапке (например `user.github.io/test_miniapp/`), добавить секрет `VITE_BASE_URL=/test_miniapp/`.
3. После пуша в `main` дождаться завершения workflow — сайт появится по адресу Pages.

Ручная сборка:
```bash
cd main_miniapp/frontend
VITE_API_URL=https://your-api.onrender.com VITE_BASE_URL=/repo-name/ npm run build
```
Результат в `frontend/dist/`.

### Подключение MINIAPP в Telegram

В [@BotFather](https://t.me/BotFather) → бот → **Bot Settings → Menu Button** или **Web App**: указать URL фронтенда (например GitHub Pages или другой хостинг статики). Пользователи откроют мини-приложение из бота.

### Проверка после деплоя

Регистрация → заказ звёзд (тест) → история покупок. Платежи подключаем в Этап 4.

---

## Дальше

**Этап 4** из [ROADMAP.md](../ROADMAP.md): подключение платежек. **Этап 5**: docker-compose, VPS, безопасность.
