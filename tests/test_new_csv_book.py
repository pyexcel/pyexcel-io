import os
import csv
from io import BytesIO, StringIO
from textwrap import dedent
from unittest import TestCase

import pytest
import pyexcel_io.manager as manager
from pyexcel_io import get_data, save_data
from pyexcel_io.reader import Reader
from pyexcel_io.writer import Writer
from pyexcel_io._compact import OrderedDict

from .nose_tools import raises


class TestCSVReaders(TestCase):
    file_type = "csv"
    delimiter = ","

    def reader_class(self):
        return Reader(self.file_type)

    def setUp(self):
        self.test_file = "csv_book." + self.file_type
        self.data = [["1", "2", "3"], ["4", "5", "6"], ["7", "8", "9"]]
        self.expected_data = [[1, 2, 3], [4, 5, 6], [7, 8, 9]]
        with open(self.test_file, "w") as f:
            for row in self.data:
                f.write(self.delimiter.join(row) + "\n")

    def test_book_reader(self):
        b = self.reader_class()
        b.open(self.test_file)
        sheets = b.read_all()
        self.assertEqual(list(sheets[self.test_file]), self.expected_data)

    def test_book_reader_from_memory_source(self):
        io = manager.get_io(self.file_type)
        with open(self.test_file, "r") as f:
            io.write(f.read())
        io.seek(0)
        b = self.reader_class()
        b.open_stream(io)
        sheets = b.read_all()
        self.assertEqual(list(sheets[self.file_type]), self.expected_data)

    def tearDown(self):
        os.unlink(self.test_file)


class TestNewCSVReaders(TestCase):
    file_type = "csv"
    delimiter = ","

    def setUp(self):
        self.test_file = "csv_book." + self.file_type
        self.data = [["1", "2", "3"], ["4", "5", "6"], ["7", "8", "9"]]
        self.expected_data = [[1, 2, 3], [4, 5, 6], [7, 8, 9]]
        with open(self.test_file, "w") as f:
            for row in self.data:
                f.write(self.delimiter.join(row) + "\n")

    def test_book_reader(self):
        b = Reader(self.file_type)
        b.open(self.test_file)
        sheets = b.read_all()
        self.assertEqual(list(sheets[self.test_file]), self.expected_data)

    def test_book_reader_from_memory_source(self):
        io = manager.get_io(self.file_type)
        with open(self.test_file, "r") as f:
            io.write(f.read())
        io.seek(0)
        b = Reader(self.file_type)
        b.open_stream(io)
        sheets = b.read_all()
        self.assertEqual(list(sheets[self.file_type]), self.expected_data)

    def tearDown(self):
        os.unlink(self.test_file)


class TestTSVReaders(TestNewCSVReaders):
    file_type = "tsv"
    delimiter = "\t"


class TestReadMultipleSheets(TestCase):
    file_type = "csv"
    delimiter = ","

    def reader_class(self):
        return Reader(self.file_type)

    def setUp(self):
        self.test_file_formatter = "csv_multiple__%s__%s." + self.file_type
        self.merged_book_file = "csv_multiple." + self.file_type
        self.data = [["1", "2", "3"], ["4", "5", "6"], ["7", "8", "9"]]
        self.expected_data = [[1, 2, 3], [4, 5, 6], [7, 8, 9]]
        self.sheets = OrderedDict()
        self.sheets.update({"sheet1": self.data})
        self.sheets.update({"sheet2": self.data})
        self.sheets.update({"sheet3": self.data})
        self.expected_sheets = OrderedDict()
        self.expected_sheets.update({"sheet1": self.expected_data})
        self.expected_sheets.update({"sheet2": self.expected_data})
        self.expected_sheets.update({"sheet3": self.expected_data})
        index = 0
        for key, value in self.sheets.items():
            file_name = self.test_file_formatter % (key, index)
            with open(file_name, "w") as f:
                for row in value:
                    f.write(self.delimiter.join(row) + "\n")
            index = index + 1

    def test_multiple_sheet(self):
        b = self.reader_class()
        b.open(self.merged_book_file)
        sheets = b.read_all()
        for key in sheets:
            sheets[key] = list(sheets[key])
        self.assertEqual(sheets, self.expected_sheets)

    def test_read_one_from_many_by_name(self):
        b = self.reader_class()
        b.open(self.merged_book_file)
        sheets = b.read_sheet_by_name("sheet1")
        self.assertEqual(
            list(sheets["sheet1"]), self.expected_sheets["sheet1"]
        )

    @raises(ValueError)
    def test_read_one_from_many_by_non_existent_name(self):
        b = self.reader_class()
        b.open(self.merged_book_file)
        b.read_sheet_by_name("notknown")

    def test_read_one_from_many_by_index(self):
        b = self.reader_class()
        b.open(self.merged_book_file)
        sheets = b.read_sheet_by_index(1)
        self.assertEqual(
            list(sheets["sheet2"]), self.expected_sheets["sheet2"]
        )

    @raises(IndexError)
    def test_read_one_from_many_by_wrong_index(self):
        b = self.reader_class()
        b.open(self.merged_book_file)
        b.read_sheet_by_index(90)

    def tearDown(self):
        index = 0
        for key, value in self.sheets.items():
            file_name = self.test_file_formatter % (key, index)
            os.unlink(file_name)
            index = index + 1


class TestTSVBookReaders(TestReadMultipleSheets):
    file_type = "tsv"
    delimiter = "\t"


class TestWriteMultipleSheets(TestCase):
    file_type = "csv"

    result1 = dedent(
        """
        1,2,3
        4,5,6
        7,8,9
        """
    ).strip("\n")
    result2 = dedent(
        """
        1,2,3
        4,5,6
        7,8,1000
        """
    ).strip("\n")
    result3 = dedent(
        """
        1,2,3
        4,5,6888
        7,8,9
        """
    ).strip("\n")
    merged = dedent(
        """\
        ---pyexcel:sheet1---
        1,2,3
        4,5,6
        7,8,9
        ---pyexcel---
        ---pyexcel:sheet2---
        1,2,3
        4,5,6
        7,8,1000
        ---pyexcel---
        ---pyexcel:sheet3---
        1,2,3
        4,5,6888
        7,8,9
        ---pyexcel---
        """
    )

    def writer_class(self):
        return Writer(self.file_type)

    def reader_class(self):
        return Reader(self.file_type)

    def setUp(self):
        self.test_file_formatter = "csv_multiple__%s__%s." + self.file_type
        self.merged_book_file = "csv_multiple." + self.file_type
        self.data1 = [["1", "2", "3"], ["4", "5", "6"], ["7", "8", "9"]]
        self.data2 = [["1", "2", "3"], ["4", "5", "6"], ["7", "8", "1000"]]
        self.data3 = [["1", "2", "3"], ["4", "5", "6888"], ["7", "8", "9"]]
        self.expected_data1 = [[1, 2, 3], [4, 5, 6], [7, 8, 9]]
        self.expected_data2 = [[1, 2, 3], [4, 5, 6], [7, 8, 1000]]
        self.expected_data3 = [[1, 2, 3], [4, 5, 6888], [7, 8, 9]]
        self.sheets = OrderedDict()
        self.sheets.update({"sheet1": self.data1})
        self.sheets.update({"sheet2": self.data2})
        self.sheets.update({"sheet3": self.data3})
        self.expected_sheets = OrderedDict()
        self.expected_sheets.update({"sheet1": self.expected_data1})
        self.expected_sheets.update({"sheet2": self.expected_data2})
        self.expected_sheets.update({"sheet3": self.expected_data3})
        self.result_dict = OrderedDict()
        self.result_dict.update({"sheet1": self.result1})
        self.result_dict.update({"sheet2": self.result2})
        self.result_dict.update({"sheet3": self.result3})

    def test_multiple_sheet(self):
        w = self.writer_class()
        w.open(self.merged_book_file)
        w.write(self.sheets)
        w.close()
        index = 0
        for key, value in self.sheets.items():
            file_name = self.test_file_formatter % (key, index)
            with open(file_name, "r") as f:
                content = f.read().replace("\r", "")
                assert content.strip("\n") == self.result_dict[key]
            index = index + 1
        self.delete_files()

    def test_multiple_sheet_into_memory(self):
        io = manager.get_io(self.file_type)
        w = self.writer_class()
        w.open_stream(io, lineterminator="\n")
        w.write(self.sheets)
        w.close()
        content = io.getvalue()
        self.assertEqual(content, self.merged)

    def test_multiple_sheet_into_memory_2(self):
        """Write csv book into a single stream"""
        io = manager.get_io(self.file_type)
        w = self.writer_class()
        w.open_stream(io, lineterminator="\n")
        w.write(self.sheets)
        w.close()
        reader = self.reader_class()
        reader.open_stream(io, lineterminator="\n", multiple_sheets=True)
        sheets = reader.read_all()
        for sheet in sheets:
            sheets[sheet] = list(sheets[sheet])
        self.assertEqual(sheets, self.expected_sheets)

    def delete_files(self):
        index = 0
        for key, value in self.sheets.items():
            file_name = self.test_file_formatter % (key, index)
            os.unlink(file_name)
            index = index + 1


class TestTSVWriteMultipleSheets(TestWriteMultipleSheets):
    file_type = "tsv"

    result1 = dedent(
        """
        1\t2\t3
        4\t5\t6
        7\t8\t9
        """
    ).strip("\n")
    result2 = dedent(
        """
        1\t2\t3
        4\t5\t6
        7\t8\t1000
        """
    ).strip("\n")
    result3 = dedent(
        """
        1\t2\t3
        4\t5\t6888
        7\t8\t9
        """
    ).strip("\n")
    merged = dedent(
        """\
        ---pyexcel:sheet1---
        1\t2\t3
        4\t5\t6
        7\t8\t9
        ---pyexcel---
        ---pyexcel:sheet2---
        1\t2\t3
        4\t5\t6
        7\t8\t1000
        ---pyexcel---
        ---pyexcel:sheet3---
        1\t2\t3
        4\t5\t6888
        7\t8\t9
        ---pyexcel---
        """
    )


class TestWriter(TestCase):
    file_type = "csv"

    result = dedent(
        """
        1,2,3
        4,5,6
        7,8,9
        """
    ).strip("\n")

    def writer_class(self):
        return Writer(self.file_type)

    def setUp(self):
        self.test_file = "csv_book." + self.file_type
        self.data = [["1", "2", "3"], ["4", "5", "6"], ["7", "8", "9"]]

    def test_book_writer(self):
        w = self.writer_class()
        w.open(self.test_file)
        w.write({None: self.data})
        w.close()
        with open(self.test_file, "r") as f:
            content = f.read().replace("\r", "")
            self.assertEqual(content.strip("\n"), self.result)

    def tearDown(self):
        os.unlink(self.test_file)


class TestTSVWriters(TestWriter):
    file_type = "tsv"

    result = dedent(
        """
        1\t2\t3
        4\t5\t6
        7\t8\t9
        """
    ).strip("\n")


class TestMemoryWriter(TestCase):
    file_type = "csv"

    result = dedent(
        """
           1,2,3
           4,5,6
           7,8,9
        """
    ).strip("\n")

    def writer_class(self):
        return Writer(self.file_type)

    def setUp(self):
        self.test_file = "csv_book." + self.file_type
        self.data = [["1", "2", "3"], ["4", "5", "6"], ["7", "8", "9"]]

    def test_book_writer_to_memroy(self):
        io = manager.get_io(self.file_type)
        w = self.writer_class()
        w.open_stream(io, single_sheet_in_book=True)
        w.write({self.file_type: self.data})
        w.close()
        content = io.getvalue().replace("\r", "")
        assert content.strip("\n") == self.result


class TestTSVMemoryWriter(TestMemoryWriter):
    file_type = "tsv"

    result = dedent(
        """
           1\t2\t3
           4\t5\t6
           7\t8\t9
        """
    ).strip("\n")


@pytest.mark.parametrize("file_type", ["csv", "tsv"])
def test_multiple_sheets_numeric_order(tmp_path, file_type):
    book_path = tmp_path / ("book." + file_type)
    sheets = OrderedDict((f"sheet_{i}", [[i]]) for i in range(12))
    save_data(str(book_path), sheets)

    result = get_data(str(book_path))
    assert list(result.keys()) == [f"sheet_{i}" for i in range(12)]
    assert result == sheets

    assert get_data(str(book_path), sheet_index=2) == {"sheet_2": [[2]]}
    assert get_data(str(book_path), sheet_index=10) == {"sheet_10": [[10]]}


@pytest.mark.parametrize("file_type", ["csv", "tsv"])
def test_multiple_sheets_special_path_characters(tmp_path, file_type):
    special_dir = tmp_path / "data[1]+(a)"
    special_dir.mkdir()
    book_path = special_dir / ("report[2]." + file_type)
    sheets = OrderedDict(
        [
            ("first", [[1, 2]]),
            ("part__b", [[3, 4]]),
        ]
    )
    save_data(str(book_path), sheets)

    for candidate in (str(book_path), str(book_path).replace(os.sep, "/")):
        result = get_data(candidate)
        assert list(result.keys()) == ["first", "part__b"]
        assert result == sheets


def test_multiple_sheets_non_numeric_suffix_fallback(tmp_path):
    files = [
        ("book__alpha__0.csv", "1\n"),
        ("book__beta__10.csv", "10\n"),
        ("book__gamma__2.csv", "2\n"),
        ("book__extra__draft.csv", "99\n"),
    ]
    for name, content in files:
        (tmp_path / name).write_text(content, encoding="utf-8")

    result = get_data(str(tmp_path / "book.csv"))
    assert list(result.keys()) == ["alpha", "gamma", "beta", "extra"]
    assert result["alpha"] == [[1]]
    assert result["gamma"] == [[2]]
    assert result["beta"] == [[10]]
    assert result["extra"] == [[99]]


@pytest.mark.parametrize("file_type", ["csv", "tsv"])
@pytest.mark.parametrize(
    "name", ["Sales, 2026", 'the "best"', "a\tb", "two\nlines", "---x---"]
)
def test_sheet_names_in_a_stream_are_unquoted(file_type, name):
    data = {name: [["a, b", 1], ["c\td", 2]], "Sheet 2": [[3]]}
    stream = StringIO()
    save_data(stream, data, file_type=file_type)

    result = get_data(stream, file_type=file_type, multiple_sheets=True)
    assert result == data

    result = get_data(
        stream.getvalue(), file_type=file_type, multiple_sheets=True
    )
    assert result == data


def test_sheet_names_in_a_stream_with_custom_delimiter():
    data = {"a:b": [[1, "x:y"]], "c;d": [[2]]}
    stream = StringIO()
    save_data(stream, data, delimiter=":")
    result = get_data(stream, multiple_sheets=True, delimiter=":")
    assert result == data


@pytest.mark.parametrize("file_type", ["csv", "tsv"])
@pytest.mark.parametrize(
    "options",
    [
        {"quoting": csv.QUOTE_ALL, "quotechar": "'"},
        {"quoting": csv.QUOTE_NONNUMERIC},
        {"delimiter": "-"},
    ],
)
def test_multiple_sheets_with_quoted_separators(file_type, options):
    data = {
        "Sales": [["A", "---pyexcel---"]],
        "Empty": [],
        "Costs": [["B", 3]],
    }
    stream = StringIO()
    save_data(stream, data, file_type=file_type, **options)

    result = get_data(
        stream, file_type=file_type, multiple_sheets=True, **options
    )
    assert list(result.items()) == list(data.items())


def test_multiple_sheets_with_unix_dialect():
    data = {"Sales": [[5]], "Costs": [[3]]}
    stream = StringIO()
    save_data(stream, data, dialect="unix")

    assert get_data(stream, multiple_sheets=True, dialect="unix") == data


def test_quoted_marker_is_data_with_unquoted_separators():
    stream = StringIO(
        '---pyexcel:Notes---\r\n"---pyexcel---"\r\n---pyexcel---\r\n'
    )
    assert get_data(stream, multiple_sheets=True) == {
        "Notes": [["---pyexcel---"]]
    }


@pytest.mark.parametrize("line_break", ["\n", "\r\n", "\r"])
def test_multiple_sheets_in_a_stream_keep_line_breaks_in_cells(line_break):
    data = {"a": [["x%sy" % line_break, 1]], "b": [[2]]}
    stream = StringIO()
    save_data(stream, data)
    assert get_data(stream, multiple_sheets=True) == data


@pytest.mark.parametrize(
    "terminator", ["\n", "\r\n", "\r", "|", "|\n", "\n\n"]
)
def test_multiple_sheets_in_a_stream_with_line_terminator(terminator):
    data = {"a, b": [[1, "x"], [3, 4]], "c": [[2]]}
    stream = StringIO()
    save_data(stream, data, lineterminator=terminator)
    result = get_data(stream, multiple_sheets=True, lineterminator=terminator)
    assert result == data


@pytest.mark.parametrize("file_type", ["csv", "tsv"])
@pytest.mark.parametrize("encoding", ["utf-8", "utf-8-sig", "utf-16"])
def test_multiple_sheets_from_a_binary_stream(file_type, encoding):
    data = {"销售,华东": [['"苹果",\r\n加急', 2]], "采购": [["茶叶", 3]]}
    stream = StringIO()
    save_data(stream, data, file_type=file_type)
    upload = BytesIO(stream.getvalue().encode(encoding))
    options = {"encoding": encoding} if encoding == "utf-16" else {}

    result = get_data(
        upload, file_type=file_type, multiple_sheets=True, **options
    )
    assert list(result.items()) == list(data.items())


def test_reader_uses_plugin_for_each_input_location(tmp_path):
    path = tmp_path / "book.csv"
    path.write_text("1,2\n", encoding="utf-8")
    reader = Reader("csv")

    reader.open_content("3,4\n")
    content = {key: list(value) for key, value in reader.read_all().items()}
    assert content == {"csv": [[3, 4]]}

    reader.open(str(path))
    content = {key: list(value) for key, value in reader.read_all().items()}
    assert content == {path.name: [[1, 2]]}
    reader.close()


def test_writer_uses_plugin_for_each_output_location(tmp_path):
    path = tmp_path / "book.csv"
    stream = StringIO()
    writer = Writer("csv")

    writer.open_stream(stream, single_sheet_in_book=True)
    writer.write({"pyexcel_sheet1": [[1, 2]]})
    writer.close()
    assert stream.getvalue() == "1,2\r\n"

    writer.open(str(path), lineterminator="\n")
    writer.write({"pyexcel_sheet1": [[3, 4]]})
    writer.close()
    assert path.read_text(encoding="utf-8") == "3,4\n"
