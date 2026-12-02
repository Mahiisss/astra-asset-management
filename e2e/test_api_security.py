"""
API-level security checks. The UI hides some actions, but an attacker can call the API
directly, so the backend must enforce the same rules.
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


def test_officer_cannot_expend_other_base_stock(api):
    name = api.new_asset(base="Alpha Base", quantity=10)
    r = api.call("POST", "/expenditures", "officer", json={
        "asset_name": name, "base": "Alpha Base", "quantity": 10, "reason": "Other"})
    assert r.status_code == 403
    assert api.stock(name, "Alpha Base") == 10


def test_commander_cannot_assign_other_base_stock(api):
    name = api.new_asset(base="Bravo Base", quantity=10)
    r = api.call("POST", "/assignments", "commander", json={
        "asset_name": name, "base": "Bravo Base", "assigned_to": "Pvt. X", "quantity": 10})
    assert r.status_code == 403
    assert api.stock(name, "Bravo Base") == 10


# ─── input validation ─────────────────────────────────────────────────────────

def test_negative_purchase_is_refused(api):
    name = api.new_asset(base="Alpha Base", quantity=10)
    r = api.call("POST", "/purchases", "admin", json={
        "asset_name": name, "asset_type": "equipment", "base": "Alpha Base", "quantity": -8})
    assert r.status_code == 400
    assert api.stock(name, "Alpha Base") == 10


def test_negative_transfer_is_refused(api):
    name = api.new_asset(base="Alpha Base", quantity=10)
    r = api.call("POST", "/transfers", "admin", json={
        "asset_name": name, "from_base": "Alpha Base", "to_base": "Bravo Base", "quantity": -5})
    assert r.status_code == 400
    assert api.stock(name, "Alpha Base") == 10


# ─── other endpoints ──────────────────────────────────────────────────────────

def test_me_returns_current_user(api):
    r = api.call("GET", "/auth/me", "commander")
    assert r.status_code == 200
    assert r.json()["email"] == USERS["commander"]["email"]


def test_seed_route_is_not_public():
    assert requests.get(API_URL + "/seed").status_code in (401, 403, 404)


def test_app_works_without_jwt_secret_env(tmp_path):
    """In development the app must work without JWT_SECRET (login and later requests use the same secret)."""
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


def test_commander_cannot_return_other_base_assignment(api):
    name = api.new_asset(base="Bravo Base", quantity=10)
    assignment = api.call("POST", "/assignments", "admin", json={
        "asset_name": name, "base": "Bravo Base", "assigned_to": "Pvt. X", "quantity": 4}).json()
    r = api.call("PATCH", f"/assignments/{assignment['id']}/return", "commander")
    assert r.status_code == 403
    assert api.stock(name, "Bravo Base") == 6


# ─── input validation (hardening) ─────────────────────────────────────────────

@pytest.mark.parametrize("quantity", [0, -1, 1.5, "10", None, 10**10])
def test_invalid_quantities_are_refused(api, quantity):
    name = api.new_asset(base="Alpha Base", quantity=10)
    r = api.call("POST", "/purchases", "admin", json={
        "asset_name": name, "asset_type": "equipment", "base": "Alpha Base", "quantity": quantity})
    assert r.status_code == 400
    assert "quantity" in r.json()["error"]
    assert api.stock(name, "Alpha Base") == 10


def test_unknown_asset_type_is_refused(api):
    r = api.call("POST", "/purchases", "admin", json={
        "asset_name": "X", "asset_type": "spaceship", "base": "Alpha Base", "quantity": 1})
    assert r.status_code == 400


def test_overlong_text_is_refused(api):
    r = api.call("POST", "/purchases", "admin", json={
        "asset_name": "X" * 101, "asset_type": "equipment", "base": "Alpha Base", "quantity": 1})
    assert r.status_code == 400


def test_malformed_json_gets_400_not_500(api):
    headers = {"Authorization": f"Bearer {api.token('admin')}", "Content-Type": "application/json"}
    r = requests.post(API_URL + "/purchases", data="{not json", headers=headers)
    assert r.status_code == 400


def test_unknown_api_route_returns_json_404():
    r = requests.get(API_URL + "/does-not-exist")
    assert r.status_code == 404
    assert r.json() == {"error": "Not found"}


def test_security_headers_are_set():
    headers = requests.get(API_URL + "/health").headers
    assert headers.get("X-Content-Type-Options") == "nosniff"
    assert "Content-Security-Policy" in headers
    assert "X-Powered-By" not in headers  # don't advertise the server framework


def test_login_email_is_case_insensitive():
    r = requests.post(API_URL + "/auth/login", json={"email": "Admin@MIL.gov", "password": "admin123"})
    assert r.status_code == 200


def test_failed_logins_are_rate_limited(tmp_path):
    """After too many wrong passwords from one IP, further attempts are blocked (429)."""
    port = 5098
    proc = start_backend(port, tmp_path / "ratelimit.db", "secret", extra_env={"LOGIN_RATE_LIMIT": "3"})
    try:
        url = f"http://localhost:{port}/api/auth/login"
        good = {"email": "admin@mil.gov", "password": "admin123"}
        bad = {"email": "admin@mil.gov", "password": "wrong"}
        # Successful logins don't count towards the limit
        assert all(requests.post(url, json=good).status_code == 200 for _ in range(5))
        codes = [requests.post(url, json=bad).status_code for _ in range(5)]
        assert codes[:3] == [401, 401, 401]
        assert codes[3:] == [429, 429]
        assert "Too many failed login attempts" in requests.post(url, json=bad).json()["error"]
    finally:
        proc.terminate()
        proc.wait(timeout=10)


def test_wrong_email_and_wrong_password_take_similar_time(tmp_path):
    """The error message is the same either way; the response time must not give it away either."""
    import statistics
    import time

    port = 5097
    proc = start_backend(port, tmp_path / "timing.db", "secret", extra_env={"LOGIN_RATE_LIMIT": "1000"})
    try:
        url = f"http://localhost:{port}/api/auth/login"

        def median_time(body):
            times = []
            for _ in range(7):
                start = time.perf_counter()
                assert requests.post(url, json=body).status_code == 401
                times.append(time.perf_counter() - start)
            return statistics.median(times)

        wrong_password = median_time({"email": "admin@mil.gov", "password": "wrong"})
        wrong_email = median_time({"email": "nobody@mil.gov", "password": "wrong"})
        # without the fix, a wrong email answers in ~1 ms and a wrong password in ~50+ ms
        assert wrong_email > wrong_password * 0.5, (wrong_email, wrong_password)
    finally:
        proc.terminate()
        proc.wait(timeout=10)


# ─── activity log ─────────────────────────────────────────────────────────────

def test_activity_log_respects_base(api):
    name = api.new_asset(base="Alpha Base", quantity=10)
    names = lambda role: {a["asset_name"] for a in api.call("GET", "/activity", role).json()}
    assert name in names("admin")
    assert name in names("commander")      # Alpha Base
    assert name not in names("officer")    # Bravo Base


def test_activity_includes_transfers_into_own_base(api):
    name = api.new_asset(base="Alpha Base", quantity=10)
    api.call("POST", "/transfers", "admin", json={
        "asset_name": name, "from_base": "Alpha Base", "to_base": "Bravo Base", "quantity": 3})
    rows = [a for a in api.call("GET", "/activity?type=transfer", "officer").json() if a["asset_name"] == name]
    assert len(rows) == 1
    assert rows[0]["details"] == "Alpha Base → Bravo Base"


@pytest.mark.parametrize("query", ["type=spaceship", "from=yesterday", "to=2026-13"])
def test_activity_rejects_bad_filters(api, query):
    assert api.call("GET", f"/activity?{query}", "admin").status_code == 400


# ─── known bases only ─────────────────────────────────────────────────────────

def test_bases_list_needs_login(api):
    assert requests.get(API_URL + "/bases").status_code == 401
    assert api.call("GET", "/bases", "officer").json() == ["Alpha Base", "Bravo Base"]


@pytest.mark.parametrize("path, body", [
    ("/purchases", {"asset_name": "X", "asset_type": "weapon", "base": "astra", "quantity": 2}),
    ("/purchases", {"asset_name": "X", "asset_type": "weapon", "base": "alpha base", "quantity": 2}),
    ("/transfers", {"asset_name": "AK-47 Rifle", "from_base": "Alpha Base", "to_base": "Charlie Base", "quantity": 1}),
    ("/assignments", {"asset_name": "X", "base": "Nowhere", "assigned_to": "Pvt. X", "quantity": 1}),
    ("/expenditures", {"asset_name": "X", "base": "Nowhere", "quantity": 1, "reason": "Other"}),
])
def test_unknown_base_is_refused(api, path, body):
    """A typo in the base name must not quietly create a new base."""
    r = api.call("POST", path, "admin", json=body)
    assert r.status_code == 400
    assert "must be one of: Alpha Base, Bravo Base" in r.json()["error"]
