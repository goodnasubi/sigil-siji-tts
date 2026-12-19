"""段2試験用。段1と同じ検証済み wheel から孤立母音を合成する。"""
from pathlib import Path
import sys
import wave

from fixture import download, generate as generate_example, render

CASES = {
    "first": ("a75", "o35", "i35"),
    "second": ("a35", "o75", "i35"),
    "other": ("a75", "a35", "i35"),
    "final": ("a35", "o75", "i75"),
}


def generate(directory, wheel):
    units = {}
    for pitch in (35, 75):
        for vowel in "aio":
            pcm = render(wheel, f"[['{vowel}]]".encode(), pitch)
            units[vowel + str(pitch)] = pcm[:2*4410]
    for name, sequence in CASES.items():
        with wave.open(str(directory / (name + ".wav")), "wb") as output:
            output.setparams((1, 2, 22050, 0, "NONE", "NONE"))
            output.writeframes(bytes(2*882).join(units[k] for k in sequence) + bytes(2*2205))


if __name__ == "__main__":
    directory = Path(sys.argv[1])
    wheel = Path(sys.argv[2]).read_bytes() if len(sys.argv) == 3 else download()
    generate_example(directory / "example.wav", wheel)
    generate(directory, wheel)
