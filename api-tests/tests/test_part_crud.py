"""Part CRUD tests.

Traceability: TC-API-PART-001 .. TC-API-PART-012 (see test_cases/API_Test_Cases.md)
"""
import pytest
import requests


@pytest.mark.positive
def test_create_part_minimal_payload(api_session: requests.Session, base_url, category, unique_name, delete_part):
    """TC-API-PART-001: create part with only required fields."""
    payload = {"name": f"API Part A {unique_name}", "category": category["pk"]}
    resp = api_session.post(f"{base_url}/part/", json=payload)

    assert resp.status_code == 201
    data = resp.json()
    assert data["name"] == payload["name"]
    assert data["category"] == category["pk"]
    assert data["active"] is True

    # cleanup
    delete_part(data["pk"])


@pytest.mark.positive
def test_create_part_full_payload(api_session: requests.Session, base_url, category, unique_name, delete_part):
    """TC-API-PART-002: create part with a full set of optional attributes."""
    payload = {
        "name": f"API Part B {unique_name}",
        "category": category["pk"],
        "description": "desc",
        "IPN": f"API-100-{unique_name}",
        "units": "pcs",
        "assembly": True,
        "component": True,
    }
    resp = api_session.post(f"{base_url}/part/", json=payload)

    assert resp.status_code == 201
    data = resp.json()
    for key, value in payload.items():
        assert data[key] == value, f"field {key} mismatch"

    delete_part(data["pk"])


@pytest.mark.positive
def test_retrieve_part_schema_fields(api_session: requests.Session, base_url, part):
    """TC-API-PART-003: retrieve a single part and check documented fields are present."""
    resp = api_session.get(f"{base_url}/part/{part['pk']}/")

    assert resp.status_code == 200
    data = resp.json()
    expected_fields = {
        "pk", "name", "IPN", "category", "active", "virtual", "is_template",
        "assembly", "component", "trackable", "purchaseable", "salable",
        "units", "revision", "revision_of", "locked",
    }
    missing = expected_fields - data.keys()
    assert not missing, f"Missing expected fields in Part schema: {missing}"


@pytest.mark.positive
def test_list_parts_paginated_envelope(api_session: requests.Session, base_url, part):
    """TC-API-PART-004: list parts returns a DRF-style pagination envelope.

    Discovered live: pagination is opt-in - GET /part/ with no query params
    returns a bare list; only passing `limit`/`offset` triggers the
    count/next/previous/results envelope.
    """
    resp = api_session.get(f"{base_url}/part/", params={"limit": 1})

    assert resp.status_code == 200
    data = resp.json()
    for key in ("count", "next", "previous", "results"):
        assert key in data
    assert isinstance(data["results"], list)


@pytest.mark.positive
def test_partial_update_part_name(api_session: requests.Session, base_url, part, unique_name):
    """TC-API-PART-005: PATCH updates only the targeted field."""
    new_name = f"Renamed {unique_name}"
    resp = api_session.patch(f"{base_url}/part/{part['pk']}/", json={"name": new_name})

    assert resp.status_code == 200
    data = resp.json()
    assert data["name"] == new_name
    assert data["category"] == part["category"]


@pytest.mark.positive
def test_full_update_part(api_session: requests.Session, base_url, part):
    """TC-API-PART-006: PUT replaces the full representation."""
    updated = dict(part)
    updated["description"] = "Updated via full PUT"
    resp = api_session.put(f"{base_url}/part/{part['pk']}/", json=updated)

    assert resp.status_code == 200
    assert resp.json()["description"] == "Updated via full PUT"


@pytest.mark.positive
def test_delete_unreferenced_part(api_session: requests.Session, base_url, category, unique_name, delete_part):
    """TC-API-PART-007: a freshly created, unused part can be deleted.

    Discovered live: the server rejects deleting a part while `active` is True
    ("Cannot delete this part as it is still active"), so it must be
    deactivated first.
    """
    create = api_session.post(
        f"{base_url}/part/", json={"name": f"Disposable {unique_name}", "category": category["pk"]}
    )
    pk = create.json()["pk"]

    delete = delete_part(pk)
    assert delete.status_code == 204

    follow_up = api_session.get(f"{base_url}/part/{pk}/")
    assert follow_up.status_code == 404


@pytest.mark.negative
def test_retrieve_nonexistent_part_returns_404(api_session: requests.Session, base_url):
    """TC-API-PART-010."""
    resp = api_session.get(f"{base_url}/part/999999999/")
    assert resp.status_code == 404


@pytest.mark.negative
def test_readonly_fields_ignored_on_patch(api_session: requests.Session, base_url, part):
    """TC-API-PART-011: read-only fields (pk, creation_date) cannot be altered via PATCH."""
    original_pk = part["pk"]
    resp = api_session.patch(
        f"{base_url}/part/{original_pk}/",
        json={"pk": original_pk + 500, "creation_date": "2000-01-01T00:00:00Z"},
    )

    assert resp.status_code == 200
    data = resp.json()
    assert data["pk"] == original_pk


@pytest.mark.positive
def test_duplicate_name_allowed(api_session: requests.Session, base_url, category, unique_name, delete_part):
    """TC-API-PART-012: Part `name` alone is not required to be unique.

    Discovered live: the server enforces uniqueness on the (name, IPN, revision)
    combination, not on `name` alone - so two parts sharing a name are only
    accepted when their IPN (or revision) differs.
    """
    name = f"Dup Name Part {unique_name}"
    first = api_session.post(
        f"{base_url}/part/", json={"name": name, "category": category["pk"], "IPN": "DUP-A"}
    )
    second = api_session.post(
        f"{base_url}/part/", json={"name": name, "category": category["pk"], "IPN": "DUP-B"}
    )

    assert first.status_code == 201
    assert second.status_code == 201
    assert first.json()["pk"] != second.json()["pk"]
    assert first.json()["name"] == second.json()["name"]

    delete_part(first.json()["pk"])
    delete_part(second.json()["pk"])
