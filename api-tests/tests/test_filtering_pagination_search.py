"""Filtering, pagination and search tests for GET /api/part/.

Traceability: TC-API-FILT-001 .. TC-API-FILT-016
"""
import pytest
import requests


@pytest.mark.positive
def test_filter_by_category(api_session: requests.Session, base_url, category, part):
    """TC-API-FILT-001."""
    resp = api_session.get(f"{base_url}/part/", params={"category": category["pk"], "limit": 250})

    assert resp.status_code == 200
    results = resp.json()["results"]
    assert all(p["category"] == category["pk"] for p in results)
    assert any(p["pk"] == part["pk"] for p in results)


@pytest.mark.positive
def test_filter_by_category_with_cascade(api_session: requests.Session, base_url, category, unique_name, delete_part):
    """TC-API-FILT-002."""
    child_cat = api_session.post(
        f"{base_url}/part/category/", json={"name": "Cascade Child", "parent": category["pk"]}
    ).json()
    child_part = api_session.post(
        f"{base_url}/part/", json={"name": f"Cascade Part {unique_name}", "category": child_cat["pk"]}
    ).json()

    resp = api_session.get(
        f"{base_url}/part/",
        params={"category": category["pk"], "cascade": "true", "limit": 250},
    )
    assert resp.status_code == 200
    results = resp.json()["results"]
    assert any(p["pk"] == child_part["pk"] for p in results)

    delete_part(child_part["pk"])
    api_session.delete(
        f"{base_url}/part/category/{child_cat['pk']}/",
        json={"delete_child_categories": True, "delete_parts": True},
    )


@pytest.mark.positive
@pytest.mark.parametrize(
    "flag",
    ["active", "assembly", "component", "trackable", "purchaseable", "salable", "virtual", "is_template"],
)
def test_filter_by_boolean_attribute(api_session: requests.Session, base_url, category, flag, unique_name, delete_part):
    """TC-API-FILT-003 .. TC-API-FILT-010 (data-driven across all boolean attribute filters)."""
    payload = {"name": f"Flagged {flag} {unique_name}", "category": category["pk"], flag: True}
    created = api_session.post(f"{base_url}/part/", json=payload).json()

    resp = api_session.get(
        f"{base_url}/part/", params={flag: "true", "category": category["pk"], "limit": 250}
    )
    assert resp.status_code == 200
    results = resp.json()["results"]
    assert all(p[flag] is True for p in results)
    assert any(p["pk"] == created["pk"] for p in results)

    delete_part(created["pk"])


@pytest.mark.positive
def test_free_text_search(api_session: requests.Session, base_url, category, unique_name, delete_part):
    """TC-API-FILT-011."""
    created = api_session.post(
        f"{base_url}/part/", json={"name": f"Resistor 10k {unique_name}", "category": category["pk"]}
    ).json()

    resp = api_session.get(
        f"{base_url}/part/", params={"search": "Resistor", "category": category["pk"], "limit": 250}
    )
    assert resp.status_code == 200
    names = [p["name"] for p in resp.json()["results"]]
    assert any("Resistor" in n for n in names)

    delete_part(created["pk"])


@pytest.mark.positive
def test_ordering_by_name(api_session: requests.Session, base_url, category, unique_name, delete_part):
    """TC-API-FILT-012."""
    names = [f"Zeta Part {unique_name}", f"Alpha Part {unique_name}", f"Mid Part {unique_name}"]
    created = [
        api_session.post(f"{base_url}/part/", json={"name": n, "category": category["pk"]}).json()
        for n in names
    ]

    asc = api_session.get(
        f"{base_url}/part/", params={"ordering": "name", "category": category["pk"], "limit": 250}
    )
    desc = api_session.get(
        f"{base_url}/part/", params={"ordering": "-name", "category": category["pk"], "limit": 250}
    )

    asc_names = [p["name"] for p in asc.json()["results"]]
    desc_names = [p["name"] for p in desc.json()["results"]]

    assert asc_names == sorted(asc_names)
    assert desc_names == sorted(desc_names, reverse=True)

    for c in created:
        delete_part(c["pk"])


@pytest.mark.positive
def test_pagination_limit_offset(api_session: requests.Session, base_url, category, unique_name, delete_part):
    """TC-API-FILT-013: consecutive pages return disjoint results."""
    created = [
        api_session.post(
            f"{base_url}/part/", json={"name": f"Page Part {unique_name} {i}", "category": category["pk"]}
        ).json()
        for i in range(12)
    ]

    page1 = api_session.get(
        f"{base_url}/part/", params={"limit": 10, "offset": 0, "category": category["pk"]}
    ).json()
    page2 = api_session.get(
        f"{base_url}/part/", params={"limit": 10, "offset": 10, "category": category["pk"]}
    ).json()

    assert len(page1["results"]) <= 10
    page1_ids = {p["pk"] for p in page1["results"]}
    page2_ids = {p["pk"] for p in page2["results"]}
    assert page1_ids.isdisjoint(page2_ids)

    for c in created:
        delete_part(c["pk"])


@pytest.mark.boundary
def test_pagination_offset_beyond_result_count(api_session: requests.Session, base_url, category, part):
    """TC-API-FILT-014."""
    resp = api_session.get(
        f"{base_url}/part/", params={"limit": 10, "offset": 100000, "category": category["pk"]}
    )
    assert resp.status_code == 200
    data = resp.json()
    assert data["results"] == []
    assert data["count"] >= 1


@pytest.mark.boundary
def test_invalid_boolean_filter_value_handled_gracefully(api_session: requests.Session, base_url):
    """TC-API-FILT-015: server either ignores the bad value or returns 400 - never a 500."""
    resp = api_session.get(f"{base_url}/part/", params={"active": "notaboolean"})
    assert resp.status_code in (200, 400)


@pytest.mark.positive
def test_combine_multiple_filters(api_session: requests.Session, base_url, category, unique_name, delete_part):
    """TC-API-FILT-016."""
    matching = api_session.post(
        f"{base_url}/part/",
        json={"name": f"Combo Match {unique_name}", "category": category["pk"], "assembly": True, "active": True},
    ).json()
    non_matching = api_session.post(
        f"{base_url}/part/",
        json={"name": f"Combo NoMatch {unique_name}", "category": category["pk"], "assembly": False, "active": True},
    ).json()

    resp = api_session.get(
        f"{base_url}/part/",
        params={"assembly": "true", "active": "true", "category": category["pk"], "limit": 250},
    )
    ids = {p["pk"] for p in resp.json()["results"]}
    assert matching["pk"] in ids
    assert non_matching["pk"] not in ids

    delete_part(matching["pk"])
    delete_part(non_matching["pk"])
