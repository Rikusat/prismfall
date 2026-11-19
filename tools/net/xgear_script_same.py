#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""xgear_script_same.py — 「1 倍と早回しで同じ結果」の行（完成フェーズ 段 1・docs/86 §3b）。

  台本（xgear.CCScript 1 = 入力を刻みの番号だけで決める）を 2 本のランで回し、[CC-SCRIPT] の行（600 刻みごとの位置・向き・速さ）が
  文字まで同じかを比べる。位置は 0.001 cm・向きは 0.0001° の桁まで印字してある。

  使い方:
    MSYS_NO_PATHCONV=1 py -3 -X utf8 tools/net/xgear_net_run.py --map /Game/XGear/Maps/XGear_CC_BasinA --sec 80 --server-only \
        --server-exec "xgear.CCScript 1" --out C:/xgear_tools/script_1x
    MSYS_NO_PATHCONV=1 py -3 -X utf8 tools/net/xgear_net_run.py --map /Game/XGear/Maps/XGear_CC_BasinA --sec 40 --server-only \
        --server-exec "xgear.CCScript 1, xgear.CCTimeK 4" --out C:/xgear_tools/script_4x
    py -3 -X utf8 tools/net/xgear_script_same.py C:/xgear_tools/script_1x/server.log C:/xgear_tools/script_4x/server.log [--expect-differ]

  --expect-differ = 陰性対照（例: 片方を xgear.CCSimHz 60 で回す）= 違う行が在れば ✅。
  終了コード 0 = 期待どおり。
"""
import io
import re
import sys

for _s in (sys.stdout, sys.stderr):
    try:
        _s.reconfigure(encoding="utf-8", errors="replace")
    except Exception:  # noqa: BLE001
        pass


def load(p):
    out = {}
    for l in io.open(p, encoding="utf-8", errors="replace"):
        m = re.search(r"\[CC-SCRIPT\] (\S+) ｜ 刻み (\d+) ｜ (.*)$", l)
        if m:
            out[int(m.group(2))] = m.group(3).strip()
    return out


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    differ = "--expect-differ" in sys.argv
    a, b = load(args[0]), load(args[1])
    ks = sorted(set(a) & set(b))
    same = sum(1 for k in ks if a[k] == b[k])
    full = (len(a) >= 13 and len(b) >= 13 and len(ks) >= 13)   # 0〜7200 刻み = 13 行（証人 = 台本が最後まで回った）
    first = next((k for k in ks if a[k] != b[k]), None)
    if differ:
        ok = full and same < len(ks)
        print("[SCRIPT-SAME] 陰性対照 %s ｜ 行 %d / %d（両方に在る %d）・文字まで同じ %d（違う行が在るはず）%s" % (
            "✅" if ok else "🔴", len(a), len(b), len(ks), same, "" if first is None else " ｜ 最初に違う刻み %d" % first))
    else:
        ok = full and same == len(ks)
        print("[SCRIPT-SAME] %s ｜ 行 %d / %d（両方に在る %d・13 行で台本の全部）・文字まで同じ %d%s" % (
            "✅" if ok else "🔴", len(a), len(b), len(ks), same,
            "" if first is None else " ｜ 🔴 最初に違う刻み %d: %s ｜ %s" % (first, a[first][:80], b[first][:80])))
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
