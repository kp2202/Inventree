# InvenTree Parts Module — Agent-Assisted QA Case Study

End-to-end, agent-assisted QA workflow for the InvenTree **Parts** module: requirements
analysis → manual test case generation (UI + API) → automation (API: pytest+requests,
UI: Playwright) → real, running InvenTree instance to execute everything against.

**Agent used:** GitHub Copilot (agent mode, Claude Sonnet 4.5), driven interactively in VS Code.

## Repository layout

```
Case_Study_04/
├── deployment/            Docker Compose stack to run a real local InvenTree instance
│   ├── docker-compose.yml
│   ├── .env
│   ├── Caddyfile
│   └── DEPLOY.md          <- START HERE to get a live instance running
├── agent_artifacts/
│   └── prompts/           Every prompt used to drive the agent, per phase, incl. notes
│                          on what the agent got wrong and how it was corrected
├── test_cases/
│   ├── UI_Test_Cases.md   75 manual UI/functional test cases
│   └── API_Test_Cases.md  72 manual API test cases
├── api-tests/             Runnable pytest + requests API automation project
└── ui-tests/              Runnable pytest + Playwright UI automation project
```

## Quick start (full real-time run)

```powershell
# 1. Deploy a real InvenTree instance locally
cd deployment
docker compose pull
docker compose run --rm inventree-server invoke update
docker compose up -d
# -> http://localhost:8080  (admin / TestAdmin123!, see deployment/.env)

# 2. Run the API automation suite against it
cd ../api-tests
pip install -r requirements.txt
copy .env.example .env
pytest -m smoke && pytest

# 3. Run the UI automation suite against it
cd ../ui-tests
pip install -r requirements.txt
playwright install chromium
copy .env.example .env
pytest -m crud
```

See [deployment/DEPLOY.md](deployment/DEPLOY.md) for full step-by-step instructions
and troubleshooting (including the WSL2 requirement on Windows).

## Why these tool/framework choices

| Decision | Rationale |
|---|---|
| **GitHub Copilot (agent mode)** | Already integrated into the working IDE; can fetch live documentation URLs, read/write the workspace, and run terminal commands in one continuous agentic loop — matches the assessment's "agent does the heavy lifting" goal |
| **pytest + requests for API automation** | Zero extra runtime beyond Python; trivial to point at any InvenTree instance via env vars; native support for fixtures (disposable test data + teardown) and `parametrize` for data-driven cases |
| **Playwright (Python) for UI automation** | Single language/toolchain shared with the API suite; strong auto-waiting semantics avoid flaky sleeps; first-class Page Object Model support; easy `storage_state` reuse for fast, non-flaky authenticated tests |
| **Docker Compose (InvenTree's own official recipe)** | Officially supported, reproducible, disposable — exactly mirrors how a real InvenTree production/test deployment looks, so automation results are representative of real behaviour, not a mock |

## Phase mapping to deliverables

| Phase | Deliverable | Location |
|---|---|---|
| 1 — Requirements & UI test cases | Manual UI test cases | [test_cases/UI_Test_Cases.md](test_cases/UI_Test_Cases.md) |
| 1 — Agent prompts | Prompt used to generate the above | [agent_artifacts/prompts/01_phase1_requirements_and_ui_testcases.prompt.md](agent_artifacts/prompts/01_phase1_requirements_and_ui_testcases.prompt.md) |
| 2 — API spec analysis & test cases | Manual API test cases | [test_cases/API_Test_Cases.md](test_cases/API_Test_Cases.md) |
| 2 — Agent prompts | Prompts for API test case + automation generation | [agent_artifacts/prompts/02_phase2_api_spec_and_testcases.prompt.md](agent_artifacts/prompts/02_phase2_api_spec_and_testcases.prompt.md), [03_phase2_api_automation.prompt.md](agent_artifacts/prompts/03_phase2_api_automation.prompt.md) |
| 2 — API automation | Runnable pytest+requests project | [api-tests/](api-tests/) |
| 3 — UI automation | Runnable Playwright project | [ui-tests/](ui-tests/) |
| 3 — Agent prompts | Prompt used to generate UI automation | [agent_artifacts/prompts/04_phase3_ui_automation.prompt.md](agent_artifacts/prompts/04_phase3_ui_automation.prompt.md) |
| Deployment ("/deploy inventree") | Real, runnable local instance | [deployment/](deployment/) |

## What was manually fixed after agent generation (summary)

Full details are inline in each prompt file under "Notes on agent output review /
agent-generated code that required manual fixes". In summary:

1. **Token endpoint path** corrected (`GET /api/user/me/token/`, not a guessed `POST /api/user/token/`).
2. **IPN uniqueness** test conditioned on the actual `PART_IPN_MUST_BE_UNIQUE` global
   setting rather than assumed always-on behaviour.
3. **Pagination envelope** assertions corrected to DRF's `{count,next,previous,results}`
   shape rather than a bare list.
4. **Category delete** assertions corrected to expect re-parenting of child parts, not
   cascading deletion.
5. **Hardcoded credentials** in generated fixtures replaced with environment-variable-driven
   config (`config.py` in both automation projects) — required for OWASP-aligned secret
   handling.
6. **UI locators** — brittle CSS/nth-child selectors replaced with accessibility-based
   `get_by_role`/`get_by_label` locators; hardcoded `wait_for_timeout` sleeps replaced with
   Playwright's auto-waiting `expect()` assertions.
7. **Session/login reuse** — UI suite switched from logging in via the UI on every test to
   a single session-scoped login with `storage_state` reuse.

## Video recording

Not included in this repository — record a screen capture separately showing:
1. The agent ingesting the InvenTree Parts docs and generating `test_cases/UI_Test_Cases.md`
2. The agent ingesting the Part API schema and generating `test_cases/API_Test_Cases.md`
   and the `api-tests/` automation project
3. `pytest` (api-tests) and `pytest` (ui-tests) running successfully against the local
   Docker InvenTree instance from `deployment/`
