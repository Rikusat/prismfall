# -*- coding: utf-8 -*-
"""C-2P 段 1: 計測リグ（xgear.CCRig 11 / 10 / 12）の UE のログから、到達時間・坂の周回・落とし口の降下・縁のリグの表を出す。

  py -3 -X utf8 tools/look/c2p/rig_tbl.py <XGear5.log> [--json out.json]
  🔴 数はログの行から写すだけ（手で書かない）。行が無い物は「行が無い」と出す。
"""
import io
import json
import re
import sys

F = r'(-?\d+(?:\.\d+)?)'


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    path = sys.argv[1]
    out_json = sys.argv[sys.argv.index("--json") + 1] if "--json" in sys.argv else ""
    lines = io.open(path, encoding="utf-8", errors="replace").read().splitlines()
    res = {"routes": {}, "slope": [], "loops": [], "drops": [], "edge": []}

    # ---- 到達 ----
    by = {}
    for l in lines:
        m = re.search(r'到達 route=(\w+) team=(\w): (\S+) ' + F + r's ｜ 道のり ' + F + r'm ｜ 平均 ' + F + r' m/s ｜ 壁 (\d+) 回', l)
        if m:
            by.setdefault(m.group(1), {})[m.group(2)] = dict(ok=m.group(3), sec=float(m.group(4)), dist=float(m.group(5)), v=float(m.group(6)), wall=int(m.group(7)))
    print("== 到達時間（役割 ASSAULT 12.5 m/s・止まった所から）==")
    print("| 経路 | A（青）秒 | B（赤）秒 | 差 % | 道のり m A / B | 壁 A / B | 判定 |")
    print("|---|---|---|---|---|---|---|")
    for rt, d in by.items():
        a, b = d.get("A"), d.get("B")
        if not a or not b:
            print("| %s | 片側だけ |" % rt)
            continue
        diff = (a["sec"] - b["sec"]) / ((a["sec"] + b["sec"]) / 2) * 100.0
        ok = a["ok"] == "✅" and b["ok"] == "✅" and abs(diff) <= 5.0
        print("| %s | %.2f | %.2f | %+.1f | %.1f / %.1f | %d / %d | %s |" % (rt, a["sec"], b["sec"], diff, a["dist"], b["dist"], a["wall"], b["wall"], "✅" if ok else "🔴"))
        res["routes"][rt] = dict(A=a, B=b, diff=diff, ok=ok)
    if not by:
        print("（到達の行が無い）")
    for l in lines:
        m = re.search(r'\[CC-DROP\] 経路 (\w+) team=(\w): 落とし口の降下 (\d+) 回・落差 ' + F + r'm を ' + F + r' 秒 ｜ 着地の高さ ' + F + 'm', l)
        if m:
            print("  橋の経路 %s team=%s: 降下 %s 回・落差 %s m を %s 秒・着地の高さ %s m" % m.groups())

    # ---- 坂の周回 ----
    r = re.compile(r'\[CC-SLOPE\] 総括 (\d+) 秒・機体 (\d+) ｜ stall (\d+) 回（(\d+) 機）・落下 (\d+) 回・区間が進まない (\d+) 回（(\d+) 機）｜ '
                   r'周回 最少 ([\d.]+) 回 / 平均 ([\d.]+) 回 ｜ 坂の上の時間 計 (\d+)s・最高速 ([\d.]+) m/s・押している間の下位 10% ([-\d.]+) m/s・'
                   r'最低 ([-\d.]+) m/s（標本 (\d+)）｜ 旋回半径 平均 ([\d.]+)m / 最小 ([\d.]+)m（標本 (\d+)）｜ 継ぎ目の超過 最大 ([-\d.]+)cm・2cm 超 (\d+) フレーム ｜ '
                   r'周回の道 (\d+) 本 ｜ xgear.CCGroundFollow (\d)')
    print("\n== 坂の周回の総括 ==")
    k = 0
    for l in lines:
        m = r.search(l)
        if m:
            k += 1
            g = m.groups()
            print("%d 回目: %s 秒・機体 %s ｜ stall %s・落下 %s・進まない %s ｜ 周回 最少 %s / 平均 %s ｜ 下位 10%% %s m/s ｜ 継ぎ目の超過 最大 %s cm（2cm 超 %s）｜ 周回の道 %s 本" % (
                k, g[0], g[1], g[2], g[4], g[5], g[7], g[8], g[11], g[17], g[18], g[19]))
            res["slope"].append(dict(sec=int(g[0]), n=int(g[1]), stall=int(g[2]), fall=int(g[4]), stuck=int(g[5]), lapmin=float(g[7]), lapavg=float(g[8]),
                                     p10=float(g[11]), seam=float(g[17]), seamn=int(g[18]), nloop=int(g[19])))
    if k == 0:
        print("（総括の行が無い）")
    print("\n| 回 | 機体 | 役割 | 周回 | 周回数 | 進まない | stall | 落下 | 坂の上 s | 下位 10% | 継ぎ目 cm | 2cm 超 | 壁 | 床に近い面 |")
    print("|---|---|---|---|---|---|---|---|---|---|---|---|---|---|")
    rl = re.compile(r'\[CC-SLOPE\] 機体 (\S+) 役割 (\w+) 周回 (\S+) ｜ 周回 ([\d.]+) 回・区間が進まない (\d+) 回 ｜ stall (\d+)・落下 (\d+) ｜ 坂の上 ([\d.]+)s・最高速 ([\d.]+) m/s・'
                    r'押している間の下位 10% ([-\d.]+) m/s（標本 (\d+)）｜ 継ぎ目の超過 最大 ([-\d.]+)cm（([-\d.]+), ([-\d.]+)）・2cm 超 (\d+) フレーム ｜ 壁 (\d+) 回・床に近い面 (\d+) 回')
    npass, seen = 1, set()
    for l in lines:
        if r.search(l):
            npass += 1
            seen = set()
        m = rl.search(l)
        if m:
            g = m.groups()
            print("| %d | %s | %s | %s | %s | %s | %s | %s | %s | %s | %s | %s | %s | %s |" % (npass, g[0].replace("XGearCCPawn_", "#"), g[1], g[2], g[3], g[4], g[5], g[6], g[7], g[9], g[11], g[14], g[15], g[16]))
            res["loops"].append(dict(run=npass, pawn=g[0], role=g[1], loop=g[2], laps=float(g[3]), stuck=int(g[4]), stall=int(g[5]), fall=int(g[6]),
                                     ramp=float(g[7]), p10=float(g[9]), seam=float(g[11]), seam_xy=[float(g[12]), float(g[13])], seamn=int(g[14]), wall=int(g[15]), floorhit=int(g[16])))
    print("\n== 落とし口の降下 ==")
    rd = re.compile(r'\[CC-DROP\] 降下 (\d+) 回目: 機体 (\S+) 役割 (\w+) 周回 (\S+) ｜ 周回の始め（止まった所）から ' + F + r' 秒・水平の道のり ' + F + r'm ｜ 落差 ' + F + r'm を ' + F + r' 秒 ｜ 着地 \(' + F + ', ' + F + r'\) 高さ ' + F + 'm')
    for l in lines:
        m = rd.search(l)
        if m:
            g = m.groups()
            res["drops"].append(dict(n=int(g[0]), pawn=g[1], role=g[2], loop=g[3], t=float(g[4]), dist=float(g[5]), drop=float(g[6]), sec=float(g[7]), xy=[float(g[8]), float(g[9])], z=float(g[10])))
    first = [d for d in res["drops"] if d["n"] == 1]
    for d in first:
        print("始めの降下: %s（%s）= 周回の始め（葉の付け根・止まった所）から %.2f 秒・水平 %.1f m ｜ 落差 %.1f m を %.2f 秒 ｜ 着地 (%.1f, %.1f) 高さ %.2f m" % (
            d["loop"], d["role"], d["t"], d["dist"], d["drop"], d["sec"], d["xy"][0], d["xy"][1], d["z"]))
    print("降下の行 %d（落差 %s m・秒 %s）" % (len(res["drops"]), sorted({d["drop"] for d in res["drops"]}), sorted({d["sec"] for d in res["drops"]})))
    for l in lines:
        m = re.search(r'\[CC-DROP\] 機体 (\S+) 周回 (\S+) ｜ 落とし口の降下 (\d+) 回.*縁で高さを保った刻み (\d+)', l)
        if m:
            print("  %s %s: 降下 %s 回・縁で高さを保った刻み %s" % m.groups())
    # ---- 縁のリグ ----
    ed = [l.split("[CC-EDGE] ", 1)[1] for l in lines if "[CC-EDGE] " in l]
    if ed:
        print("\n== 縁のリグ（xgear.CCRig 12）==")
        for l in ed:
            print("  " + l[:400])
        res["edge"] = ed
    for tag in ("[CC-STALL]", "[CC-FALL]", "[CC-STUCK]"):
        n = sum(1 for l in lines if tag in l)
        print("%s の行 %d" % (tag, n))
        res[tag] = n
    if out_json:
        io.open(out_json, "w", encoding="utf-8").write(json.dumps(res, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
