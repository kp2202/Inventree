"""Page Object: Part Category tree / detail view."""
from __future__ import annotations

from playwright.sync_api import Page, expect


class CategoryPage:
    def __init__(self, page: Page, base_url: str):
        self.page = page
        self.base_url = base_url

    def goto_index(self) -> "CategoryPage":
        self.page.goto(f"{self.base_url}/part/category/index/")
        return self

    def open_category(self, name: str) -> None:
        self.page.get_by_role("cell", name=name, exact=True).click()

    def expect_part_listed(self, part_name: str) -> None:
        expect(self.page.get_by_role("cell", name=part_name, exact=True)).to_be_visible(timeout=10000)
