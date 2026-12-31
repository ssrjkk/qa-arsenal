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

- **Один CI-пайплайн** — каждый таргет проверяется при push в main и pull request (`.github/workflows/ci.yml`).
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
│   ├── api/                 #   REST API тесты   — Python/pytest
│   └── ui/                  #   E2E UI тесты     — TypeScript/Playwright + vitest unit
├── guap/                    # guap.ru
│   ├── python/              #   API + UI + load + SQL — Python/pytest
│   └── go/                  #   API тесты + SQL-задачи — Go
└── amocrm/                  # amoCRM — API, БД, Kafka, load, UI, кроссбраузер
```

## Статус таргетов

| Таргет | Проверки в CI | Остальные тесты |
|--------|---------------|-----------------|
| `hh/api` | pytest без маркера integration: unit, контракты и моки | Тесты живого API |
| `hh/ui` | Vitest, Playwright на локальном mock-сервере, типизация и линтер | Локальные UI/API сценарии |
| `guap/python` | Unit-тесты, проверка импорта и сбор списка тестов | API, Selenium, нагрузка и SQL в тестовой среде |
| `guap/go` | Unit-тесты, build и vet | API и SQL задачи в тестовой среде |
| `amocrm` | Unit-тесты, проверка импорта и сбор списка тестов | API/БД/Kafka/UI/load в тестовой среде |

Актуальное количество выполненных, пропущенных и собранных тестов смотрите в
[логах CI](https://github.com/ssrjkk/qa-arsenal/actions/workflows/ci.yml):
параметризация и наборы проверок меняются между коммитами.

## Известные ограничения (честно)

- **Интеграционные тесты требуют живых API и credentials** (`.env`). Они *не* выполняются в CI —
  CI проверяет hermetic unit-тесты, локальный UI-набор и здоровье сборки. Зелёный пайплайн **не** доказывает,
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

Нужны Python 3.12, Node.js 24 с npm, Go 1.21+ и GNU Make.
На Windows Makefile работает с GNU Make и совместимой оболочкой; ниже также
есть вариант запуска без Make.

```sh
git clone https://github.com/ssrjkk/qa-arsenal.git
cd qa-arsenal
make deps             # отдельные Python venv, зависимости Node и Go
make check            # проверка по умолчанию, без credentials для живых API
```

В локальную проверку входят Python и Go unit-тесты, unit-тесты, типизация и линтер
TypeScript, а также сбор списка оставшихся Python-тестов без запуска внешних
интеграций. Для установки зависимостей может понадобиться интернет. В CI
дополнительно измеряется coverage, проводится аудит зависимостей и запускается
Playwright на локальном mock-сервере.

После установки зависимостей локальный UI-набор Playwright можно запустить отдельно:

```sh
cd hh/ui
npx playwright install chromium
npm test
```

В Linux, если не хватает системных библиотек браузера, используйте
`npx playwright install --with-deps chromium`. Оставьте `BASE_URL` незаданным,
чтобы использовать локальный mock-сервер.

Без Make, из свежего клона, в Bash:

```sh
(cd hh/api && python -m venv .venv && .venv/bin/python -m pip install -r requirements.txt && .venv/bin/python -m pytest -m "not integration" -q)
(cd hh/ui && npm ci && npm run test:unit && npm run typecheck && npm run lint)
(cd guap/python && python -m venv .venv && .venv/bin/python -m pip install -r requirements.txt && .venv/bin/python -m pytest -q unit_tests/)
(cd guap/go && go build ./... && go vet ./... && go test ./unit/...)
(cd amocrm && python -m venv .venv && .venv/bin/python -m pip install -r requirements.txt && .venv/bin/python -m pytest -q unit_tests/)
```

На Windows замените `.venv/bin/python` на `.venv/Scripts/python.exe`, а в PowerShell
выполняйте команды по отдельности в директории соответствующего таргета без скобок
Bash. Дополнительные настройки есть в README каждого таргета.

Полные интеграционные наборы запускаются только явно: подготовьте тестовые
окружения и заполните свой `.env` на основе `.env.example`. Для проверки по
умолчанию credentials не требуются. Не направляйте тесты на аккаунты и системы,
которыми вы не владеете или на тестирование которых нет разрешения.

```sh
make test              # полные наборы, включая живые интеграции
make test-hh-api       # внешний API
make test-hh-ui        # локальный Playwright (UI + API)
make test-guap-py      # guap.ru Python
make test-guap-go      # guap.ru Go
make test-amocrm       # amoCRM
```

Инструкции по таргетам: [hh/api](hh/api/README.md), [hh/ui](hh/ui/README.md),
[guap/python](guap/python/README.md), [guap/go](guap/go/README.md), [amoCRM](amocrm/README.md).

---

## CI

`.github/workflows/ci.yml` запускается на каждый push/PR и представляет собой **hermetic-проверку
здоровья** — ей не нужны реальные credentials:

| Джоба | Что выполняется |
|-------|-----------------|
| `hh/api` | Unit + контрактные тесты (замер coverage) |
| `hh/ui` | Unit-тесты (`vitest run`) + локальный Playwright + typecheck + lint |
| `guap/python` | Unit-тесты (замер coverage) + `pytest --collect-only` |
| `guap/go` | `go build ./...` + `go vet ./...` + `go test ./unit/...` |
| `amocrm` | Unit-тесты (замер coverage) + `pytest --collect-only` |

Живые API-интеграции исключены из CI и требуют разрешённых тестовых окружений.
Playwright запускается на локальном mock-сервере, а не в чужих кабинетах. Зелёный
пайплайн подтверждает прохождение перечисленных проверок, но не всех интеграций.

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

**Сделано [ssrjkk](https://github.com/ssrjkk).**
