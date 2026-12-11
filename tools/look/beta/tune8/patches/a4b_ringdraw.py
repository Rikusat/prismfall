# -*- coding: utf-8 -*-
# tune8: 「輪を最後に描いた時刻」の更新を、印の口（xgear.CCHud3Killer）の枝の外へ出す。
#   枝の中に置くと、復帰待ちの途中で口を 0 → 2 に戻した時に「0.5 秒 描いていなかった」と読んで控えを消した（撮る台本で口を切り替えた時だけ起きる・ラン hud_t8_rk_blue の 05・06 の枚で印が消えた）
import os
import sys

sys.path.insert(0, os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "tune4", "patches")))
import tp  # noqa: E402

T = tp.TAB
NL = tp.NL
s = tp.load("XGearCCHUDLook.cpp")
blk = (T * 2 + "// 🔴 tune8（監査 tune7 軽い 7）: 輪を 0.5 秒より長く描いていなかった = 別の倒れ（生きている間ずっと HUD3 が描かれず、控えを消す枝を通らなかった時）= 控えを消す" + NL
       + T * 2 + "const float RtK = GetWorld()->GetTimeSeconds();" + NL
       + T * 2 + "if (RtK - LookRingDrawT > 0.5f) { LookDeadT = -1.f; }" + NL
       + T * 2 + "LookRingDrawT = RtK;" + NL)
assert s.count(blk) == 1, s.count(blk)
s = s.replace(blk, "")
a = T + "if (XGearCCCfg::Hud3Killer() != 0)" + NL + T + "{" + NL + T * 2 + "// 🔴 tune7（Ric 2026-12-11 17:30"
assert s.count(a) == 1, s.count(a)
new = (T + "{" + NL
       + T * 2 + "// 🔴 tune8（監査 tune7 軽い 7）: 輪を 0.5 秒より長く描いていなかった = 別の倒れ（生きている間ずっと HUD3 が描かれず、控えを消す枝を通らなかった時）= 控えを消す。口の枝の外 = 口を途中で切り替えても消えない" + NL
       + T * 2 + "const float RtK = GetWorld()->GetTimeSeconds();" + NL
       + T * 2 + "if (RtK - LookRingDrawT > 0.5f) { LookDeadT = -1.f; }" + NL
       + T * 2 + "LookRingDrawT = RtK;" + NL
       + T + "}" + NL)
s = s.replace(a, new + a)
tp.save("XGearCCHUDLook.cpp", s)
tp.commit()
print("a4b ok")
