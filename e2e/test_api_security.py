"""
API-level security checks. The UI hides some actions, but an attacker can call the API
directly, so the backend must enforce the same rules.

Tests marked xfail document real bugs that the suite found. Remove the marker once fixed.
"""
import pytest
import requests

from conftest import API_URL, BACKEND, USERS, start_backend


# ─── authentication ───────────────────────────────────────────────────────────

@pytest.mark.parametrize("path", ["/assets", "/purchases", "/transfers", "/assignments", "/expenditures"])
def test_requests_without_token_are_refused(path):
    assert requests.get(API_URL + path).status_code == 401


def test_fake_token_is_refused():
    r = requests.get(API_URL + "/assets", headers={"Authorization": "Bearer abc.def.ghi"})
    assert r.status_code == 401


def test_password_is_never_returned_on_login():
    r = requests.post(API_URL + "/auth/login", json={"email": "admin@mil.gov", "password": "admin123"})
    assert r.status_code == 200
    assert "password" not in r.json()["user"]


# ─── authorization ────────────────────────────────────────────────────────────

def test_officer_cannot_purchase(api):
    r = api.call("POST", "/purchases", "officer", json={
        "asset_name": "X", "asset_type": "equipment", "base": "Bravo Base", "quantity": 1})
    assert r.status_code == 403


def test_commander_cannot_purchase_for_other_base(api):
    r = api.call("POST", "/purchases", "commander", json={
        "asset_name": "X", "asset_type": "equipment", "base": "Bravo Base", "quantity": 1})
    assert r.status_code == 403


def test_commander_cannot_transfer_from_other_base(api):
    name = api.new_asset(base="Bravo Base", quantity=10)
    r = api.call("POST", "/transfers", "commander", json={
        "asset_name": name, "from_base": "Bravo Base", "to_base": "Alpha Base", "quantity": 1})
    assert r.status_code == 403
    assert api.stock(name, "Bravo Base") == 10


@pytest.mark.xfail(strict=True, reason="BUG: POST /api/expenditures has no base check, so an officer "
                                        "at Bravo Base can use up stock at Alpha Base.")
def test_officer_cannot_expend_other_base_stock(api):
    name = api.new_asset(base="Alpha Base", quantity=10)
    r = api.call("POST", "/expenditures", "officer", json={
        "asset_name": name, "base": "Alpha Base", "quantity": 10, "reason": "Other"})
    assert r.status_code == 403
    assert api.stock(name, "Alpha Base") == 10


@pytest.mark.xfail(strict=True, reason="BUG: POST /api/assignments has no base check, so the Alpha Base "
                                        "commander can assign out Bravo Base stock.")
def test_commander_cannot_assign_other_base_stock(api):
    name = api.new_asset(base="Bravo Base", quantity=10)
    r = api.call("POST", "/assignments", "commander", json={
        "asset_name": name, "base": "Bravo Base", "assigned_to": "Pvt. X", "quantity": 10})
    assert r.status_code == 403
    assert api.stock(name, "Bravo Base") == 10


# ─── input validation ─────────────────────────────────────────────────────────

@pytest.mark.xfail(strict=True, reason="BUG: the backend accepts a negative purchase quantity, which "
                                        "silently REDUCES stock. Only the browser form blocks it.")
def test_negative_purchase_is_refused(api):
    name = api.new_asset(base="Alpha Base", quantity=10)
    r = api.call("POST", "/purchases", "admin", json={
        "asset_name": name, "asset_type": "equipment", "base": "Alpha Base", "quantity": -8})
    assert r.status_code == 400
    assert api.stock(name, "Alpha Base") == 10


@pytest.mark.xfail(strict=True, reason="BUG: a negative transfer passes the stock check and moves stock "
                                        "the wrong way (from the destination to the source).")
def test_negative_transfer_is_refused(api):
    name = api.new_asset(base="Alpha Base", quantity=10)
    r = api.call("POST", "/transfers", "admin", json={
        "asset_name": name, "from_base": "Alpha Base", "to_base": "Bravo Base", "quantity": -5})
    assert r.status_code == 400
    assert api.stock(name, "Alpha Base") == 10


# ─── other endpoints ──────────────────────────────────────────────────────────

@pytest.mark.xfail(strict=True, reason="BUG: GET /api/auth/me uses an undefined 'token' variable, "
                                        "so it returns 401 even for a valid token.")
def test_me_returns_current_user(api):
    r = api.call("GET", "/auth/me", "commander")
    assert r.status_code == 200
    assert r.json()["email"] == USERS["commander"]["email"]


@pytest.mark.xfail(strict=True, reason="SECURITY: the 'temporary' GET /api/seed route is still live and "
                                        "needs no login. Anyone can call it in production.")
def test_seed_route_is_not_public():
    assert requests.get(API_URL + "/seed").status_code in (401, 403, 404)


@pytest.mark.xfail(strict=True, reason="BUG: login signs tokens with a fallback secret when JWT_SECRET "
                                        "is not set, but the auth middleware verifies with "
                                        "process.env.JWT_SECRET only, so every request after login fails.")
def test_app_works_without_jwt_secret_env(tmp_path):
    env_file = BACKEND / ".env"
    if env_file.exists() and "JWT_SECRET" in env_file.read_text():
        pytest.skip("backend/.env sets JWT_SECRET, so this bug can't show on this machine")
    port = 5099
    proc = start_backend(port, tmp_path / "nosecret.db", jwt_secret=None)
    try:
        base = f"http://localhost:{port}/api"
        login = requests.post(base + "/auth/login", json={"email": "admin@mil.gov", "password": "admin123"})
        assert login.status_code == 200
        token = login.json()["token"]
        assert requests.get(base + "/assets", headers={"Authorization": f"Bearer {token}"}).status_code == 200
    finally:
        proc.terminate()
        proc.wait(timeout=10)
