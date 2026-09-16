import os
import sys

PROJECT_ROOT = os.path.abspath(
    os.path.join(os.path.dirname(__file__), "..")
)

sys.path.insert(0, PROJECT_ROOT)

from collections import Counter
from models.travel_package import travel_packages

packages = list(travel_packages.find())

print("\n" + "=" * 60)
print("MISSING DATA DETAILS")
print("=" * 60)

for pkg in packages:

    missing = []

    if not pkg.get("price"):
        missing.append("price")

    if not pkg.get("duration"):
        missing.append("duration")

    if not pkg.get("overview"):
        missing.append("overview")

    if not pkg.get("itinerary"):
        missing.append("itinerary")

    if not pkg.get("images"):
        missing.append("images")

    if not pkg.get("start_from"):
        missing.append("start_from")

    if not pkg.get("end_at"):
        missing.append("end_at")

    if missing:
        print(f"\n{pkg.get('operator')}")
        print(pkg.get("title"))
        print(", ".join(missing))