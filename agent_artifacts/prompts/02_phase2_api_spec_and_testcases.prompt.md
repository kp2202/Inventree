# Phase 2 - Agent Prompt: API Specification Analysis & API Test Case Generation

**Tool used:** GitHub Copilot (agent mode, Claude Sonnet 4.5)
**Objective:** Ingest the InvenTree Part API schema and produce a manual API test case suite.

## Prompt 1 - API schema ingestion

```
Fetch and analyse:
- https://docs.inventree.org/en/stable/api/schema/part/     (Parts & Part Categories schema)
- https://docs.inventree.org/en/stable/api/                 (Authentication: basic auth,
  token retrieval via GET /api/user/me/token/, and Authorization: Token <value> header,
  role-based authorization, 403 on permission denied)
- https://docs.inventree.org/en/stable/api/schema/           (API versioning, drf-spectacular
  generated schema, category listing)

Also retrieve the LIVE machine-readable schema from a running instance once deployed:
  GET http://localhost:8080/api/schema/           (OpenAPI/drf-spectacular JSON)
  OPTIONS http://localhost:8080/api/part/         (per-field metadata: required, read_only,
  max_length, type)
  OPTIONS http://localhost:8080/api/part/category/

Summarise for the Part and PartCategory resources:
1. All CRUD endpoints and HTTP verbs supported
2. Field list with type, required/optional, read-only, nullable, max_length
3. Filter/search/pagination query parameters supported on the list endpoint
4. Relational fields (category, default_location, variant_of, revision_of) and their
   integrity constraints
```

## Prompt 2 - API test case generation

```
Using the schema summary, generate manual API test cases in a Markdown table with columns:
TC ID | Endpoint | Method | Title | Preconditions | Request (headers/body) | Expected Status |
Expected Response/Assertions | Type (Positive/Negative/Boundary/Security)

Cover, at minimum:
1. CRUD on /api/part/ and /api/part/{id}/ - create, retrieve, list, partial update, full
   update, delete (including delete-blocked-by-locked-part / delete-blocked-by-stock cases)
2. CRUD on /api/part/category/ and /api/part/category/{id}/ - including parent/child
   hierarchy and cascading delete behaviour
3. Filtering, pagination and search on GET /api/part/ - category filter, cascade filter,
   boolean attribute filters (active/assembly/component/trackable/purchaseable/salable/
   virtual/is_template), search= free text, ordering=, limit=/offset= pagination envelope
   (count/next/previous/results)
4. Field-level validation - required fields missing (name), max_length exceeded, duplicate
   IPN when enforced, invalid category id, read-only fields silently ignored on write
   (pk, creation_date)
5. Relational integrity - assigning a non-existent category (400), assigning a structural
   category (should reject direct part assignment), default_location must be a valid
   StockLocation, supplier linkage via SupplierPart
6. Edge cases - malformed JSON payload, unauthenticated request (401), authenticated but
   unauthorised role (403), duplicate creation conflict, deleting a part referenced by BOM/
   stock (409/400), invalid query parameter values

Number test cases sequentially (e.g. TC-API-PART-001). Include explicit status code and
schema/business-logic assertions for every case.
```

## Notes on agent output review

- The agent assumed IPN uniqueness is always enforced; the live docs only state IPN is
  optional and "may be useful" - uniqueness is actually a configurable system setting
  (`PART_IPN_MUST_BE_UNIQUE`, default disabled). I asked the agent to re-check this and it
  correctly revised the test case to be conditioned on that setting, and I added a setup
  step in the automation to explicitly enable the setting via the API before running the
  duplicate-IPN test.
- I manually validated the generated field list against the live `OPTIONS` response after
  deployment (see `api-tests/tests/test_schema_discovery.py`) and corrected two field names
  the agent had guessed incorrectly (`is_template` vs a guessed `template_flag`).
