# -*- coding: utf-8 -*-
"""HUD4b 段 F4: 10 秒ごとの [CC-HUD4] の行に「ブラシの握りを取り直した回数」を足す（枠の使い回しが毎フレーム揺れていないかを見る）"""
import sys
sys.path.insert(0, "C:/Users/佐藤　陸/prismfall/prismfall/tools/look/beta/tune4/patches")
from tp import load, save, commit, rep  # noqa: E402

S = "XGearCCHUDLook.cpp"
s = load(S)
s = rep(s, "前のフレームのすりガラス %d（うち post buffer %d）・Slate のぼかし %d\"",
        "前のフレームのすりガラス %d（うち post buffer %d）・Slate のぼかし %d ｜ ブラシの握りの取り直し %d（xgear.CCHudBrushFix %d）\"")
s = rep(s, "HudW ? HudW->NumH4() : -1, HudW ? HudW->NumH4Post() : -1, HudW ? HudW->NumBlur() : -1);\n\t\tfor (int32& N : GH4N) { N = 0; }",
        "HudW ? HudW->NumH4() : -1, HudW ? HudW->NumH4Post() : -1, HudW ? HudW->NumBlur() : -1,\n"
        "\t\t       UXGearCCHudWidget::TakeBrushResets(), IConsoleManager::Get().FindConsoleVariable(TEXT(\"xgear.CCHudBrushFix\")) ? IConsoleManager::Get().FindConsoleVariable(TEXT(\"xgear.CCHudBrushFix\"))->GetInt() : -1);\n"
        "\t\tfor (int32& N : GH4N) { N = 0; }")
save(S, s)
commit()
print("OK f4 log")
