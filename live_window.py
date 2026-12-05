"""
live_window.py - live delta in a window that sits on top of Assetto Corsa.

Run it while driving:   python live_window.py
Close the window to stop.

The big number is your time gap to the reference lap at this point on track:
red = behind, green = ahead. The reference starts as lap 5 of the first
recording, and becomes your best VALID lap of this session as soon as you beat it.
The window must sit over the game, so run AC in borderless/windowed mode.
"""

import tkinter as tk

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


def step(physics, graphics, state):
    """One reading: update the lap memory and return the delta in seconds (or None).

    Everything that must be remembered between readings lives in the `state`
    dictionary, so this function can change it without needing `global`.
    """
    if graphics.status != STATUS_LIVE:
        return None

    # all four wheels off at any moment = the lap doesn't count
    if physics.numberOfTyresOut == 4:
        state["lap_valid"] = False

    # a lap has just finished
    if graphics.completedLaps != state["laps_seen"]:
        new_time = graphics.iLastTime / 1000
        new_ref = make_ref(state["lap_pos"], state["lap_t"])
        state["last_lap"] = new_time
        state["last_valid"] = state["lap_valid"]
        if new_time < state["best_time"] and new_ref is not None and state["lap_valid"]:
            state["best_time"] = new_time
            state["ref"] = new_ref
        state["lap_pos"] = []
        state["lap_t"] = []
        state["lap_valid"] = True
        state["laps_seen"] = graphics.completedLaps

    pos = graphics.normalizedCarPosition
    t_now = graphics.iCurrentTime / 1000
    state["lap_pos"].append(pos)
    state["lap_t"].append(t_now)

    ref = state["ref"]
    t_ref = np.interp(pos, ref["track_pos"], ref["lap_time_ms"]) / 1000
    delta = t_now - t_ref
    if abs(delta) > 30:          # the odd glitch reading right at the line
        return None
    return delta


def main():
    df = pd.read_csv("data/raw/ac_20261106_142231.csv")
    reader = ACReader()
    physics, graphics = reader.read()

    state = {
        "ref": get_lap(df, 5),
        "best_time": 84.813,     # official time of that reference lap
        "laps_seen": graphics.completedLaps,
        "lap_pos": [],
        "lap_t": [],
        "lap_valid": True,
        "last_lap": None,
        "last_valid": True,
    }

    root = tk.Tk()
    root.title("Delta")
    root.attributes("-topmost", True)              # stay above the game
    big = tk.Label(root, text="--", font=("Arial", 35), bg="black", fg="white", width=6)
    big.pack()
    small = tk.Label(root, text="", font=("Arial", 10), bg="black", fg="white")
    small.pack(fill="x")

    count = 0

    def update():
        nonlocal count
        physics, graphics = reader.read()
        delta = step(physics, graphics, state)
        count += 1
        if count % 5 == 0:                         # redraw 10 times a second
            if delta is None:
                big.config(text="--", fg="white")
            else:
                big.config(text=f"{delta:+.2f}", fg="red" if delta > 0 else "lime")
            last = ""
            if state["last_lap"] is not None:
                last = f"last {state['last_lap']:.3f}" + ("" if state["last_valid"] else " (invalid)") + "   "
            small.config(text=f"{last}best {state['best_time']:.3f}")
        root.after(20, update)                     # read the game 50 times a second

    update()
    root.mainloop()
    reader.close()


if __name__ == "__main__":
    main()
