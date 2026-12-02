"""Synthetic urban distribution instance generator."""

from __future__ import annotations

import copy
import math
import random
from typing import Dict, List


def haversine_km(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    """Return the great-circle distance between two coordinates in kilometres."""
    radius_km = 6371.0
    phi1, phi2 = math.radians(lat1), math.radians(lat2)
    d_phi = math.radians(lat2 - lat1)
    d_lambda = math.radians(lon2 - lon1)
    a = math.sin(d_phi / 2) ** 2 + math.cos(phi1) * math.cos(phi2) * math.sin(d_lambda / 2) ** 2
    return 2 * radius_km * math.asin(min(1.0, math.sqrt(a)))


def build_matrices(nodes: List[Dict]) -> Dict[str, List[List[int | float]]]:
    """Build symmetric road-circuity distance and 30 km/h travel-time matrices."""
    n = len(nodes)
    distance_matrix: List[List[float]] = [[0.0] * n for _ in range(n)]
    time_matrix: List[List[int]] = [[0] * n for _ in range(n)]

    for i in range(n):
        for j in range(i + 1, n):
            road_distance = haversine_km(
                nodes[i]["lat"], nodes[i]["lon"], nodes[j]["lat"], nodes[j]["lon"]
            ) * 1.3
            road_distance = round(road_distance, 3)
            distance_matrix[i][j] = road_distance
            distance_matrix[j][i] = road_distance

            travel_time = max(1, int(round((road_distance / 30.0) * 60.0)))
            time_matrix[i][j] = travel_time
            time_matrix[j][i] = travel_time

    return {
        "distance_matrix_km": distance_matrix,
        "time_matrix_min": time_matrix,
    }


def generate_distribution_instance(
    n_customers: int = 25,
    n_vehicles: int = 5,
    vehicle_capacity_kg: int = 1000,
    seed: int = 42,
    center_lat: float = 17.3850,
    center_lon: float = 78.4867,
) -> Dict:
    """Generate a deterministic clustered commercial CVRPTW instance."""
    if n_customers < 1:
        raise ValueError("n_customers must be at least 1")
    if n_vehicles < 1:
        raise ValueError("n_vehicles must be at least 1")
    if vehicle_capacity_kg < 1:
        raise ValueError("vehicle_capacity_kg must be positive")

    rng = random.Random(seed)
    depot = {
        "node_id": 0,
        "label": "Central Depot",
        "lat": center_lat,
        "lon": center_lon,
        "demand_kg": 0,
        "service_time_min": 0,
        "window_start": 0,
        "window_end": 480,
    }
    nodes = [depot]

    zone_count = 5
    bearings = [18, 82, 154, 226, 298]
    zone_radii_km = [16.0, 17.5, 15.5, 18.5, 16.8]

    for node_id in range(1, n_customers + 1):
        zone = (node_id - 1) % zone_count
        bearing = math.radians(bearings[zone] + rng.uniform(-12, 12))
        radius_km = zone_radii_km[zone] + rng.uniform(-2.0, 2.0)

        lat_offset = (radius_km / 111.0) * math.cos(bearing)
        lon_offset = (radius_km / (111.0 * math.cos(math.radians(center_lat)))) * math.sin(bearing)

        demand = rng.randint(80, 260)
        service = rng.randint(10, 25)
        window_width = rng.randint(90, 150)
        window_start = rng.randint(30, 330)
        window_end = min(480, window_start + window_width)

        nodes.append({
            "node_id": node_id,
            "label": f"Commercial Customer {node_id}",
            "lat": round(center_lat + lat_offset, 6),
            "lon": round(center_lon + lon_offset, 6),
            "demand_kg": demand,
            "service_time_min": service,
            "window_start": window_start,
            "window_end": window_end,
        })

    matrices = build_matrices(nodes)
    return {
        "nodes": nodes,
        "n_vehicles": int(n_vehicles),
        "vehicle_capacity_kg": int(vehicle_capacity_kg),
        "center_lat": center_lat,
        "center_lon": center_lon,
        "seed": int(seed),
        **matrices,
        "metadata": {
            "n_customers": n_customers,
            "depot_node_id": 0,
            "circuity_factor": 1.3,
            "urban_speed_kmph": 30.0,
            "shift_start_min": 0,
            "shift_end_min": 480,
        },
    }


def inject_rush_orders(instance: Dict, n_rush: int = 2, seed: int = 99) -> Dict:
    """Append high-priority rush customers and rebuild all distance/time matrices."""
    if n_rush < 0:
        raise ValueError("n_rush must be non-negative")

    result = copy.deepcopy(instance)
    rng = random.Random(seed)
    center_lat = result["center_lat"]
    center_lon = result["center_lon"]
    next_node_id = max(node["node_id"] for node in result["nodes"]) + 1

    for _ in range(n_rush):
        angle = rng.uniform(0, 2 * math.pi)
        radius_km = rng.uniform(10.0, 20.0)
        lat_offset = (radius_km / 111.0) * math.cos(angle)
        lon_offset = (
            radius_km / (111.0 * math.cos(math.radians(center_lat)))
        ) * math.sin(angle)

        window_start = rng.randint(240, 300)
        window_width = rng.randint(60, 90)
        window_end = min(480, window_start + window_width)
        result["nodes"].append({
            "node_id": next_node_id,
            "label": f"Rush Order {next_node_id}",
            "lat": round(center_lat + lat_offset, 6),
            "lon": round(center_lon + lon_offset, 6),
            "demand_kg": rng.randint(180, 260),
            "service_time_min": rng.randint(10, 20),
            "window_start": window_start,
            "window_end": window_end,
            "priority": "high",
        })
        next_node_id += 1

    matrices = build_matrices(result["nodes"])
    result["distance_matrix_km"] = matrices["distance_matrix_km"]
    result["time_matrix_min"] = matrices["time_matrix_min"]
    return result
