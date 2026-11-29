import numpy as np
import pandas as pd

def get_lap(table, lap_number):
    lap = table[table["lap"] == lap_number]
    lap = lap[lap["track_pos"] > 0.001]
    return lap

def gap_vs(reference, lap, positions):
    t_ref = np.interp(positions, reference["track_pos"], reference["lap_time_ms"]) / 1000
    t_lap = np.interp(positions, lap["track_pos"], lap["lap_time_ms"]) / 1000
    return t_lap - t_ref

def lap_times(table, lap_numbers):
    laps = []
    times = []
    for n in lap_numbers:
        lap = get_lap(table, n)
        laps.append(n)
        times.append(lap["lap_time_ms"].iloc[-1] / 1000)
    return pd.DataFrame({"lap": laps, "time_s": times})