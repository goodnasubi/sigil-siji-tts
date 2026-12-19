"""Linux x86_64 用。固定した eSpeak NG で試験用 WAV を一時生成する。"""
import ctypes as c
import hashlib
import io
from pathlib import Path
import sys
import tempfile
import urllib.request
import wave
import zipfile

from checker import URL, SHA256


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *args):
        return None


def synth(root, phones=b"[[h'ai]]", pitch=50):
    lib = c.CDLL(str(root / "libespeak-ng.so"))
    # AUDIO_OUTPUT_SYNCHRONOUS、標準速度、UTF-8 + 音素直接入力
    rate = lib.espeak_Initialize(2, 0, bytes(root), 0)
    if rate != 22050 or lib.espeak_SetVoiceByName(b"ja"):
        raise RuntimeError("日本語音声の初期化失敗")
    parts = []

    @c.CFUNCTYPE(c.c_int, c.c_void_p, c.c_int, c.c_void_p)
    def collect(ptr, count, events):
        if ptr:
            parts.append(c.string_at(ptr, 2 * count))
        return 0

    lib.espeak_SetSynthCallback(collect)
    if pitch != 50 and lib.espeak_SetParameter(3, pitch, 0):
        raise RuntimeError("音高の設定失敗")
    if lib.espeak_Synth(phones, c.c_size_t(len(phones) + 1), 0, 1, 0, 0x101, None, None):
        raise RuntimeError("試験音声の生成失敗")
    return b"".join(parts)


def render(wheel, *args):
    if hashlib.sha256(wheel).hexdigest() != SHA256:
        raise ValueError("試験資産のハッシュ不一致")
    with tempfile.TemporaryDirectory() as tmp:
        with zipfile.ZipFile(io.BytesIO(wheel)) as archive:
            archive.extractall(tmp)
        return synth(Path(tmp) / "espeakng_loader", *args)


def generate(path, wheel):
    phrase = render(wheel)
    with wave.open(str(path), "wb") as output:
        output.setparams((1, 2, 22050, 0, "NONE", "NONE"))
        output.writeframes(phrase + bytes(2 * 5292) + phrase + bytes(2 * 2205))


def download():
    with urllib.request.build_opener(NoRedirect).open(URL, timeout=45) as response:
        return response.read()


if __name__ == "__main__":
    generate(sys.argv[1], Path(sys.argv[2]).read_bytes() if len(sys.argv) == 3 else download())
