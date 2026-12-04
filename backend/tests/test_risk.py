import math

import pytest

from aurel.risk import expected_loss, simulate_policy


def test_expected_loss_uses_fractional_assumptions():
    assert expected_loss(0.2, 0.45, 10_000) == pytest.approx(900)


@pytest.mark.parametrize(
    "values",
    [(-0.1, 0.4, 100), (1.1, 0.4, 100), (0.2, 1.1, 100), (0.2, 0.4, -1), (math.nan, 0.4, 100)],
)
def test_expected_loss_rejects_invalid_values(values):
    with pytest.raises(ValueError):
        expected_loss(*values)


def test_policy_keeps_review_applicants_separate():
    result = simulate_policy([0.1, 0.5, 0.9], 0.3, 0.7)
    assert (result["approve"], result["manual_review"], result["reject"]) == (1, 1, 1)


def test_policy_rejects_overlapping_thresholds():
    with pytest.raises(ValueError):
        simulate_policy([0.5], 0.8, 0.2)
