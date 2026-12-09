# Nirede — backend

REST API справочника «где в Ашхабаде продаётся нужная категория товаров»: места (ТЦ и базары),
магазины (у магазина одна или несколько точек: в ТЦ, на базаре или отдельно с булавкой на карте),
дерево категорий, поиск, скидки и акции, избранное, уведомления, заявки и подписка продавцов.

Стек: Python 3.13, FastAPI, SQLAlchemy 2.0 (async, asyncpg), Alembic, PostgreSQL 16 + `pg_trgm`.

Дизайн: `docs/superpowers/specs/2026-11-23-nirede-backend-design.md`.

## Запуск локально

```bash
cp .env.example .env              # поменяйте JWT_SECRET
docker compose up -d db           # Postgres на localhost:5433, плюс база nirede_test
uv sync
uv run alembic upgrade head
uv run python -m app.cli create-admin +99365123456
uv run python -m app.cli seed     # демо-данные: ТЦ, базары, категории, магазины, акции
uv run uvicorn app.main:app --reload
```

- Swagger: http://localhost:8000/docs, OpenAPI: `/openapi.json`. Снимок схемы лежит в
  `docs/api/openapi.json`; после изменения API пересоберите его:
  `uv run python -c "import json; from app.main import create_app; print(json.dumps(create_app().openapi(), ensure_ascii=False, indent=2))" > docs/api/openapi.json`.
- Фото отдаются из `/media` (папка `media/`).
- SMS и push пока заглушки: при `SMS_DEBUG_LOG=true` код входа виден в логе сервера.
- Тестовый вход на время разработки: `TEST_LOGIN_PHONE` + `TEST_LOGIN_CODE` в `.env` — этот номер входит
  с фиксированным кодом, без SMS и лимитов. На проде с реальными пользователями уберите.

Всё в Docker: `docker compose up --build` (API на :8000, миграции применяются при старте).

## Postman

`postman/collections/nirede.postman_collection.json` и окружение `postman/environments/local.postman_environment.json` —
импортируйте в Postman. Инструкция по входу в описании коллекции. После изменения API пересоберите:
`uv run python scripts/gen_postman.py`.

## Insomnia

`insomnia/nirede.insomnia.json` — коллекция с Base Environment и окружениями `Nirede local` / `Nirede server`
(Import → файл). Отдельные окружения: `insomnia/environments/*.insomnia.json`. Собирается из Postman-файлов:
`uv run python scripts/gen_insomnia.py` (после `gen_postman.py`).

## Тесты и линтер

```bash
uv run pytest -q
uv run ruff check . && uv run ruff format --check .
```

Тесты идут против настоящего Postgres (`TEST_DATABASE_URL`); каждый тест в откатываемой
транзакции. `tests/test_migrations.py` проверяет, что миграции совпадают с моделями.

## Как устроено

- `app/modules/<домен>/` — `models.py`, `schemas.py`, `service.py`, `router.py`, `admin_router.py`.
- Тексты админа (категории, места) хранятся парой полей `*_ru` / `*_tk`; API отдаёт обе, язык
  выбирает клиент. Тексты владельца магазина (описание магазина и акции, адрес) — одно поле:
  владелец пишет их с телефона на своём языке.
- Списки: `?limit=&offset=` → `{"items": [...], "total": N}`. Ошибки: `{"detail": "код_ошибки"}`.
- Место (`malls`) — ТЦ (`kind=mall`: этаж + номер) или базар (`kind=bazaar`: ряд + место).
- Точки магазина: `locations` в `POST /admin/shops` (минимум одна) и `PATCH` (заменяет весь список).
  Точка в ТЦ/на базаре берёт булавку места; отдельный магазин — свой `address` + `lat`/`lng`.
  Категории, фото/видео, телефоны, соцсети, подписка и акции общие для всех точек.
- Акция: `kind` (`discount` | `promo`), `discount_percent` (только для скидки), `category_id`
  (категория с ветки магазина), `description`. Бейдж («−30%» / «Акция»), заголовок
  («Скидка −30% · Пальто») и текст пуша строятся в `app/promo_text.py`.
- Префикс API: `/api/v1`. Зоны: публичная, `/me` (пользователь), `/seller`, `/admin`.

### Роли и поток продавца

1. Вход по телефону: `POST /auth/otp/request` → SMS-код → `POST /auth/otp/verify` → JWT access + refresh.
2. «Добавить магазин»: пользователь грузит логотип и фото (`POST /seller/uploads`) и отправляет
   `POST /me/shops`. Это сразу магазин со `status=pending`; в приложении его не видно.
   Свои магазины и статус заявки: `GET /me/shops`.
3. Админ видит заявки в `GET /admin/shops?status=pending`, звонит и одобряет
   `POST /admin/shops/{id}/approve` (или `/reject` с комментарием). Пользователь становится `seller`.
   Подписку (30 TMT, 30 дней) админ включает отдельно: `POST /admin/shops/{id}/subscriptions`.
4. Пока подписка активна, у магазина звезда, он первый в поиске, а продавец может:
   - править магазин сам, без модерации: `PATCH /seller/shops/{id}` (описание, телефоны, соцсети,
     фото, категории). Точки и видимость меняет только админ;
   - создавать акции `POST /seller/shops/{id}/promotions` (статус `pending`) и удалять свои.
5. Админ модерирует акции: `/admin/promotions?status=pending`.
6. Одобренная активная акция рассылается тем, у кого магазин в избранном или его ТЦ в «моих ТЦ».
   Акции с датой начала в будущем рассылает команда `python -m app.cli announce-due` —
   запускайте её по cron (например, раз в 10 минут). Каждая акция рассылается один раз.

### Поиск

- `GET /search/suggest?q=` — категории (с путём и числом магазинов), ТЦ для лучшей категории, магазины по названию.
- `GET /search?category_id=` или `?q=` — магазины, сгруппированные по местам, премиум первыми;
  при пустом результате `similar_categories`.
- Категория находит магазины всего своего поддерева. Чтобы фраза вроде «женское пальто» находила
  «Женщинам › Верхняя одежда › Пальто», заполните у категории `search_aliases_ru` / `search_aliases_tk`.
- Магазин с точками в нескольких ТЦ попадает в группу каждого ТЦ; в группе в `locations`
  только точки этого ТЦ. Так же работает `GET /malls/{id}/shops`.
- Регистронезависимый поиск по туркменским буквам зависит от локали БД: нужна UTF-8 локаль
  (`en_US.utf8`, как в `docker-compose.yml`), не `C`.

## Продакшен

- `ENV=prod` требует `JWT_SECRET` длиной от 32 байт (иначе приложение не стартует).
- `SMS_DEBUG_LOG` в проде не включать.
- Настройте cron: `python -m app.cli announce-due`.
- Перед запуском подключите реальные `SmsSender` (`app/modules/users/sms.py`) и
  `PushSender` (`app/modules/notifications/push.py`).
