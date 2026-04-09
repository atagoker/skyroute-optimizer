import networkx as nx
import random
from src.graph.airport_graph import AirportGraph
from src.graph.navaid_loader import find_navaids_along_route


def estimate_flight_time(distance_km: float) -> str:
    total_minutes = int((distance_km / 900) * 60)
    hours = total_minutes // 60
    minutes = total_minutes % 60
    return f"{hours}h {minutes}m"


def total_route_distance(graph: AirportGraph, path: list) -> float:
    total = 0.0
    for i in range(len(path) - 1):
        edge = graph.graph[path[i]][path[i + 1]]
        total += edge["distance"]
    return round(total, 2)


def build_filtered_graph(graph: AirportGraph, max_edge_km: float) -> nx.DiGraph:
    filtered = nx.DiGraph()
    for node, data in graph.graph.nodes(data=True):
        filtered.add_node(node, **data)
    for u, v, data in graph.graph.edges(data=True):
        if data.get("distance", 9999) <= max_edge_km:
            filtered.add_edge(u, v, **data)
    return filtered


def try_path(g: nx.DiGraph, origin: str, destination: str, weight) -> list | None:
    try:
        return nx.dijkstra_path(g, origin, destination, weight=weight)
    except (nx.NetworkXNoPath, nx.NodeNotFound):
        return None


def build_fms_string(origin: str, destination: str, navaids: list) -> str:
    """Build FMS-style route string: IST / TULGA / SOMAX / JFK"""
    parts = [origin] + [n["ident"] for n in navaids] + [destination]
    return " / ".join(parts)


def attach_navaids(graph: AirportGraph, navaids: list, origin: str, destination: str) -> list:
    """Find real navaids along the overall origin->destination great circle."""
    o = graph.airports[origin]
    d = graph.airports[destination]
    return find_navaids_along_route(navaids, o["lat"], o["lon"], d["lat"], d["lon"])


def fuel_efficient_route(graph: AirportGraph, origin: str, destination: str, navaids: list) -> dict | None:
    """
    Shortest total distance. Uses progressively relaxed edge caps.
    Validates result against great circle distance — rejects routes
    that are more than 40% longer than the straight line distance.
    """
    o = graph.airports[origin]
    d = graph.airports[destination]
    great_circle = graph.haversine(o["lat"], o["lon"], d["lat"], d["lon"])
    max_acceptable = great_circle * 1.4

    for cap in [2000, 2500, 3000, 4000, 99999]:
        filtered = build_filtered_graph(graph, max_edge_km=cap)
        path = try_path(filtered, origin, destination, weight="distance")
        if path:
            distance = total_route_distance(graph, path)
            if distance <= max_acceptable:
                route_navaids = attach_navaids(graph, navaids, origin, destination)
                return {
                    "label": "Fuel Efficient",
                    "color": "green",
                    "path": path,
                    "navaids": route_navaids,
                    "distance_km": distance,
                    "flight_time": estimate_flight_time(distance),
                    "fms": build_fms_string(origin, destination, route_navaids)
                }
    return None


def time_efficient_route(graph: AirportGraph, origin: str, destination: str, navaids: list) -> dict | None:
    for cap in [5000, 6000, 8000, 99999]:
        filtered = build_filtered_graph(graph, max_edge_km=cap)
        path = try_path(filtered, origin, destination, weight=lambda u, v, d: 1)
        if path:
            distance = total_route_distance(graph, path)
            # Slightly different navaid selection — offset deviation to get different fixes
            o = graph.airports[origin]
            d = graph.airports[destination]
            from src.graph.navaid_loader import find_navaids_along_route
            route_navaids = find_navaids_along_route(
                navaids, o["lat"], o["lon"], d["lat"], d["lon"],
                max_deviation_deg=1.5,
                max_count=4
            )
            return {
                "label": "Time Efficient",
                "color": "blue",
                "path": path,
                "navaids": route_navaids,
                "distance_km": distance,
                "flight_time": estimate_flight_time(distance),
                "fms": build_fms_string(origin, destination, route_navaids)
            }
    return None


def find_all_routes(graph: AirportGraph, origin: str, destination: str, navaids: list) -> list:
    origin = origin.upper().strip()
    destination = destination.upper().strip()

    if origin not in graph.airports:
        raise ValueError(f"Airport not found: {origin}")
    if destination not in graph.airports:
        raise ValueError(f"Airport not found: {destination}")

    routes = []
    for fn in [fuel_efficient_route, time_efficient_route]:
        result = fn(graph, origin, destination, navaids)
        if result:
            routes.append(result)

    return routes