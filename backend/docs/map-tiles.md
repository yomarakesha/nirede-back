# Карта: свои тайлы на тестовом сервере

Внешние тайл-сервисы (OSM, Google, Mapbox, Яндекс) не используем. В Туркменистане они работают
нестабильно, а правила `tile.openstreetmap.org` запрещают нагрузку от приложений. Подложку карты
отдаёт наш сервер.

## Что лежит на сервере

| | |
|---|---|
| Файл | `http://216.250.10.134/nirede/tiles/tm.pmtiles` |
| Формат | [PMTiles v3](https://docs.protomaps.com/pmtiles/), векторные тайлы (MVT, gzip) |
| Схема слоёв | [Protomaps basemap](https://docs.protomaps.com/basemaps/layers) |
| Покрытие | Туркменистан, bbox `52.4,35.1,66.7,42.8` (lng/lat; захватывает края соседей) |
| Зум | 0–15 (дальше 15 клиент растягивает тайлы сам, `overzoom`) |
| Данные | OpenStreetMap от 2026-12-11 |
| Размер | 267 MB |
| Атрибуция | **обязательна**: `© OpenStreetMap` |

Файл не открывается в браузере напрямую — это бинарный архив. Клиент читает из него только нужные
куски через HTTP `Range`-запросы. Сервер отдаёт `206 Partial Content`, CORS открыт
(`Access-Control-Allow-Origin: *`), кеш — сутки.

Сервер пока работает по **http**. Страница, открытая по https, не сможет загрузить тайлы
(mixed content). Когда у сервера появится домен с https, поменяется только адрес.

## Шрифты и иконки

Для подписей (названия улиц, районов) MapLibre нужны шрифты (glyphs), для иконок — спрайты. На нашем
сервере их пока **нет**. Временно берём их у Protomaps:

- glyphs: `https://protomaps.github.io/basemaps-assets/fonts/{fontstack}/{range}.pbf`
- sprite: `https://protomaps.github.io/basemaps-assets/sprites/v4/light`

Если они не грузятся, карта всё равно рисуется, но без подписей. Позже положим их к себе в
`/nirede/tiles/fonts/` и `/nirede/tiles/sprites/` — поменяются только эти два адреса.

## Web (React-админка): MapLibre GL JS

```sh
npm i maplibre-gl pmtiles @protomaps/basemaps
```

```ts
import maplibregl from "maplibre-gl";
import "maplibre-gl/dist/maplibre-gl.css";
import { Protocol } from "pmtiles";
import { layers, namedFlavor } from "@protomaps/basemaps";

// один раз на всё приложение
maplibregl.addProtocol("pmtiles", new Protocol().tile);

const TILES = "pmtiles://http://216.250.10.134/nirede/tiles/tm.pmtiles";
const ASSETS = "https://protomaps.github.io/basemaps-assets";

export function createMap(container: HTMLElement) {
  return new maplibregl.Map({
    container,
    center: [58.38, 37.95], // Ашхабад, порядок [lng, lat]
    zoom: 12,
    maxBounds: [[52.4, 35.1], [66.7, 42.8]],
    style: {
      version: 8,
      glyphs: `${ASSETS}/fonts/{fontstack}/{range}.pbf`,
      sprite: `${ASSETS}/sprites/v4/light`,
      sources: {
        protomaps: {
          type: "vector",
          url: TILES,
          attribution: "© OpenStreetMap",
        },
      },
      layers: layers("protomaps", namedFlavor("light"), { lang: "ru" }),
    },
  });
}
```

Булавка и выбор точки (форма магазина или места):

```ts
const marker = new maplibregl.Marker({ draggable: true })
  .setLngLat([lng, lat])
  .addTo(map);

marker.on("dragend", () => {
  const { lng, lat } = marker.getLngLat();
  // в API — округлить до 6 знаков после запятой, иначе 422
});

map.on("click", (e) => marker.setLngLat(e.lngLat));
```

Тёмная тема: `namedFlavor("dark")` и `sprites/v4/dark`. Язык подписей: `lang: "ru"`, `"en"` и т.д.
Где в OSM нет перевода, показывается местное название.

## Мобильное приложение

- **Android / iOS:** MapLibre Native. Свежие версии понимают `pmtiles://` сами. Проверьте это в
  своей версии SDK.
- **Flutter:** `maplibre_gl`. Поддержка `pmtiles://` зависит от версии нативного MapLibre внутри.

Стиль для мобилки — тот же JSON, что собирается в web-примере. Его можно сгенерировать один раз
(`JSON.stringify(style)`) и положить в приложение.

Если SDK не понимает `pmtiles://`, скажите бэкенду. Тогда поднимем отдачу обычных
`/{z}/{x}/{y}.mvt` через `pmtiles serve` за nginx.

## Координаты в API

Все пути — с префиксом `http://216.250.10.134/nirede/api/v1`.

| Где | Поля |
|---|---|
| Места: ТЦ, базары, толкучки (`GET /malls`, `GET /malls/{id}`) | `lat`, `lng` |
| Точки магазина (`locations[]` в ответах магазинов) | `lat`, `lng`, `address` |

- В ответах `lat`/`lng` — числа (`37.9137`, `58.3797`) или `null`.
- У отдельного магазина (без места) координаты свои, они обязательны.
- У магазина в ТЦ, на базаре или на толкучке своих координат нет. Булавка — это точка самого места.
- В запросах `lat` — от −90 до 90, `lng` — от −180 до 180, не больше 6 знаков после запятой
  (иначе `422`). Можно слать числом или строкой.
- Внимание: MapLibre везде принимает `[lng, lat]`, API отдаёт поля `lat`, `lng`. Не перепутайте порядок.

Полная схема — `backend/docs/api/openapi.json` или Swagger: `http://216.250.10.134/nirede/docs`.
