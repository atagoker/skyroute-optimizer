# SkyRoute Optimizer

SkyRoute Optimizer is a small flight route comparison project that explores two route styles between airports:

- **Fuel Efficient**: prefers shorter route distance and avoids very long legs where possible.
- **Time Efficient**: prefers lower elapsed time with fewer intermediate legs.

The app loads airport, route, and navaid data, calculates route options, prints a comparison in the terminal, and generates an interactive Folium HTML map.

## Important Disclaimer

This is a personal learning and spending-time project, not a real flight planning tool.

I am not a pilot, and I do not have access to professional aviation routing data, dispatch systems, current airway restrictions, current NOTAMs, weather, ATC constraints, official FMS databases, or certified turning-point/waypoint codes. Some waypoint, navaid, and oceanic fix information is approximate, synthetic, or selected from public datasets. Because of that, I cannot guarantee that any route, turning point, fuel estimate, flight-time estimate, or displayed FMS-style path is 100 percent accurate.

Always use certified aviation tools and professional flight planning sources for real-world aviation decisions.

## Features

- Compare fuel-efficient and time-efficient route options.
- Load airport and route data from local OpenFlights-style files.
- Load public navaid data from a local CSV file.
- Estimate distance, elapsed flight time, route directness, leg count, and fuel usage.
- Render route paths on an interactive map.
- Mark origin, destination, intermediate stops, navaids, and synthetic oceanic fixes where applicable.

## Project Structure

```text
skyroute-optimizer/
  data/
    airports.dat
    routes.dat
    navaids.csv
  output/
  src/
    algorithms/
      route_finder.py
    graph/
      airport_graph.py
      data_loader.py
      navaid_loader.py
    visualization/
      map_renderer.py
  tests/
    test_route_finder.py
  main.py
  requirements.txt
  README.md
```

## Requirements

- Python 3.10 or newer
- PowerShell or the VS Code terminal

Python packages:

```text
networkx
pandas
folium
```

## How To Run From VS Code

1. Open the `skyroute-optimizer` folder in VS Code.
2. Open the terminal in VS Code.
3. Run these commands:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
python main.py
```

If PowerShell blocks activation, run this in the same terminal:

```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
.\.venv\Scripts\Activate.ps1
```

Then run:

```powershell
python main.py
```

## Example

When prompted, enter IATA airport codes:

```text
Enter origin airport IATA code (e.g. IST): IST
Enter destination airport IATA code (e.g. JFK): JFK
```

The terminal will print route comparisons, then the app will save and open an HTML map from the `output/` folder.

## Running Tests

From the project folder:

```powershell
python -m unittest discover -s tests
```

## Updating GitHub

This project is already connected to:

```text
https://github.com/atagoker/skyroute-optimizer.git
```

To upload the current changes to GitHub from the VS Code terminal:

```powershell
git status
git add .
git commit -m "Improve route comparison and add README"
git push origin main
```

If Git asks you to sign in, follow the browser or terminal instructions from GitHub.

## Notes

- The `data/` files are ignored by Git in this project, so the public GitHub repo may not include the local airport, route, and navaid datasets.
- The `output/` folder is also ignored because generated HTML maps can be recreated by running the app.
- This project is for experimenting with route optimization concepts, graph algorithms, and map visualization.
