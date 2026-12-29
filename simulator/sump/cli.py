"""The commands you type. Start with: python -m sump.cli"""

import math
import sys
import time
from dataclasses import asdict, replace
from pathlib import Path

from sump import calibration, export_cases
from sump.fake_probe import FAULTS, FakeProbe
from sump.reading import take_reading
from sump.settings import SettingsError, load, save
from sump.timer import SampleTimer

SETTINGS_PATH = Path(__file__).resolve().parents[1] / "settings.json"
SETTABLE = ("resistor_ohm", "probe_offset_cm", "burst_size", "interval_s", "low_ma", "high_ma")

HELP = f"""\
read                      take one reading
run                       read on a schedule until Ctrl+C
sim depth <cm>            water height above the fake probe
sim error zero <cm>       make the fake probe read high or low
sim error slope <number>  make the error grow with depth (1 = none)
sim resistor <ohm>        true value of the fake resistor
sim noise <counts>        random noise on every reading
sim glitch                make the next single reading wrong
sim fault <name>          {', '.join(FAULTS)} or none
sim reset                 back to a perfect probe in 0 cm of water
cal add <cm>              record a known water height above the probe
cal list | cal clear      show or remove the recorded points
cal fit                   work out the correction and offer to save it
set <name> <value>        {', '.join(SETTABLE)}
show                      show all settings
export-cases              write the shared test cases for the C++ version
quit"""


class CommandError(ValueError):
    pass


def number(text, lowest=-math.inf, highest=math.inf):
    try:
        value = float(text)
    except ValueError:
        raise CommandError(f"'{text}' is not a number") from None
    if not math.isfinite(value):
        raise CommandError(f"'{text}' is not a usable number")
    if not lowest <= value <= highest:
        raise CommandError(f"{text} is out of range")
    return value


def describe(reading):
    if reading.raw is None:
        values = "raw --"
    else:
        values = f"raw {reading.raw:<6} {reading.volts:.3f} V  {reading.ma:.2f} mA"
    if reading.fault:
        return f"{values}  --  FAULT: {reading.fault.value}"
    return f"{values}  {round(reading.depth_cm, 1) + 0.0:.1f} cm  OK"


class App:
    def __init__(self, settings_path=SETTINGS_PATH, cases_path=export_cases.DEFAULT_PATH,
                 out=print, ask=input, clock=time.monotonic, sleep=time.sleep):
        self.settings_path = settings_path
        self.cases_path = cases_path
        self.out = out
        self.ask = ask
        self.clock = clock
        self.sleep = sleep
        self.settings = load(settings_path)
        self.probe = FakeProbe()
        self.points = []

    def run_command(self, line):
        """Run one command. Returns False when it is time to quit."""
        try:
            match line.split():
                case []:
                    pass
                case ["quit" | "exit"]:
                    return False
                case ["help"]:
                    self.out(HELP)
                case ["read"]:
                    self.read()
                case ["run"]:
                    self.run()
                case ["sim", *words]:
                    self.sim(words)
                case ["cal", *words]:
                    self.cal(words)
                case ["set", name, value]:
                    self.set(name, value)
                case ["show"]:
                    for name, value in asdict(self.settings).items():
                        self.out(f"{name:<24} {value}")
                case ["export-cases"]:
                    export_cases.export(self.cases_path)
                    self.out(f"Wrote {self.cases_path}")
                case _:
                    raise CommandError("command not recognised, type 'help' for the list")
        except (ValueError, OSError) as error:
            self.out(f"Error: {error}")
        return True

    def read(self):
        text = describe(take_reading(self.probe, self.settings))
        if self.settings.needs_recalibration:
            text += "  WARNING: resistor setting changed, recalibrate"
        self.out(text)

    def run(self):
        self.out("Press Ctrl+C to stop")
        timer = SampleTimer(self.settings.interval_s, self.clock())
        try:
            while True:
                self.read()
                timer.sampled(self.clock())
                self.sleep(timer.wait(self.clock()))
        except KeyboardInterrupt:
            self.out("Stopped")

    def sim(self, words):
        match words:
            case ["depth", cm]:
                self.probe.depth_cm = number(cm, 0, 200)
            case ["error", "zero", cm]:
                self.probe.zero_cm = number(cm)
            case ["error", "slope", value]:
                self.probe.slope = number(value)
            case ["resistor", ohm]:
                self.probe.resistor_ohm = number(ohm, 1)
            case ["noise", counts]:
                self.probe.noise_counts = number(counts, 0)
            case ["glitch"]:
                self.probe.glitch()
            case ["fault", "none"]:
                self.probe.fault = None
            case ["fault", name] if name in FAULTS:
                self.probe.fault = name
            case ["reset"]:
                self.probe = FakeProbe()
            case _:
                raise CommandError("sim command not recognised, type 'help' for the list")

    def cal(self, words):
        match words:
            case ["add", cm]:
                point = calibration.measure(self.probe, self.settings, number(cm, 0, 100))
                self.points.append(point)
                self.out(f"Added {point.height_cm:g} cm at raw {point.raw:.1f}")
            case ["list"]:
                if not self.points:
                    self.out("No points")
                for point in self.points:
                    self.out(f"{point.height_cm:g} cm  raw {point.raw:.1f}")
            case ["clear"]:
                self.points.clear()
            case ["fit"]:
                self.fit()
            case _:
                raise CommandError("cal command not recognised, type 'help' for the list")

    def fit(self):
        result = calibration.fit(self.points, self.settings)
        self.out(f"{len(self.points)} points: slope {result.slope:.4f}, "
                 f"zero {result.zero_cm:+.2f} cm, worst error {result.worst_error_cm:.2f} cm")
        if result.worst_error_cm > calibration.WARN_ERROR_CM:
            self.out("WARNING: the worst error is over 1 cm, so check the heights")
        if self.ask("Save? (y/n) ").strip().lower() in ("y", "yes"):
            self.store(calibration.apply(result, self.settings))
            self.out("Saved")
        else:
            self.out("Not saved")

    def set(self, name, text):
        if name not in SETTABLE:
            raise CommandError(f"can only set: {', '.join(SETTABLE)}")
        value = number(text)
        if name == "burst_size" and value.is_integer():
            value = int(value)
        self.store(replace(self.settings, **{name: value}))

    def store(self, settings):
        save(settings, self.settings_path)
        self.settings = settings


def main():
    try:
        app = App()
    except (SettingsError, OSError) as error:
        print(f"Cannot start: {error}\nFix the file, or delete it to go back to the defaults.")
        return 1
    print("Sump simulator (fake sensor). Type 'help' for commands.")
    try:
        while app.run_command(input("> ")):
            pass
    except (EOFError, KeyboardInterrupt):
        print()
    return 0


if __name__ == "__main__":
    sys.exit(main())
