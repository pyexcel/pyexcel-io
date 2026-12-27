import os
import re
import glob

from pyexcel_io import constants
from pyexcel_io.sheet import NamedContent
from pyexcel_io.plugin_api import IReader
from pyexcel_io.readers.csv_sheet import CSVFileReader

DEFAULT_NEWLINE = "\r\n"


class FileReader(IReader):
    def __init__(self, file_name, file_type, **keywords):
        """Load content from a file
        :params str filename: an accessible file path
        :returns: a book
        """
        self.handles = []
        self.keywords = keywords
        if file_type == constants.FILE_FORMAT_TSV:
            self.keywords["dialect"] = constants.KEYWORD_TSV_DIALECT
        self.__line_terminator = keywords.get(
            constants.KEYWORD_LINE_TERMINATOR, DEFAULT_NEWLINE
        )
        names = os.path.splitext(file_name)
        filepattern = "%s%s*%s*%s" % (
            glob.escape(names[0]),
            constants.DEFAULT_MULTI_CSV_SEPARATOR,
            constants.DEFAULT_MULTI_CSV_SEPARATOR,
            glob.escape(names[1]),
        )
        filelist = glob.glob(filepattern)
        if len(filelist) == 0:
            file_parts = os.path.split(file_name)
            self.content_array = [NamedContent(file_parts[-1], file_name)]

        else:
            base_names = os.path.splitext(os.path.basename(file_name))
            matcher = "%s%s(.*)%s(.*)%s\\Z" % (
                re.escape(base_names[0]),
                constants.DEFAULT_MULTI_CSV_SEPARATOR,
                constants.DEFAULT_MULTI_CSV_SEPARATOR,
                re.escape(base_names[1]),
            )
            tmp_file_list = []
            for filen in filelist:
                basename = os.path.basename(filen)
                result = re.match(matcher, basename, re.DOTALL) or re.match(
                    matcher, basename, re.DOTALL | re.IGNORECASE
                )
                tmp_file_list.append((result.group(1), result.group(2), filen))
            ret = []
            for lsheetname, index, filen in sorted(
                tmp_file_list, key=_sheet_sort_key
            ):
                ret.append(NamedContent(lsheetname, filen))
            self.content_array = ret

    def read_sheet(self, index):
        reader = CSVFileReader(self.content_array[index], **self.keywords)
        self.handles.append(reader)
        return reader

    def close(self):
        for reader in self.handles:
            reader.close()
        self.handles = []


def _sheet_sort_key(item):
    _, index, _ = item
    if index and all("0" <= ch <= "9" for ch in index):
        return (0, int(index), index)
    return (1, 0, index)
