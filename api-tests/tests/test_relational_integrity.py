"""Relational integrity tests for Part relationships.

Traceability: TC-API-REL-001 .. TC-API-REL-010
"""
import pytest
import requests


@pytest.mark.positive
def test_assign_valid_category(api_session: requests.Session, base_url, category, unique_name, delete_part):
    """TC-API-REL-001."""
    resp = api_session.post(f"{base_url}/part/", json={"name": f"X {unique_name}", "category": category["pk"]})
    assert resp.status_code == 201
    assert resp.json()["category"] == category["pk"]
    delete_part(resp.json()["pk"])


@pytest.mark.negative
def test_default_location_invalid_rejected(api_session: requests.Session, base_url, category):
    """TC-API-REL-003."""
    resp = api_session.post(
        f"{base_url}/part/",
        json={"name": "X", "category": category["pk"], "default_location": 999999999},
    )
    assert resp.status_code == 400
    assert "default_location" in resp.json()


@pytest.mark.negative
def test_variant_of_non_template_rejected(api_session: requests.Session, base_url, category, part):
    """TC-API-REL-004: `part` fixture is a plain (non-template) part."""
    resp = api_session.post(
        f"{base_url}/part/",
        json={"name": "Variant X", "category": category["pk"], "variant_of": part["pk"]},
    )
    assert resp.status_code == 400


@pytest.mark.positive
def test_variant_of_valid_template_accepted(api_session: requests.Session, base_url, category, unique_name, delete_part):
    """TC-API-REL-005."""
    template = api_session.post(
        f"{base_url}/part/",
        json={"name": f"Template Part {unique_name}", "category": category["pk"], "is_template": True},
    ).json()

    resp = api_session.post(
        f"{base_url}/part/",
        json={"name": f"Variant Y {unique_name}", "category": category["pk"], "variant_of": template["pk"]},
    )
    assert resp.status_code == 201
    assert resp.json()["variant_of"] == template["pk"]

    delete_part(resp.json()["pk"])
    delete_part(template["pk"])


@pytest.mark.negative
def test_revision_of_self_rejected(api_session: requests.Session, base_url, part):
    """TC-API-REL-006: a part cannot be a revision of itself."""
    resp = api_session.patch(
        f"{base_url}/part/{part['pk']}/",
        json={"revision_of": part["pk"], "revision": "B"},
    )
    assert resp.status_code == 400


@pytest.mark.negative
def test_revision_of_duplicate_revision_code_rejected(api_session: requests.Session, base_url, category, part, unique_name, delete_part):
    """TC-API-REL-007."""
    first_revision = api_session.post(
        f"{base_url}/part/",
        json={
            "name": f"Rev B of Part {unique_name}",
            "category": category["pk"],
            "revision_of": part["pk"],
            "revision": "B",
        },
    )
    assert first_revision.status_code == 201

    duplicate_revision = api_session.post(
        f"{base_url}/part/",
        json={
            "name": f"Rev B duplicate {unique_name}",
            "category": category["pk"],
            "revision_of": part["pk"],
            "revision": "B",
        },
    )
    assert duplicate_revision.status_code == 400

    delete_part(first_revision.json()["pk"])


@pytest.mark.negative
def test_revision_of_template_rejected(api_session: requests.Session, base_url, category, unique_name, delete_part):
    """TC-API-REL-008: template parts cannot have revisions."""
    template = api_session.post(
        f"{base_url}/part/",
        json={"name": f"Template No Rev {unique_name}", "category": category["pk"], "is_template": True},
    ).json()

    resp = api_session.post(
        f"{base_url}/part/",
        json={
            "name": f"Rev of Template {unique_name}",
            "category": category["pk"],
            "revision_of": template["pk"],
            "revision": "B",
        },
    )
    assert resp.status_code == 400

    delete_part(template["pk"])
