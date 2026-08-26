"""Smoke tests that introspect the live API schema/metadata.

These were added after the agent's first draft guessed some field names
incorrectly (see agent_artifacts/prompts/02_phase2_api_spec_and_testcases.prompt.md).
Running this file first quickly confirms the automation matches the real,
deployed schema version rather than an assumed one.
"""
import pytest
import requests


@pytest.mark.smoke
def test_api_root_reachable(api_session: requests.Session, base_url):
    resp = api_session.get(f"{base_url}/")
    assert resp.status_code == 200


@pytest.mark.smoke
def test_part_options_exposes_expected_fields(api_session: requests.Session, base_url):
    resp = api_session.options(f"{base_url}/part/")
    assert resp.status_code == 200
    post_fields = resp.json()["actions"]["POST"]
    for field in ("name", "category", "IPN", "is_template", "assembly", "component", "trackable"):
        assert field in post_fields, f"expected field '{field}' missing from live Part schema"


@pytest.mark.smoke
def test_category_options_exposes_expected_fields(api_session: requests.Session, base_url):
    resp = api_session.options(f"{base_url}/part/category/")
    assert resp.status_code == 200
    post_fields = resp.json()["actions"]["POST"]
    for field in ("name", "parent", "description"):
        assert field in post_fields
