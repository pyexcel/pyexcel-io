from io import StringIO
from datetime import time, datetime, timedelta

import pytest
from pyexcel_io import get_data
from pyexcel_io.service import (
    date_value,
    time_value,
    float_value,
    boolean_value,
    ods_bool_value,
    ods_date_value,
    ods_time_value,
    ods_float_value,
    throw_exception,
    detect_int_value,
    detect_float_value,
    ods_timedelta_value,
)
from pyexcel_io.constants import MAX_INTEGER
from pyexcel_io.exceptions import IntegerAccuracyLossError

from .nose_tools import eq_, raises


def test_date_util_parse():
    value = "2015-08-17T19:20:00"
    d = date_value(value)
    assert d.strftime("%Y-%m-%dT%H:%M:%S") == "2015-08-17T19:20:00"
    value = "2015-08-17"
    d = date_value(value)
    assert d.strftime("%Y-%m-%d") == "2015-08-17"
    value = "2015-08-17T19:20:59.999999"
    d = date_value(value)
    assert d.strftime("%Y-%m-%dT%H:%M:%S") == "2015-08-17T19:20:59"
    value = "2015-08-17T19:20:59.99999"
    d = date_value(value)
    assert d.strftime("%Y-%m-%dT%H:%M:%S") == "2015-08-17T19:20:59"
    value = "2015-08-17T19:20:59.999999999999999"
    d = date_value(value)
    assert d.strftime("%Y-%m-%dT%H:%M:%S") == "2015-08-17T19:20:59"


def test_issue_8_1():
    # https://github.com/pyexcel/pyexcel-ods3/issues/8
    result = time_value("PT1111")
    eq_(result, None)


@raises(Exception)
def test_invalid_date():
    value = "2015-08-"
    date_value(value)


@raises(Exception)
def test_fake_date_time_10():
    date_value("1234567890")


@raises(Exception)
def test_fake_date_time_19():
    date_value("1234567890123456789")


@raises(Exception)
def test_fake_date_time_20():
    date_value("12345678901234567890")


def test_issue_1_error():
    result = time_value("PT1111")
    eq_(result, None)


def test_detect_int_value():
    result = detect_int_value("123")
    eq_(result, 123)


def test_detect_float_value():
    result = detect_float_value("123.1")
    eq_(result, 123.1)


@pytest.mark.parametrize("text", ["007", "-007", "+0123", "-00", "-0123.5"])
def test_leading_zeros_are_not_a_number(text):
    assert detect_int_value(text) is None
    assert detect_float_value(text) is None


@pytest.mark.parametrize("text", ["0", "-0", "+0", "-10", "+100"])
def test_signed_int_without_leading_zeros(text):
    assert detect_int_value(text) == int(text)


@pytest.mark.parametrize("text", ["0.5", "-0.5", "+0.25", "0.", "-0."])
def test_signed_float_without_leading_zeros(text):
    assert detect_float_value(text) == float(text)


def test_suppression_of_pep_0515_int():
    result = detect_int_value("123_123")
    eq_(result, None)


def test_suppression_of_pep_0515_float():
    result = detect_float_value("123_123.")
    eq_(result, None)
    result = detect_float_value("123_123.1")
    eq_(result, None)


@pytest.mark.parametrize("text", ["-1_000", "+1_000", " 1_000 "])
def test_suppression_of_signed_pep_0515_int(text):
    assert detect_int_value(text) is None
    assert detect_int_value(text, pep_0515_off=False) == int(text)


@pytest.mark.parametrize(
    "text", ["-1_000.5", "+1_000.5", "1.2_5", "1e1_0", "1_000.5_0"]
)
def test_suppression_of_all_pep_0515_float_parts(text):
    assert detect_float_value(text) is None
    assert detect_float_value(text, pep_0515_off=False) == float(text)


def test_csv_numeric_underscore_option():
    content = "-1_000,1.2_5,1e1_0\n"
    data = get_data(StringIO(content), file_type="csv")
    assert list(data.values()) == [[["-1_000", "1.2_5", "1e1_0"]]]
    data = get_data(StringIO(content), file_type="csv", pep_0515_off=False)
    assert list(data.values()) == [[[-1000, 1.25, 1e10]]]


def test_detect_float_value_on_nan():
    result = detect_float_value("NaN", ignore_nan_text=True)
    eq_(result, None)


def test_detect_float_value_on_custom_nan_text():
    result = detect_float_value("NaN", default_float_nan="nan")
    eq_(result, None)


def test_detect_float_value_on_custom_nan_text2():
    result = detect_float_value("nan", default_float_nan="nan")
    eq_(str(result), "nan")


@raises(IntegerAccuracyLossError)
def test_big_int_value():
    ods_float_value(1000000000000000)


@pytest.mark.parametrize("value", [-(10**15), -(2**53 + 1), -(10**30)])
def test_big_negative_int_value(value):
    with pytest.raises(IntegerAccuracyLossError):
        ods_float_value(value)


@pytest.mark.parametrize("value", [-MAX_INTEGER, -1, 0, 1, MAX_INTEGER])
def test_ods_integer_precision_boundaries(value):
    assert ods_float_value(value) == value


@raises(IntegerAccuracyLossError)
def test_throw_exception():
    throw_exception(1000000000000000)


def test_boolean_value():
    fixture = ["true", "false", 1]
    expected = [True, False, 1]

    actual = [boolean_value(element) for element in fixture]
    eq_(actual, expected)


def test_time_delta_presentation():
    a = datetime(2020, 12, 12, 12, 12, 12)
    b = datetime(2020, 11, 12, 12, 12, 11)
    delta = a - b

    value = ods_timedelta_value(delta)
    eq_(value, "PT720H00M01S")


def test_ods_bool_to_string():
    fixture = [True, False]
    expected = ["true", "false"]

    actual = [ods_bool_value(element) for element in fixture]
    eq_(actual, expected)


def test_ods_time_value():
    test = datetime(2020, 10, 6, 11, 11, 11)
    actual = ods_time_value(test)
    eq_(actual, "PT11H11M11S")


def test_ods_date_value():
    test = datetime(2020, 10, 6, 11, 11, 11)
    actual = ods_date_value(test)
    eq_(actual, "2020-10-06")


def test_ods_date_with_short_year():
    value = datetime(42, 1, 2).date()
    encoded = ods_date_value(value)
    assert encoded == "0042-01-02"
    assert date_value(encoded) == value


def test_time_value_returns_time_delta():
    test_time_value = "PT720H00M01S"
    delta = time_value(test_time_value)
    eq_(delta, timedelta(days=30, seconds=1))


def test_time_value():
    test_time_value = "PT23H00M01S"
    delta = time_value(test_time_value)
    eq_(delta, time(23, 0, 1))


@pytest.mark.parametrize(
    "text, expected",
    [
        ("PT01H02M03.5S", time(1, 2, 3, 500000)),
        ("PT01H02M03.000001S", time(1, 2, 3, 1)),
        ("PT23H59M59.999999S", time(23, 59, 59, 999999)),
        ("PT01H02M03.123456789S", time(1, 2, 3, 123456)),
        ("PT00H00M00.0S", time(0)),
        ("PT24H00M00.000001S", timedelta(days=1, microseconds=1)),
        (
            "PT720H00M01.123456S",
            timedelta(days=30, seconds=1, microseconds=123456),
        ),
    ],
)
def test_time_value_fractional_seconds(text, expected):
    assert time_value(text) == expected


@pytest.mark.parametrize(
    "text, expected",
    [
        ("-PT00H00M01S", timedelta(seconds=-1)),
        ("-PT00H00M00.000001S", timedelta(microseconds=-1)),
        ("-PT25H00M00.5S", -timedelta(hours=25, milliseconds=500)),
        ("-PT23999999976H00M00S", timedelta.min),
        ("-PT23999999976H00M00.000001S", None),
        ("-PT24000000000H00M00S", None),
        ("-PT00H00M01Strailing", None),
    ],
)
def test_time_value_negative_duration(text, expected):
    assert time_value(text) == expected


@pytest.mark.parametrize(
    "text", ["PT01H02M03Strailing", "PT25H00M00.5Sfoo", "PT00H00M01S\n"]
)
def test_time_value_rejects_trailing_text(text):
    assert time_value(text) is None


@pytest.mark.parametrize(
    "compact, expanded, expected",
    [
        ("PT0S", "PT00H00M00S", time(0)),
        ("PT30M", "PT00H30M00S", time(0, 30)),
        ("PT1H", "PT01H00M00S", time(1)),
        ("PT1H2M", "PT01H02M00S", time(1, 2)),
        ("PT1H3.5S", "PT01H00M03.5S", time(1, 0, 3, 500000)),
        ("PT2M3.5S", "PT00H02M03.5S", time(0, 2, 3, 500000)),
        ("PT0.000001S", "PT00H00M00.000001S", time(0, 0, 0, 1)),
        ("PT25H", "PT25H00M00S", timedelta(hours=25)),
        ("-PT0S", "-PT00H00M00S", timedelta(0)),
        ("-PT30M", "-PT00H30M00S", -timedelta(minutes=30)),
        ("-PT0.5S", "-PT00H00M00.5S", -timedelta(milliseconds=500)),
        ("-PT23999999976H", "-PT23999999976H00M00S", timedelta.min),
        ("-PT24000000000H", "-PT24000000000H00M00S", None),
    ],
)
def test_time_value_omitted_zero_components(compact, expanded, expected):
    assert time_value(expanded) == expected
    assert time_value(compact) == expected


@pytest.mark.parametrize(
    "text, expected",
    [
        ("PT90M", time(1, 30)),
        ("PT0H90M0S", time(1, 30)),
        ("PT120.5S", time(0, 2, 0, 500000)),
        ("PT23H60M", timedelta(days=1)),
        ("PT86400S", timedelta(days=1)),
        ("-PT90M", -timedelta(minutes=90)),
    ],
)
def test_time_value_normalizes_minutes_and_seconds(text, expected):
    assert time_value(text) == expected


@pytest.mark.parametrize(
    "text",
    ["PT", "-PT", "PT1M2H", "PT1H2H", "PT30Mtrailing", "PT0.5S\n"],
)
def test_time_value_rejects_malformed_compact_forms(text):
    assert time_value(text) is None


@pytest.mark.parametrize("text", ["PT24000000000H00M00S", "PT24000000000H"])
def test_time_value_positive_overflow(text):
    with pytest.raises(OverflowError):
        time_value(text)


@pytest.mark.parametrize(
    "value, expected",
    [
        (timedelta(seconds=-1), "-PT00H00M01S"),
        (timedelta(microseconds=-1), "-PT00H00M00.000001S"),
        (-timedelta(days=30, seconds=1), "-PT720H00M01S"),
    ],
)
def test_ods_negative_timedelta_value(value, expected):
    assert ods_timedelta_value(value) == expected


@pytest.mark.parametrize("microseconds", [1, 500000, 999999])
def test_ods_time_value_preserves_microseconds(microseconds):
    value = time(1, 2, 3, microseconds)
    encoded = ods_time_value(value)
    assert encoded == "PT01H02M03.%06dS" % microseconds
    assert time_value(encoded) == value


def test_ods_datetime_time_preserves_microseconds():
    value = datetime(2020, 10, 6, 1, 2, 3, 123456)
    assert time_value(ods_time_value(value)) == value.time()


@pytest.mark.parametrize("microseconds", [1, 500000, 999999])
def test_ods_timedelta_value_preserves_microseconds(microseconds):
    value = timedelta(days=30, seconds=1, microseconds=microseconds)
    encoded = ods_timedelta_value(value)
    assert encoded == "PT720H00M01.%06dS" % microseconds
    assert time_value(encoded) == value


def test_float_value():
    a = float_value("1.2")
    eq_(a, 1.2)
