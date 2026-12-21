"""Analysis for the constrained-mesh lab: multi-hop latency and failure recovery.

Reads a CSV of application-layer round-trip probes (one per line:
    t_send_s, hops, rtt_ms, ok
captured while probing a target node across a Thread/BLE-mesh network) and:
  - summarizes per-hop-count latency (median, p95) and loss,
  - fits latency-vs-hops (per-hop cost + fixed overhead),
  - finds the recovery gap around an induced node failure (the outage window and
    the healing time once a router drops out), from a timestamped failure marker.

`sim` generates a synthetic probe log (including a failure/heal event) so the
analysis can be validated with no hardware.
"""
import sys, argparse
import numpy as np


def sim(path, seed=0):
    rng = np.random.default_rng(seed)
    rows = ["t_send_s,hops,rtt_ms,ok"]
    t = 0.0
    per_hop, fixed, jit = 18.0, 12.0, 4.0        # ms per hop, fixed, jitter
    fail_at, heal_at = 120.0, 135.0              # a router drops at 120 s; mesh heals by 135 s
    hops_normal, hops_after = 2, 3               # route gets longer after reroute
    while t < 240:
        down = fail_at <= t < heal_at            # outage window: probes fail
        hops = hops_after if t >= heal_at else hops_normal
        if down:
            rows.append(f"{t:.2f},{hops_normal},,0")     # timeout, no rtt
        else:
            base = fixed + per_hop * hops + rng.normal(0, jit)
            # occasional ordinary loss
            if rng.random() < 0.02:
                rows.append(f"{t:.2f},{hops},,0")
            else:
                rows.append(f"{t:.2f},{hops},{max(1,base):.2f},1")
        t += 1.0
    open(path, "w").write("\n".join(rows) + "\n")
    print(f"wrote {path}: failure 120-135 s, hops {hops_normal}->{hops_after} after heal")


def load(path):
    import csv
    ts, hops, rtt, ok = [], [], [], []
    with open(path) as f:
        for r in csv.DictReader(f):
            ts.append(float(r["t_send_s"])); hops.append(int(r["hops"]))
            ok.append(int(r["ok"]))
            rtt.append(float(r["rtt_ms"]) if r["rtt_ms"] else np.nan)
    return (np.array(ts), np.array(hops), np.array(rtt), np.array(ok))


def per_hop_summary(hops, rtt, ok):
    print("hops   n   loss%   median_ms   p95_ms")
    for h in sorted(set(hops.tolist())):
        m = hops == h
        n = int(m.sum()); okm = m & (ok == 1)
        loss = 100 * (1 - okm.sum() / max(1, n))
        good = rtt[okm]
        med = np.median(good) if good.size else float("nan")
        p95 = np.percentile(good, 95) if good.size else float("nan")
        print(f"{h:4d} {n:4d} {loss:6.1f} {med:11.2f} {p95:8.2f}")


def fit_latency(hops, rtt, ok):
    m = ok == 1
    h, y = hops[m].astype(float), rtt[m]
    A = np.vstack([h, np.ones_like(h)]).T
    (slope, intercept), *_ = np.linalg.lstsq(A, y, rcond=None)
    resid = y - A @ np.array([slope, intercept])
    print(f"latency model: {slope:.2f} ms/hop + {intercept:.2f} ms fixed "
          f"(resid RMS {np.sqrt(np.mean(resid**2)):.2f} ms)")


def recovery(ts, ok, rtt, fail_t=None):
    """Find the outage window (a run of failures) and the heal time."""
    fails = ts[ok == 0]
    if fails.size == 0:
        print("no failures observed"); return
    # longest contiguous run of consecutive failed probes (~1 s cadence)
    runs, start, prev = [], fails[0], fails[0]
    for t in fails[1:]:
        if t - prev > 3.0:           # gap => new run
            runs.append((start, prev)); start = t
        prev = t
    runs.append((start, prev))
    outage = max(runs, key=lambda r: r[1] - r[0])
    print(f"longest outage: {outage[0]:.1f}-{outage[1]:.1f} s "
          f"({outage[1]-outage[0]:.1f} s of dropped probes)")
    # heal time: first success after the outage, and the settled post-heal latency
    after = (ts > outage[1]) & (ok == 1)
    if after.any():
        heal_t = ts[after][0]
        print(f"first success after outage at {heal_t:.1f} s "
              f"(gap from last good probe before outage)")
        post = rtt[(ts > heal_t) & (ok == 1)]
        print(f"post-heal median latency: {np.nanmedian(post):.2f} ms "
              "(compare with pre-failure to see the longer route)")
    if fail_t is not None:
        print(f"(induced failure marker at {fail_t:.1f} s)")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("mode", choices=["sim", "analyze"])
    ap.add_argument("csv")
    ap.add_argument("--fail-at", type=float, default=None)
    a = ap.parse_args()
    if a.mode == "sim":
        sim(a.csv); return
    ts, hops, rtt, ok = load(a.csv)
    print(f"{len(ts)} probes over {ts[-1]-ts[0]:.0f} s, overall loss "
          f"{100*(1-ok.mean()):.1f}%\n")
    per_hop_summary(hops, rtt, ok); print()
    fit_latency(hops, rtt, ok); print()
    recovery(ts, ok, rtt, a.fail_at)


if __name__ == "__main__":
    main()
