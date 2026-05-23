import math
import os

import folium

from src.graph.airport_graph import AirportGraph


def interpolate_arc(lat1, lon1, lat2, lon2, num_points=120, bulge_multiplier=1.0):
    """
    Generate a smooth arc between two points.
    bulge_multiplier separates multiple routes visually.
    """
    dlat = lat2 - lat1
    dlon = lon2 - lon1
    length = math.sqrt(dlat**2 + dlon**2)
    if length == 0:
        return [(lat1, lon1), (lat2, lon2)]

    perp_lat = -dlon / length
    perp_lon = dlat / length
    bulge = length * 0.15 * bulge_multiplier

    points = []
    for i in range(num_points + 1):
        t = i / num_points
        lat = lat1 + t * dlat
        lon = lon1 + t * dlon
        offset = math.sin(math.pi * t) * bulge
        points.append((lat + perp_lat * offset, lon + perp_lon * offset))
    return points


def place_navaid_on_arc(arc: list, navaid: dict) -> tuple:
    best = None
    best_dist = float("inf")
    for point in arc:
        dist = math.sqrt((point[0] - navaid["lat"])**2 + (point[1] - navaid["lon"])**2)
        if dist < best_dist:
            best_dist = dist
            best = point
    return best


def place_point_on_arc(arc: list, t: float) -> tuple:
    """Return arc point at fractional position t (0=origin, 1=destination)."""
    idx = int(t * (len(arc) - 1))
    idx = max(0, min(len(arc) - 1, idx))
    return arc[idx]


def generate_oceanic_fixes(arc: list, origin_lon: float, dest_lon: float) -> list:
    """
    Generate synthetic NAT-style oceanic waypoint dots along the arc
    for the oceanic portion of the route (roughly between lon -15 and -55).
    """
    fixes = []
    west = min(origin_lon, dest_lon)
    east = max(origin_lon, dest_lon)
    oceanic_west = max(west, -60)
    oceanic_east = min(east, -10)

    if oceanic_east <= oceanic_west:
        return fixes

    for frac in [0.2, 0.35, 0.5, 0.65, 0.8]:
        point = place_point_on_arc(arc, frac)
        lon = point[1]
        if oceanic_west <= lon <= oceanic_east:
            letter = chr(65 + int(frac * 20) % 26)
            number = int(abs(lon)) % 90
            fixes.append({
                "ident": f"{letter}{number:02d}",
                "name": "Oceanic Fix",
                "type": "WAYPOINT",
                "lat": point[0],
                "lon": point[1],
                "on_arc": point,
            })
    return fixes


def route_coordinates(graph: AirportGraph, path: list) -> list:
    return [(graph.airports[code]["lat"], graph.airports[code]["lon"]) for code in path]


def interpolate_route_path(coords: list, bulge_multiplier: float) -> list:
    if len(coords) < 2:
        return coords

    points = []
    for start, end in zip(coords, coords[1:]):
        leg = interpolate_arc(*start, *end, num_points=40, bulge_multiplier=bulge_multiplier)
        if points:
            leg = leg[1:]
        points.extend(leg)
    return points


def render_map(graph: AirportGraph, routes: list, origin: str, destination: str, output_path: str = "output/route_map.html"):
    origin_info = graph.airports[origin]
    dest_info = graph.airports[destination]

    center_lat = (origin_info["lat"] + dest_info["lat"]) / 2
    center_lon = (origin_info["lon"] + dest_info["lon"]) / 2

    m = folium.Map(location=[center_lat, center_lon], zoom_start=4, tiles="CartoDB positron")

    padding = 3
    m.fit_bounds([
        [min(origin_info["lat"], dest_info["lat"]) - padding, min(origin_info["lon"], dest_info["lon"]) - padding],
        [max(origin_info["lat"], dest_info["lat"]) + padding, max(origin_info["lon"], dest_info["lon"]) + padding],
    ])

    bulge_offsets = [1.0, 0.6]

    for i, route in enumerate(routes):
        bulge = bulge_offsets[i] if i < len(bulge_offsets) else 1.0
        arc = interpolate_route_path(route_coordinates(graph, route["path"]), bulge)

        folium.PolyLine(
            locations=arc,
            color=route["color"],
            weight=3,
            opacity=0.9,
            tooltip=f"{route['label']} | {route['distance_km']} km | {route['flight_time']} | {route['legs']} legs",
        ).add_to(m)

        for waypoint in route["path"][1:-1]:
            info = graph.airports[waypoint]
            folium.CircleMarker(
                location=(info["lat"], info["lon"]),
                radius=4,
                color=route["color"],
                fill=True,
                fill_color=route["color"],
                fill_opacity=0.8,
                tooltip=f"{waypoint} - {info['name']}",
            ).add_to(m)

        for nav in route.get("navaids", []):
            dot_pos = nav.get("on_arc") or place_navaid_on_arc(arc, nav)
            if dot_pos:
                folium.CircleMarker(
                    location=dot_pos,
                    radius=5,
                    color=route["color"],
                    fill=True,
                    fill_color="white",
                    fill_opacity=1.0,
                    tooltip=f"{nav['ident']} - {nav['name']} ({nav['type']})",
                ).add_to(m)
                folium.Marker(
                    location=dot_pos,
                    icon=folium.DivIcon(
                        html=f'<div style="font-family:monospace;font-size:10px;color:{route["color"]};white-space:nowrap;margin-top:-18px;margin-left:8px;">{nav["ident"]}</div>',
                        icon_size=(60, 20),
                        icon_anchor=(0, 0),
                    ),
                ).add_to(m)

        oceanic = generate_oceanic_fixes(arc, origin_info["lon"], dest_info["lon"])
        for fix in oceanic:
            dot_pos = fix["on_arc"]
            folium.CircleMarker(
                location=dot_pos,
                radius=4,
                color=route["color"],
                fill=True,
                fill_color="white",
                fill_opacity=1.0,
                tooltip=f"{fix['ident']} - NAT Oceanic Fix",
            ).add_to(m)
            folium.Marker(
                location=dot_pos,
                icon=folium.DivIcon(
                    html=f'<div style="font-family:monospace;font-size:10px;color:{route["color"]};white-space:nowrap;margin-top:-18px;margin-left:8px;">{fix["ident"]}</div>',
                    icon_size=(60, 20),
                    icon_anchor=(0, 0),
                ),
            ).add_to(m)

    folium.Marker(
        location=(origin_info["lat"], origin_info["lon"]),
        tooltip=f"{origin} - {origin_info['name']}",
        icon=folium.Icon(color="red", icon="plane", prefix="fa"),
    ).add_to(m)

    folium.Marker(
        location=(dest_info["lat"], dest_info["lon"]),
        tooltip=f"{destination} - {dest_info['name']}",
        icon=folium.Icon(color="darkblue", icon="plane", prefix="fa"),
    ).add_to(m)

    warning_html = """
    <div style="position: fixed; top: 20px; left: 50%; transform: translateX(-50%);
                z-index: 1000; background-color: #1a1a2e; color: #e0e0e0;
                padding: 10px 24px; border-radius: 8px; font-family: monospace;
                font-size: 13px; letter-spacing: 1px; border: 1px solid #444;
                box-shadow: 0 2px 10px rgba(0,0,0,0.4);">
        NOTICE &nbsp;|&nbsp; ALWAYS VERIFY CURRENT WEATHER AND NOTAMS BEFORE DEPARTURE
    </div>
    """
    m.get_root().html.add_child(folium.Element(warning_html))

    legend_html = """
    <div style="position: fixed; bottom: 40px; left: 40px; z-index: 1000;
                background-color: white; padding: 16px 20px; border-radius: 8px;
                border: 1px solid #ccc; font-family: monospace; font-size: 13px;
                box-shadow: 2px 2px 8px rgba(0,0,0,0.15); max-width: 420px;">
        <b style="font-size:14px;">Flight Routes</b><br><br>
    """
    for i, route in enumerate(routes, 1):
        legend_html += f"""
        <span style="color:{route['color']}; font-size:18px;">&#9632;</span>
        <b>Route {i} - {route['label']}</b><br>
        &nbsp;&nbsp;Distance &nbsp;: {route['distance_km']} km<br>
        &nbsp;&nbsp;Est. Time : {route['flight_time']}<br>
        &nbsp;&nbsp;Fuel Est. : {route['estimated_fuel_kg']} kg<br>
        &nbsp;&nbsp;Legs &nbsp;&nbsp;&nbsp;&nbsp;&nbsp;: {route['legs']}<br>
        &nbsp;&nbsp;<span style="font-size:11px; color:#555;">{route['fms']}</span><br><br>
        """
    legend_html += "</div>"
    m.get_root().html.add_child(folium.Element(legend_html))

    os.makedirs(os.path.dirname(output_path), exist_ok=True)
    m.save(output_path)
    print(f"Map saved: {output_path}")
