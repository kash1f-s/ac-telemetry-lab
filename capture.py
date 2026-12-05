"""
capture.py - record Assetto Corsa telemetry to a CSV file while you drive.

USAGE
    python capture.py            # 50 samples per second (default)
    python capture.py --hz 30    # fewer samples, smaller files

1. Start AC and get on track (Practice is fine).
2. Run this script in a terminal (Alt+Tab to it, start it, Alt+Tab back).
3. Drive. Press Ctrl+C in the terminal to stop.
4. Your file appears in data/raw/ - open it in VS Code to see the numbers.
"""

import argparse
import csv
import time
from datetime import datetime
from pathlib import Path

from ac_reader import STATUS_LIVE, ACReader, GameNotRunning

# One column per number we record. acc_g_x/y/z are left unlabelled on purpose:
# working out which axis is sideways and which is forwards is Task 2 in the README.
COLUMNS = [
    "t_s",  # seconds since recording started
    "lap",  # laps completed so far
    "lap_time_ms",  # time on the current lap
    "track_pos",  # 0 to 1 around the lap
    "speed_kmh",
    "throttle",  # 0 to 1
    "brake",  # 0 to 1
    "gear",  # raw AC value; I believe 0=reverse, 1=neutral, 2=1st - check it!
    "rpm",
    "steer",
    "acc_g_x",
    "acc_g_y",
    "acc_g_z",
    "tyres_out", # wheels off the track (0 to 4)
    "last_lap_ms",  # official time of the previous lap (AC's own timing)
]


def main():
    parser = argparse.ArgumentParser(description="Record AC telemetry to CSV.")
    parser.add_argument("--hz", type=float, default=50, help="samples per second")
    args = parser.parse_args()

    out_dir = Path("data") / "raw"
    out_dir.mkdir(parents=True, exist_ok=True)
    path = out_dir / f"ac_{datetime.now():%Y%m%d_%H%M%S}.csv"

    try:
        reader = ACReader()
    except GameNotRunning as err:
        print(f"Could not connect to the game: {err}")
        return

    interval = 1.0 / args.hz
    rows = 0
    print(f"Recording to {path} at {args.hz:g} Hz. Press Ctrl+C to stop.")

    with reader, open(path, "w", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(COLUMNS)

        start = time.perf_counter()
        next_tick = start
        try:
            while True:
                physics, graphics = reader.read()

                # Only record while actually driving (not in menus, replays or pause).
                if graphics.status == STATUS_LIVE:
                    writer.writerow([
                        round(time.perf_counter() - start, 4),
                        graphics.completedLaps,
                        graphics.iCurrentTime,
                        round(graphics.normalizedCarPosition, 5),
                        round(physics.speedKmh, 2),
                        round(physics.gas, 3),
                        round(physics.brake, 3),
                        physics.gear,
                        physics.rpms,
                        round(physics.steerAngle, 3),
                        round(physics.accG[0], 3),
                        round(physics.accG[1], 3),
                        round(physics.accG[2], 3),
                        physics.numberOfTyresOut,
                        graphics.iLastTime,
                    ])
                    rows += 1
                    if rows % 250 == 0:
                        f.flush()  # save to disk regularly in case something crashes

                # Sleep until the next sample is due, so the rate stays steady.
                next_tick += interval
                delay = next_tick - time.perf_counter()
                if delay > 0:
                    time.sleep(delay)
        except KeyboardInterrupt:
            pass

    print(f"Stopped. Saved {rows} samples to {path}")
    if rows == 0:
        print("No live data was recorded - was the car on track and not paused?")


if __name__ == "__main__":
    main()
