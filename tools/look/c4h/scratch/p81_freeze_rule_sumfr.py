# -*- coding: utf-8 -*-
"""C-4H 段 7（Ric 2026-11-18 の答え =「框ごとの和で測る」）: 見えの決まり ③ の主色の行を
  「主色（8 框の中央値）≥ 0.50 かつ 框ごとの（主色 + 暖色）の中央値 ≥ 0.90」へ。前 = 主色の中央値 + 暖色の中央値（別々の中央値の和）。
  理由（台帳 C-337）: 別々の中央値の和は、自機の後ろからの框で主色と暖色が入れ替わると框ごとの和が同じでも下がる（自機が ×0.84 で小さくなって 0.909 → 0.896）。
  框ごとの和 = 今 0.937・前の基準 0.941（同じ枚で数えた）。"""
import io, os
REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..", ".."))
p = os.path.join(REPO, "tools", "xgear_cc_freeze.py")
raw = open(p, "rb").read()
crlf = b"\r\n" in raw
s = raw.decode("utf-8").replace("\r\n", "\n")


def rep(old, new):
    global s
    c = s.count(old)
    if c != 1:
        raise SystemExit("PATCH FAIL expected 1 found %d :: %r" % (c, old[:90]))
    s = s.replace(old, new)


rep("       主色          青〜藍〜紫 ≥ 0.50 かつ 青〜藍〜紫 + 暖色 ≥ 0.90（docs/80 §13.11 = 夕暮れの暖色は主色の外に数えない）",
    "       主色          青〜藍〜紫 ≥ 0.50 かつ 框ごとの（青〜藍〜紫 + 暖色）の中央値 ≥ 0.90（docs/80 §13.11 = 夕暮れの暖色は主色の外に数えない）\n"
    "                     🔴 Ric 2026-11-18（C-4H 段 7・台帳 C-337）: 和は框ごとに取ってから中央値（前 = 主色の中央値 + 暖色の中央値 = 自機の大きさで揺れた）")
rep("    out[\"warm\"] = float(np.median([h[1] for h in hs])) if hs else None\n",
    "    out[\"warm\"] = float(np.median([h[1] for h in hs])) if hs else None\n"
    "    out[\"sum_fr\"] = float(np.median([h[0] + h[1] for h in hs])) if hs else None   # 🔴 C-4H 段 7（Ric 2026-11-18）: 框ごとの（主色 + 暖色）の中央値\n")
rep("    m, w = r.get(\"main3\"), r.get(\"warm\")\n"
    "    ok = None if m is None else (m >= MAIN3_MIN and m + w >= MAIN_WARM_MIN)\n"
    "    res.append((\"主色 ≥ %.2f かつ 主色 + 暖色 ≥ %.2f\" % (MAIN3_MIN, MAIN_WARM_MIN), \"未測定\" if m is None else \"%.3f / %.3f\" % (m, m + w), ok))\n",
    "    m, w, sf = r.get(\"main3\"), r.get(\"warm\"), r.get(\"sum_fr\")\n"
    "    ok = None if (m is None or sf is None) else (m >= MAIN3_MIN and sf >= MAIN_WARM_MIN)\n"
    "    res.append((\"主色 ≥ %.2f かつ 框ごとの（主色 + 暖色）の中央値 ≥ %.2f\" % (MAIN3_MIN, MAIN_WARM_MIN),\n"
    "                \"未測定\" if (m is None or sf is None) else \"%.3f / %.3f（参考: 前の数え方 = 中央値の和 %.3f）\" % (m, sf, m + w), ok))\n")
if crlf:
    s = s.replace("\n", "\r\n")
open(p, "wb").write(s.encode("utf-8"))
print("ok p81")
