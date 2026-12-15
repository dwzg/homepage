---
title: Two faults behind an Asus USB DAC's noise
summary: An Asus Xonar Essence STU played noise over USB after it was switched on. Its controller loses sample rate changes, and on Windows its clock chip locks badly at the first stream, because the USB chip runs the clock too slow until then. A new firmware in Rust fixes both.
date: 2026-12-15
project: xonar-stu
---

I use an Asus Xonar Essence STU, a USB DAC and headphone amplifier from 2013. If music was already playing when I switched it on, all was well. If nothing was playing, it sometimes went into a state in which all music came out as noise. It did this on Linux and on Windows, with V1.02, the newest firmware from Asus, but never over S/PDIF. Two faults were behind it.

## How the STU sets its sample rate

Music does not pass through the STU's controller, a small Cortex-M0 from Nuvoton. The controller sets up the chips that do handle it: a USB chip, a clock generator, a switch for the digital inputs and the DAC itself. The clock generator takes the USB chip's master clock as its reference and derives the DAC's clock from it. The clock and the DAC need different settings for 44.1 and 48 kHz, for 88.2 and 96 kHz, and for 176.4 and 192 kHz.

When the computer changes the sample rate, the USB chip raises a pin on the controller. The pin stays high until the controller reads the USB chip's status, which contains the new rate. The controller mutes the output, reads the status, writes the settings and ends the mute. It waits about 100 ms after each write, so the whole setup takes about 2 seconds.

## The lost rate change

Asus's firmware is less than 9 KB of code, small enough to decompile and read completely. It waits for the moment the pin goes high, with an interrupt. But it switches this interrupt off during each access to another chip, and at the end of a setup it clears all events that have come in. A second rate change during those 2 seconds goes unnoticed.

The pin makes that permanent. It stays high until somebody reads the status, so it cannot go high again, and the firmware waits for exactly that. From then on it hears of no further change, and the DAC stays in the mode of an old rate. Computers often try one rate and then use another, so two changes in quick succession are nothing unusual.

To test it, I played silence at 192 kHz for a moment and then at 48 kHz. Then I read the settings back from the clock and the DAC over USB. The last column is the new firmware described below.

| 48 kHz starts after | Asus V1.02 | New firmware |
| ---: | --- | --- |
| 0.5 s | stuck at 192 kHz | right |
| 0.9 s | stuck at 192 kHz | right |
| 1.3 s | stuck at 192 kHz | right |
| 1.8 s | stuck at 192 kHz | right |
| 2.3 s | right | right |
| 2.8 s | right | right |

A stuck STU also ignored the next changes. Selecting the USB input again repairs it, because that makes the firmware read the status. A small Linux service does this whenever the STU connects. I never listened to a stuck STU and read its settings at the same time. That the wrong mode is the noise I heard is a conclusion, although it fits everything I have seen.

## Noise after switching on

With the lost change fixed by the new firmware below, the noise still came back on Windows. After I switched the STU on, the first stream brought noise with the music faint in it, 6 times in 6 tries. The controller had set up the chips only once, and every register was right for 48 kHz. So I tried things on the noisy STU:

| Tried | Noise |
| --- | --- |
| reset of the DAC, its registers written again | stays |
| input switch muted, so the DAC gets zeros | stays |
| full setup for USB again, with the same values | stays |
| 16 bits instead of 24 | stays |
| 96 kHz, then 48 kHz again | gone |
| only the clock generator's divider changed and changed back | gone |

The clock generator locks to its reference anew only when a setting changes, and writing the same values does not count. It had not reported a lost lock either. A bit of the DAC that its data sheet calls reserved shows the state: it was set with the noise and never in normal playback.

## The USB chip's firmware

The USB chip, a C-Media CM6631A, is an 8051 that runs its firmware from an external flash. C-Media's update tool can read that flash over USB, and I repeated its read from Linux, 256 bytes at a time. In a longer read the chip resets itself.

The firmware programs the audio clocks only when a stream starts, never at power-on. Until the first stream, the master clock runs on the registers' reset values, at 128 times the sample rate: 6.144 MHz at 48 kHz. The clock generator, set to divide by 1, accepts 8 to 14 MHz. The controller sets it up against this clock about a second after power-on. The first stream then doubles the master clock, and the clock generator follows, but badly, until something makes it lock anew.

Linux never showed it, because its USB audio driver programs the USB chip as the STU connects. That is about a second after power-on, before the controller sets up the clock generator.

I reproduced the fault on Linux by keeping the audio driver off the STU after power-on and sending Windows' requests by hand. Selecting a streaming setting was enough, without any audio data. Writing only the two bits of the master clock's ratio in a register of the USB chip caused it as well, 0.4 s after the write. Changing another bit of the same register did nothing for 10 seconds.

The DAC's bit misled me for a while, because it is also set for a moment whenever the clock generator locks anew. My first tests counted those moments as bad locks when they came from my own fix, and I ran them again on a build without it.

## A new firmware in Rust

I wrote a new firmware for the controller in Rust. It is written with knowledge of the original and contains none of its code. It finds a rate change in three ways: by the edge on the pin, by the pin's level, and by a second look after each setup. After power-on, it reads the USB chip's status every 50 ms until the first stream shows. 50 ms later it makes the clock generator lock anew. On the reproduction, the relock is done about 0.4 s after the stream starts, and nothing is left. During USB playback it also watches the DAC's bit, and relocks if it stays set.

| | Asus V1.02 | New firmware |
| --- | ---: | ---: |
| Silence per rate change, in the emulator | 2 s | 0.25 s |
| Code and initial data | 8,788 bytes | 7,406 bytes |

The tests run the controller's code in an emulator, with simulated chips around it. A script plants 29 faults in the firmware, one at a time, such as a missing mute. Every one makes at least one test fail. On the device, the firmware follows the rate in all 22 checks: all six rates, then eight gaps like those in the table with two changes each. If the controller hangs, a watchdog restarts it within 4 to 13 seconds.

I had first patched Asus's firmware for the lost rate change, with 204 bytes. I dropped the patch, because the new firmware fixes both faults and has run on my STU without trouble.

Asus's updater runs only on Windows, so I wrote a flashing tool for Linux from its disassembly. The controller's bootloader cannot be read or backed up, and the tool never writes to it. The first image I flashed was Asus's V1.02, to know that the way back works. A flash takes 8 to 10 minutes.

## The fix I did not flash

The fix at the root belongs in the USB chip, which should program its clocks at power-on. I built that as a patch of 72 bytes for its firmware and checked it in an emulator, but I will not flash it. If writing that flash fails, the USB chip stops working. With it goes the only way to flash the controller, until someone writes the flash chip with a programmer. The controller's relock leaves the patch only a fraction of a second to gain.
