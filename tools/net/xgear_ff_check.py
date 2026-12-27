#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""xgear_ff_check.py — 誤射なしの行（Ric の追記 17 項の 6 = docs/89 §13.2「味方への誤射なし・自分の爆風で自分も傷つかない」）を読む。
   規則が試合の全部で出す [CC-FF] の行（10 秒ごと + 試合の終わり）= 台本 20 も、無人の試合（段 5 の後）も同じ行を読む。
   🔴 ダメージの口で数えるだけでは構造上 0（弾は味方を通り抜け・爆風は味方を飛ばす）= 「誤射が起きうる場面」の証人が 0 なら「未測定」で落とす（空振りの合格にしない）。

   回し方（台本 20・単独）:
     SHOTS="2" bash tools/look/cc_final/run_meas.sh s20 24 "xgear.CCMatch 1, xgear.CCRi 0, xgear.CCTune 0, xgear.CC5t 0, xgear.CCRuleTest 20, xgear.CCPreSec 4"
     py -3 -X utf8 tools/net/xgear_ff_check.py C:/xgear_tools/meas/s20.log
   無人の試合（段 5 の後）: py -3 -X utf8 tools/net/xgear_ff_check.py <server.log> --match（台本の HP の行を見ない）
   陰性対照（エンジンの中）: 同じ台本に xgear.CCFFTest 1（誤射の守りを外す）を足したランは、ダメージ・効果・HP の行が ❌（--expect-off）。
   🔴 xgear.CCRi 0, xgear.CCTune 0, xgear.CC5t 0 = この道具の線が書かれた時の技の形（今の既定 = xgear.CCRi 63・xgear.CCTune 255・xgear.CC5t 175 で回すと数が違う）。2026-12-28 に最後のビルド s5c_a2 で空回し = 10 / 10 行（RI1 段 5c C-5）
"""
import io
import re
import sys

for _s in (sys.stdout, sys.stderr):
    try:
        _s.reconfigure(encoding="utf-8", errors="replace")
    except Exception:  # noqa: BLE001
        pass

RE_FF = re.compile(r"\[CC-FF\] t=([-0-9.]+)（(.*?)）味方と自分に入ったダメージ ([0-9.]+)・味方と自分に掛かった効果 (\d+) ｜ 誤射が起きうる場面: 弾の道に味方 (\d+)・爆風の内に味方 (\d+)・爆風の内に撃った本人 (\d+)・"
                   r"範囲のスキルの内に味方 (\d+) ｜ 敵に入ったダメージ ([0-9.]+) ｜ 誤射の試し xgear.CCFFTest = (\d+)")
RE_HP = re.compile(r"台本 20: HP の前と後 = S ([0-9.]+) → ([0-9.]+)・A1 ([0-9.]+) → ([0-9.]+)・A2 ([0-9.]+) → ([0-9.]+)・J ([0-9.]+) → ([0-9.]+) ｜ S が撃った (\d+) 発")


def main():
    if len(sys.argv) < 2:
        print(__doc__)
        return 2
    ffs, hp = [], None
    for ln in io.open(sys.argv[1], encoding="utf-8", errors="replace"):
        m = RE_FF.search(ln)
        if m:
            g = m.groups()
            ffs.append(dict(t=float(g[0]), why=g[1], dmg=float(g[2]), eff=int(g[3]), path=int(g[4]), spa=int(g[5]), sps=int(g[6]), ska=int(g[7]), foe=float(g[8]), test=int(g[9])))
            continue
        m = RE_HP.search(ln)
        if m:
            hp = [float(x) for x in m.groups()[:8]] + [int(m.group(9))]
    match = "--match" in sys.argv
    pick = [f for f in ffs if f["why"] == "台本 20"] or ([f for f in ffs if f["why"] == "試合の終わり"] if match else []) or ffs[-1:]
    f = pick[-1] if pick else None
    print("[FF-CHECK] %s ｜ [CC-FF] の行 %d・読んだ行 = %s" % (sys.argv[1], len(ffs), ("t=%.1f（%s）" % (f["t"], f["why"])) if f else "—"))
    if not f:
        print("[FF-CHECK] ❌ [CC-FF] の行が無い（未測定）")
        return 1
    R = [
        (f["test"] == 0, "誤射の試し（陰性対照の口）が切れているラン", "xgear.CCFFTest = %d" % f["test"]),
        (f["dmg"] == 0.0, "味方と自分に入ったダメージ = 0", "%.1f" % f["dmg"]),
        (f["eff"] == 0, "味方と自分に掛かった敵対の効果（押し・封印）= 0", "%d" % f["eff"]),
        (f["path"] >= 1, "場面の証人: 弾の道に味方が居た発 ≥ 1（0 = 未測定）", "%d" % f["path"]),
        (f["spa"] >= 1, "場面の証人: 爆風の内に味方 ≥ 1（0 = 未測定）", "%d" % f["spa"]),
        (f["sps"] >= 1, "場面の証人: 爆風の内に撃った本人 ≥ 1（0 = 未測定）", "%d" % f["sps"]),
        (f["ska"] >= 1, "場面の証人: 範囲のスキル（ゲートインパクト・パルス）の内に味方 ≥ 1（0 = 未測定）", "%d" % f["ska"]),
        (f["foe"] > 0.0, "陽性対照: 敵に入ったダメージ > 0", "%.1f" % f["foe"]),
    ]
    if not match:
        R.append((hp is not None and hp[8] >= 3, "台本 20: S が撃った発 ≥ 3", "%s" % (hp[8] if hp else "未測定")))
        R.append((hp is not None and all(abs(hp[2 * i] - hp[2 * i + 1]) < 0.5 for i in range(4)), "台本 20: 味方 S・A1・A2・J の HP = 試しの前と同じ",
                  ("S %.0f→%.0f・A1 %.0f→%.0f・A2 %.0f→%.0f・J %.0f→%.0f" % tuple(hp[:8])) if hp else "未測定"))
    if "--expect-off" in sys.argv:
        names = [r[1] for r in R if not r[0]]
        need = ["味方と自分に入ったダメージ", "味方と自分に掛かった敵対の効果"] + ([] if match else ["台本 20: 味方 S・A1・A2・J の HP"])
        miss = [n for n in need if not any(x.startswith(n) for x in names)]
        print("[FF-CHECK] 陰性対照（誤射の守りを外したラン）%s ダメージ %.1f・効果 %d ｜ 名指しするはずの %d 行のうち外したもの %d%s" % (
            "✅" if not miss else "🔴", f["dmg"], f["eff"], len(need), len(miss), ("（" + " / ".join(miss) + "）") if miss else ""))
        return 0 if not miss else 1
    for ok, name, got in R:
        print("  %s %s ｜ 実測 %s" % ("✅" if ok else "❌", name, got))
    ng = sum(1 for r in R if not r[0])
    print("[FF-CHECK] %s %d / %d 行" % ("✅" if ng == 0 else "❌", len(R) - ng, len(R)))
    return 0 if ng == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
