"""Page Object: Login screen."""
from __future__ import annotations

import re

from playwright.sync_api import Page, expect


class LoginPage:
    def __init__(self, page: Page, base_url: str):
        self.page = page
        self.base_url = base_url

    def goto(self) -> "LoginPage":
        self.page.goto(self.base_url)
        return self

    def login(self, username: str, password: str) -> None:
        # InvenTree's Platform UI (Mantine) exposes these inputs via
        # aria-label="login-username"/"login-password" (not a wrapping
        # <label>), so target the textbox role by that accessible name rather
        # than get_by_label - which would also match unrelated controls like
        # the "Toggle password visibility" button.
        username_field = self.page.get_by_role("textbox", name="login-username")
        password_field = self.page.get_by_role("textbox", name="login-password")

        expect(username_field).to_be_visible(timeout=15000)
        username_field.fill(username)
        password_field.fill(password)

        self.page.get_by_role("button", name="Log in", exact=False).click()

        # This is a client-side (SPA) route change, not a browser navigation,
        # so page.wait_for_url() (which waits for a navigation event) is racy
        # here. expect(page).to_have_url() polls page.url instead, which
        # reliably observes history-API-driven URL changes.
        expect(self.page).not_to_have_url(re.compile("login", re.IGNORECASE), timeout=30000)

