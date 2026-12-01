"""Purchases, transfers, assignments and expenditures: each must update stock correctly."""
from conftest import UI_URL
from pages.dashboard_page import DashboardPage
from pages.form_pages import AssignmentsPage, ExpendituresPage, PurchasesPage, TransfersPage


# ─── purchases ────────────────────────────────────────────────────────────────

def test_purchase_new_asset_adds_it_to_inventory(login_as, driver, unique_name):
    login_as("admin")
    page = PurchasesPage(driver, UI_URL).open()
    page.record(unique_name, "equipment", 25, base="Bravo Base").wait_form_closed()

    row = page.wait_for_row(unique_name)[0]
    assert row["Base"] == "Bravo Base"
    assert row["Qty"] == "25 units"
    assert row["Purchased By"] == "System Admin"
    assert DashboardPage(driver, UI_URL).open().quantity_of(unique_name, "Bravo Base") == 25


def test_purchase_existing_asset_increases_stock(login_as, driver, api):
    name = api.new_asset(base="Alpha Base", quantity=40)
    login_as("commander")
    PurchasesPage(driver, UI_URL).open().record(name, "equipment", 15).wait_form_closed()
    assert DashboardPage(driver, UI_URL).open().quantity_of(name, "Alpha Base") == 55


def test_purchase_rejects_zero_or_negative_quantity_in_form(login_as, driver, unique_name):
    login_as("admin")
    page = PurchasesPage(driver, UI_URL).open()
    for bad in (0, -5):
        if not page.form_is_open():
            page.open_form()
        page.type_into("Asset Name", unique_name).type_into("Base", "Alpha Base").type_into("Quantity", bad).submit()
        assert page.browser_blocked_submit("Quantity"), f"quantity {bad} should be blocked"
        assert page.form_is_open()
    assert page.rows_for(unique_name) == []


# ─── transfers ────────────────────────────────────────────────────────────────

def test_transfer_moves_stock_between_bases(login_as, driver, api):
    name = api.new_asset(base="Alpha Base", quantity=50)
    login_as("commander")
    page = TransfersPage(driver, UI_URL).open()
    page.transfer(name, "Bravo Base", 20).wait_form_closed()

    row = page.wait_for_row(name)[0]
    assert (row["From"], row["To"], row["Qty"]) == ("Alpha Base", "Bravo Base", "20")
    assert api.stock(name, "Alpha Base") == 30
    assert api.stock(name, "Bravo Base") == 20


def test_transfer_more_than_stock_is_refused(login_as, driver, api):
    name = api.new_asset(base="Alpha Base", quantity=10)
    login_as("commander")
    page = TransfersPage(driver, UI_URL).open()
    page.transfer(name, "Bravo Base", 11)
    assert page.error() == "Insufficient stock at Alpha Base. Available: 10"
    assert api.stock(name, "Alpha Base") == 10


def test_transfer_to_same_base_is_refused(login_as, driver, api):
    name = api.new_asset(base="Alpha Base", quantity=10)
    login_as("commander")
    page = TransfersPage(driver, UI_URL).open()
    page.transfer(name, "Alpha Base", 1)
    assert page.error() == "Source and destination base cannot be the same"


# ─── assignments ──────────────────────────────────────────────────────────────

def test_assign_and_return_updates_stock(login_as, driver, api):
    name = api.new_asset(base="Alpha Base", quantity=30)
    login_as("commander")
    page = AssignmentsPage(driver, UI_URL).open()
    page.assign(name, "Sgt. Rao", 12).wait_form_closed()

    row = page.wait_for_row(name)[0]
    assert (row["Assigned To"], row["Qty"], row["Status"]) == ("Sgt. Rao", "12", "Active")
    assert api.stock(name, "Alpha Base") == 18

    page.click_return(name)
    assert api.stock(name, "Alpha Base") == 30


def test_assign_more_than_stock_is_refused(login_as, driver, api):
    name = api.new_asset(base="Alpha Base", quantity=5)
    login_as("commander")
    page = AssignmentsPage(driver, UI_URL).open()
    page.assign(name, "Sgt. Rao", 6)
    assert page.error() == "Insufficient stock. Available: 5"


# ─── expenditures ─────────────────────────────────────────────────────────────

def test_officer_logs_expenditure(login_as, driver, api):
    name = api.new_asset(base="Bravo Base", quantity=100)
    login_as("officer")
    page = ExpendituresPage(driver, UI_URL).open()
    page.log(name, 35, "Training exercise").wait_form_closed()

    row = page.wait_for_row(name)[0]
    assert (row["Qty"], row["Reason"], row["Logged By"]) == ("35", "Training exercise", "Officer Bravo")
    assert api.stock(name, "Bravo Base") == 65


def test_expenditure_needs_a_reason(login_as, driver, api):
    name = api.new_asset(base="Bravo Base", quantity=10)
    login_as("officer")
    page = ExpendituresPage(driver, UI_URL).open()
    page.log(name, 1, reason=None)
    assert page.browser_blocked_submit("Reason")
    assert api.stock(name, "Bravo Base") == 10


def test_expenditure_of_unknown_asset_is_refused(login_as, driver, unique_name):
    login_as("officer")
    page = ExpendituresPage(driver, UI_URL).open()
    page.log(unique_name, 1, "Other")
    assert page.error() == "Insufficient stock. Available: 0"
