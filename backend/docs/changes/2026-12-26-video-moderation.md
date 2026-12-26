# 2026-12-26 — модерация видео

Все пути — с префиксом `/api/v1`. Есть миграция `e5a9c3b7d182`: уже загруженные видео остаются
опубликованными.

## Что изменилось

Видео продавца больше не попадает в ленту сразу. После `POST /seller/shops/{shop_id}/videos` у него
`status: "pending"`, и до одобрения его нет в `GET /videos`, `GET /videos/shops` и
`GET /shops/{id}/videos`. Формат публичных ответов прежний.

## Для админки

| Метод | Что делает |
|---|---|
| `GET /admin/videos?status=pending` | очередь на проверку; `status`: `pending`, `approved`, `rejected`, без него — все |
| `POST /admin/videos/{id}/approve` | опубликовать |
| `POST /admin/videos/{id}/reject` | отклонить, тело `{"comment": "..."}` обязательно (1–1000 символов) |

- В ответах `/admin/videos` добавлены `status` и `admin_comment`.
- `409 already_reviewed` — видео уже проверено. Опубликованное видео убирает
  `DELETE /admin/videos/{id}`.
- `POST /admin/shops/{shop_id}/videos` публикует сразу, без проверки.

## Для приложения («Мои видео»)

`GET` и `POST /seller/shops/{shop_id}/videos` возвращают `status` и `admin_comment`: `pending` —
«На проверке», `rejected` — «Отклонено» с причиной. Отклонённое видео продавец удаляет и загружает
новое. Ожидающие и отклонённые видео входят в лимит 30 на магазин.
