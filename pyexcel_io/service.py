"""
pyexcel_io.service
~~~~~~~~~~~~~~~~~~~

provide service code to downstream projects

:copyright: (c) 2014-2026 by C Wang
:license: New BSD License, see LICENSE for more details
"""

import re
import math
import datetime

from pyexcel_io import constants, exceptions

# 1,234,567 or, as grouped in India, 12,34,567. Other commas do not group
# thousands: 12,50 can be a decimal number and 1,2,3 a list.
GROUPED_INTEGER = re.compile(
    r"[+-]?(?:[0-9]{1,3}(?:,[0-9]{3})+|[0-9]{1,2}(?:,[0-9]{2})+,[0-9]{3})"
)


def has_no_digits_in_float(value):
    """check if a float value had zero value in digits"""
    try:
        return value == math.floor(value)
    except (ValueError, OverflowError):
        return False


def detect_date_value(cell_text):
    """
    Read the date formats that were written by csv.writer
    """
    ret = None
    try:
        if len(cell_text) == 10:
            ret = datetime.datetime.strptime(cell_text, "%Y-%m-%d")
            ret = ret.date()
        elif len(cell_text) == 19:
            ret = datetime.datetime.strptime(cell_text, "%Y-%m-%d %H:%M:%S")
        elif len(cell_text) > 19:
            ret = datetime.datetime.strptime(
                cell_text[0:26], "%Y-%m-%d %H:%M:%S.%f"
            )
    except ValueError:
        pass
    return ret


def detect_float_value(
    cell_text, pep_0515_off=True, ignore_nan_text=False, default_float_nan=None
):
    digits = cell_text.lstrip("+-")
    should_we_skip_it = (
        digits.startswith("0") and digits.startswith("0.") is False
    )
    if should_we_skip_it:
        # do not convert if a number starts with 0
        # e.g. 014325 or -014325
        return None

    if pep_0515_off and "_" in cell_text:
        return None

    try:
        if ignore_nan_text:
            if cell_text.lower() == "nan":
                return None
            else:
                return float(cell_text)
        else:
            if cell_text.lower() == "nan":
                if cell_text == default_float_nan:
                    return float("NaN")
                else:
                    return None
            else:
                return float(cell_text)
    except ValueError:
        return None


def detect_int_value(cell_text, pep_0515_off=True):
    digits = cell_text.lstrip("+-")
    if digits.startswith("0") and len(digits) > 1:
        return None

    if pep_0515_off and "_" in cell_text:
        return None

    try:
        return int(cell_text)

    except ValueError:
        if GROUPED_INTEGER.fullmatch(cell_text):
            return int(cell_text.replace(",", ""))

        return None


def float_value(value):
    """convert a value to float"""
    ret = float(value)
    return ret


def date_value(value):
    """convert to date value according ods specification"""
    ret = "invalid"
    try:
        # catch strptime exceptions only
        if len(value) == 10:
            ret = datetime.datetime.strptime(value, "%Y-%m-%d")
            ret = ret.date()
        elif len(value) == 19:
            ret = datetime.datetime.strptime(value, "%Y-%m-%dT%H:%M:%S")
        elif len(value) > 19:
            ret = datetime.datetime.strptime(
                value[0:26], "%Y-%m-%dT%H:%M:%S.%f"
            )
    except ValueError:
        pass
    if ret == "invalid":
        raise Exception("Bad date value %s" % value)

    return ret


def time_value(value):
    """Convert ODS time values, keeping fractions to microsecond precision."""
    results = re.fullmatch(
        r"-?PT(?=\d)(?:(\d+)H)?(?:(\d+)M)?(?:(\d+)(?:\.(\d+))?S)?",
        value,
    )
    if results:
        negative = value.startswith("-")
        hour = int(results.group(1) or "0")
        minute = int(results.group(2) or "0")
        second = int(results.group(3) or "0")
        fraction = results.group(4) or ""
        microsecond = int(fraction.ljust(6, "0")[:6])
        # Duration components can exceed a clock's minute/second limits.
        minute_carry, second = divmod(second, 60)
        hour_carry, minute = divmod(minute + minute_carry, 60)
        hour += hour_carry
        if not negative and hour < 24:
            ret = datetime.time(hour, minute, second, microsecond)
        else:
            try:
                ret = datetime.timedelta(
                    hours=hour,
                    minutes=minute,
                    seconds=second,
                    microseconds=microsecond,
                )
                if negative:
                    ret = -ret
            except OverflowError:
                if negative:
                    return None
                raise
    else:
        ret = None
    return ret


def boolean_value(value):
    """get boolean value"""
    if value == "true":
        ret = True
    elif value == "false":
        ret = False
    else:
        # needed for pyexcel-ods3
        ret = value
    return ret


ODS_FORMAT_CONVERSION = {
    "float": float,
    "date": datetime.date,
    "time": datetime.time,
    "timedelta": datetime.timedelta,
    "boolean": bool,
    "percentage": float,
    "currency": float,
}


ODS_WRITE_FORMAT_COVERSION = {
    float: "float",
    int: "float",
    str: "string",
    datetime.date: "date",
    datetime.time: "time",
    datetime.timedelta: "timedelta",
    datetime.datetime: "datetime",
    bool: "boolean",
}


VALUE_CONVERTERS = {
    "float": float_value,
    "date": date_value,
    "time": time_value,
    "timedelta": time_value,
    "boolean": boolean_value,
    "percentage": float_value,
}


def throw_exception(value):
    raise exceptions.IntegerAccuracyLossError("%s is too big" % value)


def ods_float_value(value):
    if abs(value) > constants.MAX_INTEGER:
        raise exceptions.IntegerAccuracyLossError("%s is too big" % value)
    return value


def ods_date_value(value):
    return datetime.date.isoformat(value)


def ods_time_value(value):
    if value.microsecond:
        return value.strftime("PT%HH%MM%S.%fS")
    return value.strftime("PT%HH%MM%SS")


def ods_bool_value(value):
    """convert a boolean value to text"""
    if value is True:
        return "true"

    else:
        return "false"


def ods_timedelta_value(cell):
    """convert a cell value to time delta"""
    if cell.days < 0:
        return "-" + ods_timedelta_value(-cell)

    hours = cell.days * 24 + cell.seconds // 3600
    minutes = (cell.seconds // 60) % 60
    seconds = cell.seconds % 60
    if cell.microseconds:
        return "PT%02dH%02dM%02d.%06dS" % (
            hours,
            minutes,
            seconds,
            cell.microseconds,
        )
    return "PT%02dH%02dM%02dS" % (hours, minutes, seconds)


ODS_VALUE_CONVERTERS = {
    "date": ods_date_value,
    "time": ods_time_value,
    "boolean": ods_bool_value,
    "timedelta": ods_timedelta_value,
    "float": ods_float_value,
    "long": ods_float_value,
}


VALUE_TOKEN = {
    "float": "value",
    "date": "date-value",
    "time": "time-value",
    "boolean": "boolean-value",
    "percentage": "value",
    "currency": "value",
    "timedelta": "time-value",
}
