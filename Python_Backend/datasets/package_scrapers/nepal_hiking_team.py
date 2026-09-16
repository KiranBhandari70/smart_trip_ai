import os
import sys

PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
sys.path.insert(0, PROJECT_ROOT)

from playwright.sync_api import sync_playwright
from models.travel_package import travel_packages
from datetime import datetime, UTC

BASE_URL = "https://www.nepalhikingteam.com"


class NepalHikingTeamScraper:

    def __init__(self):
        self.urls = []

    def collect_package_urls(self):

        links = self.page.locator("a[href*='/package/']")

        urls = set()

        for i in range(links.count()):

            href = links.nth(i).get_attribute("href")

            if not href:
                continue

            if href.startswith("/"):
                href = BASE_URL + href

            urls.add(href)

        self.urls = sorted(urls)

        print(f"\nCollected {len(self.urls)} packages")

    def scrape_package(self, url):

        self.page.goto(url, wait_until="networkidle")

        def get_text(selector):
            try:
                return self.page.locator(selector).first.inner_text(timeout=3000).strip()
            except:
                return None

        # ---------------- BASIC INFO ----------------

        title = get_text("h1")

        price = get_text(".package-price span.normal")

        duration = get_text(
            ".package-quick-info .item:has(span.info-title:text-is('Duration')) .info"
        )

        difficulty = get_text(
            ".package-quick-info .item:has(span.info-title:text-is('Trip Difficulty')) .info"
        )

        # ---------------- OVERVIEW ----------------

        overview = ""

        try:
            headings = self.page.locator("h2")

            for i in range(headings.count()):

                heading = headings.nth(i).inner_text().strip()

                if "Overview" in heading:

                    overview = headings.nth(i).locator(
                        "xpath=following-sibling::*[1]"
                    ).inner_text().strip()

                    break

        except:
            pass

        # ---------------- HIGHLIGHTS ----------------

        highlights = []

        try:
            h2s = self.page.locator("h2")

            for i in range(h2s.count()):

                heading = h2s.nth(i).inner_text().strip()

                if "Key Highlights" in heading:

                    ul = h2s.nth(i).locator("xpath=following-sibling::ul[1]")

                    items = ul.locator("li")

                    for j in range(items.count()):
                        highlights.append(
                            items.nth(j).inner_text().strip()
                        )

                    break

        except:
            pass

        # ---------------- ITINERARY ----------------
        itinerary = []

        cards = self.page.locator(".accordion.itinerary-accordion .card")

        for i in range(cards.count()):

            card = cards.nth(i)

            # Expand the accordion
            try:
                header = card.locator(".item-header")

                # Only click if the accordion is closed
                if header.get_attribute("aria-expanded") == "false":
                    header.click()
                    self.page.wait_for_timeout(500)
            except:
                pass

            day = card.locator("h3").inner_text().strip()

            paragraphs = card.locator(".itinerary-content p")

            description = []

            for j in range(paragraphs.count()):
                description.append(
                    paragraphs.nth(j).inner_text().strip()
                )

            accommodation = ""
            meals = ""

            meta = card.locator(".itinerary-meta li")

            for j in range(meta.count()):

                title = meta.nth(j).locator(".meta-title").inner_text().strip()
                value = meta.nth(j).locator(".meta-content").inner_text().strip()

                if "Accommodation" in title:
                    accommodation = value

                elif "Meals" in title:
                    meals = value

            itinerary.append({
                "day": day,
                "description": "\n".join(description),
                "accommodation": accommodation,
                "meals": meals
            })

        # ---------------- SAVE ----------------

        data = {
            "title": title,
            "url": url,
            "operator": "Nepal Hiking Team",

            "destination": None,
            "region": None,
            "category": None,

            "duration": duration,
            "difficulty": difficulty,

            "price": price,
            "currency": "USD",

            "overview": overview,

            "highlights": highlights,
            "itinerary": itinerary,

            "cost_includes": [],
            "cost_excludes": [],
            "faqs": [],
            "images": [],

            "last_updated": datetime.now(UTC)
        }

        travel_packages.update_one(
            {"url": url},
            {"$set": data},
            upsert=True
        )

        print(f"✅ Saved: {title}")

    def start(self):

        with sync_playwright() as p:

            browser = p.chromium.launch(headless=True)

            self.page = browser.new_page()

            print("Opening website...")

            self.page.goto(BASE_URL, wait_until="networkidle")

            self.collect_package_urls()

            total = len(self.urls)

            failed = []

            for index, url in enumerate(self.urls, start=1):

                print(f"[{index}/{total}] {url}")

                try:
                    self.scrape_package(url)
                except Exception as e:
                    print(f"❌ Failed: {url}")
                    print(e)
                    failed.append(url)

            browser.close()

            print("\n====================")
            print("FAILED PACKAGES")
            print("====================")

            for url in failed:
                print(url)

            print(f"\nFailed: {len(failed)}")

        print("\n🎉 All packages scraped successfully!")


if __name__ == "__main__":

    scraper = NepalHikingTeamScraper()
    scraper.start()