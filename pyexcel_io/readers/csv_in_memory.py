import re
import csv

import pyexcel_io._compact as compact
from pyexcel_io import constants
from pyexcel_io.sheet import NamedContent
from pyexcel_io.plugin_api import IReader
from pyexcel_io.readers.csv_sheet import CSVinMemoryReader, skip_bom

CSV_FORMAT_KEYWORDS = (
    "dialect",
    "delimiter",
    "doublequote",
    "escapechar",
    "lineterminator",
    "quotechar",
    "quoting",
    "skipinitialspace",
    "strict",
)


class MemoryReader(IReader):
    def __init__(
        self, file_stream, file_type, multiple_sheets=False, **keywords
    ):
        """Load content from memory
        :params stream file_content: the actual file content in memory
        :returns: a book
        """
        self.handles = []
        self.keywords = keywords
        if file_type == constants.FILE_FORMAT_TSV:
            self.keywords["dialect"] = constants.KEYWORD_TSV_DIALECT
        self.file_type = file_type

        self.__load_from_memory_flag = True
        if multiple_sheets:
            # CSVMemoryWriter writes the separator as a CSV row, so it can
            # be quoted or escaped even when the sheet name is simple.
            csv_format = {
                key: value
                for key, value in keywords.items()
                if key in CSV_FORMAT_KEYWORDS
            }
            marker = compact.StringIO()
            writer = csv.writer(marker, **csv_format)
            writer.writerow([constants.SEPARATOR_FORMATTER % ""])
            self.__dialect = writer.dialect
            file_stream.seek(0)
            content = file_stream.read()
            if isinstance(content, bytes):
                encoding = keywords.get("encoding", "utf-8")
                content = content.decode(skip_bom(encoding))
            sheets = self.__split_sheets(content, marker.getvalue())
            self.content_array = [
                self.__get_named_content(sheet) for sheet in sheets if sheet
            ]
        else:
            if hasattr(file_stream, "seek"):
                file_stream.seek(0)
            self.content_array = [NamedContent(self.file_type, file_stream)]

    def __split_sheets(self, content, marker):
        terminator = self.__dialect.lineterminator
        if terminator not in ("\n", "\r\n", "\r"):
            # csv.reader only knows the standard line breaks.
            content = content.replace(terminator, "\n")
            marker = marker.replace(terminator, "\n")

        # Compare the raw record so a quoted marker can still be data.
        # A physical line inside a multiline field is not a record.
        stream = compact.StringIO(content, newline="")
        sheet_start = row_start = 0
        for _ in csv.reader(stream, self.__dialect):
            row_end = stream.tell()
            if content[row_start:row_end] == marker:
                yield content[sheet_start:row_start]
                sheet_start = row_end
            row_start = row_end
        yield content[sheet_start:]

    def __get_named_content(self, sheet):
        stream = compact.StringIO(sheet, newline="")
        header = next(csv.reader(stream, self.__dialect))
        result = re.match(constants.SEPARATOR_MATCHER, header[0], re.DOTALL)
        return NamedContent(
            result.group(1), compact.StringIO(stream.read(), newline="")
        )

    def read_sheet(self, index):
        reader = CSVinMemoryReader(self.content_array[index], **self.keywords)
        self.handles.append(reader)
        return reader

    def close(self):
        for reader in self.handles:
            reader.close()
