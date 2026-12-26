import gc
import weakref

import pyexcel_io.constants as constants
from pyexcel_io.sheet import SheetReader, SheetWriter

from .nose_tools import eq_


class MyWriter(SheetWriter):
    def set_size(self, size):
        self.native_book = size


class MyReader(SheetReader):
    def number_of_rows(self):
        return len(self._native_sheet)

    def number_of_columns(self):
        return len(self._native_sheet[0])

    def cell_value(self, row, column):
        return self._native_sheet[row][column]


def test_write_empty_array():
    test_string = "somebook"
    writer = MyWriter(test_string, "somesheet", "somename")
    writer.write_array([])
    eq_(test_string, writer._native_book)


def take_second_column(current_index, start, limit=-1):
    decision = constants.SKIP_DATA
    if current_index == 1:
        decision = constants.TAKE_DATA
    elif current_index > 1:
        decision = constants.STOP_ITERATION
    return decision


def test_custom_skip_row_func():
    take_second_row = take_second_column
    array = [[1, 2, 3], [4, 5, 6]]
    reader = MyReader(array, skip_row_func=take_second_row)
    actual = list(reader.to_array())
    expected = [[4, 5, 6]]
    eq_(expected, actual)
    reader.close()


def test_custom_skip_column_func():
    array = [[1, 2, 3], [4, 5, 6]]
    reader = MyReader(array, skip_column_func=take_second_column)
    actual = list(reader.to_array())
    expected = [[2], [5]]
    eq_(expected, actual)
    reader.close()


def test_release_trailing_empty_cells_before_yield():
    class EmptyCell(str):
        pass

    discarded = []

    class Reader(MyReader):
        def column_iterator(self, row):
            yield 1
            yield None
            yield ""
            yield 0
            for _ in range(3):
                cell = EmptyCell()
                discarded.append(weakref.ref(cell))
                yield cell

    rows = Reader([[]]).to_array()
    eq_(next(rows), [1, None, "", 0])
    gc.collect()
    eq_([ref() for ref in discarded], [None, None, None])
    rows.close()


def test_skip_empty_rows_before_rendering():
    rows = [[None, "", None], [0, None, ""], [None, False, ""]]
    reader = MyReader(rows, skip_empty_rows=True, row_renderer=tuple)
    eq_(list(reader.to_array()), [(0,), (None, False)])
