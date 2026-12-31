"""Exercise the packaged reader against reordered tsc-builder headers."""

import sys
import tempfile
import unittest
from pathlib import Path

from openpyxl import Workbook


ARCHIVE = Path(__file__).resolve().parents[1] / "skills/sw-arch-builder.skill"
sys.path.insert(0, f"{ARCHIVE}/sw-arch-builder/scripts")
from tsc_reader import read_tsc
sys.path.pop(0)


class TscReaderTests(unittest.TestCase):
    def setUp(self):
        self.wb = Workbook()
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.path = Path(directory.name) / "tsc.xlsx"

    def read(self):
        self.wb.save(self.path)
        return read_tsc(self.path)

    def test_architecture_tables(self):
        sheet = self.wb.create_sheet("03_System_Architecture")
        sheet.append(["Name", "HW Component ID", "Notes", "Part / Vendor"])
        sheet.append(["Controller", "HW01", "Board", "Vendor"])
        sheet.append([])
        sheet.append(["Name", "SW Partition ID", "Allocated Nodes", "RTOS / OS",
                      "Hosted On (HW Comp ID)", "Notes", "ASIL (developed-to)"])
        sheet.append(["Monitor", "SP01", "N11, N12", "OS", "HW01", "Watchdog", "B(D)"])
        data = self.read()
        self.assertEqual(data["hw_components"], [
            {"id": "HW01", "name": "Controller", "part": "Vendor", "notes": "Board"}
        ])
        self.assertEqual(data["sw_partitions"], [
            {"id": "SP01", "name": "Monitor", "type": "Partition",
             "allocated_nodes": ["N11", "N12"], "asil": "B(D)", "notes": "Watchdog"}
        ])

    def test_software_tsr_inherits_only_from_its_own_pair(self):
        sheet = self.wb.create_sheet("05_TSR_Catalog")
        sheet.append(["Type", "FSR_ID", "Technical Safety Requirement", "TSR_ID",
                      "Mechanism", "Allocated ASIL"])
        sheet.append(["HW-TSR", "FSR-01", "Detect", "TSR-01-01", "SM10", "D"])
        sheet.append(["SW-TSR", None, "React", "TSR-01-02", None, None])
        sheet.append(["HW-TSR", "FSR-02", "Check", "TSR-02-01", "SM11", "B"])
        sheet.append(["SW-TSR", "FSR-03", "Report", "TSR-03-02", "SM12", "C"])
        sheet.append(["SW-TSR", None, "Unpaired", "TSR-04-02", None, None])
        self.assertEqual(self.read()["sw_tsrs"], [
            {"tsr_id": "TSR-01-02", "type": "SW-TSR", "fsr_ref": "FSR-01",
             "text": "React", "asil": "D", "mechanism_ref": "SM10"},
            {"tsr_id": "TSR-03-02", "type": "SW-TSR", "fsr_ref": "FSR-03",
             "text": "Report", "asil": "C", "mechanism_ref": "SM12"},
            {"tsr_id": "TSR-04-02", "type": "SW-TSR", "fsr_ref": "",
             "text": "Unpaired", "asil": "QM", "mechanism_ref": ""},
        ])

    def test_mechanism_fields_and_alternatives(self):
        sheet = self.wb.create_sheet("04_Safety_Mechanism_Catalog")
        sheet.append(["Mechanism Name", "Mechanism ID", "FSR_ID", "Allocated ASIL",
                      "Branch", "Default DC%", "Detection Time (target)", "Selection"])
        sheet.append(["Range", "SM10", "FSR-01", "D", "Input", "60-80%", "1 sample", "[primary]"])
        sheet.append(["Check", "SM11", None, None, None, "90%", "2 samples", "[alternative]"])
        self.assertEqual(self.read()["mechanisms"], [
            {"id": "SM10", "name": "Range", "branch": "Input", "dc": "60-80%",
             "detection_time": "1 sample", "implementation": "", "notes": ""}
        ])
