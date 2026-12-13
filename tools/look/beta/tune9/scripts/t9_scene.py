# -*- coding: utf-8 -*-
"""tune9 段 1: 台本 41（xgear.CCScript 41）の記録を読む = 加速の刻みの数・保つ幅・場面ごとの当たりと跳ね返り。

  py -3 -X utf8 tools/look/beta/tune9/scripts/t9_scene.py <ログ> [--side L|S|C] [--s0 <番号>] [--name <機体>] [--json out.json]

  行 = [CC-SPD]（刻みごと）・[CC-HIT] / [CC-BOUNCE]（当たり・跳ね返り）・[CC-NETWRAP]・[CC-NETPLACE]。
  台本の刻み r: L（スタンドアロンの台本の機体）= 行の seq（台本の刻み）/ S（サーバーの遠くの機体）= seq − s0（s0 = クライアントの台本が始まった時の入力の番号 + 1）/
               C（クライアントの予測）= seq − s0。
  場面: 直線 = r 600〜2039（Space だけ）/ 壁 k = 2280 + 840 k（k = 0〜11・+120〜743 = キー）。
  🔴 加速の刻みの数 = Space が効いた最初の刻み（bst=1 かつ brk=0）から、速さが上限 − 0.01 に届いた刻みまで（記録の間隔に依らない）。
"""
import argparse
import io
import json
import re
import sys

for _s in (sys.stdout, sys.stderr):
    try:
        _s.reconfigure(encoding="utf-8", errors="replace")
    except Exception:  # noqa: BLE001
        pass

SPD = re.compile(r"\[CC-SPD\] (\S) (\S+) step=(-?\d+) seq=(\d+) v=([\d.\-]+) vf=([\d.\-]+) vr=([\d.\-]+) thr=([\d.\-]+) str=([\d.\-]+) bst=(\d) brk=(\d) lock=(\d) boosting=(\d) up=(\d) bn=(-?\d+) rn=(-?\d+) bnc=(\d+) hit=(\d+) cap=([\d.\-]+) x=([\d.\-]+) y=([\d.\-]+) yaw=([\d.\-]+) k=(\d+)")
HIT = re.compile(r"\[CC-HIT\] gt=([\d.\-]+) (.+?) (XGearCCPawn_\d+) 通し (\d+)（\+(\d+)）種類 (\d+) 速さ ([\d.]+) 面へ ([\d.]+) 跳ね返った (\d) Space (\d) step=(-?\d+) seq=(\d+)")
SCENES = ["壁・正面・Space", "壁・正面・W", "壁・斜め・Space", "壁・斜め・W", "遮蔽物・正面・Space", "遮蔽物・正面・W", "遮蔽物・斜め・Space", "遮蔽物・斜め・W",
          "見えない壁・正面・Space", "見えない壁・正面・W", "見えない壁・斜め・Space", "見えない壁・斜め・W"]


def read(path, side, name):
    rows, hits = [], []
    for ln in io.open(path, encoding="utf-8", errors="replace"):
        if "[CC-SPD]" in ln:
            m = SPD.search(ln)
            if not m or m.group(1) != side or (name and m.group(2) != name):
                continue
            g = m.groups()
            rows.append({"name": g[1], "step": int(g[2]), "seq": int(g[3]), "v": float(g[4]), "vf": float(g[5]), "vr": float(g[6]), "thr": float(g[7]),
                         "bst": int(g[9]), "brk": int(g[10]), "boosting": int(g[12]), "up": int(g[13]), "bn": int(g[14]), "bnc": int(g[16]), "hit": int(g[17]),
                         "cap": float(g[18]), "x": float(g[19]), "y": float(g[20]), "k": int(g[22])})
        elif "[CC-HIT]" in ln:
            m = HIT.search(ln)
            if m:
                g = m.groups()
                hits.append({"gt": float(g[0]), "tag": g[1], "name": g[2], "serial": int(g[3]), "n": int(g[4]), "kind": int(g[5]), "in": float(g[6]), "into": float(g[7]),
                             "bounced": int(g[8]), "space": int(g[9]), "step": int(g[10]), "seq": int(g[11])})
    return rows, hits


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("log")
    ap.add_argument("--side", default="L")
    ap.add_argument("--s0", type=int, default=0, help="S・C の側: 台本の刻み 0 の入力の番号（クライアントの「台本を始める … 入力の番号 N」の N + 1）")
    ap.add_argument("--name", default="")
    ap.add_argument("--json", default="")
    a = ap.parse_args()
    rows, hits = read(a.log, a.side, a.name)
    if not rows:
        print("[T9-SCENE] 🔴 [CC-SPD] の行が無い（側 %s）= 未測定" % a.side)
        return 2
    names = sorted(set(r["name"] for r in rows))
    if len(names) > 1 and not a.name:
        print("[T9-SCENE] 🔴 機体が %d（%s）= --name で 1 つに" % (len(names), ", ".join(names)))
        return 2
    nm = names[0]
    for r in rows:
        r["r"] = r["seq"] - (a.s0 if a.side in ("S", "C") else 0)
    byr = {}
    for r in rows:
        byr.setdefault(r["r"], r)   # 同じ番号の行が 2 つ（サーバーの当て推量のくり返し）= 最初の行
    out = {"log": a.log, "side": a.side, "name": nm, "kind": rows[-1]["k"], "n_rows": len(rows)}
    # ---- 直線: 加速の刻みの数・保つ幅 ----
    st = [byr[r] for r in sorted(byr) if 480 <= r < 2100]   # 480〜599 = 牛歩（台本 41・t9_1c から）・Space の始めは行の旗で見つける
    r0 = next((x["r"] for x in st if x["bst"] == 1 and x["brk"] == 0), None)
    cap = max((x["cap"] for x in st if x["cap"] > 0), default=0.0)
    v0 = byr[r0 - 1]["v"] if (r0 is not None and (r0 - 1) in byr) else None
    rr = next((x["r"] for x in st if r0 is not None and x["r"] >= r0 and cap > 0 and x["v"] >= cap - 0.01), None)
    hold = []
    for x in st:   # 🔴 保つ窓 = 上限に届いた刻みから、Space を離す（bst 0 か brk 1）前まで（台本の刻みの範囲で切らない = 両側の刻みのずれに依らない）
        if rr is None or x["r"] < rr:
            continue
        if x["bst"] != 1 or x["brk"] != 0:
            break
        hold.append(x["v"])
    out["ramp"] = {"r_space": r0, "v_before": v0, "cap": cap, "r_cap": rr, "steps": (rr - r0) if (rr is not None and r0 is not None) else None,
                   "hold_n": len(hold), "hold_min": min(hold) if hold else None, "hold_max": max(hold) if hold else None}
    rp = out["ramp"]
    print("[T9-SCENE] %s 側 %s・型 %d・行 %d ｜ 直線: Space の刻み r=%s（前の速さ %s）→ 上限 %.3f に r=%s = %s 刻み（%.3f 秒）｜ 保つ %d 刻み: %.4f〜%.4f（幅 %.4f m/s）" % (
        nm, a.side, out["kind"], len(rows), r0, "%.3f" % v0 if v0 is not None else "?", cap, rr, rp["steps"], (rp["steps"] or 0) / 120.0,
        len(hold), rp["hold_min"] or 0.0, rp["hold_max"] or 0.0, ((rp["hold_max"] or 0.0) - (rp["hold_min"] or 0.0))))
    # ---- 壁の場面: 当たり・跳ね返り・止まった ----
    step2r = {x["step"]: x["r"] for x in rows}
    steps_sorted = sorted(step2r)

    def r_of_step(s):
        import bisect
        i = bisect.bisect_left(steps_sorted, s)
        i = min(max(i, 0), len(steps_sorted) - 1)
        return step2r[steps_sorted[i]]
    scenes = []
    tot = {"hits": 0, "bounced": 0, "nobounce_fast": 0, "stop_first": 0, "stop_any": 0, "wave_hits": 0}
    # 🔴 tune9 段 2・網の監査 s2 L2: 種類 3 = 進む壁の押しの当たり（ビルド t9_2d から）= 壁の場面の数から外して別に数える
    tot["wave_hits"] = sum(1 for h in hits if h["name"] == nm and h["kind"] == 3)
    for k in range(12):
        b = 2280 + 840 * k
        hk = [h for h in hits if h["name"] == nm and h["kind"] != 3 and b <= r_of_step(h["step"]) < b + 840]
        sc = {"k": k, "what": SCENES[k], "hits": len(hk), "bounced": sum(h["bounced"] for h in hk), "into_max": max((h["into"] for h in hk), default=0.0),
              "nobounce_fast": sum(1 for h in hk if h["into"] > 4.0 and not h["bounced"]), "stops": []}
        for j, h in enumerate(hk):
            rh = r_of_step(h["step"])
            after = [byr[r]["v"] for r in range(rh + 6, rh + 30) if r in byr]
            stopped = bool(after) and max(after) < 1.0
            if stopped:
                sc["stops"].append(j)
        sc["stop_first"] = 1 if (0 in sc["stops"]) else 0
        scenes.append(sc)
        tot["hits"] += sc["hits"]; tot["bounced"] += sc["bounced"]; tot["nobounce_fast"] += sc["nobounce_fast"]
        tot["stop_first"] += sc["stop_first"]; tot["stop_any"] += len(sc["stops"])
        print("    場面 %2d %-14s 当たり %d・跳ね返り %d・面へ最大 %.1f m/s・4 m/s より速いのに跳ね返らない %d・止まった %s" % (
            k, SCENES[k], sc["hits"], sc["bounced"], sc["into_max"], sc["nobounce_fast"], ("最初の当たりで" if sc["stop_first"] else "") + (("%d 回" % len(sc["stops"])) if sc["stops"] else "0")))
    out["scenes"] = scenes
    out["tot"] = tot
    print("[T9-SCENE] 合計: 当たり %d・跳ね返り %d・4 m/s より速いのに跳ね返らない %d・最初の当たりで止まった %d・止まった（全部の当たり）%d ｜ 進む壁の押しの当たり（種類 3・別に数えた）%d" % (
        tot["hits"], tot["bounced"], tot["nobounce_fast"], tot["stop_first"], tot["stop_any"], tot["wave_hits"]))
    if a.json:
        io.open(a.json, "w", encoding="utf-8").write(json.dumps(out, ensure_ascii=False, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
