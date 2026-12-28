"""Tool section mixin — part tool library queries and tool-sheet generation."""

from __future__ import annotations

from solidcam_api.models import Tool
from solidcam_api.sections._base import _SectionBase

#: ``GetToolType`` is declared as an unsigned 16-bit value, so SolidCAM's
#: "no tool" code (-1) arrives as 0xFFFF.
_COM_NO_TOOL_TYPE = 0xFFFF


class ToolSection(_SectionBase):
    """Mixin exposing the *Tool* section of the SolidCAM Automation COM API.

    Covers querying the tool library attached to the currently open CAM part,
    retrieving individual tool names, type codes, and tags, assigning tools
    to operations, and generating tool sheets.

    This class is intended to be mixed into :class:`~solidcam_api.SolidCAMClient`
    alongside the other section mixins.  It must not be instantiated directly.
    ``self._com`` is expected to be the live ``win32com`` dispatch object set by
    the concrete client class.
    """

    # ------------------------------------------------------------------
    # Read-only count properties
    # ------------------------------------------------------------------

    @property
    def tool_count(self) -> int:
        """Total number of tools defined in the currently open CAM part.

        Returns:
            Non-negative integer count of tool entries present in the part's
            tool library.

        """
        return int(self._com.ToolCount)

    @property
    def tool_sheet_count(self) -> int:
        """Total number of tool-sheet templates available.

        Returns:
            Non-negative integer count of tool-sheet template entries (e.g.
            ``Sheet_Full_HTML``, ``Sheet_Full_RTF``) known to SolidCAM.

        """
        # The vendor PDF calls this ``ToolSheetCount``; SolidCAM exposes
        # ``ToolSheetTemplateCount``.
        return int(self._com.ToolSheetTemplateCount)

    # ------------------------------------------------------------------
    # Tool query methods
    # ------------------------------------------------------------------

    def get_tool_name(self, index: int) -> str:
        """Return the display name of the tool that owns tag *index*.

        Despite the COM parameter name, *index* is a tool **tag**, not a
        position.  Each tool owns a short run of consecutive tags (the tool
        itself plus its sub-items), and any of them resolves to that tool.  A
        tag from :meth:`get_operation_tool_tag` works here too.  Tags start at
        1 and leave gaps where tools were deleted, so ``range(tool_count)``
        does not visit every tool.  Use :meth:`list_tools`, or
        :meth:`get_tool_tag` for one tool, to get valid tags.

        Args:
            index: Tool tag.  ``0``, negative values and unused tags are not
                errors; they return an empty string.

        Returns:
            Display name of the tool as shown in SolidCAM, or ``""`` when no
            tool owns the tag.

        """
        return str(self._com.GetToolName(index))

    def get_tool_type(self, index: int) -> int:
        """Return the cutter-type code of the tool that owns tag *index*.

        The code is the kind of cutter, not the machining technology.  Known
        codes are listed in :class:`~solidcam_api.enums.ToolType` (for
        example ``0`` = drill, ``2`` = end mill).

        Args:
            index: Tool tag, as for :meth:`get_tool_name`.

        Returns:
            Cutter-type code.  ``-1`` (:attr:`~solidcam_api.enums.ToolType.NONE`)
            when no tool owns the tag; the COM API reports this as ``65535``,
            and it is converted here.

        """
        code = int(self._com.GetToolType(index))
        return -1 if code == _COM_NO_TOOL_TYPE else code

    def get_tool_tag(
        self,
        number: int,
        position: str = "",
        station: int = 0,
        turret: str = "",
    ) -> int:
        """Return the tag of the tool at position *number* in SolidCAM's tool list.

        The vendor reference calls *number* the tool number, but SolidCAM
        treats it as a 0-based position in its tool list: ``get_tool_tag(0)``
        is the first tool and ``get_tool_tag(tool_count - 1)`` the last,
        whatever numbers those tools have.  To find the tag for a given tool
        number, look the tool up in :meth:`list_tools`.

        The tag can be passed to :meth:`set_operation_tool`,
        :meth:`get_tool` and :meth:`get_tool_name`.

        Args:
            number: 0-based position in the tool list, from ``0`` to
                :attr:`tool_count` - 1.
            position: Tool sub-position.  SolidCAM declares it as a string.
            station: Position in the turret.
            turret: Turret tag.  SolidCAM declares it as a string.

        Note:
            *position*, *station* and *turret* made no difference on a
            single-spindle milling machine in SolidCAM 2025.  They have not
            been tested on multi-turret machines.

        Returns:
            The tool's tag, which is the first tag of the run it owns.

        Raises:
            SolidCAMAPIError: When no tool is at *number* (SolidCAM returns
                tag ``0`` without setting ``LastError``), or when the COM API
                reports a non-zero ``LastError``.

        """
        from solidcam_api.exceptions import SolidCAMAPIError

        tag = int(self._com.GetToolTag(number, str(position), station, str(turret)))
        self._raise_on_error("GetToolTag")
        if tag == 0:
            raise SolidCAMAPIError(
                "GetToolTag", 0, f"no tool at position {number} of the tool list"
            )
        return tag

    def get_tool(self, index: int) -> Tool:
        """Return a :class:`~solidcam_api.models.Tool` for the tool owning tag *index*.

        Args:
            index: Tool tag, as for :meth:`get_tool_name`.  The ``index`` of
                a tool returned by :meth:`list_tools` is a valid tag.

        Returns:
            :class:`~solidcam_api.models.Tool` with ``index`` set to the tag
            that was passed in.  When no tool owns the tag, ``name`` is
            ``""`` and ``type_code`` is ``-1``.

        """
        return Tool(
            index=index,
            name=self.get_tool_name(index),
            type_code=self.get_tool_type(index),
        )

    def list_tools(self) -> list[Tool]:
        """Return all tools defined in the currently open CAM part.

        Gets each tool's tag with :meth:`get_tool_tag` for positions ``0`` to
        :attr:`tool_count` - 1, then reads its name and type.  Clamping
        fixtures are not included.  Each COM call goes through to SolidCAM,
        so this costs three calls per tool.

        Returns:
            Tools in SolidCAM's tool-list order.  This is not sorted by tool
            number or by tag.  Each tool's ``index`` is its tag.

        Raises:
            SolidCAMAPIError: When SolidCAM returns no tag for a position
                below :attr:`tool_count`.

        """
        return [self.get_tool(self.get_tool_tag(i)) for i in range(self.tool_count)]

    # ------------------------------------------------------------------
    # Tool-operation assignment
    # ------------------------------------------------------------------

    def set_operation_tool(self, operation_name: str, tool_tag: int) -> None:
        """Assign a tool to a named operation.

        Associates the tool identified by *tool_tag* (obtained from
        :meth:`get_tool_tag`) with the operation identified by
        *operation_name*.  After this call the operation will use the
        specified tool when calculating toolpaths and generating G-code.

        Args:
            operation_name: Name of the operation as it appears in the
                SolidCAM operation tree.
            tool_tag: Unique tool identifier returned by :meth:`get_tool_tag`.

        Raises:
            SolidCAMAPIError: When the COM API reports a non-zero
                ``LastError`` after the call.

        """
        self._com.SetOperationTool(operation_name, tool_tag)
        self._raise_on_error("SetOperationTool")

    def get_operation_tool_tag(self, operation_name: str) -> int:
        """Return the tag of the tool currently assigned to an operation.

        Args:
            operation_name: Name of the operation as it appears in the
                SolidCAM operation tree.

        Returns:
            Integer tool tag identifying the tool currently used by the
            named operation.  This tag can be passed back to
            :meth:`set_operation_tool` or compared against values from
            :meth:`get_tool_tag`.

        Raises:
            SolidCAMAPIError: When the COM API reports a non-zero
                ``LastError`` after the call.

        """
        tag = int(self._com.GetOperationToolTag(operation_name))
        self._raise_on_error("GetOperationToolTag")
        return tag

    # ------------------------------------------------------------------
    # Tool-sheet generation
    # ------------------------------------------------------------------

    def get_tool_sheet_name(self, index: int) -> str:
        """Return the name of the tool-sheet template at *index*.

        Common template names include ``Sheet_Full_HTML`` and
        ``Sheet_Full_RTF``.

        Args:
            index: Zero-based index of the tool-sheet template.  Must be in
                the range ``[0, tool_sheet_count - 1]``.

        Returns:
            Template name string as known to SolidCAM.

        """
        # The vendor PDF calls this ``GetToolSheetName``; SolidCAM exposes
        # ``GetToolSheetTemplateName``.
        return str(self._com.GetToolSheetTemplateName(index))

    def list_tool_sheet_names(self) -> list[str]:
        """Return the names of all available tool-sheet templates.

        Convenience wrapper that iterates over every index from ``0`` to
        :attr:`tool_sheet_count` - 1 and collects the template names.

        Returns:
            Ordered list of template name strings.

        """
        return [self.get_tool_sheet_name(i) for i in range(self.tool_sheet_count)]

    def generate_tool_sheet(self, template_name: str) -> None:
        """Generate a tool sheet using the specified template.

        Produces a tool-sheet document for the currently open CAM part using
        the named template (e.g. ``"Sheet_Full_HTML"`` or
        ``"Sheet_Full_RTF"``).  Use :meth:`list_tool_sheet_names` to discover
        available template names.

        Args:
            template_name: Name of the tool-sheet template to use when
                generating the document.

        Raises:
            SolidCAMAPIError: When the COM API reports a non-zero
                ``LastError`` after the call.

        """
        self._com.GenerateToolSheet(template_name)
        self._raise_on_error("GenerateToolSheet")
