# Sensing and calibration simulation: design

**Date:** 29 December 2026
**Status:** approved 29 December 2026
**Context:** [background.md](../../../background.md), [ARCHITECTURE.md](../../../ARCHITECTURE.md)

Items marked *(my call)* were not discussed and are open to correction.

## Why

The finished monitor must give a depth that can be trusted for flood warnings. This first build tests the sensing and calibration logic on a computer, before any hardware is connected.

## Goals

- Turn simulated raw readings into a depth or a named fault.
- Find and correct a known probe error using the calibration steps.
- Save test cases that the later C++ version must match.

## Not in this build

ESP32 code, the real sensor, USB, a water test, rate of rise, alarms, logging, Wi-Fi and notifications.

**It fails if** a faulty reading ever appears as a depth, especially as a dry sump.

## Approaches considered

| Approach | Trade-off |
|---|---|
| Shared C++ on computer and ESP32 | No rewriting, but more structure up front |
| ESP32 only | Tests real USB early, but needs the board and flashing for every change |
| **Python on the computer (chosen)** | Quickest to try, but four small blocks are rewritten in C++ later |

The shared test cases reduce the risk of the Python and C++ versions disagreeing.

## How a reading works

1. **Burst:** take 5 raw readings. *(my call)*
2. **Median:** keep the middle valid value. With an even number of valid readings, use the lower middle one, so the result is always a real reading.
3. **Health check:** the first matching rule wins.

   | Fault | Rule |
   |---|---|
   | ADC missing | Fewer than 3 of the 5 readings succeeded |
   | Saturated | Median raw count is 32767 or more |
   | Current too low | Below 3.6 mA |
   | Current too high | Above 20.4 mA |

   The current limits are placeholders *(my call)* until the real probe's datasheet is checked.
4. **Convert**, only if healthy:

   ```text
   volts     = raw * 2.048 / 32768
   mA        = volts * 1000 / resistor_ohm
   column_cm = (mA - 4) * 100 / 16
   depth_cm  = slope * column_cm + zero_cm + probe_offset_cm
   ```

A small negative depth is shown as it is, not changed to zero. Faults have no depth.

## Fake probe

You set the water height above the probe. It can also simulate:

- a slope or zero error
- a true resistor value different from the one in settings
- random noise and single-reading glitches
- each fault in the table above

Random noise can be made repeatable for tests.

## Calibration

1. Set a known water height, then run `cal add <cm>`. This averages the medians of 6 bursts. In simulation there is no waiting.
2. Repeat at other heights. The suggested set is 0, 10, 20, 40 and 50 cm.
3. `cal fit` finds the best straight line, shows the worst error, and asks before saving.

Heights are measured from the probe, not the pit bottom. The probe offset is set separately.

Rules *(my call)*:

- At least 2 different heights are required.
- Points with a fault are refused.
- A slope outside 0.9 to 1.1 is refused as a likely mistake.
- A worst error above 1 cm gives a warning before saving.
- The resistor setting used is stored with the calibration. If that setting later changes, readings show a "recalibrate" warning.

## Settings

A JSON file holds the resistor value, slope, zero, probe offset, burst size, sample interval and current limits. Defaults are 100 ohms, slope 1, zero 0, offset 0 and 5 seconds.

Invalid settings are rejected with a clear message, and the last good file is left untouched.

## Commands

```text
> sim depth 20
> sim error zero 2
> read
raw 12032  0.752 V  7.52 mA  22.0 cm  OK
> sim fault disconnected
> read
raw 0      0.000 V  0.00 mA  --       FAULT: current too low
```

| Command | Does |
|---|---|
| `read` | Takes one reading |
| `run` | Takes a reading every 5 seconds until stopped |
| `sim ...` | Changes the fake probe: depth, error, resistor, noise, glitch, fault, reset |
| `cal add`, `cal list`, `cal clear`, `cal fit` | Runs calibration |
| `set`, `show` | Changes or shows settings |
| `export-cases` | Writes the shared test cases |

`run` follows a fixed schedule, so slow readings do not make it drift.

## Shared test cases

A CSV file holds raw readings and settings in, and expected values or fault out. The later C++ version must match depth within 0.05 cm and faults exactly.

Because Python generates the file, Python itself is first tested against the hand-calculated table in `background.md`.

## Code layout

Python standard library only, with no packages to install *(my call)*. Each block in `ARCHITECTURE.md` gets its own small file, so the blocks to be rewritten in C++ stay separate from the fake probe and commands.

```text
simulator/sump/     median, health, depth, timer (rewritten in C++ later),
                    reading, fake_probe, calibration, settings, export_cases, cli
simulator/tests/    one test file per block
shared/             test_cases.csv, written by Python and matched by C++
firmware/           C++ for the ESP32, added later
```

`simulator/settings.json` is created on first save and kept out of git. Start with `python -m sump.cli` from `simulator/`.

## Done when

- Raw 6400, 11520, 19200 and 32000 give 0, 20, 50 and 100 cm with default settings.
- One glitch in a burst does not change a steady reading.
- Every fault is named correctly and shows no depth.
- With the fake probe reading 2 cm high, calibration finds a zero of about -2 cm, and readings are then within 0.1 cm.
- With a 101 ohm fake resistor and 100 ohms in settings, calibrated readings are within 0.1 cm from 0 to 50 cm.
- Changing the probe offset shifts the depth without changing the calibration.
- Invalid settings are rejected and the last good settings survive.

## Left to the builder

Command wording details and the exact CSV columns.
