"""
pyexcel_io.readers.csv_sheet
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

csv file reader

:copyright: (c) 2014-2026 by C Wang
:license: New BSD License, see LICENSE for more details
"""

import io
import csv
import codecs

import pyexcel_io.service as service
import pyexcel_io._compact as compact
import pyexcel_io.constants as constants
from pyexcel_io.plugin_api import ISheet

DEFAULT_SEPARATOR = "__"
DEFAULT_SHEET_SEPARATOR_FORMATTER = "---%s---" % constants.DEFAULT_NAME + "%s"
SEPARATOR_MATCHER = "---%s:(.*)---" % constants.DEFAULT_NAME
DEFAULT_CSV_STREAM_FILE_FORMATTER = (
    "---%s:" % constants.DEFAULT_NAME + "%s---%s"
)
DEFAULT_NEWLINE = "\r\n"


def skip_bom(encoding):
    """Return a codec for ``encoding`` that skips a UTF-8 byte order mark."""
    if encoding and codecs.lookup(encoding).name == "utf-8":
        return "utf-8-sig"
    return encoding


class _MappedReader(io.RawIOBase):
    """Read from a caller-owned mapping without closing it."""

    def __init__(self, mapping):
        self._mapping = mapping

    def readable(self):
        return True

    def readinto(self, buffer):
        chunk = self._mapping.read(len(buffer))
        buffer[: len(chunk)] = chunk
        return len(chunk)


class CSVMemoryMapIterator:
    """Decode multibyte input before looking for physical line endings."""

    def __init__(self, mmap_obj, encoding):
        self._mapping = mmap_obj
        self._text = None
        self._at_start = True
        if encoding == "utf-8":
            return
        if encoding not in (
            "utf-16",
            "utf-16-le",
            "utf-16-be",
            "utf-32",
            "utf-32-le",
            "utf-32-be",
        ):
            raise Exception("Encoding %s is not supported" % encoding)
        self._text = io.TextIOWrapper(
            _MappedReader(mmap_obj), encoding=encoding, newline=""
        )

    def __iter__(self):
        return self

    def __next__(self):
        if self._text is not None:
            return next(self._text)
        line = self._mapping.readline()
        if not line:
            raise StopIteration
        codec = "utf-8-sig" if self._at_start else "utf-8"
        self._at_start = False
        return line.decode(codec)

    def close(self):
        if self._text is not None:
            self._text.close()


class CSVSheetReader(ISheet):
    """generic csv file reader"""

    def __init__(
        self,
        sheet,
        encoding="utf-8",
        auto_detect_float=True,
        ignore_infinity=True,
        auto_detect_int=True,
        auto_detect_datetime=True,
        pep_0515_off=True,
        ignore_nan_text=False,
        default_float_nan=None,
        **keywords
    ):
        self._native_sheet = sheet
        self._encoding = encoding
        self.__auto_detect_int = auto_detect_int
        self.__auto_detect_float = auto_detect_float
        self.__ignore_infinity = ignore_infinity
        self.__auto_detect_datetime = auto_detect_datetime
        self.__file_handle = None
        self.__pep_0515_off = pep_0515_off
        self.__ignore_nan_text = ignore_nan_text
        self.__default_float_nan = default_float_nan
        self._keywords = keywords

    def get_file_handle(self):
        """return me unicode reader for csv"""
        raise NotImplementedError("Please implement get_file_handle()")

    def row_iterator(self):
        self.__file_handle = self.get_file_handle()
        return csv.reader(self.__file_handle, **self._keywords)

    def column_iterator(self, row):
        for element in row:
            # QUOTE_NONNUMERIC already converts unquoted numbers to floats.
            if isinstance(element, str) and element:
                element = self.__convert_cell(element)
            yield element

    def __convert_cell(self, csv_cell_text):
        ret = None
        if self.__auto_detect_int:
            ret = service.detect_int_value(csv_cell_text, self.__pep_0515_off)
        if ret is None and self.__auto_detect_float:
            ret = service.detect_float_value(
                csv_cell_text,
                self.__pep_0515_off,
                ignore_nan_text=self.__ignore_nan_text,
                default_float_nan=self.__default_float_nan,
            )
            shall_we_ignore_the_conversion = (
                ret in [float("inf"), float("-inf")]
            ) and self.__ignore_infinity
            if shall_we_ignore_the_conversion:
                ret = None
        if ret is None and self.__auto_detect_datetime:
            ret = service.detect_date_value(csv_cell_text)
        if ret is None:
            ret = csv_cell_text
        return ret

    def close(self):
        if self.__file_handle:
            self.__file_handle.close()


# else: means the generator has been run
# yes, no run, no file open.


class CSVFileReader(CSVSheetReader):
    """read csv from physical file"""

    def get_file_handle(self):
        unicode_reader = open(
            self._native_sheet.payload,
            "r",
            encoding=skip_bom(self._encoding),
            newline="",
        )
        return unicode_reader


class CSVinMemoryReader(CSVSheetReader):
    """read csv file from memory"""

    def get_file_handle(self):
        if isinstance(self._native_sheet.payload, compact.BytesIO):
            # please note that
            # if the end developer feed us bytesio in python3
            # we will do the conversion to StriongIO but that
            # comes at a cost.
            content = self._native_sheet.payload.read()
            unicode_reader = compact.StringIO(
                content.decode(skip_bom(self._encoding))
            )
        else:
            unicode_reader = self._native_sheet.payload

        return unicode_reader
