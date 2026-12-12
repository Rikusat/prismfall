# -*- coding: utf-8 -*-
"""tune8 4 回目: r4_series.txt のランから、速さの数を取り出す（読むだけ）。

  py -3 -X utf8 tools/look/beta/tune8/scripts/t8_r4_series.py <ue.log> [<ue.log> …]   = ランごとに表の 1 行

  区間（台本の順）: (c) W だけ 6 秒 → (a) 止まった所（牛歩）から Space だけ 12 秒 → W 5 秒 → (b) そのまま W + Space 5 秒 → (e) 止まった所から W + Space 6 秒。
  上限 = [CC-PROTO-SET] の行の「上限」（小数 2 桁 = 役の最高速 × 組）。着いた秒 = 速さ ≥ 上限 − 0.05 の最初の記録の行（0.05 秒ごと・押した台本の行の時刻から）。
  (d) 揺れ = (a) の区間で、着いた 0.2 秒後から押して 10 秒までの速さの 最大 − 最小（Space を 10 秒押し続けた時）。
  (c) W だけの「着いた」= その区間の最高速 − 0.05 に着いた秒。押した時の速さ = 区間の最初の記録の行。
  陰性対照: 上限を 1 m/s 上げた写しでは (a) の「着いた」が出ない事（着かない = 道具が上限の手前で早く「着いた」と言わない）。
"""
import io
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import t8_series as S  # noqa: E402

RSET = re.compile(r"\[CC-PROTO-SET\] ロール (\d+) → 組 (\d+) = (.*?)（.*上限 ([0-9.]+) m/s・止まった所から上限まで ([0-9.]+) 秒")
ROLES = ["アサルト", "ディフェンダー", "サポート", "オペレーター", "ジャマー"]


def info(p):
    for l in io.open(p, encoding="utf-8", errors="replace"):
        m = RSET.search(l)
        if m:
            return int(m.group(1)), int(m.group(2)), m.group(3), float(m.group(4)), float(m.group(5))
    return None


def first_at(v, x):
    return next((t for (t, sp, _a) in v if sp >= x - 0.05), None)


def analyze(p, cap_shift=0.0):
    inf = info(p)
    if not inf:
        return None
    role, st, name, cap, ramp = inf
    cap += cap_shift
    segs = [s for s in S.read(p) if s["v"]]
    w = [s for s in segs if s["keys"] == "w"]
    sp = [s for s in segs if s["keys"] == "space"]
    ws = [s for s in segs if s["keys"] == "w space"]
    assert len(w) >= 2 and len(sp) >= 1 and len(ws) >= 2, (p, len(w), len(sp), len(ws))
    c, a, b, e = w[0], sp[0], ws[0], ws[1]
    r = {"role": role, "set": st, "name": name, "cap": cap, "ramp": ramp}
    vmax_w = max(x[1] for x in c["v"])
    r["c"] = {"v0": c["v"][0][1], "t": first_at(c["v"], vmax_w), "vmax": vmax_w, "v": c["v"]}
    ta = first_at(a["v"], cap)
    win = [x[1] for x in a["v"] if ta is not None and ta + 0.2 <= x[0] <= 10.0]
    r["a"] = {"v0": a["v"][0][1], "t": ta, "vmax": max(x[1] for x in a["v"]), "v": a["v"]}
    r["d"] = {"lo": min(win), "hi": max(win), "sw": max(win) - min(win), "n": len(win)} if win else None
    r["b"] = {"v0": b["v"][0][1], "t": first_at(b["v"], cap), "vmax": max(x[1] for x in b["v"]), "v": b["v"]}
    r["e"] = {"v0": e["v"][0][1], "t": first_at(e["v"], cap), "vmax": max(x[1] for x in e["v"]), "v": e["v"]}
    return r


def f(x, k=2):
    return "—" if x is None else ("%." + str(k) + "f") % x


def main():
    print("| ロール | 組（上限 m/s）| (a) 止まった所から Space だけ: 押した時 → 上限まで 秒・最高速 | (d) 10 秒押し続けた揺れ m/s（下〜上）| (b) W で走っている所から Space: 押した時 → 上限まで 秒 | (e) 止まった所から W + Space: 上限まで 秒 | (c) W だけ: 最高速・着いた秒 |")
    print("|---|---|---|---|---|---|---|")
    neg_ok = True
    for p in sys.argv[1:]:
        r = analyze(p)
        if not r:
            print("| %s | 組の行が無い |" % p)
            continue
        d = r["d"]
        print("| %s | %d（%s）| %s → %s 秒・%s | %s（%s〜%s）| %s → %s 秒 | %s 秒 | %s・%s 秒 |" % (
            ROLES[r["role"]] if 0 <= r["role"] < len(ROLES) else r["role"], r["set"], f(r["cap"]),
            f(r["a"]["v0"]), f(r["a"]["t"]), f(r["a"]["vmax"]),
            f(d["sw"] if d else None), f(d["lo"] if d else None), f(d["hi"] if d else None),
            f(r["b"]["v0"]), f(r["b"]["t"]), f(r["e"]["t"]), f(r["c"]["vmax"]), f(r["c"]["t"])))
        n = analyze(p, cap_shift=1.0)
        if n["a"]["t"] is not None:
            neg_ok = False
    print("陰性対照（上限を 1 m/s 上げた写しでは (a) の「着いた」が出ない）: %s" % ("OK 全部のランで出なかった" if neg_ok else "NG 出たランがある = 道具が早く「着いた」と言う"))


if __name__ == "__main__":
    main()
