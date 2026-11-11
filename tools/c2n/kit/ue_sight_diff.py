# -*- coding: utf-8 -*-
"""C-2N-G: 射線の検算の書き出し（[CC-SIGHT]・xgear.CCSightDump 1 = Saved/XGearAuto/ccsight_<mask>_<目 cm>_<CCSight>.txt）2 つの差。
   前後で同じ目（番号・名前・位置が一致）のとき、遮られた対の集合の差 = 変わった射線（前だけ遮られた / 後だけ遮られた）を数え、場所（要所の名前）で集計する。

  使い方: py -3 -X utf8 tools/c2n/kit/ue_sight_diff.py <前.txt> <後.txt> [--top 20]
"""
import argparse
import collections
import io
import sys


def load(p):
    eyes, blocked = {}, {}
    head = ""
    # 🔴 UE の FFileHelper は非 ASCII（遮った物の「腰壁」）があると UTF-16（BOM FF FE）で書く = 先頭で見分ける
    with open(p, "rb") as fh:
        bom = fh.read(2)
    enc = "utf-16" if bom == bytes([0xFF, 0xFE]) else "utf-8"
    for ln in io.open(p, encoding=enc, errors="replace"):
        ln = ln.rstrip("\n")
        if ln.startswith("#"):
            head = ln
        elif ln.startswith("E "):
            f = ln.split(" ")
            eyes[int(f[1])] = (f[2], float(f[3]), float(f[4]), float(f[5]))
        elif ln.startswith("B "):
            f = ln.split(" ", 3)
            blocked[(int(f[1]), int(f[2]))] = f[3] if len(f) > 3 else ""
    return head, eyes, blocked


def place(lab):
    """要所の名前 → 場所（経路は名前だけ・点の番号を落とす）"""
    f = lab.split(":")
    return ":".join(f[:2]) if f[0] == "route" else lab


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("before")
    ap.add_argument("after")
    ap.add_argument("--top", type=int, default=20)
    a = ap.parse_args()
    h1, e1, b1 = load(a.before)
    h2, e2, b2 = load(a.after)
    print("前:", h1)
    print("後:", h2)
    same_eyes = (len(e1) == len(e2)) and all(e1[k][0] == e2[k][0] and abs(e1[k][1] - e2[k][1]) < 0.01 and abs(e1[k][2] - e2[k][2]) < 0.01 for k in e1)
    dz = max((abs(e1[k][3] - e2[k][3]) for k in e1 if k in e2), default=0.0)
    print("目: 前 %d・後 %d・名前と位置が同じ %s・高さの差の最大 %.3fm" % (len(e1), len(e2), "✅" if same_eyes else "🔴 違う", dz))
    if not same_eyes:
        print("🔴 目が違う = 対の差は読めない（要所の並びか床が変わった）")
        return 2
    only1 = set(b1) - set(b2)
    only2 = set(b2) - set(b1)
    print("遮られた対: 前 %d・後 %d ｜ 前だけ遮られた（後は通る）%d・後だけ遮られた（前は通る）%d = 変わった射線 %d" % (len(b1), len(b2), len(only1), len(only2), len(only1) + len(only2)))
    for title, s_, src in (("後だけ遮られた（新しく止まる射線）", only2, b2), ("前だけ遮られた（新しく通る射線）", only1, b1)):
        if not s_:
            continue
        by_cls = collections.Counter(src[k] for k in s_)
        by_place = collections.Counter()
        for (i, j) in s_:
            by_place[tuple(sorted((place(e2[i][0]), place(e2[j][0]))))] += 1
        print("  %s: %d ｜ 遮った物: %s" % (title, len(s_), "・".join("%s %d" % kv for kv in by_cls.most_common(6))))
        for (pa, pb), n in by_place.most_common(a.top):
            print("    %s ↔ %s: %d" % (pa, pb, n))
        zs = sorted(e2[i][3] for (i, j) in s_) + sorted(e2[j][3] for (i, j) in s_)
        if zs:
            print("    目の高さ: 最小 %.2f・最大 %.2f m" % (zs[0], zs[-1]))
    return 0


if __name__ == "__main__":
    sys.exit(main())
