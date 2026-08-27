# Agent Session Notes — InvenTree Parts QA Case Study

This log captures the key interactive decisions made during the agent-assisted session
(supplementary to the individual prompt files in `agent_artifacts/prompts/`).

## Timeline

1. **Documentation ingestion** — fetched `https://docs.inventree.org/en/stable/part/` and
   all linked sub-pages (views, create, revision, template, trackable, virtual), plus
   `concepts/parameters`, `concepts/units`, and the API overview/schema pages, directly via
   URL ingestion (no copy/paste needed).
2. **Deployment-first decision** — rather than generating test artefacts purely from static
   docs, the assessment explicitly asked to consider how to deploy InvenTree so tests could
   run in real time. Decision: use InvenTree's own official Docker Compose recipe
   (`contrib/container/docker-compose.yml` from the InvenTree GitHub repo) rather than a
   hand-rolled compose file, to keep the deployment representative of a real production/
   test topology (Postgres + Redis + gunicorn + django-q worker + Caddy proxy).
3. **Environment blocker encountered** — Docker Desktop could not start because WSL2's
   optional Windows component was not installed on the host. Ran
   `wsl --install --no-distribution` (required elevation, user approved). Installation
   requires a full Windows restart to finish (`Wsl/WSL_E_WSL_OPTIONAL_COMPONENT_REQUIRED`).
   Per operational-safety guidance, the agent did **not** force a reboot — the user opted to
   restart manually and resume deployment validation afterwards.
3a. **Second blocker (post-restart)** — after the WSL component finished installing, Docker
   Desktop now fails with "Virtualization support not detected" (CPU-level VT-x/AMD-V not
   active). Confirmed with the user: physical laptop, full BIOS/UEFI access available. This
   requires a manual BIOS/UEFI change (enable Intel VT-x / AMD-V, and Hyper-V should be left
   available) that the agent cannot perform remotely — user to enable it and reboot, then
   resume Docker Desktop validation.
4. **Test case generation** — produced 75 UI test cases and 72 API test cases in Markdown
   tables (see `test_cases/`), grounded directly in the fetched documentation content
   (fields, tab-visibility rules, revision restrictions, attribute flags, etc.), explicitly
   marking two areas as documentation-silent assumptions (exact field max-lengths; live
   IPN-uniqueness default) to be confirmed against the live instance's schema once deployed.
5. **Automation generation** — pytest+requests for API, pytest-playwright for UI. Both
   projects are structured to run against **any** InvenTree base URL via environment
   variables, so they are not coupled to the specific local Docker deployment.

## Outstanding validation step (post-restart)

Once Docker Desktop is confirmed running (`docker info` succeeds):

```powershell
cd deployment
docker compose pull
docker compose run --rm inventree-server invoke update
docker compose up -d
cd ../api-tests
pytest -m smoke
```

`pytest -m smoke` (see `api-tests/tests/test_schema_discovery.py`) will confirm the field
names assumed in the automation (`is_template`, `IPN`, etc.) match the live schema exactly;
any mismatch should be corrected in the relevant test/page-object file and noted here.

## Resumed session — deployment validated, API suite reconciled against live instance

Docker Desktop came up successfully after the earlier VT-x/WSL2 blockers were resolved.
Deployment steps completed exactly as documented in `deployment/DEPLOY.md` (`docker compose
pull` → `invoke update` → `docker compose up -d`), with one fix required along the way:

- **Caddy port mismatch**: `deployment/.env` originally set `INVENTREE_SITE_URL="http://localhost:8080"`.
  Caddy binds to the port *implied by that URL* (8080) inside the container, but the compose
  port mapping is `8080:80` (host 8080 → container 80) — so nothing was listening on the
  container's port 80 and every host request got an empty/reset connection. Fixed by changing
  `INVENTREE_SITE_URL` to `"http://localhost"` (no port), letting Caddy default to port 80
  internally, which the host port mapping already forwards to.

`pytest -m smoke` passed immediately (schema field names matched). Running the **full**
`api-tests` suite against the live instance then surfaced several real, previously-unverified
behaviours that the original test assumptions got wrong. All are now fixed in the test code
(not workarounds — they reflect the live server's actual, correct behaviour):

1. **Part uniqueness is global, not per-category**: InvenTree enforces that the tuple
   `(name, IPN, revision)` must be unique *across the whole instance*, not scoped to a
   category. Many tests used fixed literal names (e.g. `"X"`, `"API Part A"`, `"Dup Name
   Part"`) which collided with each other (and with leftovers from prior runs) the moment
   the suite was run more than once. Fixed by appending the existing `unique_name` fixture
   to every part/category name that needs to actually persist. `test_duplicate_name_allowed`
   was rewritten to prove the real rule (same name + different IPN succeeds; the naive
   "same name, same blank IPN twice" case does not).
2. **`GET /part/` and `GET /part/category/` pagination is opt-in**: with no `limit`/`offset`
   query params the endpoints return a bare JSON list; only supplying `limit` (or `offset`)
   triggers the DRF-style `{count, next, previous, results}` envelope. Tests that asserted
   `data["results"]`/`data["count"]` without passing `limit` were fixed to include one
   (typically `limit=250`, scoped by `category` where possible for determinism).
3. **`DELETE /part/category/{pk}/` always requires a JSON body** — `delete_child_categories`
   and `delete_parts` booleans are mandatory on *every* call, even for an empty category or
   a nonexistent pk (a bodyless DELETE returns `400` before the object lookup even for a
   nonexistent pk, masking the intended `404`). This means every "cleanup" delete of a test
   category in `conftest.py`/tests that omitted this body was **silently failing** the whole
   time (fire-and-forget, status never checked) — explaining the ever-growing category pk
   counter in the live instance. Fixed by adding the body everywhere categories are deleted.
4. **`DELETE /part/{pk}/` refuses to delete an active part** (`"Cannot delete this part as
   it is still active"`) — parts default to `active: true` on creation. Fixed by PATCHing
   `active: false` immediately before delete, both in the `part` fixture teardown
   (`conftest.py`) and in `test_delete_unreferenced_part`.

After these fixes: **65 passed, 1 skipped** (the skip is `test_readonly_user_cannot_create_part`,
which auto-skips because no `INVENTREE_READONLY_USER`/`PASSWORD` is configured — expected).

## Idempotency/cleanup refactor (follow-up)

Even after the fixes above, most tests still called `api_session.delete(f".../part/{pk}/")`
directly for their own cleanup (not just the shared fixtures) — which fails for the same
"active part" reason, so nearly every test's cleanup was silently a no-op. Added a
`delete_part` factory fixture to `conftest.py` (deactivate-then-delete) and switched every
part cleanup call across `test_field_validation.py`, `test_filtering_pagination_search.py`,
`test_negative_edge_cases.py`, `test_part_category_crud.py`, `test_part_crud.py`, and
`test_relational_integrity.py` to use it, including the `part` fixture teardown itself.
`test_conflict_delete_part_referenced_by_bom` was also tightened to deactivate the part
*before* the deliberately-failing delete attempt, so the assertion is verifiably about the
BOM-reference conflict and not conflated with the active-part rule.

Verified with two consecutive full runs: **65 passed, 1 skipped** both times, and
`GET /part/` / `GET /part/category/` counts (123 / 160) were identical before and after the
second run — confirming cleanup is now fully idempotent and no longer leaks data into the
shared instance.

## Resumed session — UI suite reconciled against live instance

The UI suite was run against the live Docker InvenTree instance and initially failed due to
locator drift in the current Mantine-based UI, not because the business workflows were
invalid. The generated page objects assumed several visible labels that the live UI exposes
as aria-labels instead. Fixed the page objects to use the current accessible labels for:

- Create-part category selection (`tree-field-category`)
- Part list/detail matching where cells include thumbnail text
- Part actions menu (`action-menu-part-actions`) and delete confirmation
- Parameter creation (`action-menu-add-parameters`, `related-field-template`, `text-field-data`)
- Stock creation (`action-button-add-stock-item`, `tree-field-location`, `number-field-quantity`)
- Category detail navigation (`panel-tabs-partcategory` -> `Parts` tab)

One workflow correction was also required: the live UI disables part deletion while a part is
active, matching the API behaviour. The CRUD UI test now deactivates the part during the edit
step before deleting it.

Validation result: full UI suite passed with **7 passed** using:

```powershell
cd C:\Case_Study_04\ui-tests
..\.venv\Scripts\python.exe -m pytest -rs
```

