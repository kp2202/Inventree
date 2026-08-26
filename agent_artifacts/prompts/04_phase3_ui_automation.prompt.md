# Phase 3 - Agent Prompt: UI Automation Script Generation

**Tool used:** GitHub Copilot (agent mode, Claude Sonnet 4.5)
**Framework chosen:** Playwright (Python, pytest-playwright plugin) - chosen to keep a single
language/toolchain with the API automation project, robust auto-waiting, and first-class
support for the React-based InvenTree "Platform UI".

## Prompt

```
Generate a runnable Playwright (Python, pytest-playwright) UI automation project that
implements a subset of the UI test cases in test_cases/UI_Test_Cases.md against a live
InvenTree instance.

Requirements:
- Base URL and login credentials configurable via environment variables / .env, never
  hardcoded
- A reusable authenticated-session fixture (log in once via the UI login form, reuse storage
  state across tests to avoid re-authenticating every test)
- Page Object Model: separate page objects for Login, Part List, Part Create Form, Part
  Detail (with tab navigation helpers), Category tree/detail
- Cover the core Part CRUD workflow end-to-end (create -> verify in list -> edit -> verify
  update -> delete -> verify removal)
- Cover at least one cross-functional flow: create a part -> add a parameter -> create an
  initial stock item -> verify the part appears correctly filtered under its category view
- Validate key UI elements, navigation between tabs, and form validation behaviour
  (e.g. submitting the create form with a required field empty shows an inline error and
  does not navigate away)
- Use robust, resilient locators (role/label/text based, not brittle CSS index selectors)
  and rely on Playwright's built-in auto-waiting/assertions (expect(locator)...) rather than
  arbitrary sleeps
- Structure: playwright.config / pytest.ini, conftest.py, pages/ (page objects), tests/
- Include requirements.txt and a README with run instructions:
    pip install -r requirements.txt
    playwright install chromium
    pytest --base-url http://localhost:8080
```

## Notes on agent-generated code that required manual fixes

1. **Selectors** - first draft used CSS nth-child selectors tied to current DOM layout;
   replaced with `get_by_role`/`get_by_label`/`get_by_text` locators scoped by accessible
   name, which are documented as resilient by Playwright and match how InvenTree's Mantine-
   based UI exposes ARIA roles.
2. **Hard-coded waits** - agent inserted `page.wait_for_timeout(3000)` after several
   navigations; replaced with `expect(locator).to_be_visible()` / `page.wait_for_url()`
   assertions that wait on actual application state instead of a fixed delay.
3. **Session reuse** - agent originally logged in via the UI in every single test (slow and
   flaky under parallel workers); switched to a session-scoped fixture that logs in once,
   saves Playwright `storage_state`, and reuses it for all subsequent tests.
4. **Tab-visibility assumptions** - agent assumed all tabs are always present; updated tests
   to first toggle the relevant part attribute (e.g. mark part as Assembly) before asserting
   the BOM tab is visible, consistent with the documented tab-visibility rules.
