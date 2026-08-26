"""Page Object: Part detail view + tab navigation."""
from __future__ import annotations

from playwright.sync_api import Page, expect


class PartDetailPage:
    def __init__(self, page: Page):
        self.page = page

    def expect_name(self, name: str) -> None:
        expect(self.page.get_by_role("heading", name=name, exact=False)).to_be_visible(timeout=10000)

    def open_tab(self, tab_name: str) -> None:
        tab = self.page.get_by_role("tab", name=tab_name, exact=False)
        expect(tab).to_be_visible(timeout=10000)
        tab.click()

    def expect_tab_visible(self, tab_name: str) -> None:
        expect(self.page.get_by_role("tab", name=tab_name, exact=False)).to_be_visible(timeout=10000)

    def expect_tab_hidden(self, tab_name: str) -> None:
        expect(self.page.get_by_role("tab", name=tab_name, exact=False)).to_have_count(0)

    def open_actions_menu(self) -> None:
        self.page.get_by_role("button", name="Part actions", exact=False).click()

    def edit_part(self) -> None:
        self.open_actions_menu()
        self.page.get_by_role("menuitem", name="Edit", exact=False).click()

    def delete_part(self) -> None:
        self.open_actions_menu()
        self.page.get_by_role("menuitem", name="Delete", exact=False).click()
        self.page.get_by_role("button", name="Submit", exact=False).click()

    def add_parameter(self, template_name: str, value: str) -> None:
        self.open_tab("Parameters")
        self.page.get_by_role("button", name="New Parameter", exact=False).click()
        self.page.get_by_label("Parameter Template", exact=False).click()
        self.page.get_by_role("option", name=template_name, exact=False).click()
        self.page.get_by_label("Data", exact=False).fill(value)
        self.page.get_by_role("button", name="Submit", exact=False).click()

    def add_stock_item(self, quantity: str, location: str) -> None:
        self.open_tab("Stock")
        self.page.get_by_role("button", name="New Stock Item", exact=False).click()
        self.page.get_by_label("Quantity", exact=False).fill(quantity)
        location_field = self.page.get_by_label("Location", exact=False)
        location_field.click()
        self.page.get_by_role("option", name=location, exact=False).click()
        self.page.get_by_role("button", name="Submit", exact=False).click()
