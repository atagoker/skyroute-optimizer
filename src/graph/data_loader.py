from pathlib import Path

from src.graph.airport_graph import AirportGraph


def load_graph(data_dir: str | Path = "data") -> AirportGraph:
    """Load airport and route data, return populated graph"""
    data_path = Path(data_dir)
    airports_path = data_path / "airports.dat"
    routes_path = data_path / "routes.dat"

    if not airports_path.exists():
        raise FileNotFoundError(f"airports.dat not found: {airports_path}")
    if not routes_path.exists():
        raise FileNotFoundError(f"routes.dat not found: {routes_path}")

    g = AirportGraph()
    g.load_airports(airports_path)
    g.load_routes(routes_path)
    return g


if __name__ == "__main__":
    graph = load_graph()

    ist = graph.get_airport_info("IST")
    if ist:
        print(f"Istanbul Airport: {ist}")

    if graph.graph.has_edge("IST", "JFK"):
        edge = graph.graph["IST"]["JFK"]
        print(f"IST -> JFK distance: {edge['distance']} km")
