# -*- coding: utf-8 -*-
"""試合 1 本の出口の録音（xgear.CCSfxRec）と、鳴らした出来事の列（xgear.CCSoundLog 1 の [CC-SOUND-EV]）から、
   ① 全体の大きさの時間の流れ（400 ms と 3 秒の窓・LUFS）② 同時に鳴った数の最大 ③ 録音のクリップ
   ④ 🔴 C7 ② 大事な音が埋もれないか = 大事な音が鳴った 0.5 秒の窓で「その音 ÷ ほか全部」の K 重みの力の比
      （その音の分 = 元の WAV × ログの音量 × ピッチ × 出口の一様な差 を、録音に当てて位置を合わせる / ほか全部 = 録音 − その音の分 = ループと環境も入る）
   ⑤ 重なりの画（いつ何が鳴ったか + 大きさの流れ）を出す。

  py -3 -X utf8 tools/audio/xgear_sfx_match.py <UE のログ> <録音の WAV> --out <置き場> [--path-db -9.05]
"""
import argparse
import json
import math
import os
import re
import sys

import numpy as np
import soundfile as sf
from PIL import Image, ImageDraw, ImageFont
from scipy.signal import resample_poly, correlate

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, HERE)
from xgear_sfx_measure import kweight  # noqa: E402

IMPORTANT = {"hit_taken": "自分の被弾", "impact": "敵の奥の手", "anchor_field": "敵の奥の手", "recovery_field": "敵の奥の手",
             "ray_warn": "敵の奥の手", "ray_land": "敵の奥の手", "mirage": "敵の奥の手", "cap_lost": "拠点を取られる", "killed": "倒された"}
_SPEC_IMP = set(json.load(open(os.path.join(ROOT, "data", "audio", "cc_sfx_specs.json"), encoding="utf-8"))["important"])
assert set(IMPORTANT) == _SPEC_IMP, f"🔴 大事な音の一覧が設計と違う: {sorted(set(IMPORTANT) ^ _SPEC_IMP)}"
EV = re.compile(r"\[CC-SOUND-EV\] t=([0-9.]+) (\w+) 音量=([0-9.]+) (?:距離の掛け=([0-9.]+) ピッチ=([0-9.]+) 距離=(-?[0-9.]+) 始め=([0-9.]+) 声=(\d+) 新)?")
REC0 = re.compile(r"\[CC-SOUND-REC\] 録り始め t=([0-9.]+)")


def lufs_blocks(x, fs, win, hop):
    k = kweight(x, fs)
    n, h = int(win * fs), int(hop * fs)
    out = []
    for s in range(0, max(1, len(k) - n + 1), h):
        z = float(np.mean(k[s:s + n] ** 2))
        out.append(-0.691 + 10 * math.log10(max(z, 1e-20)))
    return np.array(out)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("log")
    ap.add_argument("wav")
    ap.add_argument("--out", required=True)
    ap.add_argument("--path-db", type=float, default=-9.05, help="出口までの一様な差（聴き比べの録音で測った = abcheck の重ね合わせの中央）")
    a = ap.parse_args()
    os.makedirs(a.out, exist_ok=True)
    L = open(a.log, encoding="utf-8", errors="replace").read().splitlines()
    r0 = next((float(REC0.search(l).group(1)) for l in L if REC0.search(l)), None)
    if r0 is None:
        print("🔴 録り始めの行が無い"); return 1
    evs = []
    for l in L:
        m = EV.search(l)
        if m and m.group(4) is not None:
            evs.append({"t": float(m.group(1)) - r0, "name": m.group(2), "vol": float(m.group(3)), "pitch": float(m.group(5)), "dist": float(m.group(6)),
                        "start": float(m.group(7)), "voices": int(m.group(8))})
    y, fs = sf.read(a.wav, dtype="float64", always_2d=True)
    mono = y.mean(axis=1)
    clip = int(np.sum(np.abs(y) >= 0.999))
    dur = len(mono) / fs
    evs = [e for e in evs if 0 <= e["t"] < dur]
    g_path = 10 ** (a.path_db / 20)
    cache = {}

    def wave(name, pitch):
        if name not in cache:
            z, zfs = sf.read(os.path.join(ROOT, "assets", "audio", "cc", "new", name + ".wav"), dtype="float64", always_2d=True)
            cache[name] = resample_poly(z.mean(axis=1), fs, zfs)
        z = cache[name]
        if abs(pitch - 1.0) > 1e-4:
            n = int(len(z) / pitch)
            z = np.interp(np.arange(n) * pitch, np.arange(len(z)), z)
        return z

    # ④ C7 ② 大事な音の窓。🔴「その音」= 同じ名前の音（窓の中の連なり = 撃たれ続けている間の被弾の音どうしは隠し合わない）
    placed = []   # (名前, 位置, 波形)
    for e in evs:
        if e["name"] not in IMPORTANT:
            continue
        z = wave(e["name"], e["pitch"])[int(e["start"] * fs):] * e["vol"] * g_path
        t0 = int(e["t"] * fs)
        a0 = max(0, t0 - int(0.05 * fs))
        b0 = min(len(mono), t0 + int(0.25 * fs) + len(z))
        seg = mono[a0:b0]
        if len(seg) <= len(z) + 2:
            continue
        k = int(np.argmax(correlate(seg, z, mode="valid")))
        placed.append((e, a0 + k, z))
    same = {}
    for e, on, z in placed:
        if e["name"] not in same:
            same[e["name"]] = np.zeros(len(mono))
        same[e["name"]][on:on + len(z)] += z[: max(0, min(len(z), len(mono) - on))]
    rows = []
    for e, on, z in placed:
        t0 = int(e["t"] * fs)
        contrib = same[e["name"]]
        w0, w1 = on, min(len(mono), on + int(0.5 * fs))
        pre = int(0.05 * fs) if w0 >= int(0.05 * fs) else 0
        sig = kweight(contrib[w0 - pre:w1], fs)[pre:]
        rest = kweight((mono - contrib)[w0 - pre:w1], fs)[pre:]
        es, er = float(np.mean(sig ** 2)), float(np.mean(rest ** 2))
        snr = 10 * math.log10(max(es, 1e-20) / max(er, 1e-20))
        rows.append({"t": e["t"], "name": e["name"], "kind": IMPORTANT[e["name"]], "snr": snr, "dist": e["dist"], "vol": e["vol"], "lag_ms": 1000 * (on - t0) / fs})
    for e in []:
        if e["name"] not in IMPORTANT:
            continue
        z = wave(e["name"], e["pitch"])[int(e["start"] * fs):] * e["vol"] * g_path
        t0 = int(e["t"] * fs)
        a0 = max(0, t0 - int(0.05 * fs))
        b0 = min(len(mono), t0 + int(0.25 * fs) + len(z))
        seg = mono[a0:b0]
        if len(seg) <= len(z) + 2:
            continue
        c = correlate(seg, z, mode="valid")
        k = int(np.argmax(c))   # 同じ符号（音の分は足されている）
        on = a0 + k
        contrib = np.zeros(len(mono))
        contrib[on:on + len(z)] = z[: max(0, min(len(z), len(mono) - on))]
        w0, w1 = on, min(len(mono), on + int(0.5 * fs))
        sig = kweight(contrib[max(0, w0 - int(0.05 * fs)):w1], fs)[int(0.05 * fs) if w0 >= int(0.05 * fs) else 0:]
        rest = kweight((mono - contrib)[max(0, w0 - int(0.05 * fs)):w1], fs)[int(0.05 * fs) if w0 >= int(0.05 * fs) else 0:]
        es, er = float(np.mean(sig ** 2)), float(np.mean(rest ** 2))
        snr = 10 * math.log10(max(es, 1e-20) / max(er, 1e-20))
        rows.append({"t": e["t"], "name": e["name"], "kind": IMPORTANT[e["name"]], "snr": snr, "dist": e["dist"], "vol": e["vol"], "lag_ms": 1000 * (on - t0) / fs})
    ok = [r for r in rows if r["snr"] >= 3.0]
    # ① 大きさの流れ
    mom = lufs_blocks(mono, fs, 0.4, 0.1)
    st = lufs_blocks(mono, fs, 3.0, 0.1)
    # ② 同時の数
    vmax = max([e["voices"] for e in evs], default=0)
    cnt = {}
    for e in evs:
        cnt[e["name"]] = cnt.get(e["name"], 0) + 1
    # ⑤ 画
    W, H = 1600, 640
    img = Image.new("RGB", (W, H), (12, 12, 18))
    d = ImageDraw.Draw(img)
    font = ImageFont.load_default()
    x0, x1 = 90, W - 20
    sx = lambda t: x0 + (x1 - x0) * t / dur
    # 上 = 大きさの流れ（400 ms = 細線・3 秒 = 太線・−60〜−10 LUFS）
    ly0, ly1 = 20, 250
    sy = lambda v: ly1 - (max(-60.0, min(-10.0, v)) + 60.0) / 50.0 * (ly1 - ly0)
    for v in (-50, -40, -30, -20):
        d.line([(x0, sy(v)), (x1, sy(v))], fill=(40, 40, 55)); d.text((8, sy(v) - 6), f"{v} LUFS", fill=(140, 140, 160), font=font)
    pm = [(sx(i * 0.1 + 0.2), sy(v)) for i, v in enumerate(mom)]
    if len(pm) > 1: d.line(pm, fill=(120, 170, 255), width=1)
    ps = [(sx(i * 0.1 + 1.5), sy(v)) for i, v in enumerate(st)]
    if len(ps) > 1: d.line(ps, fill=(255, 210, 90), width=3)
    d.text((x0, 2), f"match loudness (blue = momentary 400ms, yellow = short-term 3s) / clip {clip} / max voices {vmax} / {dur:.0f}s", fill=(230, 230, 240), font=font)
    # 下 = 出来事（種類ごとの行）
    groups = [("shot", ["shot_", "decoy_shot"]), ("hit/kill", ["hit_", "kill"]), ("skill", ["rush", "armor_break", "wall_push", "canopy", "beam_", "scan", "drone", "decoy_out", "jam_pulse", "boost", "crystal_", "wall_fade", "decoy_pop"]),
              ("ULT/enemy", ["impact", "anchor_field", "recovery_field", "ray_", "mirage"]), ("right-click", ["scope_", "barrier_", "road", "fly_", "cloak_"]),
              ("state", ["stunned", "sealed", "slowed", "armor_broken", "tracked", "ult_ready", "respawn"]), ("capture/match", ["cap_", "endgame_warn", "bridge", "countdown", "win", "lose", "draw", "match_end", "overtime"]),
              ("world", ["lantern_"]), ("ui", ["confirm", "ui_"])]
    gy0 = 280
    rh = (H - gy0 - 20) / len(groups)
    for gi, (gname, prefs) in enumerate(groups):
        yy = gy0 + gi * rh
        d.text((6, yy + rh / 2 - 6), gname, fill=(170, 175, 190), font=font)
        d.line([(x0, yy + rh - 2), (x1, yy + rh - 2)], fill=(35, 35, 48))
        for e in evs:
            if any(e["name"].startswith(p) or e["name"] == p for p in prefs):
                col = (255, 90, 90) if e["name"] in IMPORTANT else (150, 220, 160)
                hgt = max(2.0, (rh - 6) * min(1.0, e["vol"] / 0.8))
                d.line([(sx(e["t"]), yy + rh - 3), (sx(e["t"]), yy + rh - 3 - hgt)], fill=col)
    for t in range(0, int(dur) + 1, 30):
        d.line([(sx(t), H - 18), (sx(t), H - 12)], fill=(150, 150, 170)); d.text((sx(t) - 8, H - 12), f"{t}s", fill=(140, 140, 160), font=font)
    img.save(os.path.join(a.out, "match_overlap.png"), optimize=True)
    # 表
    md = ["# 試合 1 本の音（録音 + 鳴らした出来事の列）", "",
          f"- 録音 {dur:.1f} 秒・🔴 クリップ {clip}・出来事 {len(evs)} 回・同時に鳴っていた数の最大 {vmax}（一発の音・ループは別）",
          f"- 全体の大きさ（K 重み・出口の録音のまま = 設定の音量 0.8 と出口の差 {a.path_db:+.2f} dB を含む）: 400 ms 窓 最大 {np.max(mom):.1f}・中央 {np.median(mom):.1f}・3 秒窓 最大 {np.max(st):.1f}・中央 {np.median(st):.1f} LUFS",
          f"- C7 ② 大事な音の窓（0.5 秒）で「その音 ÷ ほか全部」≥ +3 dB = **{len(ok)} / {len(rows)}**（{(100.0 * len(ok) / max(1, len(rows))):.0f}%・線 90%）", "",
          "| 時刻 s | 音 | 種類 | 窓の比 dB | 距離 m | 音量 | 頭の合わせ ms |", "|---:|---|---|---:|---:|---:|---:|"]
    for r in rows:
        md.append(f"| {r['t']:.1f} | `{r['name']}` | {r['kind']} | {r['snr']:+.1f}{' 🔴' if r['snr'] < 3 else ''} | {r['dist']:.0f} | {r['vol']:.2f} | {r['lag_ms']:.0f} |")
    md += ["", "## 鳴らした回数（多い順）", "", " ・".join(f"{k} {v}" for k, v in sorted(cnt.items(), key=lambda kv: -kv[1]))]
    open(os.path.join(a.out, "match.md"), "w", encoding="utf-8").write("\n".join(md) + "\n")
    json.dump({"clip": clip, "events": len(evs), "voices_max": vmax, "c7_ok": len(ok), "c7_n": len(rows), "mom_max": float(np.max(mom)), "st_max": float(np.max(st)),
               "mom_median": float(np.median(mom)), "rows": rows}, open(os.path.join(a.out, "match.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print("\n".join(md[:6]))
    return 0


if __name__ == "__main__":
    sys.exit(main())
