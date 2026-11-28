# -*- coding: utf-8 -*-
"""音の第 2 段（docs/78 §5z-4）の書き出し = Lumina SFX の録音の層を Python で重ね、低い胴・金属の鳴り・短い空間の尾を足して、段を揃える。

第 1 段（xgear_sfx_render.py = Lumina の中で層を混ぜる・data/audio/cc_sfx_specs.json・assets/audio/cc/new/）は上書きしない。
  設計   data/audio/cc_sfx_specs2.json（音ごとに候補 A / B / C・pick = 残した候補）
  出力   assets/audio/cc/new2/<名前>.wav（+ 版 <名前>_b.wav・_c.wav）/ 候補 assets/audio/cc/cand2/<名前>__<候補>.wav
  突合   data/audio/cc_sfx_manifest2.json（sha256・大きさ・設計の sha256・使った録音）
  素材   assets/audio/cc/cache2/（Lumina の 1 層の書き出しの控え = 設計のハッシュで引く・git の外）

層（layers）の書き方 — 1 層 = 1 つの波。全部の層を最大 1.0 に揃えてから gain_db を掛けて足す:
  {"role": "core|body|top|space", "src": "<Lumina の目録の id>", "macros": {...}, "params": {...}, "dur": 秒,   ← Lumina の録音・レシピ
   "syn": "sub|ring|crackle|whine|noise", ...}                                                              ← 自作の層（下の syn_*）
  共通の手当て: "gain_db"・"off_ms"（鳴り始め）・"onset": true（頭の無音を詰める = 打撃の頭を揃える・既定 true）・"trim_ms": [始め, 終わり]・
               "pitch_st"（速さで高さを変える）・"hpf"・"lpf"・"fade_in_ms"・"fade_out_ms"・"decay_ms"（この時定数で尾を早く消す・"hold_ms" の後から）・"rev": true（逆再生）
               "var": ["別の id", …]（版 b・c で芯の録音を替える）
  自作: sub    = 低い胴（正弦波・f0 → f1 Hz を glide_ms で・decay_ms で消える・"h2"/"h3" = 倍音・"drive" = 軽い飽和）
        ring   = 金属の鳴り（非整数比の減衰する部分音 "f": 基音・"ratios"・"decay_ms"・"spread" = 版ごとの揺らぎ）
        crackle= 弾ける高い成分（まばらな衝撃の列 "rate" 個/秒 を帯域 "band": [lo, hi] で・"decay_ms"）
        whine  = 上がる・下がる唸り（"f0" → "f1"・"len_ms"・"trem_hz" = 脈・"noise" = ざらつきの割合・"curve"）
        noise  = 帯域の雑音の打ち（"band"・"decay_ms"・"len_ms"）
空間（"room"）: {"t60_ms": 180, "wet_db": -13, "pre_ms": 8, "hpf": 350, "lpf": 5000} = 自作の短い部屋（減衰する雑音の応答を畳み込む・低音は送らない = 連射で濁らない）
全体（"bus"）: {"harm_db": -10（低音の倍音を足す = 小さなスピーカー）, "drive": 0〜（軽い飽和）, "low_shelf": [Hz, dB], "high_shelf": [Hz, dB], "tilt_db": …,
              "gate_tail_ms": 全体の尾をこの長さで閉じる, "len_ms": 全体の長さ（越えた分は 30 ms で消す）,
              "low_pulse": {"hz": 連射の速さ, "depth_db": -18, "width": 0.5, "center": 0.5, "split_hz": 300} = 300 Hz より下だけを弾の間で沈める（連射に重なる唸り）}
最後に第 1 段と同じ後の処理（xgear_sfx_render.post = 高域を切る・段を合わせる・真の最大を守る・尻を静かに）。

使い方:
  py -3 -X utf8 tools/audio/xgear_sfx_render2.py --cands [--only a,b]      候補を全部 cand2/ へ（表は書かない）
  py -3 -X utf8 tools/audio/xgear_sfx_render2.py [--only a,b]              pick の候補を new2/ へ（版つき）+ 突合の表
  py -3 -X utf8 tools/audio/xgear_sfx_render2.py --check                   new2/ を表と突き合わせる
  --specs <別の設計>・--out <別の出力先>（批評の陰性対照などの試し）
🔴 Node = C:/Program Files/nodejs/node.exe（v24）をこのコマンドの中だけ PATH の先頭へ。失敗した音を飛ばして続けない。
"""
import argparse
import hashlib
import json
import math
import os
import sys
import tempfile

import numpy as np
import soundfile as sf
from scipy.signal import butter, fftconvolve, sosfilt, sosfiltfilt

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, HERE)
import xgear_sfx_render as R1  # noqa: E402
from xgear_sfx_raw import render_design  # noqa: E402

for _s in (sys.stdout, sys.stderr):
    try:
        _s.reconfigure(encoding="utf-8", errors="replace")
    except Exception:  # noqa: BLE001
        pass

FS = 44100
SPECS2 = os.path.join(ROOT, "data", "audio", "cc_sfx_specs2.json")
MANIFEST2 = os.path.join(ROOT, "data", "audio", "cc_sfx_manifest2.json")
OUT_NEW2 = os.path.join(ROOT, "assets", "audio", "cc", "new2")
OUT_CAND2 = os.path.join(ROOT, "assets", "audio", "cc", "cand2")
CACHE2 = os.path.join(ROOT, "assets", "audio", "cc", "cache2")
VAR_SUFFIX = ["", "_b", "_c"]
_CAT = None


def catalog():
    global _CAT
    if _CAT is None:
        c = json.load(open(os.path.join(R1.DEF_LUMINA, "catalog.json"), encoding="utf-8"))
        _CAT = {x["id"]: x for x in c["sounds"]}
    return _CAT


def lumina_layer(src, macros=None, params=None, dur=None):
    """Lumina の 1 層を書き出して返す（控えがあれば読む）。返り = 波（モノ・44.1 kHz）"""
    if src not in catalog():
        raise RuntimeError("目録に無い id: %s" % src)
    lay = {"id": src}
    if macros:
        lay["macros"] = macros
    if params:
        lay["params"] = params
    if dur:
        lay["durationSec"] = dur
    key = hashlib.sha256(json.dumps(lay, sort_keys=True).encode("utf-8")).hexdigest()[:16]
    os.makedirs(CACHE2, exist_ok=True)
    p = os.path.join(CACHE2, "%s__%s.wav" % (src[:60], key))
    if os.path.isfile(p):
        y, fs = sf.read(p, dtype="float64", always_2d=True)
        return y.mean(axis=1)
    y, fs, _res = render_design({"id": "xg2-" + key, "layers": [lay]})
    if fs != FS:
        raise RuntimeError("標本の速さが違う: %s = %d" % (src, fs))
    sf.write(p, y, fs, subtype="FLOAT")
    return y


def _sos(y, kind, hz, order=2):
    if not hz or hz <= 0 or hz >= FS / 2 * 0.97:
        return y
    return sosfilt(butter(order, hz, btype=kind, fs=FS, output="sos"), y)


def _fade(y, in_ms=0.0, out_ms=0.0):
    y = y.copy()
    ki = min(len(y), int(in_ms / 1000 * FS))
    if ki > 1:
        y[:ki] *= 0.5 - 0.5 * np.cos(np.linspace(0, np.pi, ki))
    ko = min(len(y), int(out_ms / 1000 * FS))
    if ko > 1:
        y[-ko:] *= 0.5 + 0.5 * np.cos(np.linspace(0, np.pi, ko))
    return y


def _resample(y, st):
    if not st:
        return y
    k = 2.0 ** (st / 12.0)
    n = max(8, int(round(len(y) / k)))
    return np.interp(np.linspace(0, len(y) - 1, n), np.arange(len(y)), y)


def syn_sub(L, rng):
    n = int(float(L.get("len_ms", 160)) / 1000 * FS)
    t = np.arange(n) / FS
    f0, f1 = float(L.get("f0", 70)), float(L.get("f1", L.get("f0", 70)))
    g = float(L.get("glide_ms", 40)) / 1000
    f = f1 + (f0 - f1) * np.exp(-t / max(g, 1e-4))
    ph = 2 * math.pi * np.cumsum(f) / FS
    y = np.sin(ph) + float(L.get("h2", 0.0)) * np.sin(2 * ph) + float(L.get("h3", 0.0)) * np.sin(3 * ph)
    a = float(L.get("attack_ms", 2.0)) / 1000
    env = np.minimum(1.0, t / max(a, 1e-4)) * np.exp(-t / (float(L.get("decay_ms", 45)) / 1000))
    y = y * env
    d = float(L.get("drive", 0.0))
    if d > 0:
        y = np.tanh((1.0 + d) * y) / math.tanh(1.0 + d)
    return y


def syn_ring(L, rng):
    n = int(float(L.get("len_ms", 300)) / 1000 * FS)
    t = np.arange(n) / FS
    f = float(L.get("f", 620)) * (1.0 + float(L.get("spread", 0.0)) * rng.uniform(-1, 1))
    ratios = L.get("ratios", [1.0, 2.76, 5.40, 8.93])   # 棒・板の非整数比（整数比 = 電子音に聞こえる = 第 1 段の敵対役 8）
    dec = float(L.get("decay_ms", 90)) / 1000
    y = np.zeros(n)
    for i, r in enumerate(ratios):
        y += (0.7 ** i) * np.sin(2 * math.pi * f * r * t + rng.uniform(0, 6.28)) * np.exp(-t / (dec / (1.0 + 0.6 * i)))
    a = int(0.0008 * FS)
    y[:a] *= np.linspace(0, 1, a)
    return y


def syn_crackle(L, rng):
    n = int(float(L.get("len_ms", 120)) / 1000 * FS)
    t = np.arange(n) / FS
    rate = float(L.get("rate", 400))
    imp = (rng.random(n) < rate / FS).astype(np.float64) * rng.uniform(0.3, 1.0, n) * rng.choice([-1.0, 1.0], n)
    imp[0] = 1.0
    lo, hi = L.get("band", [2500, 9000])
    y = sosfilt(butter(2, [lo, min(hi, FS / 2 * 0.95)], btype="band", fs=FS, output="sos"), imp)
    return y * np.exp(-t / (float(L.get("decay_ms", 40)) / 1000))


def syn_noise(L, rng):
    n = int(float(L.get("len_ms", 120)) / 1000 * FS)
    t = np.arange(n) / FS
    lo, hi = L.get("band", [200, 4000])
    y = sosfilt(butter(2, [lo, min(hi, FS / 2 * 0.95)], btype="band", fs=FS, output="sos"), rng.standard_normal(n))
    a = float(L.get("attack_ms", 1.0)) / 1000
    return y * np.minimum(1.0, t / max(a, 1e-4)) * np.exp(-t / (float(L.get("decay_ms", 40)) / 1000))


def syn_whine(L, rng):
    n = int(float(L.get("len_ms", 300)) / 1000 * FS)
    t = np.arange(n) / FS
    u = (t / max(t[-1], 1e-6)) ** float(L.get("curve", 1.0))
    f0, f1 = float(L.get("f0", 120)), float(L.get("f1", 480))
    f = f0 * (f1 / f0) ** u
    ph = 2 * math.pi * np.cumsum(f) / FS
    y = np.sin(ph) + 0.35 * np.sin(2 * ph + 0.7) + 0.18 * np.sin(3 * ph + 1.3)
    tr = float(L.get("trem_hz", 0.0))
    if tr > 0:
        y *= 1.0 - float(L.get("trem_depth", 0.5)) * (0.5 + 0.5 * np.sin(2 * math.pi * tr * t * (1.0 + u)))
    nz = float(L.get("noise", 0.0))
    if nz > 0:
        lo, hi = L.get("band", [800, 6000])
        y = (1 - nz) * y + nz * 2.0 * sosfilt(butter(2, [lo, hi], btype="band", fs=FS, output="sos"), rng.standard_normal(n)) * (0.4 + 0.6 * u)
    shape = L.get("amp", "up")
    env = {"up": 0.15 + 0.85 * u, "down": 1.0 - 0.9 * u, "flat": np.ones(n)}[shape]
    return y * env


SYN = {"sub": syn_sub, "ring": syn_ring, "crackle": syn_crackle, "whine": syn_whine, "noise": syn_noise}


def make_layer(L, var, rng):
    """1 層の波（最大 1.0 に揃えた後・gain の前）と、鳴り始めの標本を返す。"""
    if "syn" in L:
        Lv = dict(L)
        if var > 0 and L["syn"] == "sub":
            Lv["f0"] = float(L.get("f0", 70)) * (1.0 + 0.03 * rng.uniform(-1, 1))
            Lv["decay_ms"] = float(L.get("decay_ms", 45)) * (1.0 + 0.08 * rng.uniform(-1, 1))
        if var > 0 and L["syn"] == "ring" and L.get("var_f"):
            # 音の第 3 段 敵対役 2-4（版の部分音を変える）= 書いた層だけ（"var_f" の無い鳴りは前のまま = 乱数の数も変えない）
            Lv["f"] = float(L.get("f", 1000)) * (1.0 + float(L["var_f"]) * rng.uniform(-1, 1))
            Lv["decay_ms"] = float(L.get("decay_ms", 200)) * (1.0 + 0.15 * rng.uniform(-1, 1))
        y = SYN[L["syn"]](Lv, rng)
    else:
        src = L["src"]
        if var > 0 and L.get("var"):
            alts = L["var"]
            src = alts[(var - 1) % len(alts)]
        y = lumina_layer(src, L.get("macros"), L.get("params"), L.get("dur"))
        if L.get("onset", True):
            pk = float(np.abs(y).max()) + 1e-12
            on = np.nonzero(np.abs(y) >= pk * 10 ** (-34 / 20))[0]
            k = max(0, int(on[0]) - int(0.0015 * FS)) if len(on) else 0
            y = y[k:]
    if L.get("rev"):
        y = y[::-1].copy()
    if L.get("trim_ms"):
        a, b = L["trim_ms"]
        y = y[int(a / 1000 * FS): int(b / 1000 * FS)]
    st = float(L.get("pitch_st", 0) or 0)
    if var > 0 and "syn" not in L:
        st += float(L.get("var_st", 0.35)) * rng.uniform(-1, 1)
    y = _resample(y, st)
    y = _sos(y, "high", float(L.get("hpf", 0) or 0))
    y = _sos(y, "low", float(L.get("lpf", 0) or 0))
    if float(L.get("decay_ms", 0) or 0) > 0 and "syn" not in L:
        t = np.arange(len(y)) / FS
        h = float(L.get("hold_ms", 0) or 0) / 1000
        y = y * np.exp(-np.maximum(0.0, t - h) / (float(L["decay_ms"]) / 1000))
    y = _fade(y, float(L.get("fade_in_ms", 0) or 0), float(L.get("fade_out_ms", 4) or 0))
    pk = float(np.abs(y).max())
    if pk > 0:
        y = y / pk
    g = float(L.get("gain_db", 0.0))
    off = float(L.get("off_ms", 0.0))
    if var > 0:
        g += 0.8 * rng.uniform(-1, 1)
        if L.get("role") != "core":
            off = max(0.0, off + 2.0 * rng.uniform(-1, 1))
    return y * 10 ** (g / 20), int(off / 1000 * FS)


def room(dry, P, rng):
    """自作の短い部屋 = 減衰する帯域の雑音の応答（初めの反射 3 つ + 尾）を畳み込む。低音は送らない。"""
    t60 = float(P.get("t60_ms", 180)) / 1000
    n = int(min(1.2, t60 * 1.6) * FS)
    t = np.arange(n) / FS
    ir = rng.standard_normal(n) * np.exp(-6.91 * t / t60)
    for k_ms, a in ((7.0, 0.7), (13.0, 0.5), (23.0, 0.35)):
        ir[int(k_ms / 1000 * FS)] += a * 6.0
    ir = _sos(_sos(ir, "high", float(P.get("hpf", 350))), "low", float(P.get("lpf", 5000)))
    ir /= math.sqrt(float(np.sum(ir ** 2))) + 1e-12
    send = _sos(dry, "high", float(P.get("hpf", 350)))
    wet = fftconvolve(send, ir)
    pre = int(float(P.get("pre_ms", 8)) / 1000 * FS)
    out = np.zeros(max(len(dry), pre + len(wet)))
    out[: len(dry)] += dry
    out[pre: pre + len(wet)] += wet * 10 ** (float(P.get("wet_db", -13)) / 20)
    return out


def shelf(y, hz, gain_db, high=False):
    """RBJ の棚"""
    from scipy.signal import lfilter
    A = 10 ** (gain_db / 40.0)
    w0 = 2 * math.pi * hz / FS
    cs, sn = math.cos(w0), math.sin(w0)
    al = sn / 2 * math.sqrt(2.0)
    s2 = 2 * math.sqrt(A) * al
    if high:
        b = [A * ((A + 1) + (A - 1) * cs + s2), -2 * A * ((A - 1) + (A + 1) * cs), A * ((A + 1) + (A - 1) * cs - s2)]
        a = [(A + 1) - (A - 1) * cs + s2, 2 * ((A - 1) - (A + 1) * cs), (A + 1) - (A - 1) * cs - s2]
    else:
        b = [A * ((A + 1) - (A - 1) * cs + s2), 2 * A * ((A - 1) - (A + 1) * cs), A * ((A + 1) - (A - 1) * cs - s2)]
        a = [(A + 1) + (A - 1) * cs + s2, -2 * ((A - 1) + (A + 1) * cs), (A + 1) + (A - 1) * cs - s2]
    return lfilter(np.array(b) / a[0], np.array(a) / a[0], y)


def bus(y, B):
    if not B:
        return y
    if B.get("low_shelf"):
        y = shelf(y, float(B["low_shelf"][0]), float(B["low_shelf"][1]), False)
    if B.get("high_shelf"):
        y = shelf(y, float(B["high_shelf"][0]), float(B["high_shelf"][1]), True)
    if B.get("harm_db") is not None:
        # 低音の倍音 = 180 Hz より下を非対称に歪ませ、180〜700 Hz だけを足す（基音が出ない小さなスピーカーでも胴が聞こえる）
        lo = sosfiltfilt(butter(4, 180, btype="low", fs=FS, output="sos"), y)
        pk = float(np.abs(lo).max()) + 1e-12
        z = lo / pk
        z = np.tanh(2.5 * z) + 0.35 * (z * z - np.mean(z * z))
        z = sosfilt(butter(2, [180, 700], btype="band", fs=FS, output="sos"), z)
        y = y + z * pk * 10 ** (float(B["harm_db"]) / 20)
    d = float(B.get("drive", 0) or 0)
    if d > 0:
        pk = float(np.abs(y).max()) + 1e-12
        y = np.tanh((1.0 + d) * y / pk) / math.tanh(1.0 + d) * pk
    lp = B.get("low_pulse")
    if lp:
        # 🔴 音の第 2 段 批評 第 2 ラウンド（役 B 11・xgear_sfx_burst2.py で測って アサルトの撃ち始め 12.5 dB < W8 の線 14）:
        # 連射に重なる音（溜めの唸り）の 300 Hz より下だけを、弾の刻み（位相 0 = 弾）の間の窪みで沈める = 低音の量（W1 = 50 ms の最大）は残し、弾と弾の谷を埋めない。
        # 分け方 = 零位相の低域通過と、その残り（足すと元に戻る）。窪み = 位相 center を中心に幅 width（間の割合）の上げ下げの余弦。
        hz = float(lp["hz"])
        floor = 10 ** (float(lp.get("depth_db", -18.0)) / 20)
        width = float(lp.get("width", 0.5))
        center = float(lp.get("center", 0.5))
        low = sosfiltfilt(butter(4, float(lp.get("split_hz", 300.0)), btype="low", fs=FS, output="sos"), y)
        ph = (np.arange(len(y)) / FS * hz) % 1.0
        dist = np.abs(((ph - center + 0.5) % 1.0) - 0.5)
        x = np.clip(dist / max(width / 2, 1e-6), 0.0, 1.0)
        dip = 0.5 + 0.5 * np.cos(np.pi * x)
        y = (y - low) + low * (1.0 - (1.0 - floor) * dip)
    return y


def build(cand, var=0, seed=0):
    """候補の設計 → 後の処理の前の波"""
    rng = np.random.default_rng(1000 * var + seed + 17)
    parts = []
    for L in cand["layers"]:
        y, off = make_layer(L, var, rng)
        parts.append((off, y))
    n = max(off + len(y) for off, y in parts)
    mix = np.zeros(n)
    for off, y in parts:
        mix[off: off + len(y)] += y
    if cand.get("room"):
        mix = room(mix, cand["room"], np.random.default_rng(seed + 5 + 31 * var))
    B = cand.get("bus") or {}
    mix = bus(mix, B)
    if B.get("len_ms"):
        k = int(float(B["len_ms"]) / 1000 * FS)
        if len(mix) > k:
            mix = _fade(mix[:k], 0, float(B.get("gate_tail_ms", 30)))
    return mix


def n_layers(cand):
    roles = [L.get("role", "?") for L in cand["layers"]] + (["space"] if cand.get("room") else [])
    rec = [L["src"] for L in cand["layers"] if "src" in L and catalog().get(L["src"], {}).get("recording")]
    return roles, rec


def finish(spec, cand, var=0):
    y = build(cand, var, seed=int(hashlib.sha256(spec["name"].encode()).hexdigest()[:6], 16) % 9973)
    s1 = {"name": spec["name"], "target_lufs": spec["target_lufs"], "lpf_hz": spec.get("lpf_hz", 0), "post": dict(cand.get("post") or {}), "pri": spec.get("pri", 3)}
    y, info = R1.post(y, FS, s1, {"tail_quiet": True, "release_auto": True, "declick_ms": 0})
    return y, info


def cand_sha(spec, cand):
    key = {"cand": cand, "target_lufs": spec["target_lufs"], "lpf_hz": spec.get("lpf_hz", 0), "variants": spec.get("variants", 1)}
    return hashlib.sha256(json.dumps(key, sort_keys=True, ensure_ascii=False).encode("utf-8")).hexdigest()


def write16(p, y):
    sf.write(p, np.clip(y, -1.0, 1.0), FS, subtype="PCM_16")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--specs", default=SPECS2)
    ap.add_argument("--only", default="")
    ap.add_argument("--cands", action="store_true")
    ap.add_argument("--check", action="store_true")
    ap.add_argument("--out", default="")
    a = ap.parse_args()
    ok, v = R1.node_version_ok(R1.DEF_NODE)
    if not ok and not a.check:
        print("🔴 Node が 22.12 に足りない: %s" % v)
        return 1
    D = json.load(open(a.specs, encoding="utf-8"))
    only = set(x for x in a.only.split(",") if x)
    sounds = [s for s in D["sounds"] if not only or s["name"] in only]
    if only - set(s["name"] for s in sounds):
        print("🔴 設計に無い名前: %s" % sorted(only - set(s["name"] for s in sounds)))
        return 1
    if a.check:
        man = json.load(open(MANIFEST2, encoding="utf-8")) if os.path.isfile(MANIFEST2) else {"sounds": {}}
        bad = 0
        for s in sounds:
            m = man["sounds"].get(s["name"])
            if not s.get("pick") or s["pick"] not in (s.get("cands") or {}):
                print("🔴 %s: 設計に候補と pick が無い（断片がまだ = tools/audio/xgear_sfx_merge2.py --strict）" % s["name"]); bad += 1; continue
            cand = s["cands"][s["pick"]]
            if not m or m.get("design_sha256") != cand_sha(s, cand):
                print("🔴 %s: 表に無い・設計が変わった（書き出し直しが要る）" % s["name"]); bad += 1; continue
            for sfx, fm in zip(VAR_SUFFIX, m["files"]):
                p = os.path.join(OUT_NEW2, s["name"] + sfx + ".wav")
                if not os.path.isfile(p) or R1.sha256_file(p) != fm["sha256"]:
                    print("🔴 %s: WAV が無い・表と違う" % (s["name"] + sfx)); bad += 1
        print("[SFX2-CHECK] %s 音 %d・違い %d" % ("✅" if not bad else "🔴", len(sounds), bad))
        return 1 if bad else 0
    out_c = a.out or OUT_CAND2
    out_n = a.out or OUT_NEW2
    os.makedirs(out_c if a.cands else out_n, exist_ok=True)
    man = json.load(open(MANIFEST2, encoding="utf-8")) if (os.path.isfile(MANIFEST2) and not a.out) else {"doc": "音の第 2 段の突合の表（tools/audio/xgear_sfx_render2.py が書く・WAV は git に入れない）", "sounds": {}}
    for s in sounds:
        ks = sorted(s["cands"].keys()) if a.cands else [s["pick"]]
        for k in ks:
            cand = s["cands"][k]
            roles, rec = n_layers(cand)
            nv = 1 if a.cands else int(s.get("variants", 1))
            files = []
            for vi in range(nv):
                try:
                    y, info = finish(s, cand, vi)
                except Exception as e:  # noqa: BLE001
                    print("🔴 %s 候補 %s 版 %d: %s" % (s["name"], k, vi, e))
                    return 1
                p = os.path.join(out_c, "%s__%s.wav" % (s["name"], k)) if a.cands else os.path.join(out_n, s["name"] + VAR_SUFFIX[vi] + ".wav")
                write16(p, y)
                files.append({"file": os.path.basename(p), "sha256": R1.sha256_file(p), "ms": round(1000.0 * len(y) / FS, 1), "lufs": info.get("lufs_after"), "tpeak_db": info.get("tpeak_db"),
                              "limit_db": info.get("limit_db"), "peak_short_db": info.get("peak_short_db")})
            f0 = files[0]
            print("%s %-18s 候補 %s: %5.0f ms・%.1f LUFS・真の最大 %.1f（削り %.1f・足りない %.1f）・層 %d（%s）・録音 %d%s" % (
                "cand" if a.cands else "new2", s["name"], k, f0["ms"], f0["lufs"], f0["tpeak_db"], f0["limit_db"], f0["peak_short_db"], len(roles), "/".join(roles), len(rec), "・版 %d" % nv if nv > 1 else ""))
            if not a.cands:
                man["sounds"][s["name"]] = {"pick": k, "design_sha256": cand_sha(s, cand), "roles": roles, "recordings": rec, "files": files,
                                            "credits": sorted(set((catalog()[r]["recording"].get("title") or "") + " / " + (catalog()[r]["recording"].get("author") or "") for r in rec))}
    if not a.cands and not a.out:
        json.dump(man, open(MANIFEST2, "w", encoding="utf-8"), ensure_ascii=False, indent=1, sort_keys=True)
        print("[SFX2] 表 %s（%d 音）" % (os.path.relpath(MANIFEST2, ROOT), len(man["sounds"])))
    return 0


if __name__ == "__main__":
    sys.exit(main())
