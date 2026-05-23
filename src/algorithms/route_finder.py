import networkx as nx

from src.graph.airport_graph import AirportGraph
from src.graph.navaid_loader import find_navaids_for_path


CRUISE_SPEED_KMH = 900
TURNAROUND_PENALTY_MIN = 45
FUEL_BURN_KG_PER_KM = 3.1
LONG_LEG_THRESHOLD_KM = 3500
LONG_LEG_RESERVE_FACTOR = 0.08


def format_minutes(total_minutes: float) -> str:
    total_minutes = int(round(total_minutes))
    hours = total_minutes // 60
    minutes = total_minutes % 60
    return f"{hours}h {minutes}m"


def estimate_air_time_minutes(distance_km: float) -> float:
    return (distance_km / CRUISE_SPEED_KMH) * 60


def estimate_elapsed_minutes(distance_km: float, legs: int) -> float:
    return estimate_air_time_minutes(distance_km) + max(0, legs - 1) * TURNAROUND_PENALTY_MIN


def estimate_fuel_kg(graph: AirportGraph, path: list) -> int:
    distance = total_route_distance(graph, path)
    reserve = 0.0
    for origin, destination in zip(path, path[1:]):
        leg_distance = graph.graph[origin][destination]["distance"]
        if leg_distance > LONG_LEG_THRESHOLD_KM:
            reserve += (leg_distance - LONG_LEG_THRESHOLD_KM) * LONG_LEG_RESERVE_FACTOR
    return round((distance + reserve) * FUEL_BURN_KG_PER_KM)


def fuel_weight(_u, _v, data) -> float:
    reserve = max(0, data["distance"] - LONG_LEG_THRESHOLD_KM) * LONG_LEG_RESERVE_FACTOR
    return data["distance"] + reserve


def total_route_distance(graph: AirportGraph, path: list) -> float:
    total = 0.0
    for origin, destination in zip(path, path[1:]):
        edge = graph.graph[origin][destination]
        total += edge["distance"]
    return round(total, 2)


def build_filtered_graph(graph: AirportGraph, max_edge_km: float) -> nx.DiGraph:
    filtered = nx.DiGraph()
    for node, data in graph.graph.nodes(data=True):
        filtered.add_node(node, **data)
    for origin, destination, data in graph.graph.edges(data=True):
        if data.get("distance", 9999) <= max_edge_km:
            filtered.add_edge(origin, destination, **data)
    return filtered


def try_path(g: nx.DiGraph, origin: str, destination: str, weight) -> list | None:
    try:
        return nx.dijkstra_path(g, origin, destination, weight=weight)
    except (nx.NetworkXNoPath, nx.NodeNotFound):
        return None


def build_fms_string(origin: str, destination: str, navaids: list) -> str:
    """Build FMS-style route string: IST / TULGA / SOMAX / JFK."""
    parts = [origin] + [n["ident"] for n in navaids] + [destination]
    return " / ".join(parts)


def great_circle_distance(graph: AirportGraph, origin: str, destination: str) -> float:
    o = graph.airports[origin]
    d = graph.airports[destination]
    return graph.haversine(o["lat"], o["lon"], d["lat"], d["lon"])


def route_result(graph: AirportGraph, origin: str, destination: str, navaids: list, path: list, label: str, color: str) -> dict:
    distance = total_route_distance(graph, path)
    legs = max(0, len(path) - 1)
    route_navaids = find_navaids_for_path(graph, navaids, path)
    direct_distance = great_circle_distance(graph, origin, destination)
    directness = round(distance / direct_distance, 2) if direct_distance else 1.0

    return {
        "label": label,
        "color": color,
        "path": path,
        "navaids": route_navaids,
        "distance_km": distance,
        "great_circle_km": direct_distance,
        "directness": directness,
        "legs": legs,
        "estimated_fuel_kg": estimate_fuel_kg(graph, path),
        "flight_time": format_minutes(estimate_elapsed_minutes(distance, legs)),
        "fms": build_fms_string(origin, destination, route_navaids),
    }


def fuel_efficient_route(graph: AirportGraph, origin: str, destination: str, navaids: list) -> dict | None:
    """
    Shortest total distance. Uses progressively relaxed edge caps.
    Rejects routes more than 40% longer than the straight-line distance.
    """
    great_circle = great_circle_distance(graph, origin, destination)
    max_acceptable = great_circle * 1.4

    for cap in [2000, 2500, 3000, 4000, 99999]:
        filtered = build_filtered_graph(graph, max_edge_km=cap)
        path = try_path(filtered, origin, destination, weight=fuel_weight)
        if path and total_route_distance(graph, path) <= max_acceptable:
            return route_result(graph, origin, destination, navaids, path, "Fuel Efficient", "green")
    return None


def time_efficient_route(graph: AirportGraph, origin: str, destination: str, navaids: list) -> dict | None:
    def elapsed_weight(_u, _v, data):
        return estimate_air_time_minutes(data["distance"]) + TURNAROUND_PENALTY_MIN

    for cap in [5000, 6000, 8000, 99999]:
        filtered = build_filtered_graph(graph, max_edge_km=cap)
        path = try_path(filtered, origin, destination, weight=elapsed_weight)
        if path:
            return route_result(graph, origin, destination, navaids, path, "Time Efficient", "blue")
    return None


def find_all_routes(graph: AirportGraph, origin: str, destination: str, navaids: list) -> list:
    origin = origin.upper().strip()
    destination = destination.upper().strip()

    if origin not in graph.airports:
        raise ValueError(f"Airport not found: {origin}")
    if destination not in graph.airports:
        raise ValueError(f"Airport not found: {destination}")

    routes = []
    for finder in [fuel_efficient_route, time_efficient_route]:
        result = finder(graph, origin, destination, navaids)
        if result:
            routes.append(result)

    unique_routes = []
    seen_paths = set()
    for route in routes:
        key = tuple(route["path"])
        if key not in seen_paths:
            seen_paths.add(key)
            unique_routes.append(route)

    return unique_routes
