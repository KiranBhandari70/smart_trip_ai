import os
from dotenv import load_dotenv
from pymongo import MongoClient

load_dotenv()

client = MongoClient(os.getenv("MONGO_URI"))

db = client["nepal_travel"]

# ==========================================
# Tourism
# ==========================================
destinations = db["destinations"]
micro_destinations = db["micro_destinations"]
accommodations = db["accommodations"]
restaurants = db["restaurants"]
attractions = db["attractions"]
activities = db["activities"]
events = db["events"]

# ==========================================
# Transportation
# ==========================================

transport = db["transport"]
transport_routes = db["transport_routes"]
transport_fares = db["transport_fares"]
transport_schedules = db["transport_schedules"]

airports = db["airports"]
airlines = db["airlines"]

vehicle_rentals = db["vehicle_rentals"]

# ==========================================
# Trekking & Adventure
# ==========================================

trekking_routes = db["trekking_routes"]
trekking_permits = db["trekking_permits"]
tour_packages = db["tour_packages"]
tourism_information = db["tourism_information"]
religious_places = db["religious_places"]
historic_places = db["historic_places"]
# ==========================================
# Emergency & Utilities
# ==========================================

hospitals = db["hospitals"]
pharmacies = db["pharmacies"]
banks = db["banks"]
atms = db["atms"]
currency_exchange = db["currency_exchange"]
fuel_stations = db["fuel_stations"]
police = db["police"]
public_toilets = db["public_toilets"]

# ==========================================
# Weather
# ==========================================

weather = db["weather"]
natural_features = db["natural_features"]

# ==========================================
# AI / Application
# ==========================================

users = db["users"]
trips = db["trips"]
saved_places = db["saved_places"]
reviews = db["reviews"]
generated_itineraries = db["generated_itineraries"]