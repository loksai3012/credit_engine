from __future__ import annotations

import math
from collections.abc import Iterable


def expected_loss(pd_value: float, lgd: float, ead: float) -> float:
    values = (pd_value, lgd, ead)
    if not all(math.isfinite(float(value)) for value in values):
        raise ValueError("PD, LGD, and EAD must be finite.")
    if not 0 <= pd_value <= 1:
        raise ValueError("PD must be between 0 and 1.")
    if not 0 <= lgd <= 1:
        raise ValueError("LGD must be between 0 and 1.")
    if ead < 0:
        raise ValueError("EAD must be nonnegative.")
    return float(pd_value) * float(lgd) * float(ead)


def simulate_policy(
    probabilities: Iterable[float],
    approval_threshold: float,
    rejection_threshold: float,
) -> dict[str, int | float]:
    scores = [float(score) for score in probabilities]
    if any(not math.isfinite(score) or not 0 <= score <= 1 for score in scores):
        raise ValueError("All probabilities must be finite values between 0 and 1.")
    if not 0 <= approval_threshold <= rejection_threshold <= 1:
        raise ValueError("Thresholds must satisfy 0 <= approval <= rejection <= 1.")
    approve = sum(score < approval_threshold for score in scores)
    reject = sum(score >= rejection_threshold for score in scores)
    review = len(scores) - approve - reject
    total = len(scores)
    return {
        "applicants": total,
        "approve": approve,
        "manual_review": review,
        "reject": reject,
        "approval_rate": approve / total if total else 0.0,
        "review_rate": review / total if total else 0.0,
        "rejection_rate": reject / total if total else 0.0,
    }
