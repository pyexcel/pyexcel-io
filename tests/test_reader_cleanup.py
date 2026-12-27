from io import StringIO

import pytest
from pyexcel_io import get_data, iget_data
from pyexcel_io.reader import Reader


def test_close_csv_after_renderer_error():
    source = StringIO("a,b\n1,2\n")

    def fail(row):
        raise ValueError("invalid row")

    with pytest.raises(ValueError, match="invalid row"):
        get_data(source, file_type="csv", row_renderer=fail)

    assert source.closed


def test_close_reader_when_stream_setup_fails(monkeypatch):
    closed = []
    close = Reader.close

    def record_close(reader):
        closed.append(reader)
        close(reader)

    monkeypatch.setattr(Reader, "close", record_close)
    with pytest.raises(IndexError):
        iget_data(StringIO("a,b\n"), file_type="csv", sheet_index=1)

    assert len(closed) == 1


def test_streaming_reader_stays_open_for_caller():
    source = StringIO("a,b\n1,2\n")
    data, reader = iget_data(source, file_type="csv")
    try:
        assert list(data["csv"]) == [["a", "b"], [1, 2]]
        assert not source.closed
    finally:
        reader.close()
    assert source.closed
