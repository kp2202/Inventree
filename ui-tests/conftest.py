"""Shared fixtures for the Playwright UI automation suite.

Authenticates once per test session (via the real login form) and reuses the
saved Playwright storage_state for every subsequent test, instead of
re-authenticating through the UI for every single test (which is slow and can
be flaky under parallel workers).
"""
from __future__ import annotations

import pytest
from playwright.sync_api import Browser, BrowserContext, Page

from config import settings
from pages.login_page import LoginPage

STORAGE_STATE_PATH = "auth_state.json"


@pytest.fixture(scope="session")
def base_url() -> str:
    return settings.base_url


@pytest.fixture(scope="session")
def storage_state(browser: Browser, base_url: str) -> str:
    assert settings.admin_password, (
        "INVENTREE_ADMIN_PASSWORD is not set - configure ui-tests/.env "
        "(copy from .env.example) before running the suite."
    )
    context = browser.new_context(base_url=base_url)
    page = context.new_page()
    LoginPage(page, base_url).goto().login(settings.admin_user, settings.admin_password)
    context.storage_state(path=STORAGE_STATE_PATH)
    context.close()
    return STORAGE_STATE_PATH


@pytest.fixture()
def context(browser: Browser, storage_state: str, base_url: str) -> BrowserContext:
    ctx = browser.new_context(storage_state=storage_state, base_url=base_url)
    yield ctx
    ctx.close()


@pytest.fixture()
def page(context: BrowserContext) -> Page:
    pg = context.new_page()
    yield pg
    pg.close()


@pytest.fixture()
def unique_name() -> str:
    import uuid

    return uuid.uuid4().hex[:8]
