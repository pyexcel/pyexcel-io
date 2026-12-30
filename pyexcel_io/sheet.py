"""
pyexcel_io.sheet
~~~~~~~~~~~~~~~~~~~

The io interface to file extensions

:copyright: (c) 2014-2026 by C Wang
:license: New BSD License, see LICENSE for more details
"""

import sys
from itertools import islice

import pyexcel_io.constants as constants
from pyexcel_io.utils import _index_filter
from pyexcel_io._compact import irange
from pyexcel_io.plugin_api import NamedContent  # noqa: F401


def _page_bounds(start, limit, selector):
    """Return islice bounds, or None to keep the index callback."""
    if selector is _index_filter and type(start) is int and type(limit) is int:
        # A negative start still counts towards the requested limit.
        stop = max(0, start + limit) if limit > 0 else None
        if start <= sys.maxsize and (stop is None or stop <= sys.maxsize):
            return max(0, start), stop
    return None


class SheetReader(object):
    """
    Generic sheet reader
    """

    def __init__(
        self,
        sheet,
        start_row=0,
        row_limit=-1,
        start_column=0,
        column_limit=-1,
        skip_row_func=None,
        skip_column_func=None,
        skip_empty_rows=False,
        row_renderer=None,
        keep_trailing_empty_cells=False,
        **deprecated_use_of_keywords_here
    ):
        self._native_sheet = sheet
        self._keywords = {}
        self._keywords.update(deprecated_use_of_keywords_here)
        self._start_row = start_row
        self._row_limit = row_limit
        self._start_column = start_column
        self._column_limit = column_limit
        self._skip_row = _index_filter
        self._skip_column = _index_filter
        self._skip_empty_rows = skip_empty_rows
        self._row_renderer = row_renderer
        self.keep_trailing_empty_cells = keep_trailing_empty_cells

        if skip_row_func:
            self._skip_row = skip_row_func
        if skip_column_func:
            self._skip_column = skip_column_func
        bounds = _page_bounds(start_column, column_limit, self._skip_column)
        first, stop = bounds or (None, None)
        # Use an inclusive last index to stop after processing that cell.
        last = stop - 1 if stop is not None else None
        self._column_bounds = first, last

    def to_array(self):
        """2 dimensional representation of the content"""
        rows = self.row_iterator()
        bounds = _page_bounds(self._start_row, self._row_limit, self._skip_row)
        if bounds is not None:
            rows = islice(rows, *bounds)
        for row_index, row in enumerate(rows):
            if bounds is None:
                row_position = self._skip_row(
                    row_index, self._start_row, self._row_limit
                )
                if row_position == constants.SKIP_DATA:
                    continue
                if row_position == constants.STOP_ITERATION:
                    break

            return_row = self._collect_row(row)
            if self._skip_empty_rows and len(return_row) < 1:
                # we by-pass next yeild here
                # because it is an empty row
                continue

            if self._row_renderer:
                return_row = self._row_renderer(return_row)
            yield return_row

    def _collect_row(self, row):
        """Buffer only empty cells until we know they are not trailing."""
        columns = self.column_iterator(row)
        first, last = self._column_bounds
        if last is not None and last <= 0:
            if last < 0:
                return []
            # A first-column projection needs no trailing-cell buffers.
            for value in columns:
                if self.keep_trailing_empty_cells or (
                    value is not None and value != ""
                ):
                    return [value]
                break
            return []

        return_row = []
        pending_empty_cells = []

        for column_index, cell_value in enumerate(columns):
            if first is None:
                column_position = self._skip_column(
                    column_index, self._start_column, self._column_limit
                )
                if column_position == constants.SKIP_DATA:
                    continue
                if column_position == constants.STOP_ITERATION:
                    break
            elif column_index < first:
                continue

            if self.keep_trailing_empty_cells:
                return_row.append(cell_value)
            elif cell_value is not None and cell_value != "":
                if pending_empty_cells:
                    return_row.extend(pending_empty_cells)
                    pending_empty_cells.clear()
                return_row.append(cell_value)
            else:
                pending_empty_cells.append(cell_value)

            # Stop here, before the plugin produces the next cell.
            if column_index == last:
                break

        return return_row

    def row_iterator(self):
        """
        iterate each row

        override this function in the situation where
        number_of_rows() is difficult or costly to implement
        """
        return irange(self.number_of_rows())

    def column_iterator(self, row):
        """
        iterate each column of a given row

        override this function in the situation where
        number_of_columns() is difficult or costly to implement
        """
        for column in irange(self.number_of_columns()):
            yield self.cell_value(row, column)

    def number_of_rows(self):
        """
        implement this method for easy extension
        """
        raise Exception("Please implement number_of_rows()")

    def number_of_columns(self):
        """
        implement this method for easy extension
        """
        raise Exception("Please implement number_of_columns()")

    def cell_value(self, row, column):
        """
        implement this method for easy extension
        """
        raise Exception("Please implement cell_value()")

    def close(self):
        pass


class SheetWriter(object):
    """
    Generic sheet writer
    """

    def __init__(self, native_book, native_sheet, name, **keywords):
        if name:
            sheet_name = name
        else:
            sheet_name = constants.DEFAULT_SHEET_NAME
        self._native_book = native_book
        self._native_sheet = native_sheet
        self._keywords = keywords
        self.set_sheet_name(sheet_name)

    def set_sheet_name(self, name):
        """
        Set sheet name
        """
        pass

    def write_row(self, array):
        """
        write a row into the file
        """
        raise NotImplementedError("Please implement write_row()")

    def write_array(self, table):
        """
        For standalone usage, write an array
        """
        for row in table:
            self.write_row(row)

    def close(self):
        """
        This call actually save the file
        """
        pass
