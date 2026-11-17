# -*- coding: utf-8 -*-
"""C-4H 段 4: tools/xgear_cache.explain を CC の content の列で呼ぶ（読むだけ・受領書も成果物も書かない）。
   今の木で `ready --field cc`（--skip-content 無し）を回したとき、どの工程が走るか / 省くか（理由つき）。
   🔴 ready は content の前に cc_kit_intake --if-needed（9 体の conform）と cc_layout --emit --if-needed（建材）を回す = その後の入力で決まる。
      ここは「今の入力のまま」の判定 = 回す前の状態の記録。"""
import os, sys
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
REPO = r"C:\Users\佐藤　陸\prismfall\prismfall"
sys.path.insert(0, os.path.join(REPO, "tools"))
import xgear_cache as XC  # noqa: E402
for s in ("02_import_ai_assets.py", "17_build_cc_basin.py", "20_import_cc_kit.py", "18_build_cc_kit.py", "19_build_look_la.py"):
    ok, why = XC.explain(s)
    d, n = XC.input_digest(s)
    print("%-24s %s ｜ 入力 %d 件・digest %s… ｜ %s ｜ 依存 %s" % (s, "省く" if ok else "走る", n, d[:12], why, XC.DEPENDS_ON.get(s, [])))
print("宣言: 02 の入力 = %s ｜ 20 の入力 = %s ｜ 17 = %s ｜ 18 = %s" % (XC.INPUTS["02_import_ai_assets.py"], XC.INPUTS["20_import_cc_kit.py"], XC.INPUTS["17_build_cc_basin.py"], XC.INPUTS["18_build_cc_kit.py"]))
