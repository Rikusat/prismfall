# -*- coding: utf-8 -*-
"""HUD4 段 A の直し 1（ビルド build_h4a のコンパイルの誤り）: HUD4 の手の塊を、使う所（地図・キーの札・右の丸・名札）より前（状態の色 StatCol の後）へ移す。
   H4Text は H3Text（後ろで定義）でなく LText で同じ式（字の縦の真ん中 Cy・下限 LookMinPx）にする。"""
import sys
sys.path.insert(0, "C:/Users/佐藤　陸/prismfall/prismfall/tools/look/beta/tune4/patches")
from tp import load, save, commit, rep  # noqa: E402

C = "XGearCCHUDLook.cpp"
c = load(C)
A = "\t// ════ 🔴 HUD4（Ric 2026-12-14・docs/94 §2.15〜2.16・assets/ui/core_conquest/hud4/README.txt）の手 ════\n"
Bend = "\tconst FH4MockAlly H4MockAllies[4] = { { TEXT(\"HARROW\"), 1, 1.f }, { TEXT(\"KLIO\"), 2, 1.f }, { TEXT(\"ORRERY\"), 3, 1.f }, { TEXT(\"VEX\"), 4, 1.f } };\n"
assert c.count(A) == 1 and c.count(Bend) == 1
i0 = c.index(A)
i1 = c.index(Bend) + len(Bend)
blk = c[i0:i1]
c = c[:i0] + c[i1:]
blk = rep(blk, "\t\tif (Sh > 0.01f) { H3Text(C, X + 1.5f, Cy + 1.5f, S, FLinearColor(0.f, 0.f, 0.02f, Col.A * Sh), Px, Align); }\n\t\treturn H3Text(C, X, Cy, S, Col, Px, Align);\n",
          "\t\tconst float PxE = FMath::Max(Px, LookMinPx);   // H3Text と同じ式（字の縦の真ん中 Cy・字の下限）\n"
          "\t\tif (Sh > 0.01f) { LText(C, XGearCCCfg::HudFont(), X + 1.5f, Cy + 1.5f - PxE * 0.63f, S, FLinearColor(0.f, 0.f, 0.02f, Col.A * Sh), Px / KPx, Align); }\n"
          "\t\treturn LText(C, XGearCCCfg::HudFont(), X, Cy - PxE * 0.63f, S, Col, Px / KPx, Align);\n")
lines = c.split("\n")
hits = [k for k, l in enumerate(lines) if l.startswith("\tconst FLinearColor StatCol[4] = {")]
assert len(hits) == 1, hits
k = hits[0]
lines.insert(k + 1, blk.rstrip("\n"))
c = "\n".join(lines)
save(C, c)
commit()
print("OK fix1: 手の塊を StatCol の後へ（%d 行）" % blk.count("\n"))
