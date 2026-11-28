"""Bounded interpreter for numeric programs. Candidates are data."""

from dataclasses import asdict, dataclass
from hashlib import sha256
import json
from math import isfinite

MAX_FEATURES = 8
MAX_INPUT = 10_000
MAX_COEFFICIENT = 100


@dataclass(frozen=True)
class Program:
    weights: tuple[int, ...]
    bias: int
    split_feature: int = -1
    split_at: int = 0
    split_offset: int = 0

    def __post_init__(self) -> None:
        if type(self.weights) is not tuple or not 1 <= len(self.weights) <= MAX_FEATURES:
            raise ValueError("expected one to eight weights")
        for value in (*self.weights, self.bias, self.split_at, self.split_offset):
            if type(value) is not int or abs(value) > MAX_COEFFICIENT:
                raise ValueError("operands must be bounded integers")
        if type(self.split_feature) is not int or not -1 <= self.split_feature < len(self.weights):
            raise ValueError("invalid split feature")
        if self.split_feature == -1 and (self.split_at or self.split_offset):
            raise ValueError("disabled classifier requires zero threshold and offset")
        if self.split_feature >= 0 and not self.split_offset:
            raise ValueError("enabled classifier requires a nonzero offset")

    @classmethod
    def from_dict(cls, data: dict) -> "Program":
        if type(data) is not dict or set(data) != {
            "weights", "bias", "split_feature", "split_at", "split_offset"
        }:
            raise ValueError("unexpected program fields")
        if type(data["weights"]) not in (tuple, list):
            raise ValueError("weights must be an array")
        return cls(**{**data, "weights": tuple(data["weights"])})

    def to_dict(self) -> dict:
        return {**asdict(self), "weights": list(self.weights)}

    @property
    def fingerprint(self) -> str:
        return sha256(json.dumps(self.to_dict(), sort_keys=True).encode()).hexdigest()

    @property
    def complexity(self) -> int:
        return sum(weight != 0 for weight in self.weights) + (self.bias != 0) + (
            2 if self.split_feature >= 0 else 0
        )

    def predict(self, features: tuple[float, ...]) -> float:
        if len(features) != len(self.weights):
            raise ValueError("wrong feature count")
        for value in features:
            if type(value) not in (int, float) or abs(value) > MAX_INPUT or not isfinite(value):
                raise ValueError("invalid numeric input")
        result = self.bias + sum(weight * value for weight, value in zip(self.weights, features))
        if self.split_feature >= 0 and features[self.split_feature] > self.split_at:
            result += self.split_offset
        return result / 10
