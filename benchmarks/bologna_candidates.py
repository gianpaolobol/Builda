"""Development-only bounded LAD proposals for existing numeric programs.

Each coordinate is minimized exactly on the integer coefficient interval,
using the weighted median of residual-to-feature ratios. Repeated sweeps
converge to a coordinate-wise optimum, which can differ from the global one.
The candidate pool includes a constant, an affine fit and up to three
integer thresholds for each feature. No validation or test labels enter it.
"""

from math import ceil, floor, fsum
from statistics import median

from builda.contracts import Case, Problem
from builda.evaluator import mean_absolute_error
from builda.program import MAX_COEFFICIENT, Program

MAX_SWEEPS = 12
MAX_CANDIDATES = 32


def _integer_median(column: list[float], residuals: list[float], current: int) -> int:
    ratios = sorted(
        (max(-MAX_COEFFICIENT, min(MAX_COEFFICIENT, residual / feature)), abs(feature))
        for feature, residual in zip(column, residuals) if feature
    )
    if not ratios:
        return current
    midpoint = fsum(weight for _, weight in ratios) / 2
    cumulative = 0.0
    centre = ratios[-1][0]
    for ratio, weight in ratios:
        cumulative += weight
        if cumulative >= midpoint:
            centre = ratio
            break
    choices = {
        current,
        max(-MAX_COEFFICIENT, min(MAX_COEFFICIENT, floor(centre))),
        max(-MAX_COEFFICIENT, min(MAX_COEFFICIENT, ceil(centre))),
    }

    def objective(value: int) -> tuple[float, bool, int, int]:
        error = fsum(abs(residual - value * feature) for feature, residual in zip(column, residuals))
        return error, value != current, abs(value), value

    return min(choices, key=objective)


def _fit(
    training: tuple[Case, ...], initial: Program, feature: int = -1, threshold: int = 0
) -> Program:
    columns = [list(column) for column in zip(*(case.features for case in training))]
    columns.append([1.0] * len(training))
    values = [*initial.weights, initial.bias]
    if feature >= 0:
        columns.append([float(case.features[feature] > threshold) for case in training])
        values.append(0)
    residuals = [
        10 * case.target - fsum(value * column[index] for value, column in zip(values, columns))
        for index, case in enumerate(training)
    ]
    for _ in range(MAX_SWEEPS):
        changed = False
        for index, column in enumerate(columns):
            partial = [
                residual + values[index] * feature_value
                for residual, feature_value in zip(residuals, column)
            ]
            updated = _integer_median(column, partial, values[index])
            if updated != values[index]:
                residuals = [
                    residual - updated * feature_value
                    for residual, feature_value in zip(partial, column)
                ]
                values[index] = updated
                changed = True
        if not changed:
            break
    dimension = len(initial.weights)
    weights = tuple(values[:dimension])
    bias = values[dimension]
    if feature >= 0 and values[-1]:
        return Program(weights, bias, feature, threshold, values[-1])
    return Program(weights, bias)


def generate_candidates(training: tuple[Case, ...]) -> tuple[Program, ...]:
    """Fit at most 26 typed proposals using only development cases.

    Inputs use the existing problem feature space. For the Bologna diagnostic
    these are log area and log perimeter. This routine leaves that encoding
    unchanged so the parent experiment can compare the same features.
    """
    if not training:
        raise ValueError("development cases are required")
    dimension = len(training[0].features)
    baseline = Program((0,) * dimension, 0)
    # Reuse the problem contract for row, target, feature and size validation.
    Problem("lad-proposal-validation", dimension, baseline, (training, training, None), 0.0)
    bias = max(-MAX_COEFFICIENT, min(MAX_COEFFICIENT, round(10 * median(case.target for case in training))))
    constant = Program((0,) * dimension, bias)
    affine = _fit(training, constant)
    candidates = {constant, affine}
    for feature in range(dimension):
        values = sorted(case.features[feature] for case in training)
        thresholds = {
            max(-MAX_COEFFICIENT, min(MAX_COEFFICIENT, floor(values[(len(values) - 1) * quartile // 4])))
            for quartile in (1, 2, 3)
        }
        for threshold in sorted(thresholds):
            if values[0] <= threshold < values[-1]:
                candidates.add(_fit(training, affine, feature, threshold))
    return tuple(sorted(
        candidates,
        key=lambda candidate: (
            mean_absolute_error(candidate, training), candidate.complexity, candidate.fingerprint
        ),
    )[:MAX_CANDIDATES])
