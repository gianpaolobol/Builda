"""Replay bounded topology review with independent stdlib exact oracles.

Run ``python -m benchmarks.topology_review`` from the repository root.
Synthetic probes are diagnostic regression cases, not a geographic holdout.
Timings are observations only; there is no hardware-dependent timing gate.
"""

import argparse
from fractions import Fraction
from hashlib import sha256
import json
import math
from pathlib import Path
import platform
import random
from time import perf_counter
from unittest.mock import patch

from builda import geometry
from builda.natural import natural_tile

SEED = 28112026
ROOT = Path(__file__).resolve().parents[1]


def exact_orientation(a, b, c):
    """Always rationalize original coordinates, independent of production."""
    ax, ay = map(Fraction, a)
    bx, by = map(Fraction, b)
    cx, cy = map(Fraction, c)
    cross = (bx - ax) * (cy - ay) - (by - ay) * (cx - ax)
    return (cross > 0) - (cross < 0)


def exact_area(ring):
    # Deliberately use the untranslated shoelace formula, unlike production.
    area = sum(
        Fraction(a[0]) * Fraction(b[1]) - Fraction(b[0]) * Fraction(a[1])
        for a, b in zip(ring, ring[1:])
    )
    return (area > 0) - (area < 0)


def within(a, b, p):
    return all(min(a[i], b[i]) <= p[i] <= max(a[i], b[i]) for i in (0, 1))


def exact_intersection(a, b, c, d):
    turns = [exact_orientation(a, b, c), exact_orientation(a, b, d),
             exact_orientation(c, d, a), exact_orientation(c, d, b)]
    if any(turn == 0 and within(start, end, point) for turn, start, end, point in (
        (turns[0], a, b, c), (turns[1], a, b, d),
        (turns[2], c, d, a), (turns[3], c, d, b),
    )):
        return True
    return turns[0] * turns[1] < 0 and turns[2] * turns[3] < 0


def exact_simple_ring(ring):
    """Exhaustive all-pairs oracle; no production sweep/predicate reuse."""
    points = ring[:-1]
    n = len(points)
    if len(set(map(tuple, points))) != n:
        return False
    for i, b in enumerate(points):
        a, c = points[i - 1], points[(i + 1) % n]
        if exact_orientation(a, b, c) == 0 and (within(a, b, c) or within(b, c, a)):
            return False
    for i in range(n):
        for j in range(i + 1, n):
            if j == i + 1 or (i == 0 and j == n - 1):
                continue
            if exact_intersection(points[i], points[(i + 1) % n],
                                  points[j], points[(j + 1) % n]):
                return False
    return True


def accepted(ring, budget=geometry.MAX_TOPOLOGY_COMPARISONS):
    try:
        return True, geometry.validate_simple_ring(ring, budget)
    except ValueError as error:
        return False, str(error)


def ring_probes(seed):
    rng = random.Random(seed)
    cases = []
    for _ in range(2000):
        points = [[rng.randint(-8, 8), rng.randint(-8, 8)]
                  for _ in range(rng.randint(3, 13))]
        cases.append(points + [points[0]])
    for _ in range(1000):
        angles = sorted(rng.uniform(0, math.tau) for _ in range(rng.randint(3, 16)))
        points = [[rng.uniform(0.1, 1) * math.cos(angle),
                   rng.uniform(0.1, 1) * math.sin(angle)] for angle in angles]
        cases.append(points + [points[0]])
    false_accepts = false_rejects = oracle_accepted = 0
    for ring in cases:
        expected = exact_simple_ring(ring)
        actual, _ = accepted(ring)
        oracle_accepted += expected
        false_accepts += actual and not expected
        false_rejects += expected and not actual
    return {"cases": len(cases), "oracle_accepted": oracle_accepted,
            "false_accepts": false_accepts, "false_rejects": false_rejects}


def orientation_probes(seed):
    rng = random.Random(seed)
    mismatches = 0
    for _ in range(5000):
        a = [rng.uniform(-180, 180), rng.uniform(-90, 90)]
        delta = [rng.uniform(-1e-7, 1e-7), rng.uniform(-1e-7, 1e-7)]
        b = [a[i] + delta[i] for i in (0, 1)]
        factor = rng.uniform(-3, 3)
        c = [a[i] + factor * delta[i] for i in (0, 1)]
        c[1] += rng.choice((0, -1e-14, 1e-14))
        mismatches += geometry.orientation(a, b, c) != exact_orientation(a, b, c)
    return {"cases": 5000, "mismatches": mismatches}


def area_probes(seed):
    rng = random.Random(seed)
    mismatches = 0
    for _ in range(5000):
        count = rng.randrange(3, 18)
        ox, oy = rng.uniform(-179, 179), rng.uniform(-89, 89)
        scale = 10 ** rng.uniform(-12, 0)
        points = [[ox + rng.uniform(-1, 1) * scale,
                   oy + rng.uniform(-1, 1) * scale] for _ in range(count)]
        ring = points + [points[0]]
        mismatches += geometry.ring_orientation(ring) != exact_area(ring)
    for _ in range(2000):
        scale, h = 10 ** rng.uniform(-200, -2), 10 ** rng.uniform(-200, -2)
        ring = [[0., 0.], [scale, h], [2 * scale, 2 * h],
                [scale, math.nextafter(h, math.inf)], [0., 0.]]
        mismatches += geometry.ring_orientation(ring) != exact_area(ring)
    return {"cases": 7000, "slender_underflow_cases": 2000, "mismatches": mismatches}


def budget_probes():
    ring = [[0, 0], [1, 0], [1, 1], [0, 1], [0, 0]]
    comparisons = geometry.validate_simple_ring(ring, 1000)
    ring_results = []
    for budget in range(comparisons + 2):
        actual, result = accepted(ring, budget)
        ring_results.append({"budget": budget, "accepted": actual, "result": result,
                             "passed": comparisons == 5 and actual == (budget >= comparisons)
                             and (result == comparisons if actual else
                                  "comparison budget exceeded" in result)})
    elements = [dict(type="way", id=i + 1, version=1,
                     timestamp="2026-11-28T00:00:00Z", tags={"natural": "water"},
                     geometry=[{"lon": p[0] + i * 2, "lat": p[1]} for p in ring])
                for i in range(2)]
    snapshot = {"acquired_at": "2026-11-28T00:00:00Z", "elements": elements}
    tile_results = []
    for budget in (2 * comparisons - 1, 2 * comparisons, 2 * comparisons + 1):
        with patch("builda.natural.MAX_TOPOLOGY_COMPARISONS", budget):
            try:
                tile = natural_tile(snapshot, "synthetic-budget")
                actual, result = True, tile["topology_comparisons"]
            except ValueError as error:
                actual, result = False, str(error)
        tile_results.append({"budget": budget, "accepted": actual, "result": result,
                             "passed": comparisons == 5 and actual == (budget >= 2 * comparisons)
                             and (result == 2 * comparisons if actual else
                                  "comparison budget exceeded" in result)})
    return {"rectangle_comparisons": comparisons, "ring": ring_results,
            "shared_tile": tile_results}


def edge_probes():
    cases = {
        "adjacent_overlap": [[0, 0], [3, 0], [1, 0], [3, 3], [0, 3], [0, 0]],
        "interior_repeat": [[0, 0], [3, 0], [3, 3], [0, 0], [0, 3], [0, 0]],
        "nonadjacent_touch": [[0, 0], [3, 0], [3, 3], [1, 0], [0, 3], [0, 0]],
        "crossing": [[0, 0], [3, 3], [0, 3], [2, 0], [0, 0]],
        "zero_area": [[0, 0], [1, 0], [2, 0], [0, 0]],
    }
    return [{"case": name, "oracle_accepted": exact_simple_ring(ring),
             "production_accepted": accepted(ring)[0],
             "passed": not exact_simple_ring(ring) and not accepted(ring)[0]}
            for name, ring in cases.items()]


def capacity_probes():
    rows = []
    for n in (1000, 10000, 40000, 65000):
        points = [[math.cos(math.tau * i / n), math.sin(math.tau * i / n)]
                  for i in range(n)]
        started = perf_counter()
        actual, result = accepted(points + [points[0]])
        # The 65k case intentionally exceeds the comparison ceiling.
        expected = n != 65000
        rows.append({"vertices": n, "accepted": actual, "result": result,
                     "seconds": perf_counter() - started,
                     "passed": actual == expected and
                     (actual or "comparison budget exceeded" in result)})
    return rows


def scaffaiolo_probe():
    source_path = ROOT / "benchmarks/data/osm/scaffaiolo-source-v1.json"
    receipt = json.loads((ROOT / "benchmarks/results/scaffaiolo-natural-v1.json").read_text())
    tile = natural_tile(json.loads(source_path.read_text()), "scaffaiolo-natural")
    return {"content_sha256": tile["content_sha256"],
            "matches_pre_topology_receipt": tile["content_sha256"] == receipt["content_sha256"],
            "features": len(tile["features"]),
            "positions": sum(len(f["geometry"]["coordinates"][0]) for f in tile["features"]),
            "topology_comparisons": tile["topology_comparisons"]}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--seed", type=int, default=SEED)
    args = parser.parse_args()
    started = perf_counter()
    report = {
        "schema": "builda.topology-review.v1", "seed": args.seed,
        "python": platform.python_version(), "platform": platform.platform(),
        "geometry_source_sha256": sha256(Path(geometry.__file__).read_bytes()).hexdigest(),
        "comparison_budget": geometry.MAX_TOPOLOGY_COMPARISONS,
        "rings": ring_probes(args.seed), "orientations": orientation_probes(args.seed),
        "areas": area_probes(args.seed), "edge_cases": edge_probes(),
        "budgets": budget_probes(), "capacity": capacity_probes(),
        "scaffaiolo": scaffaiolo_probe(),
        "scope": "simple planar exterior rings; no inter-feature or hole topology",
        "timing_gate": False,
    }
    report["passed"] = (
        report["rings"]["false_accepts"] == report["rings"]["false_rejects"] == 0
        and report["orientations"]["mismatches"] == report["areas"]["mismatches"] == 0
        and all(row["passed"] for row in report["edge_cases"] + report["capacity"]
                + report["budgets"]["ring"] + report["budgets"]["shared_tile"])
        and report["scaffaiolo"]["matches_pre_topology_receipt"]
    )
    report["elapsed_seconds"] = perf_counter() - started
    print(json.dumps(report, indent=2, allow_nan=False))
    return 0 if report["passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
