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

## AI Validation Strategy

Everything in this repo was AI-generated first, then verified — never trusted blindly. The
validation approach differs depending on what is being validated:

### 1. Validating AI-generated test cases (manual, `test_cases/`)

- **Coverage cross-check against source of truth**: every UI test case was checked against
  the actual InvenTree Parts UI (rendered from live Docker instance, not assumptions), and
  every API test case against the live OpenAPI schema pulled from the running instance
  (`GET /api/schema/`), not from memory or generic REST conventions.
- **Traceability review**: each test case reviewed for a clear precondition → action →
  expected result, rejecting vague or untestable cases the agent sometimes produced.
- **Duplicate/overlap pruning**: agent-generated lists tend to have near-duplicate cases
  differing only in wording — merged/removed during review.
- **Negative-case sanity check**: verified that "expected" error codes/messages the agent
  guessed (e.g. validation error shapes) matched what the live API actually returns, not a
  plausible-sounding invented response.

### 2. Validating AI-generated code (`api-tests/`, `ui-tests/`, `deployment/`)

- **Never trust green tests alone — run against a real instance.** All automation is
  executed against an actual local InvenTree Docker deployment
  ([deployment/](deployment/)), not mocks, so passing tests reflect real behaviour.
- **Deliberately break things to check the test actually tests something**: e.g. temporarily
  reverting an assertion or pointing at a bad endpoint to confirm the test fails as
  expected (mutation-style sanity check) before trusting a green run.
- **Diff against real API/DOM behaviour, not the agent's explanation**: several
  agent-authored assertions were factually wrong about how InvenTree behaves and were only
  caught by inspecting real responses/DOM — see "What was manually fixed after agent
  generation" above (pagination envelope shape, category delete re-parenting vs cascade,
  IPN uniqueness setting, token endpoint path). This is the single biggest lesson: AI is
  confident and plausible-sounding even when wrong, so empirical verification against the
  live system is mandatory, not optional.
- **Security/OWASP review pass**: agent-generated code was scanned for hardcoded secrets,
  credentials, or tokens (found and fixed — moved to env-var-driven `config.py`), unsafe
  use of `eval`/dynamic execution, and SQL/command injection patterns (none applicable here
  since all I/O is via the InvenTree REST API, not raw SQL).
- **Static checks**: `pytest.ini` markers and fixtures reviewed for correct teardown (e.g.
  ensuring cleanup fixtures actually delete created test data, since a subtle bug — missing
  DELETE request body — caused silent no-op cleanup and DB bloat across runs, see
  [/memories/repo](/memories/repo) notes) and no test-order dependencies.
- **Locator resilience review (UI)**: agent-generated Playwright locators were checked for
  brittleness (CSS nth-child, absolute XPath) and replaced with accessibility-based
  locators (`get_by_role`, `get_by_label`, `aria-label`) that survive minor DOM/markup
  changes.
- **Flake detection**: automation suites re-run multiple times (not just once) to catch
  timing-dependent flakiness the agent's `wait_for_timeout` sleeps or non-idempotent
  fixtures could introduce; replaced with Playwright's auto-waiting `expect()` and
  unique-per-run test data (e.g. `unique_name` fixture) to avoid collisions.

### 3. Validating the AI agent itself (process-level)

- **Prompt-and-review artifact trail**: every prompt given to the agent, and a record of
  what it got wrong and how it was corrected, is kept in
  [agent_artifacts/prompts/](agent_artifacts/prompts/) — this makes the agent's failure
  modes auditable rather than invisible, and is itself the primary validation artifact for
  "is this agent reliable for this class of task".
- **Human-in-the-loop gating**: the agent was never allowed to deploy, delete data, or push
  changes autonomously — destructive actions (DB resets, deletions, force pushes) required
  explicit human confirmation before execution.
- **Incremental, re-verifiable steps**: work was driven in small phases (requirements → test
  cases → automation → deployment) with a review checkpoint between each, rather than one
  large ungoverned generation pass, so errors were caught close to their source instead of
  compounding.
- **Reproducibility check**: the same prompts were usable to regenerate similar output on
  a fresh run, confirming the agent's output wasn't a one-off lucky result but a repeatable
  process — a key signal for trusting the agent for future iterations of this workflow.
- **Known-limitation tracking**: recurring agent mistakes (e.g. guessing endpoint paths
  instead of checking the schema, assuming REST conventions that don't match InvenTree's
  actual behaviour, brittle UI locators) are documented so future runs of the same agent
  can be prompted to specifically avoid them.

## Video recording

Not included in this repository — record a screen capture separately showing:
1. The agent ingesting the InvenTree Parts docs and generating `test_cases/UI_Test_Cases.md`
2. The agent ingesting the Part API schema and generating `test_cases/API_Test_Cases.md`
   and the `api-tests/` automation project
3. `pytest` (api-tests) and `pytest` (ui-tests) running successfully against the local
   Docker InvenTree instance from `deployment/`
