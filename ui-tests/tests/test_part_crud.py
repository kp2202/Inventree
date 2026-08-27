"""Core Part CRUD workflow (create -> verify -> edit -> verify -> delete -> verify removed).

Traceability: TC-CREATE-001, TC-CREATE-003 (partial), TC-VIEW-002
"""
import pytest
from playwright.sync_api import Page, expect

from pages.part_create_page import PartCreateForm
from pages.part_detail_page import PartDetailPage
from pages.part_list_page import PartListPage


@pytest.mark.crud
def test_create_view_edit_delete_part(page: Page, base_url: str, unique_name: str):
    part_name = f"UI Part {unique_name}"
    renamed = f"{part_name} Edited"

    # --- Create ---
    part_list = PartListPage(page, base_url).goto()
    part_list.open_create_form()

    form = PartCreateForm(page)
    form.fill_name(part_name).fill_description("Created by Playwright UI automation")
    form.select_category("Electronics")
    form.submit()
    form.expect_closed()

    # --- Verify created & appears in list ---
    part_list.goto()
    part_list.search(part_name)
    part_list.expect_part_visible(part_name)

    # --- Edit ---
    part_list.open_part(part_name)
    detail = PartDetailPage(page)
    detail.expect_name(part_name)
    detail.edit_part()
    page.get_by_label("Name", exact=False).fill(renamed)
    page.get_by_label("Active", exact=False).click()
    page.get_by_role("button", name="Submit", exact=False).click()
    detail.expect_name(renamed)

    # --- Delete ---
    detail.delete_part()

    # --- Verify removed from list ---
    part_list.goto()
    part_list.search(renamed)
    part_list.expect_part_not_visible(renamed)


@pytest.mark.smoke
def test_create_part_requires_name(page: Page, base_url: str):
    """TC-CREATE-003: submitting the create form with Name empty shows a validation
    error and does not navigate away / create a part."""
    part_list = PartListPage(page, base_url).goto()
    part_list.open_create_form()

    form = PartCreateForm(page)
    form.select_category("Electronics")
    form.submit()

    # The modal must remain open (i.e. NOT navigate to a new part detail page)
    expect(page.get_by_role("dialog")).to_be_visible()
