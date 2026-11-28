"""Compare regressors on historical development blocks, without reading the release test."""

import argparse
from collections import defaultdict
from math import hypot
from pathlib import Path
from statistics import mean, median
from time import perf_counter
import json

from benchmarks.bologna import BUDGET, MINIMUM_GAIN, SEED, load_partition, scores
from benchmarks.supervised import fit_reference
from benchmarks.bologna_candidates import generate_candidates
from builda.contracts import Case, Problem
from builda.evolution import run
from builda.program import Program


def nearest_median(training: tuple[Case, ...], case: Case) -> float:
    """Predict from the 15 nearest shapes using log area and log compactness."""
    area, perimeter = case.features

    def distance(neighbour: Case) -> float:
        neighbour_area, neighbour_perimeter = neighbour.features
        area_delta = neighbour_area - area
        return hypot(area_delta, 2 * (neighbour_perimeter - perimeter) - area_delta)

    neighbours = sorted(training, key=distance)[:15]
    return median(neighbour.target for neighbour in neighbours)


def diagnose(snapshot: Path, database: Path, *, lad_proposals: bool = False) -> dict:
    manifest_sha, blocks = load_partition(snapshot, "development")
    names = tuple(blocks)
    folds = []
    weighted_errors = defaultdict(float)
    total_rows = 0
    for index, evaluation in enumerate(names):
        validation = names[(index + 1) % len(names)]
        training = tuple(
            case for name, block in blocks.items()
            if name not in (evaluation, validation) for case in block.values()
        )
        tuning = tuple(blocks[validation].values())
        cases = tuple(blocks[evaluation].values())
        baseline = Program((0, 0), 0)
        problem = Problem(
            f"bologna-development-{evaluation}", 2, baseline,
            (training, tuning, None), MINIMUM_GAIN, manifest_sha,
        )
        fitting_start = perf_counter()
        candidates = generate_candidates(training) if lad_proposals else ()
        fitting_seconds = perf_counter() - fitting_start
        proposals = tuple(("local.lad", candidate.to_dict()) for candidate in candidates)
        result = run(problem, seed=SEED, budget=BUDGET, database=database, proposals=proposals)
        errors = scores(Program.from_dict(result["champion"]), cases)
        rows = errors.pop("rows")

        # Only the comparison evaluator receives the outer fold for scoring.
        comparison = Problem(
            problem.name, 2, baseline, (training, tuning, cases), MINIMUM_GAIN, manifest_sha,
        )
        errors["affine_mae_m"] = fit_reference(comparison, allow_classifier=False)["holdout_mae"]
        errors["affine_threshold_mae_m"] = fit_reference(comparison, allow_classifier=True)["holdout_mae"]
        training_median = median(case.target for case in training)
        errors["training_median_mae_m"] = mean(abs(training_median - case.target) for case in cases)
        errors["nearest_median_mae_m"] = mean(
            abs(nearest_median(training, case) - case.target) for case in cases
        )
        folds.append({
            "evaluation_block": evaluation, "validation_block": validation,
            "rows": rows, "mae_m": errors, "champion_sha256": result["champion_sha256"],
            "proposal_count": len(proposals),
            "proposal_generation_seconds": fitting_seconds,
            "search_seconds": result["elapsed_seconds"],
        })
        for method, error in errors.items():
            weighted_errors[method] += rows * error
        total_rows += rows

    return {
        "protocol": "bologna-ctc-development-spatial-v1",
        "development_manifest_sha256": manifest_sha,
        "evolution_seed": SEED,
        "evolution_budget": BUDGET,
        "lad_proposals": lad_proposals,
        "rows": total_rows,
        "weighted_mae_m": {
            method: error / total_rows for method, error in weighted_errors.items()
        },
        "folds": folds,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("development_snapshot", type=Path)
    parser.add_argument("--database", type=Path, required=True)
    parser.add_argument("--lad-proposals", action="store_true")
    args = parser.parse_args()
    report = diagnose(args.development_snapshot, args.database, lad_proposals=args.lad_proposals)
    print(json.dumps(report, indent=2, allow_nan=False))


if __name__ == "__main__":
    main()
