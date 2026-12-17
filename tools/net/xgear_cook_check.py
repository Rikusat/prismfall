#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""xgear_cook_check.py — 🔴 LOAD1（Ric 2026-12-17・REPORT_load1.md §4b）: 梱包（製品の版）に入っていない資産を数える。

  py -3 -X utf8 tools/net/xgear_cook_check.py <計器の CSV> [<CSV> ...] [--cooked <焼いた物の Content>] [--gate]

読む物 = フレームの計器（-XGearFrameRec=）の同期の読み込みの行（L）。🔴 開発の版のクライアントの CSV を渡す:
  製品の版の CSV は、欠けた部品の先の読み込みを頼まない = 行が少なく出る（HUD の部品 62 行 対 開発の版 178 行だった）。
出す物 = 読んだ /Game の名前のうち、元の Content に在るのに焼いた物の置き場に無い物（置き場ごとの数と例）。
  元にも無い名前（「チームの版が在るか試すだけ」など）は欠けではない = 数だけ出す。
--gate = 欠け 0 で ✅。読んだ名前が 100 個より少ない = 🔴（場面が無い = 確かめていない）"""
import collections
import io
import os
import sys

for _s in (sys.stdout, sys.stderr):
    try:
        _s.reconfigure(encoding="utf-8", errors="replace")
    except Exception:  # noqa: BLE001
        pass

SRC = "C:/UE/XGear5/Content"
COOKED = "C:/UE/XGear5/Saved/Cooked/Windows/XGear5/Content"


def have(root, rel):
    return os.path.exists(root + "/" + rel + ".uasset") or os.path.exists(root + "/" + rel + ".umap")


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    gate = "--gate" in sys.argv
    cooked = COOKED
    if "--cooked" in sys.argv:
        cooked = sys.argv[sys.argv.index("--cooked") + 1]
        args = [a for a in args if a != cooked]
    if not args:
        print(__doc__)
        return 2
    seen = set()
    for path in args:
        for ln in io.open(path, encoding="utf-8", errors="replace"):
            c = ln.rstrip("\n").split(",")
            if c[0] == "L" and len(c) >= 3 and c[2].startswith("/Game/"):
                seen.add(c[2])
    miss, ex, nosrc = collections.Counter(), collections.defaultdict(list), 0
    for pk in sorted(seen):
        rel = pk[len("/Game/"):]
        if have(cooked, rel):
            continue
        if not have(SRC, rel):
            nosrc += 1
            continue
        p = pk.split("/")
        g = "/".join(p[:5]) if len(p) > 5 else "/".join(p[:4])
        miss[g] += 1
        ex[g].append(p[-1])
    n = sum(miss.values())
    print("[COOK-CHECK] CSV %d 本 ｜ 読んだ /Game の名前 %d 個 ｜ 元にも無い（試すだけの名前）%d 個 ｜ 焼いた物 = %s" % (len(args), len(seen), nosrc, cooked))
    print("  %s 元に在るのに梱包に無い = %d 個" % ("✅" if n == 0 else "❌", n))
    for g, k in miss.most_common():
        print("     %s %d 個 ｜ 例 %s" % (g, k, " / ".join(ex[g][:4])))
    if len(seen) < 100:
        print("[COOK-CHECK] 🔴 読んだ名前が少ない（%d）= 場面が無い = 確かめていない" % len(seen))
        return 1
    if not os.path.isdir(cooked):
        print("[COOK-CHECK] 🔴 焼いた物の置き場が無い: %s" % cooked)
        return 1
    return (0 if n == 0 else 1) if gate else 0


if __name__ == "__main__":
    sys.exit(main())
