from math import atan2, cos, radians, sin, sqrt

import networkx as nx
import pandas as pd


class AirportGraph:
    def __init__(self):
        self.graph = nx.DiGraph()
        self.airports = {}

    def haversine(self, lat1: float, lon1: float, lat2: float, lon2: float) -> float:
        """Calculate real distance between two coordinates (km)"""
        R = 6371
        dlat = radians(lat2 - lat1)
        dlon = radians(lon2 - lon1)
        a = sin(dlat/2)**2 + cos(radians(lat1)) * cos(radians(lat2)) * sin(dlon/2)**2
        return round(R * 2 * atan2(sqrt(a), sqrt(1 - a)), 2)

    def load_airports(self, csv_path: str):
        """Load OpenFlights airports.dat file"""
        cols = ["id", "name", "city", "country", "iata", "icao",
                "lat", "lon", "alt", "tz", "dst", "tz_db", "type", "source"]
        df = pd.read_csv(csv_path, header=None, names=cols, na_values=["\\N"])

        df = df[df["iata"].notna() & (df["iata"] != "") & (df["iata"] != "\\N")]

        for _, row in df.iterrows():
            iata = str(row["iata"]).strip()
            try:
                self.graph.add_node(
                    iata,
                    name=row["name"],
                    city=row["city"],
                    country=row["country"],
                    lat=float(row["lat"]),
                    lon=float(row["lon"]),
                )
                self.airports[iata] = {
                    "name": row["name"],
                    "city": row["city"],
                    "country": row["country"],
                    "lat": float(row["lat"]),
                    "lon": float(row["lon"])
                }
            except (ValueError, TypeError):
                continue

        print(f"Loaded {len(self.airports)} airports.")

    def load_routes(self, routes_path: str):
        """Load OpenFlights routes.dat and add edges to graph"""
        cols = ["airline", "airline_id", "src", "src_id",
                "dst", "dst_id", "codeshare", "stops", "equipment"]
        df = pd.read_csv(routes_path, header=None, names=cols, na_values=["\\N"])

        added = 0
        for _, row in df.iterrows():
            src = str(row["src"]).strip()
            dst = str(row["dst"]).strip()

            if src in self.airports and dst in self.airports:
                src_info = self.airports[src]
                dst_info = self.airports[dst]
                distance = self.haversine(
                    src_info["lat"], src_info["lon"],
                    dst_info["lat"], dst_info["lon"]
                )
                equipment = str(row["equipment"]).strip() if pd.notna(row["equipment"]) else ""
                self.graph.add_edge(
                    src,
                    dst,
                    distance=distance,
                    stops=int(row["stops"]) if pd.notna(row["stops"]) else 0,
                    equipment=equipment,
                )
                added += 1

        print(f"Loaded {added} routes.")
        print(f"Graph: {self.graph.number_of_nodes()} nodes, {self.graph.number_of_edges()} edges")

    def get_airport_info(self, iata: str) -> dict:
        return self.airports.get(iata.upper(), None)
