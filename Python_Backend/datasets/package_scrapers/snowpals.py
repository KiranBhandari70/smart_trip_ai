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

BASE_URL = "https://snowpaltreks.com"
LISTING_URL = BASE_URL + "/trip-category/trekking-in-nepal/"

class SnowpalTreksScraper:

    def __init__(self):
        self.urls = []

    def get_text(self, selector):

        try:
            return self.page.locator(selector).first.inner_text().strip()
        except:
            return None

    def collect_package_urls(self):

        print("Opening category page...")

        self.page.goto(
            LISTING_URL,
            wait_until="networkidle"
        )

        self.page.wait_for_timeout(2000)

        # Collect category URLs
        category_links = set()

        categories = self.page.locator("a[href*='/trip-category/']")

        for i in range(categories.count()):

            href = categories.nth(i).get_attribute("href")

            if href:
                category_links.add(href)

        print(f"Found {len(category_links)} categories")

        package_urls = set()

        # Visit each category
        for category in sorted(category_links):

            print(f"\nOpening {category}")

            self.page.goto(
                category,
                wait_until="networkidle"
            )

            self.page.wait_for_timeout(1500)

            cards = self.page.locator(".package-body")

            print(f"Packages: {cards.count()}")

            for i in range(cards.count()):

                try:

                    href = cards.nth(i).locator(
                        ".package-text a"
                    ).get_attribute("href")

                    if href:
                        package_urls.add(href)

                except:
                    pass

        self.urls = sorted(package_urls)

        print("\nCollected", len(self.urls), "package URLs.")

    def extract_trip_info(self):

        trip = {}

        try:

            items = self.page.locator(".trip-fact li")

            for i in range(items.count()):

                try:

                    key = items.nth(i).locator("strong").inner_text().strip()

                    key = key.replace(":", "").strip()

                    value = items.nth(i).locator("span").inner_text().strip()

                    trip[key] = value

                except:
                    pass

        except:
            pass

        return {

            "trip_code": trip.get("Trip Code"),

            "duration": trip.get("Trip Duration"),

            "destination": trip.get("Destination"),

            "difficulty": trip.get("Trip Grade"),

            "max_altitude": trip.get("Max Altitude"),

            "group_size": trip.get("Group Size"),

            "accommodation": trip.get("Accommodation"),

            "transportation": trip.get("Transportation")

        }


    def extract_price(self):

        price = None

        try:

            body = self.page.inner_text("body")

            m = re.search(
                r"(USD|US\$|Rs\.?)\s*([\d,]+)",
                body
            )

            if m:

                price = int(
                    m.group(2).replace(",", "")
                )

        except:
            pass

        return price

    def extract_images(self):

        images = []

        try:

            imgs = self.page.locator(
                ".detail-left-box img"
            )

            for i in range(imgs.count()):

                src = imgs.nth(i).get_attribute("src")

                if not src:
                    continue

                if src.startswith("//"):
                    src = "https:" + src

                elif src.startswith("/"):
                    src = BASE_URL + src

                images.append(src)

        except:
            pass

        return list(dict.fromkeys(images))
    
    def extract_overview(self):

        try:

            paragraphs = self.page.locator(
                "#overivew-content p"
            )

            texts = []

            for i in range(paragraphs.count()):

                txt = paragraphs.nth(i).inner_text().strip()

                if txt:
                    texts.append(txt)

            return "\n\n".join(texts)

        except:
            return ""

    def extract_itinerary(self):

        itinerary = []

        try:

            cards = self.page.locator(
                "#accordion1 .card"
            )

            buttons = self.page.locator("#accordion1 button")

            for i in range(buttons.count()):
                try:
                    buttons.nth(i).click(force=True)
                    self.page.wait_for_timeout(300)
                except:
                    pass

            for i in range(cards.count()):

                try:

                    day = cards.nth(i).locator(
                        ".accordion-header"
                    ).inner_text().strip()

                    if ":" in day:
                        day = day.split(":", 1)[1].strip()

                    body = card.locator(".card-body")

                    body.wait_for(
                        state="visible",
                        timeout=3000
                    )

                    description = body.inner_text().strip()

                    print(day)
                    print(description[:100])
                    print("-" * 40)

                    itinerary.append({

                        "day": day,

                        "description": description

                    })

                except:
                    pass

        except Exception as e:

            print("Itinerary Error:", e)

        return itinerary

    def extract_highlights(self):

        highlights = []

        try:

            items = self.page.locator(
                ".trip-highlights li"
            )

            for i in range(items.count()):

                txt = items.nth(i).inner_text().strip()

                if txt:
                    highlights.append(txt)

        except:
            pass

        return highlights

    def extract_cost_includes(self):

        includes = []

        try:

            items = self.page.locator(
                ".cost-includes li"
            )

            for i in range(items.count()):

                txt = items.nth(i).inner_text().strip()

                if txt:
                    includes.append(txt)

        except:
            pass

        return includes

    def extract_cost_excludes(self):

        excludes = []

        try:

            items = self.page.locator(
                ".cost-excludes li"
            )

            for i in range(items.count()):

                txt = items.nth(i).inner_text().strip()

                if txt:
                    excludes.append(txt)

        except:
            pass

        return excludes

    def extract_faqs(self):

        faqs = []

        try:

            cards = self.page.locator(
                ".faq .card, .accordion .card"
            )

            for i in range(cards.count()):

                try:

                    question = cards.nth(i).locator(
                        ".accordion-header"
                    ).inner_text().strip()

                    answer = cards.nth(i).locator(
                        ".card-body"
                    ).inner_text().strip()

                    faqs.append({

                        "question": question,

                        "answer": answer

                    })

                except:
                    pass

        except:
            pass

        return faqs

    def scrape_package(self, url):

        self.page.goto(
            url,
            wait_until="networkidle"
        )

        self.page.wait_for_timeout(1000)

        print(url)

        title = self.get_text("h1")

        overview = self.extract_overview()

        itinerary = self.extract_itinerary()

        highlights = self.extract_highlights()

        cost_includes = self.extract_cost_includes()

        cost_excludes = self.extract_cost_excludes()

        faqs = self.extract_faqs()

        images = self.extract_images()

        price = self.extract_price()

        info = self.extract_trip_info()

        data = {

            "title": title,

            "url": url,

            "operator": "Snowpal Treks",

            "destination": info["destination"],

            "duration": info["duration"],

            "difficulty": info["difficulty"],

            "price": price,

            "currency": "USD",

            "start_from": "Kathmandu",

            "end_at": info["destination"],

            "overview": overview,

            "itinerary": itinerary,

            "images": images,

            "trip_code": info["trip_code"],

            "max_altitude": info["max_altitude"],

            "group_size": info["group_size"],

            "accommodation": info["accommodation"],

            "transportation": info["transportation"],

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
    scraper = SnowpalTreksScraper()
    scraper.start()