# -*- coding: utf-8 -*-
"""音の第 3 段の機械の判定（基準 v3 = tools/look/beta/sfx3/CRITERIA3.md・🔴 線は文書の写し = 動かさない）。

いまの一式（第 3 段の設計に在る音 = new3/〔か --dir3〕・芯の残り = new2/・残りの音の残り = new/）を読み、
  芯の 37 個 = v2 の W1〜W10（xgear_sfx_judge2.judge_one をそのまま）+ v1（A.judge・例外 E1・E4・新しい音）+ H1・H2・H8・H11・H12（音ごと）+ §3（スタンビーム・ドローンに光）
  残りの 46 個 = v1（A.judge・例外 F1〜F4）+ R1〜R7（音ごと）+ ループは L1〜L6・L9
  音どうし = W5〜W7（judge2.cross_set）・H5・H6・H9・H10・H12・H13・R8・R10・L7・L8・C7 ①
を判定する。返りのコード 2 = 不合格あり。

  py -3 -X utf8 tools/audio/xgear_sfx_judge3.py [--dir3 assets/audio/cc/new3] [--md out.md] [--json out.json] [--only a,b]
  py -3 -X utf8 tools/audio/xgear_sfx_judge3.py --specs data/audio/specs3_parts/<群>.json --cands [--only a,b]   設計役 = 候補（cand3/）を 1 つずつ（音どうしの線は今の一式に差し込んで）
  py -3 -X utf8 tools/audio/xgear_sfx_judge3.py --selftest
"""
import argparse
import json
import math
import os
import sys

import numpy as np
import soundfile as sf
from scipy.signal import butter, sosfilt, sosfiltfilt, stft

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, HERE)
import xgear_sfx_weight as W  # noqa: E402
import xgear_sfx_judge2 as J2  # noqa: E402
import xgear_sfx_analyze as A  # noqa: E402
from xgear_sfx_measure import kweight  # noqa: E402

for _s in (sys.stdout, sys.stderr):
    try:
        _s.reconfigure(encoding="utf-8", errors="replace")
    except Exception:  # noqa: BLE001
        pass

AUD = os.path.join(ROOT, "assets", "audio", "cc")
SPECS1 = os.path.join(ROOT, "data", "audio", "cc_sfx_specs.json")
SPECS2 = os.path.join(ROOT, "data", "audio", "cc_sfx_specs2.json")
SPECS3 = os.path.join(ROOT, "data", "audio", "cc_sfx_specs3.json")
MAN2 = os.path.join(ROOT, "data", "audio", "cc_sfx_manifest2.json")
MAN3 = os.path.join(ROOT, "data", "audio", "cc_sfx_manifest3.json")

NEW4 = ["bridge_creak", "cap_neutral", "amb_wind", "amb_crystal"]
GROUPS = {
    "石と橋": ["bridge", "bridge_fall", "bridge_creak", "bridge_land"],
    "拠点": ["cap_tick", "cap_taken", "cap_lost", "cap_neutral"],
    "知らせ": ["countdown", "endgame_warn", "overtime", "match_end", "win", "lose", "draw", "respawn", "ult_ready"],
    "状態": ["stunned", "sealed", "slowed", "armor_broken", "tracked", "fly_low"],
    "切と移動": ["barrier_off", "scope_out", "cloak_off", "fly_down", "boost"],
    "結晶": ["crystal_break", "wall_fade", "decoy_pop"],
    "灯": ["lantern_on", "lantern_loop"],
    "HUD": ["confirm", "ui_back", "ui_move", "ui_tick", "ui_open", "ui_deny"],
    "ループ": ["fly_loop", "amb_morning", "amb_day", "amb_sunset", "amb_night", "amb_wind"],
    "環境の粒": ["amb_crystal"],
}
GROUP_OF = {n: g for g, ns in GROUPS.items() for n in ns}
LOOPS = ["fly_loop", "lantern_loop", "amb_morning", "amb_day", "amb_sunset", "amb_night", "amb_wind"]
SKY = ["amb_morning", "amb_day", "amb_sunset", "amb_night"]
SHOTS5 = J2.SHOTS5
ULT_HIT = J2.ULT_HIT

# ---- 線（CRITERIA3.md の写し）----
H1 = {"shot_defender": (200, 60), "shot_operator": (150, 40), "kill": (150, 0), "killed": (200, 0), "impact": (250, 80), "anchor_field": (250, 80), "ray_land": (250, 80),
      "bridge": (300, 100), "bridge_fall": (300, 100), "bridge_land": (300, 100)}
H2 = {"impact": 30, "anchor_field": 30, "ray_land": 30, "recovery_field": 40, "mirage": 40, "killed": 40, "kill": 15, "shot_defender": 15, "shot_operator": 12,
      "bridge": 40, "bridge_fall": 40, "bridge_land": 40}
H11_REC = SHOTS5 + ["hit_dealt", "hit_taken", "killed"] + ULT_HIT
R3 = {}
for n in ("bridge", "bridge_fall", "bridge_land"):
    R3[n] = (-13, -16)
R3["bridge_creak"] = (-20, -28)
for n in ("cap_taken", "cap_lost", "cap_neutral", "match_end", "win", "lose", "draw", "overtime", "endgame_warn"):
    R3[n] = (-20, -28)
for n in ("cap_tick", "countdown", "respawn", "ult_ready"):
    R3[n] = (-24, -34)
for n in GROUPS["状態"] + GROUPS["切と移動"]:
    R3[n] = (-22, -32)
for n in GROUPS["結晶"]:
    R3[n] = (-22, -34)
R3["lantern_on"] = (-24, None)
for n in GROUPS["HUD"]:
    R3[n] = (-40, None)
R4 = {"bridge_land": (-9, 10), "match_end": (-9, 10)}
for n in ("cap_tick", "cap_taken", "cap_lost", "cap_neutral", "countdown"):
    R4[n] = (-12, 10)
for n in GROUPS["状態"]:
    R4[n] = (-12, 15)
for n in ("crystal_break", "decoy_pop"):
    R4[n] = (-12, 15)
for n in GROUPS["HUD"]:
    R4[n] = (-16, 5)
R5_LEN = {"bridge_fall": (1200, 3000), "bridge_land": (600, 2000), "bridge": (800, 2000), "bridge_creak": (300, 1500), "win": (800, 2000), "lose": (800, 2000),
          "draw": (600, 1500), "match_end": (600, 1500)}
R5_T20 = {"bridge_fall": 600, "bridge_land": 500, "bridge": 500}
R6 = {"ui_move": 10.0, "ui_tick": 8.0, "cap_tick": 2.0, "countdown": 1.0, "boost": 1.0 / 1.2, "bridge_creak": "bridges"}
LANG3 = {"beam_stun": "energy", "drone": "energy"}   # §3（Ric の判定 ②）
F1_LEN = {"bridge_fall": 3000, "win": 2000, "lose": 2000, "draw": 1500, "match_end": 1500, "bridge": 2000, "bridge_land": 2000}


_CACHE = {}
Y_PATH = {}


def rd(p):
    y, fs = sf.read(p, dtype="float64", always_2d=True)
    return y.mean(axis=1), fs


def norm(y, fs, to=-20.0):
    return J2.norm(y, fs, to)


def low_hold_ms(y, fs):
    lo = W.band(y, fs, None, 300)
    fl = 20 * np.log10(np.maximum(W.rms_flow(lo, fs, 0.010), 1e-6))
    if not len(fl):
        return 0.0
    ok = np.nonzero(fl >= fl.max() - 10.0)[0]
    return 10.0 * float(ok[-1] - ok[0] + 1) if len(ok) else 0.0


def glide(y, fs):
    """H8: 線そのものを追う。返り = (いちばん大きい高さの変わり oct, 線の数, いちばん長い線の ms)"""
    if len(y) < 2048:
        y = np.concatenate([y, np.zeros(2048 - len(y))])
    f, t, Z = stft(y, fs=fs, nperseg=2048, noverlap=2048 - 256)
    P = np.abs(Z) ** 2
    band = (f >= 60) & (f <= 12000)
    Pb = P[band]
    fb = f[band]
    tot = P.sum(axis=0) + 1e-30
    emax = float(tot.max())
    hop_ms = 256.0 / fs * 1000.0
    best, nlines, longest = 0.0, 0, 0.0
    cur = []
    gap = 0
    for j in range(P.shape[1]):
        if tot[j] < emax * 1e-4:
            pk_f, pur = 0.0, 0.0
        else:
            k = int(np.argmax(Pb[:, j]))
            pk_f = float(fb[k])
            w = (fb >= pk_f * 0.94) & (fb <= pk_f * 1.06)
            pur = float(Pb[w, j].sum() / tot[j])
        cont = bool(cur) and pk_f > 0 and abs(pk_f - cur[-1]) <= max(0.08 * cur[-1], 1.5 * (fs / 2048.0))
        if pur >= 0.5 and (not cur or cont):
            cur.append(pk_f)
            gap = 0
            continue
        if pur >= 0.5 and cur and not cont:
            pass
        elif cur and gap < 1 and pk_f > 0 and cont:
            gap += 1
            continue
        if len(cur) * hop_ms >= 60.0:
            a, b = float(np.median(cur[:3])), float(np.median(cur[-3:]))
            g = abs(math.log2(max(b, 1.0) / max(a, 1.0)))
            best = max(best, g)
            nlines += 1
            longest = max(longest, len(cur) * hop_ms)
        cur = [pk_f] if pur >= 0.5 else []
        gap = 0
    if len(cur) * hop_ms >= 60.0:
        a, b = float(np.median(cur[:3])), float(np.median(cur[-3:]))
        best = max(best, abs(math.log2(max(b, 1.0) / max(a, 1.0))))
        nlines += 1
        longest = max(longest, len(cur) * hop_ms)
    return best, nlines, longest


def low_centroid(y, fs):
    n = 1 << 16
    z = y[:n] if len(y) > n else y
    Y = np.abs(np.fft.rfft(z * np.hanning(len(z)), n=n)) ** 2
    f = np.fft.rfftfreq(n, 1.0 / fs)
    m = (f >= 40) & (f <= 300)
    return float((Y[m] * f[m]).sum() / max(1e-30, Y[m].sum()))


def head_env(y, fs, ms=60):
    a = np.abs(y)
    i0 = int(np.argmax(a > 0.05 * a.max())) if a.max() > 0 else 0
    seg = y[i0:i0 + int(ms / 1000.0 * fs)]
    w = max(1, int(0.001 * fs))
    e = np.array([np.sqrt(np.mean(seg[k:k + w] ** 2)) for k in range(0, max(1, len(seg) - w), w)])
    return 20 * np.log10(e + 1e-9)


def hpf_lufs(y, fs):
    z = sosfiltfilt(butter(4, 180, btype="high", fs=fs, output="sos"), y)
    return W.lufs_k(z, fs)


def train_full(y, fs, rate, pitch_pct=4.0, vol_db=1.0, gains_db=None, sec=3.0, seed=11):
    """R6 = 全帯の連打（HUD・拠点など低音の少ない音）。返り = 谷の深さ（10 ms の RMS の山 − 谷の中央）・3 秒 − 1 発 LU・3 秒の 2〜5 kHz %"""
    rng = np.random.default_rng(seed)
    sec = max(sec, 5.0 / rate)
    out = np.zeros(int((sec + 1.5) * fs))
    n = int(sec * rate)
    for i in range(n):
        g = (gains_db[i % len(gains_db)] if gains_db else 0.0) + rng.uniform(-vol_db, 0)
        z = W.pitch_shift(y, rng.uniform(-pitch_pct, pitch_pct)) * 10 ** (g / 20)
        s = int(i / rate * fs)
        out[s:s + len(z)] += z[: len(out) - s]
    fl = 20 * np.log10(np.maximum(W.rms_flow(out, fs, 0.010), 1e-5))
    per = 100.0 / rate
    depths = []
    for i in range(1, n - 1):
        seg = fl[int(i * per): int((i + 1) * per) + 1]
        if len(seg) >= 3:
            depths.append(float(seg.max() - seg.min()))
    w = out[: int(sec * fs)]
    return (float(np.median(depths)) if depths else 0.0), W.lufs_k(w, fs) - W.lufs_k(y, fs), J2.band_pct(w, fs, 2000, 5000)


def train_pairs(parts, fs, rate, sec=3.0, seed=13, pitch_pct=4.0, vol_db=1.0, fast_idx=(), fast_gap=0.12, fast_db=-3.0):
    """H7 = 並べた列（1 回の出来事 = parts の [(波, 遅れ秒の範囲 (lo, hi), 音量 dB の並び)] の和）。
    返り = (300 Hz より下の谷の中央 dB, 3 秒 − 1 回の出来事 LU)。🔴 基準 v3 H7 の「1 発」= 1 回の出来事（弾と当たりの組・(a) は当たり 1 つ）と読む
    （弾だけと読むと、当たりを足しただけで +3 dB 近く上がる = 線が作りで割れる = 報告に書く）"""
    rng = np.random.default_rng(seed)
    sec = max(sec, 5.0 / rate)
    n_ev = int(sec * rate)
    out = np.zeros(int((sec + 1.5) * fs))
    one = np.zeros_like(out)
    last_t = {}
    for i in range(n_ev):
        t0 = i / rate
        for k, (y, dl, gd) in enumerate(parts):
            if y is None:
                continue
            d = rng.uniform(dl[0], dl[1]) if dl[1] > dl[0] else dl[0]
            g = (gd[i % len(gd)] if gd else 0.0)
            if g is None:
                continue
            if k in fast_idx:   # 🔴 UE の xgear.CCSfxHitFast（当てた・被弾が前の同じ音から 0.12 秒より短い間 = −3 dB）を同じ決まりで
                if (t0 + d) - last_t.get(k, -99.0) < fast_gap:
                    g += fast_db
                last_t[k] = t0 + d
            z = W.pitch_shift(y, rng.uniform(-pitch_pct, pitch_pct)) * 10 ** ((g + rng.uniform(-vol_db, 0)) / 20)
            st = int((t0 + d) * fs)
            if st < len(out):
                out[st:st + len(z)] += z[: len(out) - st]
            if i == 0:
                st1 = int(d * fs)
                yy = y * 10 ** ((gd[0] if gd and gd[0] is not None else 0.0) / 20)
                m_ = max(0, min(len(yy), len(one) - st1))
                one[st1:st1 + m_] += yy[:m_]
    pad = int(0.25 * fs)
    low = W.band(out, fs, None, 300)[pad:pad + len(out)]
    fl = 20 * np.log10(np.maximum(W.rms_flow(low, fs, 0.010), 1e-4))
    per = 100.0 / rate
    depths = []
    for i in range(1, n_ev - 1):
        seg = fl[int(i * per): int((i + 1) * per) + 1]
        if len(seg) >= 3:
            depths.append(float(seg.max() - seg.min()))
    w = out[: int(sec * fs)]
    return (float(np.median(depths)) if depths else 0.0), W.lufs_k(w, fs) - W.lufs_k(one[: int(1.5 * fs)], fs)


def head_bright(y, fs, sec=0.5):
    a = np.abs(y)
    i0 = int(np.argmax(a > a.max() * 10 ** (-40 / 20))) if a.max() > 0 else 0
    z = y[i0:i0 + int(sec * fs)]
    return J2.band_pct(z, fs, 2000, 5000)


def amb_numbers(y, fs):
    def lu(z):
        return -0.691 + 10 * np.log10(np.mean(z ** 2) + 1e-20)
    w = int(0.4 * fs)
    k = kweight(y, fs)
    st = np.array([lu(k[i:i + w]) for i in range(0, len(k) - w, w // 2)])
    kk = kweight(np.concatenate([y, y]), fs)
    st2 = np.array([lu(kk[i:i + w]) for i in range(0, len(kk) - w, w // 2)])
    # 🔴 L1（設計役の指摘 2026-11-29）= 継ぎ目を跨ぐ窓だけ = 2 周目の頭（len(y)）の前後 ±0.6 秒に掛かる 400 ms の窓どうしの差
    c0 = len(y)
    idx = [i for i in range(0, len(kk) - w, w // 2) if (i + w > c0 - int(0.6 * fs)) and (i < c0 + int(0.6 * fs))]
    sv = np.array([lu(kk[i:i + w]) for i in idx]) if idx else np.zeros(1)
    seam_step = float(np.max(np.abs(np.diff(sv)))) if len(sv) > 1 else 0.0
    w10 = int(0.01 * fs)
    e = np.sqrt(np.mean(y[: (len(y) // w10) * w10].reshape(-1, w10) ** 2, axis=1))
    ed = 20 * np.log10(e + 1e-9)
    med = np.median(ed)
    sal = float(np.sum((ed[1:] > med + 15) & (ed[:-1] <= med + 15)) / (len(y) / fs / 60.0))
    Y = np.abs(np.fft.rfft(y)) ** 2
    f = np.fft.rfftfreq(len(y), 1.0 / fs)
    tot = float(Y.sum()) + 1e-30
    return {"st_std": float(np.std(st)), "step400": float(np.max(np.abs(np.diff(st2)))), "seam_step": seam_step, "salient_min": sal,
            "low250": 100 * float(Y[f < 250].sum()) / tot, "k25": 100 * float(Y[(f >= 2000) & (f <= 5000)].sum()) / tot, "hi5": 100 * float(Y[f > 5000].sum()) / tot,
            "lufs_loop": A.lufs_integrated(kweight(np.concatenate([y, y]), fs), fs), "dur_s": len(y) / fs}


# ---- 空の時刻の重ね替え（L8）= UE の XGearCCSkyFlow::Weights の写し（朝 0・昼 90・夕焼け 180・夜 300 秒・夜は始めをゆるく）----
SKY_KEYS = (90.0, 180.0, 300.0)
NIGHT_EASE = (0.4, 1.0)


def sky_weights(T):
    TD, TS, TN = SKY_KEYS
    w = [0.0, 0.0, 0.0, 0.0]
    if T <= 0:
        w[0] = 1.0
    elif T < TD:
        u = T / TD; w[0], w[1] = 1 - u, u
    elif T < TS:
        u = (T - TD) / (TS - TD); w[1], w[2] = 1 - u, u
    elif T < TN:
        u0 = (T - TS) / (TN - TS)
        E0, E1 = NIGHT_EASE
        u = E0 * u0 + (3 - 2 * E0 - E1) * u0 * u0 + (E0 + E1 - 2) * u0 ** 3
        w[2], w[3] = 1 - u, u
    else:
        w[3] = 1.0
    return w


def wind_weight(T, keys):
    xs = [k[0] for k in keys]
    ys = [k[1] for k in keys]
    return float(np.interp(T, xs, ys))


def sky_path(P, equal_power, wind_keys, dt=1.0 / 60):
    """P = 名前 → ループの K 重みの平均の力（積分の大きさから）。試合の速さ（空の時計 = 試合の時計 × 300 ÷ 300 秒）で 0〜300 秒・0.4 秒のなめらかさ。返り = (時刻, 全体の LUFS)"""
    cur = {n: 0.0 for n in SKY + ["amb_wind"]}
    cur["amb_morning"] = 1.0 if not equal_power else 1.0
    cur["amb_wind"] = wind_weight(0, wind_keys)
    ts, L = [], []
    T = 0.0
    while T <= 300.0:
        w = sky_weights(T)
        want = {n: (math.sqrt(w[i]) if equal_power else w[i]) for i, n in enumerate(SKY)}
        want["amb_wind"] = wind_weight(T, wind_keys)
        for n in cur:
            cur[n] += (want[n] - cur[n]) * min(1.0, dt / 0.4)
        p = sum(cur[n] ** 2 * P.get(n, 0.0) for n in cur)
        ts.append(T)
        L.append(-0.691 + 10 * math.log10(max(p, 1e-30)))
        T += dt
    return np.array(ts), np.array(L)


def sky_judge(P, equal_power, wind_keys):
    """L8 ①②③。端の大きさ = 2 つの時刻の端（その空だけ + 風）を dB で結ぶ線"""
    ts, L = sky_path(P, equal_power, wind_keys)
    dt = ts[1] - ts[0]
    # ① 線からの外れ（3 秒の窓の平均で）
    keys = [0.0] + list(SKY_KEYS)
    end_db = []
    for i, T in enumerate(keys):
        n = SKY[i]
        p = P.get(n, 0.0) + wind_weight(T, wind_keys) ** 2 * P.get("amb_wind", 0.0)
        end_db.append(-0.691 + 10 * math.log10(max(p, 1e-30)))
    dev = 0.0
    k3 = int(3.0 / dt)
    for i in range(len(keys) - 1):
        a, b = keys[i], keys[i + 1]
        m = (ts >= a) & (ts <= b)
        if not m.any():
            continue
        line = end_db[i] + (end_db[i + 1] - end_db[i]) * (ts[m] - a) / (b - a)
        x = L[m] - line
        if len(x) > k3:
            x = np.convolve(x, np.ones(k3) / k3, mode="valid")
        dev = max(dev, float(np.max(np.abs(x))))
    rate = float(np.max(np.abs(np.diff(L)))) / dt
    k4 = int(0.4 / dt)
    step = float(np.max(np.abs(L[k4:] - L[:-k4]))) if len(L) > k4 else 0.0
    return dev, rate, step


def spec_of():
    s1 = json.load(open(SPECS1, encoding="utf-8"))
    s2 = json.load(open(SPECS2, encoding="utf-8"))
    s3 = json.load(open(SPECS3, encoding="utf-8")) if os.path.isfile(SPECS3) else {"sounds": []}
    S1 = {x["name"]: x for x in s1["sounds"]}
    S2 = {x["name"]: x for x in s2["sounds"]}
    S3 = {x["name"]: x for x in s3["sounds"]}
    return s1, S1, S2, S3, s3


def layers_of(name, S2, S3, man2, man3):
    """層の役の並びと録音の数・録音の層が 300 Hz より下に持つ割合（第 3 段の表だけ）"""
    if name in S3:
        m = man3.get("sounds", {}).get(name)
        if m:
            rl = sum(x["low_e_pct"] for x in (m.get("layers") or []) if x["kind"] == "rec") if m.get("layers") else None
            return m["roles"], len(m["recordings"]), rl
        return None, None, None
    if name in S2:
        m = man2.get("sounds", {}).get(name)
        if m:
            rl = None
            if name in H11_REC and (S2[name].get("cands") or {}).get(S2[name].get("pick")):
                try:   # 🔴 第 2 段のままの音も H11 を見る = 同じ設計を第 3 段の書き出しの道具で組み、層ごとの力の表を作る（音は書き出さない）
                    import xgear_sfx_render3 as R3m
                    import hashlib
                    seed = int(hashlib.sha256(name.encode()).hexdigest()[:6], 16) % 9973
                    _, acct = R3m.build3(S2[name], S2[name]["cands"][S2[name]["pick"]], 0, seed)
                    rl = sum(x["low_e_pct"] for x in acct if x["kind"] == "rec")
                except Exception:  # noqa: BLE001
                    rl = None
            return m["roles"], len(m["recordings"]), rl
    return None, None, None


def judge_all(dir3, only=None, subst=None, specs3_override=None, strict_files=True):
    """返り = (行の一覧 [(名前, [(項目, 通った, 文)])], 音どうし [(項目, 通った, 文)], M)。subst = 名前 → 別の WAV のパス（候補）"""
    s1, S1, S2, S3, s3 = spec_of()
    if specs3_override:
        for x in specs3_override:
            S3[x["name"]] = x
    man2 = json.load(open(MAN2, encoding="utf-8")) if os.path.isfile(MAN2) else {}
    man3 = json.load(open(MAN3, encoding="utf-8")) if os.path.isfile(MAN3) else {}
    core = list(S2.keys())
    rest = [n for n in S1 if n not in S2] + [n for n in NEW4 if n not in S1]
    names = core + rest
    imp = set(s1.get("important") or [])
    RL, RLmap = A.load_reflook()
    RLmap = dict(RLmap)
    RLmap["hit_surface"] = "hit"
    Y, M, MA, rows = {}, {}, {}, []
    for n in names:
        p = None
        picked = n in S3 and S3[n].get("pick") and S3[n]["pick"] in (S3[n].get("cands") or {})
        if subst and n in subst:
            p = subst[n]
        elif picked and (strict_files or os.path.isfile(os.path.join(dir3, n + ".wav"))):
            p = os.path.join(dir3, n + ".wav")   # 🔴 一式の判定（strict_files）= 設計に pick が在るのに書き出していない音は「無い」で落とす
        elif n in S2:
            p = os.path.join(AUD, "new2", n + ".wav")
        elif n in S1:
            p = os.path.join(AUD, "new", n + ".wav")
        if not p or not os.path.isfile(p):
            if n in NEW4 and not picked:
                continue   # まだ作っていない新しい音（pick が無い）= 数えない
            rows.append((n, [("ファイル", False, "無い: %s" % p)]))
            continue
        y, fs = rd(p)
        Y[n] = (y, fs)
        Y_PATH[n] = (p, os.path.getmtime(p), os.path.getsize(p))
        if not (subst and n in subst) and not (picked and p == os.path.join(dir3, n + ".wav")):
            S3.pop(n, None) if n in S3 and not picked else None   # pick の無い第 3 段の行 = 前の段の音で読む（層の表も前の段）
    for n in names:
        if n not in Y:
            continue
        if only and n not in only:
            # 🔴 音どうしの線に要る数だけ（連射の並べなどの重い計算はしない）= 控え（ファイルの時刻と大きさで引く）
            y, fs = Y[n]
            ck = (n, Y_PATH.get(n), )
            hit = _CACHE.get(ck)
            if hit is None:
                spec = S3.get(n) or S2.get(n) or S1.get(n) or {}
                mm = W.measure(norm(y, fs), fs, n)
                ff = W.measure(y, fs, n)
                mm["file_low_db"], mm["file_punch_db"], mm["file_lufs"] = ff["low_db"], ff["punch_db"], ff["lufs"]
                hit = (mm, A.metrics(y, fs, bool(spec.get("loop"))))
                _CACHE[ck] = hit
            M[n], MA[n] = hit
            continue
        y, fs = Y[n]
        spec = S3.get(n) or S2.get(n) or S1.get(n) or {}
        res = []

        def add(item, ok, txt):
            res.append((item, bool(ok), txt))
        loop = bool(spec.get("loop"))
        roles, nrec, rec_low = layers_of(n, S2, S3, man2, man3)
        mA = A.metrics(y, fs, loop)
        MA[n] = mA
        if n in core:
            m, r2 = J2.judge_one(n, y, fs, roles, nrec, spec.get("jitter"))
            res += r2
            M[n] = m
        else:
            m = W.measure(norm(y, fs), fs, n)
            f = W.measure(y, fs, n)
            m["file_low_db"], m["file_punch_db"], m["file_lufs"] = f["low_db"], f["punch_db"], f["lufs"]
            m["harsh_pct"] = J2.band_pct(y, fs, 2000, 5000)
            m["high_pct"] = J2.band_pct(y, fs, 5000, None)
            M[n] = m
        # v1（A.judge）+ 例外
        s1x = dict(spec)
        s1x.setdefault("cat", S1.get(n, {}).get("cat", 0))
        s1x.setdefault("group", S1.get(n, {}).get("group", spec.get("group", "world")))
        s1x.setdefault("lang", S1.get(n, {}).get("lang", "none"))
        if n in LANG3:
            s1x["lang"] = LANG3[n]
        look = None if (n in NEW4 or loop or n in ("shot_spin_assault", "shot_spin_support", "shot_tail_assault", "shot_tail_support")) else RL["looks"].get(RLmap.get(n))
        F = A.judge(n, s1x, mA, look)
        if n in core:
            import xgear_sfx_judge1on2 as J1
            if n in J1.E1_MAX:
                lo = A.CLASS_RANGE[A.c1_class(s1x)][0] * 0.9 if n != "kill" else 0
                F["C1"] = [r for r in F["C1"] if not (r.startswith("長さ") and lo <= mA["audible_ms"] <= J1.E1_MAX[n])]
            if n in J1.NEW_NOLEN:
                F["C1"] = [r for r in F["C1"] if not r.startswith("長さ")]
            if n in J1.E4_SLOW and look:
                F["C10"] = [r for r in F["C10"] if not (r.startswith("長さ") and 0.6 * look["total_ms"] <= mA["audible_ms"] <= 3.0 * look["total_ms"])]
        else:
            if n in F1_LEN:
                lo = R5_LEN.get(n, (0, 0))[0]
                F["C1"] = [r for r in F["C1"] if not (r.startswith("長さ") and lo <= mA["audible_ms"] <= F1_LEN[n])]
            if n in R5_LEN:
                F["C1"] = [r for r in F["C1"] if not r.startswith("長さ")]   # 長さは R5 が見る（F1）
        for c, rs in F.items():
            for r in rs:
                add("v1 " + c, False, r)
        # ---- 穴の線（芯）----
        if n in H1:
            lt, lh = H1[n]
            hold = low_hold_ms(norm(y, fs), fs)
            add("H1 低音の尾", m["low_t20_ms"] >= lt, "低音の尾 %.0f ms（線 ≥ %d）" % (m["low_t20_ms"], lt))
            if lh:
                add("H1 低音の持続", hold >= lh, "低音の持続 %.0f ms（線 ≥ %d）" % (hold, lh))
        if n in H2:
            add("H2 尾の力", m["tail_pct"] >= H2[n], "尾の力 %.1f%%（線 ≥ %d）" % (m["tail_pct"], H2[n]))
        gl, nl, lg = glide(y, fs)
        m["glide_oct"] = gl
        grp = spec.get("group") or S1.get(n, {}).get("group")
        lang = s1x.get("lang", "none")
        is_hud = GROUP_OF.get(n) == "HUD"
        if not loop:
            add("H8 線の高さの変わり", gl <= (1.0 if is_hud else 0.5), "純音の線の高さの変わり %.2f oct（線 ≤ %.1f・線 %d 本・最長 %.0f ms）" % (gl, 1.0 if is_hud else 0.5, nl, lg))
        if n in core and grp in ("skill", "alt", "ult"):
            add("H8 純音", m["pure"] <= 0.40, "純音 %.2f（線 ≤ 0.40）" % m["pure"])
        if n in H11_REC and rec_low is not None:
            add("H11 録音の低音", rec_low >= 30.0, "300 Hz より下の力のうち録音の層 %.0f%%（線 ≥ 30）" % rec_low)
        if n in imp:
            add("H12 小スピーカー", m["small_drop"] >= -2.5, "小さなスピーカーの落ち %.2f dB（線 ≥ −2.5）" % m["small_drop"])
        if n == "ray_warn":
            hb = head_bright(y, fs)
            add("H4 前触れの明るい印", hb >= 10.0, "頭 0.5 秒の 2〜5 kHz %.1f%%（線 ≥ 10）" % hb)
        if n in core and not (subst and n in subst):
            # 🔴 版（_b・_c）= v2 W8 の版の数・相関と、版ごとの v2 の線（judge2 の作りのまま = 一式の判定でも版を読む・設計役の指摘）
            nv = int(spec.get("variants", 1))
            vdir = os.path.dirname(Y_PATH[n][0])
            if n in SHOTS5 + ["hit_dealt", "hit_taken"]:
                add("W8 版", nv >= 3, "版 %d（線 = 3）" % nv)
            if nv > 1:
                vs = [y]
                for sfx in ("_b", "_c")[: nv - 1]:
                    pv = os.path.join(vdir, n + sfx + ".wav")
                    if os.path.isfile(pv):
                        vs.append(rd(pv)[0])
                    else:
                        add("W8 版のファイル", False, "無い: %s" % pv)
                for i in range(len(vs)):
                    for j in range(i + 1, len(vs)):
                        rs, rw = J2.spec_corr(vs[i], vs[j], fs), J2.wave_corr(vs[i], vs[j])
                        add("W8 版の相関", rs >= 0.90 and rw <= 0.80, "版 %d ↔ %d: スペクトル %.2f（線 ≥ 0.90）・波形 %.2f（線 ≤ 0.80）" % (i, j, rs, rw))
                for i, v in enumerate(vs[1:], 1):
                    _, rv = J2.judge_one(n, v, fs, roles, nrec, spec.get("jitter"))
                    for r in rv:
                        if not r[1]:
                            add("版 %d の %s" % (i, r[0]), False, r[2])
        # ---- 残りの音（R）----
        if n in rest:
            if loop:
                need_rec = 2 if n in SKY or n == "amb_wind" else 1
                need_layers = 3 if n != "amb_wind" else 2
                if roles is not None:
                    add("L3 層", len(roles) >= need_layers, "層 %d（%s）（線 ≥ %d）" % (len(roles), "/".join(roles), need_layers))
                    add("L3 録音", (nrec or 0) >= need_rec, "録音の層 %d（線 ≥ %d）" % (nrec or 0, need_rec))
                else:
                    add("L3 層", False, "層の表が無い（第 1 段のまま = 作り直していない）")
                an = amb_numbers(y, fs)
                m.update(an)
                lim_len = 24.0 if (n in SKY or n == "amb_wind") else 6.0
                add("L2 長さ", an["dur_s"] >= lim_len, "長さ %.1f 秒（線 ≥ %.0f）" % (an["dur_s"], lim_len))
                sl = 3.0 if (n in SKY or n == "amb_wind") else 2.0
                add("L4 揺れ", an["st_std"] <= 2.0, "400 ms の大きさの標準偏差 %.2f dB（線 ≤ 2.0）" % an["st_std"])
                add("L4 跳び", an["step400"] <= sl, "400 ms の跳び（継ぎ目を跨ぐ）%.2f dB（線 ≤ %.0f）" % (an["step400"], sl))
                add("L1 継ぎ目の跳び", an["seam_step"] <= 2.0, "2 回つないだ所を跨ぐ 400 ms の跳び %.2f dB（線 ≤ 2）" % an["seam_step"])
                add("L1 継ぎ目の比", (mA.get("seam") or 0.0) <= 3.0, "継ぎ目の比 %.2f（線 ≤ 3・v1 C5）" % (mA.get("seam") or 0.0))
                smax = 6.0 if (n in SKY or n == "amb_wind") else 0.0
                add("L5 目立つ粒", an["salient_min"] <= smax, "目立つ粒 %.1f 回/分（線 ≤ %.0f）" % (an["salient_min"], smax))
                add("L6 帯", an["hi5"] <= 15 and an["k25"] <= 45 and an["low250"] <= 85, "5k より上 %.1f%%・2〜5k %.1f%%・250 Hz より下 %.0f%%（線 15・45・85）" % (an["hi5"], an["k25"], an["low250"]))
                lv = {"amb_wind": -40.0, "lantern_loop": -36.0, "fly_loop": -30.0}.get(n, -38.0)
                add("L9 段", abs(an["lufs_loop"] - lv) <= 1.0, "ループの大きさ %.1f LUFS（線 %.0f ± 1）" % (an["lufs_loop"], lv))
            else:
                if roles is not None:
                    okr = len(roles) >= 3 and all(r in roles for r in ("core", "body", "top"))
                    add("R1 層", okr, "層 %d（%s）（線 ≥ 3・core/body/top）" % (len(roles), "/".join(roles)))
                    add("R1 録音", (nrec or 0) >= 1, "録音の層 %d（線 ≥ 1）" % (nrec or 0))
                else:
                    add("R1 層", False, "層の表が無い（第 1 段のまま = 作り直していない）")
                pl = 0.60 if (is_hud or lang == "crystal") else 0.40
                add("R2 純音", m["pure"] <= pl, "純音 %.2f（線 ≤ %.2f）" % (m["pure"], pl))
                if n in R3:
                    lo_, sub_ = R3[n]
                    add("R3 low", m["low_db"] >= lo_, "low_db %.1f（線 ≥ %d）" % (m["low_db"], lo_))
                    if sub_ is not None:
                        add("R3 sub", m["sub_db"] >= sub_, "sub_db %.1f（線 ≥ %d）" % (m["sub_db"], sub_))
                if n in R4:
                    pu, ri = R4[n]
                    add("R4 punch", m["punch_db"] >= pu, "punch %.1f（線 ≥ %d）" % (m["punch_db"], pu))
                    add("R4 rise", m["rise_ms"] <= ri, "rise %.1f ms（線 ≤ %d）" % (m["rise_ms"], ri))
                if n in R5_LEN:
                    lo_, hi_ = R5_LEN[n]
                    add("R5 長さ", lo_ <= mA["audible_ms"] <= hi_, "長さ %.0f ms（線 %d〜%d）" % (mA["audible_ms"], lo_, hi_))
                if n in R5_T20:
                    add("R5 t20", m["t20_ms"] >= R5_T20[n], "t20 %.0f ms（線 ≥ %d）" % (m["t20_ms"], R5_T20[n]))
                if n in R6:
                    rate = R6[n]
                    gains = None
                    if rate == "bridges":
                        rate = 5.0
                        rr = np.random.default_rng(5)
                        gains = [20 * math.log10(max(0.05, (60.0 - d) / 40.0)) for d in rr.uniform(20, 60, 16)]
                    dep, glu, hk = train_full(y, fs, float(rate), gains_db=gains)
                    need = 14.0 if float(rate) >= 6 else 20.0
                    add("R6 谷", dep >= need, "連打 %.3g 回/秒の谷 %.1f dB（線 ≥ %d）" % (float(rate), dep, need))
                    add("R6 +LU", glu <= 3.0, "連打の 3 秒 − 1 発 %+.1f LU（線 ≤ +3）" % glu)
                    add("R6 刺さる帯", hk <= 45.0, "連打の 3 秒の 2〜5 kHz %.0f%%（線 ≤ 45）" % hk)
        rows.append((n, res))
    # ---- 音どうし ----
    cross = []

    def addc(item, ok, txt):
        cross.append((item, bool(ok), txt))
    MC = {n: M[n] for n in core if n in M}
    if all(n in MC for n in SHOTS5):
        cross += J2.cross_set(MC)
    # H7（上限の速さ・弾と当たりの重ね）= 「1 発」は 1 回の出来事と読む（train_pairs の注）
    def yv(n):
        return Y[n][0] if n in Y else None
    fs0 = next(iter(Y.values()))[1] if Y else 44100
    h7 = []
    if "hit_taken" in Y:
        h7.append(("H7 (a) hit_taken 上限 12.5 発/秒（速い連打 −3 dB）", [(yv("hit_taken"), (0.0, 0.0), [0.0] + [-3.0] * 63)], 12.5, ()))
    if "hit_dealt" in Y:
        h7.append(("H7 (a) hit_dealt 上限 16.7 発/秒（速い連打 −3 dB）", [(yv("hit_dealt"), (0.0, 0.0), [0.0] + [-3.0] * 63)], 16.7, ()))
    if "shot_assault" in Y and "hit_dealt" in Y:
        h7.append(("H7 (b) shot_assault 8 発/秒 + hit_dealt（飛ぶ間 40〜120 ms・UE の速い連打 −3 dB）", [(yv("shot_assault"), (0.0, 0.0), [0.0]), (yv("hit_dealt"), (0.04, 0.12), [0.0])], 8.0, (1,)))
    if "shot_support" in Y and "hit_dealt" in Y:
        h7.append(("H7 (b) shot_support 6 発/秒 + hit_dealt（飛ぶ間 40〜120 ms・UE の速い連打 −3 dB）", [(yv("shot_support"), (0.0, 0.0), [0.0]), (yv("hit_dealt"), (0.04, 0.12), [0.0])], 6.0, (1,)))
    if "shot_assault" in Y and "hit_surface" in Y:
        h7.append(("H7 (b) shot_assault 8 発/秒 + hit_surface（2 発に 1 発・0.15 秒後・近い面）", [(yv("shot_assault"), (0.0, 0.0), [0.0]), (yv("hit_surface"), (0.15, 0.15), [0.0, None])], 8.0, ()))
    for lab, parts, rate, fidx in h7:
        dep, glu = train_pairs(parts, fs0, rate, fast_idx=fidx)
        addc(lab, dep >= 14.0 and glu <= 3.0, "%s: 300 Hz より下の谷 %.1f dB（線 ≥ 14）・3 秒 − 1 回の出来事 %+.1f LU（線 ≤ +3・「1 発」= 1 回の出来事〔弾と当たりの組〕と読む）" % (lab.split(" ", 2)[-1], dep, glu))
    # H5
    non = [n for n in core if n in M and n not in imp and n not in J2.ULT_GROW]
    if non and all(n in M for n in ULT_HIT):
        mlo = max(M[n]["file_low_db"] for n in non)
        mpu = max(M[n]["file_punch_db"] for n in non)
        mlu = max(M[n]["file_lufs"] for n in non)
        for n in ULT_HIT:
            addc("H5 low", M[n]["file_low_db"] - 1.94 >= mlo + 2, "%s low %.1f − 1.94 ≥ 大事でない芯の最大 %.1f + 2" % (n, M[n]["file_low_db"], mlo))
            addc("H5 punch", M[n]["file_punch_db"] - 1.94 >= mpu + 2, "%s punch %.1f − 1.94 ≥ %.1f + 2" % (n, M[n]["file_punch_db"], mpu))
            addc("H5 段", M[n]["file_lufs"] >= mlu + 3, "%s %.1f LUFS ≥ 大事でない芯の最大 %.1f + 3" % (n, M[n]["file_lufs"], mlu))
    # H6
    if "killed" in M and "hit_taken" in M:
        addc("H6", M["killed"]["file_punch_db"] >= M["hit_taken"]["file_punch_db"], "倒された punch %.1f ≥ 当てられた %.1f（UE の譲りは試合で確かめる）" % (M["killed"]["file_punch_db"], M["hit_taken"]["file_punch_db"]))
    # H9
    if all(n in M for n in SHOTS5):
        others = [n for n in SHOTS5 if n != "shot_defender"]
        mx = max(M[n]["sub_db"] for n in others)
        addc("H9 sub", M["shot_defender"]["sub_db"] >= mx + 1.0, "shot_defender の形の sub %.1f ≥ ほかの最大 %.1f + 1（%s）" % (M["shot_defender"]["sub_db"], mx, "・".join("%s %.1f" % (n, M[n]["sub_db"]) for n in others)))
        mp = max(M[n]["sub_pct"] for n in others)
        addc("H9 sub%", M["shot_defender"]["sub_pct"] > mp, "shot_defender の 40〜120 Hz %.1f%% がいちばん大きい（%s）" % (M["shot_defender"]["sub_pct"], "・".join("%s %.1f" % (n, M[n]["sub_pct"]) for n in others)))
    # H13
    if all(n in Y for n in SHOTS5):
        order = SHOTS5 + (["decoy_shot"] if "decoy_shot" in Y else [])
        lc = {n: low_centroid(norm(*Y[n]), Y[n][1]) for n in order}
        for a_, b_ in zip(order, order[1:]):
            r = lc[b_] / max(lc[a_], 1e-6)
            need = 1.0 if b_ == "decoy_shot" else 1.08
            addc("H13 胴の重心", r >= need, "%s %.0f Hz → %s %.0f Hz = %.2f 倍（線 ≥ %.2f）" % (a_, lc[a_], b_, lc[b_], r, need))
        addc("H13 胴の幅", lc["shot_jammer"] / max(lc["shot_defender"], 1e-6) >= 2.0, "shot_jammer ÷ shot_defender = %.2f（線 ≥ 2.0）" % (lc["shot_jammer"] / max(lc["shot_defender"], 1e-6)))
        E = {n: head_env(norm(*Y[n]), Y[n][1]) for n in SHOTS5}
        mx, pr = -1.0, ""
        for i, a_ in enumerate(SHOTS5):
            for b_ in SHOTS5[i + 1:]:
                L = min(len(E[a_]), len(E[b_]))
                r = float(np.corrcoef(E[a_][:L], E[b_][:L])[0, 1])
                if r > mx:
                    mx, pr = r, a_ + " ↔ " + b_
        addc("H13 頭の形", mx <= 0.95, "頭の 60 ms の包絡の相関の最大 %.3f（%s・線 ≤ 0.95）" % (mx, pr))
        hs = [M[n]["harm_db"] for n in SHOTS5]
        addc("H13 倍音の幅", max(hs) - min(hs) >= 2.0, "主射撃 5 つの倍音の幅 %.2f dB（線 ≥ 2.0・%s）" % (max(hs) - min(hs), "・".join("%s %.1f" % (n, M[n]["harm_db"]) for n in SHOTS5)))
    # H12（段）
    routine = [n for n in core if n in Y and n not in imp and n not in A.ULT and ((S3.get(n) or S2.get(n) or {}).get("group") in ("shot", "skill", "alt") or n in ("hit_dealt", "hit_surface"))]
    if routine:
        rmax = max(hpf_lufs(*Y[n]) + 20 * math.log10(0.8) for n in routine)
        for n in [x for x in imp if x in Y]:
            v = hpf_lufs(*Y[n]) + 20 * math.log10(0.8)
            addc("H12 段", v >= rmax + 3.0, "%s の小さなスピーカーの大きさ %.1f ≥ いつもの音の最大 %.1f + 3" % (n, v, rmax))
    # C8 の組（R10）と H10（組の外）
    MP = {n: A.mel_profile(*Y[n]) for n in Y if n not in LOOPS}
    EV = {n: A.env600(*Y[n]) for n in Y if n not in LOOPS}

    def near(x, z):
        rs = float(np.corrcoef(MP[x], MP[z])[0, 1])
        re_ = float(np.corrcoef(EV[x], EV[z])[0, 1])
        dx, dz = len(Y[x][0]) / Y[x][1], len(Y[z][0]) / Y[z][1]
        dr = max(dx, dz) / max(1e-6, min(dx, dz))
        return rs, re_, dr, (rs >= 0.95 and re_ >= 0.90 and dr <= 1.25 and frozenset((x, z)) not in A.FAMILY)
    for g, ns in GROUPS.items():
        ns = [x for x in ns if x in MP]
        for i in range(len(ns)):
            for j in range(i + 1, len(ns)):
                rs, re_, dr, bad = near(ns[i], ns[j])
                if bad:
                    addc("R10 近すぎる組", False, "%s: %s ↔ %s r_spec %.3f・r_env %.3f・長さの比 %.2f" % (g, ns[i], ns[j], rs, re_, dr))
    for g, ns in A.SETS.items():   # 芯の組（v1 の C8 のまま）
        ns = [x for x in ns if x in MP]
        for i in range(len(ns)):
            for j in range(i + 1, len(ns)):
                rs, re_, dr, bad = near(ns[i], ns[j])
                if bad:
                    addc("C8 近すぎる組", False, "%s: %s ↔ %s r_spec %.3f・r_env %.3f・長さの比 %.2f" % (g, ns[i], ns[j], rs, re_, dr))
    pairs = []
    shots6 = SHOTS5 + ["decoy_shot"]
    pairs += [(a_, b_) for a_ in shots6 for b_ in ("hit_dealt", "hit_surface", "hit_taken")]
    ults = ULT_HIT + J2.ULT_GROW
    skills = J2.HIT7 + ["beam_repair", "beam_stun", "scan", "drone"]
    pairs += [(a_, b_) for a_ in ults for b_ in skills + ["kill", "killed"]]
    pairs += [(a_, b_) for a_ in GROUPS["拠点"] for b_ in GROUPS["知らせ"] + GROUPS["HUD"]]
    pairs += [(a_, b_) for a_ in GROUPS["石と橋"] for b_ in ULT_HIT]
    rest_one = [n for n in rest if n in MP]
    core_one = [n for n in core if n in MP]
    pairs += [(a_, b_) for a_ in rest_one for b_ in core_one]
    seen = set()
    nh10 = 0
    for a_, b_ in pairs:
        if a_ not in MP or b_ not in MP or a_ == b_ or frozenset((a_, b_)) in seen:
            continue
        seen.add(frozenset((a_, b_)))
        rs, re_, dr, bad = near(a_, b_)
        nh10 += 1
        if bad:
            addc("H10 組の外", False, "%s ↔ %s r_spec %.3f・r_env %.3f・長さの比 %.2f" % (a_, b_, rs, re_, dr))
    addc("H10 数えた組", nh10 > 0, "組の外の組 %d を見た" % nh10)
    if "hit_dealt" in MP:
        for s in SHOTS5:
            if s in MP:
                rs, re_, dr, _ = near("hit_dealt", s)
                addc("H10 当てた ↔ 発砲", rs <= 0.90 or dr >= 1.25, "hit_dealt ↔ %s r_spec %.3f・長さの比 %.2f（線 = r_spec ≤ 0.90 か 長さの比 ≥ 1.25）" % (s, rs, dr))
    # R8（対の向き）
    def cen(n):
        return MA[n]["centroid"] if n in MA else None

    def tw(a_, b_, k, txt):
        if cen(a_) and cen(b_):
            addc("R8 " + txt, cen(a_) >= k * cen(b_), "%s 重心 %.0f Hz ≥ %.2f × %s %.0f Hz" % (a_, cen(a_), k, b_, cen(b_)))
    tw("confirm", "ui_back", 1.25, "決める ↔ 戻る")
    tw("win", "lose", 1.25, "勝ち ↔ 負け")
    if all(n in MA for n in ("win", "lose", "draw")):
        addc("R8 負けの低さ", MA["lose"]["lo"] >= MA["win"]["lo"], "lose ↔ win: 負けの 250 Hz より下 %.0f%% ≥ 勝ち %.0f%%" % (100 * MA["lose"]["lo"], 100 * MA["win"]["lo"]))
        lo_, hi_ = sorted([cen("win"), cen("lose")])
        addc("R8 引き分け", lo_ <= cen("draw") <= hi_, "draw（win ↔ lose）: 引き分けの重心 %.0f Hz が負け〜勝ち（%.0f〜%.0f）の間" % (cen("draw"), lo_, hi_))
    if all(n in M for n in ("cap_taken", "cap_lost")):
        addc("R8 取った ↔ 取られた", M["cap_taken"]["bright_pct"] >= M["cap_lost"]["bright_pct"] + 3, "cap_taken ↔ cap_lost: 取った 2 kHz より上 %.1f%% ≥ 取られた %.1f%% + 3" % (M["cap_taken"]["bright_pct"], M["cap_lost"]["bright_pct"]))
        addc("R8 取られたの重さ", M["cap_lost"]["low_db"] >= M["cap_taken"]["low_db"], "cap_lost ↔ cap_taken: 取られた low %.1f ≥ 取った %.1f" % (M["cap_lost"]["low_db"], M["cap_taken"]["low_db"]))
    for on, off in (("barrier_on", "barrier_off"), ("scope_in", "scope_out"), ("cloak_on", "cloak_off"), ("fly_up", "fly_down")):
        if cen(on) and cen(off):
            addc("R8 入り ↔ 切", cen(off) <= cen(on), "%s 重心 %.0f ≤ %s %.0f Hz" % (off, cen(off), on, cen(on)))
    # L7・L8
    beds = [n for n in SKY if n in Y]
    if len(beds) == 4:
        BP = {n: A.mel_profile(*Y[n]) for n in beds}
        for i in range(4):
            for j in range(i + 1, 4):
                r = float(np.corrcoef(BP[beds[i]], BP[beds[j]])[0, 1])
                addc("L7 空の違い", r <= 0.97, "%s ↔ %s 平均のスペクトルの相関 %.4f（線 ≤ 0.97）" % (beds[i], beds[j], r))
        P = {}
        for n in beds + (["amb_wind"] if "amb_wind" in Y else []):
            lu = A.lufs_integrated(kweight(np.concatenate([Y[n][0], Y[n][0]]), Y[n][1]), Y[n][1])
            P[n] = 10 ** ((lu + 0.691) / 10)
        wk = (s3.get("sky_mix") or {}).get("wind_keys") or [[0, 0.0], [300, 0.0]]
        ep = bool((s3.get("sky_mix") or {}).get("equal_power", True))
        dev, rate, step = sky_judge(P, ep, wk)
        addc("L8 ① 線からの外れ（amb_morning・amb_day・amb_sunset・amb_night・amb_wind）", dev <= 1.0, "重ね替えの途中の大きさの外れ %.2f dB（線 ≤ 1.0・等しい力 %s）" % (dev, "あり" if ep else "なし"))
        addc("L8 ② 速さ", rate <= 0.2, "大きさの変わる速さ %.3f dB/秒（線 ≤ 0.2）" % rate)
        addc("L8 ③ 跳び", step <= 1.0, "重ね替えの 400 ms の跳び %.2f dB（線 ≤ 1.0）" % step)
        dev0, _, _ = sky_judge(P, False, wk)
        addc("L8 参考（振幅の直線のまま）", True, "等しい力にしない時の外れ %.2f dB（参考・陰性対照）" % dev0)
    # C7 ①（目標の段）
    lv = {}
    for n in names:
        sp = S3.get(n) or S2.get(n) or S1.get(n)
        if sp and "target_lufs" in sp:
            lv[n] = float(sp["target_lufs"])
    rout = [n for n in lv if n in core and n not in imp and n not in A.ULT and ((S3.get(n) or S2.get(n) or {}).get("group") in ("shot", "skill", "alt") or n in ("hit_dealt", "hit_surface"))]
    if rout:
        c7 = min(lv[n] for n in lv if n in imp) - max(lv[n] for n in rout)
        addc("C7 ①", c7 >= 3.0, "大事な音の段の最小 − いつもの音の最大 = %+.1f LU（線 ≥ +3）" % c7)
    return rows, cross, M


def report(rows, cross, title, all_rows=False):
    nf = sum(1 for _, res in rows for r in res if not r[1]) + sum(1 for r in cross if not r[1])
    L = ["## %s" % title, "", "不合格 **%d**（音ごと %d + 音どうし %d）" % (nf, sum(1 for _, res in rows for r in res if not r[1]), sum(1 for r in cross if not r[1])), "",
         "| 音 | 不合格 | 落ちた項目 |", "|---|---:|---|"]
    for n, res in rows:
        bad = [r for r in res if not r[1]]
        L.append("| `%s` | %d | %s |" % (n, len(bad), " ／ ".join("%s: %s" % (r[0], r[2]) for r in bad) or "—"))
    if all_rows:   # 🔴 通った行も数つきで（空振りの合格と見分ける = 証人・設計役の指摘 2026-11-29）
        L += ["", "### 通った行（--all-rows）", ""]
        for n, res in rows:
            L += ["- `%s` ✅ %s: %s" % (n, r[0], r[2]) for r in res if r[1]]
    L += ["", "### 音どうし", ""]
    for r in cross:
        L.append("- %s %s: %s" % ("✅" if r[1] else "❌", r[0], r[2]))
    return nf, "\n".join(L) + "\n"


def selftest():
    fs = 44100
    bad = 0
    t = np.arange(int(0.4 * fs)) / fs
    f = 600 * 2 ** (1.2 * t / t[-1])
    sw = np.sin(2 * np.pi * np.cumsum(f) / fs) * np.exp(-t / 0.3)
    g, n, lg = glide(sw, fs)
    print("%s H8 陰性対照（上がる純音 1.2 oct）glide %.2f（> 0.5 のはず）" % ("✅" if g > 0.5 else "🔴", g)); bad += 0 if g > 0.5 else 1
    nz = np.random.default_rng(1).standard_normal(len(t)) * np.exp(-t / 0.1)
    g2, _, _ = glide(nz, fs)
    print("%s H8 陽性（雑音の打ち）glide %.2f（≤ 0.5 のはず）" % ("✅" if g2 <= 0.5 else "🔴", g2)); bad += 0 if g2 <= 0.5 else 1
    st = np.sin(2 * np.pi * 440 * t) * np.exp(-t / 0.3)
    g3, _, _ = glide(st, fs)
    print("%s H8 陽性（同じ高さの純音）glide %.2f（≤ 0.5 のはず）" % ("✅" if g3 <= 0.5 else "🔴", g3)); bad += 0 if g3 <= 0.5 else 1
    y = np.random.default_rng(2).standard_normal(int(6 * fs)) * 0.05
    y[int(3 * fs):] *= 2.0   # +6 dB の段の跳び
    an = amb_numbers(y, fs)
    print("%s L4 陰性対照（+6 dB の跳び）step %.1f dB（> 3 のはず）" % ("✅" if an["step400"] > 3 else "🔴", an["step400"])); bad += 0 if an["step400"] > 3 else 1
    P = {"amb_morning": 1.0, "amb_day": 1.0, "amb_sunset": 1.0, "amb_night": 1.0}
    d1, _, _ = sky_judge(P, False, [[0, 0], [300, 0]])
    d2, _, _ = sky_judge(P, True, [[0, 0], [300, 0]])
    print("%s L8 振幅の直線 = 真ん中で沈む %.2f dB（> 1 のはず）/ 等しい力 %.2f dB（≤ 1 のはず）" % ("✅" if d1 > 1.0 and d2 <= 1.0 else "🔴", d1, d2)); bad += 0 if (d1 > 1.0 and d2 <= 1.0) else 1
    lo = np.sin(2 * np.pi * 60 * t) * np.exp(-t / 0.02)
    h = low_hold_ms(lo, fs)
    lo2 = np.sin(2 * np.pi * 60 * t) * np.exp(-t / 0.15)
    h2 = low_hold_ms(lo2, fs)
    print("%s H1 低音の持続 短い %.0f ms < 長い %.0f ms" % ("✅" if h < h2 else "🔴", h, h2)); bad += 0 if h < h2 else 1
    return 1 if bad else 0


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dir3", default=os.path.join(AUD, "new3"))
    ap.add_argument("--specs", default="")
    ap.add_argument("--cands", action="store_true")
    ap.add_argument("--only", default="")
    ap.add_argument("--md", default="")
    ap.add_argument("--json", default="")
    ap.add_argument("--title", default="")
    ap.add_argument("--selftest", action="store_true")
    ap.add_argument("--all-rows", action="store_true", help="通った行も数つきで出す（証人）")
    ap.add_argument("--with-picks", action="store_true", help="--cands の時: 同じ断片のほかの音の pick（cand3/<名前>__<pick>.wav）も差し込んで、音どうしの線（R8・R10・H10・H13 など）を作り直した相手どうしで読む（設計役の指摘 2026-11-29）")
    a = ap.parse_args()
    if a.selftest:
        return selftest()
    only = set(x for x in a.only.split(",") if x) or None
    if a.cands:
        D = json.load(open(a.specs, encoding="utf-8"))
        allbad = 0
        txts = []
        for s in D["sounds"]:
            if only and s["name"] not in only:
                continue
            for k in sorted(s["cands"]):
                p = os.path.join(AUD, "cand3", "%s__%s.wav" % (s["name"], k))
                if not os.path.isfile(p):
                    print("🔴 無い: %s" % p)
                    return 1
                # 候補は層の表が無い = 設計から数える（R1・L3）
                import xgear_sfx_render3 as R3m
                roles, rec = R3m.n_layers(s["cands"][k])
                sub = {s["name"]: p}
                ovr = [dict(s, _cand=k)]
                if a.with_picks:
                    for o in D["sounds"]:
                        if o["name"] == s["name"] or not o.get("pick"):
                            continue
                        q = os.path.join(AUD, "cand3", "%s__%s.wav" % (o["name"], o["pick"]))
                        if os.path.isfile(q):
                            sub[o["name"]] = q
                            ovr.append(o)
                rows, cross, _ = judge_all(a.dir3, {s["name"]}, sub, ovr, strict_files=False)
                for i, (n, res) in enumerate(rows):
                    res = [r for r in res if not (r[0] in ("R1 層", "L3 層") and "層の表が無い" in r[2])]
                    if n == s["name"]:
                        if s.get("loop"):
                            nl = 2 if n == "amb_wind" else 3
                            nr = 2 if (n in SKY or n == "amb_wind") else 1
                            res.append(("L3 層（設計）", len(roles) >= nl and len(rec) >= nr, "層 %d（%s）・録音 %d（線 = 層 ≥ %d・録音 ≥ %d）" % (len(roles), "/".join(roles), len(rec), nl, nr)))
                        else:
                            res.append(("R1 層（設計）", len(roles) >= 3 and all(r in roles for r in ("core", "body", "top")), "層 %d（%s）・録音 %d" % (len(roles), "/".join(roles), len(rec))))
                    rows[i] = (n, res)
                mine = [r for r in cross if s["name"] in r[2] or s["name"] in r[0]]
                nf, txt = report([(("%s__%s" % (n, k)), res) for n, res in rows], mine, "候補 %s__%s" % (s["name"], k), a.all_rows)
                allbad += nf
                txts.append(txt)
        out = "\n".join(txts)
        print(out)
        if a.md:
            open(a.md, "w", encoding="utf-8").write(out)
        return 0 if allbad == 0 else 2
    rows, cross, M = judge_all(a.dir3, only)
    nf, txt = report(rows, cross, a.title or "第 3 段の一式（基準 v3）", a.all_rows)
    print(txt)
    if a.md:
        os.makedirs(os.path.dirname(os.path.abspath(a.md)), exist_ok=True)
        open(a.md, "w", encoding="utf-8").write(txt)
    if a.json:
        json.dump({"fails": nf, "rows": [{"name": n, "res": res} for n, res in rows], "cross": cross,
                   "m": {n: {k: v for k, v in m.items() if isinstance(v, (int, float))} for n, m in M.items()}},
                  open(a.json, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    return 0 if nf == 0 else 2


if __name__ == "__main__":
    sys.exit(main())
