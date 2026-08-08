from datetime import date

import pytest

from clientreport.model import Metric, Period, Series


def test_period_preset_length_and_previous():
    p = Period.preset("last_30_days", today=date(2026, 2, 1))
    assert p.days == 30
    assert p.end == date(2026, 1, 31)  # yesterday
    prev = p.previous
    assert prev.days == 30
    assert prev.end == date(2026, 1, 1)  # day before p.start


def test_period_between_validates_order():
    with pytest.raises(ValueError):
        Period.between(date(2026, 2, 1), date(2026, 1, 1))


def test_unknown_preset_raises():
    with pytest.raises(ValueError):
        Period.preset("last_forever")


def test_metric_delta_and_direction():
    up = Metric("Users", 120, previous=100)
    assert round(up.delta, 1) == 20.0
    assert up.is_positive is True

    # Cost going down is good when higher_is_better=False
    cpl = Metric("Cost/lead", 8, previous=10, higher_is_better=False)
    assert cpl.delta < 0
    assert cpl.is_positive is True


def test_metric_delta_none_when_no_baseline():
    assert Metric("x", 5).delta is None
    assert Metric("x", 5, previous=0).delta is None


def test_bad_format_rejected():
    with pytest.raises(ValueError):
        Metric("x", 1, fmt="banana")


def test_series_length_mismatch_rejected():
    with pytest.raises(ValueError):
        Series("bad", ["a", "b"], [1.0])
