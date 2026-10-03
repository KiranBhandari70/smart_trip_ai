import time
from urllib.parse import urljoin

import requests
from bs4 import BeautifulSoup


BASE_URL = "https://yatraforfun.com"
KATHMANDU_URL = "https://yatraforfun.com/hotels/phewa-lake"

HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/154.0.0.0 Safari/537.36"
    )
}


def get_page(url, retries=3, delay=2):
    """
    Download a directory page with retries.
    """

    for attempt in range(1, retries + 1):
        try:
            response = requests.get(
                url,
                headers=HEADERS,
                timeout=30
            )

            response.raise_for_status()

            return response.text

        except requests.RequestException as error:

            print(
                f"[DIRECTORY] Attempt {attempt}/{retries} failed: "
                f"{url}"
            )

            print(f"[DIRECTORY] Error: {error}")

            if attempt < retries:
                time.sleep(delay * attempt)

    return None


def extract_hotel_urls(html):
    """
    Extract unique phewa-lake hotel detail URLs.
    """

    soup = BeautifulSoup(html, "lxml")

    urls = set()

    for link in soup.find_all("a", href=True):

        href = link["href"].strip()

        if "/hotels/phewa-lake/" not in href:
            continue

        full_url = urljoin(BASE_URL, href)

        # Do not accidentally collect pagination URLs.
        if "/page/" in full_url:
            continue

        # Only collect actual phewa-lake hotel pages.
        if not full_url.startswith(
            f"{BASE_URL}/hotels/phewa-lake/"
        ):
            continue

        urls.add(full_url.rstrip("/"))

    return sorted(urls)


def collect_hotel_urls(
    max_pages=None,
    delay=1
):
    """
    Collect hotel URLs from phewa-lake directory pages.

    max_pages:
        None = continue until a page contains no hotels.
        Integer = scrape only that many pages.
    """

    all_urls = set()

    page = 1

    while True:

        if max_pages is not None and page > max_pages:
            break

        if page == 1:
            url = KATHMANDU_URL
        else:
            url = f"{KATHMANDU_URL}/page/{page}"

        print()
        print("=" * 70)
        print(f"[DIRECTORY] PAGE {page}")
        print(f"[DIRECTORY] {url}")
        print("=" * 70)

        html = get_page(url)

        if not html:
            print(
                f"[DIRECTORY] Could not download page {page}."
            )

            break

        urls = extract_hotel_urls(html)

        print(
            f"[DIRECTORY] Hotels found on page: {len(urls)}"
        )

        if not urls:
            print(
                "[DIRECTORY] No hotels found. "
                "Assuming directory has ended."
            )

            break

        before = len(all_urls)

        all_urls.update(urls)

        new_count = len(all_urls) - before

        print(
            f"[DIRECTORY] New unique hotels: {new_count}"
        )

        print(
            f"[DIRECTORY] Total unique hotels: {len(all_urls)}"
        )

        page += 1

        time.sleep(delay)

    print()
    print("=" * 70)
    print("[DIRECTORY] COLLECTION COMPLETE")
    print("=" * 70)
    print(f"Pages scanned: {page - 1}")
    print(f"Unique hotel URLs: {len(all_urls)}")
    print("=" * 70)

    return sorted(all_urls)