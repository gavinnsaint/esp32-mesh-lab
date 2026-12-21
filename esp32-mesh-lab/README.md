# Constrained Mesh Networking Lab: Multi-Hop Latency and Recovery

Gavin Santos · Electronics · Dr. Asghari · Loyola Marymount University

Individual extra-credit lab

Read **report/ESP32-Mesh-Report.pdf** first. The study compares BLE Mesh round-trip latency across three placements and examines power interruptions at relay B. The final page addresses S1, building-wide sensors with a 500 ms reporting deadline.

## Reproduce the results

Use Python 3.10 or later from this directory. The checked environment used Python 3.12, NumPy 2.3.5, Matplotlib 3.10.8 and ReportLab 4.4.9.

```sh
python3 -m venv .venv
source .venv/bin/activate
python3 -m pip install -r requirements.txt
python3 analysis/run.py
python3 report/build.py
```

The first script checks the course simulation, rebuilds tables and plots from the measurements, and validates key values. The second renders the fixed report text and graphics for these recordings. Edit report/settings.json and report/build.py to update the report. The editable Markdown is generated from the same source. Narrative values and annotations describe these trials and will need review for new experiments.

| Folder | Contents |
|---|---|
| firmware | A, D and shared B/C projects, sdkconfig defaults, setup guide |
| depth | Raw logs, per-probe data and directional hop breakdown for the three placements |
| failure-1 | Trial 1 unplug and restore excerpts, comparison, raw IDs and gap notes |
| failure-2 | Trial 2 log, corrected operator markers, separate log events and graphs |
| analysis | Course mesh.py unchanged under a shorter name, plus the directional workflow |
| results | Fit, deadline delivery, failure markers, timeout runs, synthetic check and plots |
| report | Eight-page PDF, source, Markdown and report settings |

## Data conventions

- PROBE records contain sender time in seconds, ID, forward and return hops, round-trip milliseconds and result. Times are local board times. Numeric probe IDs and timestamps are different columns.
- Depth and failure trials are separate excerpts. Preserve their boundaries. In particular, failure trial 1 lacks probes 2831–2982. They are neither successful probes nor known timeouts.
- The depth CSV files retain the intended placement and both observed directions. The fit uses matching replies only. results/fit-input.csv contains no timeouts and is unsuitable for calculating loss. depth/summary.csv retains all trials for timeout rates. A timed-out message has no known depth.
- The bundled course tool uses one hops field and searches for the longest group of misses. It can combine misses separated by successes and only prints the supplied marker. The added code uses two directional counts, finds the first success strictly after each operator marker, and splits timeout runs at every success. The original fit function cross-checks the regression. See results/synthetic-check.txt for the separate simulation.
- Trial 1 uses 2749 for the power loss marker and 2983–2985 for the return window. Trial 2 uses 3381 and power restored by 3391. The second event overlaps provisioning. The 4.001-second probe interval is not a verified independent healing time. A local error near 3390 is preserved and flagged. See failure-2/README.md.
- The BLE design has no Thread leader or Thread neighbor table. Hop counts do not encode relay identity. The energy example uses assumed current, with no measured current trace.
