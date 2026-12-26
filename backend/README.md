# Nirede — backend

REST API справочника «где в Ашхабаде продаётся нужная категория товаров»: места (ТЦ),
магазины (у магазина одна или несколько точек: в ТЦ или отдельно с булавкой на карте),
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
uv run python -m app.cli seed     # демо-данные: ТЦ, категории, магазины, акции, видео, отзывы
uv run uvicorn app.main:app --reload
```

- Swagger: http://localhost:8000/docs, OpenAPI: `/openapi.json`. Снимок схемы лежит в
  `docs/api/openapi.json`; после изменения API пересоберите его:
  `uv run python -c "import json; from app.main import create_app; print(json.dumps(create_app().openapi(), ensure_ascii=False, indent=2))" > docs/api/openapi.json`.
- Фото отдаются из `/media` (папка `media/`).
- SMS пока заглушка: при `SMS_DEBUG_LOG=true` код входа виден в логе сервера. Push без
  `FCM_CREDENTIALS_FILE` только пишутся в лог.
- Тестовый вход на время разработки: `TEST_LOGIN_PHONE` + `TEST_LOGIN_CODE` в `.env` — этот номер входит
  с фиксированным кодом (ровно 5 цифр), без SMS и лимитов. На проде с реальными пользователями уберите.

## Запуск в Docker

Нужны Docker и Docker Compose v2. Команды запускайте из папки `backend/`.

```bash
cp .env.example .env                  # поменяйте JWT_SECRET; DATABASE_URL для контейнера задаёт compose
docker compose up -d --build          # Postgres + API; миграции применяются при старте API
docker compose exec api python -m app.cli create-admin +99365123456
docker compose exec api python -m app.cli seed      # демо-данные (по желанию)
```

- API: http://localhost:8000, Swagger: http://localhost:8000/docs.
- Postgres снаружи доступен на `localhost:5433` (пользователь/пароль/база `nirede`).
- Фото хранятся в volume `media`, база — в volume `pgdata`.
- За reverse proxy (nginx и т.п.) задайте в `.env` `FORWARDED_ALLOW_IPS=<IP прокси>`, чтобы uvicorn
  доверял его `X-Forwarded-*`. Значение `*` не ставьте, пока порт 8000 открыт наружу: клиент подделает IP.

Полезные команды:

```bash
docker compose logs -f api                                # логи API (там же SMS-коды при SMS_DEBUG_LOG=true)
docker compose ps                                         # статус контейнеров
docker compose up -d --build api                          # пересобрать и перезапустить API после изменений кода
docker compose exec api python -m app.cli announce-due    # разослать отложенные акции
docker compose exec db psql -U nirede nirede              # консоль Postgres
docker compose down                                       # остановить
docker compose down -v                                    # остановить и удалить данные (база и фото)
```

Только образ API, без compose (база уже где-то есть):

```bash
docker build -t nirede-api .
docker run -d --name nirede-api -p 8000:8000 --env-file .env \
  -e DATABASE_URL=postgresql+asyncpg://USER:PASSWORD@HOST:5432/nirede \
  -v nirede-media:/app/media nirede-api
```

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
- Место (`malls`) — ТЦ; магазин внутри адресуется этажом и номером. Толкучка — такой же ТЦ.
- Точки магазина: `locations` в `POST /admin/shops` (минимум одна) и `PATCH` (заменяет весь список).
  Точка в ТЦ берёт булавку ТЦ; отдельный магазин — свой `address` + `lat`/`lng`
  (булавка обязательна везде: в админке, в «Добавить магазин» и в правке владельцем).
  Категории, фото/видео, телефоны, соцсети, подписка и акции общие для всех точек.
- Главная категория магазина: `main_category_id` (корневая категория над одной из `category_ids`)
  в `POST/PATCH /admin/shops`, `POST /me/shops`, `PATCH /seller/shops/{id}`. Не задана — сервер
  сохраняет корень первой категории. В ответах — объект `main_category`.
- Все магазины: `GET /shops?category_id=&mall_id=&q=&limit=&offset=`. Все места: `GET /malls`.
  Во всех списках магазинов `category_id` можно повторять: `?category_id=1&category_id=2`.
- Карта: `GET /shops/markers?category_id=&q=` — все метки одним ответом: ТЦ с числом подходящих
  магазинов и отдельные адреса. Цвет и значок метки — `color`, `marker_icon` у категории.
- Списки магазинов по месту: в ТЦ — `GET /malls/{id}/shops?floor=&category_id=`;
  отдельные магазины (в доме или своём здании) — `GET /shops/standalone?category_id=&q=&limit=&offset=`.
  В обоих в `locations` только точки этого места; премиум первыми.
- Push-токен в `POST /me/devices` и `POST /devices` — FCM registration token (на iOS тоже, не APNs и
  не Expo). В push приходит `data.promotion_id` строкой, канал Android — `default`.
- Гость: `POST /devices` с push-токеном, языком и переключателем `notify_promotions`. С включённым
  переключателем гость получает push о каждой новой акции. После входа телефон забирает
  `POST /me/devices`, после выхода приложение снова вызывает `POST /devices`.
- Акция: `kind` (`discount` | `promo`), `discount_percent` (только для скидки), `title` (до 40
  символов, крупно на карточке), `description` (до 500). `category_id` — категория самого магазина
  или её родитель (скидка на «Пальто» или на всю «Одежду»); в форме приложения его нет, тогда берётся
  главная категория магазина. Поменял владелец категории магазина — акции на категориях, которых
  больше нет, переезжают на главную. Бейдж («−30%» / «Акция»), подпись `title_ru`/`title_tk`
  («Скидка −30% · Пальто») и текст пуша («Elegance: Скидка −30% · Зимняя коллекция, до 31 декабря»)
  строятся в `app/promo_text.py`.
- Отзывы: оценка 1–5 и текст (10–1000 символов), один отзыв на магазин от вошедшего пользователя:
  `PUT/DELETE /me/reviews/{shop_id}`, свои — `GET /me/reviews`. Новый и изменённый отзыв виден
  сразу. Оскорбительный админ скрывает (`POST /admin/reviews/{id}/reject` с комментарием, статус
  `rejected`) или удаляет; скрытый отзыв снова виден, только когда автор меняет текст. Публичные — `GET /shops/{id}/reviews?rating=5`
  (`rating` можно повторять), там же `rating_counts` по звёздам и `is_mine` у каждого отзыва;
  средняя оценка и число — `rating`, `reviews_count` в каждом магазине. Телефон автора не отдаётся.
- Видео: лента как в макете — `GET /videos/shops`: один элемент — магазин со всеми его видео
  (свайп вверх — следующий магазин, вбок — его видео, «1 / 3»), магазин с самым новым видео первым.
  `GET /videos` — все видео подряд, `GET /shops/{id}/videos` — видео одного магазина.
  Видео продавца ждёт проверки (`status=pending`) и до одобрения видно только ему и админу. Очередь —
  `GET /admin/videos?status=pending`, решение — `POST /admin/videos/{id}/approve` или `/reject` с
  комментарием. Видео, загруженное админом, публикуется сразу.
- Удаление аккаунта: `DELETE /me`. Стирает пользователя, избранное, отзывы, уведомления и историю;
  его одобренные магазины скрываются и остаются без владельца, заявки удаляются. Админу — `409 admin_account`.
- Префикс API: `/api/v1`. Зоны: публичная, `/me` (пользователь), `/seller`, `/admin`.

### Роли и поток продавца

1. Вход по телефону: `POST /auth/otp/request` → SMS-код → `POST /auth/otp/verify` → JWT access + refresh.
   Google / Apple: `POST /auth/social` с `id_token`. Знакомый аккаунт входит сразу; новый получает
   `link_token`, который уходит в `/auth/otp/verify` вместе с кодом: телефон есть у каждого.
2. «Добавить магазин»: пользователь грузит логотип и фото (`POST /seller/uploads`) и отправляет
   `POST /me/shops`. Это сразу магазин со `status=pending`; в приложении его не видно.
   Свои магазины и статус заявки: `GET /me/shops`.
3. Админ видит заявки в `GET /admin/shops?status=pending`, звонит и одобряет
   `POST /admin/shops/{id}/approve` (или `/reject` с комментарием). Пользователь становится `seller`.
   Магазин без категорий не одобряется (`409 shop_has_no_categories`). Первую подписку можно
   включить в том же вызове: тело `{"subscription": {"amount": "30", "days": 30}}`; потом —
   `POST /admin/shops/{id}/subscriptions`.
4. Владелец одобренного магазина правит его сам, без модерации и без подписки:
   `PATCH /seller/shops/{id}` (описание, телефоны, соцсети, фото, категории, точки с адресом и
   булавкой). Видимость (`is_active`) меняет только админ. Убрать у одобренного магазина все
   категории нельзя ни владельцу, ни админу: `409 shop_has_no_categories`.
5. Пока подписка активна, у магазина звезда, он первый в поиске, а продавец может создавать акции
   `POST /seller/shops/{id}/promotions` (статус `pending`) и менять свои
   `PATCH /seller/promotions/{id}`: изменённая акция снова ждёт одобрения и до него не видна.
   Удалить свою акцию можно и без подписки. Для экранов владельца: `GET /seller/promotions?shop_id=`
   (`status`: `pending` «На проверке», `rejected` «Отклонено» с `admin_comment`) и
   `subscription_active` в `GET /me/shops` (`false` — «Нет подписки»).
6. Админ модерирует акции: `/admin/promotions?status=pending`.
7. Одобренная активная акция рассылается тем, у кого магазин в избранном или его ТЦ в «моих ТЦ».
   Акции с датой начала в будущем рассылает команда `python -m app.cli announce-due` —
   запускайте её по cron (например, раз в 10 минут). Каждая акция рассылается один раз.

### Поиск

- `GET /search/suggest?q=` — категории (с путём и числом магазинов), ТЦ для лучшей категории, магазины по названию.
- `GET /search?category_id=` или `?q=` — магазины, сгруппированные по местам, премиум первыми;
  при пустом результате `similar_categories`.
- `GET /search/popular` — «Часто ищут»: запросы из истории вошедших за `POPULAR_DAYS` (30) дней,
  которые искали не меньше `POPULAR_MIN_USERS` (3) разных людей.
- История поиска: у гостя хранится на телефоне, сервер не участвует. У вошедшего — последние 20
  запросов в `/me/search-history` (`GET`, `POST {"queries": [...]}` новые первыми, `DELETE`,
  `DELETE /{id}`). После входа приложение отправляет свой локальный список в
  `POST /me/search-history/import`: он встаёт ниже сохранённых запросов.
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
- Ненужные файлы (удалённый магазин, заменённое фото, неотправленная форма):
  `python -m app.cli clean-media` считает их, с `--delete` удаляет. Трогает только загрузки старше
  7 дней, на которые не ссылается ни одна запись. Перед первым `--delete` запустите без него и
  проверьте, что `DATABASE_URL` и `MEDIA_DIR` от одного окружения: с чужой базой нужные файлы
  выглядят лишними. Потом можно поставить в cron раз в сутки.
- Лимит SMS-кодов: на номер 1 в минуту, 5 в час, 10 в сутки; на IP `OTP_PER_IP_HOUR` (60) и
  `OTP_PER_IP_DAY` (300). За прокси нужен `X-Forwarded-For` и `FORWARDED_ALLOW_IPS`: запросы с
  локального или частного адреса по IP не ограничиваются.
- Вход через Google / Apple включают `GOOGLE_CLIENT_IDS` и `APPLE_CLIENT_IDS`. Серверу нужен доступ
  к `www.googleapis.com` и `appleid.apple.com` (открытые ключи, раз в час).
- Push: `FCM_CREDENTIALS_FILE` — путь к ключу service account (Firebase console › Project settings ›
  Service accounts › Generate new private key). Файл держите вне репозитория, с правами только для
  пользователя сервиса; в Docker подключите его volume. Для iOS загрузите в Firebase APNs key.
  Серверу нужен доступ к `oauth2.googleapis.com` и `fcm.googleapis.com`. Токены удалённых
  приложений сервер удаляет сам.
- Перед запуском подключите реальный `SmsSender` (`app/modules/users/sms.py`).
