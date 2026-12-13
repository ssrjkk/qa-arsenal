# hh/ui — тесты регистрации, входа и списков задач

Проект проверяет HTTP API и формы в Chromium на локальном тестовом сервере Express. Данные живут в памяти процесса. Для запуска не нужны учётная запись hh.ru и доступ к сайту.

## Запуск из каталога hh/ui

Используйте Node.js 24, как в CI. Для установки пакетов и браузера нужен интернет.

```bash
npm ci
npm run test:unit
npm run typecheck
npm run lint
npx playwright install --with-deps chromium
npm test
```

Playwright запускает `mock-server.js`, ждёт успешного ответа `/health` и завершает процесс после тестов. Освободите порт 3000 перед запуском. Если вы уже подняли свой тестовый сервер, передайте его адрес через `BASE_URL`. Для отдельного API можно задать `API_BASE_URL`.

## Запуск в Docker

Из этого же каталога выполните команду

```bash
npm run docker:compose
```

Если Node.js на хосте не установлен, используйте `docker compose up --build --exit-code-from tests`. Compose собирает два сервиса и запускает тесты во внутренней сети без публикации портов. Итоговый код возврата берётся у сервиса `tests`. После просмотра отчёта выполните `docker compose down`.

## Что проверяется

- 48 модульных тестов Vitest проверяют вспомогательные функции и API-клиент.
- 25 сценариев Playwright покрывают 15 проверок API и 10 проверок интерфейса. Отдельные группы запускаются командами `npm run test:api` и `npm run test:smoke`.
- GitHub Actions запускает проверку типов, ESLint, аудит зависимостей, модульные тесты и Playwright при открытии PR и обновлении main.

HTML-отчёт доступен через `npm run test:report` после запуска Playwright. Результаты сохраняются в `playwright-report/` и `test-results/`.

[GitHub](https://github.com/ssrjkk) · [Telegram](https://t.me/ssrjkk) · [Email](mailto:ray013lefe@gmail.com)
