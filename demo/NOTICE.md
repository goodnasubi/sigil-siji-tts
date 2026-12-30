# ブラウザデモに含まれる部品とライセンス

このデモは、声モデルをブラウザに読み込んで、その場で音声を作ります。
含まれる部品は次のとおりです。

| 部品 | 場所 | ライセンス |
|---|---|---|
| chibi-runtime 0.6.0（JS と WebAssembly） | `js/`, `dist/` | Apache-2.0（[LICENSE-chibi-runtime.txt](LICENSE-chibi-runtime.txt)） |
| chibi-yomi int4 モデルと英単語辞書 | `models/chibi-yomi/` | Apache-2.0 |
| シジの声モデル（int4 GGUF） | `models/sigi-tts-int4.gguf` | [声の利用条件](../VOICE-TERMS.md)。再配布はできません |
| デモページ | `index.html` | MIT（リポジトリのコードと同じ） |

chibi-tts、chibi-yomi、chibi-runtime は simulacra-inc の成果物で、
Apache License 2.0 のもとで配布されています。ライセンス本文は
[LICENSE-chibi-runtime.txt](LICENSE-chibi-runtime.txt) に同梱しています。

シジの声モデルの生成元:

- 参照音声: Irodori-TTS-500M-v2-VoiceDesign（MIT）で、実在の人物の録音を使わず、
  声の説明文から生成しました。
- 声モデル: chibi-tts（Apache-2.0）の `add-voice` で作りました。
  教師音声の生成には irodori-cpu 0.2.1 経由の Irodori-TTS v5-Small-MF を使いました。
- ブラウザ用への変換: chibi-runtime の変換器で int4 GGUF にしました。
