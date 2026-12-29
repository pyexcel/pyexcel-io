import io
import mmap
import zipfile

import pytest

from pyexcel_io import get_data

CONTENT = b"\xef\xbb\xbfname,age\r\nann,3\r\n"
ROWS = [["name", "age"], ["ann", 3]]


def read(**keywords):
    data = get_data(**keywords)
    return list(data.values())[0]


@pytest.mark.parametrize("keywords", [{}, {"encoding": "utf-8"}])
def test_byte_order_mark_is_not_part_of_the_first_cell(tmp_path, keywords):
    path = tmp_path / "bom.csv"
    path.write_bytes(CONTENT)

    assert read(afile=str(path), **keywords) == ROWS
    assert read(afile=CONTENT, file_type="csv", **keywords) == ROWS
    stream = io.BytesIO(CONTENT)
    assert read(afile=stream, file_type="csv", **keywords) == ROWS


def test_byte_order_mark_in_a_memory_map(tmp_path):
    path = tmp_path / "bom.csv"
    path.write_bytes(CONTENT)

    with open(path, "rb") as handle:
        mapped = mmap.mmap(handle.fileno(), 0, access=mmap.ACCESS_READ)
        assert read(afile=mapped, file_type="csv") == ROWS


def test_byte_order_mark_in_csvz_with_explicit_encoding(tmp_path):
    path = tmp_path / "bom.csvz"
    with zipfile.ZipFile(path, "w") as archive:
        archive.writestr("sheet.csv", CONTENT)

    assert read(afile=str(path), encoding="utf-8") == ROWS
