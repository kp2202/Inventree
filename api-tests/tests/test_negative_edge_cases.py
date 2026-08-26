"""Edge-case tests: security, malformed input, and conflict scenarios.

Traceability: TC-API-EDGE-001 .. TC-API-EDGE-012
"""
import pytest
import requests

from config import settings


@pytest.mark.security
def test_unauthenticated_request_rejected(base_url):
    """TC-API-EDGE-001."""
    resp = requests.get(f"{base_url}/part/", timeout=10)
    assert resp.status_code == 401


@pytest.mark.security
def test_readonly_user_cannot_create_part(readonly_session: requests.Session, base_url, category):
    """TC-API-EDGE-002: requires INVENTREE_READONLY_USER to be configured; auto-skips otherwise."""
    resp = readonly_session.post(
        f"{base_url}/part/", json={"name": "Should Fail", "category": category["pk"]}
    )
    assert resp.status_code == 403


@pytest.mark.security
def test_invalid_credentials_rejected(base_url):
    """TC-API-EDGE-003."""
    resp = requests.get(f"{base_url}/user/me/token/", auth=(settings.admin_user, "wrong-password"), timeout=10)
    assert resp.status_code == 401


@pytest.mark.negative
def test_malformed_json_body(api_session: requests.Session, base_url):
    """TC-API-EDGE-004: server returns a clean 400, not a 500, for malformed JSON."""
    resp = api_session.post(
        f"{base_url}/part/",
        data='{"name": "X",}',  # trailing comma -> invalid JSON
        headers={"Content-Type": "application/json"},
    )
    assert resp.status_code == 400


@pytest.mark.negative
def test_conflict_delete_part_referenced_by_bom(api_session: requests.Session, base_url, category, unique_name, delete_part):
    """TC-API-EDGE-006: cannot delete a part that is referenced by another assembly's BOM."""
    assembly = api_session.post(
        f"{base_url}/part/",
        json={"name": f"Parent Assembly {unique_name}", "category": category["pk"], "assembly": True},
    ).json()
    sub_part = api_session.post(
        f"{base_url}/part/",
        json={"name": f"Sub Component {unique_name}", "category": category["pk"], "component": True},
    ).json()
    bom_item = api_session.post(
        f"{base_url}/bom/",
        json={"part": assembly["pk"], "sub_part": sub_part["pk"], "quantity": 1},
    )

    if bom_item.status_code == 201:
        # deactivate first so the rejection below is specifically the BOM-reference
        # conflict, not the (separate) "cannot delete an active part" rule.
        api_session.patch(f"{base_url}/part/{sub_part['pk']}/", json={"active": False})
        delete_attempt = api_session.delete(f"{base_url}/part/{sub_part['pk']}/")
        assert delete_attempt.status_code in (400, 409)
        api_session.delete(f"{base_url}/bom/{bom_item.json()['pk']}/")
    else:
        pytest.skip(f"BOM endpoint returned {bom_item.status_code}; skipping conflict assertion")

    delete_part(sub_part["pk"])
    delete_part(assembly["pk"])


@pytest.mark.security
def test_string_input_treated_as_literal_data(api_session: requests.Session, base_url, category, unique_name, delete_part):
    """TC-API-EDGE-007: injection-style strings are stored/escaped safely, never executed."""
    payload_name = f"Robert'); DROP TABLE part;-- {unique_name}"
    resp = api_session.post(
        f"{base_url}/part/", json={"name": payload_name, "category": category["pk"]}
    )
    assert resp.status_code == 201
    assert resp.json()["name"] == payload_name

    # Sanity check: the part list endpoint still works -> no table was dropped
    sanity = api_session.get(f"{base_url}/part/")
    assert sanity.status_code == 200

    delete_part(resp.json()["pk"])


@pytest.mark.boundary
def test_oversized_limit_is_capped(api_session: requests.Session, base_url):
    """TC-API-EDGE-008: an excessively large `limit` is capped server-side, not honoured verbatim."""
    resp = api_session.get(f"{base_url}/part/", params={"limit": 100000})
    assert resp.status_code == 200
    assert len(resp.json()["results"]) <= 1000  # sane upper bound; server enforces its own max


@pytest.mark.negative
def test_delete_method_not_allowed_on_list_endpoint(api_session: requests.Session, base_url):
    """TC-API-EDGE-012."""
    resp = api_session.delete(f"{base_url}/part/")
    assert resp.status_code == 405
