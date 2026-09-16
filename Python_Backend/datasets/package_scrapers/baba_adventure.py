import os
import re
import sys

PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
sys.path.insert(0, PROJECT_ROOT)

from playwright.sync_api import sync_playwright
from models.travel_package import travel_packages
from datetime import datetime, UTC

BASE_URL = "https://babaadventure.com"
LISTING_URL = "https://babaadventure.com/tour-packages?page=2"


class BabaAdventureScraper:

    def __init__(self):
        self.urls = []

    def get_text(self, selector):

        try:
            return self.page.locator(selector).first.inner_text(timeout=3000).strip()
        except:
            return None

    def collect_package_urls(self):

        self.page.goto(LISTING_URL, wait_until="networkidle")

        print("Collecting package URLs...")

        links = self.page.locator(".mt-tour h5 a")

        urls = set()

        for i in range(links.count()):

            href = links.nth(i).get_attribute("href")

            if not href:
                continue

            if href.startswith("/"):
                href = BASE_URL + href

            urls.add(href)

        self.urls = sorted(urls)

        print(f"Collected {len(self.urls)} packages")

    def scrape_package(self, url):

        self.page.goto(url, wait_until="networkidle")

        print(url)

        title = self.get_text("h1")

        trip_facts = {}

        rows = self.page.locator(".mt-content.border-content table tr")

        for i in range(rows.count()):

            try:
                key = rows.nth(i).locator("th").inner_text().replace(":", "").strip()
                value = rows.nth(i).locator("td").inner_text().replace(":", "").strip()

                trip_facts[key] = value

            except:
                pass

        duration = trip_facts.get("Duration")
        difficulty = trip_facts.get("Trip Grading")
        season = trip_facts.get("Season")
        start_from = trip_facts.get("Start From")
        end_at = trip_facts.get("End At")

        price = None
        currency = "NPR"

        body = self.page.inner_text("body")

        m = re.search(r"Rs\.?\s*([\d,]+)", body)

        if m:
            price = int(m.group(1).replace(",", ""))
                    # -----------------------------
        # OVERVIEW
        # -----------------------------

        overview = ""

        sections = self.page.locator(".mt-content.border-content")

        for i in range(sections.count()):

            try:

                section = sections.nth(i)

                heading = section.locator("h4").inner_text().strip()

                if heading.startswith("About"):

                    paragraphs = section.locator("p")

                    texts = []

                    for j in range(paragraphs.count()):

                        txt = paragraphs.nth(j).inner_text().strip()

                        if txt:
                            texts.append(txt)

                    overview = "\n\n".join(texts)

                    break

            except:
                pass

        # -----------------------------
        # HIGHLIGHTS
        # -----------------------------

        highlights = []

        for i in range(sections.count()):

            try:

                section = sections.nth(i)

                heading = section.locator("h4").inner_text().strip()

                if "Highlight" in heading:

                    items = section.locator("li")

                    for j in range(items.count()):

                        highlights.append(
                            items.nth(j).inner_text().strip()
                        )

                    break

            except:
                pass

        # -----------------------------
        # ITINERARY
        # -----------------------------

        itinerary = []

        try:

            itinerary_section = self.page.locator(".mt-content.border-content.itinerary")

            paragraphs = itinerary_section.locator("p")

            for i in range(paragraphs.count()):

                text = paragraphs.nth(i).inner_text().strip()

                if not text.startswith("Day"):
                    continue

                parts = text.split(":", 1)

                if len(parts) == 2:

                    itinerary.append({

                        "day": parts[0].strip(),

                        "description": parts[1].strip()

                    })

        except:
            pass

        # -----------------------------
        # COST INCLUDES
        # -----------------------------

        cost_includes = []

        try:

            h5s = itinerary_section.locator("h5")

            for i in range(h5s.count()):

                heading = h5s.nth(i).inner_text().strip()

                if "Included" in heading:

                    ul = h5s.nth(i).locator("xpath=following-sibling::ul[1]")

                    items = ul.locator("li")

                    for j in range(items.count()):

                        cost_includes.append(

                            items.nth(j).inner_text().strip()

                        )

        except:
            pass

        # -----------------------------
        # COST EXCLUDES
        # -----------------------------

        cost_excludes = []

        try:

            h5s = itinerary_section.locator("h5")

            for i in range(h5s.count()):

                heading = h5s.nth(i).inner_text().strip()

                if "not Included" in heading or "Not Included" in heading:

                    ul = h5s.nth(i).locator("xpath=following-sibling::ul[1]")

                    items = ul.locator("li")

                    for j in range(items.count()):

                        cost_excludes.append(

                            items.nth(j).inner_text().strip()

                        )

        except:
            pass

        # -----------------------------
        # IMAGES
        # -----------------------------

        images = []

        imgs = self.page.locator(".site-photos img")

        for i in range(imgs.count()):

            try:

                src = imgs.nth(i).get_attribute("src")

                if src:
                    images.append(src)

            except:
                pass

                    # -----------------------------
        # SAVE TO MONGODB
        # -----------------------------

        data = {

            "title": title,
            "url": url,
            "operator": "Baba Adventure",

            "destination": end_at,
            "region": None,
            "category": "Tour",

            "duration": duration,
            "difficulty": difficulty,

            "price": price,
            "currency": currency,

            "start_from": start_from,
            "end_at": end_at,
            "season": season,

            "overview": overview,

            "highlights": highlights,

            "itinerary": itinerary,

            "cost_includes": cost_includes,

            "cost_excludes": cost_excludes,

            "faqs": [],

            "images": images,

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

            self.collect_package_urls()

            total = len(self.urls)

            failed = []

            for index, url in enumerate(self.urls, start=1):

                print(f"[{index}/{total}] {url}")

                try:
                    self.scrape_package(url)

                except Exception as e:
                    print(e)
                    failed.append(url)

            browser.close()

if __name__ == "__main__":
    scraper = BabaAdventureScraper()
    scraper.start()