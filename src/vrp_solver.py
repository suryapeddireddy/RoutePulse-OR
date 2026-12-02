"""CVRPTW OR-Tools solver and deterministic nearest-neighbor baseline."""

from __future__ import annotations

import time
from typing import Dict, List

from ortools.constraint_solver import pywrapcp, routing_enums_pb2


def _cost_and_distance_evaluators(instance: Dict, cost_per_km: float):
    distance_matrix = instance["distance_matrix_km"]
    time_matrix = instance["time_matrix_min"]

    cost_matrix = [
        [int(round(distance * cost_per_km * 100.0)) for distance in row]
        for row in distance_matrix
    ]

    def distance_callback(from_index: int, to_index: int) -> int:
        from_node = instance["_routing_manager"].IndexToNode(from_index)
        to_node = instance["_routing_manager"].IndexToNode(to_index)
        return int(round(distance_matrix[from_node][to_node] * 1000))

    def cost_callback(from_index: int, to_index: int) -> int:
        from_node = instance["_routing_manager"].IndexToNode(from_index)
        to_node = instance["_routing_manager"].IndexToNode(to_index)
        return cost_matrix[from_node][to_node]

    def transit_callback(from_index: int, to_index: int) -> int:
        from_node = instance["_routing_manager"].IndexToNode(from_index)
        to_node = instance["_routing_manager"].IndexToNode(to_index)
        from_node_data = instance["nodes"][from_node]
        return time_matrix[from_node][to_node] + int(from_node_data["service_time_min"])

    return distance_callback, cost_callback, transit_callback


def _route_details(instance: Dict, route_node_ids: List[int], cost_per_km: float,
                   fixed_vehicle_cost: float, vehicle_id: int) -> Dict:
    nodes = instance["nodes"]
    distance_matrix = instance["distance_matrix_km"]
    time_matrix = instance["time_matrix_min"]

    current_time = 0
    current_node = 0
    total_distance = 0.0
    total_load = 0
    total_wait = 0
    stops = []

    for node_id in route_node_ids:
        node = nodes[node_id]
        travel = time_matrix[current_node][node_id]
        raw_arrival = current_time + travel
        arrival = max(raw_arrival, int(node["window_start"]))
        wait = max(0, arrival - raw_arrival)
        departure = arrival + int(node["service_time_min"])

        total_distance += distance_matrix[current_node][node_id]
        total_load += int(node["demand_kg"])
        total_wait += wait
        stops.append({
            "node_id": int(node["node_id"]),
            "label": node["label"],
            "lat": node["lat"],
            "lon": node["lon"],
            "arrival_min": arrival,
            "departure_min": departure,
            "wait_min": wait,
            "window_start": int(node["window_start"]),
            "window_end": int(node["window_end"]),
            "demand_kg": int(node["demand_kg"]),
        })

        current_time = departure
        current_node = node_id

    total_distance += distance_matrix[current_node][0]
    route_duration = current_time + time_matrix[current_node][0]
    capacity = int(instance["vehicle_capacity_kg"])

    return {
        "vehicle_id": vehicle_id,
        "stops": stops,
        "total_distance_km": round(total_distance, 3),
        "total_load_kg": total_load,
        "utilization_pct": round((total_load / capacity) * 100.0, 2),
        "route_duration_min": route_duration,
    }


def solve_cvrptw_ortools(
    instance: Dict,
    time_limit_seconds: int = 3,
    fixed_vehicle_cost: float = 120.0,
    cost_per_km: float = 1.80,
    drop_penalty: int = 10000,
) -> Dict:
    """Solve the instance with OR-Tools PATH_CHEAPEST_ARC and guided local search."""
    if time_limit_seconds < 1:
        raise ValueError("time_limit_seconds must be at least 1")

    started = time.perf_counter()
    node_count = len(instance["nodes"])
    vehicle_count = int(instance["n_vehicles"])
    depot = 0

    manager = pywrapcp.RoutingIndexManager(node_count, vehicle_count, depot)
    routing = pywrapcp.RoutingModel(manager)
    instance["_routing_manager"] = manager

    _, cost_callback, transit_callback = _cost_and_distance_evaluators(instance, cost_per_km)
    cost_callback_index = routing.RegisterTransitCallback(cost_callback)
    routing.SetArcCostEvaluatorOfAllVehicles(cost_callback_index)
    routing.SetFixedCostOfAllVehicles(int(round(fixed_vehicle_cost * 100)))

    demands = [int(node["demand_kg"]) for node in instance["nodes"]]

    def demand_callback(from_index: int) -> int:
        node = manager.IndexToNode(from_index)
        return demands[node]

    demand_callback_index = routing.RegisterUnaryTransitCallback(demand_callback)
    routing.AddDimensionWithVehicleCapacity(
        demand_callback_index,
        0,
        [int(instance["vehicle_capacity_kg"])] * vehicle_count,
        True,
        "Capacity",
    )

    transit_callback_index = routing.RegisterTransitCallback(transit_callback)
    routing.AddDimension(
        transit_callback_index,
        480,
        480,
        False,
        "Time",
    )
    time_dimension = routing.GetDimensionOrDie("Time")
    for node_id, node in enumerate(instance["nodes"]):
        index = manager.NodeToIndex(node_id)
        time_dimension.CumulVar(index).SetRange(
            int(node["window_start"]),
            int(node["window_end"]),
        )

    for node_id in range(1, node_count):
        routing.AddDisjunction([manager.NodeToIndex(node_id)], int(drop_penalty))

    search = pywrapcp.DefaultRoutingSearchParameters()
    search.first_solution_strategy = routing_enums_pb2.FirstSolutionStrategy.PATH_CHEAPEST_ARC
    search.local_search_metaheuristic = routing_enums_pb2.LocalSearchMetaheuristic.GUIDED_LOCAL_SEARCH
    search.time_limit.seconds = int(time_limit_seconds)

    solution = routing.SolveWithParameters(search)
    solve_time_ms = int(round((time.perf_counter() - started) * 1000))

    if solution is None:
        raise RuntimeError("OR-Tools could not create a routing solution")

    routes = []
    served = set()
    for vehicle_id in range(vehicle_count):
        index = routing.Start(vehicle_id)
        route_node_ids = []
        while not routing.IsEnd(index):
            node_id = manager.IndexToNode(index)
            if node_id != 0:
                route_node_ids.append(node_id)
                served.add(node_id)
            index = solution.Value(routing.NextVar(index))

        if route_node_ids:
            routes.append(
                _route_details(instance, route_node_ids, cost_per_km, fixed_vehicle_cost, vehicle_id)
            )

    dropped_nodes = [int(node["node_id"]) for node in instance["nodes"][1:] if node["node_id"] not in served]

    total_distance = sum(route["total_distance_km"] for route in routes)
    total_cost = sum(route["total_distance_km"] * cost_per_km for route in routes)
    total_cost += len(routes) * fixed_vehicle_cost
    total_wait = sum(
        stop["wait_min"]
        for route in routes
        for stop in route["stops"]
    )
    on_time_count = sum(
        1
        for route in routes
        for stop in route["stops"]
        if stop["arrival_min"] <= stop["window_end"]
    )
    on_time_rate = (on_time_count / len(served) * 100.0) if served else 100.0
    avg_utilization = (
        sum(route["utilization_pct"] for route in routes) / len(routes)
        if routes else 0.0
    )

    instance.pop("_routing_manager", None)
    return {
        "routes": routes,
        "kpis": {
            "vehicles_used": len(routes),
            "total_distance_km": round(total_distance, 3),
            "total_cost_usd": round(total_cost, 2),
            "avg_utilization_pct": round(avg_utilization, 2),
            "total_wait_min": total_wait,
            "on_time_rate_pct": round(on_time_rate, 2),
            "dropped_nodes": dropped_nodes,
            "solve_time_ms": solve_time_ms,
        },
    }


def solve_cvrptw_greedy(
    instance: Dict,
    fixed_vehicle_cost: float = 120.0,
    cost_per_km: float = 1.80,
) -> Dict:
    """Build deterministic nearest-neighbor routes with capacity and window checks."""
    nodes = instance["nodes"]
    distance_matrix = instance["distance_matrix_km"]
    time_matrix = instance["time_matrix_min"]
    capacity = int(instance["vehicle_capacity_kg"])
    unvisited = set(node["node_id"] for node in nodes[1:])
    routes = []
    dropped = set()

    for vehicle_id in range(int(instance["n_vehicles"])):
        if not unvisited:
            break

        current_node = 0
        current_time = 0
        load = 0
        route_node_ids = []

        while unvisited:
            candidates = []
            for node_id in sorted(unvisited):
                node = nodes[node_id]
                demand = int(node["demand_kg"])
                if load + demand > capacity:
                    continue

                raw_arrival = current_time + time_matrix[current_node][node_id]
                arrival = max(raw_arrival, int(node["window_start"]))
                if arrival > int(node["window_end"]):
                    continue

                departure = arrival + int(node["service_time_min"])
                return_time = departure + time_matrix[node_id][0]
                if return_time > int(nodes[0]["window_end"]):
                    continue

                candidates.append((distance_matrix[current_node][node_id], node_id, arrival, departure))

            if not candidates:
                break

            _, node_id, arrival, departure = min(candidates)
            del arrival
            route_node_ids.append(node_id)
            load += int(nodes[node_id]["demand_kg"])
            unvisited.remove(node_id)
            current_node = node_id
            current_time = departure

        if route_node_ids:
            routes.append(
                _route_details(instance, route_node_ids, cost_per_km, fixed_vehicle_cost, vehicle_id)
            )

    # Repair route ends with feasible nearest insertions so normal instances
    # do not leave customers unserved solely because of greedy route ordering.
    for node_id in sorted(unvisited):
        node = nodes[node_id]
        best_insert = None
        for route_index, route in enumerate(routes):
            current_ids = [stop["node_id"] for stop in route["stops"]]
            if route["total_load_kg"] + int(node["demand_kg"]) > capacity:
                continue

            for insert_pos in range(len(current_ids) + 1):
                candidate_ids = current_ids[:insert_pos] + [node_id] + current_ids[insert_pos:]
                current_time = 0
                current_node = 0
                feasible = True
                for candidate_id in candidate_ids:
                    candidate = nodes[candidate_id]
                    raw_arrival = current_time + time_matrix[current_node][candidate_id]
                    arrival = max(raw_arrival, int(candidate["window_start"]))
                    if arrival > int(candidate["window_end"]):
                        feasible = False
                        break
                    current_time = arrival + int(candidate["service_time_min"])
                    current_node = candidate_id
                if current_time + time_matrix[current_node][0] > 480:
                    feasible = False

                if feasible:
                    old_distance = sum(
                        distance_matrix[current_ids[i]][current_ids[i + 1]]
                        for i in range(len(current_ids) - 1)
                    ) if len(current_ids) > 1 else 0.0
                    candidate_distance = 0.0
                    sequence = [0] + candidate_ids + [0]
                    for i in range(len(sequence) - 1):
                        candidate_distance += distance_matrix[sequence[i]][sequence[i + 1]]
                    old_sequence = [0] + current_ids + [0]
                    old_distance = sum(
                        distance_matrix[old_sequence[i]][old_sequence[i + 1]]
                        for i in range(len(old_sequence) - 1)
                    )
                    added_distance = candidate_distance - old_distance
                    key = (added_distance, route_index, insert_pos)
                    if best_insert is None or key < best_insert:
                        best_insert = key + (candidate_ids,)

        if best_insert is not None:
            _, route_index, _, candidate_ids = best_insert
            routes[route_index] = _route_details(
                instance,
                candidate_ids,
                cost_per_km,
                fixed_vehicle_cost,
                route_index,
            )
            unvisited.remove(node_id)

    dropped.update(unvisited)
    dropped_nodes = sorted(dropped)
    total_distance = sum(route["total_distance_km"] for route in routes)
    total_cost = len(routes) * fixed_vehicle_cost + total_distance * cost_per_km
    total_wait = sum(stop["wait_min"] for route in routes for stop in route["stops"])
    served_count = sum(len(route["stops"]) for route in routes)
    on_time_count = sum(
        1
        for route in routes
        for stop in route["stops"]
        if stop["arrival_min"] <= stop["window_end"]
    )
    avg_utilization = (
        sum(route["utilization_pct"] for route in routes) / len(routes)
        if routes else 0.0
    )

    return {
        "routes": routes,
        "kpis": {
            "vehicles_used": len(routes),
            "total_distance_km": round(total_distance, 3),
            "total_cost_usd": round(total_cost, 2),
            "avg_utilization_pct": round(avg_utilization, 2),
            "total_wait_min": total_wait,
            "on_time_rate_pct": (on_time_count / served_count * 100.0) if served_count else 100.0,
            "dropped_nodes": dropped_nodes,
            "solve_time_ms": 0,
        },
    }


if __name__ == "__main__":
    from src.data_generator import generate_distribution_instance, inject_rush_orders

    base = generate_distribution_instance(n_customers=25, n_vehicles=5, seed=42)
    rush = inject_rush_orders(base, n_rush=2, seed=99)
    ortools_result = solve_cvrptw_ortools(rush)
    greedy_result = solve_cvrptw_greedy(rush)

    print("OR-Tools:", ortools_result["kpis"])
    print("Greedy:", greedy_result["kpis"])

    ortools_kpis = ortools_result["kpis"]
    greedy_kpis = greedy_result["kpis"]
    distance_savings = (
        (greedy_kpis["total_distance_km"] - ortools_kpis["total_distance_km"])
        / greedy_kpis["total_distance_km"] * 100.0
        if greedy_kpis["total_distance_km"] else 0.0
    )
    cost_savings = (
        (greedy_kpis["total_cost_usd"] - ortools_kpis["total_cost_usd"])
        / greedy_kpis["total_cost_usd"] * 100.0
        if greedy_kpis["total_cost_usd"] else 0.0
    )
    print(f"Distance savings: {distance_savings:.2f}%")
    print(f"Cost savings: {cost_savings:.2f}%")
    if ortools_kpis["dropped_nodes"]:
        print("Dropped nodes:", ortools_kpis["dropped_nodes"])

    assert not ortools_kpis["dropped_nodes"], "OR-Tools unexpectedly dropped orders"
    assert ortools_kpis["total_distance_km"] <= greedy_kpis["total_distance_km"]
    assert ortools_kpis["total_cost_usd"] <= greedy_kpis["total_cost_usd"]

    for route in ortools_result["routes"]:
        assert route["total_load_kg"] <= rush["vehicle_capacity_kg"]
        assert route["utilization_pct"] <= 100.0
        for stop in route["stops"]:
            assert stop["arrival_min"] <= stop["window_end"]
            assert stop["arrival_min"] >= stop["window_start"]
