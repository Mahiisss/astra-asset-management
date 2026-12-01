"""Activity log, date filters, CSV export, success messages, low-stock alerts, chart and phone layout."""
import csv
import io

from selenium.webdriver.common.by import By
from selenium.webdriver.common.keys import Keys

from conftest import UI_URL
from pages.dashboard_page import DashboardPage
from pages.form_pages import ActivityPage, PurchasesPage
from pages.login_page import LoginPage


# ─── activity log ─────────────────────────────────────────────────────────────

def test_activity_log_shows_each_kind_of_action(login_as, driver, api):
    name = api.new_asset(base="Alpha Base", quantity=50)
    api.call("POST", "/transfers", "admin", json={
        "asset_name": name, "from_base": "Alpha Base", "to_base": "Bravo Base", "quantity": 10})
    api.call("POST", "/assignments", "admin", json={
        "asset_name": name, "base": "Alpha Base", "assigned_to": "Sgt. Rao", "quantity": 5})
    api.call("POST", "/expenditures", "admin", json={
        "asset_name": name, "base": "Alpha Base", "quantity": 2, "reason": "Training exercise"})

    login_as("admin").go_to("Activity Log")
    page = ActivityPage(driver, UI_URL).wait_until_loaded()
    page.wait.until(lambda d: len(page.rows_for(name)) == 4)

    rows = {r["Type"]: r for r in page.rows_for(name)}
    assert set(rows) == {"purchase", "transfer", "assignment", "expenditure"}
    assert rows["transfer"]["Details"] == "Alpha Base → Bravo Base"
    assert rows["assignment"]["Details"] == "Assigned to Sgt. Rao"
    assert rows["expenditure"]["Details"] == "Training exercise"
    assert all(r["By"] == "System Admin" for r in rows.values())


def test_activity_type_filter(login_as, driver, api):
    name = api.new_asset(base="Alpha Base", quantity=20)
    api.call("POST", "/transfers", "admin", json={
        "asset_name": name, "from_base": "Alpha Base", "to_base": "Bravo Base", "quantity": 1})
    login_as("admin")
    page = ActivityPage(driver, UI_URL).open().filter_type("transfer")
    assert page.rows_for(name) and all(r["Type"] == "transfer" for r in page.rows())


def test_activity_hides_other_bases(login_as, driver, api):
    mine = api.new_asset(base="Bravo Base", quantity=5)
    theirs = api.new_asset(base="Alpha Base", quantity=5)
    login_as("officer")
    page = ActivityPage(driver, UI_URL).open()
    page.wait_for_row(mine)
    assert page.rows_for(theirs) == []


# ─── date filter and CSV export ───────────────────────────────────────────────

def test_date_filter_hides_records_outside_range(login_as, driver, api):
    name = api.new_asset(base="Alpha Base", quantity=7)
    login_as("admin")
    page = PurchasesPage(driver, UI_URL).open()
    page.wait_for_row(name)

    page.set_dates(from_date="2099-01-01").wait_for_empty_table()
    assert page.rows_for(name) == []

    page.clear_dates().wait_for_row(name)


def test_csv_export_matches_table(login_as, driver, api):
    name = api.new_asset(base="Alpha Base", quantity=33)
    login_as("admin")
    page = PurchasesPage(driver, UI_URL).open()
    page.wait_for_row(name)

    rows = list(csv.DictReader(io.StringIO(page.export_csv())))
    assert len(rows) == len(page.rows())
    mine = [r for r in rows if r["Asset"] == name]
    assert len(mine) == 1
    assert (mine[0]["Base"], mine[0]["Quantity"], mine[0]["Purchased By"]) == ("Alpha Base", "33", "System Admin")


# ─── feedback, alerts and chart ───────────────────────────────────────────────

def test_success_message_after_purchase(login_as, driver, unique_name):
    login_as("admin")
    page = PurchasesPage(driver, UI_URL).open()
    page.record(unique_name, "equipment", 9, base="Alpha Base").wait_form_closed()
    assert page.toast() == f"Purchase recorded: 9 × {unique_name}"


def test_low_stock_is_flagged(login_as, api):
    low = api.new_asset(base="Alpha Base", quantity=5)
    healthy = api.new_asset(base="Alpha Base", quantity=500)
    dashboard = login_as("admin")
    assert dashboard.status_of(low, "Alpha Base") == "Low stock"
    assert dashboard.status_of(healthy, "Alpha Base") == "OK"
    assert low in dashboard.low_stock_alert()
    assert healthy not in dashboard.low_stock_alert()


def test_stock_by_base_chart_matches_inventory(login_as):
    dashboard = login_as("admin")
    rows = dashboard.rows()
    for asset_type, bases in dashboard.chart_values().items():
        for base, total in bases.items():
            expected = sum(r["quantity"] for r in rows if r["type"] == asset_type and r["base"] == base)
            assert total == expected, (asset_type, base)


# ─── usability ────────────────────────────────────────────────────────────────

def test_enter_key_submits_login(driver):
    page = LoginPage(driver, UI_URL).open().fill("admin@mil.gov", "admin123")
    driver.find_element(*LoginPage.PASSWORD).send_keys(Keys.ENTER)
    DashboardPage(driver, UI_URL).wait_until_loaded()


"""Activity log, date filters, CSV export, success messages, low-stock alerts, chart and phone layout."""
import csv
import io

from selenium.webdriver.common.by import By
from selenium.webdriver.common.keys import Keys

from conftest import UI_URL
from pages.dashboard_page import DashboardPage
from pages.form_pages import ActivityPage, PurchasesPage
from pages.login_page import LoginPage


# ─── activity log ─────────────────────────────────────────────────────────────

def test_activity_log_shows_each_kind_of_action(login_as, driver, api):
    name = api.new_asset(base="Alpha Base", quantity=50)
    api.call("POST", "/transfers", "admin", json={
        "asset_name": name, "from_base": "Alpha Base", "to_base": "Bravo Base", "quantity": 10})
    api.call("POST", "/assignments", "admin", json={
        "asset_name": name, "base": "Alpha Base", "assigned_to": "Sgt. Rao", "quantity": 5})
    api.call("POST", "/expenditures", "admin", json={
        "asset_name": name, "base": "Alpha Base", "quantity": 2, "reason": "Training exercise"})

    login_as("admin").go_to("Activity Log")
    page = ActivityPage(driver, UI_URL).wait_until_loaded()
    page.wait.until(lambda d: len(page.rows_for(name)) == 4)

    rows = {r["Type"]: r for r in page.rows_for(name)}
    assert set(rows) == {"purchase", "transfer", "assignment", "expenditure"}
    assert rows["transfer"]["Details"] == "Alpha Base → Bravo Base"
    assert rows["assignment"]["Details"] == "Assigned to Sgt. Rao"
    assert rows["expenditure"]["Details"] == "Training exercise"
    assert all(r["By"] == "System Admin" for r in rows.values())


def test_activity_type_filter(login_as, driver, api):
    name = api.new_asset(base="Alpha Base", quantity=20)
    api.call("POST", "/transfers", "admin", json={
        "asset_name": name, "from_base": "Alpha Base", "to_base": "Bravo Base", "quantity": 1})
    login_as("admin")
    page = ActivityPage(driver, UI_URL).open().filter_type("transfer")
    assert page.rows_for(name) and all(r["Type"] == "transfer" for r in page.rows())


def test_activity_hides_other_bases(login_as, driver, api):
    mine = api.new_asset(base="Bravo Base", quantity=5)
    theirs = api.new_asset(base="Alpha Base", quantity=5)
    login_as("officer")
    page = ActivityPage(driver, UI_URL).open()
    page.wait_for_row(mine)
    assert page.rows_for(theirs) == []


# ─── date filter and CSV export ───────────────────────────────────────────────

def test_date_filter_hides_records_outside_range(login_as, driver, api):
    name = api.new_asset(base="Alpha Base", quantity=7)
    login_as("admin")
    page = PurchasesPage(driver, UI_URL).open()
    page.wait_for_row(name)

    page.set_dates(from_date="2099-01-01").wait_for_empty_table()
    assert page.rows_for(name) == []

    page.clear_dates().wait_for_row(name)


def test_csv_export_matches_table(login_as, driver, api):
    name = api.new_asset(base="Alpha Base", quantity=33)
    login_as("admin")
    page = PurchasesPage(driver, UI_URL).open()
    page.wait_for_row(name)

    rows = list(csv.DictReader(io.StringIO(page.export_csv())))
    assert len(rows) == len(page.rows())
    mine = [r for r in rows if r["Asset"] == name]
    assert len(mine) == 1
    assert (mine[0]["Base"], mine[0]["Quantity"], mine[0]["Purchased By"]) == ("Alpha Base", "33", "System Admin")


# ─── feedback, alerts and chart ───────────────────────────────────────────────

def test_success_message_after_purchase(login_as, driver, unique_name):
    login_as("admin")
    page = PurchasesPage(driver, UI_URL).open()
    page.record(unique_name, "equipment", 9, base="Alpha Base").wait_form_closed()
    assert page.toast() == f"Purchase recorded: 9 × {unique_name}"


def test_low_stock_is_flagged(login_as, api):
    low = api.new_asset(base="Alpha Base", quantity=5)
    healthy = api.new_asset(base="Alpha Base", quantity=500)
    dashboard = login_as("admin")
    assert dashboard.status_of(low, "Alpha Base") == "Low stock"
    assert dashboard.status_of(healthy, "Alpha Base") == "OK"
    assert low in dashboard.low_stock_alert()
    assert healthy not in dashboard.low_stock_alert()


def test_stock_by_base_chart_matches_inventory(login_as):
    dashboard = login_as("admin")
    rows = dashboard.rows()
    for asset_type, bases in dashboard.chart_values().items():
        for base, total in bases.items():
            expected = sum(r["quantity"] for r in rows if r["type"] == asset_type and r["base"] == base)
            assert total == expected, (asset_type, base)


# ─── usability ────────────────────────────────────────────────────────────────

def test_enter_key_submits_login(driver):
    page = LoginPage(driver, UI_URL).open().fill("admin@mil.gov", "admin123")
    driver.find_element(*LoginPage.PASSWORD).send_keys(Keys.ENTER)
    DashboardPage(driver, UI_URL).wait_until_loaded()

def test_phone_layout(login_as, driver):
    try:
        # Force a 390px viewport, regardless of Chrome's minimum window size.
        driver.execute_cdp_cmd("Emulation.setDeviceMetricsOverride", {
            "width": 390,
            "height": 844,
            "deviceScaleFactor": 1,
            "mobile": False,
        })

        login_as("commander")

        viewport_width = driver.execute_script("return window.innerWidth")
        assert viewport_width == 390, (
            f"Expected a 390px viewport, got {viewport_width}px"
        )

        sidebar_position = driver.execute_script(
            "return getComputedStyle(document.querySelector('.sidebar')).position"
        )
        content_margin = driver.execute_script(
            "return getComputedStyle(document.querySelector('.main-content')).marginLeft"
        )
        assert sidebar_position == "static"
        assert content_margin == "0px"

        # The page should fit without horizontal scrolling.
        page_width, available_width = driver.execute_script(
            "return [document.documentElement.scrollWidth, "
            "document.documentElement.clientWidth]"
        )
        assert page_width <= available_width + 1, (
            f"Horizontal overflow: page={page_width}px, "
            f"available={available_width}px"
        )

        # Navigation should still work at this width.
        driver.find_element(
            By.XPATH, "//nav//a[normalize-space()='Purchases']"
        ).click()
        PurchasesPage(driver, UI_URL).wait_until_loaded()

    finally:
        # Restore normal sizing, even if the test fails.
        driver.execute_cdp_cmd("Emulation.clearDeviceMetricsOverride", {})
   