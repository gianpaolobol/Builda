"""Compare proposal strategies with fixed seeds and report all runs as JSON."""

import argparse
import json
from pathlib import Path
import platform
from statistics import median
import subprocess

from benchmarks.supervised import fit_reference
from builda.evolution import STRATEGIES, run
from builda.problems import PROBLEM_NAMES, load_problem

SEEDS = (11, 23, 37, 53, 71)
BUDGET = 256


def git_revision() -> str | None:
    try:
        directory = Path(__file__).resolve().parent
        status = subprocess.run(
            ["git", "status", "--porcelain"], cwd=directory,
            capture_output=True, text=True, check=True,
        )
        if status.stdout.strip():
            return None
        return subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=directory, text=True).strip()
    except (OSError, subprocess.CalledProcessError):
        return None


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--database", default=Path("benchmark.sqlite"), type=Path)
    args = parser.parse_args()
    revision = git_revision()
    results = []
    supervised = []
    for name in PROBLEM_NAMES:
        problem = load_problem(name)
        supervised.extend(fit_reference(problem, allow_classifier=flag) for flag in (False, True))
        for strategy in STRATEGIES:
            runs = [
                run(problem, seed=seed, budget=BUDGET, database=args.database,
                    strategy=strategy, revision=revision)
                for seed in SEEDS
            ]
            results.append({
                "problem": name,
                "strategy": strategy,
                "median_holdout_mae": median(row["champion_holdout_mae"] for row in runs),
                "median_evaluations": median(row["evaluations"] for row in runs),
                "median_search_seconds": median(row["elapsed_seconds"] for row in runs),
                "gate_passes": sum(row["accepted"] for row in runs),
                "runs": runs,
            })
    print(json.dumps({
        "python": platform.python_version(), "platform": platform.platform(),
        "git_revision": revision, "seeds": SEEDS, "proposal_budget": BUDGET, "results": results, "supervised_references": supervised,
    }, indent=2, allow_nan=False))


if __name__ == "__main__":
    main()
