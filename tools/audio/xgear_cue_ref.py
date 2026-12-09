# -*- coding: utf-8 -*-
"""試合開始の秒読みの見本（Ric の XGEAR_countdown_ref_sequence_v2.wav）か、ゲームの出口の録音を、部品で解いて「間」と「音量の比」を出す（docs/78 §5z-25・UE なし）。

   部品 = 秒読みの声 3・2・1（男性）・秒読みの音（3 回）・0 の合図・試合開始の声（男性）。
   やり方 = 部品ごとに相互相関で位置を探し（声は 1 回ずつ・秒読みの音は 3 回）→ 全部の部品を置いた行列で最小二乗 → 倍率と残り。
   位置は 1 標本の細かさで ±3 ms を探し直す（残りが一番小さい所）。

   py -3 -I -X utf8 tools/audio/xgear_cue_ref.py                        # 見本 v2 を解く
   py -3 -I -X utf8 tools/audio/xgear_cue_ref.py <録音.wav> [--from 秒] [--to 秒]   # 録音を解く（ステレオは左右を足して 1 本に）
"""
import os
import sys
import wave

import numpy as np

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
V = os.path.join(REPO, "assets", "audio", "cc", "voice")
PARTS = [("vo3", "XGEAR_vo_countdown_3_Three_Brian1"), ("vo2", "XGEAR_vo_countdown_2_Two_Brian1"), ("vo1", "XGEAR_vo_countdown_1_One_Brian1"),
         ("tick", "XGEAR_sfx_countdown_tick_B1_3"), ("go", "XGEAR_sfx_countdown_go_S0_4"), ("start", "XGEAR_vo_match_start_CombatEngaged_Brian_CB1")]


def rd(p):
    w = wave.open(p, "rb")
    ch, sw, sr, n = w.getnchannels(), w.getsampwidth(), w.getframerate(), w.getnframes()
    raw = w.readframes(n)
    w.close()
    assert sw == 2, "16 bit だけ"
    a = np.frombuffer(raw, dtype="<i2").astype(np.float64) / 32768.0
    if ch > 1:
        a = a.reshape(-1, ch).sum(axis=1)
    return a, sr


def xcorr_peaks(ref, part, sr, k, min_gap_s):
    """ref の中で part が一番よく合う位置を k 個（互いに min_gap_s 以上離す）。正規化した相互相関（FFT）。"""
    n = len(ref) + len(part)
    nf = 1 << int(np.ceil(np.log2(n)))
    c = np.fft.irfft(np.fft.rfft(ref, nf) * np.conj(np.fft.rfft(part, nf)), nf)[:len(ref) - len(part) + 1]
    e = np.convolve(ref * ref, np.ones(len(part)), mode="valid") + 1e-12
    score = c / np.sqrt(e * float(np.dot(part, part)))
    out = []
    order = np.argsort(-score)
    gap = int(min_gap_s * sr)
    for i in order:
        if all(abs(int(i) - j) >= gap for j in out):
            out.append(int(i))
        if len(out) >= k:
            break
    return sorted(out), score


def solve(ref, cols):
    A = np.stack(cols, axis=1)
    g, *_ = np.linalg.lstsq(A, ref, rcond=None)
    res = ref - A @ g
    return g, float(np.dot(res, res)), res


def place(part, at, n):
    x = np.zeros(n)
    m = min(len(part), n - at)
    if m > 0 and at >= 0:
        x[at:at + m] = part[:m]
    return x


def main():
    a = sys.argv[1:]
    path = a[0] if a and not a[0].startswith("--") else os.path.join(V, "XGEAR_countdown_ref_sequence_v2.wav")
    ref, sr = rd(path)
    t0 = float(a[a.index("--from") + 1]) if "--from" in a else 0.0
    t1 = float(a[a.index("--to") + 1]) if "--to" in a else len(ref) / sr
    ref = ref[int(t0 * sr):int(t1 * sr)]
    P = {}
    for key, nm in PARTS:
        x, s2 = rd(os.path.join(V, nm + ".wav"))
        assert s2 == sr, (nm, s2, sr)
        P[key] = x
    inst = []   # (名前, 部品の鍵, 位置)
    for key in ("vo3", "vo2", "vo1", "go", "start"):
        pk, _sc = xcorr_peaks(ref, P[key], sr, 1, 0.5)
        inst.append((key, key, pk[0]))
    tk, _sc = xcorr_peaks(ref, P["tick"], sr, 3, 0.6)
    for i, p in enumerate(tk):
        inst.append(("tick%d" % (3 - i), "tick", p))
    n = len(ref)
    # 位置を ±3 ms で 1 つずつ詰め直す（ほかを止めて、残りが一番小さい所）
    win = int(0.003 * sr)
    for _round in range(2):
        for k in range(len(inst)):
            best = None
            for d in range(-win, win + 1):
                cand = list(inst)
                cand[k] = (inst[k][0], inst[k][1], inst[k][2] + d)
                g, rss, _ = solve(ref, [place(P[c[1]], c[2], n) for c in cand])
                if best is None or rss < best[0]:
                    best = (rss, cand)
            inst = best[1]
    g, rss, res = solve(ref, [place(P[c[1]], c[2], n) for c in inst])
    e = float(np.dot(ref, ref))
    print("[CUE-REF] %s（%.3f〜%.3f 秒・%d Hz）｜ 残り %.1f dB（見本の大きさに対して）" % (os.path.basename(path), t0, t1, sr, 10 * np.log10(max(rss, 1e-20) / e)))
    base = dict((c[0], (c[2], gg)) for c, gg in zip(inst, g))
    v3 = base["vo3"][0]
    print("| 部品 | 位置（秒・見本の頭から）| 3 の声から（ms）| 倍率 | 倍率 dB |")
    print("|---|---:|---:|---:|---:|")
    for c, gg in sorted(zip(inst, g), key=lambda z: z[0][2]):
        print("| %s | %.4f | %+.1f | %.3f | %+.2f |" % (c[0], (c[2]) / sr + t0, 1000.0 * (c[2] - v3) / sr, gg, 20 * np.log10(abs(gg)) if gg != 0 else -120))
    # 比（声に対して）
    def gdb(k):
        return 20 * np.log10(abs(base[k][1]))
    print("[CUE-REF] 秒読みの音 − その秒の声: 3 %+.2f・2 %+.2f・1 %+.2f dB ｜ 0 の合図 − 声（3 つの平均）%+.2f dB ｜ 開始の声 − 声（3 つの平均）%+.2f dB" % (
        gdb("tick3") - gdb("vo3"), gdb("tick2") - gdb("vo2"), gdb("tick1") - gdb("vo1"), gdb("go") - (gdb("vo3") + gdb("vo2") + gdb("vo1")) / 3, gdb("start") - (gdb("vo3") + gdb("vo2") + gdb("vo1")) / 3))
    print("[CUE-REF] 間: 3 → 2 %.1f ms・2 → 1 %.1f ms・1 → 0 の合図 %.1f ms・0 の合図 → 開始の声 %.1f ms ｜ 秒読みの音 − その秒の声: %+.1f・%+.1f・%+.1f ms" % (
        1000.0 * (base["vo2"][0] - base["vo3"][0]) / sr, 1000.0 * (base["vo1"][0] - base["vo2"][0]) / sr, 1000.0 * (base["go"][0] - base["vo1"][0]) / sr,
        1000.0 * (base["start"][0] - base["go"][0]) / sr, 1000.0 * (base["tick3"][0] - base["vo3"][0]) / sr, 1000.0 * (base["tick2"][0] - base["vo2"][0]) / sr,
        1000.0 * (base["tick1"][0] - base["vo1"][0]) / sr))


if __name__ == "__main__":
    main()
