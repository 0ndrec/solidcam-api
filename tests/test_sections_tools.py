from __future__ import annotations

from unittest.mock import MagicMock

import pytest

from solidcam_api import SolidCAMClient
from solidcam_api.enums import ToolType
from solidcam_api.exceptions import SolidCAMAPIError
from solidcam_api.models import Tool

COM_NO_TOOL_TYPE = 0xFFFF

DOVE = ("Tool [27] (DOVE TAIL MILL D27.5 R0)", 11)
END_MILL = ("Tool [13] (END MILL D10)", 2)


Entry = tuple[int, int, tuple[str, int]]


def install_part(
    fake_com: MagicMock,
    tools: list[Entry],
    fixtures: list[Entry] | None = None,
) -> None:
    """Make the tool COM calls answer the way SolidCAM 2025 does.

    Each entry is ``(first_tag, tag_run, (name, type_code))``: it owns tags
    ``first_tag .. first_tag + tag_run - 1`` and GetToolName/GetToolType
    resolve every one of them to it.  Unowned tags return ``""`` and
    ``0xFFFF``.  *tools* is in SolidCAM's tool-list order:
    ``GetToolTag(i, ...)`` returns the first tag of ``tools[i]`` and ``0``
    past the end.  *fixtures* own tags but are not in the tool list or
    ``ToolCount``.
    """
    owner: dict[int, tuple[str, int]] = {}
    for first, run, entry in [*tools, *(fixtures or [])]:
        for tag in range(first, first + run):
            owner[tag] = entry
    tool_tags = [first for first, _, _ in tools]
    fake_com.ToolCount = len(tools)
    fake_com.GetToolName.side_effect = lambda tag: owner.get(tag, ("", 0))[0]
    fake_com.GetToolType.side_effect = lambda tag: owner.get(tag, ("", COM_NO_TOOL_TYPE))[1]
    fake_com.GetToolTag.side_effect = lambda number, position, station, turret: (
        tool_tags[number] if 0 <= number < len(tool_tags) else 0
    )


# ---------------------------------------------------------------------------
# tool_count property
# ---------------------------------------------------------------------------


def test_tool_count_reads_com_tool_count(
    connected_client: SolidCAMClient, fake_com: MagicMock
) -> None:
    fake_com.ToolCount = 5
    assert connected_client.tool_count == 5


def test_tool_count_returns_zero_when_empty(
    connected_client: SolidCAMClient, fake_com: MagicMock
) -> None:
    fake_com.ToolCount = 0
    assert connected_client.tool_count == 0


def test_tool_count_is_int_type(connected_client: SolidCAMClient, fake_com: MagicMock) -> None:
    fake_com.ToolCount = 3
    assert isinstance(connected_client.tool_count, int)


def test_tool_count_reflects_updated_com_value(
    connected_client: SolidCAMClient, fake_com: MagicMock
) -> None:
    fake_com.ToolCount = 2
    assert connected_client.tool_count == 2
    fake_com.ToolCount = 7
    assert connected_client.tool_count == 7


# ---------------------------------------------------------------------------
# tool_sheet_count property
# ---------------------------------------------------------------------------


def test_tool_sheet_count_reads_com_tool_sheet_count(
    connected_client: SolidCAMClient, fake_com: MagicMock
) -> None:
    fake_com.ToolSheetTemplateCount = 3
    assert connected_client.tool_sheet_count == 3


def test_tool_sheet_count_returns_zero_when_no_sheets(
    connected_client: SolidCAMClient, fake_com: MagicMock
) -> None:
    fake_com.ToolSheetTemplateCount = 0
    assert connected_client.tool_sheet_count == 0


def test_tool_sheet_count_is_int_type(
    connected_client: SolidCAMClient, fake_com: MagicMock
) -> None:
    fake_com.ToolSheetTemplateCount = 2
    assert isinstance(connected_client.tool_sheet_count, int)


def test_tool_sheet_count_reflects_updated_com_value(
    connected_client: SolidCAMClient, fake_com: MagicMock
) -> None:
    fake_com.ToolSheetTemplateCount = 1
    assert connected_client.tool_sheet_count == 1
    fake_com.ToolSheetTemplateCount = 4
    assert connected_client.tool_sheet_count == 4


# ---------------------------------------------------------------------------
# get_tool_name()
# ---------------------------------------------------------------------------


def test_get_tool_name_calls_com_with_index(
    connected_client: SolidCAMClient, fake_com: MagicMock
) -> None:
    fake_com.GetToolName.return_value = "Endmill_10mm"
    connected_client.get_tool_name(0)
    fake_com.GetToolName.assert_called_once_with(0)


def test_get_tool_name_returns_string_from_com(
    connected_client: SolidCAMClient, fake_com: MagicMock
) -> None:
    fake_com.GetToolName.return_value = "Endmill_10mm"
    result = connected_client.get_tool_name(0)
    assert result == "Endmill_10mm"


def test_get_tool_name_returns_str_type(
    connected_client: SolidCAMClient, fake_com: MagicMock
) -> None:
    fake_com.GetToolName.return_value = "Drill_5mm"
    result = connected_client.get_tool_name(0)
    assert isinstance(result, str)


def test_get_tool_name_forwards_nonzero_index(
    connected_client: SolidCAMClient, fake_com: MagicMock
) -> None:
    fake_com.GetToolName.return_value = "Ballmill_8mm"
    connected_client.get_tool_name(4)
    fake_com.GetToolName.assert_called_once_with(4)


# ---------------------------------------------------------------------------
# get_tool_type()
# ---------------------------------------------------------------------------


def test_get_tool_type_calls_com_with_index(
    connected_client: SolidCAMClient, fake_com: MagicMock
) -> None:
    fake_com.GetToolType.return_value = 1
    connected_client.get_tool_type(0)
    fake_com.GetToolType.assert_called_once_with(0)


def test_get_tool_type_returns_int_from_com(
    connected_client: SolidCAMClient, fake_com: MagicMock
) -> None:
    fake_com.GetToolType.return_value = 1
    result = connected_client.get_tool_type(0)
    assert result == 1


def test_get_tool_type_returns_int_type(
    connected_client: SolidCAMClient, fake_com: MagicMock
) -> None:
    fake_com.GetToolType.return_value = 2
    result = connected_client.get_tool_type(0)
    assert isinstance(result, int)


def test_get_tool_type_forwards_nonzero_index(
    connected_client: SolidCAMClient, fake_com: MagicMock
) -> None:
    fake_com.GetToolType.return_value = 3
    connected_client.get_tool_type(5)
    fake_com.GetToolType.assert_called_once_with(5)


def test_get_tool_type_converts_com_no_tool_to_minus_one(
    connected_client: SolidCAMClient, fake_com: MagicMock
) -> None:
    # GetToolType is VT_UI2, so SolidCAM's TOOL_TYPE_NONE (-1) arrives as 65535.
    fake_com.GetToolType.return_value = COM_NO_TOOL_TYPE
    assert connected_client.get_tool_type(0) == -1 == ToolType.NONE


def test_get_tool_type_returns_drill_code_zero_unchanged(
    connected_client: SolidCAMClient, fake_com: MagicMock
) -> None:
    fake_com.GetToolType.return_value = 0
    assert connected_client.get_tool_type(1) == ToolType.DRILL


def test_get_tool_type_returns_end_mill_code(
    connected_client: SolidCAMClient, fake_com: MagicMock
) -> None:
    fake_com.GetToolType.return_value = 2
    assert connected_client.get_tool_type(5) == ToolType.END_MILL


# ---------------------------------------------------------------------------
# get_tool_tag()
# ---------------------------------------------------------------------------


def test_get_tool_tag_defaults_pass_strings_for_position_and_turret(
    connected_client: SolidCAMClient, fake_com: MagicMock
) -> None:
    # SolidCAM declares GetToolTag(number: UI2, position: BSTR, station: UI2, turret: BSTR).
    fake_com.GetToolTag.return_value = 3
    connected_client.get_tool_tag(0)
    fake_com.GetToolTag.assert_called_once_with(0, "", 0, "")


def test_get_tool_tag_forwards_explicit_arguments(
    connected_client: SolidCAMClient, fake_com: MagicMock
) -> None:
    fake_com.GetToolTag.return_value = 7
    connected_client.get_tool_tag(2, "1", station=3, turret="T1")
    fake_com.GetToolTag.assert_called_once_with(2, "1", 3, "T1")


def test_get_tool_tag_converts_legacy_int_position_and_turret_to_str(
    connected_client: SolidCAMClient, fake_com: MagicMock
) -> None:
    # 0.2.0 callers passed ints; keep them working, but send the declared type.
    fake_com.GetToolTag.return_value = 7
    connected_client.get_tool_tag(2, 0, 0, 1)  # type: ignore[arg-type]
    fake_com.GetToolTag.assert_called_once_with(2, "0", 0, "1")


def test_get_tool_tag_returns_int_tag(
    connected_client: SolidCAMClient, fake_com: MagicMock
) -> None:
    fake_com.GetToolTag.return_value = 39
    result = connected_client.get_tool_tag(2)
    assert result == 39
    assert isinstance(result, int)


def test_get_tool_tag_number_is_list_position_not_tool_number(
    connected_client: SolidCAMClient, fake_com: MagicMock
) -> None:
    # Live SolidCAM 2025: position 1 in the list was tool number 30 (tag 11).
    install_part(
        fake_com,
        [(3, 4, ("Tool [2] (END MILL D12)", 2)), (11, 4, ("Tool [30] (SPOT DRILL D4)", 21))],
    )
    tag = connected_client.get_tool_tag(1)
    assert tag == 11
    assert connected_client.get_tool_name(tag) == "Tool [30] (SPOT DRILL D4)"


def test_get_tool_tag_raises_when_no_tool_at_position(
    connected_client: SolidCAMClient, fake_com: MagicMock
) -> None:
    # SolidCAM returns 0 past the end of the list and leaves LastError at 0.
    install_part(fake_com, [(1, 4, DOVE), (5, 4, END_MILL)])
    with pytest.raises(SolidCAMAPIError) as exc_info:
        connected_client.get_tool_tag(2)
    assert exc_info.value.method == "GetToolTag"
    assert "no tool at position 2" in exc_info.value.description


def test_get_tool_tag_raises_api_error_when_last_error_nonzero(
    connected_client: SolidCAMClient, fake_com: MagicMock
) -> None:
    fake_com.GetToolTag.return_value = 0
    fake_com.LastError = 4
    fake_com.LastErrorDescription = "tool not found"
    with pytest.raises(SolidCAMAPIError) as exc_info:
        connected_client.get_tool_tag(99)
    assert exc_info.value.method == "GetToolTag"
    assert exc_info.value.code == 4
    assert exc_info.value.description == "tool not found"


# ---------------------------------------------------------------------------
# get_tool() — composite helper
# ---------------------------------------------------------------------------


def test_get_tool_returns_tool_instance(
    connected_client: SolidCAMClient, fake_com: MagicMock
) -> None:
    fake_com.GetToolName.return_value = "Endmill"
    fake_com.GetToolType.return_value = 1
    result = connected_client.get_tool(0)
    assert isinstance(result, Tool)


def test_get_tool_index_matches_requested_index(
    connected_client: SolidCAMClient, fake_com: MagicMock
) -> None:
    fake_com.GetToolName.return_value = "Endmill"
    fake_com.GetToolType.return_value = 1
    t = connected_client.get_tool(2)
    assert t.index == 2


def test_get_tool_name_field_matches_com_value(
    connected_client: SolidCAMClient, fake_com: MagicMock
) -> None:
    fake_com.GetToolName.return_value = "Ballmill_6mm"
    fake_com.GetToolType.return_value = 1
    t = connected_client.get_tool(0)
    assert t.name == "Ballmill_6mm"


def test_get_tool_type_code_field_matches_com_value(
    connected_client: SolidCAMClient, fake_com: MagicMock
) -> None:
    fake_com.GetToolName.return_value = "Insert"
    fake_com.GetToolType.return_value = 2
    t = connected_client.get_tool(0)
    assert t.type_code == 2


def test_get_tool_type_property_resolves_end_mill(
    connected_client: SolidCAMClient, fake_com: MagicMock
) -> None:
    install_part(fake_com, [(1, 4, DOVE), (5, 4, END_MILL)])
    t = connected_client.get_tool(5)
    assert t.type is ToolType.END_MILL


def test_get_tool_type_property_resolves_dove_mill(
    connected_client: SolidCAMClient, fake_com: MagicMock
) -> None:
    install_part(fake_com, [(1, 4, DOVE), (5, 4, END_MILL)])
    t = connected_client.get_tool(1)
    assert t.type is ToolType.DOVE_MILL


def test_get_tool_on_sub_tag_resolves_owning_tool(
    connected_client: SolidCAMClient, fake_com: MagicMock
) -> None:
    # Operations report a sub-tag (e.g. 8) inside the tool's run (5..8).
    install_part(fake_com, [(1, 4, DOVE), (5, 4, END_MILL)])
    t = connected_client.get_tool(8)
    assert (t.name, t.type) == (END_MILL[0], ToolType.END_MILL)


def test_get_tool_on_unused_tag_is_empty_with_type_none(
    connected_client: SolidCAMClient, fake_com: MagicMock
) -> None:
    install_part(fake_com, [(1, 4, DOVE)])
    t = connected_client.get_tool(0)
    assert t.name == ""
    assert t.type is ToolType.NONE


# ---------------------------------------------------------------------------
# list_tools() — convenience wrapper
# ---------------------------------------------------------------------------


def test_list_tools_returns_list(connected_client: SolidCAMClient, fake_com: MagicMock) -> None:
    fake_com.ToolCount = 0
    result = connected_client.list_tools()
    assert isinstance(result, list)


def test_list_tools_returns_empty_list_when_count_is_zero(
    connected_client: SolidCAMClient, fake_com: MagicMock
) -> None:
    fake_com.ToolCount = 0
    assert connected_client.list_tools() == []


def test_list_tools_contiguous_tags_returns_every_tool(
    connected_client: SolidCAMClient, fake_com: MagicMock
) -> None:
    # Bug report: the old range(0, N) gave a blank first entry and lost the last tool.
    drill = ("Tool [3] (DRILL D5)", 0)
    install_part(fake_com, [(1, 1, DOVE), (2, 1, END_MILL), (3, 1, drill)])
    result = connected_client.list_tools()
    assert [(t.index, t.name, t.type_code) for t in result] == [
        (1, *DOVE),
        (2, *END_MILL),
        (3, *drill),
    ]


def test_list_tools_matches_live_two_tool_part(
    connected_client: SolidCAMClient, fake_com: MagicMock
) -> None:
    # Recorded from SolidCAM 2025: tags 1-4 -> dovetail mill, 5-8 -> end mill.
    # range(1, count + 1) would return the dovetail mill twice here.
    install_part(fake_com, [(1, 4, DOVE), (5, 4, END_MILL)])
    result = connected_client.list_tools()
    assert [(t.index, t.name, t.type) for t in result] == [
        (1, DOVE[0], ToolType.DOVE_MILL),
        (5, END_MILL[0], ToolType.END_MILL),
    ]


def test_list_tools_matches_live_part_with_fixtures(
    connected_client: SolidCAMClient, fake_com: MagicMock
) -> None:
    # Recorded from SolidCAM 2025: two clamping fixtures own tags 1-2 and 7-8
    # (type 0xFFFF) but are not in ToolCount or GetToolTag's list.  The list
    # order is SolidCAM's own, not tag order.
    fixtures = [
        (1, 2, ("clamping fixture [1] (clamping fixture)", COM_NO_TOOL_TYPE)),
        (7, 2, ("clamping fixture1 [1] (clamping fixture1)", COM_NO_TOOL_TYPE)),
    ]
    tools_in_list_order = [
        (3, ("Tool [12] (END MILL D10)", 2)),
        (41, ("Tool [21] (END MILL D3)", 2)),
        (25, ("Tool [17] (BULL NOSE MILL D2 R0.05)", 1)),
        (13, ("Tool [30] (SPOT DRILL D4)", 21)),
        (37, ("Tool [20] (END MILL D4)", 2)),
        (29, ("Tool [19] (BALL NOSE D1.5 R0.75)", 15)),
        (17, ("Tool [14] (DRILL D3)", 0)),
        (21, ("Tool [15] (DRILL D4.9)", 0)),
        (9, ("Tool [13] (END MILL D3)", 2)),
        (33, ("Tool [18] (BULL NOSE MILL D1 R0.05)", 1)),
    ]
    install_part(fake_com, [(tag, 4, tool) for tag, tool in tools_in_list_order], fixtures)
    result = connected_client.list_tools()
    assert [(t.index, t.name, t.type_code) for t in result] == [
        (tag, name, code) for tag, (name, code) in tools_in_list_order
    ]
    assert [t.type for t in result][:4] == [
        ToolType.END_MILL,
        ToolType.END_MILL,
        ToolType.ROUGH_MILL,
        ToolType.SPOT,
    ]


def test_list_tools_lists_tools_with_identical_names_separately(
    connected_client: SolidCAMClient, fake_com: MagicMock
) -> None:
    install_part(fake_com, [(1, 4, END_MILL), (5, 4, END_MILL)])
    result = connected_client.list_tools()
    assert [t.index for t in result] == [1, 5]


def test_list_tools_handles_gap_left_by_deleted_tools(
    connected_client: SolidCAMClient, fake_com: MagicMock
) -> None:
    install_part(fake_com, [(1, 4, DOVE), (21, 4, END_MILL)])
    result = connected_client.list_tools()
    assert [t.index for t in result] == [1, 21]


def test_list_tools_index_round_trips_through_get_tool(
    connected_client: SolidCAMClient, fake_com: MagicMock
) -> None:
    install_part(fake_com, [(1, 4, DOVE), (5, 4, END_MILL)])
    for t in connected_client.list_tools():
        assert connected_client.get_tool(t.index) == t


def test_list_tools_makes_three_com_calls_per_tool(
    connected_client: SolidCAMClient, fake_com: MagicMock
) -> None:
    # Each COM call is a round trip into SolidCAM (~20 ms).
    install_part(fake_com, [(1, 4, DOVE), (5, 4, END_MILL), (9, 4, DOVE)])
    connected_client.list_tools()
    assert fake_com.GetToolTag.call_count == 3
    assert fake_com.GetToolName.call_count == 3
    assert fake_com.GetToolType.call_count == 3
    positions = [c.args[0] for c in fake_com.GetToolTag.call_args_list]
    assert positions == [0, 1, 2]


def test_list_tools_all_items_are_tool_instances(
    connected_client: SolidCAMClient, fake_com: MagicMock
) -> None:
    install_part(fake_com, [(1, 4, DOVE), (5, 4, END_MILL)])
    result = connected_client.list_tools()
    assert all(isinstance(t, Tool) for t in result)


def test_list_tools_raises_when_count_exceeds_tool_list(
    connected_client: SolidCAMClient, fake_com: MagicMock
) -> None:
    install_part(fake_com, [(1, 4, DOVE), (5, 4, END_MILL)])
    fake_com.ToolCount = 3
    with pytest.raises(SolidCAMAPIError, match="no tool at position 2"):
        connected_client.list_tools()


# ---------------------------------------------------------------------------
# set_operation_tool()
# ---------------------------------------------------------------------------


def test_set_operation_tool_calls_com_with_name_and_tag(
    connected_client: SolidCAMClient, fake_com: MagicMock
) -> None:
    connected_client.set_operation_tool("Op1", 42)
    fake_com.SetOperationTool.assert_called_once_with("Op1", 42)


def test_set_operation_tool_forwards_operation_name(
    connected_client: SolidCAMClient, fake_com: MagicMock
) -> None:
    connected_client.set_operation_tool("FinishProfile", 7)
    args, _ = fake_com.SetOperationTool.call_args
    assert args[0] == "FinishProfile"


def test_set_operation_tool_forwards_tool_tag(
    connected_client: SolidCAMClient, fake_com: MagicMock
) -> None:
    connected_client.set_operation_tool("Op1", 99)
    args, _ = fake_com.SetOperationTool.call_args
    assert args[1] == 99


def test_set_operation_tool_does_not_raise_when_last_error_zero(
    connected_client: SolidCAMClient, fake_com: MagicMock
) -> None:
    fake_com.LastError = 0
    connected_client.set_operation_tool("Op1", 42)  # must not raise


def test_set_operation_tool_raises_api_error_when_last_error_nonzero(
    connected_client: SolidCAMClient, fake_com: MagicMock
) -> None:
    fake_com.LastError = 9
    fake_com.LastErrorDescription = "tool tag invalid"
    with pytest.raises(SolidCAMAPIError) as exc_info:
        connected_client.set_operation_tool("Op1", -1)
    assert exc_info.value.method == "SetOperationTool"
    assert exc_info.value.code == 9


def test_set_operation_tool_error_includes_description(
    connected_client: SolidCAMClient, fake_com: MagicMock
) -> None:
    fake_com.LastError = 9
    fake_com.LastErrorDescription = "tool tag invalid"
    with pytest.raises(SolidCAMAPIError) as exc_info:
        connected_client.set_operation_tool("Op1", -1)
    assert exc_info.value.description == "tool tag invalid"


# ---------------------------------------------------------------------------
# get_operation_tool_tag()
# ---------------------------------------------------------------------------


def test_get_operation_tool_tag_calls_com_with_operation_name(
    connected_client: SolidCAMClient, fake_com: MagicMock
) -> None:
    fake_com.GetOperationToolTag.return_value = 55
    connected_client.get_operation_tool_tag("Op1")
    fake_com.GetOperationToolTag.assert_called_once_with("Op1")


def test_get_operation_tool_tag_returns_int_tag(
    connected_client: SolidCAMClient, fake_com: MagicMock
) -> None:
    fake_com.GetOperationToolTag.return_value = 55
    result = connected_client.get_operation_tool_tag("Op1")
    assert result == 55


def test_get_operation_tool_tag_returns_int_type(
    connected_client: SolidCAMClient, fake_com: MagicMock
) -> None:
    fake_com.GetOperationToolTag.return_value = 12
    result = connected_client.get_operation_tool_tag("Op1")
    assert isinstance(result, int)


def test_get_operation_tool_tag_forwards_operation_name(
    connected_client: SolidCAMClient, fake_com: MagicMock
) -> None:
    fake_com.GetOperationToolTag.return_value = 1
    connected_client.get_operation_tool_tag("MyFinishOp")
    fake_com.GetOperationToolTag.assert_called_once_with("MyFinishOp")


def test_get_operation_tool_tag_does_not_raise_when_last_error_zero(
    connected_client: SolidCAMClient, fake_com: MagicMock
) -> None:
    fake_com.GetOperationToolTag.return_value = 3
    fake_com.LastError = 0
    result = connected_client.get_operation_tool_tag("Op1")
    assert result == 3


def test_get_operation_tool_tag_raises_api_error_when_last_error_nonzero(
    connected_client: SolidCAMClient, fake_com: MagicMock
) -> None:
    fake_com.GetOperationToolTag.return_value = 0
    fake_com.LastError = 13
    fake_com.LastErrorDescription = "operation not found"
    with pytest.raises(SolidCAMAPIError) as exc_info:
        connected_client.get_operation_tool_tag("NoSuchOp")
    assert exc_info.value.method == "GetOperationToolTag"
    assert exc_info.value.code == 13


def test_get_operation_tool_tag_error_includes_description(
    connected_client: SolidCAMClient, fake_com: MagicMock
) -> None:
    fake_com.GetOperationToolTag.return_value = 0
    fake_com.LastError = 13
    fake_com.LastErrorDescription = "operation not found"
    with pytest.raises(SolidCAMAPIError) as exc_info:
        connected_client.get_operation_tool_tag("NoSuchOp")
    assert exc_info.value.description == "operation not found"


# ---------------------------------------------------------------------------
# get_tool_sheet_name()
# ---------------------------------------------------------------------------


def test_get_tool_sheet_name_calls_com_with_index(
    connected_client: SolidCAMClient, fake_com: MagicMock
) -> None:
    fake_com.GetToolSheetTemplateName.return_value = "Sheet_Full_HTML"
    connected_client.get_tool_sheet_name(0)
    fake_com.GetToolSheetTemplateName.assert_called_once_with(0)


def test_get_tool_sheet_name_returns_string_from_com(
    connected_client: SolidCAMClient, fake_com: MagicMock
) -> None:
    fake_com.GetToolSheetTemplateName.return_value = "Sheet_Full_HTML"
    result = connected_client.get_tool_sheet_name(0)
    assert result == "Sheet_Full_HTML"


def test_get_tool_sheet_name_returns_str_type(
    connected_client: SolidCAMClient, fake_com: MagicMock
) -> None:
    fake_com.GetToolSheetTemplateName.return_value = "Sheet_Full_RTF"
    result = connected_client.get_tool_sheet_name(0)
    assert isinstance(result, str)


def test_get_tool_sheet_name_forwards_nonzero_index(
    connected_client: SolidCAMClient, fake_com: MagicMock
) -> None:
    fake_com.GetToolSheetTemplateName.return_value = "Sheet_Full_RTF"
    connected_client.get_tool_sheet_name(1)
    fake_com.GetToolSheetTemplateName.assert_called_once_with(1)


# ---------------------------------------------------------------------------
# list_tool_sheet_names()
# ---------------------------------------------------------------------------


def test_list_tool_sheet_names_returns_list(
    connected_client: SolidCAMClient, fake_com: MagicMock
) -> None:
    fake_com.ToolSheetTemplateCount = 0
    result = connected_client.list_tool_sheet_names()
    assert isinstance(result, list)


def test_list_tool_sheet_names_returns_empty_list_when_count_is_zero(
    connected_client: SolidCAMClient, fake_com: MagicMock
) -> None:
    fake_com.ToolSheetTemplateCount = 0
    assert connected_client.list_tool_sheet_names() == []


def test_list_tool_sheet_names_length_matches_tool_sheet_count(
    connected_client: SolidCAMClient, fake_com: MagicMock
) -> None:
    fake_com.ToolSheetTemplateCount = 2
    fake_com.GetToolSheetTemplateName.return_value = "Sheet_Full_HTML"
    result = connected_client.list_tool_sheet_names()
    assert len(result) == 2


def test_list_tool_sheet_names_all_items_are_strings(
    connected_client: SolidCAMClient, fake_com: MagicMock
) -> None:
    fake_com.ToolSheetTemplateCount = 3
    fake_com.GetToolSheetTemplateName.return_value = "Sheet_Full_HTML"
    result = connected_client.list_tool_sheet_names()
    assert all(isinstance(name, str) for name in result)


def test_list_tool_sheet_names_single_item(
    connected_client: SolidCAMClient, fake_com: MagicMock
) -> None:
    fake_com.ToolSheetTemplateCount = 1
    fake_com.GetToolSheetTemplateName.return_value = "Sheet_Full_HTML"
    result = connected_client.list_tool_sheet_names()
    assert len(result) == 1
    assert result[0] == "Sheet_Full_HTML"


def test_list_tool_sheet_names_calls_get_sheet_name_for_each_index(
    connected_client: SolidCAMClient, fake_com: MagicMock
) -> None:
    fake_com.ToolSheetTemplateCount = 2
    fake_com.GetToolSheetTemplateName.return_value = "Sheet_Full_HTML"
    connected_client.list_tool_sheet_names()
    assert fake_com.GetToolSheetTemplateName.call_count == 2


# ---------------------------------------------------------------------------
# generate_tool_sheet()
# ---------------------------------------------------------------------------


def test_generate_tool_sheet_calls_com_with_template_name(
    connected_client: SolidCAMClient, fake_com: MagicMock
) -> None:
    connected_client.generate_tool_sheet("Sheet_Full_HTML")
    fake_com.GenerateToolSheet.assert_called_once_with("Sheet_Full_HTML")


def test_generate_tool_sheet_forwards_template_name(
    connected_client: SolidCAMClient, fake_com: MagicMock
) -> None:
    connected_client.generate_tool_sheet("Sheet_Full_RTF")
    args, _ = fake_com.GenerateToolSheet.call_args
    assert args[0] == "Sheet_Full_RTF"


def test_generate_tool_sheet_does_not_raise_when_last_error_zero(
    connected_client: SolidCAMClient, fake_com: MagicMock
) -> None:
    fake_com.LastError = 0
    connected_client.generate_tool_sheet("Sheet_Full_HTML")  # must not raise


def test_generate_tool_sheet_raises_api_error_when_last_error_nonzero(
    connected_client: SolidCAMClient, fake_com: MagicMock
) -> None:
    fake_com.LastError = 15
    fake_com.LastErrorDescription = "template not found"
    with pytest.raises(SolidCAMAPIError) as exc_info:
        connected_client.generate_tool_sheet("Nonexistent_Template")
    assert exc_info.value.method == "GenerateToolSheet"
    assert exc_info.value.code == 15


def test_generate_tool_sheet_error_includes_description(
    connected_client: SolidCAMClient, fake_com: MagicMock
) -> None:
    fake_com.LastError = 15
    fake_com.LastErrorDescription = "template not found"
    with pytest.raises(SolidCAMAPIError) as exc_info:
        connected_client.generate_tool_sheet("Nonexistent_Template")
    assert exc_info.value.description == "template not found"


def test_generate_tool_sheet_error_method_name_is_generate_tool_sheet(
    connected_client: SolidCAMClient, fake_com: MagicMock
) -> None:
    fake_com.LastError = 1
    with pytest.raises(SolidCAMAPIError) as exc_info:
        connected_client.generate_tool_sheet("Bad_Template")
    assert "GenerateToolSheet" in exc_info.value.method
