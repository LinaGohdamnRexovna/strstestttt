# Telegram MINIAPP — магазин звёзд (MVP)

Мини-приложение для Telegram: покупка Telegram Stars, профиль пользователя, история покупок. Референсы: HornyBox, ggsell.

## Что есть в репозитории

- **`main_miniapp/`** — код миниаппа: backend (FastAPI) и frontend (Vite + React + TypeScript). Инструкции по запуску — в [main_miniapp/README.md](./main_miniapp/README.md).
- **`.cursor/rules/miniapp.mdc`** — правила для Cursor AI: стек, сценарии, референсный код. Подключаются автоматически при работе в проекте.
- **`ROADMAP.md`** — этапы разработки: старт репо → backend → frontend → хостинг (GitHub Pages + Render) → миграция на свой сервер.
- **`-reference_for_miniapp/`** — референсный бот-магазин на aiogram (логика звёзд, платежи, БД). Использовать как источник бизнес-логики, секреты не копировать.

## Стек (MVP)

- Backend: Python, FastAPI, SQLite
- Frontend: TypeScript (strict), React + Vite, Telegram WebApp SDK
- Деплой: фронт — GitHub Pages, бэкенд — Render (далее — свой VPS, docker-compose)

## Быстрый старт

1. Клонировать репозиторий.
2. Backend: см. [main_miniapp/README.md](./main_miniapp/README.md) — `main_miniapp/backend`, venv, `uvicorn main:app --reload`.
3. Frontend: `cd main_miniapp/frontend && npm i && npm run dev`.
4. Переменные окружения: скопировать `main_miniapp/.env.example` в `main_miniapp/.env` и заполнить.

Подробные шаги — в [ROADMAP.md](./ROADMAP.md).
