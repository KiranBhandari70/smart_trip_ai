import osmium

class PlaceExtractor(osmium.SimpleHandler):
    def __init__(self, key, values):
        super().__init__()
        self.key = key
        self.values = set(values)
        self.places = []

    def node(self, n):
        if self.key in n.tags and n.tags[self.key] in self.values:
            self.places.append({
                "osmId": n.id,
                "name": n.tags.get("name", ""),
                "category": self.key,
                "type": n.tags[self.key],

                "location": {
                    "type": "Point",
                    "coordinates": [
                        n.location.lon,
                        n.location.lat
                    ]
                },

                "address": {
                    "street": n.tags.get("addr:street"),
                    "city": n.tags.get("addr:city"),
                    "district": n.tags.get("addr:district"),
                    "province": n.tags.get("addr:province"),
                    "postcode": n.tags.get("addr:postcode")
                },

                "contact": {
                    "phone": n.tags.get("phone"),
                    "website": n.tags.get("website"),
                    "email": n.tags.get("email")
                },

                "openingHours": n.tags.get("opening_hours"),

                "source": "OpenStreetMap",

                "tags": dict(n.tags)
            })