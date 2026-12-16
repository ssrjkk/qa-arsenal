# qa-arsenal

> **Языки:** [English](README.md) · [Русский](README.ru.md)



**Единая QA-автоматизация для пяти площадок в одном моно-репозитории.** API-, UI-, load-,
базовые и Kafka-наборы тестов, объединённые из пяти отдельных репозиториев: один пайплайн,
единые стандарты и одно место для ревью изменений.

---

**Сайт:** https://ssrjkk.github.io/qa-arsenal/

## Скриншоты

Сняты с опубликованного сайта в настоящем браузере (Chrome, 1440×900 и 390×844).

| Главная | Разделы |
| --- | --- |
| <img src="docs/screenshots/home.jpg" width="420" alt="QA Arsenal — главная страница"> | <img src="docs/screenshots/content.jpg" width="420" alt="QA Arsenal — разделы сайта"> |

<p align="center"><img src="docs/screenshots/mobile.jpg" width="320" alt="QA Arsenal — мобильная версия"></p>

## Почему здесь пять репозиториев

Этот репозиторий не начинался как моно-репо. Он — результат консолидации **пяти независимых
репозиториев**, которые велись по отдельности:

| Бывший репозиторий | Язык | Переехал в |
|--------------------|------|------------|
| `hh-api-tests` | Python | `hh/api` |
| `hh-playwright` | TypeScript | `hh/ui` |
| `guap-tests-python` | Python | `guap/python` |
| `guap-tests-go` | Go | `guap/go` |
| `amocrm-tests` | Python | `amocrm` |

Каждый таргет по-прежнему живёт в своей самодостаточной директории (свои зависимости,
фикстуры, Docker-файлы) и может разрабатываться и запускаться независимо. Моно-репо добавляет
общую ценность:

- **Один CI-пайплайн** — каждый таргет проверяется на каждый push/PR (`.github/workflows/ci.yml`).
- **Одна точка ревью** — сквозные изменения попадают в один pull request.
- **Единые соглашения** — корневой `Makefile`, `.gitignore`, `.gitattributes`, лицензия.
- **Одно место для поиска** — весь QA-портфель виден из одного README.

---

## Что внутри

| Таргет | Площадка | Покрытие | Стек |
|--------|----------|----------|------|
| `hh/api` | внешний API | REST API, контракты, безопасность, производительность | Python 3.12, pytest, Pydantic v2, requests |
| `hh/ui` | локальный стенд Express | UI + API | TypeScript, Playwright, Page Object Model |
| `guap/python` | guap.ru | API, UI, load, SQL | Python, pytest, Selenium, k6 |
| `guap/go` | guap.ru | API, SQL-задачи | Go 1.21 |
| `amocrm` | amoCRM | API, БД, Kafka, load, UI, кроссбраузер | Python, pytest, Playwright, Locust, Selenium Grid |

```
qa-arsenal/
├── hh/                      # внешний API, без чужого кабинета
│   ├── api/                 #   REST API тесты   — Python/pytest (101: 74 unit + 27 integration)
│   └── ui/                  #   E2E UI тесты     — TypeScript/Playwright + vitest unit (73)
├── guap/                    # guap.ru
│   ├── python/              #   API + UI + load + SQL — Python/pytest (69: 39 unit + 30 integration)
│   └── go/                  #   API тесты + SQL-задачи — Go (62: 22 unit + 40 integration)
└── amocrm/                  # amoCRM — API, БД, Kafka, load, UI, кроссбраузер (275: 59 unit + 216 integration)
```

## Статус таргетов

| Таргет | Тестов | Hermetic в CI | Зрелость |
|--------|-------:|--------------:|----------|
| `hh/api` | 101 (74 unit + 27 integration) | 74 unit + контракты | зрелый — слоистая архитектура, моки, валидация |
| `hh/ui` | 73 (48 unit + 25 Playwright) | 48 unit + 25 Playwright + typecheck + lint | в CI используется локальный сервер |
| `guap/python` | 69 (39 unit + 30 integration) | 39 unit | рабочий |
| `guap/go` | 62 (22 unit + 40 integration) | 22 unit + build + vet | рабочий |
| `amocrm` | 275 (59 unit + 216 integration) | 59 unit | зрелый — крупнейший, мульти-пайплайн (API/БД/Kafka/UI/load) |

## Известные ограничения (честно)

- **Интеграционные тесты требуют живых API и credentials** (`.env`). Они *не* выполняются в CI —
  CI проверяет только hermetic unit-тесты и здоровье сборки. Зелёный пайплайн **не** доказывает,
  что интеграционные наборы проходят; запускайте `make test` локально с реальным `.env`.
- **Нет гейта по покрытию** — у части таргетов есть конфиг coverage, но моно-репо не блокирует
  мержи по порогу покрытия.
- **`hh/ui`** проверяет регистрацию, вход и списки задач на локальном тестовом сервере. Чужой кабинет эти тесты не открывают и заявки не отправляют.
- **Стиль кода различается между таргетами** — каждый строился независимо со своим стеком и
  конвенциями. Моно-репо стандартизует *интерфейс* (Makefile, CI, README), но не внутренности.
- **`amocrm` тяжёлый** — крупнейший набор; полный локальный запуск требует PostgreSQL, Kafka,
  Selenium Grid и Elasticsearch (см. его `docker-compose`).

---

## Быстрый старт

```sh
# прогнать все таргеты (нужны .env файлы и живые API)
make test

# hermetic-проверки без внешних зависимостей (то же, что CI)
make check

# отдельные таргеты
make test-hh-api      # внешний API
make test-hh-ui       # Playwright (UI + API)
make test-guap-py     # guap.ru Python
make test-guap-go     # guap.ru Go
make test-amocrm      # amoCRM

# установить все зависимости
make deps
```

Без `make`:

```sh
# внешний API (Python)
cd hh/api && pip install -r requirements.txt && pytest

# UI на локальном стенде (Playwright)
cd hh/ui && npm ci && npx playwright install --with-deps chromium && npm test

# guap.ru (Go)
cd guap/go && go test ./...

# guap.ru (Python)
cd guap/python && pip install -r requirements.txt && pytest

# amoCRM
cd amocrm && pip install -r requirements.txt && pytest
```

Каждому таргету нужен свой `.env` (скопируйте `.env.example` из директории и заполните
реальные значения). Полные инструкции по запуску — в README каждого таргета.

---

## CI

`.github/workflows/ci.yml` запускается на каждый push/PR и представляет собой **hermetic-проверку
здоровья** — ей не нужны реальные credentials:

| Джоба | Что выполняется |
|-------|-----------------|
| `hh/api` | 74 unit + контрактные тесты (замер coverage) |
| `hh/ui` | 48 unit-тестов (`vitest run`) + 25 Playwright + typecheck + lint |
| `guap/python` | 39 unit-тестов (замер coverage) + `pytest --collect-only` |
| `guap/go` | `go build ./...` + `go vet ./...` + `go test ./unit/...` |
| `amocrm` | 59 unit-тестов (замер coverage) + `pytest --collect-only` |

Живые вызовы чужих кабинетов в обычный прогон не входят. Playwright идёт против
работающего приложения) требуют credentials из `.env` и запускаются **локально** (`make test`)
или по расписанию с секретами. В CI без credentials они исключаются, поэтому пайплайн остаётся
зелёным и сигнализирует только о реальных проблемах.

---

## Участие

См. [CONTRIBUTING.md](CONTRIBUTING.md) — как добавить таргет, запускать проверки и что должно
быть в pull request. Сообщение об уязвимостях: см. [SECURITY.md](SECURITY.md).

## Архив истории

Оригинальная история коммитов консолидированных репозиториев сохранена **в этом репозитории**,
в отдельных тегах `history/*`:

| Тег | Прежний репозиторий | Стек |
|-----|---------------------|------|
| `history/hh-playwright` | `hh-playwright` | TypeScript, Playwright |
| `history/guap-tests-go` | `guap-tests-go` | Go |
| `history/amocrm-tests` | `amocrm-tests` | Python, pytest |

```sh
# посмотреть оригинальную историю консолидированного репо
git fetch origin --tags
git log history/hh-playwright --oneline
git checkout history/amocrm-tests
```

`hh-api-tests` и `guap-tests-python` были удалены до консолидации; их код включён сюда, но их
git-история утрачена.

## Лицензия

MIT — см. [LICENSE](LICENSE).

## Установка

```bash
git clone https://github.com/ssrjkk/qa-arsenal.git
cd qa-arsenal
pip install -r requirements.txt
```

## Использование

```bash
python main.py
```

**Сделано [ssrjkk](https://github.com/ssrjkk).**
