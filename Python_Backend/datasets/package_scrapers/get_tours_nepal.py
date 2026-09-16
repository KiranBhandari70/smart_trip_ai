import os
import re
import sys
from datetime import datetime, UTC
from urllib.parse import unquote

PROJECT_ROOT = os.path.abspath(
    os.path.join(os.path.dirname(__file__), "..")
)

sys.path.insert(0, PROJECT_ROOT)

from playwright.sync_api import sync_playwright
from models.travel_package import travel_packages


BASE_URL = "https://gettoursnepal.com"
LISTING_URL = BASE_URL + "/tours"


class GetToursNepalScraper:

    def __init__(self):
        self.urls = []

    def get_text(self, selector):

        try:
            return self.page.locator(selector).first.inner_text().strip()
        except:
            return None

    def collect_package_urls(self):

        print("Opening tours page...")

        self.page.goto(
            LISTING_URL,
            wait_until="networkidle"
        )

        self.page.wait_for_timeout(2000)

        links = self.page.locator("a[href^='/tours/']")

        urls = set()

        for i in range(links.count()):

            href = links.nth(i).get_attribute("href")

            if not href:
                continue

            if href.startswith("/"):
                href = BASE_URL + href

            urls.add(href)

        self.urls = sorted(urls)

        print(f"\nCollected {len(self.urls)} packages.\n")

    def extract_price(self):

        price = None

        try:

            price_text = self.get_text("p.text-brand-green")

            if price_text:

                m = re.search(r"([\d,]+)", price_text)

                if m:
                    price = int(
                        m.group(1).replace(",", "")
                    )

        except:
            pass

        return price

    def extract_images(self):

        images = []

        imgs = self.page.locator("img")

        for i in range(imgs.count()):

            try:

                src = imgs.nth(i).get_attribute("src")

                if not src:
                    continue

                if "cloudinary" not in src:
                    continue

                if src.startswith("/_next/image"):

                    m = re.search(r"url=([^&]+)", src)

                    if m:
                        src = unquote(m.group(1))

                images.append(src)

            except:
                pass

        return list(dict.fromkeys(images))

    def extract_trip_info(self):

        duration = None
        difficulty = None
        season = None
        destination = None
        rating = None

        spans = self.page.locator("div.flex.flex-wrap span")

        for i in range(spans.count()):

            try:

                text = spans.nth(i).inner_text().strip()

                if not text:
                    continue

                if "Day" in text:
                    duration = text

                elif "Rating" in text:
                    rating = text.replace("Rating", "").strip()

                elif text in [
                    "Easy",
                    "Moderate",
                    "Challenging",
                    "Hard",
                    "Strenuous"
                ]:
                    difficulty = text

                elif "-" in text and len(text) < 40:
                    season = text

                elif destination is None:
                    destination = text

            except:
                pass

        return {
            "duration": duration,
            "difficulty": difficulty,
            "season": season,
            "destination": destination,
            "rating": rating
        }

    def extract_overview(self):

        overview = ""

        try:

            content = self.page.locator(
                "div.leading-relaxed"
            ).first

            paragraphs = content.locator("p")

            texts = []

            for i in range(paragraphs.count()):

                text = paragraphs.nth(i).inner_text().strip()

                if not text:
                    continue

                if text.startswith("Day"):
                    break

                texts.append(text)

            overview = "\n\n".join(texts)

        except:
            pass

        return overview

    def extract_itinerary(self):

        itinerary = []

        try:

            content = self.page.locator(
                "div.leading-relaxed"
            ).first

            elements = content.locator(
                "h3, p"
            )

            current_day = None
            description = []

            for i in range(elements.count()):

                text = elements.nth(i).inner_text().strip()

                if not text:
                    continue

                if re.match(r"Day\s*\d+", text):

                    if current_day:

                        itinerary.append({

                            "day": current_day,

                            "description":
                                " ".join(description)

                        })

                    current_day = text
                    description = []

                else:

                    if current_day:
                        description.append(text)

            if current_day:

                itinerary.append({

                    "day": current_day,

                    "description":
                        " ".join(description)

                })

        except Exception as e:

            print("Itinerary Error:", e)

        return itinerary

    def scrape_package(self, url):

        self.page.goto(
            url,
            wait_until="networkidle"
        )

        print(url)

        title = self.get_text("h1")

        info = self.extract_trip_info()

        overview = self.extract_overview()

        itinerary = self.extract_itinerary()

        images = self.extract_images()

        price = self.extract_price()

        data = {

            "title": title,

            "url": url,

            "operator": "Get Tours Nepal",

            "destination":
                info["destination"],

            "region": None,

            "category": "Tour",

            "duration":
                info["duration"],

            "difficulty":
                info["difficulty"],

            "season":
                info["season"],

            "rating":
                info["rating"],

            "start_from": "Kathmandu",

            "end_at":
                info["destination"],

            "price": price,

            "currency": "NPR",

            "overview": overview,

            "highlights": [],

            "itinerary": itinerary,

            "cost_includes": [],

            "cost_excludes": [],

            "faqs": [],

            "images": images,

            "last_updated": datetime.now(UTC)

        }

        travel_packages.update_one(

            {
                "url": url
            },

            {
                "$set": data
            },

            upsert=True

        )

        print(f"✅ Saved: {title}")

    def start(self):

        with sync_playwright() as p:

            browser = p.chromium.launch(
                headless=True
            )

            self.page = browser.new_page(
                viewport={
                    "width": 1400,
                    "height": 900
                }
            )

            self.page.set_default_timeout(30000)

            self.collect_package_urls()

            total = len(self.urls)

            failed = []

            for index, url in enumerate(self.urls, start=1):

                print("\n" + "=" * 60)
                print(f"[{index}/{total}]")
                print(url)
                print("=" * 60)

                try:

                    self.scrape_package(url)

                except Exception as e:

                    print(f"❌ Failed: {e}")

                    failed.append(url)

            browser.close()

            print("\n")
            print("=" * 60)
            print("SCRAPING FINISHED")
            print("=" * 60)

            print(f"Total Packages : {total}")
            print(f"Success        : {total - len(failed)}")
            print(f"Failed         : {len(failed)}")

            if failed:

                print("\nFailed URLs:\n")

                for url in failed:
                    print(url)


if __name__ == "__main__":

    scraper = GetToursNepalScraper()

    scraper.start()