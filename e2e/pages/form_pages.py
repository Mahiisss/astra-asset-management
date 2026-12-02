"""
Purchases, Transfers, Assignments and Expenditures all share the same layout:
a "+ New ..." button that opens a form, an error banner, and a table of records.
"""
from selenium.common.exceptions import TimeoutException
from selenium.webdriver.common.by import By
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.support.ui import Select, WebDriverWait

from pages.base_page import BasePage, xpath_str


class RecordsPage(BasePage):
    PATH = ""
    TITLE = ""
    NEW_BUTTON = ""
    SUBMIT_BUTTON = ""

    def open(self):
        self.driver.get(self.base_url + self.PATH)
        return self.wait_until_loaded()

    def wait_until_loaded(self):
        self.find(By.XPATH, f"//h2[normalize-space()={xpath_str(self.TITLE)}]")
        self.wait.until(lambda d: d.find_elements(By.CSS_SELECTOR, ".data-table tbody tr"))
        return self

    # ── form ──
    def can_create(self):
        return self.exists(By.XPATH, f"//button[normalize-space()={xpath_str(self.NEW_BUTTON)}]")

    def open_form(self):
        button = (By.XPATH, f"//button[normalize-space()={xpath_str(self.NEW_BUTTON)}]")
        for _ in range(3):  # retry if a browser popup swallowed the click
            self.click(*button)
            try:
                WebDriverWait(self.driver, 3).until(
                    EC.visibility_of_element_located((By.CSS_SELECTOR, ".form-card")))
                return self
            except TimeoutException:
                continue
        self.find(By.CSS_SELECTOR, ".form-card")  # final wait, fails with a clear timeout
        return self

    def field(self, label):
        return self.find(By.XPATH, f"//form//label[normalize-space()={xpath_str(label)}]/following-sibling::*[1]")

    def type_into(self, label, value):
        box = self.field(label)
        if box.tag_name == "select":
            # Dropdowns (like Base): wait for the option to load, then pick it
            self.wait.until(lambda d: any(o.text == str(value) for o in Select(box).options))
            Select(box).select_by_visible_text(str(value))
            return self
        box.clear()
        box.send_keys(str(value))
        return self

    def options(self, label):
        box = self.field(label)
        self.wait.until(lambda d: len(Select(box).options) > 1)
        return [o.text for o in Select(box).options]

    def choose(self, label, value):
        Select(self.field(label)).select_by_value(value)
        return self

    def submit(self):
        self.click(By.XPATH, f"//form//button[normalize-space()={xpath_str(self.SUBMIT_BUTTON)}]")
        return self

    def form_is_open(self):
        return self.exists(By.CSS_SELECTOR, ".form-card")

    def wait_form_closed(self):
        self.wait.until(lambda d: not d.find_elements(By.CSS_SELECTOR, ".form-card"))
        return self

    def error(self):
        return self.find(By.CSS_SELECTOR, ".form-card .error-banner").text

    def browser_blocked_submit(self, label):
        """True if the browser's own form validation stopped the submit for this field."""
        return self.driver.execute_script("return !arguments[0].checkValidity();", self.field(label))

    # ── date filter, export and messages ──
    def set_dates(self, from_date="", to_date=""):
        """Set the date filter. Uses JavaScript because typing into date inputs depends on the PC's locale."""
        for label, value in (("From date", from_date), ("To date", to_date)):
            box = self.find(By.CSS_SELECTOR, f"input[aria-label='{label}']")
            self.driver.execute_script(
                "const set = Object.getOwnPropertyDescriptor(HTMLInputElement.prototype, 'value').set;"
                "set.call(arguments[0], arguments[1]);"
                "arguments[0].dispatchEvent(new Event('input', { bubbles: true }));",
                box, value)
        return self

    def clear_dates(self):
        self.click(By.XPATH, "//button[normalize-space()='Clear dates']")
        return self

    def wait_for_empty_table(self):
        self.wait.until(lambda d: d.find_elements(By.CSS_SELECTOR, ".data-table tbody td.empty"))
        return self

    def export_csv(self):
        """Returns the CSV text behind the Export CSV link."""
        from urllib.parse import unquote
        href = self.find(By.CSS_SELECTOR, "a.export-btn").get_attribute("href")
        assert href.startswith("data:text/csv"), href[:40]
        return unquote(href.split(",", 1)[1]).lstrip("\ufeff")

    def toast(self):
        return self.find(By.CSS_SELECTOR, ".toast").text

    # ── table ──
    def headers(self):
        return [th.get_attribute("textContent").strip() for th in self.find_all(By.CSS_SELECTOR, ".data-table thead th")]

    def rows(self):
        heads = self.headers()
        result = []
        for tr in self.find_all(By.CSS_SELECTOR, ".data-table tbody tr"):
            cells = tr.find_elements(By.TAG_NAME, "td")
            if len(cells) == len(heads):
                result.append({h: c.get_attribute("textContent").strip() for h, c in zip(heads, cells)})
        return result

    def rows_for(self, asset_name):
        return [r for r in self.rows() if r.get("Asset") == asset_name]

    def wait_for_row(self, asset_name):
        self.wait.until(lambda d: self.rows_for(asset_name))
        return self.rows_for(asset_name)


class PurchasesPage(RecordsPage):
    PATH, TITLE = "/purchases", "Purchases"
    NEW_BUTTON, SUBMIT_BUTTON = "+ New Purchase", "Submit Purchase"

    def record(self, name, asset_type, quantity, base=None, unit="units"):
        self.open_form().type_into("Asset Name", name).choose("Type", asset_type)
        if base is not None:
            self.type_into("Base", base)
        return self.type_into("Quantity", quantity).choose("Unit", unit).submit()


class TransfersPage(RecordsPage):
    PATH, TITLE = "/transfers", "Transfers"
    NEW_BUTTON, SUBMIT_BUTTON = "+ New Transfer", "Execute Transfer"

    def transfer(self, name, to_base, quantity, from_base=None):
        self.open_form().type_into("Asset Name", name)
        if from_base is not None:
            self.type_into("From Base", from_base)
        return self.type_into("To Base", to_base).type_into("Quantity", quantity).submit()


class AssignmentsPage(RecordsPage):
    PATH, TITLE = "/assignments", "Assignments"
    NEW_BUTTON, SUBMIT_BUTTON = "+ New Assignment", "Assign"

    def assign(self, name, person, quantity, base=None):
        self.open_form().type_into("Asset Name", name)
        if base is not None:
            self.type_into("Base", base)
        return self.type_into("Assigned To", person).type_into("Quantity", quantity).submit()

    def return_button_count(self):
        return len(self.find_all(By.XPATH, "//button[normalize-space()='Return']"))

    def click_return(self, asset_name):
        self.click(By.XPATH, f"//tr[td[1][text()={xpath_str(asset_name)}]]//button[normalize-space()='Return']")
        self.wait.until(lambda d: self.rows_for(asset_name)[0]["Status"] == "Returned")
        return self


class ExpendituresPage(RecordsPage):
    PATH, TITLE = "/expenditures", "Expenditures"
    NEW_BUTTON, SUBMIT_BUTTON = "+ Log Expenditure", "Log Expenditure"

    def log(self, name, quantity, reason, base=None):
        self.open_form().type_into("Asset Name", name)
        if base is not None:
            self.type_into("Base", base)
        self.type_into("Quantity", quantity)
        if reason:
            self.choose("Reason", reason)
        return self.submit()


class ActivityPage(RecordsPage):
    PATH, TITLE = "/activity", "Activity Log"

    def filter_type(self, value):
        Select(self.find(By.CSS_SELECTOR, "select[aria-label='Activity type']")).select_by_value(value)
        self.wait.until(lambda d: all(r["Type"] == value for r in self.rows()) and
                        not d.find_elements(By.XPATH, "//td[normalize-space()='Loading...']"))
        return self
