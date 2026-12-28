"""Guard against calling COM members that SolidCAM does not have.

The unit tests drive the client through a ``MagicMock``, which accepts any
attribute name.  That let ``ToolSheetCount``, ``GetToolSheetName`` and
``SaveToFolder`` (names from the vendor PDF that SolidCAM does not expose)
pass every test while failing against real SolidCAM.
"""

from __future__ import annotations

import re
from pathlib import Path

import solidcam_api

# Members of the IAutomation interface in SolidCAM 2025 (scautom.dll type
# library), excluding the IUnknown/IDispatch plumbing.
SOLIDCAM_2025_IAUTOMATION = frozenset({
    "Asynchronous", "CADCoordSysCount", "Calculate", "CalculateOperations",
    "CalculateSingleOperation", "ChangePostProcessorDirectory", "ChangeReferenceModel",
    "CheckSynchronization", "Close", "Close2", "CreateHome", "CreateHomeByCAD",
    "CreateJobFromTemplate", "CreateJobFromTemplate2", "CreateJobsFromProcessTemplate",
    "CreateNewPart", "CreateStockBox", "CreateStockBoxDefault", "CreateStockCylinder",
    "CreateStockCylinderDefault", "CreateTarget", "CurrentMachine", "CurrentMachineName",
    "DumpDrillToJSON", "Exit", "GcodeExternal", "GenerateGCode", "GenerateGCodeForOperation",
    "GenerateGCodeGetFilenames", "GenerateGcodeAutotest", "GeneratePCodeForOperation",
    "GenerateToolSheet", "GeomCount", "GetCADCoordSysName", "GetGeomName", "GetHomeName",
    "GetMachineController", "GetMachineModel", "GetMachineName", "GetMachineType",
    "GetMachines", "GetOperationName", "GetOperationToolTag", "GetOperationType",
    "GetPartDataAfterParallelCalculation", "GetProcessTemplateImageCount",
    "GetProcessTemplateImagePath", "GetProcessTemplateName", "GetTemplateName", "GetToolName",
    "GetToolSheetTemplateName", "GetToolTag", "GetToolType", "GetVersionInformation",
    "GppPath", "HomeCount", "IsActiveDocCamPart", "IsAlive", "IsSolidCamRunning", "LastError",
    "LastErrorDescription", "LogFile", "MachineCount", "NumberOfJobsOpenedWithExclamationSign",
    "NumberOfUnCalculatedJobs", "Open", "OpenHostFile", "OpenInteractive", "OperationCount",
    "Path", "ProcessTemplateCount", "PutMachineOffsetToAllPositions", "ReferenceModel",
    "RenderPreview", "Save", "SaveAs", "SetOperationTool", "SimulateExternal", "Start",
    "StartApplication", "StartCAD", "StartSolidCAM", "StartSolidCAM2",
    "StartSolidCamFromPlugin", "SuppressOperation", "Synchronize", "TablesPath",
    "TemplateCount", "ToolCount", "ToolSheetTemplateCount", "TotalMachiningTime", "Type", "pid",
})  # fmt: skip

SRC = Path(solidcam_api.__file__).parent


def com_members_used_by_library() -> dict[str, list[str]]:
    used: dict[str, list[str]] = {}
    for path in SRC.rglob("*.py"):
        for name in re.findall(r"self\._com\.([A-Za-z_]\w*)", path.read_text(encoding="utf-8")):
            used.setdefault(name, []).append(path.name)
    return used


def test_library_calls_some_com_members() -> None:
    # Make sure the scan itself works, so the next test can't pass vacuously.
    assert {"ToolCount", "GetToolName", "Save"} <= com_members_used_by_library().keys()


def test_library_only_calls_com_members_solidcam_has() -> None:
    unknown = {
        name: files
        for name, files in com_members_used_by_library().items()
        if name not in SOLIDCAM_2025_IAUTOMATION
    }
    assert unknown == {}
