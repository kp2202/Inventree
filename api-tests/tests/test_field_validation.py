"""Field-level validation tests for the Part API.

Traceability: TC-API-VAL-001 .. TC-API-VAL-012
"""
import pytest
import requests


@pytest.mark.negative
def test_create_part_missing_name(api_session: requests.Session, base_url, category):
    """TC-API-VAL-001."""
    resp = api_session.post(f"{base_url}/part/", json={"category": category["pk"]})
    assert resp.status_code == 400
    assert "name" in resp.json()


@pytest.mark.boundary
def test_create_part_name_exceeds_max_length(api_session: requests.Session, base_url, category):
    """TC-API-VAL-002: discover max_length via OPTIONS, then exceed it by one character."""
    options = api_session.options(f"{base_url}/part/")
    max_length = options.json()["actions"]["POST"]["name"].get("max_length", 100)

    resp = api_session.post(
        f"{base_url}/part/",
        json={"name": "A" * (max_length + 1), "category": category["pk"]},
    )
    assert resp.status_code == 400
    assert "name" in resp.json()


@pytest.mark.boundary
def test_create_part_ipn_exceeds_max_length(api_session: requests.Session, base_url, category):
    """TC-API-VAL-003."""
    options = api_session.options(f"{base_url}/part/")
    ipn_field = options.json()["actions"]["POST"].get("IPN", {})
    max_length = ipn_field.get("max_length", 100)

    resp = api_session.post(
        f"{base_url}/part/",
        json={"name": "X", "category": category["pk"], "IPN": "A" * (max_length + 1)},
    )
    assert resp.status_code == 400
    assert "IPN" in resp.json()


@pytest.mark.positive
def test_create_part_description_defaults_to_empty(api_session: requests.Session, base_url, category, unique_name, delete_part):
    """TC-API-VAL-004: nullable/optional description omitted -> defaults, not an error."""
    resp = api_session.post(
        f"{base_url}/part/", json={"name": f"NoDesc {unique_name}", "category": category["pk"]}
    )
    assert resp.status_code == 201
    data = resp.json()
    assert data.get("description", "") in ("", None)

    delete_part(data["pk"])


@pytest.mark.negative
def test_create_part_invalid_category(api_session: requests.Session, base_url):
    """TC-API-VAL-005."""
    resp = api_session.post(f"{base_url}/part/", json={"name": "X", "category": 999999999})
    assert resp.status_code == 400
    assert "category" in resp.json()


@pytest.mark.negative
def test_create_part_invalid_boolean_type(api_session: requests.Session, base_url, category):
    """TC-API-VAL-006."""
    resp = api_session.post(
        f"{base_url}/part/",
        json={"name": "X", "category": category["pk"], "assembly": "notabool"},
    )
    assert resp.status_code == 400


@pytest.mark.negative
def test_creation_date_is_readonly(api_session: requests.Session, base_url, part):
    """TC-API-VAL-007."""
    before = api_session.get(f"{base_url}/part/{part['pk']}/").json()["creation_date"]

    resp = api_session.patch(
        f"{base_url}/part/{part['pk']}/", json={"creation_date": "2000-01-01T00:00:00Z"}
    )
    assert resp.status_code == 200

    after = api_session.get(f"{base_url}/part/{part['pk']}/").json()["creation_date"]
    assert after == before


@pytest.mark.negative
def test_pk_is_readonly(api_session: requests.Session, base_url, part):
    """TC-API-VAL-008."""
    resp = api_session.patch(f"{base_url}/part/{part['pk']}/", json={"pk": part["pk"] + 500})
    assert resp.status_code == 200
    assert resp.json()["pk"] == part["pk"]


@pytest.mark.negative
def test_invalid_units_rejected(api_session: requests.Session, base_url, category):
    """TC-API-VAL-009."""
    resp = api_session.post(
        f"{base_url}/part/",
        json={"name": "X", "category": category["pk"], "units": "notaunit"},
    )
    assert resp.status_code == 400


@pytest.mark.boundary
def test_negative_minimum_stock_rejected(api_session: requests.Session, base_url, category):
    """TC-API-VAL-010."""
    resp = api_session.post(
        f"{base_url}/part/",
        json={"name": "X", "category": category["pk"], "minimum_stock": -5},
    )
    assert resp.status_code == 400


@pytest.mark.boundary
def test_zero_minimum_stock_accepted(api_session: requests.Session, base_url, category, unique_name, delete_part):
    """TC-API-VAL-011: boundary value 0 is valid."""
    resp = api_session.post(
        f"{base_url}/part/",
        json={"name": f"Zero Stock {unique_name}", "category": category["pk"], "minimum_stock": 0},
    )
    assert resp.status_code == 201
    data = resp.json()
    assert data["minimum_stock"] == 0

    delete_part(data["pk"])


@pytest.mark.negative
def test_create_part_empty_body(api_session: requests.Session, base_url):
    """TC-API-VAL-012."""
    resp = api_session.post(f"{base_url}/part/", json={})
    assert resp.status_code == 400
    body = resp.json()
    assert "name" in body
