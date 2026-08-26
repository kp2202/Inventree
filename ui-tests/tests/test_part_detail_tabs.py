"""Tab-visibility rules on the Part detail view, driven by part attribute flags.

Traceability: TC-VIEW-006, TC-VIEW-008, TC-VIEW-012, TC-VIEW-020, TC-ATTR-003, TC-ATTR-004
"""
import pytest
from playwright.sync_api import Page

from pages.part_create_page import PartCreateForm
from pages.part_detail_page import PartDetailPage
from pages.part_list_page import PartListPage


def _create_part(page: Page, base_url: str, name: str) -> None:
    part_list = PartListPage(page, base_url).goto()
    part_list.open_create_form()
    form = PartCreateForm(page)
    form.fill_name(name)
    form.select_category("Electronics")
    form.submit()
    form.expect_closed()


@pytest.mark.crud
def test_bom_tab_hidden_for_non_assembly_part(page: Page, base_url: str, unique_name: str):
    """TC-VIEW-006 (part 1): BOM tab absent for a non-assembly part."""
    name = f"NonAssembly {unique_name}"
    _create_part(page, base_url, name)

    detail = PartDetailPage(page)
    detail.expect_name(name)
    detail.expect_tab_hidden("Bill of Materials")


@pytest.mark.crud
def test_bom_tab_visible_after_marking_assembly(page: Page, base_url: str, unique_name: str):
    """TC-VIEW-006 (part 2) + TC-ATTR-004: toggling Assembly=ON reveals the BOM tab."""
    name = f"Assembly {unique_name}"
    _create_part(page, base_url, name)

    detail = PartDetailPage(page)
    detail.edit_part()
    page.get_by_label("Assembly", exact=False).click()
    page.get_by_role("button", name="Submit", exact=False).click()

    detail.expect_tab_visible("Bill of Materials")


@pytest.mark.crud
def test_suppliers_tab_hidden_when_not_purchaseable(page: Page, base_url: str, unique_name: str):
    """TC-VIEW-012: Suppliers/Purchase Orders tabs hidden for a non-purchaseable part."""
    name = f"NotPurchaseable {unique_name}"
    _create_part(page, base_url, name)

    detail = PartDetailPage(page)
    detail.expect_tab_hidden("Suppliers")
    detail.expect_tab_hidden("Purchase Orders")


@pytest.mark.crud
def test_variants_tab_visible_for_template_part(page: Page, base_url: str, unique_name: str):
    """TC-VIEW-020 + TC-ATTR-003: toggling Template=ON reveals the Variants tab."""
    name = f"Template {unique_name}"
    _create_part(page, base_url, name)

    detail = PartDetailPage(page)
    detail.edit_part()
    page.get_by_label("Template", exact=False).click()
    page.get_by_role("button", name="Submit", exact=False).click()

    detail.expect_tab_visible("Variants")
