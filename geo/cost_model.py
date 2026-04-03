def estimate_drive_time(distance_km, avg_speed_kmph=30):
    """
    Estimate travel time based on average speed.
    """
    hours = distance_km / avg_speed_kmph
    return round(hours * 60, 2)  # minutes


def estimate_drive_cost(distance_km, base_fare=50, per_km=12):
    """
    Simple fare estimation model.
    """
    return round(base_fare + (distance_km * per_km), 2)
