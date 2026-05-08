"""
Builds a directed graph that represents the Buenos Aires Subte network.

Each adjacent station is connected by two directed edges (one per direction),
because transfer weights depend on the destination line's train frequency.
"""

import pandas as pd
import networkx as nx

from dependencies import frequencies as fr


def _add_line_edges(stations: dict, weights: dict, lines: list, g: nx.DiGraph):
    """
    Add edges between adjacent stations on the same line.

    A constant `door_time` (10 seconds) is added to every edge to model the
    time the train spends opening and closing doors at each stop.
    """
    door_time = 10 / 3600  # 10 seconds expressed in hours

    for line in lines:
        line_stations = stations[line]
        line_weights = weights[line]
        for i in range(len(line_weights)):
            edge_weight = line_weights[i] + door_time
            g.add_edge(line_stations[i], line_stations[i + 1], weight=edge_weight)
            g.add_edge(line_stations[i + 1], line_stations[i], weight=edge_weight)


def build_graph(time: str, weekday: str, reduced_mobility: bool, df_freq) -> nx.DiGraph:
    """
    Build a DiGraph of the subte network for a given time/day/accessibility setting.

    Parameters
    ----------
    time : str
        Time of day in "HH:MM:SS" format.
    weekday : str
        English weekday name ("Monday", "Tuesday", ...).
    reduced_mobility : bool
        If True, transfers that are not wheelchair-accessible receive a
        prohibitive penalty so A* will avoid them when possible.
    df_freq : pandas.DataFrame
        DataFrame loaded from the GTFS frequencies file.
    """
    accessibility_penalty = 1 if reduced_mobility else 0

    f_a, f_b, f_c, f_d, f_e = fr.frequencies(pd.Timedelta(time), weekday, df_freq)

    g = nx.DiGraph()

    stations = {
        "A": ["Plaza de Mayo", "Perú", "Piedras", "Lima", "Sáenz Peña",
              "Congreso", "Pasco", "Alberti"],
        "B": ["Leandro N.Alem", "Florida", "Carlos Pellegrini", "Uruguay",
              "Callao_B", "Pasteur"],
        "C": ["Retiro", "General San Martín", "Lavalle", "Diagonal Norte",
              "Avenida de Mayo", "Moreno", "Independencia_C", "San Juan",
              "Constitución"],
        "D": ["Catedral", "9 de Julio", "Tribunales", "Callao_D",
              "Facultad de Medicina"],
        "E": ["Bolívar", "Belgrano", "Independencia_E", "San José",
              "Entre Ríos", "Pichincha"],
    }

    # Travel time (in hours) between consecutive stations on the same line.
    edge_weights = {
        "A": [0.014654413, 0.018297234, 0.011985369, 0.018861927,
              0.023887816, 0.022512573, 0.01164468],
        "B": [0.017475505, 0.019061901, 0.022040978, 0.017176878, 0.024494032],
        "C": [0.023069997, 0.031544357, 0.014713261, 0.020144746,
              0.016730544, 0.025513785, 0.017659406, 0.027607455],
        "D": [0.029583892, 0.01709893, 0.039095496, 0.017387169],
        "E": [0.019663936, 0.025081151, 0.025647594, 0.020753763, 0.018593509],
    }

    lines = ["A", "B", "C", "D", "E"]

    _add_line_edges(stations=stations, weights=edge_weights, lines=lines, g=g)

    # ---------------------------------------------------------------
    # Transfers between lines.
    #
    # Base weight = walking time between platforms.
    # If the transfer is NOT wheelchair-accessible and reduced_mobility is on,
    # we add a 20-hour penalty so A* avoids it. If it is the only option, the
    # UI catches the resulting infeasible weight and shows a warning.
    # ---------------------------------------------------------------
    g.add_edge("Independencia_C", "Independencia_E",
               weight=0.033194444 + accessibility_penalty * 20 + f_e)
    g.add_edge("Independencia_E", "Independencia_C",
               weight=0.033194444 + accessibility_penalty * 20 + f_c)

    g.add_edge("Avenida de Mayo", "Lima",
               weight=0.045625 + accessibility_penalty * 20 + f_a)
    g.add_edge("Lima", "Avenida de Mayo",
               weight=0.045625 + accessibility_penalty * 20 + f_c)

    g.add_edge("Bolívar", "Catedral",
               weight=0.061111111 + accessibility_penalty * 20 + f_d)
    g.add_edge("Catedral", "Bolívar",
               weight=0.061111111 + accessibility_penalty * 20 + f_e)

    g.add_edge("Bolívar", "Perú",
               weight=0.042430556 + accessibility_penalty * 20 + f_a)
    g.add_edge("Perú", "Bolívar",
               weight=0.042430556 + accessibility_penalty * 20 + f_e)

    # Perú <-> Catedral is wheelchair-accessible: smaller penalty.
    g.add_edge("Perú", "Catedral",
               weight=0.041388889 + accessibility_penalty * 0.041388889 * 0.5 + f_d)
    g.add_edge("Catedral", "Perú",
               weight=0.041388889 + accessibility_penalty * 0.041388889 * 0.5 + f_a)

    g.add_edge("9 de Julio", "Carlos Pellegrini",
               weight=0.028333333 + accessibility_penalty * 20 + f_b)
    g.add_edge("Carlos Pellegrini", "9 de Julio",
               weight=0.028333333 + accessibility_penalty * 20 + f_d)

    g.add_edge("9 de Julio", "Diagonal Norte",
               weight=0.019583333 + accessibility_penalty * 20 + f_c)
    g.add_edge("Diagonal Norte", "9 de Julio",
               weight=0.019583333 + accessibility_penalty * 20 + f_d)

    g.add_edge("Diagonal Norte", "Carlos Pellegrini",
               weight=0.0675 + accessibility_penalty * 20 + f_b)
    g.add_edge("Carlos Pellegrini", "Diagonal Norte",
               weight=0.0675 + accessibility_penalty * 20 + f_c)

    return g


# Backwards-compatible aliases (Spanish names used in the original codebase).
generar_grafo = build_graph
