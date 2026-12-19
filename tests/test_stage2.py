import array
import random
import json
import os
from pathlib import Path
import unittest

from checker import compare


def spec(name):
    return json.loads(Path(__file__).with_name(name + ".json").read_text())


def audio(name):
    return Path(os.environ["FIXTURE_WAV"]).with_name(name + ".wav").read_bytes()


class Stage2(unittest.TestCase):
    def test_pairs(self):
        for wav, declaration, reading, accent, verdict in [
            ("first", "first", "一致", "一致", "保留"),
            ("second", "second", "一致", "一致", "保留"),
            ("other", "other", "一致", "一致", "保留"),
            ("other", "first", "不一致", "一致", "不合格"),
            ("second", "first", "一致", "不一致", "不合格"),
            ("final", "first", "一致", "未検証", "保留"),
        ]:
            with self.subTest(wav=wav, declaration=declaration):
                report = compare(spec(declaration), audio(wav))
                self.assertEqual(report["source"]["fixture"], wav)
                self.assertEqual(report["verdict"], verdict)
                self.assertEqual(report["silence_frames"], [[4410, 5292], [9702, 10584], [14994, 17199]])
                expected = dict(reading=reading, accent=accent, naturalness="未検証")
                for key, item in report["checks"].items():
                    self.assertEqual(item["status"], expected.get(key, "一致"), key)
                self.assertEqual(len(report["observations"][0]["moras"]), 3)
                self.assertIn("未検証", report["backend"])

    def test_unknown_audio(self):
        # ヘッダと長さを維持して第2モーラを非周期雑音に置換。
        data = bytearray(audio("first"))
        rng = random.Random(5)
        noise = array.array("h", (rng.randint(-6000, 6000) for _ in range(4410)))
        data[44+2*5292:44+2*9702] = noise.tobytes()
        report = compare(spec("first"), data)
        self.assertIsNone(report["source"])
        self.assertEqual(report["verdict"], "保留")
        for key in ("reading", "accent"):
            self.assertEqual(report["checks"][key]["status"], "未検証")
        self.assertIsNone(report["observations"][0]["moras"][1]["mora"])

    def test_two_phrases(self):
        import io
        import wave

        declaration = spec("first")
        declaration["text"] *= 2
        declaration["phrases"] += spec("second")["phrases"]
        declaration["accept"]["duration_ms"] = [1560, 1560]
        data = io.BytesIO()
        with wave.open(data, "wb") as output:
            output.setparams((1, 2, 22050, 0, "NONE", "NONE"))
            output.writeframes(audio("first")[44:] + audio("second")[44:])
        report = compare(declaration, data.getvalue(), [17199])
        self.assertIsNone(report["source"])
        self.assertEqual(report["checks"]["accent"]["actual"], [1, 2])
        self.assertEqual(report["checks"]["reading"]["status"], "一致")
        self.assertEqual(report["verdict"], "保留")
