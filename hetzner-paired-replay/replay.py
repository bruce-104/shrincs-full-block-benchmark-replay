#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Render the matched full-block tables from recorded numeric samples."""
import csv
import hashlib
from collections import Counter, defaultdict
from pathlib import Path
from statistics import median

HERE = Path(__file__).resolve().parent
COUNTS = {"sl": 623, "even": 312, "light": 62, "equal": 0}
TITLES = {
    "auto": "AUTO, public wrapper before and after dispatch changes",
    "mix": "MIX, separate comparisons on the same guest",
}


def require(condition, reason):
    if not condition:
        raise ValueError(reason)


def records(name, header):
    path = HERE / name
    with path.open(encoding="ascii", newline="") as stream:
        reader = csv.DictReader(stream)
        require(reader.fieldnames == header.split(), name)
        for row in reader:
            require(None not in row and None not in row.values(), "incomplete CSV")
            yield row


def design():
    for phase in TITLES:
        for arm in COUNTS:
            if phase == "auto":
                n, routes = 24, ("before", "after")
            elif arm == "light":
                n, routes = 120, ("A", "C", "B", "R")
            elif arm == "equal":
                n, routes = 30, ("A", "B")
            else:
                continue
            for workers in (4, 8):
                yield (phase, "SHA-NI", workers, arm), (n, routes)


def p95(values):
    # Nearest rank ceil(0.95*n), with rank one the smallest sample.
    return sorted(values)[(95 * len(values) - 1) // 100]


def summarize(pairs):
    old, new = zip(*pairs)
    cpu_changes = [100 * (b[0] - a[0]) / a[0] for a, b in pairs]
    cpu = [[t[0] for t in side] for side in (old, new)]
    wall = [[t[1] for t in side] for side in (old, new)]
    return (len(pairs), median(cpu[0]) / 1000, median(cpu[1]) / 1000,
            median(b[0] - a[0] for a, b in pairs) / 1000, median(cpu_changes), median(wall[0]) / 1e6, median(wall[1]) / 1e6,
            p95(wall[0]) / 1e6, p95(wall[1]) / 1e6)


def results():
    fixtures = {}
    for r in records("fixtures.csv", "fixture shrincs schnorr weight block block_sha256"):
        key = r["fixture"]
        require(key not in fixtures and key[-1] in "012", key)
        sl = COUNTS[key[:-1]]
        require(int(r["shrincs"]) == sl and int(r["schnorr"]) == 623 - sl, key)
        require(int(r["weight"]) == 944 + sl * 6418 + (623 - sl) * 686, key)
        for col in ("block", "block_sha256"):
            require(len(bytes.fromhex(r[col])) == 32, col)
        fixtures[key] = r["block"]
    require(len(set(fixtures.values())) == 12, "fixture inventory")
    cells = defaultdict(lambda: defaultdict(dict))
    columns = "phase backend workers fixture group position route cpu_us wall_ns process_ns caller_ns"
    for r in records("samples.csv", columns):
        fixture, route = r["fixture"], r["route"]
        key = (r["phase"], r["backend"], int(r["workers"]), fixture[:-1])
        group, position = int(r["group"]), int(r["position"])
        cpu, wall = int(r["cpu_us"]), int(r["wall_ns"])
        require(fixture in fixtures and min(cpu, wall) > 0 and min(group, position) >= 0, key)
        require(int(r["process_ns"]) >= int(r["caller_ns"]) > 0, key)
        group_rows = cells[key][group]
        require(route not in group_rows, "duplicate route")
        group_rows[route] = (cpu, wall, fixture, position)
    plan = dict(design())
    require(cells.keys() == plan.keys(), "unexpected comparison set")
    for key, (n, routes) in plan.items():
        groups = cells[key]
        require(len(groups) == n, key)
        counts = Counter()
        for group in groups.values():
            require(set(group) == set(routes), "incomplete match")
            require(len({r[2] for r in group.values()}) == 1, "mismatched block")
            require(len({r[3] for r in group.values()}) == len(routes), "position collision")
            counts[group[routes[0]][2]] += 1
        require(sorted(counts.values()) == [n // 3] * 3, "fixture allocation")
        for test in routes[1:]:
            pairs = [(g[routes[0]], g[test]) for g in groups.values()]
            yield (*key, routes[0], test), summarize(pairs)


def render():
    lines = ["# Recorded full-block results", "",
             "Times are milliseconds per block. CPU and wall columns show medians.",
             "CPU changes are medians of per-pair differences and percentages. Negative means less CPU.",
             "Each worker count excludes the participating caller. Each row has 623 inputs.", ""]
    previous = None
    for (phase, backend, workers, arm, a, b), values in results():
        if phase != previous:
            lines.extend(["## " + TITLES[phase], "",
                          "| SHA | SHRINCS / Schnorr | Workers | Paths | Pairs | CPU old / new | CPU delta | CPU change | Wall old / new | Wall p95 old / new |",
                          "|---|---:|---:|---|---:|---:|---:|---:|---:|---:|"])
            previous = phase
        sl = COUNTS[arm]
        n, c0, c1, delta, pct, w0, w1, t0, t1 = values
        change = f"{pct:+.2f}%" if abs(pct) >= 0.005 else "0.00%"
        lines.append(f"| {backend} | {sl} / {623-sl} | {workers} | {a} to {b} | {n} | "
                     f"{c0:.3f} / {c1:.3f} | {delta:+.4f} | {change} | {w0:.3f} / {w1:.3f} | {t0:.3f} / {t1:.3f} |")
    rows = list(records("samples.csv", "phase backend workers fixture group position route cpu_us wall_ns process_ns caller_ns"))
    selected = [r for r in rows if r["phase"] == "auto" and r["workers"] == "4" and r["fixture"].startswith("equal")]
    late = max((r for r in selected if r["route"] == "after"), key=lambda r: int(r["wall_ns"]))
    old, = [r for r in selected if r["group"] == late["group"] and r["route"] == "before"]
    def rest(row):
        return (int(row["process_ns"]) - int(row["caller_ns"])) / 1e6
    lines.extend(["", "## Slowest four-worker AUTO all-Schnorr candidate sample", "",
                  f"Group {late['group']}, {late['fixture']}. Wall time {int(late['wall_ns']) / 1e6:.3f} ms, "
                  f"caller CPU {int(late['caller_ns']) / 1e6:.3f} ms. Estimated non-caller CPU changed by "
                  f"{rest(late) - rest(old):+.3f} ms against its paired baseline. This maximum is distinct from p95."])
    return "\n".join(lines) + "\n"


if __name__ == "__main__":
    for line in (HERE / "SHA256SUMS").read_text(encoding="ascii").splitlines():
        digest, name = line.split("  ")
        if name in ("fixtures.csv", "samples.csv"):
            require(hashlib.sha256((HERE / name).read_bytes()).hexdigest() == digest, name)
    print(render(), end="")
