"""Authentication: logging in and out, and keeping pages behind the login."""
import base64
import json

import pytest
from selenium.common.exceptions import WebDriverException
from selenium.webdriver.support.ui import WebDriverWait

from conftest import UI_URL, USERS
from pages.login_page import LoginPage


@pytest.mark.parametrize("role", ["admin", "commander", "officer"])
def test_each_role_can_log_in(login_as, role):
    dashboard = login_as(role)
    user = USERS[role]
    assert dashboard.welcome_text() == f"Welcome back, {user['name']}"
    assert dashboard.sidebar_user()["name"] == user["name"]


def test_wrong_password_shows_error(driver):
    page = LoginPage(driver, UI_URL).open().fill("admin@mil.gov", "wrong-password").submit()
    assert page.error() == "Invalid credentials"
    assert page.path == "/login"


def test_unknown_email_shows_same_error(driver):
    """The message must not reveal whether the email exists."""
    page = LoginPage(driver, UI_URL).open().fill("nobody@mil.gov", "admin123").submit()
    assert page.error() == "Invalid credentials"


@pytest.mark.parametrize("email, password", [("", ""), ("admin@mil.gov", ""), ("", "admin123")])
def test_empty_fields_are_rejected(driver, email, password):
    page = LoginPage(driver, UI_URL).open().fill(email, password).submit()
    assert page.error() == "Please enter email and password"


def test_logout_returns_to_login_and_locks_pages(login_as, driver):
    login_as("admin").logout()
    driver.get(UI_URL + "/purchases")
    LoginPage(driver, UI_URL).wait_until_loaded()
    assert driver.current_url.endswith("/login")


@pytest.mark.parametrize("path", ["/", "/purchases", "/transfers", "/assignments", "/expenditures"])
def test_pages_need_login(driver, path):
    driver.get(UI_URL + path)
    LoginPage(driver, UI_URL).wait_until_loaded()
    assert driver.current_url.endswith("/login")


def test_forged_admin_token_is_rejected(driver):
    """A hand-made token claiming to be admin (wrong signature) must not give access."""
    def b64(data):
        return base64.urlsafe_b64encode(json.dumps(data).encode()).decode().rstrip("=")

    fake = ".".join([
        b64({"alg": "HS256", "typ": "JWT"}),
        b64({"id": 1, "name": "Hacker", "role": "admin", "base": None, "exp": 9999999999}),
        "invalidsignature",
    ])
    driver.get(UI_URL + "/login")
    driver.execute_script("localStorage.setItem('token', arguments[0]);", fake)
    driver.get(UI_URL + "/")

    # The backend rejects the token (401) and the app redirects back to login.
    # Ignore errors while the redirect is in progress.
    WebDriverWait(driver, 10, ignored_exceptions=[WebDriverException]).until(
        lambda d: d.current_url.endswith("/login") and d.find_elements(*LoginPage.EMAIL))
    assert driver.execute_script("return localStorage.getItem('token');") is None
