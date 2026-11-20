#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""xgear_decoy_check.py — 台本 15（形 A・xgear.CCRuleTest 15）で、影分身が敵のクライアントから見分けられない事を確かめる（docs/86 §6 の表の 1 行目・T6 の一部）。
   クライアント（手元 = 敵のチーム）の行 [CC-SKILLV]（xgear.CCSkillProbe 1）の「機体 n・敵のジャマーに見える機体 m（欄の種類 k）・敵チーム c」を数える。
   欄の種類 = 敵のジャマーに見える機体の欄（HP・HP の上限・機体の鍵・状態の旗）の組の数。分身が出ている間（見える機体 ≥ 2）も 1 = 手元の欄からは見分けられない。

   回し方:
     MSYS_NO_PATHCONV=1 py -3 -X utf8 tools/net/xgear_net_run.py --map /Game/XGear/Maps/XGear_CCK_HaloB --sec 36 --lag 100 --jitter 10 \
         --client-exec "xgear.CCSkillProbe 1" --server-exec "xgear.CCMatch 1, xgear.CCRuleTest 15, xgear.CCPreSec 6" --out C:/xgear_tools/t4/decoy_pos
     py -3 -X utf8 tools/net/xgear_decoy_check.py C:/xgear_tools/t4/decoy_pos
   陰性対照（エンジンの中）: --server-exec に xgear.CCDecoyTell 1（分身の HP の上限を 1 にする = 敵に届く欄を変える）を足したランは、
     欄の種類 ≥ 2 の行が出る（--expect-off で確かめる）。"""
import io
import os
import re
import sys

for _s in (sys.stdout, sys.stderr):
    try:
        _s.reconfigure(encoding="utf-8", errors="replace")
    except Exception:  # noqa: BLE001
        pass

RE_ROW = re.compile(r"\[CC-SKILLV\] t=([-0-9.]+) .*敵チーム (\d+) ｜.*機体 (\d+)・敵のジャマーに見える機体 (\d+)（欄の種類 (\d+)）")


def main():
    if len(sys.argv) < 2:
        print(__doc__)
        return 2
    d = sys.argv[1]
    made = sum(1 for ln in io.open(os.path.join(d, "server.log"), encoding="utf-8", errors="replace") if re.search(r"\[CC-SKILL\] t=[-0-9.]+ 影分身 XGear", ln))
    rows = []
    for ln in io.open(os.path.join(d, "client.log"), encoding="utf-8", errors="replace"):
        m = RE_ROW.search(ln)
        if m:
            rows.append(dict(t=float(m.group(1)), foe=int(m.group(2)), npawn=int(m.group(3)), jam=int(m.group(4)), kinds=int(m.group(5))))
    with_dec = [r for r in rows if r["jam"] >= 2]
    multi = [r for r in rows if r["kinds"] >= 2]
    foe_max = max((r["foe"] for r in rows), default=-1)
    print("[DECOY-CHECK] %s ｜ サーバー: 影分身を出した %d 回 ｜ 手元の行 %d" % (d, made, len(rows)))
    R = [
        (made >= 3, "影分身を出した回数（サーバー）≥ 3", "%d" % made),
        (len(rows) >= 100, "手元の行 ≥ 100", "%d" % len(rows)),
        (foe_max == 0, "敵の器（味方だけに配る器）は手元に届かない（最大の数 0）", "%d" % foe_max),
        (len(with_dec) >= 20, "分身が出ている行（敵のジャマーに見える機体 ≥ 2）≥ 20 = 分身が手元に届いている証人", "%d" % len(with_dec)),
        (bool(with_dec) and not multi, "欄の種類が 2 以上の行（見分けられる）= 0", "%d" % len(multi)),
    ]
    if "--expect-off" in sys.argv:
        ok = len(multi) > 0
        print("[DECOY-CHECK] 陰性対照（分身の欄を変えたラン）%s 欄の種類 ≥ 2 の行 %d（分身が出ている行 %d）" % ("✅ 名指しした" if ok else "🔴 見逃した", len(multi), len(with_dec)))
        return 0 if ok else 1
    for ok, name, got in R:
        print("  %s %s ｜ 実測 %s" % ("✅" if ok else "❌", name, got))
    ng = sum(1 for r in R if not r[0])
    print("[DECOY-CHECK] %s %d / %d 行" % ("✅" if ng == 0 else "❌", len(R) - ng, len(R)))
    return 0 if ng == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
