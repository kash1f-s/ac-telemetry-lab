
# AC Telemetry Lab

Python tools to record, analyse and visualise lap data from Assetto Corsa,
built as a learning project. Phase 2 applies the same pipeline to real-car
OBD-II data from a Toyota Prius+ hybrid.

![Dashboard](images/dashboard.png)

## Roadmap

- [x] Phase 0: set up Python, VS Code, Git
- [x] 1a: record laps to CSV (`capture.py`)
- [x] 1b: load and clean the data in pandas, split it into laps
- [x] 1c: compare two laps (speed, throttle, brake against track position)
- [x] 1d: Streamlit dashboard
- [ ] Phase 2: Prius+ OBD-II logging and analysis
- [ ] Write-up of findings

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

## Files

| File | Purpose |
|---|---|
| `ac_reader.py` | Reads AC's live data from Windows shared memory |
| `capture.py` | Records that data to a CSV file at 50 Hz |
| `lapkit.py` | Analysis functions: split a session into laps, time gap between laps, lap times |
| `explore.ipynb` | Jupyter notebook: step-by-step analysis of a session, with notes |
| `dashboard.py` | Interactive Streamlit dashboard for comparing laps |
| `setup_check.py` | Checks your Python setup |
| `requirements.txt` | Python packages the project needs |
| `data/raw/` | Recorded sessions |
| `images/` | Screenshots and charts used in this README |

## Findings
### 1. Where lap 4 lost 0.65 s to lap 5

![Gap chart, lap 4 vs lap 5](images/gap_4_vs_5.png)

**What the data shows:** In corners with track position 0.07, 0.18 and 0.32, I lost 0.3s, 0.4s and 0.6s respectively in lap 4. I gained back 0.6s onto lap 5 after the corner with track position 0.47

**Why:** Lap 4 braked earlier and more gently into 0.07, 0.18 and 0.32, losing about 1.2 s in total. The corner where I lost time in lap 5 was due to a skid, which can be seen by the counter steering angle at position 0.48. Throttle wasn't the problem: in two corners lap 4 reached full throttle slightly earlier, but that couldn't make up for what it lost on entry. Lap 4 won 0.6 s back at 0.47–0.51 because it carried much more speed (about 135 vs 110 km/h). Lap 5 was sliding there and had to counter-steer to catch it; lap 4 didn't.

**What I'd change as a driver:** I need to brake later into corners like in lap 5, while also making sure I dont lose grip and cause a skid, which would ruin my exit speed and make me lose time.