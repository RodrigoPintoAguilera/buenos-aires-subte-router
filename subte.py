"""
Buenos Aires Subte route planner.

A PyQt5 desktop application that computes the optimal route between two
subway stations using the A* algorithm. Edge weights take into account
real travel times, line frequencies (depending on the day and hour),
station accessibility, and an estimated door-opening time at every stop.
"""

import os
import sys
from datetime import datetime

import folium
import networkx as nx
import pandas as pd
from PyQt5.QtCore import QDate, QTime, Qt, QUrl
from PyQt5.QtGui import QIcon
from PyQt5.QtWebEngineWidgets import QWebEngineView
from PyQt5.QtWidgets import (
    QApplication, QCalendarWidget, QCheckBox, QComboBox, QDateEdit,
    QHBoxLayout, QLabel, QListWidget, QListWidgetItem, QMessageBox,
    QPushButton, QTimeEdit, QVBoxLayout, QWidget,
)

from dependencies import graph as graph_builder


def resource_path(relative_path):
    """Return the absolute path to a bundled resource, both in dev and PyInstaller."""
    try:
        # When running from a PyInstaller bundle.
        base_path = sys._MEIPASS
    except AttributeError:
        base_path = os.path.abspath(".")
    return os.path.join(base_path, relative_path)


# ---------------------------------------------------------------------------
# Data files
# ---------------------------------------------------------------------------
heuristics_path = resource_path("data/heuristicas.xlsx")
heuristic_matrix = pd.read_excel(heuristics_path, index_col=0)

coordinates_path = resource_path("data/coordenadas.csv")
df_coord = pd.read_csv(coordinates_path)

frequencies_path = resource_path("data/frequencies.xlsx")
df_freq = pd.read_excel(frequencies_path)

# ---------------------------------------------------------------------------
# Image assets (forward-slash paths required for Qt stylesheets on Windows)
# ---------------------------------------------------------------------------
a_icon = resource_path("images/a.png")
b_icon = resource_path("images/b.png")
c_icon = resource_path("images/c.png")
d_icon = resource_path("images/d.png")
e_icon = resource_path("images/e.png")

app_icon_path = resource_path("images/subte.ico")

drop_down_icon = resource_path("images/drop-down.png").replace("\\", "/")
drop_up_icon = resource_path("images/drop-up.png").replace("\\", "/")  # was a copy/paste bug
search_icon = resource_path("images/search.png")
up_arrow_icon = resource_path("images/up-arrow.png").replace("\\", "/")
down_arrow_icon = resource_path("images/down-arrow.png").replace("\\", "/")
right_arrow_icon = resource_path("images/right-arrow.png").replace("\\", "/")
left_arrow_icon = resource_path("images/left-arrow.png").replace("\\", "/")
calendar_icon = resource_path("images/calendario.png").replace("\\", "/")
disabled_icon = resource_path("images/discapacitado.png")
check_icon = resource_path("images/check.png").replace("\\", "/")


# ---------------------------------------------------------------------------
# Station list with the icon of its line
# ---------------------------------------------------------------------------
stations = [
    ("Plaza de Mayo", a_icon),
    ("Perú", a_icon),
    ("Piedras", a_icon),
    ("Lima", a_icon),
    ("Sáenz Peña", a_icon),
    ("Congreso", a_icon),
    ("Pasco", a_icon),
    ("Alberti", a_icon),
    ("Leandro N.Alem", b_icon),
    ("Florida", b_icon),
    ("Carlos Pellegrini", b_icon),
    ("Uruguay", b_icon),
    ("Callao", b_icon),
    ("Pasteur", b_icon),
    ("Retiro", c_icon),
    ("General San Martín", c_icon),
    ("Lavalle", c_icon),
    ("Diagonal Norte", c_icon),
    ("Avenida de Mayo", c_icon),
    ("Moreno", c_icon),
    ("Independencia", c_icon),
    ("San Juan", c_icon),
    ("Constitución", c_icon),
    ("Catedral", d_icon),
    ("9 de Julio", d_icon),
    ("Tribunales", d_icon),
    ("Callao", d_icon),
    ("Facultad de Medicina", d_icon),
    ("Bolívar", e_icon),
    ("Belgrano", e_icon),
    ("Independencia", e_icon),
    ("San José", e_icon),
    ("Entre Ríos", e_icon),
    ("Pichincha", e_icon),
]


class SubteApp(QWidget):
    def __init__(self):
        super().__init__()
        self.init_ui()

    # ----- UI ---------------------------------------------------------------
    def init_ui(self):
        self.setWindowTitle("SUBTE")
        icon = QIcon(app_icon_path)
        pixmap = icon.pixmap(64, 64)
        self.setWindowIcon(QIcon(pixmap))
        self.setStyleSheet("background-color: #f7f7f7;")
        self.showMaximized()
        self.setWindowFlags(Qt.WindowCloseButtonHint | Qt.Window)

        main_layout = QVBoxLayout()
        main_layout.setContentsMargins(10, 10, 10, 10)

        title = QLabel("SUBTE", self)
        title.setStyleSheet(
            "font-size: 42px; font-weight: bold; color: #a9bddf;"
            " text-align: center; float:left;"
        )
        main_layout.addWidget(title, alignment=Qt.AlignLeft)

        # Search bar (origin/destination + button) -----------------------
        search_bar_layout = QHBoxLayout()
        self.search_bar_widget = QWidget(self)
        self.search_bar_widget.setLayout(search_bar_layout)

        bar_layout = QHBoxLayout()
        bar_widget = QWidget(self)
        bar_widget.setLayout(bar_layout)
        bar_widget.setFixedSize(1000, 80)
        bar_widget.setContentsMargins(20, 10, 20, 10)
        bar_widget.setStyleSheet(
            "background-color: #fff;"
            "border-radius: 40px;"
            "height: 60px;"
            "border: 2px solid #888;"
        )

        # Origin combo box
        self.origin_cb = QComboBox(self)
        self.origin_cb.addItem("Select origin")
        for name, icon_path in stations:
            line = os.path.splitext(os.path.basename(icon_path))[0]
            self.origin_cb.addItem(QIcon(icon_path), name)
            self.origin_cb.setItemData(self.origin_cb.count() - 1, line, Qt.UserRole)
        self.origin_cb.setCurrentIndex(0)
        self.origin_cb.setItemData(0, Qt.ItemIsEnabled, Qt.UserRole)
        self.origin_cb.setEditable(False)
        self.origin_cb.setFixedSize(400, 40)
        self.origin_cb.setStyleSheet(self._combo_style())
        bar_layout.addWidget(self.origin_cb)

        # Destination combo box
        self.destination_cb = QComboBox(self)
        self.destination_cb.addItem("Select destination")
        for name, icon_path in stations:
            line = os.path.splitext(os.path.basename(icon_path))[0]
            self.destination_cb.addItem(QIcon(icon_path), name)
            self.destination_cb.setItemData(
                self.destination_cb.count() - 1, line, Qt.UserRole
            )
        self.destination_cb.setCurrentIndex(0)
        self.destination_cb.setItemData(0, Qt.ItemIsEnabled, Qt.UserRole)
        self.destination_cb.setEditable(False)
        self.destination_cb.setFixedSize(400, 40)
        self.destination_cb.setStyleSheet(self._combo_style())
        bar_layout.addWidget(self.destination_cb)

        # Search button
        search_btn = QPushButton("Search", self)
        search_btn.setIcon(QIcon(search_icon))
        search_btn.setIconSize(search_btn.sizeHint())
        search_btn.setFixedSize(110, 40)
        search_btn.setStyleSheet(
            """
            QPushButton {
                padding: 5px 15px;
                border: 1px solid #ccc;
                border-radius: 20px;
                height: 40px;
                background-color: #a9bddf;
                color: #333;
                width: 80px;
            }
            QPushButton:hover {
                border: 1px solid #203d6e;
                background-color: #a9bddf;
            }
            QPushButton:pressed {
                background-color: #a9bddf;
            }
            """
        )
        search_btn.clicked.connect(self.compute_route)
        bar_layout.addWidget(search_btn)

        search_bar_layout.addWidget(bar_widget, alignment=Qt.AlignHCenter)

        # Result label (hidden until the user searches)
        self.result_label = QLabel(self)
        self.result_label.setFixedSize(300, 80)
        self.result_label.hide()
        search_bar_layout.addWidget(self.result_label, alignment=Qt.AlignRight)

        main_layout.addWidget(self.search_bar_widget, alignment=Qt.AlignHCenter)

        # Options row (time + date + reduced mobility) -------------------
        options_layout = QHBoxLayout()
        options_widget = QWidget(self)
        options_widget.setLayout(options_layout)
        options_widget.setFixedSize(700, 70)

        # Time selector
        time_layout = QHBoxLayout()
        time_widget = QWidget(self)
        time_widget.setLayout(time_layout)
        time_widget.setFixedSize(150, 50)

        time_layout.addWidget(QLabel("Time:", self))
        self.time_picker = QTimeEdit(self)
        self.time_picker.setTime(QTime.currentTime())
        self.time_picker.setFixedSize(90, 25)
        self.time_picker.setStyleSheet(self._time_edit_style())
        time_layout.addWidget(self.time_picker)
        options_layout.addWidget(time_widget, alignment=Qt.AlignHCenter)

        # Date selector
        date_layout = QHBoxLayout()
        date_widget = QWidget(self)
        date_widget.setLayout(date_layout)
        date_widget.setFixedSize(170, 50)

        date_layout.addWidget(QLabel("Date:", self))
        self.date_picker = QDateEdit(self)
        self.date_picker.setDisplayFormat("dd/MM/yyyy")
        self.date_picker.setDate(QDate.currentDate())
        self.date_picker.setFixedSize(110, 25)
        self.date_picker.setCalendarPopup(True)

        calendar = QCalendarWidget(self)
        calendar.setStyleSheet(self._calendar_style())
        self.date_picker.setCalendarWidget(calendar)
        self.date_picker.setStyleSheet(self._date_edit_style())
        date_layout.addWidget(self.date_picker)
        options_layout.addWidget(date_widget, alignment=Qt.AlignHCenter)

        # Reduced-mobility checkbox
        accessibility_layout = QHBoxLayout()
        accessibility_widget = QWidget(self)
        accessibility_widget.setLayout(accessibility_layout)
        accessibility_widget.setContentsMargins(0, 0, 0, 0)
        accessibility_widget.setFixedSize(90, 60)

        self.accessibility_cb = QCheckBox(self)
        self.accessibility_cb.setIcon(QIcon(disabled_icon))
        self.accessibility_cb.setIconSize(self.accessibility_cb.sizeHint())
        self.accessibility_cb.setFixedSize(90, 40)
        self.accessibility_cb.setStyleSheet(self._checkbox_style())
        accessibility_layout.addWidget(self.accessibility_cb)
        options_layout.addWidget(accessibility_widget, alignment=Qt.AlignHCenter)

        main_layout.addWidget(options_widget, alignment=Qt.AlignHCenter)

        # Route + map area -----------------------------------------------
        route_layout = QHBoxLayout()
        route_widget = QWidget(self)
        route_widget.setLayout(route_layout)
        route_widget.setFixedSize(1800, 700)
        route_widget.setContentsMargins(0, 0, 0, 30)

        # Station list (hidden until first search)
        stations_layout = QVBoxLayout()
        self.stations_widget = QWidget(self)
        self.stations_widget.setLayout(stations_layout)
        self.stations_widget.hide()

        self.stations_list = QListWidget(self)
        self.stations_list.addItem("Route:")
        stations_layout.addWidget(self.stations_list)
        route_layout.addWidget(self.stations_widget)

        # Map widget
        map_layout = QHBoxLayout()
        self.map_widget = QWidget(self)
        self.map_widget.setLayout(map_layout)
        self.map_widget.setFixedSize(1780, 680)
        self.map_widget.setStyleSheet(
            "QWidget {"
            "background-color: #efe8cf;"
            "border: 5px double #aaa;"
            "padding: 20px;"
            "margin: 5px;"
            "}"
        )

        self.web_view = QWebEngineView(self)
        self.web_view.setFixedSize(1740, 640)
        self.render_base_map()

        map_layout.addWidget(self.web_view)
        route_layout.addWidget(self.map_widget)
        main_layout.addWidget(route_widget, alignment=Qt.AlignHCenter)
        main_layout.addStretch(1)

        self.setLayout(main_layout)

    # ----- Map --------------------------------------------------------------
    def _line_color_map(self):
        return {
            "A": "lightblue",
            "B": "red",
            "C": "darkblue",
            "D": "green",
            "E": "purple",
        }

    def render_base_map(self):
        """Render the static map with every station and line."""
        m = folium.Map(location=[-34.609111, -58.382083], zoom_start=14)
        line_colors = self._line_color_map()

        # Markers
        for line, group_df in df_coord.groupby("ESTACION"):
            marker_color = "darkpurple" if line == "E" else line_colors.get(line, "gray")
            for _, row in group_df.iterrows():
                folium.Marker(
                    location=[row["LATITUD"], row["LONGITUD"]],
                    popup=row["PARADA"],
                    icon=folium.Icon(color=marker_color, icon="fa-subway", prefix="fa"),
                ).add_to(m)

        # Polylines
        for line, group_df in df_coord.groupby("ESTACION"):
            color = line_colors.get(line, "gray")
            if len(group_df) > 1:
                points = group_df[["LATITUD", "LONGITUD"]].values.tolist()
                folium.PolyLine(points, color=color, weight=3, opacity=0.8).add_to(m)

        map_path = "map_base.html"
        m.save(map_path)
        self.web_view.setUrl(QUrl.fromLocalFile(os.path.abspath(map_path)))

    def render_route_on_map(self, node_names):
        """Redraw the map with the computed route highlighted in blue."""
        map_path = "map_base.html"

        try:
            m = folium.Map(location=[-34.609111, -58.382083], zoom_start=14)
            line_colors = self._line_color_map()

            for line, group_df in df_coord.groupby("ESTACION"):
                marker_color = (
                    "darkpurple" if line == "E" else line_colors.get(line, "gray")
                )
                for _, row in group_df.iterrows():
                    folium.Marker(
                        location=[row["LATITUD"], row["LONGITUD"]],
                        popup=row["PARADA"],
                        icon=folium.Icon(
                            color=marker_color, icon="fa-subway", prefix="fa"
                        ),
                    ).add_to(m)

            for line, group_df in df_coord.groupby("ESTACION"):
                color = line_colors.get(line, "gray")
                if len(group_df) > 1:
                    points = group_df[["LATITUD", "LONGITUD"]].values.tolist()
                    folium.PolyLine(points, color=color, weight=3, opacity=0.8).add_to(m)

            # Plot the route. The coordinates CSV uses the same suffixed
            # node names as the graph (Callao_B, Independencia_C, ...), so a
            # direct lookup works.
            route_points = []
            for node in node_names:
                matches = df_coord[df_coord["PARADA"] == node]
                if matches.empty:
                    continue
                row = matches.iloc[0]
                route_points.append([row["LATITUD"], row["LONGITUD"]])

            if route_points:
                folium.PolyLine(
                    route_points, color="blue", weight=8, opacity=1
                ).add_to(m)

            m.save(map_path)
            self.web_view.setUrl(QUrl.fromLocalFile(os.path.abspath(map_path)))

        except Exception as exc:
            print(f"Could not update the map: {exc}")
            QMessageBox.critical(self, "Error", "The map could not be updated.")

    # ----- Route computation -----------------------------------------------
    def compute_route(self):
        """Run A* on the dynamically built graph and update the UI."""
        origin = self.origin_cb.currentText()
        destination = self.destination_cb.currentText()
        origin_idx = self.origin_cb.currentIndex()
        destination_idx = self.destination_cb.currentIndex()
        origin_line = self.origin_cb.itemData(origin_idx, Qt.UserRole)
        destination_line = self.destination_cb.itemData(destination_idx, Qt.UserRole)
        time_str = self.time_picker.time().toString("HH:mm")
        date_str = self.date_picker.date().toString("dd-MM-yyyy")
        date_obj = datetime.strptime(date_str, "%d-%m-%Y")
        weekday = date_obj.strftime("%A")
        reduced_mobility = self.accessibility_cb.isChecked()

        # Validate selection
        if origin == "Select origin" or destination == "Select destination":
            QMessageBox.critical(
                self, "Error", "You must select both an origin and a destination."
            )
            return

        if (
            f"{origin}_{origin_line.upper()}"
            == f"{destination}_{destination_line.upper()}"
        ):
            QMessageBox.critical(
                self, "Error", "Origin and destination must be different."
            )
            return

        # Service-hours check
        time_int = int(time_str.replace(":", ""))
        if weekday == "Sunday":
            if not (800 <= time_int < 2200):
                QMessageBox.critical(
                    self, "Notice",
                    "Sunday service runs between 08:00 and 21:59.",
                )
                return
        elif weekday == "Saturday":
            if not (600 <= time_int < 2300):
                QMessageBox.critical(
                    self, "Notice",
                    "Saturday service runs between 06:00 and 22:59.",
                )
                return
        else:
            if not (530 <= time_int < 2300):
                QMessageBox.critical(
                    self, "Notice",
                    "Weekday service runs between 05:30 and 22:59.",
                )
                return

        # Disambiguate stations that share a name on different lines.
        origin = self._disambiguate(origin, origin_line)
        destination = self._disambiguate(destination, destination_line)

        graph = graph_builder.build_graph(
            f"{time_str}:00", weekday, reduced_mobility, df_freq
        )

        def heuristic(current, target):
            """Return the heuristic value h(n) between `current` and `target`."""
            if current == target:
                return 0
            if current in graph.nodes and (current, target) in heuristic_matrix:
                return heuristic_matrix[(current, target)]
            return 0

        path = nx.astar_path(
            graph, origin, destination, heuristic=heuristic, weight="weight"
        )
        cost = nx.astar_path_length(
            graph, origin, destination, heuristic=heuristic, weight="weight"
        )

        # If the only available route requires a non-accessible transfer,
        # the cost will exceed our 20-hour penalty threshold.
        if cost > 10:
            QMessageBox.critical(
                self, "Notice",
                "No wheelchair-accessible route is available between these stations.",
            )
            return

        minutes = int(cost * 60)
        self.result_label.setText(f"Estimated time: {minutes} min.")
        self.result_label.setStyleSheet(
            """
            QLabel {
                font-family: Arial, sans-serif;
                font-size: 16px;
                font-weight: bold;
                color: #333;
                background-color: transparent;
                padding: 10px;
                text-align: center;
                line-height: 1.5;
            }
            """
        )
        self.result_label.show()

        self.search_bar_widget.setFixedSize(1700, 90)
        self.search_bar_widget.setContentsMargins(340, 0, 0, 70)

        self.render_route_on_map(path)

        # Refresh the route list in the side panel.
        self.stations_list.clear()
        self.stations_list.addItem("Route:")
        for node in path:
            list_item = self._build_route_item(node)
            if list_item is not None:
                self.stations_list.addItem(list_item)

        self.stations_widget.setFixedSize(210, 680)
        self.stations_list.setStyleSheet(
            """
            QListWidget {
                padding: 1px 3px;
                border: 2px solid #ccc;
                background-color: #fff;
            }
            QListWidget::item {
                color: #333;
                padding: 4px 0;
                border-radius: 2px;
            }
            QListWidget::item::hover {
                background-color: transparent;
                border: 1 px solid #ccc;
            }
            QListWidget::item::focus {
                background-color: transparent;
                border: 1 px solid #ccc;
            }
            """
        )
        self.map_widget.setFixedSize(1500, 680)
        self.web_view.setFixedSize(1460, 640)
        self.stations_widget.show()

    # ----- Helpers ----------------------------------------------------------
    @staticmethod
    def _disambiguate(name, line):
        """Map UI name + line to the suffixed node name used inside the graph."""
        line_upper = (line or "").upper()
        suffixed = f"{name}_{line_upper}"
        if suffixed in {"Callao_B", "Callao_D", "Independencia_C", "Independencia_E"}:
            return suffixed
        return name

    def _build_route_item(self, node):
        """Build a QListWidgetItem for a node, mapping suffixed names back to base ones."""
        if node == "Independencia_C":
            item = QListWidgetItem("Independencia")
            item.setIcon(QIcon(c_icon))
            return item
        if node == "Independencia_E":
            item = QListWidgetItem("Independencia")
            item.setIcon(QIcon(e_icon))
            return item
        if node == "Callao_B":
            item = QListWidgetItem("Callao")
            item.setIcon(QIcon(b_icon))
            return item
        if node == "Callao_D":
            item = QListWidgetItem("Callao")
            item.setIcon(QIcon(d_icon))
            return item
        for name, icon_path in stations:
            if node == name:
                item = QListWidgetItem(name)
                item.setIcon(QIcon(icon_path))
                return item
        return None

    # ----- Stylesheets ------------------------------------------------------
    def _combo_style(self):
        return f"""
            QComboBox {{
                padding: 5px 15px;
                border: 1px solid #ccc;
                border-radius: 20px;
                background: #fff;
                color: #333;
                font-size: 16px;
            }}
            QComboBox::drop-down {{
                margin-right: 15px;
                border: none;
                border-radius: 20px;
                background: transparent;
                width: 0px;
            }}
            QComboBox::down-arrow {{
                image: url({drop_down_icon});
                width: 18px;
                height: 18px;
            }}
            QComboBox:hover {{
                background-color: #d7d7d7;
            }}
            QComboBox:focus {{
                border: 2px solid #ccc;
            }}
            QComboBox::down-arrow:open {{
                image: url({drop_up_icon});
            }}
            QComboBox QAbstractItemView {{
                padding: 10px 15px;
                border: 1px solid #4C566A;
                border-radius: 2px;
                background-color: #fff;
                color: #333;
                selection-background-color: #d7d7d7;
                selection-color: #111;
                min-height: 200px;
            }}
        """

    def _time_edit_style(self):
        return f"""
            QTimeEdit {{
                background-color: transparent;
                color: #333;
                font-size: 14px;
                font-family: Arial;
                border: none;
                border-bottom: 2px solid #ccc;
                padding: 5px 10px;
                selection-background-color: #d7d7d7;
                selection-color: #333;
            }}
            QTimeEdit::drop-down {{
                width: 25px;
                border: none;
                background-color: transparent;
            }}
            QTimeEdit::up-button,
            QTimeEdit::down-button {{
                background-color: transparent;
                border: none;
            }}
            QTimeEdit::up-button {{ image: url({up_arrow_icon}); }}
            QTimeEdit::down-button {{ image: url({down_arrow_icon}); }}
            QTimeEdit:focus,
            QTimeEdit:hover {{
                border: none;
                border-bottom: 2px solid #203d6e;
                background-color: transparent;
            }}
        """

    def _date_edit_style(self):
        return f"""
            QDateEdit {{
                background-color: transparent;
                color: #333;
                font-size: 14px;
                font-family: Arial;
                border: none;
                border-bottom: 2px solid #ccc;
                padding: 5px 10px;
                selection-background-color: #d7d7d7;
                selection-color: #111;
            }}
            QDateEdit::drop-down {{
                border: none;
                background-color: transparent;
                width: 18px;
                image: url({calendar_icon});
            }}
            QDateEdit::drop-down:hover {{ background-color: transparent; }}
            QDateEdit:hover {{
                border: none;
                border-bottom: 2px solid #203d6e;
                background-color: transparent;
            }}
        """

    def _calendar_style(self):
        return f"""
            QCalendarWidget QToolButton {{
                height: 20px;
                width: 80px;
                color: #555;
                font-size: 14px;
                icon-size: 18px, 18px;
                background-color: #ccc;
            }}
            QCalendarWidget QMenu {{
                width: 100px;
                left: 15px;
                color: #555;
                font-size: 12px;
                background-color: #f1f1f1;
            }}
            QCalendarWidget QSpinBox {{
                width: 35px;
                font-size: 14px;
                color: #555;
                background-color: #ccc;
                selection-background-color: #d7d7d7;
                selection-color: #333;
            }}
            QCalendarWidget QSpinBox::up-button {{
                subcontrol-origin: border; subcontrol-position: top right;
                width: 20px; height: 10px; border: none;
            }}
            QCalendarWidget QSpinBox::down-button {{
                subcontrol-origin: border; subcontrol-position: bottom right;
                width: 20px; height: 10px; border: none;
            }}
            QCalendarWidget QSpinBox::up-arrow {{
                width: 10px; height: 10px;
                image: url({up_arrow_icon}); margin-top: 5px;
            }}
            QCalendarWidget QSpinBox::down-arrow {{
                width: 10px; height: 10px;
                image: url({down_arrow_icon}); margin-bottom: 5px;
            }}
            QCalendarWidget QWidget {{
                alternate-background-color: #ddd;
                border: 1px solid #ccc;
            }}
            QCalendarWidget QAbstractItemView:enabled {{
                font-size: 14px;
                color: #333;
                background-color: #f1f1f1;
                selection-background-color: #a9bddf;
                selection-color: #333;
            }}
            QCalendarWidget QWidget#qt_calendar_navigationbar {{
                background-color: #ccc;
            }}
            QCalendarWidget QAbstractItemView:disabled {{ color: #c9c9c9; }}
            QCalendarWidget QWidget#qt_calendar_nextmonth {{
                qproperty-icon: url({right_arrow_icon});
                width: 10px; height: 10px; margin-right: 7px;
            }}
            QCalendarWidget QWidget#qt_calendar_prevmonth {{
                qproperty-icon: url({left_arrow_icon});
                width: 10px; height: 10px; margin-left: 7px;
            }}
            QCalendarWidget QWidget#qt_calendar_monthbutton {{ width: 100px; }}
        """

    def _checkbox_style(self):
        return f"""
            QCheckBox {{
                font: 14px Arial;
                color: #333;
                padding: 5px;
                margin: 0px 5px 5px 20px;
                background-color: transparent;
                border: none;
                border-radius: 5px;
                width: 18px;
                height: 18px;
            }}
            QCheckBox::indicator {{
                width: 18px;
                height: 18px;
                border: 1.25px solid #ccc;
                border-radius: 5px;
                background-color: #fff;
            }}
            QCheckBox::indicator:checked {{
                width: 14px;
                height: 14px;
                background-color: #a9bddf;
                border: 1.25px solid #203d6e;
                image: url({check_icon});
                padding: 2px;
            }}
            QCheckBox::indicator:unchecked {{
                background-color: #fff;
                border: 1.25px solid #ccc;
            }}
            QCheckBox::indicator:indeterminate {{
                background-color: transparent;
                border: none;
            }}
            QCheckBox:hover {{ background-color: transparent; }}
            QCheckBox:focus {{ border: none; }}
            QCheckBox:disabled {{
                color: #aaa;
                background-color: #f8f8f8;
            }}
        """


def main():
    app = QApplication(sys.argv)
    window = SubteApp()
    window.show()
    sys.exit(app.exec_())


if __name__ == "__main__":
    main()
