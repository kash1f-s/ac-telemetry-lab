# AC Telemetry Lab

Python tools to record, analyse and visualise lap data from Assetto Corsa,
built as a learning project. Phase 2 applies the same pipeline to real-car
OBD-II data from a Toyota Prius+ hybrid.

## Roadmap

- [ ] Phase 0: set up Python, VS Code, Git
- [ ] 1a: record laps to CSV (`capture.py`)
- [ ] 1b: load and clean the data in pandas, split it into laps
- [ ] 1c: compare two laps (speed, throttle, brake against track position)
- [ ] 1d: Streamlit dashboard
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
| `capture.py` | Records that data to a CSV file |
| `setup_check.py` | Checks your Python setup |
| `data/raw/` | Recorded sessions |
