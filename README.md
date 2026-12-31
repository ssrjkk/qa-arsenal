# qa-arsenal







> **Languages:** [English](README.md) · [Русский](README.ru.md)



**Unified QA automation for five target platforms in one monorepo.** API, UI, load, database and
Kafka test suites, consolidated from five separate repositories so they share one pipeline, one
set of standards and one place to review changes.

---

**Site:** https://ssrjkk.github.io/qa-arsenal/

## Screenshots

Captured from the published site in a real browser (Chrome, 1440×900 and 390×844).

| Home | Sections |
| --- | --- |
| <img src="docs/screenshots/home.jpg" width="420" alt="QA Arsenal — landing page"> | <img src="docs/screenshots/content.jpg" width="420" alt="QA Arsenal — site sections"> |

<p align="center"><img src="docs/screenshots/mobile.jpg" width="320" alt="QA Arsenal — mobile view"></p>

## Why five repositories live here

This repo did not start as a monorepo. It is the result of consolidating **five independent
repositories** that were maintained separately:

| Former repository | Language | Moved to |
|-------------------|----------|----------|
| `hh-api-tests` | Python | `hh/api` |
| `hh-playwright` | TypeScript | `hh/ui` |
| `guap-tests-python` | Python | `guap/python` |
| `guap-tests-go` | Go | `guap/go` |
| `amocrm-tests` | Python | `amocrm` |

Each target still lives in its own self-contained directory (own dependencies, fixtures,
Docker files), so it can be developed and run independently. The monorepo only adds shared
value on top:

- **One CI pipeline** — every target is checked on pushes to main and on pull requests (`.github/workflows/ci.yml`).
- **One review surface** — cross-cutting changes land in a single pull request.
- **One set of conventions** — root `Makefile`, `.gitignore`, `.gitattributes`, license.
- **One place to discover** — the whole QA portfolio is visible from a single README.

---

## What is inside

| Target | Platform | Coverage | Stack |
|--------|----------|----------|-------|
| `hh/api` | external API | REST API, contracts, security, performance | Python 3.12, pytest, Pydantic v2, requests |
| `hh/ui` | local Express app | UI + API | TypeScript, Playwright, Page Object Model |
| `guap/python` | guap.ru | API, UI, load, SQL | Python, pytest, Selenium, k6 |
| `guap/go` | guap.ru | API, SQL tasks | Go 1.21 |
| `amocrm` | amoCRM | API, DB, Kafka, load, UI, cross-browser | Python, pytest, Playwright, Locust, Selenium Grid |

```
qa-arsenal/
├── hh/                      # external API suite, no live cabinet
│   ├── api/                 #   REST API tests   — Python/pytest
│   └── ui/                  #   E2E UI tests     — TypeScript/Playwright + vitest unit
├── guap/                    # guap.ru
│   ├── python/              #   API + UI + load + SQL — Python/pytest
│   └── go/                  #   API tests + SQL tasks — Go
└── amocrm/                  # amoCRM — API, DB, Kafka, load, UI, cross-browser
```

## Target status

| Target | Checks in CI | Other tests |
|--------|--------------|-------------|
| `hh/api` | pytest excluding the integration marker: units, contracts and mocks | Live API tests |
| `hh/ui` | Vitest, Playwright on a local mock, typecheck and lint | Local UI/API scenarios |
| `guap/python` | Unit tests, import and collection checks | API, Selenium, load and SQL in a test environment |
| `guap/go` | Unit tests, build and vet | API and SQL tasks in a test environment |
| `amocrm` | Unit tests, import and collection checks | API/DB/Kafka/UI/load in a test environment |

See the [CI logs](https://github.com/ssrjkk/qa-arsenal/actions/workflows/ci.yml) for
the current counts of executed, deselected and collected tests; parametrization
and test markers evolve across commits.

## Known limitations (honest)

- **Integration tests need live APIs and credentials** (`.env`). They are *not* run in CI — CI
  checks hermetic units, the local UI suite and build health. A green pipeline does **not** prove the
  integration suites pass; run `make test` locally with a real `.env` for that.
- **No coverage gate** — some targets carry coverage config, but the monorepo does not enforce a
  coverage threshold on merges.
- **`hh/ui`** checks authentication and task lists against a local mock server. The suite does not open a third-party cabinet and does not send applications.
- **Code style differs between targets** — each was built independently with its own stack and
  conventions. The monorepo standardizes the *interface* (Makefile, CI, README), not the internals.
- **`amocrm` is heavy** — the biggest suite; a full local run needs PostgreSQL, Kafka, Selenium
  Grid and Elasticsearch (see its `docker-compose`).

---

## Quick start

Requires Python 3.12, Node.js 24 with npm, Go 1.21+ and GNU Make.
On Windows, the Makefile supports GNU Make with a compatible shell; the commands
below also provide a Bash / PowerShell alternative without Make.

```sh
git clone https://github.com/ssrjkk/qa-arsenal.git
cd qa-arsenal
make deps             # separate Python venvs and Node/Go dependencies
make check            # default: offline checks, no live API credentials
```

The default checks run Python and Go unit suites, TypeScript unit/type/lint checks,
and collect the remaining Python tests without executing live integrations.
Dependency installation may need network access. CI also runs coverage reporting,
a dependency audit and Playwright against the local mock.

After installing dependencies, run the local Playwright UI suite explicitly:

```sh
cd hh/ui
npx playwright install chromium
npm test
```

On Linux, use `npx playwright install --with-deps chromium` if browser system libraries are missing.
Leave `BASE_URL` unset so the local mock server is used.

Without Make, from a fresh clone, in Bash:

```sh
(cd hh/api && python -m venv .venv && .venv/bin/python -m pip install -r requirements.txt && .venv/bin/python -m pytest -m "not integration" -q)
(cd hh/ui && npm ci && npm run test:unit && npm run typecheck && npm run lint)
(cd guap/python && python -m venv .venv && .venv/bin/python -m pip install -r requirements.txt && .venv/bin/python -m pytest -q unit_tests/)
(cd guap/go && go build ./... && go vet ./... && go test ./unit/...)
(cd amocrm && python -m venv .venv && .venv/bin/python -m pip install -r requirements.txt && .venv/bin/python -m pytest -q unit_tests/)
```

On Windows, use `.venv/Scripts/python.exe` instead of `.venv/bin/python`.
In PowerShell, run each target's commands within its directory rather than using
Bash subshell syntax. See the linked per-target READMEs for prerequisites.

Full integration suites are deliberate opt-in: set up the correct test environments
and copy each integration target's `.env.example` before running them. Credentials
are not required for the default checks. Never point tests at an account or system
you do not control or have authorization to test.

```sh
make test              # full suites, including live integrations
make test-hh-api       # external API suite
make test-hh-ui        # local Playwright (UI + API)
make test-guap-py      # guap.ru Python
make test-guap-go      # guap.ru Go
make test-amocrm       # amoCRM
```

Target instructions: [hh/api](hh/api/README.md), [hh/ui](hh/ui/README.md),
[guap/python](guap/python/README.md), [guap/go](guap/go/README.md), [amoCRM](amocrm/README.md).

---

## CI

`.github/workflows/ci.yml` runs on every push/PR and is a **hermetic health check** — it never
needs real credentials:

| job | what runs |
|-----|-----------|
| `hh/api` | Unit + contract tests (coverage measured) |
| `hh/ui` | Unit tests (`vitest run`) + local Playwright + typecheck + lint |
| `guap/python` | Unit tests (coverage measured) + `pytest --collect-only` |
| `guap/go` | `go build ./...` + `go vet ./...` + `go test ./unit/...` |
| `amocrm` | Unit tests (coverage measured) + `pytest --collect-only` |

Live API integrations are excluded from CI and require authorized test environments.
Playwright runs against a local mock app, not a third-party cabinet. A green pipeline signals
that the documented hermetic checks passed, not that every live integration works.

---

## Contributing

See [CONTRIBUTING.md](CONTRIBUTING.md) — how to add a target, run checks, and what a pull
request must satisfy. Security reporting: see [SECURITY.md](SECURITY.md).

## History archive

The original commit history of the consolidated repositories is preserved **in this repo**,
on dedicated `history/*` tags:

| Tag | Former repository | Stack |
|-----|-------------------|-------|
| `history/hh-playwright` | `hh-playwright` | TypeScript, Playwright |
| `history/guap-tests-go` | `guap-tests-go` | Go |
| `history/amocrm-tests` | `amocrm-tests` | Python, pytest |

```sh
# browse the original history of a consolidated repo
git fetch origin --tags
git log history/hh-playwright --oneline
git checkout history/amocrm-tests
```

`hh-api-tests` and `guap-tests-python` were deleted before consolidation; their code is included
in this repo, but their git history was lost.

## License

MIT — see [LICENSE](LICENSE).

---

**SSRJKK** — [GitHub](https://github.com/ssrjkk) · [Telegram](https://t.me/ssrjkk) · [Projects hub](https://ssrjkk.github.io/) · [Bot catalogue](https://t.me/ssrjkk_bot)

**Made by [ssrjkk](https://github.com/ssrjkk).**
