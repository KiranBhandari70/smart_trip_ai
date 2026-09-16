from dataclasses import dataclass, field
from typing import List, Dict, Optional

@dataclass
class Accommodation:

    osmId: int

    name: str = ""

    category: str = "tourism"

    type: str = "hotel"

    location: Dict = field(default_factory=dict)

    address: Dict = field(default_factory=lambda: {
        "street": None,
        "city": None,
        "district": None,
        "province": None,
        "postcode": None
    })

    contact: Dict = field(default_factory=lambda: {
        "phone": None,
        "website": None,
        "email": None
    })

    openingHours: Optional[str] = None

    rating: Optional[float] = None

    reviewCount: Optional[int] = None

    priceRange: Dict = field(default_factory=lambda: {
        "min": None,
        "max": None,
        "currency": "NPR"
    })

    amenities: List[str] = field(default_factory=list)

    images: List[str] = field(default_factory=list)

    bookingLinks: Dict = field(default_factory=lambda: {
        "booking": None,
        "agoda": None,
        "official": None
    })

    source: str = "OpenStreetMap"

    tags: Dict = field(default_factory=dict)

    def to_dict(self):
        return self.__dict__