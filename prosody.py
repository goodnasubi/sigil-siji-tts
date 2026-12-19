"""固定試験用の孤立母音認識。入力は PCM と句区間だけ。"""
import math

# 22,050 Hz、遅れ 3, 6, …, 24 の正規化自己相関（試験音から固定）。
PROFILES = {
    "ア": (.63, -.05, -.61, -.69, -.30, .14, .39, .44),
    "イ": (.57, .72, .63, .43, .29, .19, -.02, -.19),
    "オ": (.82, .50, .01, -.43, -.69, -.74, -.58, -.29),
}


def correlation(x, lag):
    a, b = x[:-lag], x[lag:]
    scale = math.sqrt(sum(v*v for v in a) * sum(v*v for v in b))
    return sum(i*j for i, j in zip(a, b)) / scale if scale else 0


def measure(samples, start, end):
    # 語尾の減衰を避け、立ち上がりから約36ms後の100msを使う。
    x = samples[start+800:start+3000]
    profile = [correlation(x, k) for k in range(3, 25, 3)]
    distances = sorted((math.dist(profile, ref), name) for name, ref in PROFILES.items())
    distance, name = distances[0]
    peak, lag = max((correlation(x, k), k) for k in range(135, 295))
    confident = distance < .35 and distances[1][0] - distance > .5
    return dict(frames=[start, end], mora=name if confident else None,
                distance=distance, periodicity=peak, f0_hz=22050 / lag if peak >= .55 else None)


def analyze(samples, rate, start, end, gaps):
    result = dict(frames=[start, end], moras=[], reading=None, accent=None,
                  reason="孤立母音の試験条件外。区間を試聴して記録")
    if rate != 22050:
        return result
    spans = []
    cursor = start
    for left, right in gaps:
        if right <= start or left >= end or right-left < 660:
            continue
        if cursor < left:
            spans.append((cursor, left))
        cursor = right
    if cursor < end:
        spans.append((cursor, end))
    if not spans or any(not 3969 <= b-a <= 4851 for a, b in spans):
        return result

    moras = result["moras"] = [measure(samples, a, b) for a, b in spans]
    if any(m["mora"] is None for m in moras):
        result["reason"] = "母音不明。該当区間を試聴して記録"
        return result
    result["reading"] = "".join(m["mora"] for m in moras)
    pitches = [m["f0_hz"] for m in moras]
    if None in pitches:
        result["reason"] = "周期性不足。無声区間を試聴して記録"
        return result
    drops = [i for i, (a, b) in enumerate(zip(pitches, pitches[1:]), 1) if b < .8*a]
    if len(drops) == 1:
        result.update(accent=drops[0], reason="隣接モーラ間で20%超のF0下降が1回")
    else:
        result["reason"] = "下降が複数またはなし（句末核と平板を区別不可）。試聴して記録"
    return result
