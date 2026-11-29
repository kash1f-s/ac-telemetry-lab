"""
dashboard.py - interactive Streamlit dashboard for the AC Telemetry Lab.

Run it from the project folder, with your .venv active:

    python -m streamlit run dashboard.py

A browser tab opens at http://localhost:8501. Stop it with Ctrl+C in the terminal.

HOW STREAMLIT WORKS (the one idea to understand)
Streamlit runs this whole file from top to bottom every time you touch a widget
(a dropdown, a slider...). A widget is just a function that returns the current
choice, for example:   lap = st.selectbox("Lap", [1, 2, 3])
gives back whichever lap is selected. So the page is simply "code that reacts to
the values the widgets return".

Parts marked TODO are yours to write.
"""

from pathlib import Path

import numpy as np
import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from lapkit import get_lap, gap_vs, lap_times

# This must be the first Streamlit command in the file.
st.set_page_config(page_title="AC Telemetry Lab", layout="wide")
st.title("AC Telemetry Lab")

DATA_DIR = Path("data") / "raw"

# Line colours that stay easy to tell apart (also for colour-blind viewers).
COLOURS = ["#0072B2", "#E69F00", "#009E73", "#CC79A7", "#56B4E9", "#D55E00"]


@st.cache_data
def load_csv(path):
    """Read a recording once and remember it, so moving a slider doesn't reload the file."""
    return pd.read_csv(path)


# ---------------------------------------------------------------- sidebar
st.sidebar.header("Choose laps")

# File names start with the date, so reverse alphabetical order = newest first.
files = sorted(DATA_DIR.glob("*.csv"), reverse=True)
if not files:
    st.error("No recordings found in data/raw. Record a session with capture.py first.")
    st.stop()  # stop here: nothing below can work without data

file_choice = st.sidebar.selectbox("Session file", files, format_func=lambda p: p.name)
df = load_csv(file_choice)

# Complete laps only. Lap 0 is the out-lap and the highest lap number is the unfinished one.
# (This assumes you started recording before your first timed lap.)
lap_numbers = [int(n) for n in sorted(df["lap"].unique()) if 1 <= n < df["lap"].max()]
if len(lap_numbers) < 2:
    st.warning("This recording needs at least two complete laps to compare.")
    st.stop()

times = lap_times(df, lap_numbers)
fastest = times.sort_values("time_s")["lap"].iloc[0]

# Defaults: the last complete lap is the reference, and the two before it are compared.

ref_lap = st.sidebar.selectbox("Reference lap", lap_numbers, index=lap_numbers.index(fastest))
other_laps = [n for n in lap_numbers if n != ref_lap]
others = st.sidebar.multiselect("Compare with", other_laps, default=other_laps[-2:])

x_range = st.sidebar.slider("Track position range", 0.0, 1.0, (0.0, 1.0), step=0.01)
st.sidebar.caption("Like xlim in your notebook: zoom the charts into one part of the lap.")

st.caption(f"{file_choice.name}  |  {len(df):,} samples  |  complete laps: {lap_numbers}")

reference = get_lap(df, ref_lap)
if not reference["track_pos"].is_monotonic_increasing:
    st.error(
        f"Lap {ref_lap} has its track position going backwards (a spin?), "
        "so it can't be the reference. Pick another lap."
    )
    st.stop()

# ---------------------------------------------------------------- gap chart
st.header("Time gap to reference")
st.caption("Above zero = slower than the reference at that point. Where a line slopes up, that lap is losing time.")

positions = np.linspace(0.005, 0.995, 500)

fig = go.Figure()
for n in others:
    lap = get_lap(df, n)
    # np.interp needs track_pos to keep increasing; otherwise it gives wrong numbers silently.
    if not lap["track_pos"].is_monotonic_increasing:
        st.warning(f"Lap {n} skipped: its track position goes backwards somewhere, so its gap line can't be trusted.")
        continue
    gap = gap_vs(reference, lap, positions)
    fig.add_scatter(x=positions, y=gap, mode="lines", name=f"lap {n}", line_color=COLOURS[n % len(COLOURS)])

fig.add_hline(y=0, line_dash="dot", annotation_text=f"lap {ref_lap} (reference)")
fig.update_layout(
    xaxis_title="track position",
    yaxis_title=f"seconds behind lap {ref_lap}",
    colorway=COLOURS,
)
fig.update_xaxes(range=x_range)
st.plotly_chart(fig)

# ---------------------------------------------------------------- lap time comparison
st.header("Lap times")
st.dataframe(times, hide_index=True)

# ---------------------------------------------------------------- channel comparison
st.header("Channel comparison")
channel = st.selectbox("Channel", ["speed_kmh", "throttle", "brake", "steer", "acc_g_x", "acc_g_z"])

fig2 = go.Figure()
for n in [ref_lap] + others:
    lap = get_lap(df, n)
    fig2.add_scatter(x=lap["track_pos"], y=lap[channel], mode="lines", name=f"lap {n}", line_color=COLOURS[n % len(COLOURS)])
fig2.update_layout(xaxis_title="track position", yaxis_title=channel, colorway=COLOURS)
fig2.update_xaxes(range=x_range)
st.plotly_chart(fig2)

