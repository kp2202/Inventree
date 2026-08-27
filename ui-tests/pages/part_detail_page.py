"""Page Object: Part detail view + tab navigation."""
from __future__ import annotations

from playwright.sync_api import Page, expect


class PartDetailPage:
    def __init__(self, page: Page):
        self.page = page

    def expect_name(self, name: str) -> None:
        expect(self.page.get_by_role("cell", name=name, exact=True)).to_be_visible(timeout=10000)

    def open_tab(self, tab_name: str) -> None:
        tab = self.page.get_by_label("panel-tabs-part", exact=True).get_by_role("tab", name=tab_name, exact=False)
        expect(tab).to_be_visible(timeout=10000)
        tab.click()

    def expect_tab_visible(self, tab_name: str) -> None:
        tab = self.page.get_by_label("panel-tabs-part", exact=True).get_by_role("tab", name=tab_name, exact=False)
        expect(tab).to_be_visible(timeout=10000)

    def expect_tab_hidden(self, tab_name: str) -> None:
        tab = self.page.get_by_label("panel-tabs-part", exact=True).get_by_role("tab", name=tab_name, exact=False)
        expect(tab).to_have_count(0)

    def open_actions_menu(self) -> None:
        self.page.get_by_label("action-menu-part-actions", exact=True).click()

    def edit_part(self) -> None:
        self.open_actions_menu()
        self.page.get_by_role("menuitem", name="Edit", exact=False).click()

    def delete_part(self) -> None:
        self.open_actions_menu()
        self.page.get_by_role("menuitem", name="Delete", exact=False).click()
        self.page.get_by_role("button", name="Delete", exact=False).click()

    def add_parameter(self, template_name: str, value: str) -> None:
        self.open_tab("Parameters")
        self.page.get_by_label("action-menu-add-parameters", exact=True).click()
        self.page.get_by_label("action-menu-add-parameters-create-parameter", exact=True).click()

        dialog = self.page.get_by_role("dialog")
        expect(dialog.locator(".mantine-LoadingOverlay-root")).to_have_count(0, timeout=15000)
        template_field = dialog.get_by_role("combobox", name="related-field-template", exact=True)
        template_field.click()
        template_field.fill(template_name)
        self.page.get_by_role("option", name=template_name, exact=False).click()
        dialog.get_by_label("text-field-data", exact=True).fill(value)
        self.page.get_by_role("button", name="Submit", exact=False).click()

    def add_stock_item(self, quantity: str, location: str) -> None:
        self.open_tab("Stock")
        self.page.get_by_label("action-button-add-stock-item", exact=True).click()

        dialog = self.page.get_by_role("dialog")
        expect(dialog.locator(".mantine-LoadingOverlay-root")).to_have_count(0, timeout=15000)
        dialog.get_by_label("number-field-quantity", exact=True).fill(quantity)
        location_field = dialog.get_by_label("tree-field-location", exact=True)
        location_field.click()
        location_field.fill(location)
        self.page.get_by_role("option", name=location, exact=False).click()
        self.page.get_by_role("button", name="Submit", exact=False).click()
