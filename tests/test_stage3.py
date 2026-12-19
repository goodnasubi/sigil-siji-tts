import io
import os
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import patch
import urllib.error
import urllib.request

import fixture
from stage3 import HERE, bundle


class Stage3(unittest.TestCase):
    directory = Path(os.environ["FIXTURE_WAV"]).parent

    def test_no_redirect_or_retry(self):
        calls = []

        def redirect(handler, req):
            calls.append((req.full_url, req.data, req.get_method()))
            response = urllib.request.addinfourl(io.BytesIO(), {"location": "https://invalid.example/"},
                                            req.full_url, 302)
            response.msg = "Found"
            return response

        with patch.object(urllib.request.HTTPSHandler, "https_open", redirect):
            with self.assertRaises(urllib.error.HTTPError):
                fixture.download()
        self.assertEqual(calls, [(fixture.URL, None, "GET")])

    def test_bad_cache(self):
        with patch.object(fixture, "synth") as synth:
            with self.assertRaises(ValueError):
                fixture.render(b"broken")
            synth.assert_not_called()
        with tempfile.TemporaryDirectory() as tmp:
            d = Path(tmp)
            with self.assertRaises(FileNotFoundError):
                bundle(d)
            wav = d / "first.wav"
            wav.write_bytes((self.directory / "second.wav").read_bytes())
            with self.assertRaises(ValueError):
                bundle(d)
            with self.assertRaises(ValueError):
                bundle(self.directory, wav)

    def test_mismatch_and_unknown(self):
        with patch("stage3.checked", side_effect=lambda data, digest: data):
            for name in ("other", "final", "second"):
                with tempfile.TemporaryDirectory() as tmp:
                    (Path(tmp) / "first.wav").write_bytes((self.directory / f"{name}.wav").read_bytes())
                    with self.assertRaisesRegex(ValueError, "機械照合"):
                        bundle(Path(tmp))

    def test_player(self):
        subprocess.run(["node", str(HERE / "player.mjs")], input=bundle(self.directory),
                       text=True, check=True)
