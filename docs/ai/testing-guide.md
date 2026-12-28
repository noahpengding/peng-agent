# Testing and Quality Guide

## 1. Test Strategy Summary
The repository employs an asymmetric testing strategy. The Python backend is strictly tested using isolated unit tests with rigid mocking and coverage tracking. Conversely, both the Web and Mobile frontends completely lack testing frameworks and rely solely on static analysis (linting) and TypeScript compilation for quality assurance. CI pipelines enforce these quality gates before allowing builds.

## 2. Test Frameworks by Area

### `/server` (Backend)
- **Framework**: `unittest` (Standard Library)
- **Coverage**: `coverage`
- **Linting & Formatting**: `ruff`
- **Package Management**: `uv`

### `/app/web` (Web Frontend)
- **Framework**: *None* (No Jest, Vitest, Cypress, or Playwright)
- **Linting & Formatting**: `eslint`, `prettier`
- **Package Management**: `bun`

### `/app/mobile` (Mobile Frontend)
- **Framework**: *None* (No Jest, Detox, or Appium)
- **Linting**: `eslint`
- **Package Management**: `bun`

## 3. How to Run Each Test Suite

| Area | Framework | Command | Test path | Notes |
|---|---|---|---|---|
| Backend | `unittest` | `uv run python -m unittest discover -s test` | `server/test/` | Runs isolated unit tests |
| Backend | `coverage` | `uv run --with coverage coverage run -m unittest discover test` | `server/test/` | Generates coverage metrics |
| Web | N/A | N/A | N/A | Testing missing |
| Mobile | N/A | N/A | N/A | Testing missing |

## 4. How to Run Lint/Format/Typecheck

- Run `cd server && uv tool run ruff@0.17.8 check` for backend linting. Append `--fix` to apply safe fixes locally.
- **Web Linting**: `cd app/web && bun run lint`
- **Web Formatting**: `cd app/web && bun run format` (runs Prettier)
- **Web Typecheck**: `cd app/web && bun run build` (runs `tsc -b`)
- **Mobile Linting**: `cd app/mobile && bun run lint`

Ruff [added support for Python 3.15 lazy imports in 0.15.6](https://github.com/astral-sh/ruff/releases/tag/0.15.6). The versioned command bypasses an [older Ruff installed through uv](https://docs.astral.sh/uv/concepts/tools/#tool-versions). The backend explicitly selects `E4`, `E7`, `E9`, and `F` to preserve the checks it used before [Ruff 0.16 changed the defaults](https://astral.sh/blog/ruff-v0.16.0).

## 5. How Test Data is Created
Test data in the backend is entirely mocked inline within the test files. There are no dedicated test database seeders or global factories. Data structures (like fake JWT tokens or database records) are instantiated manually as dictionaries in the test cases.

## 6. Mocking/Stubbing Conventions
The backend heavily relies on `unittest.mock`.
- **Database/Redis Isolation**: External calls are consistently intercepted using `@patch` decorators (e.g., `@patch('handlers.auth_handlers.get_table_record')`).
- **Object Mocking**: FastAPI requests and dependencies are stubbed using `MagicMock()` (e.g., simulating HTTP headers).
- For environment-based configuration tests, evaluate `config/config.py` with `runpy.run_path` under `patch.dict(os.environ, ...)` as in `test_config.py`. Reloading the shared module can leave test credentials visible to imports that resolve later.

## 7. Critical Flows Covered by Tests
- **Authentication**: JWT token generation, parsing, and validation (`test_handlers_auth.py`).
- **Database Utilities**: Connection string generation, query formatting (`test_mysql_connect*.py`).
- **API Routers**: Basic connectivity and response shapes (`test_api_routers.py`).
- `test_lazy_imports.py` checks which dependencies load when importing the app and selecting tools. A separate process enables Datadog's LangChain instrumentation before creating the first real `PengAgent` through `chat_handlers`. Run `uv run --locked python -m unittest discover -s test -p test_lazy_imports.py` from `server/` after changing tracing or graph dependencies. Test discovery in the parent process can preload LangGraph and hide import-order failures.

## 8. Critical Flows Not Obviously Covered
- **Integration Tests**: There are no tests verifying the actual database persistence logic end-to-end.
- **Frontend State (Redux)**: Zero tests for the complex chat streaming array mutations in the Web/Mobile Redux slices.
- **UI Testing**: Zero visual regression, E2E, or component tests.

## 9. CI Quality Gates

| Quality gate | Command/config | Required before merge? | Notes |
|---|---|---|---|
| Backend Unit Tests | `uv run --locked --with coverage coverage run -m unittest discover test` | Yes | Runs on every GitHub Actions push and pull request |
| Backend Coverage | `uv run --locked --with coverage coverage xml -o coverage.xml` | Yes | Uploads the XML report to Datadog when `DD_API_KEY` is available |
| Backend Lint | `uv tool run ruff@0.17.8 check` | No | Run locally from `server/`. Neither CI workflow runs Ruff. |
| Web Lint | `bun run lint` | Yes | Fails pipeline on lint errors |
| Mobile Lint | `bun run lint` | Yes | Fails pipeline on lint errors |
| CodeQL Security | `github/codeql-action` | Yes | Scans Python & Javascript code |

When `DD_API_KEY` is available, GitHub Actions also runs `uv run --locked --with coverage ddtrace-run python -m unittest discover -s test` from `server/` for [Datadog Test Optimization](https://docs.datadoghq.com/tests/setup/python/?tab=unittest). The `coverage` package lets Datadog collect per-test coverage when enabled.

Keep the tracer in the project's Python environment. In [job 161497343316](https://github.com/noahpengding/peng-agent/actions/runs/52224330639/job/161497343316), the Datadog setup action put a Python 3.14 package directory first on `PYTHONPATH`. Python 3.15 could not load `ddtrace.internal.native._native` from that directory. The error surfaced when the feedback tests first accessed the lazy `LLMObs` import.

## 10. Recommended Tests for Future Changes
If making substantial changes, agents should:
1. Continue utilizing `@patch` to mock database interactions in `/server/test/`.
2. Propose introducing a lightweight frontend test runner (e.g., Vitest) if touching the deeply complicated `chatSlice.ts` to prevent UI streaming regressions.
