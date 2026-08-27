"""Shared pytest fixtures for the InvenTree Part API automation suite.

Fixtures create disposable test data and always tear it down, so tests remain
independent and idempotent against a live, shared InvenTree instance.
"""
from __future__ import annotations

import uuid
from typing import Iterator

import pytest
import requests

from config import settings


def _token_for(username: str, password: str) -> str:
    """Exchange basic-auth credentials for an API token."""
    resp = requests.get(
        f"{settings.api_url}/user/me/token/",
        auth=(username, password),
        timeout=10,
    )
    resp.raise_for_status()
    return resp.json()["token"]


@pytest.fixture(scope="session")
def admin_token() -> str:
    assert settings.admin_password, (
        "INVENTREE_ADMIN_PASSWORD is not set - configure api-tests/.env "
        "(copy from .env.example) before running the suite."
    )
    return _token_for(settings.admin_user, settings.admin_password)


@pytest.fixture(scope="session")
def api_session(admin_token: str) -> Iterator[requests.Session]:
    """A requests.Session authenticated as the admin user, reused across tests."""
    session = requests.Session()
    session.headers.update(
        {
            "Authorization": f"Token {admin_token}",
            "Accept": "application/json",
        }
    )
    yield session
    session.close()


@pytest.fixture(scope="session")
def base_url() -> str:
    return settings.api_url


@pytest.fixture()
def readonly_session(
    api_session: requests.Session, base_url: str, unique_name: str
) -> Iterator[requests.Session]:
    """A session for a lower-privileged user, used for permission/security tests.

    Uses configured credentials when available; otherwise provisions a disposable
    non-staff user through the admin API.
    """
    provisioned_user = None
    if settings.readonly_user and settings.readonly_password:
        username = settings.readonly_user
        password = settings.readonly_password
    else:
        username = f"qa_readonly_{unique_name}"
        password = f"QaReadOnly-{unique_name}!"
        user_resp = api_session.post(
            f"{base_url}/user/",
            json={
                "username": username,
                "first_name": "QA",
                "last_name": "Read Only",
                "email": f"{username}@example.com",
            },
            timeout=10,
        )
        user_resp.raise_for_status()
        provisioned_user = user_resp.json()
        password_resp = api_session.put(
            f"{base_url}/user/{provisioned_user['pk']}/set-password/",
            json={"password": password, "override_warning": True},
            timeout=10,
        )
        password_resp.raise_for_status()

    token = _token_for(username, password)
    session = requests.Session()
    session.headers.update(
        {"Authorization": f"Token {token}", "Accept": "application/json"}
    )
    try:
        yield session
    finally:
        session.close()
        if provisioned_user:
            api_session.delete(
                f"{base_url}/user/{provisioned_user['pk']}/", timeout=10
            )


@pytest.fixture()
def unique_name() -> str:
    """A short unique suffix so parallel/repeated test runs never collide."""
    return uuid.uuid4().hex[:8]


@pytest.fixture()
def delete_part(api_session: requests.Session, base_url: str):
    """Factory fixture: deactivate then delete a part by pk.

    The live API refuses to delete a part while `active` is True, so tests
    should use this instead of a bare DELETE call.
    """

    def _delete(pk: int) -> requests.Response:
        api_session.patch(f"{base_url}/part/{pk}/", json={"active": False}, timeout=10)
        return api_session.delete(f"{base_url}/part/{pk}/", timeout=10)

    return _delete


@pytest.fixture()
def category(api_session: requests.Session, base_url: str, unique_name: str) -> Iterator[dict]:
    """Create a disposable top-level Part Category, and delete it afterwards."""
    payload = {"name": f"QA Category {unique_name}", "description": "Created by automated tests"}
    resp = api_session.post(f"{base_url}/part/category/", json=payload, timeout=10)
    resp.raise_for_status()
    data = resp.json()
    yield data
    # DELETE on this endpoint always requires this body (even for empty categories) - see agent_session_notes.md
    api_session.delete(
        f"{base_url}/part/category/{data['pk']}/",
        json={"delete_child_categories": True, "delete_parts": True},
        timeout=10,
    )


@pytest.fixture()
def part(api_session: requests.Session, base_url: str, category: dict, unique_name: str, delete_part) -> Iterator[dict]:
    """Create a disposable Part inside the disposable category, and delete it afterwards."""
    payload = {
        "name": f"QA Part {unique_name}",
        "category": category["pk"],
        "description": "Created by automated tests",
    }
    resp = api_session.post(f"{base_url}/part/", json=payload, timeout=10)
    resp.raise_for_status()
    data = resp.json()
    yield data
    delete_part(data["pk"])


@pytest.fixture()
def global_setting(api_session: requests.Session, base_url: str):
    """Factory fixture to temporarily override a global setting and restore it after the test.

    Usage:
        def test_x(global_setting):
            with global_setting("PART_IPN_MUST_BE_UNIQUE", "True"):
                ...
    """

    class _SettingContext:
        def __init__(self, key: str, value: str):
            self.key = key
            self.value = value
            self.original = None

        def __enter__(self):
            resp = api_session.get(f"{base_url}/settings/global/{self.key}/", timeout=10)
            resp.raise_for_status()
            self.original = resp.json().get("value")
            put = api_session.patch(
                f"{base_url}/settings/global/{self.key}/",
                json={"value": self.value},
                timeout=10,
            )
            put.raise_for_status()
            return self

        def __exit__(self, exc_type, exc, tb):
            if self.original is not None:
                api_session.patch(
                    f"{base_url}/settings/global/{self.key}/",
                    json={"value": self.original},
                    timeout=10,
                )

    def _factory(key: str, value: str) -> _SettingContext:
        return _SettingContext(key, value)

    return _factory
