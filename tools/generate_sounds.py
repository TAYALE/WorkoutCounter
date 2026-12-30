#!/usr/bin/env python3
"""Generate the WorkoutCounter sound files (FR3/FR4/FR5).

Pure stdlib (wave + math), no dependencies. Run from the repo root:
    python3 tools/generate_sounds.py

Produces:
    sounds/exercise.wav  - high beep: start exercising
    sounds/rest.wav      - low beep: start resting
    sounds/complete.wav  - ascending three-tone melody: workout complete
"""

import math
import os
import struct
import wave

SAMPLE_RATE = 22050
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT_DIR = os.path.join(ROOT, "sounds")


def envelope(i, total, attack=0.008, release=0.040):
    """Linear attack/release envelope to avoid clicks."""
    t = i / SAMPLE_RATE
    duration = total / SAMPLE_RATE
    if t < attack:
        return t / attack
    if t > duration - release:
        return max(0.0, (duration - t) / release)
    return 1.0


def tone(freq, duration, volume=0.5):
    total = int(duration * SAMPLE_RATE)
    frames = bytearray()
    for i in range(total):
        sample = volume * envelope(i, total) * math.sin(2 * math.pi * freq * i / SAMPLE_RATE)
        frames += struct.pack("<h", int(sample * 32767))
    return bytes(frames)


def silence(duration):
    return b"\x00\x00" * int(duration * SAMPLE_RATE)


def write_wav(name, frames):
    path = os.path.join(OUT_DIR, name)
    with wave.open(path, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(SAMPLE_RATE)
        w.writeframes(frames)
    print("wrote %s (%d bytes)" % (path, len(frames) + 44))


def main():
    os.makedirs(OUT_DIR, exist_ok=True)

    # FR4: distinct tones per phase - high for exercise, low for rest
    write_wav("exercise.wav", tone(880.0, 0.25, 0.5))
    write_wav("rest.wav", tone(440.0, 0.35, 0.5))

    # FR5: distinct completion melody (C5 - E5 - G5)
    melody = (tone(523.25, 0.16, 0.5) + silence(0.06)
              + tone(659.25, 0.16, 0.5) + silence(0.06)
              + tone(783.99, 0.30, 0.5))
    write_wav("complete.wav", melody)


if __name__ == "__main__":
    main()
