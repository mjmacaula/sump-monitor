import csv
import tempfile
import unittest
from pathlib import Path

from sump.export_cases import DEFAULT_PATH, export


class ExportCasesTest(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.path = Path(folder.name) / "cases.csv"
        export(self.path)
        with self.path.open(newline="") as f:
            self.rows = {row["name"]: row for row in csv.DictReader(f)}

    def test_known_answers(self):
        self.assertEqual(float(self.rows["column_20"]["depth_cm"]), 20)
        self.assertEqual(self.rows["column_20"]["fault"], "")
        self.assertEqual(self.rows["disconnected"]["fault"], "current too low")

    def test_faults_have_a_blank_depth(self):
        faults = [r for r in self.rows.values() if r["fault"]]
        self.assertEqual({r["fault"] for r in faults},
                         {"ADC missing", "saturated", "current too low", "current too high"})
        self.assertEqual({r["depth_cm"] for r in faults}, {""})

    def test_shared_file_is_up_to_date(self):
        self.assertEqual(DEFAULT_PATH.read_text(), self.path.read_text())
