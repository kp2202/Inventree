# Phase 1 - Agent Prompt: Requirements Analysis & UI Test Case Generation

**Tool used:** GitHub Copilot (agent mode, Claude Sonnet 4.5)
**Objective:** Ingest InvenTree Parts documentation and produce a comprehensive UI/manual test suite.

## System / Role Instructions Given to the Agent

> You are an expert QA engineer. You will be given a set of documentation URLs describing the
> InvenTree "Parts" module (a Python/Django open-source inventory system). Read and internalise
> the documented behaviour, fields, and business rules exactly as written - do not invent
> features that are not documented. Where the documentation is ambiguous, mark the test case
> assumption explicitly.

## Prompt 1 - Requirements ingestion

```
Fetch and analyse the following InvenTree documentation pages (main page + all linked
sub-pages under Parts):

- https://docs.inventree.org/en/stable/part/                (Parts overview, categories,
  attributes, units of measure, images, import)
- https://docs.inventree.org/en/stable/part/views/           (Part detail view + all tabs)
- https://docs.inventree.org/en/stable/part/create/          (Manual creation, file import,
  supplier import)
- https://docs.inventree.org/en/stable/part/revision/        (Revisions, restrictions)
- https://docs.inventree.org/en/stable/part/template/        (Templates / variants)
- https://docs.inventree.org/en/stable/part/trackable/       (Trackable parts, serials)
- https://docs.inventree.org/en/stable/part/virtual/         (Virtual parts)
- https://docs.inventree.org/en/stable/concepts/parameters/  (Parameter templates, parametric
  tables, uniqueness rules)
- https://docs.inventree.org/en/stable/concepts/units/       (Physical units of measure)

Summarise, for each page:
1. The entities/fields involved and their constraints (required/optional, uniqueness,
   read-only, valid value sets)
2. The user-facing actions available (create/edit/delete/duplicate/filter/sort)
3. Any explicitly documented restriction or negative-path rule (e.g. "a part cannot be a
   revision of itself")

Do not fabricate UI elements that are not mentioned in the docs. Flag anything you are
inferring rather than reading directly.
```

## Prompt 2 - UI test case generation

```
Using the requirements summary from the previous step, generate a comprehensive set of
manual/UI test cases for the InvenTree Parts module in a Markdown table with columns:
TC ID | Module | Title | Preconditions | Steps | Test Data | Expected Result | Priority | Type (Positive/Negative/Boundary)

Cover, at minimum:
1. Part creation - manual form (all required/optional fields, IPN uniqueness, validation
   errors) and import flows (file import wizard, supplier import)
2. Part detail view - every tab: Details, Stock, BOM, Allocations, Build Orders, Used In,
   Pricing, Suppliers, Purchase/Sales/Return/Transfer Orders, Stock History, Test Templates,
   Test Results, Related Parts, Parameters, Variants, Attachments, Notes - including tab
   visibility rules driven by part attribute flags (e.g. BOM tab only for assemblies)
3. Part categories - hierarchy (parent/child), breadcrumbs, cascading part lists, parametric
   table filter/sort
4. Part attribute flags - Virtual, Template, Assembly, Component, Trackable, Testable,
   Purchaseable, Salable, Consumable, Active/Inactive, Locked - and the functional
   consequences of toggling each one
5. Units of measure configuration - assigning a UoM to a part, compatible-unit validation
   for supplier part units
6. Part revisions - creation via "Duplicate Part", constraints: circular reference
   prevention, unique revision code per part, template parts cannot have revisions,
   revision-of-a-variant must reference the same template
7. Negative & boundary scenarios: duplicate IPN, inactive-part restrictions, revision-of-
   revision prevention, locked-part edit/delete prevention, empty required fields, maximum
   field length boundaries

Number test cases sequentially per module (e.g. TC-PART-CREATE-001). Include both positive
and negative/boundary cases for every feature area. Output as a Markdown table AND note any
assumptions made where the docs did not explicitly specify a value (e.g. max field lengths).
```

## Notes on agent output review

- The agent's first draft omitted explicit **boundary** cases for text field max-lengths
  (InvenTree docs do not publish these). I asked the agent to mark these rows as
  `Assumption: verify against live schema` and cross-checked them later against the live
  `OPTIONS` response from the deployed instance (`OPTIONS /api/part/`) which reports
  `max_length` for each field - this value was substituted into the final test case data.
- The agent initially conflated "Template" (variant template) with "Parameter Template" in
  one row - corrected manually (see review log in `agent_session_notes.md`).
