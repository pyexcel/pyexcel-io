import re
import csv

import pyexcel_io._compact as compact
from pyexcel_io import constants
from pyexcel_io.sheet import NamedContent
from pyexcel_io.plugin_api import IReader
from pyexcel_io.readers.csv_sheet import CSVinMemoryReader

DEFAULT_SHEET_SEPARATOR_FORMATTER = f"---{constants.DEFAULT_NAME}---%s"
CSV_FORMAT_KEYWORDS = (
    "dialect",
    "delimiter",
    "doublequote",
    "escapechar",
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
        self.__line_terminator = keywords.get(
            constants.KEYWORD_LINE_TERMINATOR, constants.DEFAULT_CSV_NEWLINE
        )
        separator = DEFAULT_SHEET_SEPARATOR_FORMATTER % self.__line_terminator
        if multiple_sheets:
            # will be slow for large files
            file_stream.seek(0)
            content = file_stream.read()
            sheets = content.split(separator)
            named_contents = []
            for sheet in sheets:
                if sheet == "":  # skip empty named sheet
                    continue

                named_contents.append(self.__get_named_content(sheet))
            self.content_array = named_contents

        else:
            if hasattr(file_stream, "seek"):
                file_stream.seek(0)
            self.content_array = [NamedContent(self.file_type, file_stream)]

    def __get_named_content(self, sheet):
        if not self.__line_terminator.endswith("\n"):
            # csv.reader reads line by line, so it needs real line breaks
            sheet = sheet.replace(self.__line_terminator, "\n")
        stream = compact.StringIO(sheet)
        # csv.writer quotes the sheet name if it has a delimiter or a quote,
        # hence the first row has to be parsed as csv too
        csv_format = {
            key: value
            for key, value in self.keywords.items()
            if key in CSV_FORMAT_KEYWORDS
        }
        header = next(csv.reader(stream, **csv_format))
        result = re.match(constants.SEPARATOR_MATCHER, header[0], re.DOTALL)
        return NamedContent(result.group(1), compact.StringIO(stream.read()))

    def read_sheet(self, index):
        reader = CSVinMemoryReader(self.content_array[index], **self.keywords)
        self.handles.append(reader)
        return reader

    def close(self):
        for reader in self.handles:
            reader.close()
