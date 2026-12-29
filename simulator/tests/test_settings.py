import json
import tempfile
import unittest
from dataclasses import replace
from pathlib import Path

from sump.settings import Settings, SettingsError, load, save


class SettingsTest(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.path = Path(folder.name) / "settings.json"

    def test_missing_file_gives_defaults(self):
        s = load(self.path)
        self.assertEqual((s.resistor_ohm, s.slope, s.zero_cm, s.probe_offset_cm), (100, 1, 0, 0))
        self.assertEqual((s.burst_size, s.interval_s), (5, 5))

    def test_saved_settings_load_back(self):
        s = Settings(resistor_ohm=99.4, slope=1.01, zero_cm=-2, probe_offset_cm=3)
        save(s, self.path)
        self.assertEqual(load(self.path), s)

    def test_invalid_values_are_rejected(self):
        bad = [
            dict(resistor_ohm=0), dict(resistor_ohm=103), dict(resistor_ohm=float("nan")),
            dict(resistor_ohm="100"), dict(slope=0.5), dict(zero_cm=float("inf")),
            dict(probe_offset_cm=-1), dict(burst_size=2), dict(burst_size=5.5),
            dict(burst_size=True), dict(interval_s=0), dict(interval_s=900),
            dict(low_ma=4.5), dict(high_ma=19), dict(calibrated_resistor_ohm="x"),
        ]
        for change in bad:
            with self.subTest(change), self.assertRaises(SettingsError):
                Settings(**change)

    def test_rejected_change_leaves_the_last_good_file_untouched(self):
        save(Settings(resistor_ohm=99), self.path)
        before = self.path.read_bytes()
        with self.assertRaises(SettingsError):
            save(replace(load(self.path), interval_s=0), self.path)
        self.assertEqual(self.path.read_bytes(), before)

    def test_unreadable_files_are_rejected(self):
        for text in ("{oops", "[]", json.dumps({"resistr_ohm": 100}), json.dumps({"slope": 7})):
            with self.subTest(text):
                self.path.write_text(text)
                with self.assertRaises(SettingsError):
                    load(self.path)

    def test_changing_the_resistor_after_calibration_needs_recalibration(self):
        s = Settings(calibrated_resistor_ohm=100)
        self.assertFalse(s.needs_recalibration)
        self.assertTrue(replace(s, resistor_ohm=99).needs_recalibration)
        self.assertFalse(Settings(resistor_ohm=99).needs_recalibration)
