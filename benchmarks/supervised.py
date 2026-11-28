"""Deterministic fitted references for the synthetic regression tasks."""

from math import fsum, sqrt

from builda.evaluator import mean_absolute_error
from builda.evolution import bounded
from builda.program import Program


def least_squares(columns: list[list[float]], targets: list[float]) -> list[float] | None:
    """QR via modified Gram-Schmidt, for the small fixed feature vectors."""
    orthogonal = []
    triangular = []
    for column in columns:
        residual = column.copy()
        coefficients = []
        for basis in orthogonal:
            projection = fsum(left * right for left, right in zip(basis, residual))
            coefficients.append(projection)
            residual = [value - projection * base for value, base in zip(residual, basis)]
        norm = sqrt(fsum(value * value for value in residual))
        if norm < 1e-9:
            return None
        triangular.append(coefficients + [norm])
        orthogonal.append([value / norm for value in residual])
    solution = [0.0] * len(columns)
    for index in reversed(range(len(columns))):
        response = fsum(base * y for base, y in zip(orthogonal[index], targets))
        correction = fsum(triangular[j][index] * solution[j] for j in range(index + 1, len(columns)))
        solution[index] = (response - correction) / triangular[index][index]
    return solution


def fit_reference(problem, *, allow_classifier: bool) -> dict:
    development, validation, holdout = problem.splits
    columns = [list(column) for column in zip(*(case.features for case in development))]
    columns.append([1.0] * len(development))
    targets = [case.target for case in development]
    dimensions = [(-1, 0)]
    if allow_classifier:
        dimensions.extend((feature, cut) for feature in range(problem.feature_count) for cut in range(-6, 7))
    candidates = {problem.baseline}
    for feature, cut in dimensions:
        design = columns
        if feature >= 0:
            design = columns + [[float(case.features[feature] > cut) for case in development]]
        solution = least_squares(design, targets)
        if solution is None:
            continue
        values = [bounded(round(value * 10)) for value in solution]
        weights = tuple(values[:problem.feature_count])
        bias = values[problem.feature_count]
        if feature >= 0 and values[-1]:
            candidates.add(Program(weights, bias, feature, cut, values[-1]))
        else:
            candidates.add(Program(weights, bias))
    winner = min(candidates, key=lambda candidate: (
        mean_absolute_error(candidate, validation), candidate.complexity, candidate.fingerprint
    ))
    return {
        "problem": problem.name,
        "allow_classifier": allow_classifier,
        "candidate_fits": len(dimensions),
        "unique_validated": len(candidates),
        "champion": winner.to_dict(),
        "holdout_mae": mean_absolute_error(winner, holdout),
    }
