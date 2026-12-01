from selenium.webdriver.common.by import By

from pages.base_page import BasePage


class LoginPage(BasePage):
    EMAIL = (By.CSS_SELECTOR, "input[type='email']")
    PASSWORD = (By.CSS_SELECTOR, "input[type='password']")
    SUBMIT = (By.XPATH, "//button[normalize-space()='Login']")
    ERROR = (By.CSS_SELECTOR, ".error-banner")

    def open(self):
        self.driver.get(f"{self.base_url}/login")
        self.wait_until_loaded()
        return self

    def wait_until_loaded(self):
        self.find(*self.EMAIL)
        return self

    def fill(self, email, password):
        email_box, password_box = self.find(*self.EMAIL), self.find(*self.PASSWORD)
        email_box.clear()
        email_box.send_keys(email)
        password_box.clear()
        password_box.send_keys(password)
        return self

    def submit(self):
        self.click(*self.SUBMIT)
        return self

    def login(self, email, password):
        """Log in and return the dashboard."""
        from pages.dashboard_page import DashboardPage
        self.fill(email, password).submit()
        return DashboardPage(self.driver, self.base_url).wait_until_loaded()

    def error(self):
        return self.find(*self.ERROR).text
