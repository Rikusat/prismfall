# -*- coding: utf-8 -*-
"""tune9 段 2（docs/78 §5z-36 の 3 (d)）: bot の走り方を型 0 と型 1 で比べる（同じ種の試合のサーバーのログ）。
   読む物: [CC-MATCH] 結果（bot ごとの 撃破・倒された・動けない回・止まった秒・生きた秒・走った m・道が無かった回）
          [CC-BOUNCE]（型 1 の跳ね返り・xgear.CCHitLog 1 の時だけ）= bot ごとの跳ね返りの数と「詰まり」
          （同じ機体が 6 秒の内に、前の跳ね返りから 5 m の内で 3 回以上跳ね返った = 壁の前で行ったり来たり）
          [CC-HIT]（当たり 1 m/s 超）
   py -3 -X utf8 t9_botmove.py <server.log> [<server.log> ...] [--md out.md]"""
import argparse
import io
import math
import re
import sys

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
MATCH = re.compile(r"\[CC-MATCH\] 結果 seed=(\d+).*?scoreA=([\d.]+) scoreB=([\d.]+) t=([\d.]+).*?killsA=(\d+) killsB=(\d+)")
BNC = re.compile(r"\[CC-BOUNCE\] gt=([\d.\-]+) (.+?) (XGearCCPawn_\d+) 回 (\d+)（\+(\d+)）位置 x=([\d.\-]+) y=([\d.\-]+)")
HIT = re.compile(r"\[CC-HIT\] gt=([\d.\-]+) (.+?) (XGearCCPawn_\d+) ")
KIND = re.compile(r"\[CC-MOVEKIND\] 走行の型 = (\d)")
ROLE = ["アサルト", "ディフェンダー", "サポート", "オペレーター", "ジャマー"]


def one(path):
    res, kind, bn, nhit = None, None, {}, {}
    for ln in io.open(path, encoding="utf-8", errors="replace"):
        if kind is None:
            k = KIND.search(ln)
            if k:
                kind = int(k.group(1))
        m = BNC.search(ln)
        if m:
            g = m.groups()
            bn.setdefault(g[2], []).append((float(g[0]), float(g[5]), float(g[6]), g[1].strip()))
            continue
        h = HIT.search(ln)
        if h:
            nhit[h.group(3)] = nhit.get(h.group(3), 0) + 1
            continue
        if "[CC-MATCH] 結果" in ln:
            hm = MATCH.search(ln)
            bots = [b.split(",") for b in re.findall(r"bot=([^ ]+)", ln)]
            res = (hm.groups() if hm else None, bots)
    # 詰まり: 6 秒の内・前の跳ね返りから 5 m の内の跳ね返りが 3 回以上続いた塊
    jam, jam_b, per = 0, 0, {}
    for actor, xs in bn.items():
        tag = xs[0][3]
        run = 1
        n_jam = 0
        for i in range(1, len(xs)):
            if xs[i][0] - xs[i - 1][0] <= 6.0 and math.hypot(xs[i][1] - xs[i - 1][1], xs[i][2] - xs[i - 1][2]) <= 5.0:
                run += 1
                if run == 3:
                    n_jam += 1
            else:
                run = 1
        per[actor] = (tag, len(xs), n_jam)
        jam += n_jam
    return kind, res, per, sum(len(v) for v in bn.values()), sum(nhit.values()), jam


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("logs", nargs="+")
    ap.add_argument("--md", default="")
    a = ap.parse_args()
    out = []
    for p in a.logs:
        kind, res, per, nb, nh, jam = one(p)
        if not res or not res[0]:
            print("🔴", p, "結果の行が無い = 未測定")
            continue
        h, bots = res
        tot = {"dist": 0.0, "stuck": 0, "idle": 0.0, "alive": 0.0, "nopath": 0}
        lines = []
        for x in bots:
            tot["dist"] += float(x[12]); tot["stuck"] += int(x[9]); tot["idle"] += float(x[10]); tot["alive"] += float(x[11]); tot["nopath"] += int(x[14])
            lines.append("| %s | %s | %s / %s | %s | %s | %s | %s |" % (x[0], ROLE[int(x[2])] if x[2].isdigit() and int(x[2]) < 5 else x[2], x[3], x[5], x[9], x[10], x[12], x[14]))
        head = "%s ｜ 型 %s ｜ 種 %s ｜ 得点 %s : %s・撃破 %s : %s・%s 秒 ｜ bot %d 機の合計: 走った %.0f m・動けない %d 回・止まった %.0f 秒・道が無かった %d 回 ｜ 跳ね返り %d・詰まり（6 秒の内に 5 m の内で 3 回以上）%d・当たり %d" % (
            p, kind, h[0], h[1], h[2], h[4], h[5], h[3], len(bots), tot["dist"], tot["stuck"], tot["idle"], tot["nopath"], nb, jam, nh)
        print(head)
        worst = sorted(per.values(), key=lambda v: -v[2])[:5]
        if worst and worst[0][2] > 0:
            print("   詰まりの多い機体:", " / ".join("%s 跳ね返り %d・詰まり %d" % w for w in worst if w[2] > 0))
        out.append((head, lines))
    if a.md:
        with io.open(a.md, "w", encoding="utf-8") as fh:
            for head, lines in out:
                fh.write("- " + head + "\n\n| bot | 役 | 撃破 / 倒された | 動けない回 | 止まった秒 | 走った m | 道が無かった回 |\n|---|---|---|---|---|---|---|\n" + "\n".join(lines) + "\n\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
