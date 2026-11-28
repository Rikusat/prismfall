# -*- coding: utf-8 -*-
"""音の第 3 段（docs/78 §5z-5・基準 = tools/look/beta/sfx3/CRITERIA3.md）の書き出し。

第 2 段の書き出し（xgear_sfx_render2.py）の層の作り（Lumina の録音の層・自作の sub / ring / crackle / whine / noise・room・bus）をそのまま使い、次を足す:
  1. ループ（"loop": true・"loop_sec": 長さ秒）= 録音の層は長さまで敷き詰める（始めの位置を乱数で変え 0.8 秒の等しい力の重ね）・自作の層は長さどおりに作る・
     最後に尻 "wrap_ms"（既定 1500）を頭へ等しい力で重ねて輪を閉じる → 第 1 段と同じ後の処理（loop = 輪のまま）。
  2. まばらな粒（層に "every_s": [最短, 最長] か "times": [秒…]）= 一発の層を長さの中へ何回も置く（高さ "pitch_jitter_st"・大きさ "gain_jitter_db" の揺らし）。
  3. 自作の層を足す: creak = 軋み（止まって滑る = 速さの揺れる衝撃の列を 2〜3 の共鳴で鳴らす）/ air = 空気の層（帯の雑音・ゆっくりした大きさの揺れ）/
     pulse = 脈のある唸り（帯の雑音か正弦を "rate_hz" で揺らす = 回る羽・機械の脈）。
  4. 層ごとの力の表（基準 v3 H11）= 置いた層ごとの全体の力の割合と 300 Hz より下の力の割合・録音か自作か → 突合の表に書く（room と bus の前の近似 = 書いておく）。

  設計   data/audio/cc_sfx_specs3.json（断片 data/audio/specs3_parts/<群>.json → tools/audio/xgear_sfx_merge3.py）
  出力   assets/audio/cc/new3/<名前>.wav（+ 版 _b・_c）/ 候補 assets/audio/cc/cand3/<名前>__<候補>.wav
  突合   data/audio/cc_sfx_manifest3.json（sha256・大きさ・設計の sha256・使った録音・層ごとの力）
  素材   assets/audio/cc/cache2/（第 2 段と同じ控え）

使い方:
  py -3 -X utf8 tools/audio/xgear_sfx_render3.py --specs <断片> --cands [--only a,b]   候補を全部 cand3/ へ
  py -3 -X utf8 tools/audio/xgear_sfx_render3.py [--specs <断片>] [--only a,b] [--out <dir>]   pick の候補を new3/ へ（版つき）+ 突合の表（--out の時は表を書かない）
  py -3 -X utf8 tools/audio/xgear_sfx_render3.py --check                                     new3/ を表と突き合わせる
  py -3 -X utf8 tools/audio/xgear_sfx_render3.py --selftest
🔴 Node = C:/Program Files/nodejs/node.exe（v24）を道具がそのコマンドの中だけで使う（PC の PATH は触らない）。失敗した音を飛ばして続けない。
"""
import argparse
import hashlib
import json
import math
import os
import sys

import numpy as np
import soundfile as sf
from scipy.signal import butter, lfilter, sosfilt, sosfiltfilt

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, HERE)
import xgear_sfx_render as R1  # noqa: E402
import xgear_sfx_render2 as R2  # noqa: E402

for _s in (sys.stdout, sys.stderr):
    try:
        _s.reconfigure(encoding="utf-8", errors="replace")
    except Exception:  # noqa: BLE001
        pass

FS = R2.FS
SPECS3 = os.path.join(ROOT, "data", "audio", "cc_sfx_specs3.json")
MANIFEST3 = os.path.join(ROOT, "data", "audio", "cc_sfx_manifest3.json")
OUT_NEW3 = os.path.join(ROOT, "assets", "audio", "cc", "new3")
OUT_CAND3 = os.path.join(ROOT, "assets", "audio", "cc", "cand3")
VAR_SUFFIX = R2.VAR_SUFFIX


# ---- 自作の層（第 3 段で足す物）----
def syn_creak(L, rng):
    """軋み = 止まって滑る（stick-slip）= 速さ "rate" 個/秒（"rate1" へ変わる・"jitter" で揺れる）の衝撃の列を、共鳴 "res": [[Hz, Q], …] で鳴らす。"""
    n = int(float(L.get("len_ms", 600)) / 1000 * FS)
    t = np.arange(n) / FS
    r0, r1 = float(L.get("rate", 40)), float(L.get("rate1", L.get("rate", 40)))
    jit = float(L.get("jitter", 0.35))
    imp = np.zeros(n)
    tt = 0.0
    u = 0.0
    while tt < n / FS:
        u = tt / max(n / FS, 1e-6)
        r = r0 + (r1 - r0) * u
        k = int(tt * FS)
        if k < n:
            imp[k] += rng.uniform(0.4, 1.0) * (1.0 - 0.5 * float(L.get("fade", 0.0)) * u)
        tt += (1.0 / max(r, 1.0)) * (1.0 + jit * rng.uniform(-1, 1))
    y = np.zeros(n)
    for hz, q in L.get("res", [[180, 8], [520, 10], [1300, 12]]):
        w0 = 2 * math.pi * float(hz) / FS
        al = math.sin(w0) / (2 * float(q))
        b = np.array([al, 0.0, -al])
        a = np.array([1 + al, -2 * math.cos(w0), 1 - al])
        y += lfilter(b / a[0], a / a[0], imp) * (1.0 / max(1.0, float(hz) / 400.0) ** 0.3)
    nz = float(L.get("noise", 0.25))
    if nz > 0:
        lo, hi = L.get("band", [300, 3000])
        y += nz * float(np.abs(y).max() + 1e-9) * sosfilt(butter(2, [lo, min(hi, FS / 2 * 0.95)], btype="band", fs=FS, output="sos"), rng.standard_normal(n)) * (imp > 0).cumsum().clip(0, 1)
    a = float(L.get("attack_ms", 20)) / 1000
    rel = float(L.get("release_ms", 120)) / 1000
    env = np.minimum(1.0, t / max(a, 1e-4)) * np.minimum(1.0, (t[-1] - t) / max(rel, 1e-4))
    return y * env


def syn_air(L, rng):
    """空気の層 = 帯 "band" の雑音（"tilt" = 高い方を下げる dB/オクターブ）に、ゆっくりした大きさの揺れ（"mod_hz" ぐらいの速さの乱れ歩き・深さ "mod_db"）。"""
    n = int(float(L.get("len_ms", 4000)) / 1000 * FS)
    lo, hi = L.get("band", [80, 3000])
    z = rng.standard_normal(n)
    z = np.cumsum(z) * 0.02 + z * float(L.get("white", 0.6))   # 赤みを足す（風の低い力）
    z = sosfilt(butter(2, [max(20.0, lo), min(hi, FS / 2 * 0.95)], btype="band", fs=FS, output="sos"), z - np.mean(z))
    tilt = float(L.get("tilt", 0.0))
    if tilt:
        z = R2.shelf(z, max(lo * 2, 400.0), tilt * 3.0, True)
    mh = float(L.get("mod_hz", 0.15))
    md = float(L.get("mod_db", 6.0))
    k = max(4, int(n / FS * mh * 4) + 4)
    pts = rng.uniform(-1, 1, k)
    env_db = np.interp(np.linspace(0, k - 1, n), np.arange(k), pts) * md / 2
    from scipy.ndimage import uniform_filter1d
    env_db = uniform_filter1d(env_db, size=max(1, int(FS / max(mh, 0.01) / 4)), mode="wrap")
    return z * 10 ** (env_db / 20)


def syn_pulse(L, rng):
    """脈のある唸り = 帯 "band" の雑音（"tone_hz" を足すと正弦を混ぜる・"tone_mix"）を "rate_hz" の脈（深さ "depth" 0〜1）で揺らす・頭 "attack_ms"・尾 "decay_ms"。"""
    n = int(float(L.get("len_ms", 400)) / 1000 * FS)
    t = np.arange(n) / FS
    lo, hi = L.get("band", [120, 900])
    z = sosfilt(butter(2, [lo, min(hi, FS / 2 * 0.95)], btype="band", fs=FS, output="sos"), rng.standard_normal(n))
    z /= float(np.abs(z).max()) + 1e-9
    tone = float(L.get("tone_hz", 0.0))
    if tone > 0:
        mix = float(L.get("tone_mix", 0.3))
        z = (1 - mix) * z + mix * np.sin(2 * math.pi * tone * t + rng.uniform(0, 6.28))
    rate = float(L.get("rate_hz", 30.0))
    dep = float(L.get("depth", 0.6))
    am = 1.0 - dep * (0.5 + 0.5 * np.sin(2 * math.pi * rate * t))
    a = float(L.get("attack_ms", 30)) / 1000
    env = np.minimum(1.0, t / max(a, 1e-4)) * np.exp(-np.maximum(0.0, t - float(L.get("hold_ms", 0)) / 1000) / (float(L.get("decay_ms", 200)) / 1000))
    return z * am * env


SYN3 = dict(R2.SYN)
SYN3.update({"creak": syn_creak, "air": syn_air, "pulse": syn_pulse})
R2.SYN.update({"creak": syn_creak, "air": syn_air, "pulse": syn_pulse})   # make_layer は R2.SYN を引く


def _xfade_concat(a, b, k):
    if k <= 0 or len(a) < k or len(b) < k:
        return np.concatenate([a, b])
    th = np.linspace(0, np.pi / 2, k)
    mid = a[-k:] * np.cos(th) + b[:k] * np.sin(th)
    return np.concatenate([a[:-k], mid, b[k:]])


def tile(y, n, rng, xf_s=0.8):
    """録音を長さ n まで敷き詰める（始めの位置を乱数で・等しい力の重ね）"""
    k = int(xf_s * FS)
    if len(y) >= n + k:
        o = int(rng.uniform(0, len(y) - n - k)) if len(y) - n - k > 0 else 0
        return y[o:o + n]
    out = y.copy()
    while len(out) < n + k:
        o = int(rng.uniform(0, max(1, len(y) // 3)))
        out = _xfade_concat(out, y[o:], min(k, max(1, (len(y) - o) // 3)))
    return out[:n]


def make_layer3(L, var, rng, loop_n=0):
    """1 層（最大 1.0 に揃えた後・gain を掛けた波）と鳴り始めの標本。ループの層は長さ loop_n まで敷く / 粒の層は何回も置く。"""
    if L.get("every_s") or L.get("times"):
        L1 = {k: v for k, v in L.items() if k not in ("every_s", "times", "gain_jitter_db", "pitch_jitter_st", "first_s")}
        L1["gain_db"] = 0.0
        L1["off_ms"] = 0.0
        y1, _ = R2.make_layer(L1, var, rng)
        total = loop_n if loop_n > 0 else int(float(L.get("span_ms", 2000)) / 1000 * FS)
        out = np.zeros(total + len(y1) + 8)
        times = list(L.get("times") or [])
        if not times:
            lo, hi = L["every_s"]
            tt = float(L.get("first_s", rng.uniform(0, hi)))
            while tt < total / FS:
                times.append(tt)
                tt += rng.uniform(float(lo), float(hi))
        gj = float(L.get("gain_jitter_db", 3.0))
        pj = float(L.get("pitch_jitter_st", 1.0))
        for tt in times:
            z = R2._resample(y1, pj * rng.uniform(-1, 1)) * 10 ** ((-gj * rng.uniform(0, 1)) / 20)
            k = int(float(tt) * FS)
            if k < len(out):
                m = min(len(z), len(out) - k)
                out[k:k + m] += z[:m]
        if loop_n > 0:   # 輪 = 長さを越えた分は頭へ巻き戻す
            spill = out[loop_n:]
            out = out[:loop_n].copy()
            out[:len(spill)] += spill[:loop_n]
        pk = float(np.abs(out).max())
        if pk > 0:
            out /= pk
        return out * 10 ** (float(L.get("gain_db", 0.0)) / 20), int(float(L.get("off_ms", 0.0)) / 1000 * FS)
    if loop_n > 0:
        Lw = dict(L)
        if "syn" in L:
            Lw["len_ms"] = 1000.0 * loop_n / FS + 50
        Lw["fade_out_ms"] = 0
        y, off = R2.make_layer(Lw, var, rng)
        if "syn" not in L:
            y = tile(y, loop_n, rng)
        else:
            y = y[:loop_n] if len(y) >= loop_n else np.pad(y, (0, loop_n - len(y)))
        return y, 0
    return R2.make_layer(L, var, rng)


def build3(spec, cand, var=0, seed=0):
    """候補の設計 → 後の処理の前の波・層ごとの力の表"""
    rng = np.random.default_rng(1000 * var + seed + 17)
    loop = bool(spec.get("loop"))
    wrap = int(float(cand.get("wrap_ms", 1500)) / 1000 * FS) if loop else 0
    loop_n = int(float(spec.get("loop_sec", 30)) * FS) + wrap if loop else 0
    parts = []
    for L in cand["layers"]:
        y, off = make_layer3(L, var, rng, loop_n)
        parts.append((off, y, L))
    n = loop_n if loop else max(off + len(y) for off, y, _ in parts)
    mix = np.zeros(n)
    acct = []
    lo_sos = butter(4, 300, btype="low", fs=FS, output="sos")
    for off, y, L in parts:
        seg = y[: max(0, n - off)]
        mix[off: off + len(seg)] += seg
    tot = float(np.sum(mix ** 2)) + 1e-20
    mlo = sosfiltfilt(lo_sos, mix)
    tlo = float(np.sum(mlo ** 2)) + 1e-20
    for off, y, L in parts:
        seg = np.zeros(n)
        s = y[: max(0, n - off)]
        seg[off: off + len(s)] = s
        e = float(np.sum(seg * mix)) / tot          # 重なりを含めた割り当て（和 = 1）
        el = float(np.sum(sosfiltfilt(lo_sos, seg) * mlo)) / tlo
        rec = ("src" in L) and bool(R2.catalog().get(L["src"], {}).get("recording"))
        acct.append({"role": L.get("role", "?"), "kind": "rec" if rec else ("syn" if "syn" in L else "lumina"), "src": L.get("src") or L.get("syn"),
                     "e_pct": round(100 * e, 1), "low_e_pct": round(100 * el, 1)})
    if cand.get("room"):
        mix = R2.room(mix, cand["room"], np.random.default_rng(seed + 5 + 31 * var))
        if loop:   # 部屋の尾は頭へ巻く
            spill = mix[n:]
            mix = mix[:n].copy()
            mix[:len(spill)] += spill[:n]
    B = cand.get("bus") or {}
    mix = R2.bus(mix, B)
    if not loop and B.get("len_ms"):
        k = int(float(B["len_ms"]) / 1000 * FS)
        if len(mix) > k:
            mix = R2._fade(mix[:k], 0, float(B.get("gate_tail_ms", 30)))
    if loop:
        L0 = n - wrap
        th = np.linspace(0, np.pi / 2, wrap)
        head = mix[:wrap] * np.sin(th) + mix[L0:L0 + wrap] * np.cos(th)
        mix = np.concatenate([head, mix[wrap:L0]])
    return mix, acct


def n_layers(cand):
    roles = [L.get("role", "?") for L in cand["layers"]] + (["space"] if cand.get("room") else [])
    rec = [L["src"] for L in cand["layers"] if "src" in L and R2.catalog().get(L["src"], {}).get("recording")]
    return roles, rec


def finish3(spec, cand, var=0):
    y, acct = build3(spec, cand, var, seed=int(hashlib.sha256(spec["name"].encode()).hexdigest()[:6], 16) % 9973)
    loop = bool(spec.get("loop"))
    s1 = {"name": spec["name"], "target_lufs": spec["target_lufs"], "lpf_hz": spec.get("lpf_hz", 0), "post": dict(cand.get("post") or {}), "pri": spec.get("pri", 3), "loop": loop}
    if loop:
        y, info = R1.post(y, FS, s1, {})
    else:
        y, info = R1.post(y, FS, s1, {"tail_quiet": True, "release_auto": True, "declick_ms": 0})
    return y, info, acct


def cand_sha(spec, cand):
    key = {"cand": cand, "target_lufs": spec["target_lufs"], "lpf_hz": spec.get("lpf_hz", 0), "variants": spec.get("variants", 1),
           "loop": bool(spec.get("loop")), "loop_sec": spec.get("loop_sec")}
    return hashlib.sha256(json.dumps(key, sort_keys=True, ensure_ascii=False).encode("utf-8")).hexdigest()


def selftest():
    bad = 0
    rng = np.random.default_rng(3)
    c = syn_creak({"len_ms": 500, "rate": 30, "rate1": 60}, rng)
    a = syn_air({"len_ms": 3000, "band": [80, 2000]}, rng)
    p = syn_pulse({"len_ms": 400, "rate_hz": 25}, rng)
    for nm, y, ms in (("creak", c, 500), ("air", a, 3000), ("pulse", p, 400)):
        ok = abs(len(y) / FS * 1000 - ms) < 2 and np.isfinite(y).all() and float(np.abs(y).max()) > 0
        print("%s %s 長さ %.0f ms" % ("✅" if ok else "🔴", nm, len(y) / FS * 1000))
        bad += 0 if ok else 1
    spec = {"name": "selftest_loop", "loop": True, "loop_sec": 6, "target_lufs": -38}
    cand = {"layers": [{"role": "core", "syn": "air", "band": [100, 3000], "gain_db": 0}, {"role": "body", "syn": "air", "band": [40, 300], "gain_db": -3},
                       {"role": "top", "syn": "ring", "f": 2400, "decay_ms": 60, "len_ms": 300, "every_s": [1.0, 2.0], "gain_db": -12}]}
    y, info, acct = finish3(spec, cand)
    seam = float(abs(y[0] - y[-1]) / (np.mean(np.abs(np.diff(y))) + 1e-12))
    ok = abs(len(y) / FS - 6.0) < 0.01 and seam <= 3.0 and abs(info["lufs_after"] - (-38)) < 0.6 and abs(sum(x["e_pct"] for x in acct) - 100) < 1.5
    print("%s ループ 長さ %.2f 秒・継ぎ目の比 %.2f・%.1f LUFS・層の力の和 %.1f%%" % ("✅" if ok else "🔴", len(y) / FS, seam, info["lufs_after"], sum(x["e_pct"] for x in acct)))
    bad += 0 if ok else 1
    # 陰性対照: 輪を閉じない（wrap 0）と継ぎ目が跳ぶ
    y2, _, _ = finish3(spec, dict(cand, wrap_ms=0))
    seam2 = float(abs(y2[0] - y2[-1]) / (np.mean(np.abs(np.diff(y2))) + 1e-12))
    print("%s 陰性対照（輪を閉じない）継ぎ目の比 %.2f（閉じた %.2f より大きいはず）" % ("✅" if seam2 > seam else "🔴", seam2, seam))
    bad += 0 if seam2 > seam else 1
    return 1 if bad else 0


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--specs", default=SPECS3)
    ap.add_argument("--only", default="")
    ap.add_argument("--cands", action="store_true")
    ap.add_argument("--check", action="store_true")
    ap.add_argument("--out", default="")
    ap.add_argument("--selftest", action="store_true")
    a = ap.parse_args()
    if a.selftest:
        return selftest()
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
        man = json.load(open(MANIFEST3, encoding="utf-8")) if os.path.isfile(MANIFEST3) else {"sounds": {}}
        bad = 0
        nopick = []
        for s in sounds:
            m = man["sounds"].get(s["name"])
            if not s.get("pick") or s["pick"] not in (s.get("cands") or {}):
                nopick.append(s["name"]); continue   # 設計役がまだ返していない音 = 取り込まない（29 も同じ・数に出す）
            cand = s["cands"][s["pick"]]
            if not m or m.get("design_sha256") != cand_sha(s, cand):
                print("🔴 %s: 表に無い・設計が変わった（書き出し直しが要る）" % s["name"]); bad += 1; continue
            for sfx, fm in zip(VAR_SUFFIX, m["files"]):
                p = os.path.join(OUT_NEW3, s["name"] + sfx + ".wav")
                if not os.path.isfile(p) or R1.sha256_file(p) != fm["sha256"]:
                    print("🔴 %s: WAV が無い・表と違う" % (s["name"] + sfx)); bad += 1
        print("[SFX3-CHECK] %s 音 %d（pick が在る %d・まだ無い %d%s）・違い %d" % ("✅" if not bad else "🔴", len(sounds), len(sounds) - len(nopick), len(nopick), (" = " + "・".join(nopick[:10]) + ("…" if len(nopick) > 10 else "")) if nopick else "", bad))
        return 1 if bad else 0
    out_c = a.out or OUT_CAND3
    out_n = a.out or OUT_NEW3
    os.makedirs(out_c if a.cands else out_n, exist_ok=True)
    write_man = not a.cands and not a.out
    man = json.load(open(MANIFEST3, encoding="utf-8")) if (os.path.isfile(MANIFEST3) and write_man) else {"doc": "音の第 3 段の突合の表（tools/audio/xgear_sfx_render3.py が書く・WAV は git に入れない）", "sounds": {}}
    for s in sounds:
        if not (s.get("cands") or {}) or (not a.cands and s.get("pick") not in s["cands"]):
            print("…    %-18s pick がまだ無い（設計役が返していない）= 書き出さない" % s["name"])
            continue
        ks = sorted(s["cands"].keys()) if a.cands else [s["pick"]]
        for k in ks:
            cand = s["cands"][k]
            roles, rec = n_layers(cand)
            nv = 1 if a.cands else int(s.get("variants", 1))
            files = []
            acct0 = None
            for vi in range(nv):
                try:
                    y, info, acct = finish3(s, cand, vi)
                except Exception as e:  # noqa: BLE001
                    print("🔴 %s 候補 %s 版 %d: %s" % (s["name"], k, vi, e))
                    return 1
                if acct0 is None:
                    acct0 = acct
                p = os.path.join(out_c, "%s__%s.wav" % (s["name"], k)) if a.cands else os.path.join(out_n, s["name"] + VAR_SUFFIX[vi] + ".wav")
                R2.write16(p, y)
                files.append({"file": os.path.basename(p), "sha256": R1.sha256_file(p), "ms": round(1000.0 * len(y) / FS, 1), "lufs": info.get("lufs_after"), "tpeak_db": info.get("tpeak_db"),
                              "limit_db": info.get("limit_db"), "peak_short_db": info.get("peak_short_db")})
            f0 = files[0]
            rec_low = sum(x["low_e_pct"] for x in acct0 if x["kind"] == "rec")
            print("%s %-18s 候補 %s: %6.0f ms・%.1f LUFS・真の最大 %.1f（削り %.1f・足りない %.1f）・層 %d（%s）・録音 %d（低音の %.0f%%）%s" % (
                "cand3" if a.cands else "new3", s["name"], k, f0["ms"], f0["lufs"], f0["tpeak_db"], f0["limit_db"] or 0.0, f0["peak_short_db"] or 0.0, len(roles), "/".join(roles), len(rec), rec_low, "・版 %d" % nv if nv > 1 else ""))
            if write_man:
                man["sounds"][s["name"]] = {"pick": k, "design_sha256": cand_sha(s, cand), "roles": roles, "recordings": rec, "files": files, "layers": acct0,
                                            "loop": bool(s.get("loop")),
                                            "credits": sorted(set((R2.catalog()[r]["recording"].get("title") or "") + " / " + (R2.catalog()[r]["recording"].get("author") or "") for r in rec))}
    if write_man:
        if not only:   # 🔴 全部を書き出した時 = 設計に無い音（設計役が外した音）の古い行を表から消す（29 の取り込みが「表に在って設計に無い」で止まる）
            keep = set(s["name"] for s in D["sounds"] if s.get("pick") in (s.get("cands") or {}))
            gone = sorted(set(man["sounds"]) - keep)
            for g in gone:
                man["sounds"].pop(g, None)
            if gone:
                print("[SFX3] 表から消した（設計に無い）: %s" % gone)
        json.dump(man, open(MANIFEST3, "w", encoding="utf-8"), ensure_ascii=False, indent=1, sort_keys=True)
        print("[SFX3] 表 %s（%d 音）" % (os.path.relpath(MANIFEST3, ROOT), len(man["sounds"])))
    return 0


if __name__ == "__main__":
    sys.exit(main())
