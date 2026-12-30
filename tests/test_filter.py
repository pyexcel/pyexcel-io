import os
import csv
import sys
from io import StringIO
from unittest import TestCase

import pytest
import pyexcel_io.constants as constants
from pyexcel_io import get_data, iget_data, save_data
from pyexcel_io.utils import _index_filter

from .nose_tools import eq_


def test_index_filter():
    current_index, start, limit, expected = (0, 1, -1, constants.SKIP_DATA)
    eq_(_index_filter(current_index, start, limit), expected)
    current_index, start, limit, expected = (2, 1, -1, constants.TAKE_DATA)
    eq_(_index_filter(current_index, start, limit), expected)
    current_index, start, limit, expected = (2, 1, 10, constants.TAKE_DATA)
    eq_(_index_filter(current_index, start, limit), expected)
    current_index, start, limit, expected = (
        100,
        1,
        10,
        constants.STOP_ITERATION,
    )
    eq_(_index_filter(current_index, start, limit), expected)


class TestFilter(TestCase):
    def setUp(self):
        self.test_file = "test_filter.csv"
        sample = [
            [1, 21, 31],
            [2, 22, 32],
            [3, 23, 33],
            [4, 24, 34],
            [5, 25, 35],
            [6, 26, 36],
        ]
        save_data(self.test_file, sample)

    def test_filter_row(self):
        filtered_data = get_data(self.test_file, start_row=3)
        expected = [[4, 24, 34], [5, 25, 35], [6, 26, 36]]
        eq_(filtered_data[self.test_file], expected)

    def test_filter_row_2(self):
        filtered_data = get_data(self.test_file, start_row=3, row_limit=1)
        expected = [[4, 24, 34]]
        eq_(filtered_data[self.test_file], expected)

    def test_filter_column(self):
        filtered_data = get_data(self.test_file, start_column=1)
        expected = [[21, 31], [22, 32], [23, 33], [24, 34], [25, 35], [26, 36]]
        eq_(filtered_data[self.test_file], expected)

    def test_filter_column_2(self):
        filtered_data = get_data(
            self.test_file, start_column=1, column_limit=1
        )
        expected = [[21], [22], [23], [24], [25], [26]]
        eq_(filtered_data[self.test_file], expected)

    def test_filter_both_ways(self):
        filtered_data = get_data(self.test_file, start_column=1, start_row=3)
        expected = [[24, 34], [25, 35], [26, 36]]
        eq_(filtered_data[self.test_file], expected)

    def test_filter_both_ways_2(self):
        filtered_data = get_data(
            self.test_file,
            start_column=1,
            column_limit=1,
            start_row=3,
            row_limit=1,
        )
        expected = [[24]]
        eq_(filtered_data[self.test_file], expected)

    def tearDown(self):
        os.unlink(self.test_file)


def test_page_leaves_the_next_query_record_available():
    records = iter([[1], [2], [3]])
    data = get_data(
        records, "queryset", column_names=["id"], start_row=1, row_limit=1
    )

    assert list(data.values()) == [[[1]]]
    assert next(records) == [2]


def test_stream_stops_before_a_malformed_record():
    content = 'skip\n1,2\n"unterminated'
    data, reader = iget_data(
        StringIO(content), start_row=1, row_limit=1, strict=True
    )
    try:
        assert list(data["csv"]) == [[1, 2]]
    finally:
        reader.close()

    with pytest.raises(csv.Error):
        get_data(StringIO(content), start_row=1, row_limit=2, strict=True)


def test_empty_rows_still_count_towards_the_limit():
    data = get_data(
        StringIO('1\n\n"unterminated'),
        row_limit=2,
        skip_empty_rows=True,
        strict=True,
    )
    assert data["csv"] == [[1]]


@pytest.mark.parametrize(
    "start,limit,expected",
    [(-1, 2, [[1]]), (1, 0, [[2]]), (0, sys.maxsize + 1, [[1], [2]])],
)
def test_page_bounds(start, limit, expected):
    data = get_data(StringIO("1\n2\n"), start_row=start, row_limit=limit)
    assert data["csv"] == expected


def test_custom_filters_can_select_outside_the_default_page():
    def select_second(index, start, limit):
        assert (start, limit) == (0, 1)
        if index == 0:
            return constants.SKIP_DATA
        if index == 1:
            return constants.TAKE_DATA
        return constants.STOP_ITERATION

    data = get_data(
        StringIO("1,2,3\n4,5,6\n7,8,9\n"),
        row_limit=1,
        column_limit=1,
        skip_row_func=select_second,
        skip_column_func=select_second,
    )
    assert data["csv"] == [[5]]


@pytest.mark.parametrize("start,limit", [(0, 1), (0, 2), (1, 1), (-1, 1)])
def test_column_page_does_not_fetch_the_following_attribute(start, limit):
    class Record:
        id = 1
        name = "Alice"

        @property
        def details(self):
            raise AssertionError("unrequested attribute")

    stop = start + limit
    columns = ["id", "name"][:stop]
    data = get_data(
        [Record()],
        "queryset",
        column_names=columns + ["details"],
        start_column=start,
        column_limit=limit,
    )

    expected = [columns[start:], [1, "Alice"][start:stop]]
    assert list(data.values()) == [expected]


@pytest.mark.parametrize("keep", [False, True])
def test_first_column_preserves_empty_cell_options(keep):
    data = get_data(
        StringIO(",x\n\n0,y\n"),
        column_limit=1,
        keep_trailing_empty_cells=keep,
    )
    assert data["csv"] == [[""] if keep else [], [], [0]]
