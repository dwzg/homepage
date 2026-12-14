---
title: The sample rate change an Asus USB DAC's firmware loses
summary: An Asus Xonar Essence STU played noise over USB when it was switched on with no music playing. Its controller misses a sample rate change that comes while it is still setting up the last one. 204 bytes of new code fix that, and a new firmware in Rust does it faster.
date: 2026-12-14
project: xonar-stu
---

I use an Asus Xonar Essence STU, a USB DAC and headphone amplifier from 2013. If music was already playing when I switched it on, all was well. If nothing was playing, it sometimes went into a state in which all music came out as noise. It did this on Linux and on Windows, but not over S/PDIF. V1.02, the newest firmware from Asus, has the fault.

## How the STU sets its sample rate

Music does not pass through the STU's controller, a small Cortex-M0 from Nuvoton. The controller sets up the chips that do handle it: a USB chip, a clock generator, a switch for the digital inputs and the DAC itself. The clock and the DAC need different settings for 44.1 and 48 kHz, for 88.2 and 96 kHz, and for 176.4 and 192 kHz. The settings of one group do not fit the samples of another.

When the computer changes the sample rate, the USB chip raises a pin on the controller. The pin stays high until the controller reads the USB chip's status, which contains the new rate. The controller mutes the output, reads the status, writes the settings and ends the mute. It waits about 100 ms after each write, so the whole setup takes about 2 seconds.

## The lost change

Asus's firmware is less than 9 KB of code, small enough to decompile and read completely. It waits for the moment the pin goes high, with an interrupt. But it switches this interrupt off during each access to another chip, and at the end of a setup it clears all events that have come in. A second rate change during those 2 seconds therefore goes unnoticed.

That alone would cost one change. The pin makes it permanent. It stays high until somebody reads the status, so it cannot go high again, and the firmware waits for exactly that. From then on it hears of no further change, and the DAC stays in the mode of an old rate.

Two changes in quick succession are nothing unusual, because computers often try one rate and then use another. To test this on the STU, I played silence at 192 kHz for a moment and then at 48 kHz. Afterwards I read the settings back from the clock and the DAC over USB.

| 48 kHz starts after | Asus V1.02 | Patched |
| ---: | --- | --- |
| 0.5 s | stuck at 192 kHz | right |
| 0.9 s | stuck at 192 kHz | right |
| 1.3 s | stuck at 192 kHz | right |
| 1.8 s | stuck at 192 kHz | right |
| 2.3 s | right | right |
| 2.8 s | right | right |
| 3.8 s | right | right |

Every stuck case also ignored the next changes, to 96 kHz and back to 48 kHz, with seconds between them. Selecting the USB input again repaired it, because that makes the firmware read the status. A small Linux service could do this whenever the STU connects, and that was the first fix.

## Flashing without Windows

Asus's updater only runs on Windows and only writes Asus's firmware. How it talks to the STU can be read from its disassembly. Four USB reports make the USB chip start the controller's bootloader, which then speaks Nuvoton's own update protocol. I wrote a flashing tool for Linux that does the same.

The controller is protected against reading, so nobody can make a backup of the bootloader. The tool never writes to it. The first thing I flashed was Asus's unchanged V1.02, to know that the way back works before putting anything else on the device. One flash takes 8 to 10 minutes.

## The patch

Remembering the events that arrive during a setup is the obvious fix. That would not have worked, because the interrupts are off during each chip access and there is nothing to remember. The patch reads the rate again after each setup instead, and starts over if it differs from the one just set. It adds 204 bytes and changes four places in the original.

Before it went onto the STU, it ran in an emulator with simulated chips around the controller. The emulated original gets stuck like the real one at 0.5, 0.9 and 1.3 seconds, but not at 1.8, so the simulated timing is not exact. The patched version was right at every gap from 0.01 to 3.99 seconds, in steps of 10 ms. The last column of the table is the patched firmware on the device.

## A new firmware in Rust

The patch keeps the DAC in the right mode, but the 2 seconds of silence at each rate change stay. So I also wrote a new firmware in Rust. It is written with knowledge of the original and contains none of its code. It finds a change in three ways: by the edge on the pin, by the pin's level, and by a second look after each setup.

| | Asus V1.02 | New firmware |
| --- | ---: | ---: |
| Silence per rate change, in the emulator | 2 s | 0.25 s |
| Code and initial data | 8,788 bytes | 6,922 bytes |

On the device, the sound is there at most 0.6 s after playback starts. If the controller ever hangs, a watchdog restarts it within 4 to 13 seconds. That one took some care. A reset by the watchdog hardware lands in the bootloader, which then waits for an update. So the watchdog's interrupt comes first and restarts the firmware itself.

The tests compare the new firmware with Asus's in the emulator. To check the tests, a script plants 21 faults in the firmware, one at a time, such as a missing mute or a lost rate change. Every one makes at least one test fail. On the device, the firmware follows the rate in all 22 checks: all six rates, then eight gaps like those in the table with two changes each. It is now the firmware on my STU, and USB, S/PDIF and the buttons work.

## What is not known

- Whether the wrong mode is the noise I heard. It fits everything I have seen, but I never listened to a stuck STU and read its settings at the same time.
- What the computer sends when the STU is switched on. Reconnecting it by software never caused the fault, only switching it on did.
- How the bootloader behaves after an interrupted flash. The tool is made to be run again, and I have not tried it on purpose.
- Whether other units are the same. All of this comes from one STU.
