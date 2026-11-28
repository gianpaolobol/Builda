"""Replay real Work-agent proposals against deterministic search controls."""

import argparse
import json
from pathlib import Path

from benchmarks.compare import BUDGET, SEEDS, git_revision
from builda.evolution import run
from builda.problems import PROBLEM_NAMES, load_problem


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--database", default=Path("agent-replay.sqlite"), type=Path)
    args = parser.parse_args()
    fixture = Path(__file__).with_name("agent_proposals.json")
    requests = json.loads(fixture.read_text(encoding="utf-8"))
    revision = git_revision()
    results = {}
    for name in PROBLEM_NAMES:
        task = load_problem(name)
        data = requests[name]
        proposals = tuple((data["proposer"], program) for program in data["programs"])
        results[name] = {}
        for mode, inputs in (("local", ()), ("agent_assisted", proposals)):
            results[name][mode] = [
                run(task, seed=seed, budget=BUDGET, database=args.database,
                    proposals=inputs, revision=revision)
                for seed in SEEDS
            ]
    print(json.dumps(results, indent=2, allow_nan=False))


if __name__ == "__main__":
    main()
