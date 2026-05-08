"""
Train frequency lookup for the Buenos Aires Subte network.

Each helper function receives the time of day, the day of the week and a
DataFrame with the GTFS frequency data. The main `frequencies` function
returns a tuple with the frequency (in hours) for every line at the given
moment, which is later used as additional weight on transfer edges.
"""

import pandas as pd


# Line A
def frequencies_A(time: pd.Timedelta, day: str, df_freq):
    if day == "Saturday":
        if pd.Timedelta("6:00:00") <= time < pd.Timedelta("23:30:00"):
            return df_freq.iloc[7, 3]
    elif day == "Sunday":
        if pd.Timedelta("8:00:00") <= time < pd.Timedelta("22:08:00"):
            return df_freq.iloc[8, 3]
    else:
        time_ranges = [
            (pd.Timedelta("5:30:00"), pd.Timedelta("6:26:00")),
            (pd.Timedelta("6:26:00"), pd.Timedelta("7:22:00")),
            (pd.Timedelta("7:22:00"), pd.Timedelta("10:07:00")),
            (pd.Timedelta("10:07:00"), pd.Timedelta("15:43:00")),
            (pd.Timedelta("15:43:00"), pd.Timedelta("19:23:00")),
            (pd.Timedelta("19:23:00"), pd.Timedelta("21:15:00")),
            (pd.Timedelta("21:15:00"), pd.Timedelta("23:00:00")),
        ]
        for i, (start, end) in enumerate(time_ranges):
            if start <= time < end:
                return df_freq.iloc[i, 3]


# Line B
def frequencies_B(time: pd.Timedelta, day: str, df_freq):
    if day == "Saturday":
        if pd.Timedelta("6:00:00") <= time < pd.Timedelta("23:22:00"):
            return df_freq.iloc[25, 3]
    elif day == "Sunday":
        if pd.Timedelta("8:00:00") <= time < pd.Timedelta("22:00:00"):
            return df_freq.iloc[26, 3]
    else:
        time_ranges = [
            (pd.Timedelta("5:30:00"), pd.Timedelta("6:08:00")),
            (pd.Timedelta("6:08:00"), pd.Timedelta("7:10:00")),
            (pd.Timedelta("7:10:00"), pd.Timedelta("10:16:00")),
            (pd.Timedelta("10:16:00"), pd.Timedelta("15:26:00")),
            (pd.Timedelta("15:26:00"), pd.Timedelta("19:34:00")),
            (pd.Timedelta("19:34:00"), pd.Timedelta("20:37:00")),
            (pd.Timedelta("20:37:00"), pd.Timedelta("23:00:00")),
        ]
        for i, (start, end) in enumerate(time_ranges):
            if start <= time < end:
                return df_freq.iloc[i + 18, 3]


# Line C
def frequencies_C(time: pd.Timedelta, day: str, df_freq):
    if day == "Saturday":
        if pd.Timedelta("6:00:00") <= time < pd.Timedelta("23:45:00"):
            return df_freq.iloc[42, 3]
    elif day == "Sunday":
        if pd.Timedelta("8:00:00") <= time < pd.Timedelta("22:21:15"):
            return df_freq.iloc[43, 3]
    else:
        time_ranges = [
            (pd.Timedelta("5:30:00"), pd.Timedelta("6:27:28")),
            (pd.Timedelta("6:27:28"), pd.Timedelta("9:52:00")),
            (pd.Timedelta("9:52:01"), pd.Timedelta("16:46:01")),
            (pd.Timedelta("16:46:01"), pd.Timedelta("19:44:14")),
            (pd.Timedelta("19:44:14"), pd.Timedelta("21:43:04")),
            (pd.Timedelta("21:43:04"), pd.Timedelta("23:17:04")),
        ]
        for i, (start, end) in enumerate(time_ranges):
            if start <= time < end:
                return df_freq.iloc[i + 36, 3]


# Line D
def frequencies_D(time: pd.Timedelta, day: str, df_freq):
    if day == "Saturday":
        if pd.Timedelta("6:00:00") <= time < pd.Timedelta("23:24:00"):
            return df_freq.iloc[59, 3]
    elif day == "Sunday":
        if pd.Timedelta("8:00:00") <= time < pd.Timedelta("22:00:00"):
            return df_freq.iloc[60, 3]
    else:
        time_ranges = [
            (pd.Timedelta("5:30:00"), pd.Timedelta("6:06:30")),
            (pd.Timedelta("6:06:30"), pd.Timedelta("7:04:15")),
            (pd.Timedelta("7:04:15"), pd.Timedelta("9:57:30")),
            (pd.Timedelta("9:57:30"), pd.Timedelta("15:44:00")),
            (pd.Timedelta("15:44:00"), pd.Timedelta("19:35:00")),
            (pd.Timedelta("19:35:00"), pd.Timedelta("21:30:30")),
            (pd.Timedelta("21:30:30"), pd.Timedelta("23:00:00")),
        ]
        for i, (start, end) in enumerate(time_ranges):
            if start <= time < end:
                return df_freq.iloc[i + 52, 3]


# Line E
def frequencies_E(time: pd.Timedelta, day: str, df_freq):
    if day == "Saturday":
        if pd.Timedelta("6:00:00") <= time < pd.Timedelta("23:36:15"):
            return df_freq.iloc[75, 3]
    elif day == "Sunday":
        if pd.Timedelta("8:00:00") <= time < pd.Timedelta("22:32:00"):
            return df_freq.iloc[75, 3]
    else:
        time_ranges = [
            (pd.Timedelta("5:30:00"), pd.Timedelta("6:39:00")),
            (pd.Timedelta("6:39:00"), pd.Timedelta("10:01:30")),
            (pd.Timedelta("10:01:30"), pd.Timedelta("15:46:30")),
            (pd.Timedelta("15:46:30"), pd.Timedelta("20:16:30")),
            (pd.Timedelta("20:16:30"), pd.Timedelta("23:01:00")),
        ]
        for i, (start, end) in enumerate(time_ranges):
            if start <= time < end:
                return df_freq.iloc[i + 70, 3]


def frequencies(time: pd.Timedelta, day: str, df_freq):
    """Return a tuple (f_a, f_b, f_c, f_d, f_e) of train frequencies in hours."""
    f_a = frequencies_A(time, day, df_freq)
    f_b = frequencies_B(time, day, df_freq)
    f_c = frequencies_C(time, day, df_freq)
    f_d = frequencies_D(time, day, df_freq)
    f_e = frequencies_E(time, day, df_freq)

    return f_a, f_b, f_c, f_d, f_e
