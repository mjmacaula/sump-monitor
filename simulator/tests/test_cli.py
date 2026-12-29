import tempfile
import unittest
from pathlib import Path

from sump.cli import App
from sump.settings import load


class CliTest(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.path = Path(folder.name) / "settings.json"
        self.answer = "y"
        self.now = 0.0
        self.sleeps = []
        self.lines = []
        self.app = App(self.path, cases_path=Path(folder.name) / "cases.csv",
                       out=self.lines.append, ask=lambda _: self.answer,
                       clock=lambda: self.now, sleep=self.sleep)

    def sleep(self, seconds):
        self.sleeps.append(seconds)
        self.now += seconds
        if len(self.sleeps) == 3:
            raise KeyboardInterrupt

    def run_commands(self, *commands):
        self.lines.clear()
        for command in commands:
            self.app.run_command(command)
        return "\n".join(self.lines)

    def calibrate(self):
        for height in (0, 10, 20, 40, 50):
            self.run_commands(f"sim depth {height}", f"cal add {height}")
        return self.run_commands("cal fit")

    def test_reading_from_the_design(self):
        self.run_commands("sim depth 20", "sim error zero 2")
        self.assertEqual(self.run_commands("read").split(),
                         "raw 12032 0.752 V 7.52 mA 22.0 cm OK".split())

    def test_fault_shows_no_depth(self):
        text = self.run_commands("sim fault disconnected", "read")
        self.assertIn("FAULT: current too low", text)
        self.assertNotIn("cm", text)

    def test_missing_adc_can_be_shown(self):
        self.assertIn("FAULT: ADC missing", self.run_commands("sim fault adc", "read"))

    def test_fault_can_be_cleared(self):
        self.assertIn("OK", self.run_commands("sim fault adc", "sim fault none", "read"))

    def test_other_sim_commands_change_the_probe(self):
        self.run_commands("sim depth 20", "sim error slope 1.05", "sim resistor 101", "sim noise 3")
        p = self.app.probe
        self.assertEqual((p.depth_cm, p.slope, p.resistor_ohm, p.noise_counts), (20, 1.05, 101, 3))
        self.run_commands("sim reset")
        self.assertEqual((self.app.probe.depth_cm, self.app.probe.slope), (0, 1))

    def test_calibration_corrects_the_reading_and_is_saved(self):
        self.run_commands("sim error zero 2")
        self.calibrate()
        self.assertAlmostEqual(load(self.path).zero_cm, -2, places=2)
        self.assertIn("20.0 cm", self.run_commands("sim depth 20", "read"))

    def test_declining_a_fit_changes_nothing(self):
        self.answer = "n"
        self.run_commands("sim error zero 2")
        self.calibrate()
        self.assertFalse(self.path.exists())
        self.assertEqual(self.app.settings.zero_cm, 0)

    def test_poor_fit_gives_a_warning(self):
        text = self.run_commands("sim depth 0", "cal add 0", "sim depth 23", "cal add 20",
                                 "sim depth 40", "cal add 40", "cal fit")
        self.assertIn("WARNING", text)

    def test_calibration_points_can_be_listed_and_cleared(self):
        self.assertIn("20", self.run_commands("sim depth 20", "cal add 20", "cal list"))
        self.assertIn("No points", self.run_commands("cal clear", "cal list"))

    def test_changing_the_resistor_after_calibration_warns_on_readings(self):
        self.calibrate()
        self.assertNotIn("recalibrate", self.run_commands("read"))
        self.assertIn("recalibrate", self.run_commands("set resistor_ohm 99", "read"))

    def test_set_saves_and_show_displays(self):
        self.assertIn("4.0", self.run_commands("set probe_offset_cm 4", "show"))
        self.assertEqual(load(self.path).probe_offset_cm, 4)

    def test_burst_size_can_be_set(self):
        self.run_commands("set burst_size 7")
        self.assertEqual(load(self.path).burst_size, 7)

    def test_bad_commands_explain_themselves_and_change_nothing(self):
        before = self.app.settings
        for command in ("nonsense", "sim", "sim depth", "sim depth deep", "sim depth nan",
                        "sim depth -5", "sim fault gremlins", "sim resistor 0", "sim noise -1",
                        "cal add", "cal add 500", "cal fit", "set interval_s 0", "set slope 1.05",
                        "set burst_size 5.5", "set nothing 1", "read now"):
            with self.subTest(command):
                self.assertIn("Error", self.run_commands(command))
        self.assertEqual(self.app.settings, before)
        self.assertFalse(self.path.exists())

    def test_run_reads_every_5_seconds_until_stopped(self):
        text = self.run_commands("run")
        self.assertEqual(self.sleeps, [5, 5, 5])
        self.assertEqual(text.count("raw"), 3)

    def test_export_cases_writes_the_file(self):
        self.run_commands("export-cases")
        self.assertTrue(self.app.cases_path.exists())

    def test_quit_ends_the_session(self):
        self.assertFalse(self.app.run_command("quit"))
        self.assertTrue(self.app.run_command("read"))
