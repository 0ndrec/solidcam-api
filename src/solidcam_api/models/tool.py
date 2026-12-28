from __future__ import annotations

from dataclasses import dataclass

from solidcam_api.enums import ToolType


@dataclass(frozen=True)
class Tool:
    """Represents a single tool entry from the SolidCAM tool library.

    Attributes:
        index: The tool's tag: the key that ``GetToolName`` / ``GetToolType``
            look the tool up by.  Tags start at 1 and can have gaps, so this is
            not a position in the tool table.  Passing it back to
            :meth:`~solidcam_api.SolidCAMClient.get_tool` returns this tool.
        name: Display name of the tool as shown in SolidCAM.
        type_code: Cutter-type code (see :class:`~solidcam_api.enums.ToolType`),
            ``-1`` when no tool owns the tag.

    """

    index: int
    name: str
    type_code: int

    @property
    def type(self) -> ToolType | int:
        """Resolved :class:`~solidcam_api.enums.ToolType` for this tool.

        Returns the matching enum member when the code is recognised, or
        the raw ``int`` value unchanged for any future/unknown tool types
        so that calling code does not unexpectedly raise an exception.
        """
        try:
            return ToolType(self.type_code)
        except ValueError:
            return self.type_code
