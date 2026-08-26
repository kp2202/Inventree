# UI Automation — InvenTree Parts (Playwright, Python)

Runnable against any live InvenTree instance (the local Docker deployment in
`../deployment`, or another InvenTree server).

## Setup

```powershell
cd ui-tests
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
playwright install chromium
copy .env.example .env
# edit .env with your instance URL + admin credentials
```

## Run

```powershell
pytest                          # full suite, headless
pytest --headed                 # watch the browser while it runs
pytest -m crud                  # core Part CRUD workflow only
pytest -m crossfunctional       # create part -> parameter -> stock -> category view
pytest --tracing on             # capture a Playwright trace for debugging failures
```

## Structure

| Path | Purpose |
|---|---|
| `config.py` | Environment-driven settings (base URL, credentials) |
| `conftest.py` | Session-scoped login (`storage_state` reuse across tests) |
| `pages/` | Page Object Model: `LoginPage`, `PartListPage`, `PartCreateForm`, `PartDetailPage`, `CategoryPage` |
| `tests/test_part_crud.py` | Core create → verify → edit → verify → delete → verify-removed workflow |
| `tests/test_part_detail_tabs.py` | Tab-visibility rules driven by part attribute flags |
| `tests/test_cross_functional_flow.py` | Create part → add parameter → create stock → verify in category view |

## Notes on selectors

Locators are written using Playwright's resilient, accessibility-based queries
(`get_by_role`, `get_by_label`, `get_by_placeholder`) rather than brittle CSS
index selectors, per Playwright's own locator best practices. Because InvenTree's
UI can change label wording between releases, **the first run against your
specific InvenTree version is expected to require small locator adjustments** —
run with `--headed --tracing on` and use `playwright show-trace` to quickly
identify any mismatched labels/roles and correct them in `pages/`.

## Prerequisites in the target instance

The cross-functional test (`test_cross_functional_flow.py`) assumes:
- A category named **"Electronics"** exists
- A Parameter Template named **"Resistance"** exists
- A Stock Location named **"Warehouse A"** exists

These can be created once via the UI/API before running the suite, or you can
adapt the fixture data in the test file to match your instance's seed data.
