# Sump monitor architecture

**Status:** stage 1 (simulated sensing and calibration) is built in `simulator/`. Stage 2 is not started.

**Decision, 29 December 2026:** the ESP32 will run MicroPython instead of C++, so most of the Python code can be reused. The C++ parts below are out of date and will be revised in the next design. The next step is to run the simulator on the board, a Freenove ESP32-S3-WROOM Board Lite.

## The main idea

The finished monitor has to run on the ESP32 by itself, with the computer turned off. The computer is for trying out ideas, testing and calibrating.

- **Python** runs on the computer.
- **C++** runs on the ESP32.

## Stage 1: simulation (everything on the computer)

No hardware needed.

```text
 fake probe  -->  median filter  -->  health check  -->  convert to depth  -->  display
 (raw counts)                             |                     ^
                                          v                     |
                                   fault, no depth      calibration numbers
```

## Stage 2: real sensor

```text
 ESP32 (C++)                                               Computer (Python)

 TL-136 probe --> ADS1115 --> median --> health --> depth --- USB ---> display
                                                      ^                   |
                                                      |                   v
                                              saved calibration <-- USB -- calibration tool
```

Once calibrated, the ESP32 no longer needs the computer.

## Blocks of code

| Block | What it does | Stage 1 | Stage 2 | Rewritten in C++? |
|---|---|---|---|---|
| Fake probe | Produces raw counts for a chosen depth, with optional noise, error or faults | Computer | Computer, for tests | No |
| Sensor reader | Reads raw counts from the ADS1115 | Not needed | ESP32 | New, C++ only |
| Median filter | Takes the middle value of a short burst of readings | Computer | ESP32 | **Yes** |
| Health check | Names faults: ADC missing, current too low, current too high, saturated | Computer | ESP32 | **Yes** |
| Depth conversion | Raw counts to volts, mA and cm | Computer | ESP32 | **Yes** |
| Calibration tool | Collects known depths, fits the correction, shows the error | Computer | Computer | No |
| Settings | Holds the calibration numbers and probe offset | Computer, in a file | ESP32, in flash | New, C++ version |
| Sample timer | Takes a reading every 5 seconds | Computer | ESP32 | **Yes**, small |
| USB link | Sends readings out and receives calibration numbers | Not needed | Both | New on both sides |

## What gets written twice

The median filter, health check, depth conversion and sample timer start in Python and are rewritten in C++. They are small, but the C++ copy could behave differently from the Python one.

To catch that, the Python version will produce a file of **shared test cases**: raw counts in, expected depth or fault out. The C++ version must give the same answers. For example, with a perfect probe, zero offset, a 100 ohm resistor and the ±2.048 V setting:

| Raw count | Expected result |
|---:|---|
| 6400 | 0 cm |
| 11520 | 20 cm |
| 19200 | 50 cm |
| 0 | Fault: current too low |

## Two separate corrections

- **Calibration** corrects the probe's own error (slope and zero).
- **Probe offset** is the probe's height above the pit bottom.

Keeping them apart means moving the probe does not require recalibrating it.

In stage 1, calibration is tested by giving the fake probe a known error and checking that the tool finds it. Real water is only needed in stage 2.

## Later, not designed yet

| Block | Expected to run on |
|---|---|
| Rate of rise and alarms | ESP32 |
| Logging | ESP32 |
| Wi-Fi and dashboard server | ESP32, viewed in a phone or computer browser |
| Push notifications and heartbeat | ESP32, through outside services |

Pump control is out of scope.
