from random import Random

from .contracts import Case, Problem
from .program import Program

PROBLEM_NAMES = ("calibration", "terrain")


def load_problem(name: str) -> Problem:
    if name == "terrain":
        from .geography import make_problem

        return make_problem()
    if name != "calibration":
        raise ValueError(f"unknown problem: {name}")
    splits = []
    for seed, size in ((1103, 96), (2081, 96), (4013, 192)):
        rng = Random(seed)
        rows = []
        for _ in range(size):
            signal = rng.uniform(-8, 8)
            temperature = rng.uniform(-5, 5)
            noise = rng.uniform(-0.12, 0.12)
            target = 1.5 * signal - 0.6 * temperature + 0.7 + (1.6 if temperature > 1 else 0)
            rows.append(Case((signal, temperature), target + noise))
        splits.append(tuple(rows))
    return Problem(name, 2, Program((10, 0), 0), tuple(splits), 0.20)
