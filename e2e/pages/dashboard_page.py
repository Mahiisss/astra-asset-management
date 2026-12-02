from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import Select

from pages.base_page import BasePage, xpath_str


def to_int(text):
    return int(text.replace(",", "").split()[0].lstrip("+"))


class DashboardPage(BasePage):
    HEADER = (By.XPATH, "//h2[normalize-space()='Dashboard']")
    WELCOME = (By.CSS_SELECTOR, ".page-header p")
    ROWS = (By.CSS_SELECTOR, ".data-table tbody tr.clickable-row")
    SEARCH = (By.CSS_SELECTOR, "input.search-input")
    BASE_FILTER = (By.XPATH, "//div[@class='filters']/select[option[normalize-space()='All Bases']]")
    TYPE_FILTER = (By.XPATH, "//div[@class='filters']/select[option[@value='vehicle']]")

    def open(self):
        self.driver.get(self.base_url + "/")
        return self.wait_until_loaded()

    def wait_until_loaded(self):
        self.find(*self.HEADER)
        self.wait.until(lambda d: d.find_elements(By.CSS_SELECTOR, ".data-table tbody tr"))
        self.wait.until(lambda d: len(d.find_elements(By.CSS_SELECTOR, ".stat-card")) == 4)
        return self

    def welcome_text(self):
        return self.find(*self.WELCOME).text

    # ── inventory table ──
    def rows(self):
        result = []
        for tr in self.find_all(*self.ROWS):
            # textContent = the real text, ignoring CSS like text-transform: uppercase
            cells = [td.get_attribute("textContent").strip() for td in tr.find_elements(By.TAG_NAME, "td")]
            result.append({"name": cells[0], "type": cells[1], "base": cells[2],
                           "quantity": to_int(cells[3]), "unit": cells[4]})
        return result

    def bases_shown(self):
        return {r["base"] for r in self.rows()}

    def quantity_of(self, name, base):
        for r in self.rows():
            if r["name"] == name and r["base"] == base:
                return r["quantity"]
        return None

    def search(self, text):
        box = self.find(*self.SEARCH)
        box.clear()
        box.send_keys(text)
        return self

    def has_base_filter(self):
        return self.exists(*self.BASE_FILTER)

    def filter_type(self, value):
        Select(self.find(*self.TYPE_FILTER)).select_by_value(value)
        self.wait.until(lambda d: all(r["type"] == value for r in self.rows()) or not self.rows())
        return self

    def status_of(self, name, base):
        for tr in self.find_all(*self.ROWS):
            cells = [td.get_attribute("textContent").strip() for td in tr.find_elements(By.TAG_NAME, "td")]
            if cells[0] == name and cells[2] == base:
                return cells[5]
        return None

    def low_stock_alert(self):
        alerts = self.find_all(By.CSS_SELECTOR, ".low-stock-alert")
        return alerts[0].text if alerts else ""

    def chart_values(self):
        """{ 'vehicle': {'Alpha Base': 12, ...}, ... } from the Stock by Base chart."""
        result = {}
        for group in self.find_all(By.CSS_SELECTOR, ".chart-group"):
            values = {}
            for row in group.find_elements(By.CSS_SELECTOR, ".chart-row"):
                label = row.find_element(By.CSS_SELECTOR, ".chart-label").get_attribute("textContent")
                value = row.find_element(By.CSS_SELECTOR, ".chart-value").get_attribute("textContent")
                values[label] = to_int(value)
            result[group.get_attribute("data-type")] = values
        return result

    # ── stat cards ──
    def stat(self, label):
        card = self.find(By.XPATH, f"//div[@class='stat-card'][p[@class='stat-label' and text()={xpath_str(label)}]]")
        return to_int(card.find_element(By.CSS_SELECTOR, ".stat-value").text)

    # ── net movement modal ──
    def open_movement(self, name, base):
        row = self.find(By.XPATH, f"//tr[@class='clickable-row'][td[1][text()={xpath_str(name)}] and td[3][text()={xpath_str(base)}]]")
        row.click()
        self.find(By.CSS_SELECTOR, ".modal-card")
        self.wait.until(lambda d: d.find_elements(By.CSS_SELECTOR, ".net-row"))
        values = {}
        for r in self.find_all(By.CSS_SELECTOR, ".modal-card .modal-row"):
            key = r.find_element(By.CSS_SELECTOR, ".modal-key").text
            values[key] = r.find_element(By.CSS_SELECTOR, ".modal-val").text
        return values

    def close_movement(self):
        self.click(By.CSS_SELECTOR, ".modal-close")
        self.wait.until(lambda d: not d.find_elements(By.CSS_SELECTOR, ".modal-card"))
