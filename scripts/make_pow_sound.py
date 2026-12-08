"""Make the site's "POW!" sound from scratch, so it uses nobody else's recording.

The sound is a burst of random noise over a falling low tone, then a short rising
"zing". It is built only from arithmetic and a fixed random seed, so running the
script again gives the same file. Writes assets/pow.wav inside the app folder.
"""
import math
import random
import struct
import wave
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
APP = ROOT / "app" if (ROOT / "app").exists() else ROOT  # the public repo is the app folder itself
OUT = APP / "assets" / "pow.wav"
RATE = 22050  # samples per second

noise = random.Random(2026)
samples = []
phase = 0.0

# the hit: noise that dies away fast, plus a thump falling from 190 Hz to 55 Hz
for i in range(int(0.28 * RATE)):
    t = i / RATE
    phase += 2 * math.pi * (55 + 135 * math.exp(-t * 18)) / RATE
    samples.append(0.55 * noise.uniform(-1, 1) * math.exp(-t * 28) + 0.75 * math.sin(phase) * math.exp(-t * 11))

# the zing: a tone sliding from 500 Hz up to 1500 Hz
length = int(0.22 * RATE)
for i in range(length):
    x = i / length
    phase += 2 * math.pi * (500 + 1000 * x) / RATE
    samples.append(0.28 * math.sin(phase) * math.sin(math.pi * x))

OUT.parent.mkdir(exist_ok=True)
with wave.open(str(OUT), "wb") as f:
    f.setnchannels(1)
    f.setsampwidth(2)  # 16-bit
    f.setframerate(RATE)
    f.writeframes(b"".join(struct.pack("<h", int(26000 * max(-1.0, min(1.0, s)))) for s in samples))

print(OUT.name, OUT.stat().st_size, "bytes,", f"{len(samples) / RATE:.2f} seconds")
