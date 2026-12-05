import time

import numpy as np
import pandas as pd

from ac_reader import STATUS_LIVE, ACReader
from lapkit import get_lap

def make_ref(lap_pos, lap_t):
    """Turn one lap's live readings into a reference table, or None if it can't be used."""
    lap = pd.DataFrame({"track_pos": lap_pos, "lap_time_ms": np.array(lap_t) * 1000})
    # stray readings at the line: position still ~1.0 while the lap clock has reset
    lap = lap[~((lap["lap_time_ms"] < 5000) & (lap["track_pos"] > 0.5))]
    lap = lap[lap["track_pos"] > 0.001]
    lap = lap.drop_duplicates("track_pos")
    # usable only if it covers the whole lap (script wasn't started mid-lap)...
    if len(lap) < 100 or lap["track_pos"].iloc[0] > 0.02 or lap["track_pos"].iloc[-1] < 0.98:
        return None
    # ...and never goes backwards (no spin), because np.interp needs that
    if not lap["track_pos"].is_monotonic_increasing:
        return None
    return lap

# the reference lap: lap 5 of my Road Atlanta recording
df = pd.read_csv("data/raw/ac_20261106_142231.csv")
ref = get_lap(df, 5)
best_time = 84.813

print("Connected. Drive! Ctrl+C to stop.")
with ACReader() as reader:
    count = 0
    physics, graphics = reader.read()
    laps_seen = graphics.completedLaps
    lap_pos = []        # create empty list
    lap_t = []
    lap_valid = True
    while True:
        physics, graphics = reader.read()
        if graphics.status == STATUS_LIVE:
            if physics.numberOfTyresOut == 4:
                lap_valid = False
            if graphics.completedLaps != laps_seen:
                new_time = graphics.iLastTime / 1000
                print(f"Lap done: {new_time:.3f} s")
                if lap_valid:
                     print("valid")
                else:
                     print("invalid")
                new_ref = make_ref(lap_pos, lap_t)
                if new_time < best_time and new_ref is not None and lap_valid:
                    best_time = new_time
                    ref = new_ref
                    print("New reference lap!")
                lap_pos = []
                lap_t = []
                lap_valid = True
                laps_seen = graphics.completedLaps
            count += 1      #add 1 time each time round
            pos = graphics.normalizedCarPosition
            t_now = graphics.iCurrentTime / 1000
            lap_pos.append(pos)     # add pos to the list
            lap_t.append(t_now)     # add t_now to the list
            t_ref = np.interp(pos, ref["track_pos"], ref["lap_time_ms"]) / 1000
            delta = t_now - t_ref
            if count % 25 == 0:     #only prints every 25th time
                print(f"pos {pos:.3f}   delta {delta:+.2f} s")
            
        time.sleep(0.02)