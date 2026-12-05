import tkinter as tk
import numpy as np
import pandas as pd

from lapkit import get_lap

df = pd.read_csv("data/raw/ac_20261106_142231.csv")
ref = get_lap(df, 5)
lap4 = get_lap(df, 4)

root = tk.Tk()
root.title("Delta")
root.attributes("-topmost", True)
label = tk.Label(root, text="--", font=("Arial", 72), bg="black", fg="white", width=6)
label.pack()

i = 0

def update():
    global i
    row = lap4.iloc[i]
    pos = row["track_pos"]
    t_now = row["lap_time_ms"] / 1000
    t_ref = np.interp(pos, ref["track_pos"], ref["lap_time_ms"]) / 1000
    delta = t_now - t_ref
    label.config(text=f"{delta:+.2f}", fg="red" if delta > 0 else "lime")
    i += 1
    if i < len(lap4):
        root.after(20, update)

update()
root.mainloop()