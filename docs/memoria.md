# Buenos Aires Subte Route Planner — Project Report

## Introduction

This project is a desktop application with a graphical user interface that
computes and displays the optimal route between two stations of the Buenos
Aires Subte (subway), restricted to the area shown on the network map used
in the original assignment.

The shortest path is computed with the **A\*** algorithm. Because the result
is expressed in time, the project addresses the following sub-problems:

- Computing an admissible heuristic between every pair of stations.
- Computing real travel times that take into account number and length of
  transfers, station accessibility, and line frequency at the requested
  time of day.
- Building a Python GUI for input and visualisation.
- Building an interactive map that includes every station in the model.

---

## Heuristic h(n)

Decimal-degree coordinates were taken from Wikipedia for every station. A
helper function applies the **Haversine formula** — the standard great-circle
formula on a sphere — to compute the distance between any pair of stations.

By group decision, all magnitudes are expressed in hours: every result of the
Haversine function is divided by the average speed across all the lines in
the modelled area, **28 km/h**. Two `pandas` DataFrames are produced — one
with distances in kilometres and one with travel times in hours, the latter
being the heuristic h(n) used by A\*.

This heuristic is admissible: no real subway path can be faster than the
straight-line distance travelled at the maximum line speed.

---

## Real travel times g(n)

Two cases are distinguished for adjacent stations on the same line:

1. **Straight segments on the network map.** The Haversine distance is used
   directly.
2. **Curved segments.** Four segments curve on the map and would be
   underestimated by the straight-line distance:

   - Callao – Tribunales (Line D)
   - Lavalle – General San Martín (Line C)
   - San José – Independencia (Line E)
   - Independencia – Belgrano (Line E)

   For these, an intermediate point on the actual track was estimated, and
   the real distance between the two stations is taken as the sum of the two
   sub-distances.

The resulting distances are then divided by the average speed of the
corresponding line, taken from public data:

| Line | Avg. speed |
|------|-----------:|
| A    | 23 km/h    |
| B    | 27 km/h    |
| C    | 24 km/h    |
| D    | 24 km/h    |
| E    | 28 km/h    |

A 10-second "door time" is added to every edge to account for time spent
opening and closing doors at every stop. The resulting per-edge time becomes
the weight of the graph edge between adjacent stations on the same line.

---

## Transfer data

Transfer information was downloaded from the **Buenos Aires Data – Subte:
GTFS** platform. The original `.txt` files were converted to `.xlsx` for
inspection and processing.

In the GTFS transfers table, stops are identified by an internal `stop_id`
which is mapped to a human-readable name through the `stops` file. After the
join, a clean DataFrame contains the names of the two stations involved in
each transfer plus the official transfer time.

---

## Frequencies

Train frequencies were obtained from the same GTFS feed. The original values
are intervals between trains expressed in seconds; they are converted to
hours so they can be added to the time-based edge weights without unit
conversion.

The `trip_id` column encodes:

- A leading **letter** identifying the line.
- A digit (**0** or **1**) for the direction.
- A trailing digit for the type of trip:
  - **1**: Monday to Friday.
  - **2**: Saturday.
  - **3**: Sunday.

Empirical observations on the data:

- Weekday frequencies vary by time band.
- Saturday and Sunday frequencies are constant within service hours.
- Frequencies are equal in both directions on a given line.

The implementation has one helper function per line. Each helper takes the
time of day, the weekday and the frequency DataFrame, and returns the
applicable frequency:

- **Saturday / Sunday:** a single cell per line.
- **Weekdays:** a list of `(start, end)` time bands; the helper returns the
  cell corresponding to the band containing the requested time.

A top-level `frequencies(time, day, df_freq)` function calls all five helpers
and returns the tuple of current frequencies for lines A, B, C, D, E.

---

## Graph construction

A **directed graph** (`networkx.DiGraph`) is used because the cost of a
transfer depends on the frequency of the destination line. `C → E` uses
line-E frequency; `E → C` uses line-C frequency. Each pair of adjacent
stations is therefore connected by two directed edges with the same base
travel time.

The graph is built in two passes:

1. **Edges within a line.** Weights are the precomputed travel times plus
   the 10-second door time.
2. **Transfer edges.** The base weight is the walking time between platforms.
   On top of that:
   - The **frequency** of the destination line is added.
   - If the user has enabled reduced-mobility mode and the transfer is **not
     wheelchair-accessible** (per the official accessibility map), a
     prohibitive penalty (20 hours) is added so A\* avoids it. If the only
     possible route still requires such a transfer, the UI catches the
     impossibly large total cost and surfaces a warning.

Stations that share a name on different lines (Callao on B/D, Independencia
on C/E) are stored as different nodes (`Callao_B`, `Callao_D`,
`Independencia_C`, `Independencia_E`) so transfer edges are explicit.

---

## Interactive map

The interactive map is built with **Folium** in two functions:

**`render_base_map`** generates the initial map of Buenos Aires, then:

1. Iterates over the coordinates DataFrame grouped by line, places one
   `folium.Marker` per station with a popup showing its name and an
   appropriate colour for the line.
2. Iterates again per line and connects consecutive stations with
   `folium.PolyLine`.
3. Saves the map to `map_base.html` and loads it into the embedded
   `QWebEngineView`.

**`render_route_on_map(path)`** rebuilds the same base layer and then
overlays a thick blue polyline along the stations of the computed path.
Suffixed node names (`Callao_B`, `Independencia_C`, …) are mapped back to
their bare station names before looking them up in the coordinates table.

---

## Graphical user interface

The interface is built with **PyQt5** and lives in a single class,
`SubteApp`, which owns the following methods:

1. `init_ui` — lays out every visible widget.
2. `render_base_map` — initial render of the Folium map.
3. `render_route_on_map` — overlays the computed path.
4. `compute_route` — runs A\* and pushes the result into the UI.

### Layout

The window is divided into:

- **Station selectors** — two combo boxes, each with line icons next to the
  station name.
- **Time and date** — a `QTimeEdit`, a `QDateEdit` with a styled
  `QCalendarWidget` popup.
- **Reduced-mobility checkbox** — toggles the wheelchair-accessibility
  penalty during graph construction.
- **Search button** — triggers `compute_route`.
- **Result panel** — estimated travel time in minutes.
- **Route list** — the sequence of stations of the computed path, each with
  its line icon.
- **Interactive map** — the embedded Folium view.

### `compute_route` flow

1. **Input gathering.** Read origin, destination, line metadata, time, date
   and the reduced-mobility flag.
2. **Validation.** Both stops must be selected, must be different, and the
   chosen time must fall inside the service hours for the chosen weekday.
3. **Disambiguation.** Stops with the same name on different lines are
   mapped to the appropriate suffixed node name (`Callao_B` vs `Callao_D`,
   `Independencia_C` vs `Independencia_E`).
4. **Graph build.** `dependencies.graph.build_graph(...)` returns a fresh
   `DiGraph` with weights computed for the requested time, weekday and
   accessibility setting.
5. **A\* search.** `networkx.astar_path` and `astar_path_length` use the
   precomputed h(n) matrix as the heuristic and edge `weight` attribute.
6. **Visual update.** The map is redrawn with the route highlighted, the
   route side panel is populated with one entry per station, and the
   estimated time is displayed in minutes.
7. **Accessibility fallback.** If the total cost exceeds the 20-hour
   penalty threshold (i.e. there is no wheelchair-accessible route), an
   error dialog is shown and the rest of the update is skipped.

### Visual style

CSS-like Qt stylesheets give the interface a modern look — soft colours,
rounded corners, custom dropdown arrows and calendar styling — to keep the
app intuitive and visually consistent.

---

## Bibliography

- Wikipedia — <https://wikipedia.org/>
- Buenos Aires Data — <https://data.buenosaires.gob.ar/>
- Buenos Aires Data, Subte: GTFS —
  <https://data.buenosaires.gob.ar/dataset/subte-gtfs>
- General Transit Feed Specification reference —
  <https://gtfs.org/es/documentation/schedule/reference/>
- Coordinate conversion — <https://geohack.toolforge.org/>
- Emova, accessible stations of the subte network —
  <https://emova.com.ar/index.php/accesibilidad>
