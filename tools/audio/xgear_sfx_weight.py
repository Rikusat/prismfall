# -*- coding: utf-8 -*-
"""音の「重さ・迫力」を数にする（音の第 2 段・docs/78 §5z-4・Ric 2026-11-28「まだおもちゃの音であり迫力が足りない」）。

第 1 段の基準（tools/look/beta/sfx/CRITERIA.md）は守りの項目（刺さらない・揃う・埋もれない）だけだった = 重さを測る数が 1 つも無い。
この道具は 1 つの WAV から次を測る（全部 時間の領域 = 短い音でも帯の力を数え落とさない。第 1 段の「Welch の窓の端」の轍を踏まない）:

  低音の量   sub = 40〜120 Hz / body = 120〜300 Hz の帯の「打撃の強さ」= 帯を通した波の 50 ms の RMS の最大（dBFS）と、帯の力の割合（%）。
             sub+body = 300 Hz より下の 50 ms の RMS の最大（dBFS）= 「腹に来る」の主な数。
  頭の打撃   rise_ms = 包絡が最大の 10% → 90% に上がる時間 / peak_db = 真の最大でない標本の最大（dBFS）/ punch_db = 10 ms の RMS の最大（dBFS）/
             crest_db = 最大 ÷ 鳴っている所の RMS / front_pct = 頭の 30 ms に入る力の割合。
  層と帯域   bands20 = 8 つのオクターブ帯（63 Hz〜8 kHz）のうち、いちばん強い帯の −20 dB の内に居る帯の数（広がり）/ layers = 設計の層の数（設計から）。
  余韻と響き t20_ms・t40_ms = 最大から 20・40 dB 下がるまで / tail_pct = 最大の 80 ms 後より後ろの力の割合。
  純音っぽさ pure = STFT の各コマで、いちばん強い山の ±6% に入る力の割合（力の重みつき平均・1 = 正弦波・0 = 雑音）/
             sweep_oct = いちばん強い山の周波数が、頭から尻へ何オクターブ下がったか（正 = 下降 =「ピュン」）/ flat = スペクトルの平らさ。
             toy = pure ≥ 0.45 かつ sweep_oct ≥ 0.5（下降する純音 = おもちゃのレーザーの形）。
  小さなスピーカー small_drop = 180 Hz の高域通過を掛けた後の K 重みの大きさ − 元（0 に近い = 小さなスピーカーでも残る）/
             harm_db = 180〜600 Hz の力 ÷ 40〜180 Hz の力（dB・大きい = 低音の倍音が在る = 小さなスピーカーでも重く聞こえる）。
  連射       --train RATE = その速さで 3 秒並べ（揺らし pitch ±% ・vol ±dB）、300 Hz より下の 10 ms の RMS の流れの「谷の深さ」（山 − 谷・dB = 1 発ずつの山がつぶれない）と
             「谷の底」（発と発の間に残る低音の段・dBFS = 低音が溜まって濁らない）。🔴 「溜まり = 並べた RMS ÷ 1 発の力の和」は試して捨てた（力は重ならず足し算 = 何を並べても 0 dB = 何も見分けない）。

使い方:
  py -3 -X utf8 tools/audio/xgear_sfx_weight.py --selftest
  py -3 -X utf8 tools/audio/xgear_sfx_weight.py a.wav b.wav … [--csv out.csv] [--md out.md] [--norm-lufs -20]
  py -3 -X utf8 tools/audio/xgear_sfx_weight.py --set new --names shot_assault,hit_dealt [--md …]   （set = new / old / new2 = assets/audio/cc/<set>/）
  --norm-lufs X = 測る前に K 重みの大きさを X へ合わせる（音量の差を除いて形だけ比べる）。付けない = ファイルのままの段。
"""
import argparse
import json
import math
import os
import sys

import numpy as np
import soundfile as sf
from scipy.signal import butter, sosfiltfilt, stft

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, HERE)
from xgear_sfx_measure import kweight  # noqa: E402

for _s in (sys.stdout, sys.stderr):
    try:
        _s.reconfigure(encoding="utf-8", errors="replace")
    except Exception:  # noqa: BLE001
        pass

SIL = 10 ** (-60 / 20)
OCT = [63, 125, 250, 500, 1000, 2000, 4000, 8000]


def db(x):
    return 20 * math.log10(max(float(x), 1e-12))


def db10(x):
    return 10 * math.log10(max(float(x), 1e-20))


def band(y, fs, lo, hi):
    """時間の領域で帯を通す（零位相・前後に 0.25 秒の 0 = 短い音の端で数え落とさない）。"""
    pad = int(0.25 * fs)
    z = np.concatenate([np.zeros(pad), y, np.zeros(pad)])
    if lo and hi:
        sos = butter(4, [lo, hi], btype="band", fs=fs, output="sos")
    elif lo:
        sos = butter(4, lo, btype="high", fs=fs, output="sos")
    else:
        sos = butter(4, hi, btype="low", fs=fs, output="sos")
    return sosfiltfilt(sos, z)   # 長さ = len(y) + 2 pad（力は端まで数える）


def rms_max(z, fs, win_s):
    n = max(1, int(win_s * fs))
    c = np.concatenate([[0.0], np.cumsum(z * z)])
    if len(z) <= n:
        return math.sqrt(float(c[-1]) / n)
    return math.sqrt(float((c[n:] - c[:-n]).max()) / n)


def rms_flow(z, fs, win_s=0.010):
    n = max(1, int(win_s * fs))
    k = len(z) // n
    if k == 0:
        return np.array([math.sqrt(float(np.mean(z * z)))])
    return np.sqrt(np.mean(z[: k * n].reshape(k, n) ** 2, axis=1))


def lufs_k(y, fs):
    ab = np.abs(y)
    on = np.nonzero(ab >= SIL)[0]
    if len(on) == 0:
        return -120.0
    seg = kweight(y, fs)[on[0]:on[-1] + 1]
    return -0.691 + db10(np.mean(seg ** 2))


def measure(y, fs, name=""):
    R = {"name": name}
    ab = np.abs(y)
    on = np.nonzero(ab >= SIL)[0]
    if len(on) == 0:
        return dict(R, silent=1)
    a, b = int(on[0]), int(on[-1]) + 1
    act = y[a:b]
    R["dur_ms"] = 1000.0 * len(act) / fs
    R["lufs"] = lufs_k(y, fs)
    R["peak_db"] = db(ab.max())
    tot = float(np.sum(y * y))
    # ---- 低音 ----
    zs, zb, zl = band(y, fs, 40, 120), band(y, fs, 120, 300), band(y, fs, None, 300)
    R["sub_db"] = db(rms_max(zs, fs, 0.050))
    R["body_db"] = db(rms_max(zb, fs, 0.050))
    R["low_db"] = db(rms_max(zl, fs, 0.050))
    R["sub_pct"] = 100.0 * float(np.sum(zs * zs)) / max(tot, 1e-20)
    R["body_pct"] = 100.0 * float(np.sum(zb * zb)) / max(tot, 1e-20)
    R["low_pct"] = 100.0 * float(np.sum(zl * zl)) / max(tot, 1e-20)
    # ---- 頭の打撃 ----
    n1 = max(1, int(0.001 * fs))
    env = np.sqrt(np.convolve(act * act, np.ones(n1) / n1, mode="same"))
    pk = int(np.argmax(env))
    pv = float(env[pk])
    i10 = int(np.argmax(env[: pk + 1] >= 0.1 * pv))
    i90 = int(np.argmax(env[: pk + 1] >= 0.9 * pv))
    R["rise_ms"] = 1000.0 * (i90 - i10) / fs
    R["peak_at_ms"] = 1000.0 * pk / fs
    R["punch_db"] = db(rms_max(act, fs, 0.010))
    R["crest_db"] = R["peak_db"] - db(math.sqrt(float(np.mean(act * act))))
    R["front_pct"] = 100.0 * float(np.sum(act[: int(0.030 * fs)] ** 2)) / max(float(np.sum(act * act)), 1e-20)
    # ---- 層と帯域 ----
    be = []
    for f0 in OCT:
        zz = band(y, fs, f0 / math.sqrt(2), min(f0 * math.sqrt(2), fs / 2 - 100))
        be.append(db10(np.sum(zz * zz)))
    R["bands20"] = int(sum(1 for v in be if v >= max(be) - 20.0))
    R["band_top_hz"] = OCT[int(np.argmax(be))]
    R["oct_db"] = [round(v - max(be), 1) for v in be]
    R["oct63_db"], R["oct125_db"] = R["oct_db"][0], R["oct_db"][1]
    # ---- 余韻 ----
    fl = rms_flow(act, fs, 0.010)
    pf = int(np.argmax(fl))
    fdb = 20 * np.log10(np.maximum(fl, 1e-12))

    def tdown(d):
        after = np.nonzero(fdb[pf:] <= fdb[pf] - d)[0]
        return 10.0 * (after[0] if len(after) else (len(fl) - pf))
    R["t20_ms"] = float(tdown(20))
    R["t40_ms"] = float(tdown(40))
    # 低音の尾（300 Hz より下の 10 ms の流れが最大から 20 dB 下がるまで）= 連射で低音が溜まらないための数
    pad0 = int(0.25 * fs)
    lfl = 20 * np.log10(np.maximum(rms_flow(zl[pad0 + a: pad0 + b + int(0.2 * fs)], fs, 0.010), 1e-12))
    lp = int(np.argmax(lfl))
    la = np.nonzero(lfl[lp:] <= lfl[lp] - 20.0)[0]
    R["low_t20_ms"] = 10.0 * (float(la[0]) if len(la) else float(len(lfl) - lp))
    zt = band(y, fs, 2000, None)
    R["bright_pct"] = 100.0 * float(np.sum(zt * zt)) / max(tot, 1e-20)
    k80 = min(len(act), pk + int(0.080 * fs))
    R["tail_pct"] = 100.0 * float(np.sum(act[k80:] ** 2)) / max(float(np.sum(act * act)), 1e-20)
    # ---- 純音っぽさ ----
    nper = 1024
    f, t, Z = stft(np.concatenate([np.zeros(nper // 2), act, np.zeros(nper // 2)]), fs=fs, nperseg=nper, noverlap=nper - 256, window="hann", boundary=None, padded=False)
    P = np.abs(Z) ** 2
    keep = (f >= 60) & (f <= 10000)
    P, f2 = P[keep], f[keep]
    fe = P.sum(axis=0)
    good = fe >= fe.max() * 10 ** (-25 / 10)
    shares, doms, wts = [], [], []
    for j in np.nonzero(good)[0]:
        col = P[:, j]
        i = int(np.argmax(col))
        f0 = f2[i]
        m = (f2 >= f0 / 1.06) & (f2 <= f0 * 1.06)
        shares.append(float(col[m].sum() / max(col.sum(), 1e-30)))
        doms.append(f0)
        wts.append(float(col.sum()))
    wts = np.array(wts)
    R["pure"] = float(np.sum(np.array(shares) * wts) / max(wts.sum(), 1e-30)) if len(wts) else 0.0
    if len(doms) >= 4:
        q = max(1, len(doms) // 4)
        R["sweep_oct"] = float(math.log2(max(np.median(doms[:q]), 1.0) / max(np.median(doms[-q:]), 1.0)))
    else:
        R["sweep_oct"] = 0.0
    Pm = P.mean(axis=1) + 1e-30
    R["flat"] = float(np.exp(np.mean(np.log(Pm))) / np.mean(Pm))
    R["toy"] = int(R["pure"] >= 0.45 and R["sweep_oct"] >= 0.5)
    # ---- 小さなスピーカー ----
    zh = band(y, fs, 180, None)
    pad = int(0.25 * fs)
    R["small_drop"] = lufs_k(zh[pad:pad + len(y)], fs) - R["lufs"]
    e_lo = float(np.sum(band(y, fs, 40, 180) ** 2))
    e_hm = float(np.sum(band(y, fs, 180, 600) ** 2))
    R["harm_db"] = db10(e_hm / max(e_lo, 1e-20))
    return R


def pitch_shift(y, pct):
    """UE の音の高さの倍率と同じ = 速さを変える（長さも変わる）。"""
    k = 1.0 + pct / 100.0
    n = max(8, int(round(len(y) / k)))
    return np.interp(np.linspace(0, len(y) - 1, n), np.arange(len(y)), y)


def train(y, fs, rate, pitch_pct=4.0, vol_db=1.0, sec=3.0, seed=7):
    """連射の 3 秒（UE の揺らしと同じ形 = 1 発ごとに高さ ±pitch_pct%・音量 ±vol_db を一様に）。返り = (波, 測った数)"""
    rng = np.random.default_rng(seed)
    sec = max(sec, 5.0 / rate)   # 遅い連射（1 発/秒）でも 5 発は並べる（3 秒では谷が 1 つも測れなかった = ディフェンダー・オペレーター）
    out = np.zeros(int((sec + 1.5) * fs))
    n = int(sec * rate)
    for i in range(n):
        z = pitch_shift(y, rng.uniform(-pitch_pct, pitch_pct)) * 10 ** (rng.uniform(-vol_db, vol_db) / 20)
        s = int(i / rate * fs)
        out[s:s + len(z)] += z[: len(out) - s]
    pad = int(0.25 * fs)
    low = band(out, fs, None, 300)[pad:pad + len(out)]
    fl = 20 * np.log10(np.maximum(rms_flow(low, fs, 0.010), 1e-4))   # 床 −80 dBFS（無音の谷で数が飛ばない）
    per = 100.0 / rate   # 1 発の間（10 ms のコマ）
    depths, troughs = [], []
    for i in range(1, n - 1):
        seg = fl[int(i * per): int((i + 1) * per) + 1]
        if len(seg) >= 3:
            depths.append(float(seg.max() - seg.min()))
            troughs.append(float(seg.min()))
    one = np.zeros_like(out)
    one[: len(y)] = y
    low1 = band(one, fs, None, 300)[pad:pad + len(one)]
    kper = max(1, int(round(rate)))                       # 最後の k 発ぶんの窓（k = 1 秒に入る発数・遅い連射は 1 発ぶん）
    w0, w1 = int((n - kper) / rate * fs), int(n / rate * fs)
    last = math.sqrt(float(np.mean(low[w0:w1] ** 2)))
    # 1 発だけを同じ速さで並べた時の「重ならない」見込み = 1 発の力 × 発数 ÷ 窓
    exp_ = math.sqrt(float(np.sum(low1 ** 2)) * rate / fs)
    T = {"train_depth_db": float(np.median(depths)) if depths else 0.0, "train_trough_db": float(np.median(troughs)) if troughs else -80.0,
         "train_lufs": lufs_k(out, fs), "train_low_db": db(last), "train_peak_db": db(np.abs(out).max())}
    return out, T


def load(p, norm=None):
    y, fs = sf.read(p, dtype="float64", always_2d=True)
    y = y.mean(axis=1)
    if norm is not None:
        cur = lufs_k(y, fs)
        if cur > -119:
            y = y * 10 ** ((norm - cur) / 20)
    return y, fs


COLS = [("dur_ms", "長さ ms", "%.0f"), ("lufs", "大きさ LUFS", "%.1f"), ("peak_db", "最大 dB", "%.1f"), ("low_db", "<300 打撃 dB", "%.1f"), ("sub_db", "40-120 打撃 dB", "%.1f"),
        ("body_db", "120-300 打撃 dB", "%.1f"), ("low_pct", "<300 %", "%.0f"), ("rise_ms", "立ち上がり ms", "%.1f"), ("punch_db", "頭 10ms dB", "%.1f"), ("crest_db", "山 ÷ 平均 dB", "%.1f"),
        ("front_pct", "頭 30ms %", "%.0f"), ("bands20", "帯の数", "%d"), ("t20_ms", "−20dB ms", "%.0f"), ("low_t20_ms", "低音の尾 ms", "%.0f"), ("tail_pct", "尾 %", "%.0f"), ("bright_pct", ">2k %", "%.0f"), ("oct63_db", "63Hz 帯 dB", "%.0f"), ("oct125_db", "125Hz 帯 dB", "%.0f"), ("pure", "純音", "%.2f"), ("sweep_oct", "下降 oct", "%.2f"),
        ("flat", "平らさ", "%.2f"), ("toy", "おもちゃ形", "%d"), ("small_drop", "小スピーカー dB", "%.1f"), ("harm_db", "倍音 dB", "%.1f")]
TCOLS = [("train_depth_db", "連射 谷の深さ dB", "%.1f"), ("train_trough_db", "連射 谷の底 dBFS", "%.1f"), ("train_lufs", "連射 LUFS", "%.1f")]


def table(rows, with_train):
    cols = COLS + (TCOLS if with_train else [])
    out = ["| 音 | " + " | ".join(c[1] for c in cols) + " |", "|---|" + "---:|" * len(cols)]
    for r in rows:
        out.append("| `%s` | " % r["name"] + " | ".join((c[2] % r[c[0]]) if c[0] in r else "—" for c in cols) + " |")
    return "\n".join(out)


def selftest():
    fs = 44100
    ok = True

    def chk(name, got, lo, hi):
        nonlocal ok
        g = lo <= got <= hi
        ok = ok and g
        print("  %s %s: %.3f（線 %.3f〜%.3f）" % ("✅" if g else "❌", name, got, lo, hi))
    t = np.arange(int(0.1 * fs)) / fs
    w = np.hanning(len(t))
    # ① 60 Hz の 100 ms の打ち（振幅 0.5）= sub の帯に力のほぼ全部・low_db は窓つき正弦の 50 ms の RMS の最大に近い
    y = 0.5 * np.sin(2 * math.pi * 60 * t) * w
    r = measure(y, fs, "60Hz")
    chk("60 Hz の打ち: 40〜120 Hz の割合 %", r["sub_pct"], 85, 100.5)
    chk("60 Hz の打ち: 40〜120 Hz の打撃 dBFS（解析 = −11.6）", r["sub_db"], -13.0, -10.5)
    chk("60 Hz の打ち: 小さなスピーカーの落ち dB（大きく落ちる）", r["small_drop"], -200, -10)
    # ② 白い雑音 0.5 秒: 帯の割合 = 帯の幅 ÷ 22050
    rng = np.random.default_rng(1)
    n = rng.standard_normal(int(0.5 * fs)) * 0.1
    r = measure(n, fs, "noise")
    chk("白い雑音: 40〜120 Hz の割合 %（解析 0.36）", r["sub_pct"], 0.2, 0.6)
    chk("白い雑音: 300 Hz より下の割合 %（解析 1.36）", r["low_pct"], 0.9, 1.9)
    chk("白い雑音: 純音っぽさ（低い）", r["pure"], 0.0, 0.2)
    chk("白い雑音: 帯の数（8 つとも −20 dB の内）", r["bands20"], 6, 8)
    # ③ 下降する正弦波（2 kHz → 500 Hz・120 ms）= おもちゃのレーザーの形
    tt = np.arange(int(0.12 * fs)) / fs
    fr = 2000 * (0.25) ** (tt / tt[-1])
    y = 0.4 * np.sin(2 * math.pi * np.cumsum(fr) / fs) * np.exp(-tt * 18)
    r = measure(y, fs, "pew")
    chk("下降する正弦波: 純音っぽさ（高い）", r["pure"], 0.45, 1.0)
    chk("下降する正弦波: 下降 oct（2 = 2 kHz → 500 Hz・重みで頭寄り）", r["sweep_oct"], 0.5, 2.2)
    chk("下降する正弦波: おもちゃの形", r["toy"], 1, 1)
    chk("下降する正弦波: 帯の数（狭い）", r["bands20"], 1, 3)
    # ④ 低い打撃（80 Hz の減衰 + 雑音の頭 + 高い鳴り）= 重い形 → おもちゃの形でない・帯が広い
    tt = np.arange(int(0.25 * fs)) / fs
    y = 0.6 * np.sin(2 * math.pi * 80 * tt) * np.exp(-tt * 20) + 0.3 * rng.standard_normal(len(tt)) * np.exp(-tt * 120) + 0.1 * np.sin(2 * math.pi * 3100 * tt) * np.exp(-tt * 30)
    r = measure(y, fs, "thump")
    chk("重い打撃: おもちゃの形でない", r["toy"], 0, 0)
    chk("重い打撃: 300 Hz より下の打撃 dBFS", r["low_db"], -16, -6)
    chk("重い打撃: 帯の数（下降する正弦波より広い）", r["bands20"], 4, 8)
    # ⑤ 連射: 短い打ち（谷が深い）↔ 尾の長い低音（谷が浅い・溜まる）
    short = 0.6 * np.sin(2 * math.pi * 80 * tt[: int(0.06 * fs)]) * np.hanning(int(0.06 * fs))
    long_ = 0.6 * np.sin(2 * math.pi * 80 * tt) * np.exp(-tt * 6)
    _, a = train(short, fs, 8.0, 0, 0)
    _, b = train(long_, fs, 8.0, 0, 0)
    chk("連射: 短い打ちの谷の深さ dB（深い）", a["train_depth_db"], 12, 80)
    chk("連射: 尾の長い低音の谷の深さ dB（浅い）", b["train_depth_db"], 0, 8)
    print("selftest: %s" % ("✅" if ok else "❌"))
    return 0 if ok else 1


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("wavs", nargs="*")
    ap.add_argument("--selftest", action="store_true")
    ap.add_argument("--set", default="")
    ap.add_argument("--names", default="")
    ap.add_argument("--norm-lufs", type=float, default=None)
    ap.add_argument("--train", default="", help="name=rate,… か 1 つの数（全部に）")
    ap.add_argument("--csv", default="")
    ap.add_argument("--md", default="")
    ap.add_argument("--json", default="")
    ap.add_argument("--title", default="")
    a = ap.parse_args()
    if a.selftest:
        return selftest()
    files = [(os.path.splitext(os.path.basename(w))[0], w) for w in a.wavs]
    if a.set:
        d = os.path.join(ROOT, "assets", "audio", "cc", a.set)
        names = [n for n in a.names.split(",") if n] or sorted(os.path.splitext(x)[0] for x in os.listdir(d) if x.endswith(".wav"))
        files += [(n, os.path.join(d, n + ".wav")) for n in names]
    rates = {}
    if a.train:
        for part in a.train.split(","):
            if "=" in part:
                k, v = part.split("=")
                rates[k] = float(v)
            else:
                rates["*"] = float(part)
    rows = []
    for name, p in files:
        if not os.path.isfile(p):
            print("🔴 無い: %s" % p)
            return 1
        y, fs = load(p, a.norm_lufs)
        r = measure(y, fs, name)
        rt = rates.get(name, rates.get("*"))
        if rt:
            _, T = train(y, fs, rt)
            r.update(T)
        rows.append(r)
    txt = ("## %s\n\n" % a.title if a.title else "") + table(rows, bool(rates)) + "\n"
    print(txt)
    if a.md:
        open(a.md, "w", encoding="utf-8").write(txt)
    if a.json:
        json.dump(rows, open(a.json, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    if a.csv:
        import csv
        keys = [c[0] for c in COLS + TCOLS]
        with open(a.csv, "w", newline="", encoding="utf-8") as fh:
            wr = csv.writer(fh)
            wr.writerow(["name"] + keys)
            for r in rows:
                wr.writerow([r["name"]] + [r.get(k, "") for k in keys])
    return 0


if __name__ == "__main__":
    sys.exit(main())
