# -*- coding: utf-8 -*-
import os
import zipfile
from unittest import TestCase

import pytest
import pyexcel_io.manager as manager
from pyexcel_io import get_data, save_data
from pyexcel_io.reader import Reader
from pyexcel_io.writer import Writer
from pyexcel_io._compact import OrderedDict

from .nose_tools import raises


class TestCSVZ(TestCase):
    file_type = "csvz"
    result = "中,文,1,2,3"

    def writer_class(self):
        return Writer(self.file_type)

    def reader_class(self):
        return Reader(self.file_type)

    def setUp(self):
        self.file = "csvz." + self.file_type

    def test_writing(self):
        data = [["中", "文", 1, 2, 3]]
        file_name = "pyexcel_sheet1." + self.file_type[0:3]
        zipbook = self.writer_class()
        zipbook.open(self.file)
        zipbook.write({None: data})
        zipbook.close()
        zip = zipfile.ZipFile(self.file, "r")
        self.assertEqual(zip.namelist(), [file_name])
        content = zip.read(file_name)
        content = content.decode("utf-8")
        self.assertEqual(content.replace("\r", "").strip("\n"), self.result)
        zip.close()

    def test_reading(self):
        data = [["中", "文", 1, 2, 3]]
        zipbook = self.writer_class()
        zipbook.open(self.file)
        zipbook.write({None: data})
        zipbook.close()
        zipreader = self.reader_class()
        zipreader.open(self.file)
        data = zipreader.read_all()
        self.assertEqual(list(data["pyexcel_sheet1"]), [["中", "文", 1, 2, 3]])
        zipreader.close()

    def test_directory_entries_are_not_sheets(self):
        with zipfile.ZipFile(self.file, "w") as archive:
            archive.writestr("reports/", b"")
            archive.writestr("reports/sales." + self.file_type[:3], b"42")

        data = get_data(self.file)
        self.assertEqual(list(data), ["reports/sales"])
        self.assertEqual(data["reports/sales"], [[42]])

    def test_carriage_return_records(self):
        sep = "," if self.file_type == "csvz" else "\t"
        text = f'1{sep}"a\rb"\r2{sep}c\r'
        with zipfile.ZipFile(self.file, "w") as archive:
            archive.writestr("rows." + self.file_type[:3], text)

        data = get_data(self.file)
        self.assertEqual(data["rows"], [[1, "a\rb"], [2, "c"]])

    def test_empty_sheet_before_data(self):
        sheets = OrderedDict([("Empty", []), ("Filled", [[1, 2]])])
        save_data(self.file, sheets)
        self.assertEqual(get_data(self.file), sheets)

    def test_writing_with_explicit_encoding(self):
        sheets = {"prices": [["café", "€"]]}
        save_data(self.file, sheets, encoding="cp1252")

        separator = b"," if self.file_type == "csvz" else b"\t"
        with zipfile.ZipFile(self.file) as archive:
            content = archive.read("prices." + self.file_type[:3])
        self.assertEqual(content, b"caf\xe9" + separator + b"\x80\r\n")
        self.assertEqual(get_data(self.file, encoding="cp1252"), sheets)

    def test_writing_with_none_encoding_keeps_utf8(self):
        save_data(self.file, {"names": [["中文"]]}, encoding=None)
        with zipfile.ZipFile(self.file) as archive:
            content = archive.read("names." + self.file_type[:3])
        self.assertEqual(content, "中文\r\n".encode("utf-8"))

    def test_explicit_encoding_takes_precedence(self):
        # A short sample is ambiguous: byte 0x9c is £ in code page 437.
        text = self.result.replace("中", "A").replace("文", "£")
        with zipfile.ZipFile(self.file, "w") as archive:
            archive.writestr(
                "prices." + self.file_type[:3], text.encode("cp437")
            )
        data = get_data(self.file, encoding="cp437")
        self.assertEqual(data["prices"], [["A", "£", 1, 2, 3]])

    def test_reading_utf32(self):
        zip = zipfile.ZipFile(self.file, "w")
        zip.writestr("something.ext", self.result.encode("utf-32"))
        zip.close()
        zipreader = self.reader_class()
        zipreader.open(self.file)
        data = zipreader.read_all()
        self.assertEqual(list(data["something"]), [["中", "文", 1, 2, 3]])
        zipreader.close()

    def tearDown(self):
        os.unlink(self.file)


class TestTSVZ(TestCSVZ):
    file_type = "tsvz"
    result = "中\t文\t1\t2\t3"


def test_reading_from_memory():
    data = [[1, 2, 3]]
    io = manager.get_io("csvz")
    zipbook = Writer("csvz")
    zipbook.open_stream(io)
    zipbook.write({None: data})
    zipbook.close()
    zipreader = Reader("csvz")
    zipreader.open_stream(io)
    data = zipreader.read_all()
    assert list(data["pyexcel_sheet1"]) == [[1, 2, 3]]


def test_reading_from_memory_tsvz():
    data = [[1, 2, 3]]
    io = manager.get_io("tsvz")
    zipbook = Writer("tsvz")
    zipbook.open_stream(io)
    zipbook.write({None: data})
    zipbook.close()
    zipreader = Reader("tsvz")
    zipreader.open_stream(io)
    data = zipreader.read_all()
    assert list(data["pyexcel_sheet1"]) == [[1, 2, 3]]


@pytest.mark.parametrize("file_type", ["csvz", "tsvz"])
@pytest.mark.parametrize("cell", ["5 \u20ac", "20 \u00b0C", "\U0001f44d"])
def test_utf8_sheet_is_not_guessed(file_type, cell, monkeypatch):
    # chardet 5.2.0 has such answers for short utf-8 texts
    monkeypatch.setattr(
        "chardet.detect", lambda _: {"encoding": "Windows-1252"}
    )
    io = manager.get_io(file_type)
    save_data(io, {"Sheet 1": [["note"], [cell]]}, file_type=file_type)
    data = get_data(io, file_type=file_type)
    assert data["Sheet 1"] == [["note"], [cell]]


def test_utf16_sheet_that_is_also_valid_utf8(monkeypatch):
    monkeypatch.setattr("chardet.detect", lambda _: {"encoding": "utf-16-le"})
    # the utf-16 bytes of these two characters are one utf-8 character
    content = "id,name\n1,\u81ca\u7719\n".encode("utf-16-le")
    content.decode("utf-8")
    io = manager.get_io("csvz")
    with zipfile.ZipFile(io, "w") as archive:
        archive.writestr("Sheet 1.csv", content)
    data = get_data(io, file_type="csvz")
    assert data["Sheet 1"] == [["id", "name"], [1, "\u81ca\u7719"]]


class TestMultipleSheet(TestCase):
    file_name = "mybook.csvz"

    def reader_class(self):
        return Reader("csvz")

    def setUp(self):
        self.content = OrderedDict()
        self.content.update(
            {"Sheet 1": [[1.0, 2.0, 3.0], [4.0, 5.0, 6.0], [7.0, 8.0, 9.0]]}
        )
        self.content.update(
            {"Sheet 2": [["X", "Y", "Z"], [1.0, 2.0, 3.0], [4.0, 5.0, 6.0]]}
        )
        self.content.update(
            {"Sheet 3": [["O", "P", "Q"], [3.0, 2.0, 1.0], [4.0, 3.0, 2.0]]}
        )
        save_data(self.file_name, self.content)

    def test_read_one_from_many_by_name(self):
        reader = self.reader_class()
        reader.open(self.file_name)
        sheets = reader.read_sheet_by_name("Sheet 1")
        self.assertEqual(
            list(sheets["Sheet 1"]), [[1, 2, 3], [4, 5, 6], [7, 8, 9]]
        )

    @raises(ValueError)
    def test_read_one_from_many_by_unknown_name(self):
        reader = self.reader_class()
        reader.open(self.file_name)
        reader.read_sheet_by_name("Sheet X")

    def test_read_one_from_many_by_index(self):
        reader = self.reader_class()
        reader.open(self.file_name)
        sheets = reader.read_sheet_by_index(0)
        self.assertEqual(
            list(sheets["Sheet 1"]), [[1, 2, 3], [4, 5, 6], [7, 8, 9]]
        )

    @raises(IndexError)
    def test_read_one_from_many_by_unknown_index(self):
        reader = self.reader_class()
        reader.open(self.file_name)
        reader.read_sheet_by_index(9999)

    def tearDown(self):
        os.unlink(self.file_name)


class TestMultipleTSVSheet(TestMultipleSheet):
    file_name = "mybook.tsvz"

    def reader_class(self):
        return Reader("tsvz")
