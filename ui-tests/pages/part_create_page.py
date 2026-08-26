"""Page Object: Create Part form (modal)."""
from __future__ import annotations

from playwright.sync_api import Page, expect


class PartCreateForm:
    def __init__(self, page: Page):
        self.page = page

    def fill_name(self, name: str) -> "PartCreateForm":
        self.page.get_by_label("Name", exact=False).fill(name)
        return self

    def fill_description(self, description: str) -> "PartCreateForm":
        self.page.get_by_label("Description", exact=False).fill(description)
        return self

    def select_category(self, category_name: str) -> "PartCreateForm":
        category_field = self.page.get_by_label("Category", exact=False)
        category_field.click()
        self.page.get_by_role("option", name=category_name, exact=False).click()
        return self

    def fill_ipn(self, ipn: str) -> "PartCreateForm":
        self.page.get_by_label("IPN", exact=False).fill(ipn)
        return self

    def submit(self) -> None:
        self.page.get_by_role("button", name="Submit", exact=False).click()

    def expect_validation_error(self, field_label: str) -> None:
        error_region = self.page.locator(
            f"//label[contains(., '{field_label}')]/ancestor::div[contains(@class,'Input-wrapper') or contains(@class,'mantine')][1]"
        )
        expect(error_region).to_contain_text("required", ignore_case=True)

    def expect_closed(self) -> None:
        expect(self.page.get_by_role("dialog")).to_have_count(0)
