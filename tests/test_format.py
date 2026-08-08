from clientreport.format import format_delta, format_value


def test_currency():
    assert format_value(1234, "currency") == "$1,234"
    assert format_value(1234.5, "currency") == "$1,234.50"


def test_percent():
    assert format_value(61.42, "percent") == "61.4%"


def test_compact():
    assert format_value(1500, "compact") == "1.5K"
    assert format_value(2_500_000, "compact") == "2.5M"
    assert format_value(950, "compact") == "950"


def test_duration():
    assert format_value(142, "duration") == "2:22"
    assert format_value(3725, "duration") == "1:02:05"


def test_number_with_unit():
    assert format_value(42, "number", unit="calls") == "42 calls"


def test_delta_sign():
    assert format_delta(12.34) == "+12.3%"
    assert format_delta(-5).startswith("−")  # real minus sign
    assert format_delta(None) == "—"
