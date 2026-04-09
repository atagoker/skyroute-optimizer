from src.graph.data_loader import load_graph
from src.graph.navaid_loader import load_navaids
from src.algorithms.route_finder import find_all_routes
from src.visualization.map_renderer import render_map
import webbrowser
import os


def main():
    print("Loading airport and route data...")
    graph = load_graph()

    print("Loading navaids...")
    navaids = load_navaids("data/navaids.csv")

    origin = input("\nEnter origin airport IATA code (e.g. IST): ").strip().upper()
    destination = input("Enter destination airport IATA code (e.g. JFK): ").strip().upper()

    print(f"\nCalculating routes from {origin} to {destination}...")
    try:
        routes = find_all_routes(graph, origin, destination, navaids)
    except ValueError as e:
        print(f"Error: {e}")
        return

    print(f"\nFound {len(routes)} routes:\n")
    for i, route in enumerate(routes, 1):
        print(f"  Route {i} - {route['label']}")
        print(f"    Distance  : {route['distance_km']} km")
        print(f"    Flight Time : {route['flight_time']}")
        print(f"    FMS Path  : {route['fms']}")
        print()

    output_path = f"output/{origin}_{destination}_routes.html"
    render_map(graph, routes, origin, destination, output_path)

    webbrowser.open(f"file://{os.path.abspath(output_path)}")


if __name__ == "__main__":
    main()