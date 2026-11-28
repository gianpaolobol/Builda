"""Deterministic synthetic benchmark for missing building heights."""

from random import Random

from .contracts import Case, Problem
from .program import Program

# Each strip contains three adjacent 500 m tiles. One complete strip separates
# each pair of splits. The feature vector omits all coordinates and tile IDs.
SPLIT_TILE_COLUMNS = (range(0, 3), range(6, 9), range(12, 15))
BUILDINGS_PER_TILE = 24


def _make_tile(column: int) -> tuple[Case, ...]:
    random = Random(28_11_2026 + column)
    footprint_shift = column // 6 - 1
    cases = []
    for _ in range(BUILDINGS_PER_TILE):
        storey_proxy = random.randint(-4, 4)
        footprint_proxy = random.randint(-3, 3) + footprint_shift
        roof_proxy = random.choice((-1, 1))
        noise = random.randint(-2, 2) / 10
        height = 10 + 0.5 * storey_proxy + 0.3 * footprint_proxy + noise
        if roof_proxy > 0:
            height += 0.6
        cases.append(Case((storey_proxy, footprint_proxy, roof_proxy), height))
    return tuple(cases)


def make_problem() -> Problem:
    splits = tuple(
        tuple(case for column in columns for case in _make_tile(column))
        for columns in SPLIT_TILE_COLUMNS
    )
    return Problem(
        name="synthetic-building-heights-v1",
        feature_count=3,
        baseline=Program(weights=(3, 2, 0), bias=100),
        splits=splits,
        minimum_gain=0.2,
        dataset_version="synthetic-building-tiles-v1",
    )
