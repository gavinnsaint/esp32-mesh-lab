# Trial 2 with corrected markers

The operator identified 3381 as the unplug marker and said B was back on by 3391. The ten probe intervals separate reference points. They do not establish ten seconds without power. Use marked-probes.csv to compare the operator markers with the firmware log.

Probes 3344 through 3384 timed out. Of these, 37 occurred before the 3381 marker. Probe 3385 was the first subsequent success (two hops each way, RTT 171.599 ms). Its send time was 4.001 seconds after the send time of 3381. This is an observed gap between probe send times. The physical disconnection was not precisely timestamped.

A logged an unprovisioned advertisement from B (64:89:14:55:57:be) between the printed rows 3381 and 3382. A logged address assignment 0x0006 just after 3391. B may have already been powered at 3385. A local send error occurred near 3390. Probe 3391 timed out and 3392 was the first subsequent success. Trial 2 documents intermittent connectivity and provisioning. Exclude it from averages of verified failure-to-recovery times.

The log records 21.680 seconds from detection to completed configuration. For the 94 probes after setup (3405–3498), 86 succeeded. These probes are a subset of the window following 3391. See windows.csv for setup phases and reported-windows.csv for the separate operator windows. RTT summaries include only successful replies.

Run python3 analyze.py with NumPy and Matplotlib installed to regenerate the charts and tables from raw.txt. The annotations describe this particular run.
