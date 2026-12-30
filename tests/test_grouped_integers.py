from io import StringIO

import pytest
from pyexcel_io import get_data
from pyexcel_io.service import detect_int_value


@pytest.mark.parametrize(
    "text, expected",
    [
        ("1,234", 1234),
        ("12,345,678", 12345678),
        ("12,34,567", 1234567),
        ("1,00,00,000", 10000000),
        ("-1,234", -1234),
        ("-12,34,567", -1234567),
        ("+1,234", 1234),
    ],
)
def test_commas_that_group_thousands(text, expected):
    assert detect_int_value(text) == expected


@pytest.mark.parametrize(
    "text",
    [
        "12,50",
        "1,5",
        "3,14159",
        "1,2,3",
        "1234,567",
        "123,45,678",
        "1,234\n",
        "-12,50",
        "--1,234",
        "1,-234",
        "-,123",
    ],
)
def test_other_commas_are_not_integers(text):
    assert detect_int_value(text) is None


def test_decimal_commas_in_a_semicolon_csv():
    content = "item;price\ncoffee;12,50\nlaptop;1,234\n"
    data = get_data(StringIO(content), file_type="csv", delimiter=";")
    assert list(data.values()) == [
        [["item", "price"], ["coffee", "12,50"], ["laptop", 1234]]
    ]


def test_negative_amounts_in_a_csv():
    content = 'invoice,amount\nA1,"1,234"\nA2,"-1,234"\nA3,-1234\n'
    data = get_data(StringIO(content), file_type="csv")
    assert list(data.values()) == [
        [["invoice", "amount"], ["A1", 1234], ["A2", -1234], ["A3", -1234]]
    ]


def test_list_of_numbers_in_one_cell():
    data = get_data(StringIO('tags,"1,2,3"\n'), file_type="csv")
    assert list(data.values()) == [[["tags", "1,2,3"]]]
