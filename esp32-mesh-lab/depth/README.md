# BLE Mesh probe measurements

The raw folder preserves three separate pasted logs. Each trial CSV lists every probe in order. Times start at zero in each trial. The original timestamp remains in board_time_s. The target_hops field describes the intended placement. Only forward_hops and return_hops describe observed hops. A timeout leaves both unknown. Keep the trials separate.

Run `python3 -m pip install numpy matplotlib` and `python3 analyze.py` from this directory. The script checks probe continuity, regenerates the CSVs and figure, and prints a preliminary least-squares fit. Use this script for the directional data. A single hops field would obscure differences between outward and return hops.

## Reading summary.csv

Trial timeout percentages include every probe in that placement. For latency, each trial contributes only successful replies matching the target in both directions. The 95th percentile uses linear interpolation. Other successful paths remain available in the full CSVs. A timeout does not identify which link or direction failed.

The third placement produced 58 matching replies out of 203 successful probes. The dominant observed pair was two hops out and three back. This trial supports a descriptive latency estimate for three hops each way. It cannot isolate the timeout probability of a forced three-hop chain. The longest consecutive run of timeouts was four probes (2030–2033). No deliberate failure marker appears in the log.

## Preliminary latency fit

Across 674 matching replies, ordinary least squares gives RTT in ms = 84.82 × h − 22.82, with residual RMS 28.72 ms. Here h is the number of hops in each direction. The slope estimates the change in round-trip time for an extra hop each way. The negative intercept is an extrapolation outside the tested range and cannot represent physical processing time. The trials have unequal numbers of successful replies and different radio conditions. Use this fit only as a descriptive summary over one to three hops.
