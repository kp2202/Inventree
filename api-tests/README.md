# API Automation — InvenTree Parts (pytest + requests)

Runnable against **any** live InvenTree instance (the local Docker deployment in
`../deployment`, or any other InvenTree server you point it at).

## Setup

```powershell
cd api-tests
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
copy .env.example .env
# edit .env with your instance URL + admin credentials
```

## Run

```powershell
pytest                                   # full suite
pytest -m smoke                          # quick schema/connectivity check first
pytest -m "positive"                     # only positive-path cases
pytest -m "negative or boundary"         # negative + boundary cases
pytest --html=report.html --self-contained-html   # HTML report
```

You can also override the target instance without editing `.env`:

```powershell
$env:INVENTREE_BASE_URL="http://localhost:8080"; pytest
```

## Structure

| File | Purpose |
|---|---|
| `config.py` | Environment-driven settings (base URL, credentials) |
| `conftest.py` | Auth/token fixture, disposable `category`/`part` fixtures, `global_setting` context helper |
| `tests/test_schema_discovery.py` | Smoke tests confirming the live schema matches assumptions |
| `tests/test_part_crud.py` | Part CRUD (TC-API-PART-*) |
| `tests/test_part_category_crud.py` | Category CRUD (TC-API-CAT-*) |
| `tests/test_filtering_pagination_search.py` | List filters/search/pagination (TC-API-FILT-*) |
| `tests/test_field_validation.py` | Field-level validation (TC-API-VAL-*) |
| `tests/test_relational_integrity.py` | Category/template/revision relations (TC-API-REL-*) |
| `tests/test_negative_edge_cases.py` | Auth, malformed input, conflicts (TC-API-EDGE-*) |

Every test cleans up any data it creates, so the suite is safe to re-run repeatedly
against a shared/live instance.
