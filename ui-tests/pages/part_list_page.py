"""Page Object: Part list / search view."""
from __future__ import annotations

from playwright.sync_api import Page, expect


class PartListPage:
    def __init__(self, page: Page, base_url: str):
        self.page = page
        self.base_url = base_url

    def goto(self) -> "PartListPage":
        # /part/ lands on the category browser's "Subcategories" tab, which has
        # no create-part control; deep-link straight to the "Parts" sub-tab.
        self.page.goto(f"{self.base_url}/web/part/category/index/parts")
        expect(self.page.get_by_label("action-menu-add-parts", exact=True)).to_be_visible(timeout=15000)
        return self

    def open_create_form(self) -> None:
        # Icon-only action buttons, identified by aria-label rather than visible
        # text. exact=True matters here: the trigger's label
        # ("action-menu-add-parts") is a literal prefix of its own menu items'
        # labels ("action-menu-add-parts-create-part", "...-import-from-file"),
        # so a substring match resolves to multiple elements once the menu opens.
        self.page.get_by_label("action-menu-add-parts", exact=True).click()
        create_item = self.page.get_by_label("action-menu-add-parts-create-part", exact=True)
        expect(create_item).to_be_visible(timeout=15000)
        create_item.click()

    def search(self, term: str) -> None:
        search_box = self.page.get_by_placeholder("Search", exact=False)
        search_box.fill(term)
        search_box.press("Enter")

    def expect_part_visible(self, name: str) -> None:
        expect(self.page.get_by_role("cell", name=name, exact=False)).to_be_visible(timeout=10000)

    def expect_part_not_visible(self, name: str) -> None:
        expect(self.page.get_by_role("cell", name=name, exact=True)).to_have_count(0)

    def open_part(self, name: str) -> None:
        self.page.get_by_role("cell", name=name, exact=False).click()
