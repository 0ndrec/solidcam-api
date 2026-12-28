# Changelog

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [0.3.0] - 2026-12-28

### Fixed

- `list_tools()` returned a blank first entry and dropped tools.  `GetToolName` /
  `GetToolType` take a tool *tag*, not a zero-based position.  Tags start at 1, each tool
  owns a run of tags, deleted tools leave gaps, and clamping fixtures also own tags.
  `list_tools()` now gets each tool's tag from `GetToolTag` and returns tools in
  SolidCAM's list order, without fixtures.  `Tool.index` is now the tool's tag, so
  `get_tool(t.index)` round-trips.
- `get_tool_type()` now returns `-1` for "no tool" instead of the raw COM value `65535`.
- `get_tool_tag()`: SolidCAM treats `number` as a 0-based position in its tool list, not
  the tool number as the vendor PDF says, so a tool number returned another tool's tag.
  This is now documented, `position` and `turret` are sent as strings (their declared
  COM type), and a result of `0` (no tool at that position) raises `SolidCAMAPIError`
  instead of being returned as a tag.
- `tool_sheet_count`, `get_tool_sheet_name()` and `list_tool_sheet_names()` failed on real
  SolidCAM: they called `ToolSheetCount` / `GetToolSheetName`, which don't exist.  They now
  call `ToolSheetTemplateCount` / `GetToolSheetTemplateName`.
- `save_to_folder()` failed on real SolidCAM: it called `SaveToFolder`, which doesn't exist
  (the PDF entry duplicates `Save`).  It now does the same as `save()`.
- Added a test that checks every COM member the library calls against SolidCAM 2025's
  `IAutomation` interface.  The mocked COM object accepts any name, which is how these
  three slipped through.
- CI: the test matrix ran every job on Python 3.13, because `.python-version` pins 3.13
  and `uv run` follows it.  Jobs now set `UV_PYTHON`, so 3.10, 3.11 and 3.12 are actually
  tested.
- CI: pushes to `master` now trigger CI (the workflow listed `main`, which doesn't exist).
- Package metadata: the Changelog URL pointed to the nonexistent `main` branch.

### Changed

- **Breaking:** `ToolType` now holds SolidCAM's cutter-type codes (`DRILL = 0`,
  `ROUGH_MILL = 1`, `END_MILL = 2`, … `CONVEX_TIP = 31`, `NONE = -1`), taken from
  SolidCAM 2025 and checked against live tools.  The old `MILLING` / `TURNING` /
  `WIRE_CUT` members came from the vendor PDF and were wrong: an end mill (2) was
  reported as `TURNING` and a drill (0) as `NONE`.  `GetToolType` values for turning
  tools are unverified.
- **Breaking (typing):** `get_tool_tag(number, position="", station=0, turret="")`:
  `position` and `turret` are now `str` and optional.  Integers still work at runtime.

## [0.2.0] - 2026-07-02

### Added

- Support for `os.PathLike[str]` in all path-accepting methods (`open`, `save`, `save_as`,
  `save_to_folder`, `open_host_file`, `render_preview`, `change_post_processor_directory`,
  `change_reference_model`, `create_new_part`).
- `open_part()` context manager for guaranteed part cleanup.
- Logging support with `logging.getLogger("solidcam_api")` for debugging COM calls.
- `ScAutom` Protocol for static type checking of COM interface.

### Changed

- `save()`, `save_as()`, `save_to_folder()` now accept `str | os.PathLike[str]`.
- `save()` and `save_to_folder()` now return `pathlib.Path` instead of `str`.
- `calculate()` and `calculate_operations()` now require keyword-only arguments.
- `start_application()` now requires keyword-only `wait_for_plugin` argument.
- `pid` property now returns `int` instead of `float`.
- Minimum Python version lowered from 3.13 to 3.10.

### Fixed

- Version now read dynamically from package metadata instead of hardcoded.
- Removed obsolete `ANN101`/`ANN102` ruff rules from config.
- Fixed `type: ignore[import]` to `type: ignore[import-untyped]` in `_com.py`.

### Removed

- Hardcoded version string in `__init__.py`.

## [0.1.0] - 2025-01-01

### Added

- Initial release with full SolidCAM Automation API coverage.
- Typed interface with `mypy --strict` compliance.
- 447 unit tests with 90% coverage.
- Support for all major API sections: General, CAD, CAM, Machine, Part, Operation, Tool, Geometry, Template.