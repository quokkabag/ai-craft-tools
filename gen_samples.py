#!/usr/bin/env python3
"""Generate Kokoro voice-test samples for AI Craft S1."""
import os
import numpy as np
import soundfile as sf
from kokoro_onnx import Kokoro

BASE = os.path.dirname(os.path.abspath(__file__))
MODEL = os.path.join(BASE, "kokoro-model", "kokoro-v1.0.onnx")
VOICES = os.path.join(BASE, "kokoro-model", "voices-v1.0.bin")

L1 = "On his first morning as CEO, Daniel fired the oldest janitor in the building. 'Nothing personal,' he said. 'Just cutting costs.'"
L2 = "The old man didn't argue. He only smiled \u2014 and pressed a small brass key into Daniel's hand. 'The basement archive,' he said. 'You'll need it one day.'"
L3 = "Three years later, a lawsuit hit the company. Every digital file had been wiped clean. The company was finished."
L4 = "Then Daniel remembered the key. Down in the basement stood thirty years of records \u2014 sorted, labeled, kept by hand. By one man."
L5 = "It saved the company. Daniel ran to thank him \u2014 but the old man had passed away a month before. On his locker hung one note: 'A company is not its numbers. It is its people.' Daniel never forgot the man he fired."

SR = 24000

def synth(kokoro, lines, voice, lang, gap_s=0.4):
    parts = []
    gap = np.zeros(int(SR * gap_s), dtype=np.float32)
    for i, line in enumerate(lines):
        samples, sr = kokoro.create(line, voice=voice, speed=1.0, lang=lang)
        assert sr == SR, sr
        parts.append(np.asarray(samples, dtype=np.float32))
        if i < len(lines) - 1:
            parts.append(gap)
    return np.concatenate(parts)

def save(audio, name):
    wav = os.path.join(BASE, name + ".wav")
    mp3 = os.path.join(BASE, name + ".mp3")
    sf.write(wav, audio, SR)
    os.system(f"ffmpeg -y -loglevel error -i {wav} -codec:a libmp3lame -q:a 2 {mp3}")
    dur = len(audio) / SR
    print(f"{name}: {dur:.1f}s -> {mp3}")

def main():
    kokoro = Kokoro(MODEL, VOICES)
    jobs = [
        ("am_michael", "en-us", [L1, L2], "sample-am_michael"),
        ("bm_george", "en-gb", [L1, L2], "sample-bm_george"),
        ("af_heart", "en-us", [L1, L2], "sample-af_heart"),
        ("am_michael", "en-us", [L1, L2, L3, L4, L5], "full-s1-am_michael"),
    ]
    for voice, lang, lines, name in jobs:
        audio = synth(kokoro, lines, voice, lang, gap_s=0.45 if "full" in name else 0.4)
        save(audio, name)
    print("ALL DONE")

if __name__ == "__main__":
    main()
