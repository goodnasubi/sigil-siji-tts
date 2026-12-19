import io
import json
import os
from pathlib import Path
import unittest
import wave

from checker import compare, FIXTURE, mora_count, validate


def example():
    return json.loads(Path(__file__).with_name("example.json").read_text(encoding="utf8"))


def sections(spec):
    return spec, spec["phrases"][0], spec["accept"]


class Schema(unittest.TestCase):
    def test_valid(self):
        spec = example()
        validate(spec)
        self.assertEqual(mora_count("キャットンショー"), 6)
        for accent in (0, 2):
            spec["phrases"][0].update(reading="キュー", accent=accent, pause_ms=0)
            validate(spec)

    def test_required_and_unknown(self):
        for i, section in enumerate(sections(example())):
            for key in [*section, "unknown"]:
                spec = example()
                target = sections(spec)[i]
                if key in target:
                    del target[key]
                else:
                    target[key] = 1
                with self.subTest(key=key), self.assertRaises(ValueError):
                    validate(spec)

    def test_invalid(self):
        cases = [
            dict(version=[True, 2], text=["", "はい"], phrases=[[], None],
                 voice=["other", []], speed=[False, 0, -1, float("inf")]),
            dict(reading=["", "はい", "ﾊｲ", "ハ・イ", "ャ", "ハ1"],
                 accent=[-1, 3, 1.5], pause_ms=[-1, 0.1, True]),
            dict(duration_ms=[[-1, 1], [2, 1], [1]], sample_rate_hz=[0, -1, 1.5],
                 pause_tolerance_ms=[-1], silence_dbfs=[None], rms_dbfs=[[-10, -20], [0, True]]),
        ]
        for i, case in enumerate(cases):
            for key, values in case.items():
                for value in values:
                    spec = example()
                    sections(spec)[i][key] = value
                    with self.subTest(key=key, value=value), self.assertRaises(ValueError):
                        validate(spec)


class Audio(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = Path(os.environ["FIXTURE_WAV"]).read_bytes()

    def test_sentence(self):
        report = compare(example(), self.data)
        self.assertEqual(report["wav_sha256"], FIXTURE)
        self.assertEqual(report["verdict"], "保留")
        for key, item in report["checks"].items():
            pending = key in ("reading", "accent", "naturalness")
            self.assertEqual(item["status"], "未検証" if pending else "一致", key)
        for key, value in zip(("duration_ms", "sample_rate_hz", "phrases[0].pause_ms",
                               "phrases[1].pause_ms", "rms_dbfs"),
                              (993.152, 22050, 260, 103.175, -21.234)):
            self.assertAlmostEqual(report["checks"][key]["actual"], value, places=3)

    def test_mismatch(self):
        for key, value in dict(sample_rate_hz=24000, duration_ms=[0, 980],
                               rms_dbfs=[-20, -10], pause_tolerance_ms=0).items():
            spec = example()
            spec["accept"][key] = value
            report = compare(spec, self.data)
            self.assertEqual(report["verdict"], "不合格")
            targets = ["phrases[0].pause_ms", "phrases[1].pause_ms"] if key == "pause_tolerance_ms" else [key]
            for target in targets:
                self.assertEqual(report["checks"][target]["status"], "不一致")

    def test_boundary_and_silence(self):
        def pcm(sample):
            buf = io.BytesIO()
            with wave.open(buf, "wb") as out:
                out.setparams((1, 2, 1000, 0, "NONE", "NONE"))
                out.writeframes(sample * 100)
            return buf.getvalue()

        spec = example()
        spec["accept"].update(duration_ms=[100, 100], sample_rate_hz=1000, rms_dbfs=[0, 0])
        for p in spec["phrases"]:
            p["pause_ms"] = 0
        tone = pcm(b"\x00\x80")
        key = "phrases[0].pause_ms"
        self.assertEqual(compare(spec, tone)["checks"][key]["status"], "未検証")
        report = compare(spec, tone, [50])
        self.assertEqual(report["checks"][key]["actual"], 0)
        self.assertEqual(report["verdict"], "保留")
        silent = compare(spec, pcm(bytes(2)))
        self.assertEqual(silent["checks"]["rms_dbfs"]["status"], "不一致")
        self.assertEqual(silent["verdict"], "不合格")
