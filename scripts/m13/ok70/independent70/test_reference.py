import math
import pytest

from reference import size

V = [1000.0] * 60


def test_liquid_cap_uses_min_of_last_and_median():
    assert size(100, V, 0, "liquid") == 10.0
    v = [1000.0] * 59 + [600.0]
    assert size(100, v, 0, "liquid") == 6.0
    v = [200.0] * 30 + [1000.0] * 30  # Median 600, letzter 1000
    assert size(100, v, 0, "liquid") == 6.0


def test_raw_is_upper_bound():
    assert size(7, [1e6] * 60, 0, "liquid") == 7


@pytest.mark.parametrize("bad", [None, float("nan"), float("inf"), -1.0, "x"])
def test_bad_volume_blocks_liquid_and_both(bad):
    v = V[:]
    v[10] = bad
    assert size(100, v, 0, "liquid") == 0
    assert size(100, v, 0, "both") == 0
    assert size(100, v, 0, "weekly") == 100


def test_missing_or_wrong_length_blocks():
    assert size(100, V[:59], 0, "liquid") == 0
    assert size(100, V + [1000.0], 0, "both") == 0
    assert size(100, None, 0, "liquid") == 0


def test_weekly_halves_and_ignores_volumes():
    assert size(100, None, 0, "weekly") == 100
    assert size(100, [], 1, "weekly") == 50
    assert size(100, [math.nan], 3, "weekly") == 12.5


def test_both_is_min():
    assert size(1000, V, 0, "both") == 10.0
    assert size(1000, [1e6] * 60, 2, "both") == 250.0


def test_below_five_is_zero():
    assert size(4.99, V, 0, "weekly") == 0
    assert size(100, V, 0, "liquid") == 10
    assert size(100, [499.0] * 60, 0, "liquid") == 0
    assert size(100, V, 5, "weekly") == 0  # 3.125
    assert size(5, V, 0, "weekly") == 5


def test_invalid_args():
    with pytest.raises(ValueError):
        size(100, V, 0, "x")
    with pytest.raises(ValueError):
        size(100, V, -1, "weekly")
    assert size(0, V, 0, "both") == 0
    assert size(math.nan, V, 0, "weekly") == 0
