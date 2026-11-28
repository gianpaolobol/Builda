"""Reference evaluator. Candidate programs can only consume features."""

from math import fsum

from .contracts import Case
from .program import Program


def mean_absolute_error(program: Program, cases: tuple[Case, ...]) -> float:
    return fsum(abs(program.predict(case.features) - case.target) for case in cases) / len(cases)
