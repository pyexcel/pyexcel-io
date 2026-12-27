# Memory: pyexcel-io

Read [AGENT.md](AGENT.md) for the mandatory memory workflow and existing changelog/version-bump rules. Some existing rules refer to `pyexcel/` paths rather than this repository's `pyexcel_io/` package; preserve those instructions and check the actual target before acting.

## Purpose and dependencies
- `pyexcel_io` provides the lower-level tabular read/write API used by pyexcel. It includes CSV/TSV and zipped CSV/TSV handlers, database adapters, and a plugin interface for other formats. Runtime metadata declares `lml>=0.0.4`; optional extras include `chardet` and format plugins such as `pyexcel-ods3`.
- The public package exports `get_data`, `iget_data`, and `save_data` from `io.py`. Data is generally a mapping of sheet names to rows; `save_data` also wraps a list or generator as one sheet.

## Read/write flow
- `io.py` distinguishes file names, streams, and content, resolves the file type, tries legacy plugins first, and falls back to `Reader`/`Writer` for v2 plugins. A `library` argument can select a plugin. V2 reader locations are `file`, `content`, and `memory`; writer locations depend on each registration.
- `get_data` materializes rows and closes the reader. `iget_data` returns `(data, reader)` with row iterators for the caller to close. If sheet selection or row collection fails before this handoff, `load_data` closes the opened reader. Passing `streaming=True` to `get_data` warns but still takes the materialized path. Actual memory usage also depends on the selected plugin.
- `reader.py` separates common sheet options from native-plugin keywords and wraps sheets in `EncapsulatedSheetReader`. `sheet.py` applies row/column slicing and skip functions, optional row rendering, and trailing-empty-cell handling. `SheetReader._collect_row` buffers only undecided empty cells and releases discarded cells before the row is rendered or yielded. `writer.py` dispatches to a native writer; `plugin_api/` defines `IReader`, `ISheet`, `IWriter`, `ISheetWriter`, and `NamedContent`.
- `book.py` and its `BookReader`/`BookWriter` are the deprecated legacy plugin API, still supported by the legacy managers. `service.py` contains shared value/date/time conversions; `manager.py` tracks registered stream types and constructs text or binary in-memory streams.
- The shared ODS converters write negative durations with a leading minus sign. They read negative durations as `datetime.timedelta` and return `None` for values below `timedelta.min`.

## Plugin registration and layout
- CSV and TSV share `CSVSheetReader`, which applies type detection only to nonempty strings and preserves floats returned by `csv.reader` with `csv.QUOTE_NONNUMERIC`.
- The CSVZ and TSVZ reader skips encoding detection for empty archive entries and returns an empty sheet.
- Package import calls `plugins.load_plugins` to scan `pyexcel_` packages via lml, excluding `pyexcel_io`, `pyexcel_webio`, and `pyexcel_text`, and explicitly includes built-in readers, writers, and database plugins. `plugins.py` contains old and v2 managers plus `IOPluginInfoChain` and `IOPluginInfoChainV2`; v2 keys combine location and file type.
- `readers/__init__.py` and `writers/__init__.py` register CSV/TSV as text and CSVZ/TSVZ as binary; implementations live alongside those registrations. The UTF-8 memory-mapped reader preserves physical line endings and blank lines for the CSV parser. With `multiple_sheets`, the in-memory reader parses each sheet's `---pyexcel:name---` row as CSV, because the writer quotes names when needed, and passes the remaining text on unchanged. `database/__init__.py` registers Django and SQLAlchemy readers/writers and a queryset reader; adapters live in `database/exporters/` and `database/importers/`.
- When changing a plugin, check its declared locations and stream type as well as dispatch and resource cleanup. Known plugin lists in `utils.py` influence missing-plugin messages and do not alone establish that a plugin is installed.

## Tests and generated files
- `tests/` covers public I/O, legacy and v2 CSV/CSVZ, plugin APIs, filters, conversions, database adapters, and pyexcel integration; fixtures are under `tests/fixtures/`. `tests/requirements.txt` lists test dependencies; database/integration tests may need additional compatible packages or configuration. From the repository root, `test.sh` runs pytest with doctest modules under coverage; `Makefile` also has lint and format targets.
- Moban configuration is in `.moban.yml` and `pyexcel-io.yml`; local templates are in `.moban.d/`. Explicit generated targets include `setup.py`, `README.rst`, `docs/source/conf.py`, `docs/source/index.rst`, and `.gitignore`. For generated changes, inspect the applicable configuration/template and inherited moban rules rather than assuming every file is generated. Existing version-bump exclusions in `AGENT.md` still apply.
