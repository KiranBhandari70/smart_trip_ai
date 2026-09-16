from playwright.sync_api import sync_playwright

class BaseScraper:
    def get_page(self, url):
        with sync_playwright() as p:
            browser = p.chromium.launch(headless=True)
            page = browser.new_page()
            page.goto(url, wait_until="networkidle")
            page.wait_for_timeout(2000)
            text = page.locator("body").inner_text()
            browser.close()
            return text