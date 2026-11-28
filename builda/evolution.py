"""Budgeted deterministic search over bounded programs."""

from dataclasses import dataclass, replace
from pathlib import Path
from random import Random
from time import perf_counter

from . import __version__
from .contracts import Problem
from .evaluator import mean_absolute_error
from .memory import ExperimentJournal, code_fingerprint, save_receipt
from .program import MAX_COEFFICIENT, Program

STRATEGIES = ("baseline", "classifier", "rules", "random", "evolution")
POPULATION_SIZE = 12


@dataclass(frozen=True)
class ScoredProgram:
    program: Program
    error: float

    @property
    def order(self) -> tuple[float, int, str]:
        return self.error, self.program.complexity, self.program.fingerprint


def mutate(program: Program, rng: Random, strategy: str) -> Program:
    step = rng.choice((-8, -4, -2, -1, 1, 2, 4, 8))
    dimension = len(program.weights)
    slots = ["weight"] * dimension + ["bias"] if strategy != "classifier" else []
    if strategy != "rules":
        slots += ["split"] if program.split_feature == -1 else ["split", "threshold", "offset"]
    slot = rng.choice(slots)
    if slot == "split":
        if program.split_feature >= 0:
            return replace(program, split_feature=-1, split_at=0, split_offset=0)
        return replace(program, split_feature=rng.randrange(dimension), split_at=rng.randint(-4, 4),
                       split_offset=step)
    if slot == "threshold":
        return replace(program, split_at=bounded(program.split_at + step))
    if slot == "offset":
        offset = bounded(program.split_offset + step)
        if offset == 0:
            return replace(program, split_feature=-1, split_at=0, split_offset=0)
        return replace(program, split_offset=offset)
    if slot == "bias":
        return replace(program, bias=bounded(program.bias + step))
    weights = list(program.weights)
    index = rng.randrange(dimension)
    weights[index] = bounded(weights[index] + step)
    return replace(program, weights=tuple(weights))


def bounded(value: int) -> int:
    return max(-MAX_COEFFICIENT, min(MAX_COEFFICIENT, value))


def select_population(scored: list[ScoredProgram]) -> list[ScoredProgram]:
    # Keep the best program in each complexity class as well as low-error
    # alternatives. Dominated classes can still supply useful parents.
    ordered = sorted(scored, key=lambda candidate: candidate.order)
    by_complexity = {}
    for candidate in ordered:
        by_complexity.setdefault(candidate.program.complexity, candidate)
    diverse = list(by_complexity.values())[: POPULATION_SIZE // 2]
    chosen = set(diverse)
    return (diverse + [candidate for candidate in ordered if candidate not in chosen])[:POPULATION_SIZE]


def propose(baseline: Program, population: list[ScoredProgram], rng: Random, strategy: str):
    if strategy == "random":
        # Independent draws around the baseline, with a mixture of mutation depths.
        program = baseline
        for _ in range(rng.randint(1, 10)):
            program = mutate(program, rng, strategy)
        return program, [baseline.fingerprint]
    # Tournament selection favours quality while retaining low-complexity parents.
    parent = min(rng.choices(population, k=3), key=lambda candidate: candidate.order).program
    parents = [parent.fingerprint]
    if strategy in ("rules", "evolution") and len(population) > 1 and rng.random() < 0.20:
        donor = rng.choice(population).program
        weights = tuple(rng.choice(pair) for pair in zip(parent.weights, donor.weights))
        parent = replace(parent, weights=weights, bias=rng.choice((parent.bias, donor.bias)))
        parents.append(donor.fingerprint)
    return mutate(parent, rng, strategy), parents


def pareto_front(scored: list[ScoredProgram]) -> list[ScoredProgram]:
    ordered = sorted(scored, key=lambda candidate: (candidate.program.complexity, candidate.order))
    front = []
    best_error = float("inf")
    for candidate in ordered:
        if candidate.error < best_error:
            front.append(candidate)
            best_error = candidate.error
    return front


def run(
    problem: Problem, *, seed: int, budget: int, database: Path, strategy: str = "evolution",
    revision: str | None = None,
    proposals: tuple[tuple[str, dict], ...] = (),
) -> dict:
    if type(seed) is not int or not 0 <= seed <= 2**32 - 1:
        raise ValueError("seed outside supported bounds")
    if type(budget) is not int or not 1 <= budget <= 512:
        raise ValueError("budget outside supported bounds")
    if strategy not in STRATEGIES:
        raise ValueError("unknown search strategy")
    if strategy in ("classifier", "rules") and problem.baseline.split_feature >= 0:
        raise ValueError("ablation requires a baseline without a classifier")

    if len(proposals) > budget or (proposals and strategy != "evolution"):
        raise ValueError("external proposals require evolution and share its budget")
    for source, _ in proposals:
        if type(source) is not str or not 1 <= len(source) <= 64 or not source.isascii() or not all(
            char.isalnum() or char in "_-." for char in source
        ):
            raise ValueError("invalid proposer identifier")

    metadata = {
        "engine_version": __version__, "git_revision": revision, "code_sha256": code_fingerprint(),
        "problem": problem.name, "dataset_version": problem.dataset_version,
        "dataset_sha256": problem.dataset_sha256, "seed": seed,
        "budget": budget, "strategy": strategy, "baseline": problem.baseline.to_dict(),
        "proposers": sorted({source for source, _ in proposals}),
    }
    with ExperimentJournal(database, metadata) as journal:
        return _search(problem, seed, budget, database, strategy, revision, proposals, journal)


def _search(problem, seed, budget, database, strategy, revision, proposals, journal) -> dict:
    start = perf_counter()
    rng = Random(seed)
    development, validation, holdout = problem.splits
    baseline = problem.baseline
    initial = ScoredProgram(baseline, mean_absolute_error(baseline, development))
    scored = [initial]
    population = [initial]
    seen = {baseline.fingerprint}
    attempts = []
    for ordinal in range(0 if strategy == "baseline" else budget):
        source = "local_deterministic"
        if ordinal < len(proposals):
            source, data = proposals[ordinal]
            try:
                candidate = Program.from_dict(data)
                if len(candidate.weights) != problem.feature_count:
                    raise ValueError("proposal arity differs from problem contract")
            except ValueError as error:
                rejected = {"proposer": source, "status": "invalid", "reason": str(error)}
                journal.record_trial(ordinal, rejected)
                attempts.append(rejected)
                continue
            parents = [baseline.fingerprint]
        else:
            candidate, parents = propose(baseline, population, rng, strategy)
        fingerprint = candidate.fingerprint
        trial = {
            "program": candidate.to_dict(), "fingerprint": fingerprint, "parents": parents,
            "proposer": source,
        }
        if fingerprint in seen:
            duplicate = {**trial, "status": "duplicate"}
            journal.record_trial(ordinal, duplicate)
            attempts.append(duplicate)
            continue
        seen.add(fingerprint)
        journal.record_trial(ordinal, {**trial, "status": "evaluating"})
        error = mean_absolute_error(candidate, development)
        evaluated = {**trial, "status": "scored", "development_mae": error}
        journal.record_trial(ordinal, evaluated)
        attempts.append(evaluated)
        scored.append(ScoredProgram(candidate, error))
        population = select_population(scored)

    front = pareto_front(scored)
    shortlist = select_population(scored)
    finalists = {entry.program for entry in [initial, *front, *shortlist]}
    validation_scores = [ScoredProgram(program, mean_absolute_error(program, validation))
                         for program in finalists]
    champion = min(validation_scores, key=lambda candidate: candidate.order)
    baseline_error = holdout_error = gain = None
    accepted = False
    decision = "awaiting_holdout"
    if holdout is not None:
        baseline_error = mean_absolute_error(baseline, holdout)
        holdout_error = mean_absolute_error(champion.program, holdout)
        gain = (baseline_error - holdout_error) / baseline_error if baseline_error else 0.0
        accepted = holdout_error < baseline_error and gain >= problem.minimum_gain
        decision = "threshold_met" if accepted else "insufficient_holdout_gain"
    result = {
        "schema": "builda.experiment.v1",
        "id": journal.id,
        "engine_version": __version__,
        "git_revision": revision,
        "code_sha256": journal.metadata["code_sha256"],
        "problem": problem.name,
        "dataset_version": problem.dataset_version,
        "dataset_sha256": problem.dataset_sha256,
        "seed": seed,
        "budget": budget,
        "strategy": strategy,
        "proposer": "mixed" if proposals else "local_deterministic",
        "external_proposers": sorted({source for source, _ in proposals}),
        "external_proposals": len(proposals),
        "model": None,
        "provider_cost": None if proposals else 0,
        "baseline": baseline.to_dict(),
        "champion": champion.program.to_dict(),
        "champion_sha256": champion.program.fingerprint,
        "baseline_holdout_mae": baseline_error,
        "champion_validation_mae": champion.error,
        "champion_holdout_mae": holdout_error,
        "relative_gain": gain,
        "minimum_gain": problem.minimum_gain,
        "accepted": accepted,
        "decision": decision,
        "evaluations": len(scored),
        "duplicates": sum(trial["status"] == "duplicate" for trial in attempts),
        "invalid_proposals": sum(trial["status"] == "invalid" for trial in attempts),
        "elapsed_seconds": perf_counter() - start,
        "development_pareto_front": [
            {"fingerprint": entry.program.fingerprint, "mae": entry.error,
             "complexity": entry.program.complexity}
            for entry in front
        ],
    }
    save_receipt(database, result, attempts)
    return result
