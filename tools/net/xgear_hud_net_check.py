#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""xgear_hud_net_check.py — 段 6 ③・docs/78 §5k-3 の配る値が、形 A（往復 100 ms）の離れたクライアントの手元に届いているか（監査 段 6 D-1・D-2）。
   回し方:
     MSYS_NO_PATHCONV=1 py -3 -X utf8 tools/net/xgear_net_run.py --map /Game/XGear/Maps/XGear_CCK_HaloB --sec 42 --lag 100 --jitter 10 \
         --client-exec "xgear.CCSkillProbe 1" --server-exec "xgear.CCMatch 1, xgear.CCRuleTest 11, xgear.CCHitTest 20" --out C:/xgear_tools/t4/hud_formA
     🔴 HUD4e（2026-12-16）: xgear.CCHitTest は 20（前の 8 = クライアントの入りが約 8 秒の時、当たりが入りの 0.4 秒後・手元の HUD の最初のフレームより前に来て「見た」扱いになった = 被弾の向き 0 行が 2 本続いた）
     🔴 LOAD1（2026-12-17）: 開発の版のクライアントは先読みが接続の途中に入って、入りがサーバーの 21〜24 秒になった（前 約 8 秒）= xgear.CCHitTest 20 は入りの前に来て台本の行が出ない（被弾の向き 0 行）。
         → xgear.CCHitTest 45・--sec 95 で回す（サーバーのログに「被弾の向きの台本: PLAYER 1 ←」の行が在る事が証人）
     陰性対照: --server-exec に xgear.CCTabAll 1（全部配る版）→ --out C:/xgear_tools/t4/hud_formA_neg = 手元の敵の行に制圧・与ダメ・回復が載る
     py -3 -X utf8 tools/net/xgear_hud_net_check.py C:/xgear_tools/t4/hud_formA --neg C:/xgear_tools/t4/hud_formA_neg"""
import io
import os
import re
import subprocess
import sys

for _s in (sys.stdout, sys.stderr):
    try:
        _s.reconfigure(encoding="utf-8", errors="replace")
    except Exception:  # noqa: BLE001
        pass

RE_TAB = re.compile(r"\[CC-TAB\] 手元（クライアント）: 全員の行 (\d+)（敵の行 (\d+)・その制圧・与ダメ・回復の合計 (\d+)）・味方だけの行 (\d+)（全部の欄の合計 (\d+)）・撃破の列 (\d+) 行・見えている敵 (\d+)")


def rd(d, f):
    p = os.path.join(d, f)
    return io.open(p, encoding="utf-8", errors="replace").read().splitlines() if os.path.exists(p) else []


def tabs(lines):
    out = []
    for l in lines:
        m = RE_TAB.search(l)
        if m:
            out.append([int(x) for x in m.groups()])
    return out


def main():
    if len(sys.argv) < 2:
        print(__doc__)
        return 2
    d = sys.argv[1]
    C = rd(d, "client.log")
    t = tabs(C)
    last = t[-1] if t else None
    hit = [l for l in C if "[CC-HUD] 被弾の向き（持ち主だけ）= 当たりの源" in l]
    st = [l for l in C if "[CC-SETTINGS] 自機が手元に来た（クライアント）" in l]
    bw = subprocess.run([sys.executable, "-X", "utf8", os.path.join(os.path.dirname(os.path.abspath(__file__)), "xgear_skillv.py"), os.path.join(d, "client.log")],
                        capture_output=True, text=True, encoding="utf-8", errors="replace").stdout
    m = re.search(r"上り B/s: 中央値 (\d+)・最大 (\d+) ｜ 下り B/s: 中央値 (\d+)・最大 (\d+)", bw)
    R = [
        (len(t) >= 2, "手元の得点表の行（10 秒ごと）が届いた", "%d 行" % len(t)),
        (bool(t) and all(x[0] == 8 and x[1] == 4 for x in t), "全員の行 8・敵の行 4（人ごと）", "%s" % sorted(set((x[0], x[1]) for x in t))),
        (bool(t) and all(x[2] == 0 for x in t), "敵の行の制圧・与ダメ・回復は手元に届かない（合計 0 = docs/78 §5k-3）", "%s" % [x[2] for x in t]),
        (last is not None and last[3] == 4 and last[4] > 0, "味方だけの行 4 は全部の欄が届く（合計 > 0）", "未測定" if last is None else "%d 行・合計 %d" % (last[3], last[4])),
        (last is not None and last[5] >= 3, "撃破の列が届いた（台本 11 の撃破 3）", "未測定" if last is None else "%d 行" % last[5]),
        (any(x[6] >= 1 for x in t), "見えている敵（味方だけの器）が届いた", "%s" % [x[6] for x in t]),
        (len(hit) >= 1, "被弾の向き（持ち主だけ）が届いた = 当たりの源", "%d 行" % len(hit)),
        (len(st) == 1, "保存した設定を手元（クライアント）で当てる口を通った（自動のラン = 当てない）", "%d 行" % len(st)),
        (m is not None and int(m.group(2)) <= 6000, "上りの線 6 KB/s の内（docs/86 §9）", "未測定" if m is None else "最大 %s B/s" % m.group(2)),
        (m is not None, "下りの数（監査 段 6 D-2）", "未測定" if m is None else "中央値 %s・最大 %s B/s" % (m.group(3), m.group(4))),
    ]
    if "--neg" in sys.argv:
        nt = tabs(rd(sys.argv[sys.argv.index("--neg") + 1], "client.log"))
        R.append((bool(nt) and nt[-1][2] > 0, "陰性対照（xgear.CCTabAll 1 = 全部配る版）: 手元の敵の行に制圧・与ダメ・回復が載る事を名指し", "合計 %s" % [x[2] for x in nt]))
    for ok, name, got in R:
        print("  %s %s ｜ %s" % ("✅" if ok else "❌", name, got))
    ng = sum(1 for r in R if not r[0])
    print("[HUD-NET-CHECK] %s %d / %d 行" % ("✅" if ng == 0 else "❌", len(R) - ng, len(R)))
    return 0 if ng == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
