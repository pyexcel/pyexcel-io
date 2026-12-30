import os
import csv
import mmap
from textwrap import dedent
from unittest import TestCase

import pytest
import pyexcel_io.manager as manager
from pyexcel_io import get_data
from pyexcel_io.sheet import NamedContent
from pyexcel_io.reader import EncapsulatedSheetReader
from pyexcel_io._compact import BytesIO, StringIO
from pyexcel_io.readers.csv_sheet import (
    CSVFileReader,
    CSVSheetReader,
    CSVinMemoryReader,
)
from pyexcel_io.writers.csv_sheet import CSVFileWriter, CSVMemoryWriter

from .nose_tools import eq_, raises


class TestReaders(TestCase):
    def setUp(self):
        self.file_type = "csv"
        self.test_file = "csv_book." + self.file_type
        self.data = [["1", "2", "3"], ["4", "5", "6"], ["7", "8", "9"]]
        self.expected_data = [[1, 2, 3], [4, 5, 6], [7, 8, 9]]
        with open(self.test_file, "w") as f:
            for row in self.data:
                f.write(",".join(row) + "\n")

    @raises(NotImplementedError)
    def test_sheet_reader(self):
        sheet = CSVSheetReader(self.test_file)
        sheet.get_file_handle()

    def test_sheet_file_reader(self):
        r = EncapsulatedSheetReader(
            CSVFileReader(NamedContent(self.file_type, self.test_file))
        )
        result = list(r.to_array())
        self.assertEqual(result, self.expected_data)

    def test_sheet_memory_reader(self):
        io = manager.get_io(self.file_type)
        with open(self.test_file, "r") as f:
            io.write(f.read())
        io.seek(0)
        r = EncapsulatedSheetReader(
            CSVinMemoryReader(NamedContent(self.file_type, io))
        )

        result = list(r.to_array())
        self.assertEqual(result, self.expected_data)

    def tearDown(self):
        os.unlink(self.test_file)


class TestWriter(TestCase):
    def setUp(self):
        self.file_type = "csv"
        self.test_file = "csv_book." + self.file_type
        self.data = [[1, 2, 3], [4, 5, 6], [7, 8, 9]]
        self.result = dedent(
            """
           1,2,3
           4,5,6
           7,8,9
        """
        ).strip("\n")

    def test_sheet_writer(self):
        w = CSVFileWriter(self.test_file, None)
        for row in self.data:
            w.write_row(row)
        w.close()
        with open(self.test_file, "r") as f:
            content = f.read().replace("\r", "")
            self.assertEqual(content.strip("\n"), self.result)

    def tearDown(self):
        os.unlink(self.test_file)


class TestMemoryWriter(TestCase):
    def setUp(self):
        self.file_type = "csv"
        self.test_file = "csv_book." + self.file_type
        self.data = [[1, 2, 3], [4, 5, 6], [7, 8, 9]]
        self.result = dedent(
            """
           1,2,3
           4,5,6
           7,8,9
        """
        ).strip("\n")

    def test_sheet_writer_to_memory(self):
        io = manager.get_io(self.file_type)
        w = CSVMemoryWriter(io, None, single_sheet_in_book=True)
        for row in self.data:
            w.write_row(row)
        w.close()
        content = io.getvalue().replace("\r", "")
        self.assertEqual(content.strip("\n"), self.result)


class TestNonUniformCSV(TestCase):
    def setUp(self):
        self.file_type = "csv"
        self.test_file = "csv_book." + self.file_type
        self.data = [["1"], ["4", "5", "6", "", ""], ["", "7"]]
        with open(self.test_file, "w") as f:
            for row in self.data:
                f.write(",".join(row) + "\n")

    def test_sheet_file_reader(self):
        r = EncapsulatedSheetReader(
            CSVFileReader(NamedContent(self.file_type, self.test_file))
        )
        result = list(r.to_array())
        self.assertEqual(result, [[1], [4, 5, 6], ["", 7]])

    def test_sheet_file_reader_with_trailing_empty_cells(self):
        r = EncapsulatedSheetReader(
            CSVFileReader(NamedContent(self.file_type, self.test_file)),
            keep_trailing_empty_cells=True,
        )
        result = list(r.to_array())
        self.assertEqual(result, [[1], [4, 5, 6, "", ""], ["", 7]])

    def test_get_data_with_trailing_empty_cells(self):
        result = get_data(self.test_file, keep_trailing_empty_cells=True)
        self.assertEqual(
            result[self.test_file], [[1], [4, 5, 6, "", ""], ["", 7]]
        )

    def tearDown(self):
        os.unlink(self.test_file)


def test_utf16_decoding():
    test_file = os.path.join("tests", "fixtures", "csv-encoding-utf16.csv")
    reader = EncapsulatedSheetReader(
        CSVFileReader(NamedContent("csv", test_file), encoding="utf-16")
    )

    content = list(reader.to_array())
    expected = [["Äkkilähdöt", "Matkakirjoituksia", "Matkatoimistot"]]
    eq_(content, expected)


def test_utf16_encoding():
    content = [["Äkkilähdöt", "Matkakirjoituksia", "Matkatoimistot"]]
    test_file = "test-utf16-encoding.csv"
    writer = CSVFileWriter(
        test_file, None, encoding="utf-16", lineterminator="\n"
    )
    writer.write_array(content)
    writer.close()
    with open(test_file, "rb") as f:
        actual = f.read().decode("utf-16")
        eq_(actual, "Äkkilähdöt,Matkakirjoituksia,Matkatoimistot\n")
    os.unlink(test_file)


def test_utf16_memory_decoding():
    test_content = "Äkkilähdöt,Matkakirjoituksia,Matkatoimistot"
    test_content = BytesIO(test_content.encode("utf-16"))
    reader = EncapsulatedSheetReader(
        CSVinMemoryReader(NamedContent("csv", test_content), encoding="utf-16")
    )

    content = list(reader.to_array())
    expected = [["Äkkilähdöt", "Matkakirjoituksia", "Matkatoimistot"]]
    eq_(content, expected)


def test_utf16_memory_encoding():
    content = [["Äkkilähdöt", "Matkakirjoituksia", "Matkatoimistot"]]
    io = StringIO()
    writer = CSVMemoryWriter(
        io,
        None,
        lineterminator="\n",
        single_sheet_in_book=True,
        encoding="utf-16",
    )
    writer.write_array(content)
    actual = io.getvalue()
    eq_(actual, "Äkkilähdöt,Matkakirjoituksia,Matkatoimistot\n")


@pytest.mark.parametrize("file_type,delimiter", [("csv", ","), ("tsv", "\t")])
@pytest.mark.parametrize("encoding", ["utf-8", "utf-16"])
@pytest.mark.parametrize("record_ending", ["\n", "\r\n", "\r"])
@pytest.mark.parametrize("embedded_ending", ["\n", "\r\n", "\r"])
def test_file_reader_preserves_embedded_newlines(
    tmp_path, file_type, delimiter, encoding, record_ending, embedded_ending
):
    path = tmp_path / ("embedded." + file_type)
    rows = [
        ["first" + embedded_ending + "second", 'quoted "text"'],
        ["tail", "ok"],
    ]
    with open(str(path), "w", encoding=encoding, newline="") as stream:
        writer = csv.writer(
            stream,
            delimiter=delimiter,
            lineterminator=record_ending,
            quoting=csv.QUOTE_ALL,
        )
        writer.writerows(rows)
    result = get_data(str(path), encoding=encoding)
    assert result[path.name] == rows


@pytest.mark.parametrize("file_type,delimiter", [("csv", ","), ("tsv", "\t")])
def test_cr_records_in_memory(file_type, delimiter):
    text = '"first\rsecond"' + delimiter + "ok\rtail" + delimiter + "end\r"
    for content in (text, text.encode(), BytesIO(text.encode())):
        rows = get_data(content, file_type=file_type)[file_type]
        assert rows == [["first\rsecond", "ok"], ["tail", "end"]]


@pytest.mark.parametrize("file_type,delimiter", [("csv", ","), ("tsv", "\t")])
@pytest.mark.parametrize("ending", ["\n", "\r\n", "\r"])
@pytest.mark.parametrize("skip_empty_rows", [False, True])
def test_utf8_mmap_keeps_records_after_blank_lines(
    tmp_path, file_type, delimiter, ending, skip_empty_rows
):
    path = tmp_path / ("memory." + file_type)
    rows = [
        ["before", "blank"],
        [],
        ["multi" + ending * 2 + "line", "value"],
        ["after", "trailing spaces  "],
    ]
    with path.open("w", encoding="utf-8", newline="") as stream:
        writer = csv.writer(stream, delimiter=delimiter, lineterminator=ending)
        writer.writerows(rows)

    with path.open("rb") as stream:
        with mmap.mmap(stream.fileno(), 0, access=mmap.ACCESS_READ) as mapped:
            data = get_data(
                mapped, file_type=file_type, skip_empty_rows=skip_empty_rows
            )
    expected = [row for row in rows if row] if skip_empty_rows else rows
    assert data[file_type] == expected


@pytest.mark.parametrize("file_type,delimiter", [("csv", ","), ("tsv", "\t")])
@pytest.mark.parametrize(
    "encoding",
    ["utf-16", "utf-16-le", "utf-16-be", "utf-32", "utf-32-le", "utf-32-be"],
)
def test_mmap_decodes_before_splitting_lines(file_type, delimiter, encoding):
    # U+4E0A contains a 0x0a byte in both UTF-16 and UTF-32.
    text = "上" + delimiter + '"a\r\nb"\r\n\r\nlast' + delimiter + "end  "
    payload = text.encode(encoding)
    with mmap.mmap(-1, len(payload)) as mapped:
        mapped[:] = payload
        data = get_data(
            mapped,
            file_type=file_type,
            encoding=encoding,
            skip_empty_rows=False,
        )
        assert not mapped.closed
    assert data[file_type] == [["上", "a\r\nb"], [], ["last", "end  "]]


@pytest.mark.parametrize("file_type,delimiter", [("csv", ","), ("tsv", "\t")])
@pytest.mark.parametrize("in_memory", [False, True])
@pytest.mark.parametrize(
    "kwargs,zero_type", [({}, int), ({"quoting": csv.QUOTE_NONNUMERIC}, float)]
)
def test_get_data_numeric_quoting(
    tmp_path, file_type, delimiter, in_memory, kwargs, zero_type
):
    content = delimiter.join(["-2.5", "0", "", '"0012"', '"42"', '"item"', ""])
    if in_memory:
        data = get_data(StringIO(content), file_type=file_type, **kwargs)
        rows = data[file_type]
    else:
        path = tmp_path / ("numbers." + file_type)
        path.write_text(content, encoding="utf-8")
        rows = get_data(str(path), **kwargs)[path.name]

    assert rows == [[-2.5, 0, "", "0012", 42, "item"]]
    assert isinstance(rows[0][1], zero_type)
    assert isinstance(rows[0][4], int)
