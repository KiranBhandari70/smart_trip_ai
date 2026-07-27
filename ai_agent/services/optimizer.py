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
    Use K-Means to cluster places by proximity for each day.
    """
    if len(places) < n_days:
        return [{"day": i+1, "places": [places[i]] if i < len(places) else []} for i in range(n_days)]

    df = pd.DataFrame(places)
    # Extract coords for clustering
    coords = df[['lat', 'lon']].values
    
    kmeans = KMeans(n_clusters=n_days, random_state=42, n_init=10)
    df['day'] = kmeans.fit_predict(coords) + 1
    
    itinerary = []
    for day in range(1, n_days + 1):
        day_places = df[df['day'] == day].to_dict('records')
        itinerary.append({
            "day": day,
            "places": day_places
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
