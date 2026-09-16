import os
import re
import sys

from datetime import datetime, UTC
from urllib.parse import unquote

PROJECT_ROOT = os.path.abspath(
    os.path.dirname(__file__)
)

sys.path.insert(0, PROJECT_ROOT)

from playwright.sync_api import sync_playwright
from models.travel_package import travel_packages


class MissingDataFixer:

    def __init__(self):

        self.browser = None
        self.page = None

    # -------------------------
    # Browser
    # -------------------------

    def start_browser(self):

        self.playwright = sync_playwright().start()

        self.browser = self.playwright.chromium.launch(
            headless=True
        )

        self.page = self.browser.new_page(
            viewport={
                "width": 1600,
                "height": 1000
            }
        )

        self.page.set_default_timeout(30000)

    def close_browser(self):

        self.browser.close()
        self.playwright.stop()

    # -------------------------
    # Helpers
    # -------------------------

    def safe_text(self, selector):

        try:
            return self.page.locator(selector).first.inner_text().strip()
        except:
            return None

    def safe_attr(self, selector, attr):

        try:
            return self.page.locator(selector).first.get_attribute(attr)
        except:
            return None

    def first_not_empty(self, selectors):

        for selector in selectors:

            value = self.safe_text(selector)

            if value:
                return value

        return None

    # -------------------------
    # Open page
    # -------------------------

    def open(self, url):

        print(f"Opening: {url}")

        try:

            self.page.goto(
                url,
                wait_until="domcontentloaded",
                timeout=20000
            )

            print("Page loaded")

            self.page.wait_for_timeout(1000)

            return True

        except Exception as e:

            print("Open Error:", e)

            return False

        # -------------------------
    # PRICE
    # -------------------------

    def extract_price(self):

        selectors = [
            ".search-price h3",
            ".price",
            ".package-price",
            ".trip-price",
            ".cost",
            ".price-tag",
            "[class*=price]",
            ".sidebar .price"
        ]

        for selector in selectors:

            try:

                text = self.page.locator(selector).first.inner_text().strip()

                m = re.search(r'([\$€£₹]|USD)?\s*([\d,]+)', text)

                if m:
                    return int(m.group(2).replace(",", ""))

            except:
                pass

        return None

    # -------------------------
    # DURATION
    # -------------------------

    def extract_duration(self):

        selectors = [
            ".clock",
            ".duration",
            ".trip-duration",
            ".facts .duration",
            ".tfacts h6",
            "[class*=duration]"
        ]

        for selector in selectors:

            try:

                text = self.page.locator(selector).first.inner_text().strip()

                if "day" in text.lower():
                    return text

            except:
                pass

        return None

    # -------------------------
    # OVERVIEW
    # -------------------------

    def extract_overview(self):

        selectors = [

            "#Oveview2",
            "#overview",
            "#overview-content",
            "#overivew-content",
            ".overview",
            ".tour-overview",
            ".trip-overview",
            ".tab-pane.active",
            ".entry-content"

        ]

        for selector in selectors:

            try:

                txt = self.page.locator(selector).first.inner_text().strip()

                if len(txt) > 100:
                    return txt

            except:
                pass

        return None

    # -------------------------
    # IMAGES
    # -------------------------

    def extract_images(self):

        images = []

        selectors = [

            ".grid-item img",
            ".gallery img",
            ".package-image img",
            ".tour-image img",
            ".trip-image img",
            ".portfolio-item img",
            ".swiper-slide img",
            ".owl-item img",
            ".img-fluid",
            "img"

        ]

        for selector in selectors:

            try:

                imgs = self.page.locator(selector)

                for i in range(imgs.count()):

                    src = imgs.nth(i).get_attribute("src")

                    if src and src.startswith("http"):

                        if src not in images:
                            images.append(src)

            except:
                pass

        return images[:20]

    # -------------------------
    # START / END
    # -------------------------

    def extract_trip_facts(self):

        facts = {}

        rows = self.page.locator(".row")

        for i in range(rows.count()):

            try:

                label = rows.nth(i).locator("h5").inner_text().strip().lower()

                value = rows.nth(i).locator("h6").inner_text().strip()

                facts[label] = value

            except:
                pass

        return {

            "start_from": facts.get("starts in"),

            "end_at": facts.get("ends in"),

            "difficulty": facts.get("trip difficulty"),

            "season": facts.get("best season"),

            "transportation": facts.get("transportation"),

            "group_size": facts.get("group size"),

            "accommodation": facts.get("accomodation"),

            "max_altitude": facts.get("max altitude")

        }
    
        # -------------------------
    # ITINERARY
    # -------------------------

    def extract_itinerary(self):

        itinerary = []

        # Method 1 : Accordion (Snowpal)
        try:

            cards = self.page.locator(".card")

            for i in range(cards.count()):

                try:

                    day = cards.nth(i).locator(".card-header").inner_text().strip()

                    body = cards.nth(i).locator(".card-body").inner_text().strip()

                    if body:
                        itinerary.append({
                            "day": day,
                            "description": body
                        })

                except:
                    pass

        except:
            pass

        if itinerary:
            return itinerary

        # Method 2 : Paragraphs (Nepal Tours Destination)

        try:

            p = self.page.locator("#Itinerary2 p")

            for i in range(p.count()):

                txt = p.nth(i).inner_text().strip()

                if not txt:
                    continue

                lines = txt.split("\n")

                if len(lines) >= 2:

                    day = lines[0]

                    desc = "\n".join(lines[1:])

                else:

                    parts = txt.split(":", 1)

                    if len(parts) == 2:

                        day = parts[0]

                        desc = parts[1]

                    else:

                        day = f"Day {i+1}"

                        desc = txt

                itinerary.append({
                    "day": day,
                    "description": desc
                })

        except:
            pass

        if itinerary:
            return itinerary

        # Method 3 : Any heading containing Day

        try:

            headings = self.page.locator("h2,h3,h4,strong")

            for i in range(headings.count()):

                try:

                    text = headings.nth(i).inner_text().strip()

                    if "day" not in text.lower():
                        continue

                    body = headings.nth(i).locator(
                        "xpath=following::*[1]"
                    ).inner_text().strip()

                    itinerary.append({
                        "day": text,
                        "description": body
                    })

                except:
                    pass

        except:
            pass

        return itinerary

    # -------------------------
    # FIX ONE PACKAGE
    # -------------------------

    def fix_package(self, package):

        url = package["url"]

        print(f"\nOpening : {url}")

        if not self.open(url):
            return

        updates = {}

        if not package.get("price"):

            price = self.extract_price()

            if price:
                updates["price"] = price

        if not package.get("duration"):

            duration = self.extract_duration()

            if duration:
                updates["duration"] = duration

        if not package.get("overview"):

            overview = self.extract_overview()

            if overview:
                updates["overview"] = overview

        if not package.get("images"):

            images = self.extract_images()

            if images:
                updates["images"] = images

        if not package.get("itinerary"):

            itinerary = self.extract_itinerary()

            if itinerary:
                updates["itinerary"] = itinerary

        facts = self.extract_trip_facts()

        for key, value in facts.items():

            if not package.get(key) and value:
                updates[key] = value

        if updates:

            updates["last_updated"] = datetime.now(UTC)

            travel_packages.update_one(

                {"_id": package["_id"]},

                {"$set": updates}

            )

            print(f"✅ Updated {len(updates)-1} fields")

        else:

            print("Nothing to update.")

    # -------------------------
    # START
    # -------------------------

    def run(self):

        self.start_browser()

        packages = list(travel_packages.find())

        total = len(packages)

        print(f"\nChecking {total} packages...\n")

        for i, package in enumerate(packages, start=1):

            print("=" * 60)

            print(f"[{i}/{total}] {package.get('title')}")

            print("=" * 60)

            try:

                self.fix_package(package)

            except Exception as e:

                print(e)

        self.close_browser()


if __name__ == "__main__":

    fixer = MissingDataFixer()

    fixer.run()