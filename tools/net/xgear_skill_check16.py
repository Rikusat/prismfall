#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""xgear_skill_check16.py — 台本 16（xgear.CCRuleTest 16 = 倒れる橋・docs/89 §13.4-16・17）の [CC-SKILL] の行を、決まりと比べる。
  回し方: SHOTS="2" bash tools/look/cc_final/run_meas.sh s4_script16 46 "xgear.CCMatch 1, xgear.CCRuleTest 16, xgear.CCPreSec 4, xgear.CCEndgameSec 10"
          py -3 -X utf8 tools/net/xgear_skill_check16.py C:/xgear_tools/meas/s4_script16.log
  陰性対照（エンジンの中）: 同じ台本に xgear.CCBridgeFallRule 0 を足したランは、押しの行・壁の行・着地点の行が ❌ になる（--expect-off で「❌ になった行の数」を確かめる）。
  陰性対照（道具）: --neg = 設計の数を動かして、行が ❌ になる事を確かめる。"""
import io
import re
import sys

for _s in (sys.stdout, sys.stderr):
    try:
        _s.reconfigure(encoding="utf-8", errors="replace")
    except Exception:  # noqa: BLE001
        pass

D = {"w": 10.0, "push_leaf": 10.0, "push_end": 4.0, "wall_nodes": 5.0, "fly_h": 12.0}
RE_EXT = re.compile(r"橋が倒れてくる先（足跡）= 軸の点から水平 ([0-9.]+) m・幅 ([0-9.]+) m（先の頭 ([0-9.]+) m × ([0-9.]+) m）・葉の厚み ([0-9.]+) m ｜ 配置ファイルから読んだ数 (\d) / 4 ｜ 決まり xgear.CCBridgeFallRule = (\d)")
RE_SET = re.compile(r"台本 16: 橋 0 の足跡の床 = (\d+) 点.*?余白の最小 ([-0-9.]+) m.*?葉が降りてくる床（余白 [0-9.]+ m 以下）(\d+) 点.*?立った葉に乗った読み (\d+) 点 ｜ 飛ぶ機体 Op = (\S+?)（床 (\d)・軸から ([-0-9.]+) m・地上での余白 ([-0-9.]+) m）"
                    r"・地上の対照 G = (\S+?)（床 (\d)・軸から ([-0-9.]+) m・余白 ([-0-9.]+) m）・外の対照 X = (\S+?)（横 ([-0-9.]+) m・床 (\d)）")
RE_WALL = re.compile(r"台本 16 の壁: 中心が足跡の中 = 決まり (\d) で節 (-?\d+)・高さで決める形（2）で (-?\d+)・切る（0）と (-?\d+) ｜ 中心が縁の外（節の一部が内）= 節 (-?\d+)（切ると (-?\d+)）｜ 足跡の中を着地点に選べる (\d)（切ると (\d)）")
RE_PUSH = re.compile(r"倒れてくる橋の下の (\S+) を外へ押した（橋 (\d+)・立ち具合 ([0-9.]+)・葉までの余白 今 ([-0-9.]+) m / 倒れ切ると ([-0-9.]+) m）")
RE_ROW = re.compile(r"橋: 立ち具合 ([0-9.]+) ｜ Op 飛行 (\d)・足跡の内 (\d)・動いた ([0-9.]+) m・HP ([0-9.]+) / ([0-9.]+)・落下中 (\d)・葉までの余白 ([-0-9.]+) m ｜ X 動いた ([0-9.]+) m ｜ G 足跡の内 (\d)・動いた ([0-9.]+) m・葉までの余白 ([-0-9.]+) m ｜ 押した (\d+) 回")


def parse(path):
    o = {"ext": None, "set": None, "wall": None, "push": [], "rows": []}
    for ln in io.open(path, encoding="utf-8", errors="replace"):
        m = RE_EXT.search(ln)
        if m:
            o["ext"] = [float(x) for x in m.groups()]
            continue
        mt = re.search(r"\[CC-SKILL\] t=([-0-9.]+) (.*)", ln)
        if not mt:
            continue
        t, body = float(mt.group(1)), mt.group(2)
        m = RE_SET.search(body)
        if m:
            g = m.groups()
            o["set"] = dict(floor=int(g[0]), cmin=float(g[1]), low=int(g[2]), onleaf=int(g[3]), op=g[4], op_floor=int(g[5]), op_u=float(g[6]), op_c=float(g[7]),
                            g=g[8], g_floor=int(g[9]), g_c=float(g[11]), x=g[12], x_floor=int(g[14]))
            continue
        m = RE_WALL.search(body)
        if m:
            o["wall"] = [int(x) for x in m.groups()]
            continue
        m = RE_PUSH.search(body)
        if m:
            o["push"].append(dict(t=t, who=m.group(1), up=float(m.group(3)), now=float(m.group(4)), end=float(m.group(5))))
            continue
        m = RE_ROW.search(body)
        if m:
            g = m.groups()
            o["rows"].append(dict(t=t, up=float(g[0]), fly=int(g[1]), op_in=int(g[2]), op_mv=float(g[3]), hp=float(g[4]), hpmax=float(g[5]), drop=int(g[6]), x_mv=float(g[8]), g_in=int(g[9]), g_mv=float(g[10]), g_c=float(g[11]),
                                  n=int(g[12])))
    return o


def rows(o, d):
    R = []

    def add(name, got, want, tol=0.0, ge=False):
        if got is None:
            R.append((False, name, "未測定", "%.2f" % want))
            return
        ok = (got >= want) if ge else (abs(got - want) <= tol)
        R.append((ok, name, "%.2f" % got, ("≥ %.2f" % want) if ge else ("%.2f ± %.2f" % (want, tol))))

    e, st, wl, pu, rw = o["ext"], o["set"], o["wall"], o["push"], o["rows"]
    add("足跡: 配置ファイルから読んだ数（4 つ）", e[5] if e else None, 4.0)
    add("足跡: 幅（m）= 設計の葉の幅", e[1] if e else None, d["w"], 0.01)
    add("足跡: 台本の 3 機に床が在る（飛ぶ機体・地上の対照・外の対照）", float(st["op_floor"] + st["g_floor"] + st["x_floor"]) if st else None, 3.0)
    last = rw[-1] if rw else None
    op_push = [q for q in pu if st and q["who"] == st["op"]]
    add("押し: 飛ぶ機体が押された回数 ≥ 1", float(len(op_push)) if st else None, 1.0, ge=True)
    add("押し: 押されたのは飛ぶ機体だけ（ほかの機体の押しの行 0）", float(len(pu) - len(op_push)) if st else None, 0.0)
    add("押し: 1 回目は葉までの余白が設計の %.0f m 以下になった刻み（余白 ≥ %.1f m = 早すぎも遅すぎもしない）" % (d["push_leaf"], d["push_leaf"] - 1.0), (op_push[0]["now"] if op_push else None), d["push_leaf"] - 0.5, 0.5)
    add("押し: 押した所は「倒れ切った葉までの余白 ≤ %.0f m」（葉が通る所）" % d["push_end"], (1.0 if all(q["end"] <= d["push_end"] for q in op_push) else 0.0) if op_push else None, 1.0)
    add("押し: 飛ぶ機体の高さの読み（地上での余白 − 倒れ切ったときの余白 = 飛ぶ高さ %.0f m 前後）" % d["fly_h"], (st["op_c"] - op_push[0]["end"]) if (st and op_push) else None, d["fly_h"], 1.0)
    add("終わり: 飛ぶ機体は足跡の外", float(last["op_in"]) if last else None, 0.0)
    add("終わり: 飛ぶ機体は足跡の幅の半分より多く動いた（m）", last["op_mv"] if last else None, d["w"] / 2, ge=True)
    add("終わり: 飛ぶ機体は無傷（HP ÷ 上限）", (last["hp"] / max(last["hpmax"], 1.0)) if last else None, 1.0, 0.0001)
    add("終わり: 飛ぶ機体は降りて止まっている（飛行 0・落下中 0）", float(last["fly"] + last["drop"]) if last else None, 0.0)
    add("対照: 同じ足跡の地上の機体は動いていない（葉は %.1f m 上で止まる）" % (last["g_c"] if last else 0.0), last["g_mv"] if last else None, 0.0, 0.05)
    add("対照: 地上の機体は足跡の内のまま", float(last["g_in"]) if last else None, 1.0)
    add("対照: 外の機体は動いていない", last["x_mv"] if last else None, 0.0, 0.05)
    add("橋: 倒れ切った（立ち具合 0）", last["up"] if last else None, 0.0, 0.001)
    add("壁: 中心が足跡の中 = 置けない（節 0）", float(wl[1]) if wl else None, 0.0)
    add("壁: 同じ姿勢で決まりを切ると置ける（陽性対照 = 節 %d）" % d["wall_nodes"], float(wl[3]) if wl else None, d["wall_nodes"])
    add("壁: 高さで決める形（2）なら置ける（葉は壁の頂 + 1 m より上）", float(wl[2]) if wl else None, d["wall_nodes"])
    add("壁: 中心が縁の外 = 足跡の内の節だけ生えない（切ったときより少ない・0 ではない）", (1.0 if (0 < wl[4] < wl[5]) else 0.0) if wl else None, 1.0)
    add("着地点: 足跡の中は選べない", float(wl[6]) if wl else None, 0.0)
    add("着地点: 決まりを切ると選べる（陽性対照）", float(wl[7]) if wl else None, 1.0)
    return R


def main():
    if len(sys.argv) < 2:
        print(__doc__)
        return 2
    o = parse(sys.argv[1])
    print("[SKILL-CHECK16] %s ｜ 足跡の行 %d・置いた行 %d・壁の行 %d・押しの行 %d・1 秒ごとの行 %d" % (sys.argv[1], 1 if o["ext"] else 0, 1 if o["set"] else 0, 1 if o["wall"] else 0, len(o["push"]), len(o["rows"])))
    if o["set"]:
        st = o["set"]
        print("  盤面の読み: 足跡の床 %d 点・倒れ切った葉までの余白の最小 %.1f m・葉が降りてくる床 %d 点（= 地上の機体に葉は届かない盤面か）・立った葉に乗った読み %d 点" % (st["floor"], st["cmin"], st["low"], st["onleaf"]))
    if "--neg" in sys.argv:
        base = len([r for r in rows(o, D) if not r[0]])
        bad = 0
        for k in D:
            d2 = dict(D)
            d2[k] = (D[k] - 10.0) if k == "push_end" else (D[k] * 1.4 + 0.3)   # push_end は「以下」の行 = 下へ動かす
            ng = len([r for r in rows(o, d2) if not r[0]])
            hit = ng > base
            bad += 0 if hit else 1
            print("  %s 設計の数 %s を %.2f → %.2f に動かす → ❌ の行 %d（元 %d）" % ("✅" if hit else "🔴", k, D[k], d2[k], ng, base))
        print("[SKILL-CHECK16] 陰性対照 %s %d / %d を名指しした" % ("✅" if bad == 0 else "🔴", len(D) - bad, len(D)))
        return 0 if bad == 0 else 1
    R = rows(o, D)
    for ok, name, got, want in R:
        print("  %s %s ｜ 実測 %s ｜ 決まり %s" % ("✅" if ok else "❌", name, got, want))
    ng = sum(1 for r in R if not r[0])
    if "--expect-off" in sys.argv:
        names = [r[1] for r in R if not r[0]]
        need = ["押し: 飛ぶ機体が押された回数", "終わり: 飛ぶ機体は足跡の外", "壁: 中心が足跡の中 = 置けない", "壁: 中心が縁の外", "着地点: 足跡の中は選べない"]
        miss = [n for n in need if not any(x.startswith(n) for x in names)]
        print("[SKILL-CHECK16] 陰性対照（決まりを切ったラン）%s ❌ %d 行・名指しするはずの %d 行のうち外したもの %d%s" % ("✅" if not miss else "🔴", ng, len(need), len(miss), ("（" + " / ".join(miss) + "）") if miss else ""))
        return 0 if not miss else 1
    print("[SKILL-CHECK16] %s %d / %d 行が決まりの内" % ("✅" if ng == 0 else "❌", len(R) - ng, len(R)))
    return 0 if ng == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
