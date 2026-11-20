#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""xgear_t3move_check.py — 動く的の T3（完成フェーズ 段 5・docs/86 §5・§12）。
   「手元で当たって見えた」のに「サーバーでは当たっていない」割合 = max(0, 手元 − サーバー) ÷ 手元 ≤ 5%（往復 100 ms）。
   的 = 頭の無い bot（xgear.CCBotDummy 1 = コアの内部の輪を回る）・人 = 内部の真ん中（xgear.CCMoveTargets 1）・手元の自動射撃 = 偏差つき（xgear.CCNetAutoFire 2）。
   回し方（1 本）:
     MSYS_NO_PATHCONV=1 py -3 -X utf8 tools/net/xgear_net_run.py --map /Game/XGear/Maps/XGear_CCK_HaloB --sec 60 --lag 100 --jitter 10 \
        --client-exec "xgear.CCNetAutoFire 2, xgear.CCRole <r>" \
        --server-exec "xgear.CCMatch 1, xgear.CCPreSec 3, xgear.CCBots 1, xgear.CCBotDummy 1, xgear.CCMoveTargets 1, xgear.CCRewind <-1|0|1>, xgear.CCRole <r>, xgear.CCJoinNoFree 1" --out <dir>
   使い方:
     py -3 -X utf8 tools/net/xgear_t3move_check.py --ok "名前=dir" [--ok …] --neg "名前=dir" [--neg …]
       --ok  = 線の内のはずのラン（武器の表どおりの巻き戻し）/ --neg = 陰性対照（巻き戻しを切った = 入れる前）= 線を越える事を名指し
"""
import io
import os
import re
import sys

for _s in (sys.stdout, sys.stderr):
    try:
        _s.reconfigure(encoding="utf-8", errors="replace")
    except Exception:  # noqa: BLE001
        pass

RE = re.compile(r"見せ弾 (\d+) 発・手元で敵に当たって見えた (\d+)・サーバーから届いた当たり (\d+)")
RE_REW = re.compile(r"測った遅れ（エンジンの ping）(\d+) ms → 巻き戻し (\d+) ms")


def read(d):
    last = None
    p = os.path.join(d, "client.log")
    if os.path.exists(p):
        for l in io.open(p, encoding="utf-8", errors="replace"):
            m = RE.search(l)
            if m:
                last = [int(x) for x in m.groups()]
    rew = None
    p = os.path.join(d, "server.log")
    if os.path.exists(p):
        for l in io.open(p, encoding="utf-8", errors="replace"):
            m = RE_REW.search(l)
            if m:
                rew = (int(m.group(1)), int(m.group(2)))
    return last, rew


def main():
    rows = []
    a = sys.argv[1:]
    for i, x in enumerate(a):
        if x in ("--ok", "--neg") and i + 1 < len(a) and "=" in a[i + 1]:
            name, d = a[i + 1].split("=", 1)
            rows.append((x == "--neg", name, d))
    if not rows:
        print(__doc__)
        return 2
    ng = 0
    for neg, name, d in rows:
        v, rew = read(d)
        if v is None or v[1] < 100:   # 監査 段 5 a B-2: 標本 100 以上（20 では 1 発が 3〜4% = 2 発で線を越える）
            print("  ❌ %s ｜ 未測定（手元の当たりが 100 未満 = 標本が足りない）%s" % (name, "" if v is None else " %s" % v))
            ng += 1
            continue
        bad = max(0, v[1] - v[2]) / float(v[1])
        ok = (bad > 0.05) if neg else (bad <= 0.05)
        ng += 0 if ok else 1
        print("  %s %s ｜ 見せ弾 %d・手元 %d・サーバー %d = 食い違い %.1f%%（%s）%s" % (
            "✅" if ok else "❌", name, v[0], v[1], v[2], bad * 100.0, "陰性対照 = 線 5% を越える事を名指し" if neg else "線 ≤ 5%",
            "" if rew is None else " ｜ 測った遅れ %d ms → 巻き戻し %d ms" % rew))
    print("[T3MOVE-CHECK] %s %d / %d 行" % ("✅" if ng == 0 else "❌", len(rows) - ng, len(rows)))
    return 0 if ng == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
