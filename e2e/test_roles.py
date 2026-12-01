"""Role-based access in the UI: what each role can see and do."""
import pytest

from conftest import UI_URL
from pages.form_pages import AssignmentsPage, ExpendituresPage, PurchasesPage, TransfersPage

PAGES = [PurchasesPage, TransfersPage, AssignmentsPage, ExpendituresPage]

# Which roles may create records on each page
CAN_CREATE = {
    "admin": {PurchasesPage, TransfersPage, AssignmentsPage, ExpendituresPage},
    "commander": {PurchasesPage, TransfersPage, AssignmentsPage, ExpendituresPage},
    "officer": {ExpendituresPage},
}


@pytest.mark.parametrize("role", ["admin", "commander", "officer"])
def test_create_buttons_match_role(login_as, driver, role):
    login_as(role)
    for page_class in PAGES:
        page = page_class(driver, UI_URL).open()
        expected = page_class in CAN_CREATE[role]
        assert page.can_create() == expected, f"{role} on {page_class.TITLE}"


@pytest.mark.parametrize("role, bases", [
    ("admin", {"Alpha Base", "Bravo Base"}),
    ("commander", {"Alpha Base"}),
    ("officer", {"Bravo Base"}),
])
def test_dashboard_only_shows_own_base(login_as, role, bases):
    assert login_as(role).bases_shown() == bases


@pytest.mark.parametrize("role, expected", [("admin", True), ("commander", False), ("officer", False)])
def test_base_filter_only_for_admin(login_as, role, expected):
    assert login_as(role).has_base_filter() == expected


def test_commander_base_is_locked_to_own_base(login_as, driver):
    login_as("commander")
    page = PurchasesPage(driver, UI_URL).open().open_form()
    base = page.field("Base")
    assert base.get_attribute("value") == "Alpha Base"
    assert not base.is_enabled()


def test_admin_can_choose_any_base(login_as, driver):
    login_as("admin")
    page = PurchasesPage(driver, UI_URL).open().open_form()
    assert page.field("Base").is_enabled()


def test_officer_cannot_return_assignments(login_as, driver, api):
    name = api.new_asset(base="Bravo Base", quantity=10)
    r = api.call("POST", "/assignments", "admin",
                 json={"asset_name": name, "base": "Bravo Base", "assigned_to": "Pvt. Test", "quantity": 1})
    assert r.status_code == 201

    login_as("officer")
    page = AssignmentsPage(driver, UI_URL).open()
    page.wait_for_row(name)
    assert page.return_button_count() == 0


@pytest.mark.parametrize("role, other_base", [("commander", "Bravo Base"), ("officer", "Alpha Base")])
def test_records_from_other_base_are_hidden(login_as, driver, api, role, other_base):
    own_base = {"commander": "Alpha Base", "officer": "Bravo Base"}[role]
    mine = api.new_asset(base=own_base, quantity=5)
    theirs = api.new_asset(base=other_base, quantity=5)
    login_as(role)
    page = PurchasesPage(driver, UI_URL).open()
    page.wait_for_row(mine)  # table has loaded
    assert page.rows_for(theirs) == []
    assert all(r["Base"] == own_base for r in page.rows())
