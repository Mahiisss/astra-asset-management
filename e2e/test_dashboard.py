"""Dashboard: totals, filters and the net movement breakdown."""
from conftest import UI_URL
from pages.dashboard_page import DashboardPage

TYPES = {"Vehicles": "vehicle", "Weapons": "weapon", "Ammunition": "ammunition", "Equipment": "equipment"}


def test_stat_cards_match_inventory_table(login_as):
    dashboard = login_as("admin")
    rows = dashboard.rows()
    for label, asset_type in TYPES.items():
        expected = sum(r["quantity"] for r in rows if r["type"] == asset_type)
        assert dashboard.stat(label) == expected, label


def test_stat_cards_only_count_own_base(login_as):
    dashboard = login_as("officer")
    rows = dashboard.rows()
    assert {r["base"] for r in rows} == {"Bravo Base"}
    assert dashboard.stat("Vehicles") == sum(r["quantity"] for r in rows if r["type"] == "vehicle")


def test_search_filters_rows(login_as):
    dashboard = login_as("admin").search("rifle")
    names = [r["name"] for r in dashboard.rows()]
    assert names and all("rifle" in n.lower() for n in names)


def test_search_with_no_match_shows_empty_message(login_as, driver):
    login_as("admin").search("zzz-no-such-asset")
    assert "No assets found" in driver.page_source


def test_type_filter(login_as):
    rows = login_as("admin").filter_type("ammunition").rows()
    assert rows and all(r["type"] == "ammunition" for r in rows)


def test_net_movement_breakdown(login_as, driver, api):
    """Buy 100, transfer 30 out, assign 15, expend 10 -> 45 left, and the modal explains why."""
    name = api.new_asset(base="Alpha Base", quantity=100)
    assert api.call("POST", "/transfers", "admin", json={
        "asset_name": name, "from_base": "Alpha Base", "to_base": "Bravo Base", "quantity": 30}).status_code == 201
    assert api.call("POST", "/assignments", "admin", json={
        "asset_name": name, "base": "Alpha Base", "assigned_to": "Cpl. Das", "quantity": 15}).status_code == 201
    assert api.call("POST", "/expenditures", "admin", json={
        "asset_name": name, "base": "Alpha Base", "quantity": 10, "reason": "Other"}).status_code == 201

    dashboard = login_as("admin")
    assert dashboard.quantity_of(name, "Alpha Base") == 45
    assert dashboard.quantity_of(name, "Bravo Base") == 30

    movement = dashboard.open_movement(name, "Alpha Base")
    assert movement["Purchased"] == "+100"
    assert movement["Transferred Out"] == "-30"
    assert movement["Assigned"] == "-15"
    assert movement["Expended"] == "-10"
    assert movement["Net Balance"] == "45 units"
    dashboard.close_movement()
