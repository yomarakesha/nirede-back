# 2026-12-09 — исправления после ревью Redesign 2.0

Ревью коммитов `3d97cb4` (упрощение схемы) и `2903bd9` (видео только для продавцов) по двум
осям: стандарты кода и соответствие спецификации. Здесь — что изменено по итогам.

## Изменения API (влияют на мобильное приложение и админку)

| Где | Было | Стало |
|---|---|---|
| Категория акции (`POST/PATCH` акций, админ и продавец) | категория магазина, её родитель или потомок | только одна из категорий самого магазина; иначе `422 category_not_sold_by_shop` |
| Ошибка процента в `PATCH /admin/promotions/{id}` | `422 discount_percent_mismatch` | `422 discount_percent_required` или `422 discount_percent_not_allowed` |
| `PATCH /seller/shops/{id}` | без точек; нужна активная подписка | принимает `locations` (адрес + булавка или место в ТЦ/на базаре); подписка не нужна, нужен только одобренный магазин владельца |
| Точка отдельного магазина (админ, `POST /me/shops`, продавец) | булавка обязательна только в `POST /me/shops` | `lat` и `lng` обязательны везде; иначе `422 pin_required` |
| `POST /admin/shops/{id}/approve` | без тела | необязательное тело `{"subscription": {"amount", "days", "note"}}` — первая подписка в той же транзакции |
| `POST /admin/shops/{id}/approve` | одобрял любой pending-магазин | магазин без категорий: `409 shop_has_no_categories` |
| `ShopBrief.promotion.kind` в схеме | `string` | enum `discount` / `promo` (значения те же) |

Создание акций продавцом (`POST /seller/shops/{id}/promotions`) по-прежнему требует активную
подписку (`403 subscription_required`).

Не менялось (решено оставить): лента уведомлений отдаёт `text_ru` и `text_tk`, язык выбирает
клиент, как во всём API. Дополнительные эндпоинты из `3d97cb4` (`GET /promotions/{id}`,
фильтр `category_id` в `/promotions`, `DELETE /seller/promotions/{id}`, `root_category`,
бейдж акции в `ShopBrief`) остаются.

## Миграция

Миграция `7c3f1a9e2b44` уже применена на сервере, поэтому её `upgrade` не тронут.
Исправлен только `downgrade`: магазины в статусе `pending` / `rejected` возвращаются в
`seller_applications` и удаляются из `shops`, а не всплывают как живые магазины.
Новых миграций нет.

Что `upgrade` потерял и не восстановить (таблица `seller_applications` удалена):
заявки на существующий магазин («Это ваш магазин?») и заявки без места; у перенесённых
заявок нет категорий. Такие магазины видны в `GET /admin/shops?status=pending`; админ
добавляет категории через `PATCH /admin/shops/{id}`, иначе одобрение вернёт
`409 shop_has_no_categories`.

## Код (без изменения поведения)

- `PromotionKind` перенесён в `app/enums.py`; правило «процент только у скидки» — одна функция
  `discount_error` в `promotions/models.py` для схемы и для `PATCH`.
- `app/promo_text.py` принимает саму акцию вместо пары `kind` + `percent`.
- `promotions/service.texts()` переписан без вложенных лямбд; строка `promotion_not_found` —
  одна константа.
- `crud.rows_by_id` — общая загрузка «строки по id» для `notifications.to_out` и
  `promotions.to_out`.
- `malls/service.py`: импорты из `shops` вынесены наверх модуля (цикла нет).
- `SubscriptionIn` / `SubscriptionOut` перенесены в `shops/schemas.py`; `ReviewIn` импортируется
  из `shops/schemas.py` напрямую.
- Роутер загрузок из приложения переименован в `uploads.app_router` (путь `/seller/uploads` тот же).
- `sellers/service.py`: `owned_approved_shop` (правка магазина) и `shop_for_new_promotion`
  (акция, с проверкой подписки) вместо `check_seller_can_edit`; статус сравнивается через
  `ModerationStatus`.

## Документация

- `backend/README.md` — поток продавца, правило категории акции, булавка.
- `docs/superpowers/specs/2026-11-23-nirede-backend-design.md` — пометка, какие разделы
  заменены Redesign 2.0.
- OpenAPI, Postman и Insomnia пересобраны.

## Проверка

`uv run pytest -q` — все тесты проходят (новые: правка точек владельцем, правка без подписки,
одобрение с подпиской, отказ без категорий, строгая категория акции, булавка в админке).
`uv run ruff check . && uv run ruff format --check .` — чисто.
