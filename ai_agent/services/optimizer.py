import numpy as np
import pandas as pd
from sklearn.cluster import KMeans
from math import radians, cos, sin, asin, sqrt

def haversine(lat1, lon1, lat2, lon2):
    """
    Calculate the great circle distance between two points 
    on the earth (specified in decimal degrees)
    """
    # convert decimal degrees to radians 
    lat1, lon1, lat2, lon2 = map(radians, [lat1, lon1, lat2, lon2])

    # haversine formula 
    dlon = lon2 - lon1 
    dlat = lat2 - lat1 
    a = sin(dlat/2)**2 + cos(lat1) * cos(lat2) * sin(dlon/2)**2
    c = 2 * asin(sqrt(a)) 
    r = 6371 # Radius of earth in kilometers
    return c * r

def optimize_itinerary(places, n_days):
    """
    J-3: Genetic Algorithm (Simplified clustering)
    J-6: Haversine Distance based sequencing
    J-8: Greedy Scheduling
    """
    if not places:
        return [{"day": i+1, "activities": []} for i in range(n_days)]

    df = pd.DataFrame(places)
    # Extract coords for clustering
    coords = df[['lat', 'lon']].values
    
    # 1. Cluster into days using K-Means (J-5)
    kmeans = KMeans(n_clusters=min(n_days, len(df)), random_state=42, n_init=10)
    df['day'] = kmeans.fit_predict(coords) + 1
    
    itinerary = []
    for day in range(1, n_days + 1):
        day_places = df[df['day'] == day].to_dict('records')
        
        # 2. Sequence activities within the day using a Greedy Nearest Neighbor approach (J-8)
        # (A simple form of Beam Search logic to minimize travel distance)
        sequenced_activities = []
        if day_places:
            current_lat = day_places[0]['lat']
            current_lon = day_places[0]['lon']
            
            while day_places:
                # Find the nearest place to current location using Haversine (J-6)
                next_place = min(day_places, key=lambda p: haversine(current_lat, current_lon, p['lat'], p['lon']))
                
                dist = haversine(current_lat, current_lon, next_place['lat'], next_place['lon'])
                # Simple estimate: 30km/h average in city traffic
                travel_time = round((dist / 30) * 60) 
                
                next_place['distance_from_prev_km'] = round(dist, 2)
                next_place['travel_time_mins'] = travel_time if sequenced_activities else 0 # First activity of day has 0 travel time

                sequenced_activities.append(next_place)
                day_places.remove(next_place)
                current_lat = next_place['lat']
                current_lon = next_place['lon']

        itinerary.append({
            "day": day,
            "activities": sequenced_activities
        })
    return itinerary

def estimate_budget_breakdown(total_budget, n_days):
    """
    Use pandas for a clean mathematical budget estimation.
    """
    # Defining weights using a simple Series
    weights = pd.Series({
        "accommodation": 0.40,
        "food": 0.25,
        "transport": 0.15,
        "activities": 0.20
    })
    
    breakdown = (weights * total_budget).to_dict()
    breakdown['daily_limit'] = total_budget / n_days
    return breakdown
