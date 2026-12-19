"""段3の端末内試聴用。生成物は共有しない。"""
import argparse
import base64
import hashlib
import json
from pathlib import Path
import tempfile

from checker import STAGE2, compare
from fixture import download
from stage2 import generate

HERE = Path(__file__).resolve().parent
# sigil-karakuri-stage 7dbc1d0a25560a046a1c0ca9e68f1819ebdfc1e5
INPUT_SHA = "cc2d1cb5035fbb1b0c842fd1b5854b0ce3b8389bcb9e5859db3091f9336fbe99"


def checked(data, digest):
    if hashlib.sha256(data).hexdigest() != digest:
        raise ValueError("資産不一致")
    return data


def encode(data):
    return base64.b64encode(data).decode("ascii")


def bundle(directory, module=None):
    adapter = ""
    if module is not None:
        adapter = checked(module.read_bytes(), INPUT_SHA).decode()
    records = []
    for digest, name in STAGE2.items():
        if name not in ("first", "second"):
            continue
        wav = checked((directory / f"{name}.wav").read_bytes(), digest)
        spec = json.loads((HERE / f"{name}.json").read_text())
        report = compare(spec, wav)
        if any(c["status"] != "一致" for k, c in report["checks"].items()
               if k != "naturalness") or report["verdict"] == "不合格":
            raise ValueError("機械照合を通過していません")
        records.append(dict(report=report, audio=encode(wav)))
    web = HERE.parent / "browser"
    script = adapter + "\n" + (web / "player.js").read_text()
    payload = json.dumps(records, separators=(",", ":")).encode()
    # 検査値を実行コード側に固定し、データ領域は試聴ごとに再照合する。
    script = script.replace("BUNDLE_SHA", hashlib.sha256(payload).hexdigest())
    return ((web / "index.html").read_text()
            .replace("SCRIPT_HASH", encode(hashlib.sha256(script.encode()).digest()))
            .replace("RECORDS", encode(payload)).replace("PLAYER", script))


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("output", type=Path)
    parser.add_argument("--karakuri", type=Path)
    cache = parser.add_mutually_exclusive_group()
    cache.add_argument("--wheel", type=Path)
    cache.add_argument("--wav-dir", type=Path)
    args = parser.parse_args()
    with tempfile.TemporaryDirectory() as tmp:
        directory = args.wav_dir or Path(tmp)
        if not args.wav_dir:
            generate(directory, args.wheel.read_bytes() if args.wheel else download())
        html = bundle(directory, args.karakuri)
        with args.output.open("x", encoding="utf-8") as output:
            output.write(html)
