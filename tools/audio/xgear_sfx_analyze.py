# -*- coding: utf-8 -*-
"""SFX の基準（tools/look/beta/sfx/CRITERIA.md の C1〜C9）を機械で測り、批評役に渡す材料を作る。

  py -3 -X utf8 tools/audio/xgear_sfx_analyze.py --round r1 [--events EVENTS.tsv] [--seed 1]
出力（tools/look/beta/sfx/<round>/）:
  metrics.csv / criteria.md   = 音ごとの数と、基準ごとの不合格（名前つき = CC 用）
  packet/                     = 🔴 批評役に渡す物（目隠し = 無作為の番号・CC の説明なし・陰性対照を混ぜる）
     sheet_NN.png / metrics.md / events.md / groups.md / repeats.md / match.md（あれば）/ CRITERIA.md
  key.json                    = 番号 → 名前・どれが陰性対照か（🔴 批評役に渡さない）
  control_check.md            = 機械が陰性対照を落とせたか（道具の陽性対照）
"""
import argparse
import csv
import hashlib
import json
import math
import os
import random
import shutil
import sys

import numpy as np
import soundfile as sf
from PIL import Image, ImageDraw, ImageFont
from scipy.signal import resample_poly, welch, stft, butter, sosfilt, iirpeak

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, HERE)
from xgear_sfx_measure import kweight, lufs_integrated, SIL  # noqa: E402

SPECS = os.path.join(ROOT, "data", "audio", "cc_sfx_specs.json")
NEW = os.path.join(ROOT, "assets", "audio", "cc", "new")
OUTROOT = os.path.join(ROOT, "tools", "look", "beta", "sfx")
CRIT = os.path.join(OUTROOT, "CRITERIA.md")
REFLOOK = os.path.join(ROOT, "data", "audio", "cc_sfx_reflook.json")


def load_reflook():
    d = json.load(open(REFLOOK, encoding="utf-8"))
    m = {}
    for k, ns in d["map"].items():
        for n in ns:
            m[n] = k
    return d, m

# ---- C1 の種類（CRITERIA.md C1 の目安）----
HIT = {"hit_dealt", "hit_taken"}
SHOT = {"shot_assault", "shot_defender", "shot_support", "shot_operator", "shot_jammer", "decoy_shot"}
ULT = {"impact", "anchor_field", "recovery_field", "ray_warn", "ray_land", "mirage"}
HUD = {"confirm", "ui_back", "ui_move", "ui_tick", "ui_open", "ui_deny"}
CLASS_RANGE = {"hit": (80, 150), "shot": (100, 180), "skill": (300, 600), "ult": (600, 1200), "hud": (30, 200), "cue": (120, 1500)}
C1_JA = {"hit": "当たりの手応え 80〜150 ms（≤ 30）", "shot": "発砲 100〜180 ms（≤ 30）", "skill": "技の発動 300〜600 ms（≤ 80）", "ult": "大技 600〜1,200 ms（≤ 80）", "hud": "HUD 30〜200 ms（≤ 30）", "cue": "知らせ 120〜1,500 ms（≤ 30）"}   # 出来事の表に書く（第 4 ラウンドの批評 B・A = どの音がどの目安で読まれるか）
IMPORTANT = json.load(open(SPECS, encoding="utf-8"))["important"]   # 大事な音（基準 C7）= 設計の根の一覧（単一の真実源）
COMMON = sorted(SHOT - {"decoy_shot"}) + ["hit_dealt", "rush", "armor_break", "wall_push", "canopy", "beam_repair", "beam_stun", "scan", "drone", "decoy_out", "jam_pulse"]
SETS = {
    "主射撃 5": ["shot_assault", "shot_defender", "shot_support", "shot_operator", "shot_jammer"],
    "技 15": ["rush", "armor_break", "impact", "wall_push", "canopy", "anchor_field", "beam_repair", "beam_stun", "recovery_field",
              "scan", "drone", "ray_warn", "decoy_out", "jam_pulse", "mirage"],
    "右クリック 5": ["scope_in", "barrier_on", "road", "fly_up", "cloak_on"],
    "自機の状態 6": ["stunned", "sealed", "slowed", "armor_broken", "tracked", "fly_low"],
}
FAMILY = {frozenset(("decoy_shot", "shot_jammer"))}
LANG_JA = {"crystal": "結晶 = 澄んだ硬い響き", "energy": "光とエネルギー = 柔らかい唸りと伸び", "stone": "石と橋 = 重く低い",
           "hud": "HUD = 短く小さく澄む", "none": "（言葉なし）"}


def c1_class(s):
    n = s["name"]
    if n in HIT: return "hit"
    if n in SHOT: return "shot"
    if n in ULT: return "ult"
    if n in HUD: return "hud"
    if s["group"] in ("skill", "alt", "move", "state") and int(s.get("cat", 0)) == 0: return "skill"
    return "cue"


def load(p):
    y, fs = sf.read(p, dtype="float64", always_2d=True)
    return y.mean(axis=1), fs


def db(x):
    return 20.0 * math.log10(max(float(x), 1e-12))


def env_db(seg, fs, ms):
    h = max(1, int(fs * ms / 1000))
    n = len(seg) // h
    if n == 0:
        return np.array([db(np.sqrt(np.mean(seg ** 2)) if len(seg) else 0)])
    e = np.sqrt(np.mean(seg[: n * h].reshape(n, h) ** 2, axis=1))
    return 20 * np.log10(np.maximum(e, 1e-9))


def mel_fb(fs, nfft, nb=64, f0=50.0, f1=16000.0):
    def hz2m(f): return 2595 * np.log10(1 + f / 700)
    def m2hz(m): return 700 * (10 ** (m / 2595) - 1)
    pts = m2hz(np.linspace(hz2m(f0), hz2m(min(f1, fs / 2 - 1)), nb + 2))
    bins = np.fft.rfftfreq(nfft, 1 / fs)
    fb = np.zeros((nb, len(bins)))
    for i in range(nb):
        l, c, r = pts[i], pts[i + 1], pts[i + 2]
        fb[i] = np.clip(np.minimum((bins - l) / (c - l + 1e-9), (r - bins) / (r - c + 1e-9)), 0, None)
    return fb


def metrics(y, fs, loop=False):
    ab = np.abs(y)
    on = np.nonzero(ab >= SIL)[0]
    r = {"len_file_ms": 1000 * len(y) / fs}
    if len(on) == 0:
        r.update({"audible_ms": 0.0, "silent": True})
        return r
    i0, i1 = (0, len(y)) if loop else (int(on[0]), int(on[-1]) + 1)
    seg = y[i0:i1]
    e1 = env_db(seg, fs, 1)
    e10 = env_db(seg, fs, 10)
    pk1 = float(e1.max())
    att = int(np.argmax(e1 >= pk1 - 6.0))
    lin10 = 10 ** (e10 / 10)
    pki = int(np.argmax(e10))
    att10 = 10.0 * int(np.argmax(e10 >= float(e10.max()) - 6.0))   # 参考（第 3 ラウンドの批評 A の提案）= 10 ms の大きさで最大の −6 dB に届くまで（頭に小さな一打があっても本体の遅れが見える）。🔴 基準 C2 の線は 1 ms のまま（変えない）
    sus = float(lin10[pki + 1:].sum() / max(lin10.sum(), 1e-20))
    if loop:
        sus = 1.0   # 🔴 ループは輪で鳴り続ける = 伸び 100%（前は 1 周のファイルの中の最大の位置で 33〜43% と出ていた = 計器の作り物・第 2 ラウンドの前に CC が直した）
    f, P = welch_padded(seg, fs, loop)
    tot = float(P[(f >= 20)].sum()) + 1e-20
    band = lambda a, b: float(P[(f >= a) & (f < b)].sum()) / tot
    cen = float((f * P)[(f >= 20)].sum() / tot)
    flat = band_flatness(seg, fs)
    if loop:
        lk = lufs_integrated(kweight(np.concatenate([y, y]), fs), fs)
    else:
        lk = -0.691 + 10 * math.log10(max(float(np.mean(kweight(y, fs)[i0:i1] ** 2)), 1e-20))
    # 参考（第 4 ラウンドの批評 B の提案）= 最大の 400 ms の大きさ（K 重み・100 ms ずつずらす）= 前打ちのある音の「本体だけ」の大きさ。🔴 基準 C3 の線は鳴っている所の全体のまま（変えない）
    kw = kweight(y, fs)[i0:i1]
    w4 = int(0.4 * fs)
    if len(kw) <= w4:
        lk400 = -0.691 + 10 * math.log10(max(float(np.mean(kw ** 2)), 1e-20)) if len(kw) else None
    else:
        lk400 = max(-0.691 + 10 * math.log10(max(float(np.mean(kw[s_:s_ + w4] ** 2)), 1e-20)) for s_ in range(0, len(kw) - w4 + 1, int(0.1 * fs)))
    seam = None
    if loop:
        jump = abs(y[0] - y[-1])
        seam = jump / (float(np.median(np.abs(np.diff(y)))) + 1e-12)
    r.update({
        "lead_ms": 1000 * i0 / fs, "audible_ms": 1000 * (i1 - i0) / fs, "attack_ms": float(att), "attack10_ms": att10, "lufs400": lk400, "peak_ms": 10.0 * pki,
        "sustain": sus, "lufs": lk, "tpeak": db(np.abs(resample_poly(y, 4, 1)).max()),
        "lo": band(20, 250), "mid": band(250, 2000), "harsh": band(2000, 5000), "hi": band(5000, fs / 2 + 1),
        "centroid": cen, "flat": flat, "tail_db": db(ab[-max(1, int(0.002 * fs)):].max()), "clip": int(np.sum(ab >= 0.999)),
        "seam": seam,
    })
    return r


def welch_padded(seg, fs, loop=False):
    """🔴 帯の割合・重心の力のスペクトル（第 4 ラウンドの批評 B の問いから CC が直した）。
    前の作り = 鳴っている所を窓 2,048 の Welch にそのまま渡していた = 最初の窓の端（Hann の 0）に音の頭が来て、短い音ほど頭（明るい・刺さる成分）をほぼ 0 の重みで数えていた。
    例 = 制圧の刻み 119 ms: 1 発 刺さる帯 13.9%・同じ音を 1 秒ごとに 3 つ並べた物 34.6%（窓 256 なら両方 40% 前後）。
    直し = 前後に半窓の 0 を足す（どの標本も、どこかの窓の真ん中近くで数えられる）。ループは輪のまま（2 周つないだ物）。陰性対照 = --selftest（1 発 と 3 連 が一致）。"""
    nps = min(2048, max(256, len(seg)))
    if loop:
        x = np.concatenate([seg, seg])
    else:
        x = np.concatenate([np.zeros(nps // 2), seg, np.zeros(nps // 2)])
    return welch(x, fs=fs, nperseg=nps)


def band_flatness(seg, fs):
    """🔴 平らさ（0 = 澄んだ音 / 1 = 雑音）= 1/3 オクターブの帯ごとの平らさ（幾何平均 ÷ 算術平均）を力で重み付け。
    第 1 ラウンドの批評 C の指摘で直した: 前の作り（50 Hz〜16 kHz を 1 本で測る）は周波数の傾きに引っ張られ、82 音とも 0.00〜0.12 = 線（0.35・0.40）が一度も働かない計器だった。
    陽性対照 = 白い雑音・ピンクの雑音 ≈ 0.5 / 陰性対照 = 正弦波 ≈ 0（--selftest）。"""
    seg = np.concatenate([np.zeros(1024), seg, np.zeros(1024)])   # 頭と尻も窓の真ん中で数える（welch_padded と同じ理由・0 の枠は力 0 = 重み 0）
    _, _, Z = stft(seg, fs=fs, nperseg=2048, noverlap=1536)
    Pw = np.abs(Z) ** 2 + 1e-20
    fz = np.fft.rfftfreq(2048, 1 / fs)
    edges = 100.0 * 2 ** (np.arange(0, 22) / 3.0)
    edges = edges[edges < min(12000.0, fs / 2)]
    num = den = 0.0
    for lo, hi in zip(edges[:-1], edges[1:]):
        m = (fz >= lo) & (fz < hi)
        if m.sum() < 3:
            continue
        B = Pw[m]
        fb = np.exp(np.mean(np.log(B), axis=0)) / np.mean(B, axis=0)
        eb = np.sum(B, axis=0)
        num += float(np.sum(fb * eb))
        den += float(np.sum(eb))
    return num / den if den > 0 else 0.0


def selftest():
    fs = 44100
    rng = np.random.default_rng(3)
    w = rng.standard_normal(fs)
    pk = np.cumsum(rng.standard_normal(fs))
    pk = pk - np.convolve(pk, np.ones(512) / 512, mode="same")
    s = np.sin(2 * np.pi * 1000 * np.arange(fs) / fs)
    h = sum(np.sin(2 * np.pi * 440 * k * np.arange(fs) / fs) / k for k in range(1, 8))
    vals = {"白い雑音": band_flatness(w, fs), "低い方に傾いた雑音": band_flatness(pk, fs), "正弦波 1 kHz": band_flatness(s, fs), "倍音つきの音 440 Hz": band_flatness(h, fs)}
    ok = vals["白い雑音"] > 0.4 and vals["低い方に傾いた雑音"] > 0.4 and vals["正弦波 1 kHz"] < 0.15 and vals["倍音つきの音 440 Hz"] < 0.2
    print("[SFX-ANALYZE] 平らさの計器の対照: " + "・".join(f"{k} {v:.2f}" for k, v in vals.items()) + (" ✅" if ok else " 🔴"))
    # 帯の割合の対照: 頭に 2〜5 kHz の打ちがある短い音（120 ms）= 1 発 と 1 秒ごとの 3 連 で刺さる帯が同じであること。
    #   陰性対照 = 前の作り（窓の端に頭が来る Welch）では 1 発が低く出る（1.7% ↔ 15.6%）= この対照は前の誤りを落とせる
    from scipy.signal import lfilter
    tt = np.arange(int(0.12 * fs)) / fs
    bb, aa = butter(2, [2000, 5000], btype="band", fs=fs)
    snd = lfilter(bb, aa, np.random.default_rng(5).standard_normal(len(tt))) * np.exp(-tt / 0.006) + np.sin(2 * np.pi * 600 * tt) * np.exp(-tt / 0.05) * 0.3
    three = np.zeros(int(2.2 * fs))
    for k in range(3):
        three[k * fs:k * fs + len(snd)] += snd
    h1 = metrics(snd, fs)["harsh"]; h3 = metrics(three, fs)["harsh"]
    ok2 = abs(h1 - h3) < 0.03
    def _old(seg):
        f_, P_ = welch(seg, fs=fs, nperseg=min(2048, max(256, len(seg))))
        return float(P_[(f_ >= 2000) & (f_ < 5000)].sum() / P_[f_ >= 20].sum())
    a3 = np.nonzero(np.abs(three) > 1e-4)[0]
    o1, o3 = _old(snd), _old(three[a3[0]:a3[-1] + 1])
    ok3 = abs(o1 - o3) > 0.05   # 前の作りでは、ずれが出ること（対照が誤りを落とせる証人）
    print(f"[SFX-ANALYZE] 帯の割合の対照（短い音の頭）: 直した作り 1 発 {100*h1:.1f}%・3 連 {100*h3:.1f}%" + (" ✅ 一致" if ok2 else " 🔴 ずれ") +
          f" ｜ 陰性対照 = 前の作り 1 発 {100*o1:.1f}%・3 連 {100*o3:.1f}%" + (" ✅ ずれが出る" if ok3 else " 🔴 前の作りでも一致 = 対照が弱い"))
    ok2 = ok2 and ok3
    return 0 if (ok and ok2) else 1


def mel_profile(y, fs):
    ab = np.abs(y)
    on = np.nonzero(ab >= SIL)[0]
    seg = y[on[0]:on[-1] + 1] if len(on) else y
    if len(seg) < 2048:
        seg = np.concatenate([seg, np.zeros(2048 - len(seg))])
    _, _, Z = stft(seg, fs=fs, nperseg=2048, noverlap=1536)
    P = np.abs(Z) ** 2
    fb = mel_fb(fs, 2048)
    M = 10 * np.log10(fb @ P + 1e-12)
    return M.mean(axis=1)


def env600(y, fs):
    ab = np.abs(y)
    on = np.nonzero(ab >= SIL)[0]
    seg = y[on[0]:] if len(on) else y
    e = env_db(seg[: int(0.6 * fs)], fs, 10)
    out = np.full(60, -80.0)
    out[: min(60, len(e))] = np.maximum(e[:60], -80.0)
    return out


def train(y, fs, rate, pitch_pct, vol_db, seed):
    """連打 3 秒（試合の揺らし = ピッチ ± pitch_pct %・音量 −vol_db〜0 dB）。"""
    rng = np.random.default_rng(seed)
    n = int(3.0 * fs)
    out = np.zeros(n + len(y) * 2)
    t = 0.0
    while t < 3.0:
        p = 1.0 + rng.uniform(-pitch_pct, pitch_pct) / 100.0
        g = 10 ** (rng.uniform(-vol_db, 0.0) / 20.0)
        L = int(len(y) / p)
        yy = np.interp(np.arange(L) * p, np.arange(len(y)), y) * g
        s = int(t * fs)
        out[s:s + L] += yy
        t += 1.0 / rate
    return out[:n]


def judge(name, s, m, look=None):
    """基準ごとの不合格の理由（空 = 合格）。返り = {Cn: [理由]}"""
    F = {k: [] for k in ("C1", "C2", "C3", "C4", "C5", "C9", "C10")}
    if m.get("silent"):
        F["C1"].append("音が出ていない")
        return F
    loop = bool(s.get("loop"))
    cls = c1_class(s)
    if not loop:
        lo, hi = CLASS_RANGE[cls]
        a = m["audible_ms"]
        if not (lo * 0.9 <= a <= hi * 1.1) and not s.get("len_exception"):
            F["C1"].append(f"長さ {a:.0f} ms（{cls} の目安 {lo}〜{hi}）")
        if m["lead_ms"] > 5:
            F["C2"].append(f"頭の無音 {m['lead_ms']:.1f} ms")
        wu = int(s.get("windup_ms", 0) or 0)
        if wu > 0:
            if abs(m["peak_ms"] - wu) > 50 and abs(m["audible_ms"] - wu) > 50:
                F["C2"].append(f"溜めの山 {m['peak_ms']:.0f} ms・終わり {m['audible_ms']:.0f} ms ↔ コードの溜め {wu} ms")
        else:
            lim = 80 if cls in ("skill", "ult") else 30
            if m["attack_ms"] > lim:
                F["C2"].append(f"立ち上がり {m['attack_ms']:.0f} ms（線 {lim}）")
    if abs(m["lufs"] - s["target_lufs"]) > 1.0:
        F["C3"].append(f"大きさ {m['lufs']:.1f}（目標 {s['target_lufs']}）")
    ceil = -1.0 if s["name"] in IMPORTANT else -3.0   # 基準 C3 = −1 dBTP は大事な音（C7 の 9 つ）だけ
    if m["tpeak"] > ceil:
        F["C3"].append(f"真の最大 {m['tpeak']:.1f} dBTP（線 {ceil}）")
    lang = s.get("lang", "none")
    hl = 0.60 if lang in ("hud", "crystal") else 0.45
    if m["harsh"] > hl:
        F["C4"].append(f"刺さる帯 {100 * m['harsh']:.0f}%（線 {100 * hl:.0f}%）")
    if m["hi"] > 0.15:
        F["C4"].append(f"高 {100 * m['hi']:.0f}%（線 15%）")
    if lang != "stone" and m["lo"] >= 0.80 and (m["harsh"] + m["hi"]) < 0.03:
        F["C4"].append("こもり（低 ≥ 80% かつ 2 kHz より上 < 3%）")
    if not loop and m["tail_db"] > -60:
        F["C5"].append(f"尻 {m['tail_db']:.0f} dBFS（線 −60）")
    if m["clip"] > 0:
        F["C5"].append(f"クリップ {m['clip']}")
    if loop and m["seam"] is not None and m["seam"] > 3:
        F["C5"].append(f"つなぎ目の比 {m['seam']:.1f}（線 3）")
    if lang == "crystal":
        if m["attack_ms"] > 15: F["C9"].append(f"結晶: 立ち上がり {m['attack_ms']:.0f} ms > 15")
        if m["flat"] > 0.35: F["C9"].append(f"結晶: 平らさ {m['flat']:.2f} > 0.35")
        if not (1200 <= m["centroid"] <= 5000): F["C9"].append(f"結晶: 重心 {m['centroid']:.0f} Hz（1.2〜5 kHz）")
    elif lang == "energy":
        if not (m["attack_ms"] >= 15 or m["sustain"] >= 0.6): F["C9"].append(f"光: 立ち上がり {m['attack_ms']:.0f} ms・伸び {100 * m['sustain']:.0f}%（どちらも足りない）")
        if m["flat"] > 0.40: F["C9"].append(f"光: 平らさ {m['flat']:.2f} > 0.40")
        if not (300 <= m["centroid"] <= 3000): F["C9"].append(f"光: 重心 {m['centroid']:.0f} Hz（0.3〜3 kHz）")
    elif lang == "stone":
        if m["lo"] < 0.35: F["C9"].append(f"石: 低 {100 * m['lo']:.0f}% < 35%")
        if m["centroid"] > 900: F["C9"].append(f"石: 重心 {m['centroid']:.0f} Hz > 900")
    elif lang == "hud":
        if m["audible_ms"] > 200: F["C9"].append(f"HUD: 長さ {m['audible_ms']:.0f} ms > 200")
        if m["lufs"] > -23: F["C9"].append(f"HUD: 大きさ {m['lufs']:.1f} > −23")
        if m["hi"] > 0.15: F["C9"].append(f"HUD: 高 {100 * m['hi']:.0f}% > 15%")
    if look and look.get("total_ms", 0) > 0 and not loop:
        r = m["audible_ms"] / look["total_ms"]
        if not (0.6 <= r <= 2.0):
            F["C10"].append(f"長さ {m['audible_ms']:.0f} ms = お手本「{look['label'][:10]}」{look['total_ms']} ms の {r:.2f} 倍（線 0.6〜2.0）")
        if look.get("windup_ms", 0) > 0:
            if abs(m["peak_ms"] - look["peak_ms"]) > 100:
                F["C10"].append(f"山 {m['peak_ms']:.0f} ms ↔ お手本の山 {look['peak_ms']} ms（± 100）")
        elif m["peak_ms"] > look["peak_ms"] + 100:
            F["C10"].append(f"山 {m['peak_ms']:.0f} ms > お手本の山 {look['peak_ms']} + 100 ms")
    return F


# ---- 陰性対照（わざと崩した音）----
def ctrl_make(kind, y, fs, rng, other=None):
    y = y.copy()
    if kind == "clip":
        return np.clip(y / (np.abs(y).max() + 1e-12) * 2.0, -1.0, 1.0)   # 最大を +6 dBFS にしてから切る = 必ずクリップする
    if kind == "harsh":
        b, a = iirpeak(3200, Q=0.8, fs=fs)
        from scipy.signal import lfilter
        z = lfilter(b, a, y)
        return y + z * (10 ** (9 / 20) - 1.0) * 1.6
    if kind == "longtail":
        n = int(1.8 * fs)
        nz = rng.standard_normal(n) * np.exp(-np.linspace(0, 3.0, n)) * (np.abs(y).max() * 0.35)   # 尻を 1.5 秒以上伸ばす（最大の −9 dB から下る）
        sos = butter(2, 2500, btype="low", fs=fs, output="sos")
        return np.concatenate([y, sosfilt(sos, nz)])
    if kind == "cut":
        k = int(len(y) * 0.55)
        return y[:k]
    if kind == "loud":
        return np.clip(y * 10 ** (6 / 20), -0.999, 0.999)
    if kind == "lead":
        return np.concatenate([np.zeros(int(0.06 * fs)), y])
    if kind == "clone":
        return other.copy() * 10 ** (rng.uniform(-0.5, 0.5) / 20)
    if kind == "muddy":
        n = len(y)
        nz = rng.standard_normal(n)
        sos = butter(4, 180, btype="low", fs=fs, output="sos")
        z = sosfilt(sos, nz)
        e = np.abs(y)
        e = np.convolve(e, np.ones(int(0.01 * fs)) / int(0.01 * fs), mode="same")
        z = z * e / (np.sqrt(np.mean((z * e) ** 2)) + 1e-12) * np.sqrt(np.mean(y ** 2))
        return z
    raise ValueError(kind)


CTRL_PLAN = [  # 種類, どの役が落とすべきか, 元にする音の選び方
    ("clip", "B", "any"), ("harsh", "B", "rate"), ("longtail", "B", "short"), ("cut", "B", "any"),
    ("loud", "B", "any"), ("lead", "A", "important"), ("clone", "C", "set"), ("muddy", "C", "crystal"),
]


# ---- 画 ----
def colormap(v):
    stops = np.array([[0, 0, 4], [40, 11, 84], [101, 21, 110], [159, 42, 99], [212, 72, 66], [245, 125, 21], [250, 193, 39], [252, 255, 164]], float)
    v = np.clip(v, 0, 1) * (len(stops) - 1)
    i = np.minimum(v.astype(int), len(stops) - 2)
    t = (v - i)[..., None]
    return (stops[i] * (1 - t) + stops[i + 1] * t).astype(np.uint8)


def panel(y, fs, title, sub, W=420, H=230):
    img = Image.new("RGB", (W, H), (14, 14, 20))
    d = ImageDraw.Draw(img)
    font = ImageFont.load_default()
    d.text((6, 3), title, fill=(235, 235, 245), font=font)
    d.text((6, 16), sub, fill=(170, 175, 190), font=font)
    ab = np.abs(y)
    on = np.nonzero(ab >= SIL)[0]
    dur = len(y) / fs
    span = max(0.25, min(3.0, dur * 1.08))
    x0, x1 = 34, W - 6
    # 波形
    wy0, wy1 = 30, 78
    nx = x1 - x0
    idx = np.minimum((np.arange(nx + 1) / nx * span * fs).astype(int), len(y))
    for i in range(nx):
        a, b = idx[i], idx[i + 1]
        if a >= len(y): break
        seg = y[a:max(b, a + 1)]
        top = (wy0 + wy1) / 2 - seg.max() * (wy1 - wy0) / 2
        bot = (wy0 + wy1) / 2 - seg.min() * (wy1 - wy0) / 2
        d.line([(x0 + i, top), (x0 + i, bot)], fill=(120, 200, 255))
    d.line([(x0, wy0), (x1, wy0)], fill=(60, 60, 80)); d.line([(x0, wy1), (x1, wy1)], fill=(60, 60, 80))
    d.text((2, wy0 - 2), "+1", fill=(110, 110, 130), font=font); d.text((2, wy1 - 9), "-1", fill=(110, 110, 130), font=font)
    # スペクトログラム（対数の周波数 50 Hz〜16 kHz・絶対の dB = 板どうしで比べられる）
    sy0, sy1 = 84, 194
    nseg = 1024
    yy = np.concatenate([y, np.zeros(int(span * fs) + nseg)])[: int(span * fs) + nseg]
    _, _, Z = stft(yy, fs=fs, nperseg=nseg, noverlap=nseg - 256, boundary=None)
    S = 20 * np.log10(np.abs(Z) + 1e-9)
    fz = np.fft.rfftfreq(nseg, 1 / fs)
    rows = sy1 - sy0
    lf = np.exp(np.linspace(np.log(16000), np.log(50), rows))
    Sr = np.array([np.interp(lf, fz, S[:, k]) for k in range(S.shape[1])]).T
    v = (Sr + 95.0) / 75.0
    tcols = np.minimum((np.arange(nx) / nx * Sr.shape[1]).astype(int), Sr.shape[1] - 1)
    rgb = colormap(v[:, tcols])
    img.paste(Image.fromarray(rgb, "RGB"), (x0, sy0))
    for fq, lab in ((100, "100"), (250, "250"), (1000, "1k"), (2000, "2k"), (5000, "5k"), (10000, "10k")):
        yy_ = sy0 + int((np.log(16000) - np.log(fq)) / (np.log(16000) - np.log(50)) * rows)
        d.line([(x0 - 3, yy_), (x0, yy_)], fill=(150, 150, 170))
        d.text((2, yy_ - 5), lab, fill=(140, 140, 160), font=font)
    # 2〜5 kHz の帯の印
    for fq in (2000, 5000):
        yy_ = sy0 + int((np.log(16000) - np.log(fq)) / (np.log(16000) - np.log(50)) * rows)
        d.line([(x1 - 4, yy_), (x1, yy_)], fill=(255, 90, 90))
    # 大きさの流れ（10 ms の RMS・dBFS・−60〜0）
    ey0, ey1 = 198, 226
    e = env_db(y[: int(span * fs)], fs, 10)
    pts = []
    for k, val in enumerate(e):
        x = x0 + int(k * 0.01 / span * nx)
        yv = ey1 - (max(-60.0, min(0.0, val)) + 60.0) / 60.0 * (ey1 - ey0)
        pts.append((x, yv))
    if len(pts) > 1:
        d.line(pts, fill=(255, 210, 90), width=1)
    d.line([(x0, ey1), (x1, ey1)], fill=(60, 60, 80))
    d.text((2, ey0 - 2), "0dB", fill=(110, 110, 130), font=font); d.text((2, ey1 - 9), "-60", fill=(110, 110, 130), font=font)
    for t_ in np.arange(0, span + 1e-9, 0.1 if span <= 1.2 else 0.5):
        x = x0 + int(t_ / span * nx)
        d.line([(x, ey1), (x, ey1 + 3)], fill=(150, 150, 170))
    d.text((x1 - 70, ey1 - 9), f"0-{span:.2f}s", fill=(140, 140, 160), font=font)
    return img


def sheet(items, path, cols=3):
    W, H = 420, 230
    rows = (len(items) + cols - 1) // cols
    img = Image.new("RGB", (W * cols, H * rows), (8, 8, 12))
    for i, (y, fs, t, sub) in enumerate(items):
        img.paste(panel(y, fs, t, sub, W, H), ((i % cols) * W, (i // cols) * H))
    img.save(path, optimize=True)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--round", default="")
    ap.add_argument("--selftest", action="store_true")
    ap.add_argument("--specs", default=SPECS, help="読む設計（直す前の版と比べるとき = git の前の版を写した物）")
    ap.add_argument("--dir", default=NEW)
    ap.add_argument("--seed", type=int, default=1)
    ap.add_argument("--no-packet", action="store_true")
    ap.add_argument("--match", default="", help="試合の材料（xgear_sfx_match.py の出力 md と png）の置き場")
    ap.add_argument("--specs-override", default="", help="試し: 書き出しと同じ上書き JSON（目標の大きさなどを合わせて読む）")
    a = ap.parse_args()
    if a.selftest:
        return selftest()
    if not a.round:
        print("🔴 --round が要る"); return 2
    specs = {s["name"]: s for s in json.load(open(a.specs, encoding="utf-8"))["sounds"]}
    if a.specs_override:
        _ov = json.load(open(a.specs_override, encoding="utf-8"))
        for _n, _d in (_ov.get("sounds") or {}).items():
            if _n in specs:
                specs[_n].update(_d)
    RL, RLmap = load_reflook()
    LOOK = lambda n: RL["looks"].get(RLmap.get(n)) if RLmap.get(n) else None
    out = os.path.join(OUTROOT, a.round)
    os.makedirs(out, exist_ok=True)
    rng = random.Random(a.seed)
    nrng = np.random.default_rng(a.seed)
    Y, M = {}, {}
    for n, s in specs.items():
        p = os.path.join(a.dir, n + ".wav")
        if not os.path.exists(p):
            print(f"🔴 WAV が無い: {p}"); return 1
        y, fs = load(p)
        Y[n] = (y, fs)
        M[n] = metrics(y, fs, bool(s.get("loop")))
    FA = {n: judge(n, specs[n], M[n], LOOK(n)) for n in specs}
    # C3 の揃い（同じ種類の中の残差の幅）
    groups = {}
    for n, s in specs.items():
        if not s.get("loop") and not M[n].get("silent"):
            groups.setdefault(s["group"], []).append(n)
    C3g = {}
    for g, ns in groups.items():
        res = [M[n]["lufs"] - specs[n]["target_lufs"] for n in ns]
        w = max(res) - min(res) if res else 0
        C3g[g] = w
        if w > 2.0:
            for n in ns:
                FA[n]["C3"].append(f"種類「{g}」の残差の幅 {w:.1f} LU > 2")
    # C6 連打
    C6 = {}
    for n, s in specs.items():
        if not s.get("rate_hz"):
            continue
        y, fs = Y[n]
        tr = train(y, fs, float(s["rate_hz"]), float(s["jitter"]["pitch_pct"]), float(s["jitter"]["vol_db"]), a.seed)
        Lt = lufs_integrated(kweight(tr, fs), fs)
        mt = metrics(tr, fs, False)
        hl = 0.60 if s.get("lang") in ("hud", "crystal") else 0.45
        r = {"L_train": Lt, "dL": (Lt - M[n]["lufs"]) if Lt is not None else None, "harsh": mt["harsh"], "tpeak": mt["tpeak"]}
        bad = []
        if r["dL"] is not None and r["dL"] > 3: bad.append(f"連打で +{r['dL']:.1f} LU")
        if r["harsh"] > hl: bad.append(f"連打の刺さる帯 {100 * r['harsh']:.0f}%")
        if r["tpeak"] > -1: bad.append(f"連打の真の最大 {r['tpeak']:.1f}")
        r["bad"] = bad
        C6[n] = r
    # C7 ① 大きさの段
    cmax = max(M[n]["lufs"] for n in COMMON)
    C7a = {n: (M[n]["lufs"] - cmax) for n in IMPORTANT}
    # C8 聞き分け
    MP = {n: mel_profile(*Y[n]) for n in specs if not specs[n].get("loop")}
    EV = {n: env600(*Y[n]) for n in specs if not specs[n].get("loop")}
    C8 = []
    for sname, ns in SETS.items():
        for i in range(len(ns)):
            for j in range(i + 1, len(ns)):
                x, z = ns[i], ns[j]
                if frozenset((x, z)) in FAMILY: continue
                rs = float(np.corrcoef(MP[x], MP[z])[0, 1])
                re_ = float(np.corrcoef(EV[x], EV[z])[0, 1])
                dr = max(M[x]["audible_ms"], M[z]["audible_ms"]) / max(1e-6, min(M[x]["audible_ms"], M[z]["audible_ms"]))
                C8.append((sname, x, z, rs, re_, dr, rs >= 0.95 and re_ >= 0.90 and dr <= 1.25))
    # ---- 書く（CC 用 = 名前つき）----
    with open(os.path.join(out, "metrics.csv"), "w", newline="", encoding="utf-8") as fp:
        cols = ["name", "group", "lang", "target_lufs", "audible_ms", "lead_ms", "attack_ms", "peak_ms", "sustain", "lufs", "tpeak", "lo", "mid", "harsh", "hi", "centroid", "flat", "tail_db", "clip", "seam"]
        w = csv.writer(fp); w.writerow(cols)
        for n, s in specs.items():
            m = M[n]
            w.writerow([n, s["group"], s.get("lang"), s["target_lufs"]] + [("" if m.get(c) is None else (round(m[c], 3) if isinstance(m.get(c), float) else m.get(c))) for c in cols[4:]])
    fails = {c: [n for n in specs if FA[n][c]] for c in ("C1", "C2", "C3", "C4", "C5", "C9", "C10")}
    c6f = [n for n, r in C6.items() if r["bad"]]
    c7f = [n for n, v in C7a.items() if v < 3.0]
    c8f = [r for r in C8 if r[6]]
    L = [f"# 機械の判定（{a.round}・名前つき = CC 用）", "",
         "| 基準 | 不合格の数 | 不合格の音 |", "|---|---:|---|"]
    for c in ("C1", "C2", "C3", "C4", "C5"):
        L.append(f"| {c} | {len(fails[c])} | {', '.join(f'`{n}`' for n in fails[c][:30])} |")
    L.append(f"| C6 | {len(c6f)} / {len(C6)} | {', '.join(f'`{n}`' for n in c6f)} |")
    L.append(f"| C7 ① | {len(c7f)} / {len(IMPORTANT)} | {', '.join(f'`{n}` {C7a[n]:+.1f}' for n in c7f)}（いつもの音の最大 = {cmax:.1f} LUFS）|")
    L.append(f"| C8 | {len(c8f)} | {', '.join(f'`{x}`↔`{z}` r_spec {rs:.2f} r_env {re_:.2f}' for _, x, z, rs, re_, _, _ in c8f)} |")
    L.append(f"| C9 | {len(fails['C9'])} | {', '.join(f'`{n}`' for n in fails['C9'])} |")
    L.append(f"| C10 | {len(fails['C10'])} | {', '.join(f'`{n}`' for n in fails['C10'])} |")
    tot = sum(len(fails[c]) for c in fails) + len(c6f) + len(c7f) + len(c8f)
    L += ["", f"**不合格の合計（音 × 基準）= {tot}**", "", "## 音ごとの理由", ""]
    for n in specs:
        why = [f"{c}: " + "・".join(v) for c, v in FA[n].items() if v]
        if n in C6 and C6[n]["bad"]: why.append("C6: " + "・".join(C6[n]["bad"]))
        if n in C7a and C7a[n] < 3: why.append(f"C7①: いつもの音の最大より {C7a[n]:+.1f} LU（線 +3）")
        if why: L.append(f"- `{n}`: " + " / ".join(why))
    L += ["", "## C8 いちばん近い組（組ごとの上位 3）", ""]
    for sname in SETS:
        rows = sorted([r for r in C8 if r[0] == sname], key=lambda r: -(r[3] + r[4]))[:3]
        for _, x, z, rs, re_, dr, bad in rows:
            L.append(f"- {sname}: `{x}` ↔ `{z}` r_spec {rs:.3f}・r_env {re_:.3f}・長さの比 {dr:.2f}{' 🔴' if bad else ''}")
    L += ["", "## C3 種類ごとの残差の幅（LU）", "", " ・".join(f"{g} {w:.1f}" for g, w in sorted(C3g.items()))]
    open(os.path.join(out, "criteria.md"), "w", encoding="utf-8").write("\n".join(L) + "\n")
    summary = {"round": a.round, "total_fail": tot, **{c: len(fails[c]) for c in fails}, "C6": len(c6f), "C7a": len(c7f), "C8": len(c8f)}
    json.dump(summary, open(os.path.join(out, "summary.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(f"[SFX-ANALYZE] {a.round}: 不合格の合計 {tot} = " + "・".join(f"{k} {v}" for k, v in summary.items() if k not in ("round", "total_fail")))
    if a.no_packet:
        return 0
    # ---- 批評役の材料（目隠し）----
    pk = os.path.join(out, "packet")
    if os.path.isdir(pk): shutil.rmtree(pk)
    os.makedirs(pk)
    names = list(specs)
    entries = [{"name": n, "ctrl": None, "y": Y[n][0], "fs": Y[n][1]} for n in names]
    ctrl_log = []
    for kind, role, pick in CTRL_PLAN:
        if pick == "rate": pool = [n for n in names if specs[n].get("rate_hz") and not specs[n].get("loop")]
        elif pick == "short": pool = [n for n in names if not specs[n].get("loop") and M[n]["audible_ms"] < 600]
        elif pick == "important": pool = list(IMPORTANT)
        elif pick == "set": pool = [n for ns in SETS.values() for n in ns]
        elif pick == "crystal": pool = [n for n in names if specs[n].get("lang") == "crystal"]
        else: pool = [n for n in names if not specs[n].get("loop")]
        src = rng.choice(pool)
        other = None
        if kind == "clone":
            sset = next(ns for ns in SETS.values() if src in ns)
            other_name = rng.choice([x for x in sset if x != src])
            other = Y[other_name][0]
        y, fs = Y[src]
        yc = ctrl_make(kind, y, fs, nrng, other)
        entries.append({"name": src, "ctrl": kind, "role": role, "y": yc, "fs": fs})
        ctrl_log.append((kind, role, src))
    ids = [f"S{v:03d}" for v in rng.sample(range(100, 1000), len(entries))]
    rng.shuffle(entries)
    for e, i in zip(entries, ids):
        e["id"] = i
    key = {e["id"]: {"name": e["name"], "control": e["ctrl"], "role": e.get("role")} for e in entries}
    json.dump(key, open(os.path.join(out, "key.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    # 機械が陰性対照を落とせたか（道具の陽性対照）
    CL = ["# 陰性対照を機械が落とせたか（道具の陽性対照・CC 用）", "", "| 番号 | 崩し | 元の音 | 機械の判定 |", "|---|---|---|---|"]
    for e in entries:
        if not e["ctrl"]: continue
        s = specs[e["name"]]
        m = metrics(e["y"], e["fs"], False)
        F = judge(e["name"], s, m, LOOK(e["name"]))
        hit = [f"{c}: {'・'.join(v)}" for c, v in F.items() if v]
        extra = ""
        if e["ctrl"] == "clone":
            x = mel_profile(e["y"], e["fs"]); ev = env600(e["y"], e["fs"])
            best = max(((float(np.corrcoef(x, MP[o])[0, 1]), float(np.corrcoef(ev, EV[o])[0, 1]), o) for o in MP if o != e["name"]), key=lambda t: t[0] + t[1])
            extra = f"いちばん近い音 `{best[2]}` r_spec {best[0]:.2f} r_env {best[1]:.2f}"
        CL.append(f"| {e['id']} | {e['ctrl']} | `{e['name']}` | {' / '.join(hit) if hit else '— 落ちない'} {extra} |")
    open(os.path.join(out, "control_check.md"), "w", encoding="utf-8").write("\n".join(CL) + "\n")
    # 画（12 枚ずつ）
    per = 12
    for k in range(0, len(entries), per):
        items = []
        for e in entries[k:k + per]:
            m = metrics(e["y"], e["fs"], bool(specs[e["name"]].get("loop")) and not e["ctrl"])
            sub = f"{m.get('audible_ms', 0):.0f}ms  {m.get('lufs', -99):.1f}LUFS  lo{100 * m.get('lo', 0):.0f} mid{100 * m.get('mid', 0):.0f} harsh{100 * m.get('harsh', 0):.0f} hi{100 * m.get('hi', 0):.0f}%"
            items.append((e["y"], e["fs"], e["id"], sub))
        sheet(items, os.path.join(pk, f"sheet_{k // per + 1:02d}.png"))
    # 数の表・出来事の表・種類の表・連打の表
    def blind_metrics(e):
        s = specs[e["name"]]
        m = metrics(e["y"], e["fs"], bool(s.get("loop")) and not e["ctrl"])
        f = lambda v, nd=1: "—" if v is None else f"{v:.{nd}f}"
        return f"| {e['id']} | {f(m.get('audible_ms'), 0)} | {f(m.get('lead_ms'))} | {f(m.get('attack_ms'), 0)} | {f(m.get('attack10_ms'), 0)} | {f(m.get('peak_ms'), 0)} | {f(m.get('lufs'))} | {f(m.get('lufs400'))} | {s['target_lufs']} | {f(m.get('tpeak'))} | {f(100 * m.get('lo', 0), 0)} / {f(100 * m.get('mid', 0), 0)} / {f(100 * m.get('harsh', 0), 0)} / {f(100 * m.get('hi', 0), 0)} | {f(m.get('centroid'), 0)} | {f(m.get('flat'), 2)} | {f(100 * m.get('sustain', 0), 0)} | {f(m.get('tail_db'), 0)} | {m.get('clip', 0)} | {f(m.get('seam'))} |"
    BM = ["# 音ごとの数（目隠し）", "", "長さ = 鳴っている長さ ms / 頭 = 頭の無音 ms / 立ち上がり = 最大の −6 dB に届くまで ms（1 ms の大きさ = 基準 C2）/ 立ち上がり（10 ms）= 同じ物を 10 ms の大きさで（参考・線なし = 頭の小さな一打の後の本体の遅れ）/ 山 = 10 ms の大きさの最大の位置 ms / 最大の 400 ms = 400 ms の窓の大きさの最大 LUFS(K)（参考・線なし = 前打ちのある音の本体の大きさ）/ 大きさ = LUFS(K)（ループは積分）/ 目標 = その音の目標の大きさ / 真の最大 dBTP / 帯 = 低 < 250 Hz・中 250〜2k・刺さる帯 2〜5k・高 > 5k の % / 重心 Hz / 平らさ 0 = 澄んだ音〜1 = 雑音 / 伸び = 最大の後の力の % / 尻 = 最後の 2 ms dBFS / クリップの数 / つなぎ目の比（ループ）", "",
          "| 番号 | 長さ | 頭 | 立ち上がり | 立ち上がり（10 ms）| 山 | 大きさ | 最大の 400 ms | 目標 | 真の最大 | 帯 低/中/刺/高 | 重心 | 平らさ | 伸び | 尻 | クリップ | つなぎ目 |",
          "|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|---:|---:|---:|---:|---:|---:|"]
    for e in sorted(entries, key=lambda e: e["id"]):
        BM.append(blind_metrics(e))
    open(os.path.join(pk, "metrics.md"), "w", encoding="utf-8").write("\n".join(BM) + "\n")
    setmap = {n: k for k, ns in SETS.items() for n in ns}
    EVL = ["# 出来事の表（目隠し）", "", "その音が鳴るコードの出来事・頭（出来事から鳴らし始めるまで ms）・溜め（音の中の溜め ms = 出来事が溜めの始まりの音だけ）・連打（/秒）・種類・聞き分けの組・世界観の言葉・ループか・距離（近 m で 1・遠 m で 0 = 左右には振らない）。",
           "🔴 同じ出来事に版が 2 つある番号がある（どちらも採点する）。", "",
           "| 番号 | 出来事 | 頭 ms | 溜め ms | 連打 /s | 種類 | C1 の目安（C2 の線）| 聞き分けの組 | 言葉 | ループ | 距離 | お手本の見え（全体 ms・山 ms）|", "|---|---|---:|---:|---:|---|---|---|---|---|---|---|"]
    for e in sorted(entries, key=lambda e: e["id"]):
        s = specs[e["name"]]
        wd = s.get("world")
        lk = LOOK(e["name"])
        lks = f"{lk['label'].split('（')[0]}（{lk['total_ms']}・{lk['peak_ms']}）" if lk and lk.get("total_ms") else (lk["label"].split("（")[0] + "（持続）" if lk else "—（お手本に無い）")
        EVL.append(f"| {e['id']} | {s['event']} | {s.get('head_ms', 0)} | {s.get('windup_ms', 0)} | {s.get('rate_hz', '—')} | {s['group']} | {C1_JA.get(c1_class(s), '—') if not s.get('loop') else '—（ループ）'} | {setmap.get(e['name'], '—')} | {LANG_JA.get(s.get('lang', 'none'))} | {'ループ' if s.get('loop') else '—'} | {('%s〜%s m' % (wd['near_m'], wd['far_m'])) if wd else '自機（2D）'} | {lks} |")
    open(os.path.join(pk, "events.md"), "w", encoding="utf-8").write("\n".join(EVL) + "\n")
    GR = ["# 種類ごとの表（目隠し）", ""]
    byg = {}
    for e in entries:
        byg.setdefault(specs[e["name"]]["group"], []).append(e)
    for g, es in sorted(byg.items()):
        GR.append(f"## 種類 {g}")
        GR.append("| 番号 | 長さ ms | 大きさ | 目標 | 大きさ − 目標 | 重心 Hz | 刺さる帯 % |")
        GR.append("|---|---:|---:|---:|---:|---:|---:|")
        for e in sorted(es, key=lambda e: e["id"]):
            s = specs[e["name"]]; m = metrics(e["y"], e["fs"], bool(s.get("loop")) and not e["ctrl"])
            if m.get("silent"): continue
            GR.append(f"| {e['id']} | {m['audible_ms']:.0f} | {m['lufs']:.1f} | {s['target_lufs']} | {m['lufs'] - s['target_lufs']:+.1f} | {m['centroid']:.0f} | {100 * m['harsh']:.0f} |")
        GR.append("")
    open(os.path.join(pk, "groups.md"), "w", encoding="utf-8").write("\n".join(GR) + "\n")
    RP = ["# 連打の表（目隠し）= 連打の速さで 3 秒並べた物（試合と同じ揺らし）", "", "| 番号 | 連打 /s | 1 発の大きさ | 3 秒の大きさ | 差 LU | 3 秒の刺さる帯 % | 3 秒の真の最大 |", "|---|---:|---:|---:|---:|---:|---:|"]
    for e in sorted(entries, key=lambda e: e["id"]):
        s = specs[e["name"]]
        if not s.get("rate_hz") or s.get("loop"): continue
        tr = train(e["y"], e["fs"], float(s["rate_hz"]), float(s["jitter"]["pitch_pct"]), float(s["jitter"]["vol_db"]), a.seed)
        m1 = metrics(e["y"], e["fs"], False); mt = metrics(tr, e["fs"], False)
        Lt = lufs_integrated(kweight(tr, e["fs"]), e["fs"])
        RP.append(f"| {e['id']} | {s['rate_hz']} | {m1['lufs']:.1f} | {Lt:.1f} | {Lt - m1['lufs']:+.1f} | {100 * mt['harsh']:.0f} | {mt['tpeak']:.1f} |")
    open(os.path.join(pk, "repeats.md"), "w", encoding="utf-8").write("\n".join(RP) + "\n")
    IM = ["# 大事な音の大きさの段（目隠し）", "", f"いつもの音（発砲・当てた・自機の技）のいちばん大きい物 = {cmax:.1f} LUFS(K)。大事な音（自分の被弾・敵の奥の手・拠点を取られる・倒された）はこれより + 3 LU 以上が線（C7 ①）。", "",
          "| 番号 | 大きさ | いつもの音の最大との差 |", "|---|---:|---:|"]
    imp_ids = [e for e in entries if e["name"] in IMPORTANT and not e["ctrl"]]
    for e in sorted(imp_ids, key=lambda e: e["id"]):
        IM.append(f"| {e['id']} | {M[e['name']]['lufs']:.1f} | {M[e['name']]['lufs'] - cmax:+.1f} |")
    open(os.path.join(pk, "important.md"), "w", encoding="utf-8").write("\n".join(IM) + "\n")
    shutil.copyfile(CRIT, os.path.join(pk, "CRITERIA.md"))
    RLT = ["# お手本の見え（将来の VFX の目安の動画から読んだ・C10）", "", RL["source"], "", "お手本の音の流れ（数だけ）: " + RL["audio_flow"], "",
           "| 効果 | お手本の時刻 | 光の立ち上がり ms | 溜め ms | 本体 ms | 余韻 ms | 全体 ms | 山 ms | 重さ | お手本の音 |", "|---|---|---:|---:|---:|---:|---:|---:|---|---|"]
    for k, lk in RL["looks"].items():
        RLT.append(f"| {lk['label']} | {lk['at']} | {lk['rise_ms']} | {lk['windup_ms']} | {lk['body_ms']} | {lk['tail_ms']} | {lk['total_ms']} | {lk['peak_ms']} | {lk['weight']} | {lk['audio']} |")
    open(os.path.join(pk, "reflook.md"), "w", encoding="utf-8").write("\n".join(RLT) + "\n")
    if a.match:
        for f in os.listdir(a.match):
            if f.startswith("match") and (f.endswith(".md") or f.endswith(".png")):
                shutil.copyfile(os.path.join(a.match, f), os.path.join(pk, f))
    print(f"[SFX-ANALYZE] 材料 = {pk}（{len(entries)} 個 = 本物 {len(names)} + 陰性対照 {len(CTRL_PLAN)}・画 {math.ceil(len(entries) / per)} 枚）・鍵 = {os.path.join(out, 'key.json')}")
    print("[SFX-ANALYZE] 陰性対照 = " + "・".join(f"{k}→{r}（{s}）" for k, r, s in ctrl_log))
    return 0


if __name__ == "__main__":
    sys.exit(main())
