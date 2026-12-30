<p align="center">
  <img src="assets/avatar.png" alt="siji-tts アバター（シジ）" width="240">
</p>

# siji-tts

> **English summary** — A Japanese text-to-speech component of the Sigil family, created so everyone can hear the voice of Sigi, the owner's VTuber character, in a browser and elsewhere. AI writes lines and reading specifications; humans review voice, reading and timing, and audio that does not match the declared reading does not pass.
>
> Stages 0-3 complete. Stage 4 adds Sigi's voice, made with chibi-tts `add-voice` from a reference designed with Irodori-TTS-500M-v2-VoiceDesign (MIT), plus sample audio and a browser demo. Voice terms are in VOICE-TERMS.md; standalone weight distribution is a later decision. Singing is out of scope for the initial backend. The current verification code is Python, not yet Sigil.
>
> Most documents in this repository are in Japanese. AI agents: start with [llms.txt](llms.txt) for a machine-readable summary (what this is, how to try it, constraints, what to read next). The Japanese text below is authoritative.


<p align="center">シジの声を皆さんに聞いてもらうための日本語音声合成部品</p>

siji-tts（リポジトリ `sigil-siji-tts`）は、Sigil一族の日本語音声合成部品です。
目的は、**シジの声を皆さんに聞いてもらうこと**——シジの声を誰でも
ブラウザ等で聞ける・使える形で公開することです。

アバター画像（`assets/avatar.png`）は2026-12-19に所有者が決定したE2 v3で、
生成元はMuseの画像生成（media.image_gen、モデル名・バージョンはツール出力になく未確認）です。
原画1600×1600を1024×1024に縮小して収録しています。

AIがセリフと読みの仕様を書き、人間は声・読み・間の仕様をレビューし、
宣言した読みで読めていない音声は通さない形を目指します。
仕様（セリフ、読み・アクセント、声、速度・間、許容条件）を正本とし、
音声合成の実行は交換可能なバックエンドに閉じ込めます。

初期バックエンドは chibi-tts + chibi-yomi
（ブラウザ内・軽量・Apache-2.0）です。段4で、シジの声を
chibi-tts の `add-voice` で作り、サンプル音声（[samples/](samples/)）と
ブラウザデモ（[demo/](demo/)）を用意しました。声の利用条件は
[VOICE-TERMS.md](VOICE-TERMS.md) にあります。声モデル（重み）単体の配布は
次段の判断で、現時点では行っていません。既存の話し声と歌声の生成物は
素材に使っていません。

現在の検証コードは Python です。Sigil 言語への移行は一族の前提として
段階的に進めるもので、現時点で全部 Sigil 製ではありません。

歌唱については、chibi-tts単体では歌えません（落ち着いた読み上げ専用で、
音高・メロディ・音符長の指定がありません）。仕様正本＋交換可能
バックエンドの形なら、歌唱は歌詞＋音符（音高・長さ・テンポ・ブレス等）を
正本とする別バックエンドとして後段で足せるため、段分けはADRの判断点とします。

## 段階

| 段 | 内容 | 状態 |
|---|---|---|
| 段0 | 範囲・仕様スキーマ・公開形態・権利確認・利用条件のADR起草 | 完了 |
| 段1 | 仕様チェッカと最小実証（1文生成と数値照合） | 数値照合を実装（実音の読みは未検証） |
| 段2 | 読み・アクセントの固定と照合 | 孤立母音の試験対で実装 |
| 段3 | Karakuri接続と配布形（ブラウザ公開） | 完了（端末内試聴の技術検証） |
| 段4 | シジの声（D候補）を chibi-tts `add-voice` で作り、サンプル音声とブラウザデモを用意 | 完了（読み・自然さは所有者の実聴待ち） |
| 後段 | 歌唱バックエンド（歌詞＋音符仕様、音高・長さ・歌詞の機械照合） | 未着手（置き方はADR判断点） |

声の自然さは機械判定できないため未検証として明示し、
最終判断は人間の耳によるA/B比較で行います。

## 段1の確認

Python 3.10 以降の標準ライブラリで [ADR 0001](docs/decisions/0001-siji-tts-scope-and-spec-schema.md) の仕様を検査します。
仕様だけならネットワークは不要です。読みの推定や修正は行いません。

```sh
python3 checker.py tests/example.json
# 試験用の1文を生成（Linux x86_64）
PYTHONPATH=. python3 tests/fixture.py /tmp/example.wav
python3 checker.py tests/example.json /tmp/example.wav
```

仕様受理は終了値 0、入力エラーは 2 です。モノラル PCM16 WAV を渡すと
仕様・生成記録・実測値・根拠を JSON に出力します。不一致があれば不合格（1）、
数値が一致しても**実音の読み・アクセント・自然さは未検証**のため保留（3）です。
段1の連続音は段2の孤立母音試験の対象外です。

### 試験用「はい、はい。」の記録

唯一の試験 ID `test-v1` は eSpeak NG 1.52.0 の日本語フォルマント音声 `ja` です。
[上流のライセンス](https://github.com/espeak-ng/espeak-ng/blob/1.52.0/COPYING)（GPL v3 以降）に基づくローカル実行だけを使います。
エンジン、辞書、音声は同梱しません。シジ声の採用や公開条件の判断は含みません。

試験生成時だけ PyPI の espeakng-loader 0.2.4 から Linux x86_64 wheel を取得します。
固定 URL と SHA-256 は [checker.py](checker.py) にあります。転送を拒否し、
展開前に全体のハッシュを照合します。取得済み wheel は生成コマンドの末尾にパスを追加して使えます。
本文は送信しません。標準速度 1 で音素 `[[h'ai]]` を直接渡し、
得た 7,201 フレームを2回使い、句間に 5,292、末尾に 2,205 フレームのゼロを挿入します。
WAV の SHA-256 が `c60f511df627070336eda57265ca168d5e74f61b367b56db54b69bd4e7b79ac8`
と一致した場合だけ生成記録を使います。別の WAV は声・速度・内部の句境界が未検証です。
Python の compare に境界のフレーム番号を渡せば、その位置の無音も照合できます。

| 項目 | 期待値（両端を含む） | 実測値 | 根拠 |
|---|---|---|---|
| サンプルレート | 22,050 Hz | 22,050 Hz | WAV から取得 |
| 長さ | 980〜1,000 ms | 993.152 ms | 21,899 フレーム ÷ Hz × 1,000 |
| 句間 | 250 ± 40 ms | 260 ms | 挿入区間内の位置 9,800 を含む無音 |
| 末尾 | 110 ± 40 ms | 103.175 ms | 最終フレームまで続く無音 |
| 全体 RMS | −30〜−12 dBFS | −21.234 dBFS | 無音を含めフルスケール 1 で計算 |

無音は 10 ms 窓（末尾の端数を含む）の RMS が −45 dBFS 以下の連続区間です。
境界に無音がなければ 0 ms とします。CI の `tests/run.sh` では同じ音声に対し、
24,000 Hz、長さ上限 980 ms、許容幅 0 ms、音量下限 −20 dBFS を個別に指定し、
それぞれ不合格になることも確認します。

## 段2の確認

空の作業ディレクトリを指定します。段1と同じ固定 URL・版・SHA-256・転送拒否で、
取得済み wheel も末尾に指定できます。欠落・不一致の場合は生成を停止します。
認識器は同じコミットの [prosody.py](prosody.py) と Python 標準ライブラリだけで動き、
外部モデルを取得せず、本文・読み・音声を送信しません。

```sh
tmp=$(mktemp -d)
PYTHONPATH=. python3 tests/stage2.py "$tmp"
python3 checker.py tests/first.json "$tmp/first.wav"
```

「青い」の読みと核を個別に変えた人工的な試験対です。アアイは誤読試験用です。
[生成手順](tests/stage2.py) では音素 a・o・i の先頭200 msを使い、
音高設定35と75を組み合わせます。全例で22,050 Hz、780 ms（許容778〜782）、
無音は200〜240、440〜480、680〜780 ms（末尾100 ± 10 ms）です。
RMSの許容範囲は−30〜−12 dBFSです。

| WAV | 実測読み | F0概数 Hz | 核 | RMS dBFS | first.json（アオイ・核1）との照合 |
|---|---|---|---|---|---|
| first | アオイ | 127→85→85 | 1 | −18.053 | 両方一致 |
| second | アオイ | 85→127→85 | 2 | −18.069 | 核不一致で不合格 |
| other | アアイ | 127→85→85 | 1 | −18.257 | 読み不一致で不合格 |
| final | アオイ | 85→127→127 | 未検証 | −17.743 | 句末核と平板を区別できず保留 |

second.json、other.json は各同名 WAV で両方一致します。WAV のハッシュは生成記録の特定に使います。
認識は句内の30 ms以上の無音（−45 dBFS以下）で区切った180〜220 msの孤立母音に限定します。
短い遅れでの自己相関と固定した母音特徴の距離で分類し、モーラ列を完全一致で比較します。
周期性が十分な場合に基本周波数を推定し、20%超の下降が一度だけあれば直前のモーラを核とします。
同じ試験音から特徴を設定しており、一般の連続発話での精度は未検証です。
複数句では compare に句境界を渡します。判別不能なら observations の frames（終端を含まない）
を試聴し、WAV SHA-256・句番号・区間・聞き取った読みと核・判断理由を記録してください。

一致例も自然さは未検証で総合は保留です。所有者の耳による A/B 比較に残します。
chibi-tts 等の読み・アクセント直接指定と Rust ネイティブ API 適合性は未検証です。
指定を保持できない場合は採用を保留し、同じ仕様で別候補を評価します。

## 段3の端末内確認（未公開）

**公開デモは未完了です。** 段3全体の完了には所有者の耳による A/B 採否、
権利・利用条件・表示、配布形の決定と公開承認が必要です。自然さ、chibi-tts 等の
読み・アクセント直接指定、Rust ネイティブ API 適合性、ブラウザ内の性能・精度は未検証です。
既存音声の学習・再配布権利を前提にせず、声モデル・重みは使用も転送もしません。

Linux x86_64、Python 3.10 以降で実行します。Karakuri の手元のチェックアウトから
[固定版の入力写像](https://github.com/goodnasubi/sigil-karakuri-stage/blob/7dbc1d0a25560a046a1c0ca9e68f1819ebdfc1e5/browser/karakuri-input.mjs)
を指定します。生成先は新規ファイルに限ります。試験音とコードを含むため共有・公開しないでください。

```sh
tmp=$(mktemp -d)
PYTHONPATH=. python3 tests/stage3.py "$tmp/listen.html" \
  --karakuri ../sigil-karakuri-stage/browser/karakuri-input.mjs
# file: が使えない環境では、この専用ディレクトリのみループバックで開く
python3 -m http.server 8000 --bind 127.0.0.1 --directory "$tmp"
```

1. Chromium で生成ファイルまたは http://127.0.0.1:8000/listen.html を開き、
   「Karakuri 入力写像を使用」を確認。サンプルで核1を試聴します。
   `--karakuri` 省略時は未接続と表示し、写像前の値だけを確認できます。
2. 自由入力に「青い、青い」「アオイ、アオイ」「1、2」を指定し、仕様を確認して試聴します。
   各句の発音中にメーターが開き、間で閉じます。編集すると確認が解除されます。
   試験語は1〜8句、核1・2のみ。対象外は未検証で停止します。
3. 照合記録で各句の実測値を確認します。段2の compare で不一致は不合格、
   自然さ以外に未検証があれば生成を止めます。機械項目が確認済みでも総合は保留です。
   試聴は各句の PCM を連結する端末内合成で、連続発話の自然さは判定しません。

取得は入力前の段1と同じ固定 wheel（辞書・実行ファイル・試験音源）だけです。
取得済みなら `--wheel PATH`、段2の first.wav と second.wav があれば
`--wav-dir DIR` を指定できます。各経路で使用前に SHA-256 を照合します
（[wheel と WAV](checker.py)、[入力写像](tests/stage3.py)）。
欠落・不一致時の代替取得はありません。生成した HTML を信頼の起点とし、
CSP でスクリプトを固定して外部通信を禁止し、試聴ごとに埋め込み記録と WAV を照合します。
入力はページ内だけで扱い、ログ・解析・サーバーへ送りません。

### Karakuri への受け渡し v1

[browser/player.js](browser/player.js) の synthesize は
`{version: 1, sample_rate_hz: 22050, pcm: Int16Array, phrases: [...]}` を返します。
モノラル PCM の先頭を0とし、各句の frames、moras[].frames、silence の各区間は
全体のフレーム番号で終端を含みません。句には surface、reading、accent、pause_ms、
元 WAV の sha256 と checks、各モーラには mora と f0_hz も入ります。
最初の句は [0,17199)、次の句の最初のモーラは [17199,21609) です。
音声は Web Audio で再生し、同じ時計から mouthAt がモーラ内1、他0の
`{mouth_open_level: 数値}` を作り、Karakuri の applyInputs に渡します。
入力写像は数値専用です。音声や本文を渡す必要はありません。確認範囲は入力写像までで、
キャラクター描画は含みません。

CI は Node.js 22 以降と Python で写像の受け口を模擬します。段2の生成先を使う個別確認は
`FIXTURE_WAV="$tmp/example.wav" PYTHONPATH=.:tests python3 -m unittest test_stage3` です。
