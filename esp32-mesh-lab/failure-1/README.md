# Board B failure and return, trial 1

The operator unplugged B around probe 2749 and restored power around probes 2983–2985. At one probe per second the estimated time without power is 234–236 seconds. This interval is distinct from the interruption in probe replies. The first successful probe after the unplug marker was 2761, about 12 seconds later. Timeouts began before the marker and replies remained intermittent.

The first log ends at probe 2830. The second begins at 2983. The 152 missing probes have unknown outcomes. The observed B-off statistics cover only 2750–2830. The comparison excludes the marker and all three probes in the estimated reconnect window. The combined CSV preserves them.

The configuration line for 0x0006 appears at 2987.507 seconds, near the estimated reconnect window. The physical power-on time is too uncertain to resolve the configuration delay. Probe 2986 was the first success after that window (2 out and 2 back, 117.319 ms). Probe 3000 had the first recorded three-hop leg in this excerpt (3 out and 2 back), roughly 15–17 seconds after the estimated power-on. Neither event directly times B joining the network. Hop counts do not identify specific relay boards.

Run python3 compare.py with NumPy and Matplotlib installed to reproduce the chart and CSVs from unplug.txt and restore.txt. RTT statistics include all replies in each window.
