# Phase 2 - Agent Prompt: API Automation Script Generation

**Tool used:** GitHub Copilot (agent mode, Claude Sonnet 4.5)
**Framework chosen:** pytest + requests (Python) - chosen for fast setup, no additional
runtime dependency beyond Python/pip, easy data-driven parametrisation, and because it can
be pointed at any running InvenTree instance (Docker or otherwise) via environment variables.

## Prompt

```
Generate a runnable pytest + requests automation project that implements the API test cases
in test_cases/API_Test_Cases.md against a live InvenTree instance.

Requirements:
- Base URL, admin username/password must be configurable via environment variables or a
  .env file (do not hardcode credentials in test files)
- A session-scoped fixture must authenticate once (token auth via GET /api/user/me/token/
  with HTTP basic auth) and reuse the token for all subsequent requests
- Fixtures must create disposable test data (category, part) and tear it down after each
  test/module to keep the instance clean and tests independent/idempotent
- Cover positive, negative and boundary scenarios per the test case list:
  CRUD for Part and PartCategory, filtering/pagination/search on the part list endpoint,
  field validation (required/max_length/read-only), relational integrity (category,
  default_location), and edge cases (auth failures, malformed payloads, conflict deletes)
- Use pytest.mark.parametrize for data-driven cases (e.g. boolean attribute filters, invalid
  payload variants)
- Assert on status code, response JSON schema/fields, and business-logic outcomes (not just
  "200 OK")
- Structure: conftest.py (fixtures), config.py (env-driven settings), tests/ split by concern
- Include a pytest.ini and requirements.txt so the suite is runnable with:
    pip install -r requirements.txt
    pytest --base-url http://localhost:8080
```

## Notes on agent-generated code that required manual fixes

1. **Token endpoint path** - the agent's first draft called `POST /api/user/token/`, which
   does not exist in this InvenTree version; corrected to `GET /api/user/me/token/` with
   HTTP Basic auth, per the fetched API docs.
2. **Category deletion cascade** - the agent assumed categories delete non-cascading by
   default; verified against the live instance (child parts get re-parented, not deleted)
   and fixed the corresponding assertion.
3. **IPN uniqueness test** - see note in `02_phase2_api_spec_and_testcases.prompt.md`; the
   automation now toggles the `PART_IPN_MUST_BE_UNIQUE` global setting via
   `PUT /api/settings/global/PART_IPN_MUST_BE_UNIQUE/` before running the duplicate-IPN
   test, and restores it afterwards.
4. **Hardcoded credentials** - the first draft hardcoded `admin`/`admin` in `conftest.py`;
   replaced with environment-variable driven config (`config.py`) reading from `.env` /
   OS environment, consistent with the OWASP recommendation to never commit credentials.
5. **Pagination envelope assertion** - agent initially asserted a plain list response;
   corrected to assert the DRF-style `{count, next, previous, results}` envelope that
   InvenTree actually returns.
