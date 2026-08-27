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
        self.page.get_by_role("cell", name=name, exact=True).first.click()

    def expect_part_listed(self, part_name: str) -> None:
        parts_tab = self.page.get_by_label("panel-tabs-partcategory", exact=True).get_by_role("tab", name="Parts", exact=True)
        expect(parts_tab).to_be_visible(timeout=10000)
        parts_tab.click()
        self.page.get_by_placeholder("Search", exact=False).fill(part_name)
        self.page.get_by_placeholder("Search", exact=False).press("Enter")
        expect(self.page.get_by_role("cell", name=part_name, exact=False)).to_be_visible(timeout=10000)
