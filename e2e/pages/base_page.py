from selenium.webdriver.common.by import By
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.support.ui import WebDriverWait

TIMEOUT = 10


class BasePage:
    """Shared helpers for every page: waiting, sidebar navigation and logout."""

    def __init__(self, driver, base_url):
        self.driver = driver
        self.base_url = base_url
        self.wait = WebDriverWait(driver, TIMEOUT)

    # ── finding things ──
    def find(self, by, value):
        return self.wait.until(EC.visibility_of_element_located((by, value)))

    def find_all(self, by, value):
        return self.driver.find_elements(by, value)

    def click(self, by, value):
        self.wait.until(EC.element_to_be_clickable((by, value))).click()

    def exists(self, by, value):
        return len(self.driver.find_elements(by, value)) > 0

    def wait_for_text(self, text):
        self.wait.until(EC.presence_of_element_located(
            (By.XPATH, f"//*[contains(normalize-space(.), {xpath_str(text)})]")))

    def wait_for_url(self, path):
        self.wait.until(lambda d: d.current_url.rstrip("/").endswith(path.rstrip("/")) or
                        (path == "/" and d.current_url.rstrip("/") == self.base_url))

    @property
    def path(self):
        return "/" + self.driver.current_url.replace(self.base_url, "").lstrip("/")

    # ── sidebar ──
    def go_to(self, link_text):
        self.click(By.XPATH, f"//nav//a[normalize-space()={xpath_str(link_text)}]")

    def sidebar_user(self):
        return {
            "name": self.find(By.CSS_SELECTOR, ".user-name").text,
            "role": self.find(By.CSS_SELECTOR, ".user-role").text,
        }

    def logout(self):
        from pages.login_page import LoginPage
        self.click(By.CSS_SELECTOR, ".logout-btn")
        page = LoginPage(self.driver, self.base_url)
        page.wait_until_loaded()
        return page


def xpath_str(text):
    """Quote a string safely for XPath."""
    if "'" not in text:
        return f"'{text}'"
    if '"' not in text:
        return f'"{text}"'
    parts = text.split("'")
    return "concat(" + ", \"'\", ".join(f"'{p}'" for p in parts) + ")"
