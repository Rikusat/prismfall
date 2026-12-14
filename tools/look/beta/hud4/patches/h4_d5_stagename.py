# -*- coding: utf-8 -*-
"""HUD4 段 D の直し 3（導線のリグのラン shot_Dr2 で見つけた）:
   1. 会議のリグが終わりで口 xgear.CCMeetRig を 0 に戻した → 導線の台本が会議の中で動き出し、札 4 を押して Space（準備完了を取り消した）= 出撃のロールがオペレーターになった
      → 終わりで口を戻さない（会議のリグの間は導線の台本は会議の中で何もしない。次の会議の始めにリグは頭からやり直す）
   2. 段の名前（導線の記録）= 会議の口が 1 の間は「作戦会議」（前は「ロール選択」）。導線の判定（tools/net/xgear_flow_check.py）は両方の名前を受ける（理由を書いた）"""
import sys
sys.path.insert(0, "C:/Users/佐藤　陸/prismfall/prismfall/tools/look/beta/tune4/patches")
from tp import load, save, commit, rep  # noqa: E402

G = "XGearCCGameMode.cpp"
m = load(G)
m = rep(m, "\t\telse if (S.Kind == 9) { GXGearCCMeetRig = 0; }\n",
        "\t\telse if (S.Kind == 9) { /* 🔴 口は戻さない = 導線の台本が会議の中で動き出さない（shot_Dr2 = 札 4 と Space で準備完了を取り消した）*/ }\n")
save(G, m)
F = "XGearCCFlow.cpp"
f = load(F)
f = rep(f, "#include \"XGearCCFlow.h\"\n#include \"HAL/IConsoleManager.h\"\n", "#include \"XGearCCFlow.h\"\n#include \"XGearCCCfg.h\"   // 🔴 HUD4 段 D: 作戦会議の口\n#include \"HAL/IConsoleManager.h\"\n")
f = rep(f, "\tcase EStage::RoleSelect: return TEXT(\"ロール選択\");",
        "\tcase EStage::RoleSelect: return XGearCCCfg::Meet() != 0 ? TEXT(\"作戦会議\") : TEXT(\"ロール選択\");   // 🔴 HUD4 段 D: 会議の口が 1 = 作戦会議（ロール選択を含む）")
save(F, f)
commit()
print("OK d5 stage name")
