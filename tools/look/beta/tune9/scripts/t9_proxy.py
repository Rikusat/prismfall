# -*- coding: utf-8 -*-
"""tune9 段 1: 他機の見え（Ric の依頼 5 = 跳ね返りの角の切れ・壁への食い込み）を遅れごとに数える。

  py -3 -X utf8 tools/look/beta/tune9/scripts/t9_proxy.py <ランの dir> [--json out.json]

  サーバー（server.log）の [CC-BOUNCE]（跳ね返った時の船体の中心 P・面の向き N = 自由な側・試合の時刻 gt）と、
  クライアント（client.log）の [CC-PROXY]（クライアントが置いた他機の中心・その時の試合の時刻の見積もり）を名札で突き合わせる。
  跳ね返り 1 回ごとに、時刻 gt − 0.4 〜 gt + 0.8 秒・跳ね返った点から 8 m の内のクライアントの位置 p で（窓の中の別の当たり・復帰の置き直しを拾わない）:
    角の切れ = min |p − P|（見えた道が、本当に跳ね返った点からどれだけ離れて折り返したか = 補間が角を丸めた量）
    食い込み = max(0, max (P − p)・N)（見えた中心が、当たった時の中心より壁の側へ入った量 = 姿が遅れた間の外挿が壁を抜けた量）
  🔴 クライアントの時刻は試合の時刻の見積もり（遅れの半分ほどずれる）= 窓は広めに取り、点の距離だけで数える（時刻の差は使わない）。
"""
import argparse
import io
import json
import math
import os
import re
import statistics
import sys

for _s in (sys.stdout, sys.stderr):
    try:
        _s.reconfigure(encoding="utf-8", errors="replace")
    except Exception:  # noqa: BLE001
        pass

BNC = re.compile(r"\[CC-BOUNCE\] gt=([\d.\-]+) (.+?) (XGearCCPawn_\d+) 回 (\d+)（\+(\d+)）位置 x=([\d.\-]+) y=([\d.\-]+) 面 nx=([\d.\-]+) ny=([\d.\-]+) 戻る速さ ([\d.\-]+)")
PRX = re.compile(r"\[CC-PROXY\] gt=([\d.\-]+) (.+?) x=([\d.\-]+) y=([\d.\-]+) ex=([\d.\-]+) up=(\d)")


def pct(xs, q):
    if not xs:
        return None
    s = sorted(xs)
    return s[min(len(s) - 1, int(round(q * (len(s) - 1))))]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("dir")
    ap.add_argument("--json", default="")
    a = ap.parse_args()
    bn, px = [], {}
    for ln in io.open(os.path.join(a.dir, "server.log"), encoding="utf-8", errors="replace"):
        m = BNC.search(ln)
        if m:
            g = m.groups()
            bn.append({"gt": float(g[0]), "tag": g[1].strip(), "x": float(g[5]), "y": float(g[6]), "nx": float(g[7]), "ny": float(g[8]), "out": float(g[9])})
    nprx = 0
    for ln in io.open(os.path.join(a.dir, "client.log"), encoding="utf-8", errors="replace"):
        m = PRX.search(ln)
        if m:
            g = m.groups()
            px.setdefault(g[1].strip(), []).append((float(g[0]), float(g[2]), float(g[3]), float(g[4])))
            nprx += 1
    ev = []
    for b in bn:
        ps = [p for p in px.get(b["tag"], []) if b["gt"] - 0.4 <= p[0] <= b["gt"] + 0.8]
        # 🔴 跳ね返った点から 8 m の内だけ（同じ窓の中の別の当たり・復帰の置き直しの位置を拾わない）
        ps = [p for p in ps if math.hypot(p[1] - b["x"], p[2] - b["y"]) <= 8.0]
        if len(ps) < 3:
            continue
        nn = math.hypot(b["nx"], b["ny"]) or 1.0
        nx, ny = b["nx"] / nn, b["ny"] / nn
        cut = min(math.hypot(p[1] - b["x"], p[2] - b["y"]) for p in ps)
        pen = max(0.0, max((b["x"] - p[1]) * nx + (b["y"] - p[2]) * ny for p in ps))
        exn = sum(1 for p in ps if p[3] > 0.0)
        ev.append({"tag": b["tag"], "gt": b["gt"], "cut": cut, "pen": pen, "ex_frames": exn, "out": b["out"]})
    cuts = [e["cut"] for e in ev]
    pens = [e["pen"] for e in ev]
    out = {"dir": a.dir, "bounces": len(bn), "proxy_rows": nprx, "matched": len(ev),
           "cut_med": statistics.median(cuts) if cuts else None, "cut_p90": pct(cuts, 0.9), "cut_max": max(cuts) if cuts else None,
           "pen_med": statistics.median(pens) if pens else None, "pen_p90": pct(pens, 0.9), "pen_max": max(pens) if pens else None,
           "pen_over30": sum(1 for p in pens if p > 0.30), "ex_events": sum(1 for e in ev if e["ex_frames"] > 0), "events": ev}
    if not ev:
        print("[T9-PROXY] %s ｜ 跳ね返り %d・他機の行 %d・突き合わせた 0 = 未測定" % (a.dir, len(bn), nprx))
    else:
        print("[T9-PROXY] %s ｜ 跳ね返り %d（他機として見えた %d）｜ 角の切れ m: 中央 %.2f・90%% %.2f・最大 %.2f ｜ 食い込み m: 中央 %.2f・90%% %.2f・最大 %.2f・0.3 m 超 %d ｜ 外挿が掛かった跳ね返り %d" % (
            a.dir, len(bn), len(ev), out["cut_med"], out["cut_p90"], out["cut_max"], out["pen_med"], out["pen_p90"], out["pen_max"], out["pen_over30"], out["ex_events"]))
    if a.json:
        io.open(a.json, "w", encoding="utf-8").write(json.dumps(out, ensure_ascii=False, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
