"""
pyexcel_io.fileformat.csvz
~~~~~~~~~~~~~~~~~~~~~~~~~~~

The lower level csvz file format handler.

:copyright: (c) 2014-2026 by C Wang
:license: New BSD License, see LICENSE for more details
"""

import zipfile
from io import BytesIO

try:
    import chardet
except ImportError:
    print("Please install chardet so as to use csvz")
    raise
from pyexcel_io import constants
from pyexcel_io.sheet import NamedContent
from pyexcel_io._compact import StringIO
from pyexcel_io.readers.csv_sheet import CSVinMemoryReader, skip_bom
from pyexcel_io.plugin_api.abstract_reader import IReader


class FileReader(IReader):
    def __init__(self, file_alike_object, file_type, **keywords):
        self.content_array = []
        try:
            self.zipfile = zipfile.ZipFile(file_alike_object, "r")
            sheets = [
                NamedContent(_get_sheet_name(info.filename), info.filename)
                for info in self.zipfile.infolist()
                if not info.is_dir()
            ]
            self.content_array = sheets
            self.keywords = keywords
            if file_type == constants.FILE_FORMAT_TSVZ:
                self.keywords["dialect"] = constants.KEYWORD_TSV_DIALECT

        except zipfile.BadZipfile:
            print("StringIO instance was passed by any chance?")
            raise

    def close(self):
        if self.zipfile:
            self.zipfile.close()

    def read_sheet(self, index):
        name = self.content_array[index].name
        content = self.zipfile.read(self.content_array[index].payload)
        if content:
            encoding = self.keywords.get("encoding")
            if encoding is None:
                encoding = _detect_encoding(content)
            sheet = StringIO(content.decode(skip_bom(encoding)), newline="")
        else:
            sheet = StringIO()

        return CSVinMemoryReader(NamedContent(name, sheet), **self.keywords)


class ContentReader(FileReader):
    def __init__(self, file_content, file_type, **keywords):
        io = BytesIO(file_content)
        super().__init__(io, file_type, **keywords)


def _detect_encoding(content):
    """Recognise utf-8, which is what the writer uses, before guessing."""
    # bytes with NUL can be utf-16, plain ASCII bytes can be iso-2022-jp
    if b"\0" not in content and not content.isascii():
        try:
            content.decode("utf-8")
            return "utf-8"
        except UnicodeDecodeError:
            pass
    return chardet.detect(content)["encoding"]


def _get_sheet_name(filename):
    len_of_a_dot = 1
    len_of_csv_word = 3
    name_len = len(filename) - len_of_a_dot - len_of_csv_word
    return filename[:name_len]
