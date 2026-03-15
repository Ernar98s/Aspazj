# Local Catalog Project

Локальный fullstack-проект интернет-каталога товаров с корзиной, оформлением заказа, хранением данных в SQLite и уведомлением в Telegram.

Проект разделен на два независимых приложения:

- `client` — Vue 3 + Vite + Pinia + Vue Router
- `server` — Express + Prisma + SQLite

Данные товаров импортируются из `CSV` в базу через отдельный скрипт.

## Стек

- Frontend: Vue 3, Vite, Pinia, Vue Router, Axios
- Backend: Node.js, Express
- База данных: SQLite
- ORM: Prisma
- Импорт CSV: `csv-parser`
- Telegram: Bot API через HTTP-запрос

## Структура проекта

```text
.
├── client
│   ├── src
│   │   ├── api
│   │   ├── components
│   │   ├── composables
│   │   ├── router
│   │   ├── stores
│   │   ├── styles
│   │   └── views
│   ├── index.html
│   ├── package.json
│   └── vite.config.js
├── server
│   ├── data
│   │   └── products.csv
│   ├── prisma
│   │   └── schema.prisma
│   ├── scripts
│   │   └── importProducts.js
│   ├── src
│   │   ├── config
│   │   ├── controllers
│   │   ├── lib
│   │   ├── middleware
│   │   ├── repositories
│   │   ├── routes
│   │   ├── services
│   │   └── utils
│   ├── .env.example
│   └── package.json
├── output
│   ├── products.csv
│   └── products.json
├── package.json
└── README.md
```

## Что умеет проект

- каталог товаров с поиском, фильтром по категории и сортировкой по цене
- страница отдельного товара
- корзина с хранением в `localStorage`
- оформление заказа через форму
- сохранение заказа и позиций заказа в SQLite
- отправка уведомления в Telegram
- импорт товаров из `CSV`

## Backend API

### Products

- `GET /api/products`
  - query params: `search`, `category`, `sort=price_asc|price_desc`, `page`, `limit`
- `GET /api/products/:id`
- `GET /api/categories`

### Orders

- `POST /api/orders`

### Health

- `GET /api/health`

## Prisma schema

Основные сущности:

- `Product`
  - `id`
  - `sku`
  - `title`
  - `description`
  - `price`
  - `category`
  - `image`
  - `stock`
  - `createdAt`
  - `updatedAt`
- `Order`
  - `id`
  - `customerName`
  - `phone`
  - `address`
  - `comment`
  - `totalAmount`
  - `telegramSent`
  - `createdAt`
- `OrderItem`
  - `id`
  - `orderId`
  - `productId`
  - `titleSnapshot`
  - `priceSnapshot`
  - `quantity`

Схема лежит в [server/prisma/schema.prisma](/Users/ernarsh/Desktop/docs/AspazJ/server/prisma/schema.prisma).

## CSV импорт

Файл импорта:

- [server/data/products.csv](/Users/ernarsh/Desktop/docs/AspazJ/server/data/products.csv)

Поддерживаемые колонки:

- `title`
- `description`
- `price`
- `category`
- `image`
- `stock`
- `sku`

Если `sku` есть, импорт идет через `upsert` по `sku`.
Если `sku` пустой, товар ищется по паре `title + category` и обновляется без создания дубля.

## Переменные окружения

Шаблон:

- [server/.env.example](/Users/ernarsh/Desktop/docs/AspazJ/server/.env.example)

Создайте файл:

```bash
cp server/.env.example server/.env
```

Заполните:

```env
PORT=3001
DATABASE_URL="file:./dev.db"
TELEGRAM_BOT_TOKEN=
TELEGRAM_CHAT_ID=
CLIENT_URL=http://localhost:5173
```

## Что нужно заполнить вручную

- [server/.env](/Users/ernarsh/Desktop/docs/AspazJ/server/.env)
  - `TELEGRAM_BOT_TOKEN`
  - `TELEGRAM_CHAT_ID`

Если Telegram пока не нужен, проект все равно будет работать локально. Заказ сохранится в БД, а backend вернет предупреждение, что уведомление не отправлено.

## Установка зависимостей

Установка по отдельности:

```bash
npm install
npm install --prefix server
npm install --prefix client
```

Или:

```bash
npm install
npm run install:all
```

## Запуск по шагам

1. Создайте `server/.env` из шаблона.
2. Установите зависимости.
3. Сгенерируйте Prisma client:

```bash
npm run prisma:generate --prefix server
```

4. Выполните миграцию:

```bash
npm run prisma:migrate --prefix server
```

5. Импортируйте товары из CSV:

```bash
npm run import:products --prefix server
```

6. Запустите проект:

```bash
npm run dev
```

После запуска:

- frontend: [http://localhost:5173](http://localhost:5173)
- backend: [http://localhost:3001/api/health](http://localhost:3001/api/health)

## Команды запуска

### Корень проекта

```bash
npm run dev
npm run install:all
```

### Server

```bash
npm run dev --prefix server
npm run start --prefix server
npm run prisma:generate --prefix server
npm run prisma:migrate --prefix server
npm run import:products --prefix server
```

### Client

```bash
npm run dev --prefix client
npm run build --prefix client
npm run preview --prefix client
```

## Проверка работы

1. Откройте каталог.
2. Проверьте поиск, фильтр и сортировку.
3. Добавьте товары в корзину.
4. Перейдите на `checkout`.
5. Отправьте заказ.
6. Убедитесь, что:
   - заказ сохранился в SQLite
   - позиции заказа сохранились
   - Telegram-уведомление пришло, если токен и chat id заполнены

## Формат Telegram сообщения

Пример:

```text
Новый заказ #12
Дата: 2026-03-12 15:24:10
Имя: Ернар
Телефон: +7 700 000 00 00
Адрес: Алматы, Абая 10
Комментарий: Позвонить перед доставкой

Товары:
- Жарочный шкаф 1х2. Подовый с паром x 1 = 299 250 ₸
- Пароконвектомат x 2 = 1 200 000 ₸

Итого: 1 499 250 ₸
```

Фактический HTML-шаблон уведомления собирается в [server/src/services/telegramService.js](/Users/ernarsh/Desktop/docs/AspazJ/server/src/services/telegramService.js).

## Как получить Telegram bot token и chat id

### Bot token

1. Откройте [@BotFather](https://t.me/BotFather)
2. Выполните `/newbot`
3. Получите токен и вставьте в `TELEGRAM_BOT_TOKEN`

### Chat id

Простой способ:

1. Напишите сообщение вашему боту
2. Откройте в браузере:

```text
https://api.telegram.org/bot<YOUR_BOT_TOKEN>/getUpdates
```

3. Найдите `chat.id` в JSON-ответе
4. Сохраните его в `TELEGRAM_CHAT_ID`

## Основные файлы

- Frontend entry: [client/src/main.js](/Users/ernarsh/Desktop/docs/AspazJ/client/src/main.js)
- Router: [client/src/router/index.js](/Users/ernarsh/Desktop/docs/AspazJ/client/src/router/index.js)
- Cart store: [client/src/stores/cart.js](/Users/ernarsh/Desktop/docs/AspazJ/client/src/stores/cart.js)
- Backend app: [server/src/app.js](/Users/ernarsh/Desktop/docs/AspazJ/server/src/app.js)
- Products service: [server/src/services/productService.js](/Users/ernarsh/Desktop/docs/AspazJ/server/src/services/productService.js)
- Orders service: [server/src/services/orderService.js](/Users/ernarsh/Desktop/docs/AspazJ/server/src/services/orderService.js)
- CSV import: [server/scripts/importProducts.js](/Users/ernarsh/Desktop/docs/AspazJ/server/scripts/importProducts.js)

## Примечание по данным

`server/data/products.csv` уже подготовлен из ранее собранного каталога `proftorg.kz`, поэтому проект можно сразу использовать как локальный учебный интернет-каталог после установки зависимостей и выполнения импорта.
