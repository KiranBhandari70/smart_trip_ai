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

BASE_URL = "https://www.nepaltoursdestination.com"
LISTING_URL = BASE_URL + "/trip/kathmandu-valley-tour/"

class NepalToursDestinationScraper:

    def __init__(self):
        self.urls = []

    def get_text(self, selector):

        try:
            return self.page.locator(selector).first.inner_text().strip()
        except:
            return None


    def extract_price(self):

        try:

            text = self.page.locator(
                ".search-price h3"
            ).inner_text().strip()

            m = re.search(r"(\d+)", text.replace(",", ""))

            if m:
                return int(m.group(1))

        except:
            pass

        return None

    def collect_package_urls(self):

        print("Opening Tours Page...")

        self.page.goto(
            LISTING_URL,
            wait_until="networkidle"
        )

        self.page.wait_for_timeout(3000)

        urls = set()

        links = self.page.locator("a[href*='/trip/']")

        print(f"Found {links.count()} trip links.")

        for i in range(links.count()):

            try:

                href = links.nth(i).get_attribute("href")

                if not href:
                    continue

                if href.startswith("/"):
                    href = BASE_URL + href

                if "/trip/" in href:
                    urls.add(href)

            except:
                pass

        self.urls = sorted(urls)

        print(f"Collected {len(self.urls)} package URLs.")
        

    def extract_trip_info(self):

        info = {}

        rows = self.page.locator(".border.bg-light .row")

        for i in range(rows.count()):

            try:

                label = rows.nth(i).locator("h5").inner_text().strip().lower()

                value = rows.nth(i).locator("h6").inner_text().strip()

                info[label] = value

            except:
                pass

        return {

            "trip_code": info.get("trip code"),

            "duration": info.get("trip duration"),

            "group_size": info.get("group size"),

            "accommodation": info.get("accomodation"),

            "max_altitude": info.get("max altitude"),

            "season": info.get("best season"),

            "difficulty": info.get("trip difficulty"),

            "transportation": info.get("transportation"),

            "start_from": info.get("starts in"),

            "end_at": info.get("ends in")

        }


    def extract_images(self):

        images = []

        imgs = self.page.locator(".grid-item img")

        for i in range(imgs.count()):

            try:

                src = imgs.nth(i).get_attribute("src")

                if src:
                    images.append(src)

            except:
                pass

        return list(dict.fromkeys(images))

    def extract_overview(self):
        try:
            content = self.page.locator("#Oveview2")
            return content.inner_text().strip()
        except:
            return ""
    
    def extract_itinerary(self):

        itinerary = []

        try:

            content = self.page.locator("#Itinerary2")

            paragraphs = content.locator("p")

            for i in range(paragraphs.count()):

                text = paragraphs.nth(i).inner_text().strip()

                if not text:
                    continue

                lines = text.split("\n")

                if len(lines) >= 2:

                    day = lines[0].strip()

                    description = "\n".join(lines[1:]).strip()

                else:

                    parts = text.split(":", 1)

                    if len(parts) == 2:

                        day = parts[0].strip()

                        description = parts[1].strip()

                    else:

                        day = f"Day {i+1}"

                        description = text

                itinerary.append({

                    "day": day,

                    "description": description

                })

        except Exception as e:

            print("Itinerary Error:", e)

        return itinerary

    def extract_costs(self):

        includes = []
        excludes = []

        try:

            whats = self.page.locator("#whats")

            h4s = whats.locator("h4")

            for i in range(h4s.count()):

                heading = h4s.nth(i).inner_text().strip().lower()

                paragraph = h4s.nth(i).locator(
                    "xpath=following-sibling::div[1]"
                )

                text = paragraph.inner_text().strip()

                items = []

                for line in text.split("\n"):

                    line = (
                        line.replace("•", "")
                            .replace("·", "")
                            .strip()
                    )

                    if line:
                        items.append(line)

                if "include" in heading:
                    includes = items

                elif "exclude" in heading:
                    excludes = items

        except Exception as e:

            print("Cost Error:", e)

        return includes, excludes
    
    def extract_faqs(self):

        faqs = []

        try:

            accordion = self.page.locator(".accordion")

            questions = accordion.locator(".card")

            for i in range(questions.count()):

                try:

                    q = questions.nth(i).locator(
                        ".card-header"
                    ).inner_text().strip()

                    a = questions.nth(i).locator(
                        ".card-body"
                    ).inner_text().strip()

                    faqs.append({

                        "question": q,

                        "answer": a

                    })

                except:
                    pass

        except:
            pass

        return faqs
    
    def scrape_package(self, url):

        self.page.goto(
            url,
            print(self.page.title()),
            print(self.page.url),
            wait_until="networkidle"
        )

        print(url)

        title = self.get_text("h1")

        info = self.extract_trip_info()

        overview = self.extract_overview()

        itinerary = self.extract_itinerary()

        cost_includes, cost_excludes = self.extract_costs()

        faqs = self.extract_faqs()

        images = self.extract_images()

        price = self.extract_price()

        data = {

            "title": title,

            "url": url,

            "operator": "Nepal Tours Destination",

            "destination": info.get("end_at") or title,

            "region": None,

            "category": "Tour",

            "duration": info.get("duration"),

            "difficulty": info.get("difficulty"),

            "price": price,

            "currency": "USD",

            "start_from": info.get("start_from"),

            "end_at": info.get("end_at"),

            "season": info.get("season"),

            "group_size": info.get("group_size"),

            "accommodation": info.get("accommodation"),

            "max_altitude": info.get("max_altitude"),

            "transportation": info.get("transportation"),

            "trip_code": info.get("trip_code"),

            "overview": overview,

            "highlights": [],

            "itinerary": itinerary,

            "cost_includes": cost_includes,

            "cost_excludes": cost_excludes,

            "faqs": faqs,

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

            print("Opening Tours Page...")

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
    scraper = NepalToursDestinationScraper()
    scraper.start()
