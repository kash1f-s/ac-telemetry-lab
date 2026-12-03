"""
lapsim.py - a lap-time simulator built from recorded AC telemetry.

Usage (in a notebook):
    lap = prepare_lap(df, 5)          # one lap, with distance and curvature added
    car = fit_car(lap)                # measure the car's grip, acceleration, braking
    sim = simulate(lap, car)          # table: distance, limit, simulated and real speed
    lap_time(sim)                     # simulated lap time in seconds
"""

import numpy as np
import pandas as pd
from lapkit import get_lap

def prepare_lap(table, lap_number):
    lap = get_lap(table, lap_number).copy()
    lap["v"] = lap["speed_kmh"] / 3.6
    lap["dt"] = lap["t_s"].diff()
    lap["ds"] = lap["v"] * lap["dt"]
    lap["dist"] = lap["ds"].cumsum()
    lap["a_lat"] = lap["acc_g_x"] * 9.81
    lap["k"] = lap["a_lat"] / lap["v"]**2
    lap["k_smooth"] = lap["k"].rolling(25, center=True).mean()
    lap = lap.dropna()
    return lap

def fit_car(lap):
    full = lap[(lap["throttle"] > 0.98) & (lap["gear"] != 1)]
    m, c = np.polyfit(full["speed_kmh"], full["acc_g_z"], 1)
    brk = lap[lap["brake"] > 0.9]
    mb, cb = np.polyfit(brk["speed_kmh"], brk["acc_g_z"], 1)
    corners = lap[lap["speed_kmh"] <= 200].copy()
    corners["band"] = pd.cut(corners["speed_kmh"], bins=np.arange(60, 201, 20))
    grip = corners.groupby("band", observed=True)["a_lat"].apply(lambda s: s.abs().quantile(0.98))
    v_mid = np.array([b.mid for b in grip.index]) / 3.6
    b_df, a0 = np.polyfit(v_mid**2, grip.values, 1)
    return {"a0": a0, "b_df": b_df, "m": m, "c": c, "mb": mb, "cb": cb}
    


# ---- the car's abilities at speed v (m/s); each takes the car from fit_car ----

def accel(v, car):
    """Full-throttle acceleration (m/s^2) at speed v."""
    a_g = car["m"] * v * 3.6 + car["c"]
    return max(a_g, 0) * 9.81


def brake(v, car):
    """Full braking deceleration (m/s^2, positive) at speed v."""
    a_g = car["mb"] * v * 3.6 + car["cb"]
    return -a_g * 9.81


def grip_left(v, k, car):
    """Fraction of braking/acceleration still available while cornering (friction circle)."""
    used = v**2 * k
    total = car["a0"] + car["b_df"] * v**2
    ratio = used / total
    return np.sqrt(max(1 - ratio**2, 0))


# ---- the simulator ----

def simulate(lap, car, step=2):
    """Fastest possible speed every `step` metres round the lap."""
    # 1. the ruler: marks every 2 m, with curvature and real speed at each mark
    dist_grid = np.arange(0, lap["dist"].max(), step)
    k_grid = np.interp(dist_grid, lap["dist"], lap["k_smooth"].abs())
    real_grid = np.interp(dist_grid, lap["dist"], lap["v"])

    # 2. corner speed limit at each mark: v = sqrt(a0 / (k - b))
    vmax_grid = np.sqrt(car["a0"] / np.maximum(k_grid - car["b_df"], 1e-9))

    # 3. Sweep 1, forwards: accelerate as hard as the grip left allows, capped by the limit
    v_fwd = vmax_grid.copy()
    v_fwd[0] = min(vmax_grid[0], real_grid[0])
    for i in range(1, len(dist_grid)):
        a = accel(v_fwd[i-1], car) * grip_left(v_fwd[i-1], k_grid[i-1], car)
        v_fwd[i] = min(vmax_grid[i], np.sqrt(v_fwd[i-1]**2 + 2 * a * step))

    # 4. Sweep 2, backwards: brake in time for the mark ahead, capped by Sweep 1
    v_sim = v_fwd.copy()
    for i in range(len(dist_grid) - 2, -1, -1):
        b = brake(v_sim[i+1], car) * grip_left(v_sim[i+1], k_grid[i+1], car)
        v_sim[i] = min(v_fwd[i], np.sqrt(v_sim[i+1]**2 + 2 * b * step))

    # 5. everything in one table (speeds in km/h)
    return pd.DataFrame({
        "dist": dist_grid,
        "limit_kmh": vmax_grid * 3.6,
        "sim_kmh": v_sim * 3.6,
        "real_kmh": real_grid * 3.6,
    })


def lap_time(sim, column="sim_kmh"):
    """Lap time in seconds: add up step / speed over every mark."""
    step = sim["dist"].iloc[1] - sim["dist"].iloc[0]
    return np.sum(step / (sim[column] / 3.6))