# Buenos Aires Subte Route Planner

A desktop application that computes the optimal route between two stations of
the Buenos Aires Subte (subway) network using the **A\*** search algorithm.
Edge weights take into account real travel times between stations, line
frequencies that vary with the day of the week and the time of day, an
estimated door-opening time at every stop, and station accessibility for
passengers with reduced mobility.

The app is built with **PyQt5** and embeds a **Folium** map that shows the
network and highlights the computed route.

> **Origin of this project.** This started as a coursework assignment carried
> out by a small team. The version published here has been reorganised,
> translated into English and bug-fixed; credit for the original idea and data
> work is shared with that team.

---

## Features

- A\* shortest-path search with an admissible heuristic based on great-circle
  distance between stations divided by the average network speed.
- Time-aware edge weights: train frequency depends on weekday and hour,
  taken from the official GTFS feed published by Buenos Aires Data.
- Station-name disambiguation for stops that exist on more than one line
  (Callao on lines B and D, Independencia on lines C and E).
- Accessibility mode that penalises non-wheelchair-accessible transfers and
  surfaces a warning when no accessible route exists.
- Service-hours validation per weekday.
- Interactive Folium map embedded in the Qt window.

## Network covered

Five lines, 34 stations:

| Line | Color      | Stations |
|------|------------|----------|
| A    | Light blue | Plaza de Mayo · Perú · Piedras · Lima · Sáenz Peña · Congreso · Pasco · Alberti |
| B    | Red        | Leandro N.Alem · Florida · Carlos Pellegrini · Uruguay · Callao · Pasteur |
| C    | Dark blue  | Retiro · General San Martín · Lavalle · Diagonal Norte · Avenida de Mayo · Moreno · Independencia · San Juan · Constitución |
| D    | Green      | Catedral · 9 de Julio · Tribunales · Callao · Facultad de Medicina |
| E    | Purple     | Bolívar · Belgrano · Independencia · San José · Entre Ríos · Pichincha |

---

## Project layout

```
.
├── subte.py                 # Qt application entry point
├── dependencies/
│   ├── __init__.py
│   ├── graph.py             # Builds the DiGraph used by A*
│   └── frequencies.py       # Train-frequency lookup by line/day/hour
├── data/
│   ├── coordenadas.csv      # Station name + (lat, lon) + line
│   ├── heuristicas.xlsx     # Precomputed h(n) matrix between every pair
│   └── frequencies.xlsx     # GTFS-derived frequency table
├── images/                  # UI icons and line emblems
├── docs/
│   └── memoria.md           # Detailed write-up (data prep, modelling, UI)
├── requirements.txt
├── .gitignore
└── README.md
```

---

## Installation

Python 3.9+ is recommended.

```bash
git clone <your-fork-url>
cd buenos-aires-subte-router

python -m venv .venv
# Linux/macOS
source .venv/bin/activate
# Windows (PowerShell)
.venv\Scripts\Activate.ps1

pip install -r requirements.txt
```

### Run the app

```bash
python subte.py
```

The first window opens maximised; pick an origin, a destination, optionally
adjust the date and time, toggle the reduced-mobility checkbox if needed, and
click **Search**.

---

## Building a standalone executable

```bash
pip install pyinstaller
pyinstaller --onefile --windowed --icon=images/subte.ico ^
  --add-data "images;images" ^
  --add-data "data;data" ^
  --add-data "dependencies;dependencies" ^
  subte.py
```

(Use `:` instead of `;` as the path separator on Linux/macOS.)

The resulting binary will be in `dist/`.

---

## How it works

### Heuristic `h(n)`

For every pair of stations the great-circle distance is computed with the
**Haversine** formula on their decimal coordinates and divided by the average
network speed (28 km/h). This is admissible because no real path can be faster
than the straight line at the maximum speed of the system.

### Edge weights `g(n)`

For pairs of adjacent stations on the same line, the real distance is divided
by the average speed of that specific line:

| Line | Avg. speed |
|------|-----------:|
| A    | 23 km/h    |
| B    | 27 km/h    |
| C    | 24 km/h    |
| D    | 24 km/h    |
| E    | 28 km/h    |

Four segments are not straight lines and use a midpoint correction:
`Callao – Tribunales (D)`, `Lavalle – General San Martín (C)`,
`San José – Independencia (E)` and `Independencia – Belgrano (E)`.

A constant 10-second "door time" is added to every edge to model the time
trains spend opening and closing doors at every stop.

### Transfers

Transfer edges add the corresponding line's current frequency on top of the
walking time between platforms. If reduced-mobility mode is on and the
transfer is not wheelchair-accessible, a 20-hour penalty is added so A\*
will avoid it; if the only feasible route still exceeds 10 hours, the UI
shows a clear "no accessible route" warning.

### Why a directed graph

Transfer cost depends on the frequency of the **destination** line, so
`C → E` and `E → C` carry different weights. This forces the use of a
`networkx.DiGraph` rather than an undirected graph.

---

## Data sources

- **Buenos Aires Data – Subte (GTFS)**: <https://data.buenosaires.gob.ar/dataset/subte-gtfs>
- **Wikipedia**: station coordinates
- **Emova accessibility map**: <https://emova.com.ar/index.php/accesibilidad>
- **GTFS reference**: <https://gtfs.org/es/documentation/schedule/reference/>

---

## License

Released under the MIT License — see [`LICENSE`](LICENSE).

## Author

**Rodrigo Pinto Aguilera**
