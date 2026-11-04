# -*- coding: utf-8 -*-
"""xgear_evo_glow_assets.py — 🔴 v198 §3: 光量 = **資産**（docs/74 §2.4 訂正）。同一家族の付番 1/2/3 の発光量を画素で測る。

  INSPECT の一覧リグ（xgear.InspectTest / InspectStep）で登録簿の候補を順に着せ、同一框・同一露出（角度固定・HUD なし・
  アーム固定）で各候補の枚を撮る。枚ごとに「そのとき着ていたファイル」を `[INSPECT] 選択 … → 適用 成功 ｜ t=…` から取り、
  窓は `[KSPT-WIN]`（機体の射影）から置く。測るもの = 発光画素（輝度 > --thresh）/ 発光画素の平均輝度 / 窓の平均輝度 / 色相。
  表 = 家族 × 付番。単調増加（1 < 2 < 3）なら ✅、崩れていれば ❌ で名指し（直さない = 資産の側の課題として Ric へ）。
  🔴 段の倍率（xgear.EvoGlowMul）は 0 のこと（HUD-CFG で確認する）= 測っているのは資産そのものの発光。

  使い方:
    py -3 tools/xgear_evo_glow_assets.py --log <log> --dir <png dir> --tag k_assets [--thresh 110]
"""
from __future__ import annotations

import argparse
import glob
import io
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from xgear_evo_glow_seq import measure, RE_WIN, win_at  # noqa: E402

if sys.stdout.encoding and sys.stdout.encoding.lower() not in ("utf-8", "utf8"):
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")

RE_PICK = re.compile(r"\[INSPECT\] 選択 (\d+) \*\*(.+?)\*\*（(.*?)）→ 適用 (成功|🔴 失敗（未取込）) ｜ 適用中の添字 (-?\d+) ｜ 画面 \*\*(.+?)\*\* ｜ t=([\d.]+)s")
RE_CFG = re.compile(r"EvoGlowMul=(\d+)")
RE_REG = re.compile(r"^([a-z_]+)\|(\d)\|([^|]+\.glb)\|", re.M)


def family_of(fname, reg):
    # 登録簿（data/evo_models.txt）= 家族|段|ファイル。候補行（採用でない）は家族をファイル名から読む（leviathan/tempest/infinity/disastar）
    for fam, st, f in reg:
        if f == fname:
            return fam, int(st)
    base = os.path.splitext(fname)[0].lower()
    m = re.match(r"([a-z]+)[_\-]?(\d)?", base)
    fam = m.group(1) if m else base
    num = int(m.group(2)) if (m and m.group(2)) else 0
    return fam + "(候補)", num


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--log", required=True)
    ap.add_argument("--dir", required=True)
    ap.add_argument("--tag", required=True)
    ap.add_argument("--thresh", type=float, default=110.0)
    ap.add_argument("--registry", default=os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data", "evo_models.txt"))
    a = ap.parse_args()
    reg = []
    try:
        reg = RE_REG.findall(io.open(a.registry, encoding="utf-8").read())
    except Exception:  # noqa: BLE001
        pass
    picks, wins, glowmul = [], [], None
    with io.open(a.log, encoding="utf-8", errors="replace") as fh:
        for line in fh:
            m = RE_PICK.search(line)
            if m:
                picks.append(dict(k=int(m.group(1)), file=m.group(2), ok=(m.group(4) == "成功"),
                                  shown=m.group(6), t=float(m.group(7))))
                continue
            m = RE_WIN.search(line)
            if m:
                wins.append((float(m.group(1)), float(m.group(4)), float(m.group(5)), float(m.group(8)),
                             int(m.group(9)), int(m.group(10))))
                continue
            m = RE_CFG.search(line)
            if m and glowmul is None:
                glowmul = int(m.group(1))
    shots = sorted(glob.glob(os.path.join(a.dir, "%s_shot_*_t*.png" % a.tag)))
    print("[EVO-GLOW-ASSETS] %s ｜ EvoGlowMul=%s（0 であること）｜ 選択 %d 回 ｜ 枚 %d ｜ 発光 = 輝度 > %.0f"
          % (a.tag, glowmul, len(picks), len(shots), a.thresh))
    rows = []
    for sh in shots:
        m = re.search(r"_t([\d.]+)\.png$", sh)
        t = float(m.group(1)) if m else -1
        worn = None
        for p in picks:
            if p["t"] <= t - 0.4 and p["ok"]:
                worn = p
        pend = [p for p in picks if p["t"] <= t - 0.4]
        last = pend[-1] if pend else None
        wn = win_at(wins, t)
        if worn is None or wn is None:
            print("  t=%.1f 🔴 着ているモデルか窓が読めない（直前の選択 %s）" % (t, last["file"] if last else None))
            continue
        if last is not worn:
            # 直前の選択が未取込で失敗 → 画面は worn のまま。この枚は「未測定（未取込）」として扱う
            fam, num = family_of(last["file"], reg)
            rows.append(dict(t=t, file=last["file"], fam=fam, num=num, skipped=True, shown=worn["file"]))
            continue
        r = measure(sh, wn[1], wn[2], wn[3], a.thresh)
        fam, num = family_of(worn["file"], reg)
        r.update(t=t, file=worn["file"], fam=fam, num=num, skipped=False)
        rows.append(r)
    print("  %-6s %-22s %-18s %3s %8s %8s %8s %8s %6s" % ("t", "ファイル", "家族", "番", "窓平均", "額縁", "発光px", "発光平均", "色相°"))
    for r in rows:
        if r["skipped"]:
            print("  %-6.1f %-22s %-18s %3d  ⚪ 未測定（未取込 = 画面は %s のまま）" % (r["t"], r["file"], r["fam"], r["num"], r["shown"]))
        else:
            print("  %-6.1f %-22s %-18s %3d %8.1f %8.1f %8d %8.1f %6.1f" % (
                r["t"], r["file"], r["fam"], r["num"], r["mean"], r["frame_mean"], r["glow"], r["glow_mean"], r["hue"]))
    # 家族 × 付番の表と単調性
    fams = {}
    for r in rows:
        if r["skipped"] or r["num"] == 0:
            continue
        fams.setdefault(r["fam"], {})[r["num"]] = r
    print("  ---- 家族 × 付番（発光画素 / 発光画素の平均輝度 / 窓の平均輝度）----")
    for fam, d in sorted(fams.items()):
        nums = sorted(d)
        cells = ["%d: %s px / %.0f / %.0f" % (n, format(d[n]["glow"], ","), d[n]["glow_mean"], d[n]["mean"]) for n in nums]
        if len(nums) == 3:
            g = [d[n]["glow"] for n in nums]
            mm = [d[n]["mean"] for n in nums]
            mono_px = g[0] < g[1] < g[2]
            mono_mean = mm[0] < mm[1] < mm[2]
            verdict = "✅ 単調増加（発光px）" if mono_px else "❌ 崩れ（発光px %s）" % " → ".join(format(x, ",") for x in g)
            verdict += " / " + ("✅ 窓平均も単調" if mono_mean else "⚠ 窓平均は %s" % " → ".join("%.0f" % x for x in mm))
        else:
            verdict = "⚪ 3 件揃っていない（%d 件）= 未測定" % len(nums)
        print("  %-20s %s ｜ %s" % (fam, " ｜ ".join(cells), verdict))


if __name__ == "__main__":
    main()
