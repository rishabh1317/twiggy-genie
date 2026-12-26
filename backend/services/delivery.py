
from math import radians, sin, cos, sqrt, asin, ceil

EARTH_RADIUS_KM = 6371
DELIVERY_SPEED_KMPH = 20
ROAD_DISTANCE_FACTOR = 1.3

CITY_COORDINATES = {
    "Delhi": (28.6139, 77.2090),
    "Mumbai": (19.0760, 72.8777),
    "Bengaluru": (12.9716, 77.5946),
    "Hyderabad": (17.3850, 78.4867),
    "Pune": (18.5204, 73.8567),
    "Chennai": (13.0827, 80.2707)
}


def haversine_distance(lat1, lng1, lat2, lng2):
    lat1 = radians(lat1)
    lng1 = radians(lng1)
    lat2 = radians(lat2)
    lng2 = radians(lng2)

    dlat = lat2 - lat1
    dlng = lng2 - lng1

    a = (
        sin(dlat / 2) ** 2
        + cos(lat1) * cos(lat2)
        * sin(dlng / 2) ** 2
    )

    a = max(0.0, min(1.0, a))

    c = 2 * asin(sqrt(a))

    return EARTH_RADIUS_KM * c


def calculate_eta(distance_km, prep_minutes):
    road_distance = distance_km * ROAD_DISTANCE_FACTOR

    travel_minutes = ceil(
        road_distance / DELIVERY_SPEED_KMPH * 60
    )

    return prep_minutes + travel_minutes


def get_city_coordinates(city):
    return CITY_COORDINATES[city]
