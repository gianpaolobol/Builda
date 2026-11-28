from dataclasses import dataclass
from hashlib import sha256
import json
from math import isfinite

from .program import MAX_INPUT, Program


@dataclass(frozen=True)
class Case:
    features: tuple[float, ...]
    target: float


@dataclass(frozen=True)
class Problem:
    name: str
    feature_count: int
    baseline: Program
    splits: tuple[tuple[Case, ...], tuple[Case, ...], tuple[Case, ...] | None]
    minimum_gain: float
    dataset_version: str = "synthetic-v1"

    def __post_init__(self) -> None:
        if self.feature_count != len(self.baseline.weights):
            raise ValueError("baseline arity differs from problem contract")
        if len(self.splits) != 3 or not 0 <= self.minimum_gain <= 1:
            raise ValueError("expected three splits and a gain fraction")
        for index, rows in enumerate(self.splits):
            if index == 2 and rows is None:
                continue
            if not 1 <= len(rows) <= 2048:
                raise ValueError("split size outside supported bounds")
            for row in rows:
                if type(row.target) not in (int, float) or abs(row.target) > MAX_INPUT or not isfinite(row.target):
                    raise ValueError("invalid target")
                self.baseline.predict(row.features)

    @property
    def dataset_sha256(self) -> str:
        splits = [
            [(row.features, row.target) for row in split] if split is not None else None
            for split in self.splits
        ]
        return sha256(json.dumps(splits, separators=(",", ":")).encode()).hexdigest()
