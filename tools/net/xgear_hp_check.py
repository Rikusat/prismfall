#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""xgear_hp_check.py — 台本 18（形 A・xgear.CCRuleTest 18）で、HP の届き方を docs/78 §5i-3 と docs/86 §6 に比べる。
   サーバーの行 [CC-HPS]（当てた・印・毎刻の全機の HP）とクライアントの行 [CC-HPV]（xgear.CCSkillProbe 1・2 Hz）を突き合わせる。

   回し方（形 A・遅れ 100 ms）:
     MSYS_NO_PATHCONV=1 py -3 -X utf8 tools/net/xgear_net_run.py --map /Game/XGear/Maps/XGear_CCK_HaloB --sec 46 --lag 100 --jitter 10 \
         --client-exec "xgear.CCSkillProbe 1" --server-exec "xgear.CCMatch 1, xgear.CCRuleTest 18, xgear.CCPreSec 6" --out C:/xgear_tools/t4/hp18
     py -3 -X utf8 tools/net/xgear_hp_check.py C:/xgear_tools/t4/hp18
   陰性対照（エンジンの中）: 同じに --server-exec へ "xgear.CCTeamStateAll 1, xgear.CCMarkHP 0" を足したランは、
     「敵の器から読めた」と「印の HP」の行が ❌ になる（--expect-off で名指しを確かめる）。
   陰性対照（道具）: --neg = 窓を狭める・値をずらすと行が ❌ になる事を確かめる。"""
import io
import os
import re
import sys

for _s in (sys.stdout, sys.stderr):
    try:
        _s.reconfigure(encoding="utf-8", errors="replace")
    except Exception:  # noqa: BLE001
        pass

RE_SETUP = re.compile(r"\[CC-HPS\] t=([-0-9.]+) 台本 18: 人 = (\S+)（チーム (\d+)）・E0 = (\S+)・E1 = (\S+)・A1 = (\S+)")
RE_HIT = re.compile(r"\[CC-HPS\] t=([-0-9.]+) 当てた: 人 → (\S+) ([0-9.]+)（残り (-?\d+)）｜ 味方が受けた: (\S+) → (\S+) ([0-9.]+)（残り (-?\d+)）｜ 置けた (\d)")
RE_MARK = re.compile(r"\[CC-HPS\] t=([-0-9.]+) 印: (\S+) を人のチームに 4 秒（HP (-?\d+)）")
RE_TICK = re.compile(r"\[CC-HPS\] t=([-0-9.]+) 毎刻:((?: \S+:-?\d+)*) ｜ 送った (\d+)")
RE_CLI = re.compile(r"\[CC-HPV\] t=([-0-9.]+) 自機 HP ([0-9.]+) / ([0-9.]+) ｜ 敵 (\d+) 機: 機体の欄の HP が 0 でない (\d+)・敵の器から読めた (\d+) ｜ 当てた記録 (\d+):((?: \S+:-?\d+)*) ｜ 印の HP:((?: \S+:-?\d+)*) ｜ "
                    r"味方 (\d+) 機: 器の HP (\d+):((?: \S+:-?\d+)*)")
D = {"win": 0.75, "hit_arrive": 1.6, "bar_sec": 2.0, "mark_sec": 4.0}


def kv(s):
    out = {}
    for tok in s.split():
        if ":" in tok:
            k, v = tok.rsplit(":", 1)
            try:
                out[k] = int(v)
            except ValueError:
                pass
    return out


def parse(d):
    srv, cli = os.path.join(d, "server.log"), os.path.join(d, "client.log")
    o = {"setup": None, "hits": [], "marks": [], "ticks": [], "rows": [], "sent": 0}
    for ln in io.open(srv, encoding="utf-8", errors="replace"):
        m = RE_SETUP.search(ln)
        if m:
            o["setup"] = dict(t=float(m.group(1)), team=int(m.group(3)), e0=m.group(4), e1=m.group(5), a1=m.group(6))
            continue
        m = RE_HIT.search(ln)
        if m:
            o["hits"].append(dict(t=float(m.group(1)), e0=m.group(2), d0=float(m.group(3)), r0=int(m.group(4)), a1=m.group(6), d1=float(m.group(7)), r1=int(m.group(8)), put=int(m.group(9))))
            continue
        m = RE_MARK.search(ln)
        if m:
            o["marks"].append(dict(t=float(m.group(1)), who=m.group(2), hp=int(m.group(3))))
            continue
        m = RE_TICK.search(ln)
        if m:
            o["ticks"].append((float(m.group(1)), kv(m.group(2))))
            o["sent"] = int(m.group(3))
    for ln in io.open(cli, encoding="utf-8", errors="replace"):
        m = RE_CLI.search(ln)
        if m:
            g = m.groups()
            o["rows"].append(dict(t=float(g[0]), hp=float(g[1]), mhp=float(g[2]), nfoe=int(g[3]), raw=int(g[4]), cont=int(g[5]), nhit=int(g[6]), hit=kv(g[7]), mark=kv(g[8]),
                                  nally=int(g[9]), nallyc=int(g[10]), ally=kv(g[11])))
    return o


def srv_has(o, tag, val, t, win):
    for ts, m in o["ticks"]:
        if abs(ts - t) <= win and tag in m and abs(m[tag] - val) <= 1:
            return True
    return False


def rows(o, d):
    R = []

    def add(name, got, want, ok):
        R.append((ok, name, got, want))

    st, hits, marks, cr = o["setup"], o["hits"], o["marks"], o["rows"]
    t0 = (st["t"] + 1.0) if st else 8.0
    play = [r for r in cr if r["t"] >= t0]
    add("行の数: 手元の行 ≥ 30・サーバーの毎刻 ≥ 60・当てた ≥ 5・印 ≥ 2", "%d・%d・%d・%d" % (len(play), len(o["ticks"]), len(hits), len(marks)), "≥ 30・60・5・2",
        bool(st) and len(play) >= 30 and len(o["ticks"]) >= 60 and len(hits) >= 5 and len(marks) >= 2)
    bad_put = [h for h in hits if not (h["put"] == 1 and h["d0"] > 0 and h["d1"] > 0)]
    add("試しが効いた: 置けた・人 → E0 と E1 → A1 のダメージが 0 でない（安全地帯に掛からない）", "外れ %d / %d" % (len(bad_put), len(hits)), "外れ 0", bool(hits) and not bad_put)
    own = [r for r in play if r["hp"] > 0 and srv_has(o, "人", int(round(r["hp"])), r["t"], d["win"])]
    add("自機の HP（持ち主だけに届く）= サーバーの値と一致", "%d / %d" % (len(own), len(play)), "≥ 95%", bool(play) and len(own) >= 0.95 * len(play))
    nfoe_min = min((r["nfoe"] for r in play), default=0)
    raw = [r for r in play if r["raw"] > 0]
    add("敵の機体の欄の HP は届かない（0 でない行）・見えている敵の数の最小", "%d 行・敵 %d 機" % (len(raw), nfoe_min), "0 行・敵 ≥ 3 機", bool(play) and not raw and nfoe_min >= 3)
    cont = [r for r in play if r["cont"] > 0]
    add("敵の器（敵チームの味方の HP）は届かない（読めた行）", "%d 行" % len(cont), "0 行", bool(play) and not cont)
    # 評価できる当たり = 窓（当たり → +hit_arrive 秒）に手元の行が在り、次の当たりが窓より後（前の当たりの値が上書きされる前に 2 Hz の行が読める）。
    #   除いた当たりは数と理由を出す（黙って甘くしない = docs/56 の類型 D）。評価できた数に下限を置く
    t_last = cr[-1]["t"] if cr else -1.0
    ev, ex_over, ex_end = [], 0, 0
    for i, h in enumerate(hits):
        t_next = hits[i + 1]["t"] if i + 1 < len(hits) else 1.0e9
        if h["t"] + d["hit_arrive"] > t_last:
            ex_end += 1
        elif t_next < h["t"] + d["hit_arrive"]:
            ex_over += 1
        else:
            ev.append(h)
    got = 0
    for h in ev:
        if any(h["t"] < r["t"] <= h["t"] + d["hit_arrive"] and r["hit"].get(h["e0"], -9) >= 0 and abs(r["hit"][h["e0"]] - h["r0"]) <= 1 for r in cr):
            got += 1
    add("当てた敵の HP が当てた本人に届く（%.1f 秒以内・値 = 当てた後の HP）・評価できた当たり ≥ 5（除いた: 次の当たりが窓の内 %d・手元が閉じた後 %d）" % (d["hit_arrive"], ex_over, ex_end),
        "%d / %d" % (got, len(ev)), "全部・≥ 5", len(ev) >= 5 and got == len(ev))
    late = 0
    for i, h in enumerate(hits):
        t_next = hits[i + 1]["t"] if i + 1 < len(hits) else h["t"] + 4.0
        late += sum(1 for r in cr if h["t"] + d["bar_sec"] + 0.6 <= r["t"] <= t_next - 0.1 and h["e0"] in r["hit"])
    add("当てた記録は %.0f 秒で消える（次に当てるまでの、%.1f 秒より後の行に残っていない）" % (d["bar_sec"], d["bar_sec"] + 0.6), "残った行 %d" % late, "0", bool(hits) and late == 0)
    others = sum(1 for r in play for k in r["hit"] if st and k != st["e0"])
    add("当てた記録は当てた相手だけ（ほかの敵の記録の数）", "%d" % others, "0", bool(st) and others == 0)
    in_m, ok_m = 0, 0
    for mk in marks:
        for r in cr:
            if mk["t"] + 0.6 <= r["t"] <= mk["t"] + d["mark_sec"] - 0.6:
                in_m += 1
                v = r["mark"].get(mk["who"], None)
                if v is not None and srv_has(o, mk["who"], v, r["t"], d["win"]):
                    ok_m += 1
    add("スキャン中の敵の HP が見ている側のチームに届く（印の間の行 = サーバーの値と一致）", "%d / %d" % (ok_m, in_m), "≥ 90%", in_m > 0 and ok_m >= 0.9 * in_m)
    out_m = 0
    for r in play:
        if not any(mk["t"] - 0.2 <= r["t"] <= mk["t"] + d["mark_sec"] + 0.6 for mk in marks) and r["mark"]:
            out_m += 1
    add("印が無い間は、印の HP も無い（行）", "%d" % out_m, "0", bool(play) and out_m == 0)
    a_ok, a_n, a_miss = 0, 0, 0
    for r in play:
        if r["nallyc"] != r["nally"]:
            a_miss += 1
        for k, v in r["ally"].items():
            a_n += 1
            if srv_has(o, k, v, r["t"], d["win"]):
                a_ok += 1
    add("味方の HP は味方の器で届く（値 = サーバーと一致）・器に全部の味方が在る", "%d / %d・欠けた行 %d" % (a_ok, a_n, a_miss), "≥ 95%・0", a_n > 0 and a_ok >= 0.95 * a_n and a_miss == 0)
    a1 = st["a1"] if st else ""
    a1_moved = 0
    for h in ev:   # 上と同じ「評価できる当たり」だけ（窓の内に次の当たり = 値が上書き / 手元が閉じた後 = 行が無い）
        if any(h["t"] + 0.3 <= r["t"] <= h["t"] + 1.5 and r["ally"].get(a1, -9) == h["r1"] for r in cr):
            a1_moved += 1
    add("味方 A1 が受けたダメージが味方の画面に届く（1.5 秒以内・値 = 受けた後の HP・評価できた当たりだけ）", "%d / %d" % (a1_moved, len(ev)), "全部・≥ 5", len(ev) >= 5 and a1_moved == len(ev))
    return R


def main():
    if len(sys.argv) < 2:
        print(__doc__)
        return 2
    o = parse(sys.argv[1])
    print("[HP-CHECK] %s ｜ サーバー: 当てた %d・印 %d・毎刻 %d・送った %d ｜ 手元の行 %d" % (sys.argv[1], len(o["hits"]), len(o["marks"]), len(o["ticks"]), o["sent"], len(o["rows"])))
    if o["setup"]:
        print("  台本: 人のチーム %d・E0 = %s・E1 = %s・A1 = %s" % (o["setup"]["team"], o["setup"]["e0"], o["setup"]["e1"], o["setup"]["a1"]))
    if "--neg" in sys.argv:
        base = len([r for r in rows(o, D) if not r[0]])
        bad = 0
        for k, v2 in (("win", 0.0), ("hit_arrive", 0.01), ("bar_sec", 0.5), ("mark_sec", 1.0)):
            d2 = dict(D)
            d2[k] = v2
            ng = len([r for r in rows(o, d2) if not r[0]])
            hit = ng > base
            bad += 0 if hit else 1
            print("  %s 設計の数 %s を %.2f → %.2f に動かす → ❌ の行 %d（元 %d）" % ("✅" if hit else "🔴", k, D[k], v2, ng, base))
        print("[HP-CHECK] 陰性対照 %s %d / 4 を名指しした" % ("✅" if bad == 0 else "🔴", 4 - bad))
        return 0 if bad == 0 else 1
    R = rows(o, D)
    for ok, name, got, want in R:
        print("  %s %s ｜ 実測 %s ｜ 決まり %s" % ("✅" if ok else "❌", name, got, want))
    ng = sum(1 for r in R if not r[0])
    if "--expect-off" in sys.argv:
        names = [r[1] for r in R if not r[0]]
        need = ["敵の器（敵チームの味方の HP）は届かない", "スキャン中の敵の HP が見ている側のチームに届く"]
        miss = [n for n in need if not any(x.startswith(n) for x in names)]
        print("[HP-CHECK] 陰性対照（器を全員に・印の HP を切ったラン）%s ❌ %d 行・名指しするはずの %d 行のうち外したもの %d%s" % (
            "✅" if not miss else "🔴", ng, len(need), len(miss), ("（" + " / ".join(miss) + "）") if miss else ""))
        return 0 if not miss else 1
    print("[HP-CHECK] %s %d / %d 行が決まりの内" % ("✅" if ng == 0 else "❌", len(R) - ng, len(R)))
    return 0 if ng == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
