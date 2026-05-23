import unittest

from src.algorithms.route_finder import find_all_routes
from src.graph.airport_graph import AirportGraph


class RouteFinderTest(unittest.TestCase):
    def test_fuel_and_time_routes_can_prefer_different_paths(self):
        graph = AirportGraph()
        graph.airports = {
            "AAA": {"name": "Alpha", "city": "Alpha", "country": "AA", "lat": 0.0, "lon": 0.0},
            "BBB": {"name": "Bravo", "city": "Bravo", "country": "AA", "lat": 0.0, "lon": 10.0},
            "CCC": {"name": "Charlie", "city": "Charlie", "country": "AA", "lat": 0.0, "lon": 20.0},
            "DDD": {"name": "Delta", "city": "Delta", "country": "AA", "lat": 0.0, "lon": 30.0},
        }

        for code, data in graph.airports.items():
            graph.graph.add_node(code, **data)

        graph.graph.add_edge("AAA", "BBB", distance=1200, stops=0, equipment="")
        graph.graph.add_edge("BBB", "CCC", distance=1200, stops=0, equipment="")
        graph.graph.add_edge("CCC", "DDD", distance=1200, stops=0, equipment="")
        graph.graph.add_edge("AAA", "DDD", distance=3650, stops=0, equipment="")

        routes = find_all_routes(graph, "AAA", "DDD", [])

        self.assertEqual(["Fuel Efficient", "Time Efficient"], [route["label"] for route in routes])
        self.assertEqual(["AAA", "BBB", "CCC", "DDD"], routes[0]["path"])
        self.assertEqual(["AAA", "DDD"], routes[1]["path"])
        self.assertLess(routes[0]["estimated_fuel_kg"], routes[1]["estimated_fuel_kg"])
        self.assertLess(routes[1]["legs"], routes[0]["legs"])


if __name__ == "__main__":
    unittest.main()
