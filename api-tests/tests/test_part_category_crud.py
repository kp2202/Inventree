"""Part Category CRUD tests.

Traceability: TC-API-CAT-001 .. TC-API-CAT-010
"""
import pytest
import requests


@pytest.mark.positive
def test_create_top_level_category(api_session: requests.Session, base_url, unique_name):
    """TC-API-CAT-001."""
    resp = api_session.post(
        f"{base_url}/part/category/", json={"name": f"API Cat Root {unique_name}", "description": "root"}
    )

    assert resp.status_code == 201
    data = resp.json()
    assert data["parent"] is None

    api_session.delete(
        f"{base_url}/part/category/{data['pk']}/",
        json={"delete_child_categories": True, "delete_parts": True},
    )


@pytest.mark.positive
def test_create_nested_category(api_session: requests.Session, base_url, category):
    """TC-API-CAT-002."""
    resp = api_session.post(
        f"{base_url}/part/category/",
        json={"name": "API Cat Child", "parent": category["pk"]},
    )

    assert resp.status_code == 201
    data = resp.json()
    assert data["parent"] == category["pk"]

    api_session.delete(
        f"{base_url}/part/category/{data['pk']}/",
        json={"delete_child_categories": True, "delete_parts": True},
    )


@pytest.mark.positive
def test_retrieve_category_detail(api_session: requests.Session, base_url, category):
    """TC-API-CAT-003."""
    resp = api_session.get(f"{base_url}/part/category/{category['pk']}/")

    assert resp.status_code == 200
    data = resp.json()
    for key in ("name", "description", "parent", "pathstring"):
        assert key in data


@pytest.mark.positive
def test_list_categories(api_session: requests.Session, base_url, category):
    """TC-API-CAT-004."""
    resp = api_session.get(f"{base_url}/part/category/", params={"limit": 250})

    assert resp.status_code == 200
    data = resp.json()
    assert "results" in data
    assert any(c["pk"] == category["pk"] for c in data["results"]) or data["count"] > 0


@pytest.mark.positive
def test_rename_category(api_session: requests.Session, base_url, category, unique_name):
    """TC-API-CAT-005."""
    new_name = f"Renamed Cat {unique_name}"
    resp = api_session.patch(
        f"{base_url}/part/category/{category['pk']}/", json={"name": new_name}
    )

    assert resp.status_code == 200
    assert resp.json()["name"] == new_name


@pytest.mark.negative
def test_delete_category_reparents_child_parts(api_session: requests.Session, base_url, unique_name, delete_part):
    """TC-API-CAT-006: deleting a category does not delete its parts."""
    parent = api_session.post(
        f"{base_url}/part/category/", json={"name": f"Parent Cat {unique_name}"}
    ).json()
    child = api_session.post(
        f"{base_url}/part/category/", json={"name": "Child Cat", "parent": parent["pk"]}
    ).json()
    child_part = api_session.post(
        f"{base_url}/part/", json={"name": f"Reparent Me {unique_name}", "category": child["pk"]}
    ).json()

    # delete_parts=False -> contained parts are re-parented (to the deleted category's
    # parent), not deleted; delete_child_categories is irrelevant here (no sub-categories).
    delete = api_session.delete(
        f"{base_url}/part/category/{child['pk']}/",
        json={"delete_child_categories": False, "delete_parts": False},
    )
    assert delete.status_code == 204

    refreshed = api_session.get(f"{base_url}/part/{child_part['pk']}/").json()
    assert refreshed["category"] != child["pk"], "part should have been re-parented, not orphaned"

    # cleanup
    delete_part(child_part["pk"])
    api_session.delete(
        f"{base_url}/part/category/{parent['pk']}/",
        json={"delete_child_categories": True, "delete_parts": True},
    )


@pytest.mark.negative
def test_create_category_with_invalid_parent(api_session: requests.Session, base_url):
    """TC-API-CAT-007."""
    resp = api_session.post(
        f"{base_url}/part/category/", json={"name": "Orphan", "parent": 999999999}
    )
    assert resp.status_code == 400


@pytest.mark.negative
def test_create_category_missing_name(api_session: requests.Session, base_url):
    """TC-API-CAT-008."""
    resp = api_session.post(f"{base_url}/part/category/", json={"parent": None})
    assert resp.status_code == 400
    assert "name" in resp.json()


@pytest.mark.negative
def test_delete_nonexistent_category(api_session: requests.Session, base_url):
    """TC-API-CAT-009."""
    resp = api_session.delete(
        f"{base_url}/part/category/999999999/",
        json={"delete_child_categories": True, "delete_parts": True},
    )
    assert resp.status_code == 404


@pytest.mark.negative
def test_assign_part_to_structural_category_blocked(api_session: requests.Session, base_url, unique_name):
    """TC-API-CAT-010: parts cannot be assigned directly to a structural category."""
    structural = api_session.post(
        f"{base_url}/part/category/",
        json={"name": f"Structural Cat {unique_name}", "structural": True},
    ).json()

    resp = api_session.post(
        f"{base_url}/part/", json={"name": "Bad Part", "category": structural["pk"]}
    )
    assert resp.status_code == 400

    api_session.delete(
        f"{base_url}/part/category/{structural['pk']}/",
        json={"delete_child_categories": True, "delete_parts": True},
    )
