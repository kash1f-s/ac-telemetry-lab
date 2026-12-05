
# AC Telemetry Lab

Python tools to record, analyse and visualise lap data from Assetto Corsa, a lap-time simulator built from that data, and a live delta display that runs inside the game. A planned Phase 2 will apply the same pipeline to real-car OBD-II data from a Toyota Prius+ hybrid.

Data: BMW M4 GT3 @ Road Atlanta. First session (November 2026): best lap 1:24.813. Using these tools to find and fix weak corners, my best is now **1:24.002** (December 2026).

![Dashboard](images/dashboard.png)

Built as a learning project with help from Claude (AI). Claude wrote the shared-memory reader `ac_reader.py`, the capture script, the dashboard scaffold, the lap-cleaning helper `make_ref`, the window layout of `live_window.py` and the in-game app's graphics; I wrote the analysis functions, the dashboard features, the simulator steps, the live delta logic (reference lap, lap detection, valid-lap rule), the in-game app's interpolation, bar and labels, and the findings, and did the driving.

## Roadmap

- [x] Phase 0: set up Python, VS Code, Git
- [x] 1a: record laps to CSV (`capture.py`)
- [x] 1b: load and clean the data in pandas, split it into laps
- [x] 1c: compare two laps (speed, throttle, brake against track position)
- [x] 1d: Streamlit dashboard
- [x] Write-up of findings
- [x] Lap-time simulator
- [x] Second and third recordings (official lap times, wheels-off data)
- [x] Live delta: terminal, desktop window and in-game app
- [ ] Phase 2: Prius+ OBD-II logging and analysis


## Setup (Windows)

1. Install Python from python.org. Tick "Add python.exe to PATH". Do not use
   the Microsoft Store version.
2. Install VS Code, then its Python and Jupyter extensions.
3. In VS Code, open this folder, then open a Command Prompt terminal and run:

   ```
   py -m venv .venv
   .venv\Scripts\activate
   pip install -r requirements.txt
   python setup_check.py
   ```

## Recording a session

1. Start Assetto Corsa and get on track.
2. In the terminal: `python capture.py`
3. Drive, then press Ctrl+C. The CSV appears in `data/raw/`.

## Running the dashboard

With the virtual environment active:

    python -m streamlit run dashboard.py

It opens in your browser and loads any recording in `data/raw/`.

## Files

| File | Purpose |
|---|---|
| `ac_reader.py` | Reads AC's live data from Windows shared memory |
| `capture.py` | Records that data to a CSV file at 50 Hz |
| `lapkit.py` | Analysis functions: split a session into laps, time gap between laps, lap times |
| `explore.ipynb` | Jupyter notebook: step-by-step analysis of a session, with notes |
| `dashboard.py` | Interactive Streamlit dashboard for comparing laps |
| `lapsim.py` | Lap-time simulator: prepare a lap, fit the car, simulate, lap time |
| `lapsim.ipynb` | Notebook that built the simulator step by step (versions 1–5) |
| `live.ipynb` | Live delta prototype: replays a recorded lap as if it were live |
| `live_delta.py` | Live delta in the terminal, with a session-best valid reference lap |
| `live_window.py` | The same live delta in an always-on-top window |
| `ac_app/` | In-game AC app (`DeltaApp/`) and the scripts that draw its graphics |
| `setup_check.py` | Checks your Python setup |
| `requirements.txt` | Python packages the project needs |
| `data/raw/` | Recorded sessions |
| `images/` | Screenshots and charts used in this README |

## Findings 
### 1. Where lap 4 lost 0.65 s to lap 5

![Gap chart, lap 4 vs lap 5](images/gap_4_vs_5.png)

**What the data shows:** In corners with track position 0.07, 0.18 and 0.32, I lost 0.3s, 0.4s and 0.6s respectively in lap 4. I gained back 0.6s onto lap 5 after the corner with track position 0.47

**Why:** Lap 4 braked earlier and more gently into 0.07, 0.18 and 0.32, losing about 1.2 s in total. Throttle wasn't the problem: in two corners lap 4 reached full throttle slightly earlier, but that couldn't make up for what it lost on entry. Lap 4 won 0.6 s back at 0.47–0.51 because it carried much more speed (about 135 vs 110 km/h). Lap 5 was sliding there and had to counter-steer to catch it; lap 4 didn't.

**What I'd change as a driver:** I need to brake later into corners like in lap 5, while also making sure I dont lose grip and cause a skid, which would ruin my exit speed and make me lose time.

### 2. Choosing how to compare laps

**Problem:** Time isn't a fair x-axis to use. A lap that is half a second behind has a track position different to the other lap. Therefore corners don't line up. Track position lines up the corners so we can compare the differences in the corners.

**How I found it:** I plotted raw lap time against track position. The difference between the two laps were about 1.3 seconds out of 85 seconds (1.5%). These were indistinguishable from each other.

**Fix:** I used one lap as a reference (the fastest), then comparison lap - reference lap. I used `np.interp` as each lap's samples land at slightly different positions, so it estimates every lap's time at exactly the same points

### 3. Checking the data before trusting it

- In lap 1, track position goes backwards during the spin. `np.interp` needs position to keep increasing; otherwise it gives wrong answers with no error message. The dashboard now checks every lap and skips any that go backwards, with a warning.
- Laps 1 and 2 were 7–8 s slower (messy laps). Including them squashed the chart so the real differences between laps 3–5 were hard to see, so they're left out of comparisons.
- The lap counter and track position don't update at the exact same moment, so a few rows sit on the wrong side of the line. `get_lap` removes them.
- Recorded lap times read 0.03–0.05 s short of AC's official times (AC updates its lap clock less often than its physics data). `capture.py` now also records the official time (`last_lap_ms`).
- Track limits: `capture.py` records how many wheels are off the track. Two wheels off is common and legal; a lap only counts as invalid if all four are off. My four fastest laps of the second session were all valid.
- The auto-blip. The throttle spikes during downshifts are the car blipping the throttle itself, not my foot, so they shouldn't be read as driver input.
- Working out the g-force axes from the data, since AC doesn't label them clearly. Heavy braking showed up on z (about −2 g), and cornering showed up on x. So z is forwards/backwards, x is sideways and y is vertical.

## Lap-time simulator

This predicts the fastest lap a car can go from a driver's lap. It works best when the driver pushes as fast as possible because it uses the maximum values of lateral acceleration for corners, accelerating and braking. A faster lap from the driver will in turn lead to a faster predicted lap.

It measures the car from one recorded lap (grip, acceleration, braking), maps the
track's curvature, then works out the fastest possible speed every 2 m using a
forward sweep (accelerating) and a backward sweep (braking). Code: `lapsim.py`.

![Simulated vs real speed](images/sim_vs_real.png)

| Version | What changed | Simulated lap | Top speed |
|---|---|---|---|
| 1 | Constant grip and acceleration | 78.1 s | 300 km/h |
| 2 | + acceleration depends on speed | 75.1 s | 269 km/h |
| 3 | + grip depends on speed (downforce) | 77.9 s | 269 km/h |
| 4 | + friction circle (shared grip) | 80.8 s | 268 km/h |
| 5 | + braking depends on speed | 80.9 s | 268 km/h |
| Real lap 5 | | 84.8 s | 266 km/h |

**What each version taught:** Making acceleration depend on speed fixed the top speed (269 vs my 266 km/h), but made the lap faster, which exposed a second error: the model was using too much grip in slow corners. Adding downforce fixed that, and the friction circle (not being able to brake and turn fully at once) was the biggest single improvement, adding 2.9 s.

### Where my 3.6 s goes

![Time lost by section](images/time_lost_by_section.png)

Adding up the time lost every 2 m and grouping it into 200 m sections shows where the 3.6 s goes. The three biggest losses are at 3600–3800 m (~0.91 of the lap, 0.50 s), 200–400 m (~0.07, 0.42 s) and 2000–2200 m (~0.52, 0.36 s). The last two are the same corners Finding 1 picked out by comparing laps 4 and 5, so two independent methods agree.

The simulator also found a corner the lap comparison couldn't, because laps 4 and 5 were equally slow there. At ~0.91 my braking and minimum speed almost match the simulator (85 vs 90 km/h); the loss is on the exit, where I stayed on 40–80% throttle for about 140 m and then lifted again before the next straight. Part of that gap may be the model, since there's no full-throttle data below 108 km/h.

### Limitations

- It uses the line I drove, not the ideal line.
- It learns the car from my driving, so grip is only as high as I pushed it.
- No full-throttle data below 108 km/h, so slow-exit acceleration is extrapolated.
- The track is treated as flat (Road Atlanta has big elevation changes).

## Closing the loop: using the tools to get faster

The simulator pointed at specific corners, so I practised them and recorded again. My best lap went from 84.813 s to **84.002 s** (valid, no moment with all four wheels off), and the simulator, run on the new lap, shows where it came from:

| Section | Time lost to simulator, first session | Time lost, latest session |
|---|---|---|
| 200–400 m (~0.07) | 0.42 s | 0.07 s |
| 3600–3800 m (~0.91) | 0.50 s | 0.13 s |
| 2000–2200 m (~0.52) | 0.36 s | 0.29 s |
| **Total gap to simulator** | **3.6 s** | **3.0 s** |

Two of the three weak corners are mostly fixed. The biggest loss now is around 1300–1500 m (~0.33): I brake slightly earlier than the simulator and stay on full brake too long, dropping to 110 km/h where it carries about 145 km/h (part of that may be the model, since elevation isn't included). That's the next corner to work on.

## Live delta

![In-game delta app](images/ac_app.png)

A live delta shows, while driving, how far ahead or behind a reference lap I am at this exact point on track: the same calculation as the gap chart, done one point at a time, 50 times a second.

- **`live_delta.py`** reads the game live, prints the delta, and makes my best **valid** lap of the session the new reference (laps with all four wheels off, spins, or laps started mid-way are rejected). Before trusting it in the game, I tested the logic by replaying a recorded lap row by row (`live.ipynb`).
- **`live_window.py`** shows the same thing in a small always-on-top window (AC must be in windowed or borderless mode).
- **`ac_app/DeltaApp`** is an in-game AC app: delta number and bar (green = gaining, red = losing, full at ±1 s), lap number, a lap-progress ring, and best/last lap. AC's built-in Python has no numpy, so I wrote the interpolation by hand using `bisect`. The reference is my 84.002 lap (`ref_lap.csv`). The panel and ring graphics are pre-drawn images (`make_background.py`, `make_rings.py`), because drawing curves directly crashed the graphics driver with Custom Shaders Patch.

To install the app: copy `ac_app/DeltaApp` into `assettocorsa/apps/python/`, enable it in Content Manager, then open it from the app bar on the right of the screen in-game.

## Next Steps

- Work on the ~0.33 corner (brake release), then record again to check the simulator's gap there shrinks
- In-game app: use the session-best (valid) lap as the reference, like `live_delta.py`
- Prius+ phase: to see how the hybrid system works (when it engages, disengages etc.)