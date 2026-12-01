"""
Test setup: starts the real backend (with a fresh, seeded test database) and serves
the built React frontend, then gives each test a fresh Chrome browser.

Before running:  cd frontend && npm run build
Run tests:       cd e2e && pytest
"""
import functools
import http.server
import os
import shutil
import socket
import subprocess
import sys
import tempfile
import threading
import time
import uuid
from pathlib import Path

import pytest
import requests
from selenium import webdriver
from selenium.webdriver.chrome.service import Service

ROOT = Path(__file__).resolve().parent.parent
BACKEND = ROOT / "backend"
FRONTEND_BUILD = ROOT / "frontend" / "build"

API_PORT = 5000   # the frontend build calls http://localhost:5000/api
UI_PORT = 3055
API_URL = f"http://localhost:{API_PORT}/api"
UI_URL = f"http://localhost:{UI_PORT}"
JWT_SECRET = "e2e-test-secret"

USERS = {
    "admin": {"email": "admin@mil.gov", "password": "admin123", "name": "System Admin", "base": None},
    "commander": {"email": "commander@mil.gov", "password": "commander123", "name": "Commander Alpha", "base": "Alpha Base"},
    "officer": {"email": "officer@mil.gov", "password": "officer123", "name": "Officer Bravo", "base": "Bravo Base"},
}

SCREENSHOTS = Path(__file__).resolve().parent / "screenshots"


# ─── helpers ──────────────────────────────────────────────────────────────────

def port_in_use(port):
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.settimeout(0.5)
        return s.connect_ex(("127.0.0.1", port)) == 0


def wait_for(url, timeout=30):
    end = time.time() + timeout
    while time.time() < end:
        try:
            if requests.get(url, timeout=2).status_code < 500:
                return
        except requests.RequestException:
            pass
        time.sleep(0.3)
    raise RuntimeError(f"{url} did not start within {timeout}s")


def start_backend(port, db_path, jwt_secret, extra_env=None):
    env = {**os.environ, "PORT": str(port), "DB_PATH": str(db_path), **(extra_env or {})}
    env.pop("JWT_SECRET", None)
    if jwt_secret:
        env["JWT_SECRET"] = jwt_secret
    subprocess.run(["node", "db/seed.js"], cwd=BACKEND, env=env, check=True, capture_output=True)
    proc = subprocess.Popen(["node", "index.js"], cwd=BACKEND, env=env,
                            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    wait_for(f"http://localhost:{port}/api/health")
    return proc


class SPAHandler(http.server.SimpleHTTPRequestHandler):
    """Serves the React build; unknown paths get index.html so /login etc. work."""

    def send_head(self):
        path = self.translate_path(self.path.split("?")[0])
        if not os.path.exists(path):
            self.path = "/index.html"
        return super().send_head()

    def log_message(self, *args):
        pass


# ─── servers (once per test run) ──────────────────────────────────────────────

@pytest.fixture(scope="session", autouse=True)
def app_servers():
    if not (FRONTEND_BUILD / "index.html").exists():
        pytest.exit("Frontend build not found. Run:  cd frontend && npm run build", returncode=1)
    # Safety: never run the tests against the live (Render) backend
    bundle = " ".join(p.read_text(encoding="utf-8", errors="ignore")
                      for p in (FRONTEND_BUILD / "static" / "js").glob("main*.js"))
    if API_URL not in bundle:
        pytest.exit(f"The frontend build does not point at {API_URL} (it may use your live backend). "
                    f"Rebuild it with REACT_APP_API_URL={API_URL} before testing.", returncode=1)
    for port in (API_PORT, UI_PORT):
        if port_in_use(port):
            pytest.exit(f"Port {port} is already in use. Stop your dev servers first "
                        f"(the tests start their own backend with a separate test database).", returncode=1)

    tmp = Path(tempfile.mkdtemp(prefix="kb-e2e-"))
    backend = start_backend(API_PORT, tmp / "test.db", JWT_SECRET)

    handler = functools.partial(SPAHandler, directory=str(FRONTEND_BUILD))
    ui = http.server.ThreadingHTTPServer(("127.0.0.1", UI_PORT), handler)
    threading.Thread(target=ui.serve_forever, daemon=True).start()

    yield

    ui.shutdown()
    backend.terminate()
    backend.wait(timeout=10)
    shutil.rmtree(tmp, ignore_errors=True)


# ─── browser (fresh one per test) ─────────────────────────────────────────────

@pytest.fixture
def driver(request):
    options = webdriver.ChromeOptions()
    if os.environ.get("HEADED") != "1":
        options.add_argument("--headless=new")
    for arg in ("--no-sandbox", "--disable-dev-shm-usage", "--window-size=1400,1000"):
        options.add_argument(arg)
    # Turn off Chrome's password manager: its "Change your password" / "Save password"
    # popups steal clicks after logging in with demo passwords
    options.add_experimental_option("prefs", {
        "credentials_enable_service": False,
        "profile.password_manager_enabled": False,
        "profile.password_manager_leak_detection": False,
    })
    options.add_argument("--disable-features=PasswordLeakDetection,PasswordManagerOnboarding")
    if os.environ.get("CHROME_BINARY"):
        options.binary_location = os.environ["CHROME_BINARY"]
    service = Service(os.environ["CHROMEDRIVER"]) if os.environ.get("CHROMEDRIVER") else None

    drv = webdriver.Chrome(options=options, service=service)
    drv.implicitly_wait(0)
    yield drv

    # Save a screenshot when a test fails, to make failures easy to debug
    report = getattr(request.node, "rep_call", None)
    if report is not None and report.failed:
        SCREENSHOTS.mkdir(exist_ok=True)
        drv.save_screenshot(str(SCREENSHOTS / f"{request.node.name}.png"))
    drv.quit()


@pytest.hookimpl(hookwrapper=True)
def pytest_runtest_makereport(item, call):
    outcome = yield
    report = outcome.get_result()
    if report.when == "call":
        item.rep_call = report


# ─── logged-in pages and API helpers ──────────────────────────────────────────

@pytest.fixture
def login_as(driver):
    """login_as("admin") -> logs in through the real login page and returns the dashboard."""
    from pages.login_page import LoginPage

    def _login(role):
        user = USERS[role]
        return LoginPage(driver, UI_URL).open().login(user["email"], user["password"])

    return _login


class Api:
    """Small API client used to set up test data quickly (the UI is what's being tested)."""

    def __init__(self, base=API_URL):
        self.base = base

    def token(self, role):
        u = USERS[role]
        r = requests.post(f"{self.base}/auth/login", json={"email": u["email"], "password": u["password"]})
        r.raise_for_status()
        return r.json()["token"]

    def call(self, method, path, role=None, **kwargs):
        headers = {"Authorization": f"Bearer {self.token(role)}"} if role else {}
        return requests.request(method, f"{self.base}{path}", headers=headers, **kwargs)

    def stock(self, name, base):
        assets = self.call("GET", "/assets", "admin").json()
        match = [a for a in assets if a["name"] == name and a["base"] == base]
        return match[0]["quantity"] if match else None

    def new_asset(self, base="Alpha Base", quantity=100, asset_type="equipment"):
        """Creates a uniquely named asset so tests never interfere with each other."""
        name = f"Test Crate {uuid.uuid4().hex[:6]}"
        r = self.call("POST", "/purchases", "admin", json={
            "asset_name": name, "asset_type": asset_type, "base": base, "quantity": quantity})
        assert r.status_code == 201, r.text
        return name


@pytest.fixture
def api():
    return Api()


@pytest.fixture
def unique_name():
    return f"Test Crate {uuid.uuid4().hex[:6]}"


sys.path.insert(0, str(Path(__file__).resolve().parent))
