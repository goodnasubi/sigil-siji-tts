"""ADR 0001 段1・2の仕様検査とモノラル PCM16 照合。"""
import argparse
import array
import hashlib
import io
import json
import math
from pathlib import Path
import re
import sys
import wave

from prosody import analyze

URL = ("https://files.pythonhosted.org/packages/de/1e/25ec5ab07528c0fbb215a61800a38eca05c8a99445515a02d7fa5debcb32/"
       "espeakng_loader-0.2.4-py3-none-manylinux_2_17_x86_64.manylinux2014_x86_64.whl")
SHA256 = "08721baf27d13d461f6be6eed9a65277e70d68234ff484fd8b9897b222cdcb6d"


VOICES = {"test-v1": "eSpeak NG 1.52.0 ja (espeakng-loader 0.2.4)"}
FIXTURE = "c60f511df627070336eda57265ca168d5e74f61b367b56db54b69bd4e7b79ac8"


STAGE2 = {
    "e35eb3941c25cfa158fd1bf8211686a73c80ba6c0075521f74c67b07a408c7c1": "first",
    "4642829ba008ce6b545b6545b2486561b1270a0bc579bdbb883eac7ea88e8d8d": "second",
    "e6b0de953642b2ad92b62c91b58a87da8b464edd21589185246ff238e811d866": "other",
    "3bf06fc4c55bfe22f84e1e72a0419aa022e6d47293dc3b669cb97d0dd87dd935": "final",
}


def require(ok, field):
    if not ok:
        raise ValueError(f"不正な指定: {field}")


def fields(obj, names):
    require(isinstance(obj, dict), names)
    diff = set(obj) ^ set(names.split())
    require(not diff, sorted(diff))


def unique(pairs):
    result = {}
    for key, value in pairs:
        require(key not in result, key)
        result[key] = value
    return result


def number(x):
    return type(x) is int or (type(x) is float and math.isfinite(x))


def mora_count(reading):
    require(isinstance(reading, str) and re.fullmatch("[ァ-ヴー]+", reading), "reading")
    count = 0
    previous = ""
    for char in reading:
        if char in "ャュョァィゥェォ":
            require(previous and previous not in "ャュョァィゥェォッンー", "reading")
        else:
            count += 1
        previous = char
    return count


def validate(spec):
    fields(spec, "version text phrases voice speed accept")
    require(type(spec["version"]) is int and spec["version"] == 1, "version")
    require(isinstance(spec["text"], str) and spec["text"].strip(), "text")
    require(isinstance(spec["voice"], str) and spec["voice"] in VOICES, "voice")
    require(number(spec["speed"]) and spec["speed"] > 0, "speed")
    phrases = spec["phrases"]
    require(isinstance(phrases, list) and phrases, "phrases")
    for p in phrases:
        fields(p, "surface reading accent pause_ms")
        require(isinstance(p["surface"], str) and p["surface"], "surface")
        count = mora_count(p["reading"])
        require(type(p["accent"]) is int and 0 <= p["accent"] <= count, "accent")
        require(type(p["pause_ms"]) is int and p["pause_ms"] >= 0, "pause_ms")
    require("".join(p["surface"] for p in phrases) == spec["text"], "surface/text")

    a = spec["accept"]
    fields(a, "duration_ms sample_rate_hz pause_tolerance_ms silence_dbfs rms_dbfs")
    for key in ("duration_ms", "rms_dbfs"):
        limits = a[key]
        require(isinstance(limits, list) and len(limits) == 2
                and all(map(number, limits)) and limits[0] <= limits[1], key)
    require(a["duration_ms"][0] >= 0, "duration_ms")
    require(type(a["sample_rate_hz"]) is int and a["sample_rate_hz"] > 0, "sample_rate_hz")
    require(number(a["pause_tolerance_ms"]) and a["pause_tolerance_ms"] >= 0, "pause_tolerance_ms")
    require(number(a["silence_dbfs"]), "silence_dbfs")


def dbfs(samples):
    power = sum(x*x for x in samples) / len(samples)
    return 10 * math.log10(power / 32768**2) if power else -math.inf


def silence(samples, rate, threshold):
    # 絶対時刻から毎回フレーム位置を求め、端数の累積を防ぐ。
    intervals = []
    for i in range((len(samples) * 100 + rate - 1) // rate):
        start = i * rate // 100
        end = min((i + 1) * rate // 100, len(samples))
        if end > start and dbfs(samples[start:end]) <= threshold:
            if intervals and intervals[-1][1] == start:
                intervals[-1][1] = end
            else:
                intervals.append([start, end])
    return intervals


def compare(spec, data, boundaries=None):
    validate(spec)
    with wave.open(io.BytesIO(data)) as wav:
        require(wav.getparams()[:2] == (1, 2), "mono PCM16")
        rate, frames = wav.getframerate(), wav.getnframes()
        samples = array.array("h", wav.readframes(frames))
        require(rate and frames and len(samples) == frames, "WAV")
        if sys.byteorder == "big":
            samples.byteswap()

    digest = hashlib.sha256(data).hexdigest()
    phrases = spec["phrases"]
    known = digest == FIXTURE
    if known and len(phrases) == 2 and boundaries is None:
        boundaries = [9800]  # 試験音声の句間に挿入した無音内のフレーム
    if boundaries is not None:
        require(len(boundaries) == len(phrases)-1
                and all(type(b) is int and 0 < b < frames for b in boundaries)
                and boundaries == sorted(set(boundaries)), "boundaries")

    a = spec["accept"]
    intervals = silence(samples, rate, a["silence_dbfs"])
    results = {}

    def check(key, expected, actual, ok, reason):
        status = "未検証" if ok is None else ("一致" if ok else "不一致")
        results[key] = dict(expected=expected, actual=actual, status=status, reason=reason)

    stage2 = STAGE2.get(digest)
    known = known or stage2 is not None
    for key, value in (("voice", "test-v1"), ("speed", 1)):
        check(key, spec[key], value if known else None, value == spec[key] if known else None,
              "固定WAVのSHA-256と生成記録" if known else "生成記録なし")
    check("sample_rate_hz", a["sample_rate_hz"], rate, rate == a["sample_rate_hz"], "WAVのHzと完全一致")
    duration = frames * 1000 / rate
    level = dbfs(samples)
    audible = intervals != [[0, frames]] and math.isfinite(level)
    for key, value, reason in (("duration_ms", duration, "フレーム数×1000/Hz"),
                               ("rms_dbfs", level, "無音込みの全体RMS、全無音は不合格")):
        low, high = a[key]
        ok = low <= value <= high and (key != "rms_dbfs" or audible)
        check(key, a[key], value if math.isfinite(value) else "-Infinity", ok, reason + "、両端含む")

    tolerance = a["pause_tolerance_ms"]
    for i, p in enumerate(phrases):
        last = i == len(phrases)-1
        point = frames if last else (boundaries[i] if boundaries is not None else None)
        expected = p["pause_ms"]
        key = f"phrases[{i}].pause_ms"
        if point is None:
            check(key, expected, None, None, "句境界不明")
            continue
        length = next((end-start for start, end in intervals if start <= point <= end), 0)
        ms = length * 1000 / rate
        check(key, expected, ms, abs(ms-expected) <= tolerance,
              f"{point}フレーム位置の連続無音（10ms窓、閾値以下）、±{tolerance}ms")
    observations = []
    if boundaries is not None or len(phrases) == 1:
        edges = [0, *(boundaries or []), frames]
        gaps = silence(samples, rate, -45)
        observations = [analyze(samples, rate, a, b, gaps) for a, b in zip(edges, edges[1:])]
    for key, reason in (("reading", "独立認識したモーラ列の完全一致"),
                        ("accent", "モーラごとのF0から推定した核位置")):
        expected = [p[key] for p in phrases]
        actual = [obs[key] for obs in observations]
        mismatch = any(x is not None and x != y for x, y in zip(actual, expected))
        ok = False if mismatch else (True if actual and None not in actual else None)
        check(key, expected, actual or None, ok, reason if observations else "句境界不明。試聴して記録")
    check("naturalness", "所有者の耳によるA/B比較", None, None, "自然さは機械判定不可")
    failed = any(item["status"] == "不一致" for item in results.values())
    source = None
    if known:
        source = dict(asset=VOICES["test-v1"], url=URL, sha256=SHA256,
                      voice="ja", speed=1)
        if stage2:
            source.update(fixture=stage2, recipe="tests/stage2.py")
        else:
            source["phonemes"] = ["[[h'ai]]"] * 2
    return dict(spec=spec, source=source, wav_sha256=digest, frames=frames, silence_frames=intervals,
                observations=observations, backend="読み・アクセント直接指定とRustネイティブAPI適合性は未検証",
                checks=results, verdict="不合格" if failed else "保留")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("spec", type=Path)
    parser.add_argument("wav", type=Path, nargs="?")
    args = parser.parse_args()
    try:
        spec = json.loads(args.spec.read_text(encoding="utf8"), object_pairs_hook=unique)
        if not args.wav:
            validate(spec)
            print("仕様受理（実音の読み・アクセント・自然さは未検証）")
            return 0
        report = compare(spec, args.wav.read_bytes())
        print(json.dumps(report, ensure_ascii=False, indent=2, allow_nan=False))
        return 1 if report["verdict"] == "不合格" else 3
    except (ValueError, OSError, wave.Error, EOFError) as error:
        parser.error(str(error))


if __name__ == "__main__":
    sys.exit(main())
