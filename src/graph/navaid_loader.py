import pandas as pd
import math


def load_navaids(csv_path: str) -> list:
    """Load real navaids from OurAirports navaids.csv"""
    df = pd.read_csv(csv_path, low_memory=False)
    df = df[df["ident"].notna() & df["latitude_deg"].notna() & df["longitude_deg"].notna()]

    # Keep only useful navaid types for en-route navigation
    valid_types = {"VOR", "VOR-DME", "VORTAC", "DME", "NDB", "NDB-DME", "WAYPOINT"}
    df = df[df["type"].isin(valid_types)]

    navaids = []
    for _, row in df.iterrows():
        navaids.append({
            "ident": str(row["ident"]).strip().upper(),
            "name": str(row["name"]).strip(),
            "type": str(row["type"]).strip(),
            "lat": float(row["latitude_deg"]),
            "lon": float(row["longitude_deg"])
        })

    print(f"Loaded {len(navaids)} navaids.")
    return navaids


def point_to_segment_distance(px, py, ax, ay, bx, by) -> float:
    """Perpendicular distance from point P to line segment AB."""
    dx, dy = bx - ax, by - ay
    if dx == 0 and dy == 0:
        return math.sqrt((px - ax)**2 + (py - ay)**2)
    t = max(0, min(1, ((px - ax) * dx + (py - ay) * dy) / (dx**2 + dy**2)))
    closest_x = ax + t * dx
    closest_y = ay + t * dy
    return math.sqrt((px - closest_x)**2 + (py - closest_y)**2)


def find_navaids_along_route(navaids: list, lat1: float, lon1: float, lat2: float, lon2: float, max_deviation_deg: float = 2.5, max_count: int = 6) -> list:
    """
    Find real navaids geographically close to the straight line between two points.
    Returns them ordered from origin to destination.
    """
    candidates = []
    for nav in navaids:
        dist = point_to_segment_distance(nav["lat"], nav["lon"], lat1, lon1, lat2, lon2)
        if dist <= max_deviation_deg:
            # Progress along route (0 = origin, 1 = destination)
            dx, dy = lat2 - lat1, lon2 - lon1
            length_sq = dx**2 + dy**2
            if length_sq == 0:
                continue
            t = ((nav["lat"] - lat1) * dx + (nav["lon"] - lon1) * dy) / length_sq
            if 0.05 < t < 0.95:  # exclude navaids too close to endpoints
                candidates.append((t, dist, nav))

    # Sort by position along route, pick closest ones spread evenly
    candidates.sort(key=lambda x: x[0])

    # Pick evenly spaced navaids to avoid clustering
    if len(candidates) <= max_count:
        return [c[2] for c in candidates]

    step = len(candidates) / max_count
    picked = []
    for i in range(max_count):
        idx = int(i * step)
        picked.append(candidates[idx][2])
    return picked