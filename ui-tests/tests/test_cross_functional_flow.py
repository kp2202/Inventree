"""Cross-functional flow: create a part -> add a parameter -> create initial stock
-> verify the part appears correctly filtered under its category view.

Traceability: composite flow referencing TC-CREATE-001, TC-VIEW-019, TC-VIEW-004, TC-CAT-003
"""
import pytest
from playwright.sync_api import Page

from pages.category_page import CategoryPage
from pages.part_create_page import PartCreateForm
from pages.part_detail_page import PartDetailPage
from pages.part_list_page import PartListPage


@pytest.mark.crossfunctional
def test_create_part_add_parameter_create_stock_verify_in_category(
    page: Page, base_url: str, unique_name: str
):
    part_name = f"CrossFunctional {unique_name}"

    # 1) Create the part inside a known category
    part_list = PartListPage(page, base_url).goto()
    part_list.open_create_form()
    form = PartCreateForm(page)
    form.fill_name(part_name).fill_description("Cross-functional flow test part")
    form.select_category("Electronics")
    form.submit()
    form.expect_closed()

    detail = PartDetailPage(page)
    detail.expect_name(part_name)

    # 2) Add a parameter (requires a "Resistance" parameter template to already exist)
    detail.add_parameter(template_name="Resistance", value="10k")

    # 3) Create an initial stock item for the part
    detail.add_stock_item(quantity="25", location="Warehouse A")

    # 4) Navigate to the category view and confirm the part is listed there
    category = CategoryPage(page, base_url).goto_index()
    category.open_category("Electronics")
    category.expect_part_listed(part_name)
