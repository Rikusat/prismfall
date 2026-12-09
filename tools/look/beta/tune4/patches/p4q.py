# -*- coding: utf-8 -*-
# 監査 i（tools/look/cc_final/net_audit_tune4_i.md）の直し。1 回だけ当てる台本
#   D-i1: F（ミラージュ）の透明が切れた刻みに右クリックの透明が続くと、旗が 0 にならず「F」と見分けたまま F の大きさ（敵に 15 m・−12 dB）で鳴った
#         → 透明の入りから F の秒（表の Alt::MirageSec）+ 0.3 秒を過ぎても透明なら右クリックへ倒す（敵に聞こえる上限を小さい側へ）
#         再現（直す前・t4_3b・C:/xgear_tools/tune4/role_Di1pre）= F の切れ目（試合 10.65 秒）で右クリックの透明に入ったのに、F の音が離すまで鳴り続けた
#   L-i1: 世界が替わると世界の時計は 0 から = 前の世界の時刻（上昇の守り・バリアの記録・ミラージュの湧き・30 秒の行）が残り、世界 2 の上昇とバリアの音が鳴らなかった
#         → ResetRole で消す + 消す前の値を証人の行に出す / 上昇の音を見送った時の行
#         再現（直す前・t4_3b・role_Li1pre）= 世界 2 で上昇の音 0（飛行は起きた）・バリアの盾の当たり 8 回 → 音 0（数の上限で 8 回 見送り）・30 秒の行が 30・60 秒で抜けた
import os
import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from tp import load, save, commit, rep, ins_after, ins_before, sub_line

n = "XGearCCSoundRole.cpp"
s = load(n)
s = ins_after(s, '#include "XGearCCCfg.h"', ['#include "XGearCCTuning.h"   // 監査 i D-i1: F の透明の秒（Alt::MirageSec）= 表の値（定数だけ・UE の型は足さない）'])
s = rep(s, "int32 GFoeCloakPlayed = 0, GFoeCloakBlocked = 0, GFoeLoopBlocked = 0;",
        "int32 GFoeCloakPlayed = 0, GFoeCloakBlocked = 0, GFoeLoopBlocked = 0, GCloakKindDrop = 0;")
s = ins_before(s, "Pr.bCloak = bCloak;", [
    "// 🔴 監査 i D-i1: F の透明は表の秒（Alt::MirageSec）で切れる。切れた刻みに右クリックを押したままなら右クリックの透明が続き、旗は 0 にならない（変わり目が無い）",
    "//    → 透明の入りから F の秒 + 0.3 秒を過ぎても透明なら右クリックへ倒す（敵に聞こえる上限を小さい側へ。サーバーの口で F を長くしても先に倒れる）。",
    "//    基準 = 旗の入り（切れと同じ道で届く = 早く倒れて、F の終わりに右クリックの音を一瞬出す事をしない）",
    "if (bCloak && !bMe && Pr.CloakKind == 1 && Now - Pr.CloakT >= double(XGearCC::Alt::MirageSec) + 0.3)",
    "{",
    "\tPr.CloakKind = 0; ++GCloakKindDrop;",
    "\tUE_LOG(LogTemp, Warning, TEXT(\"[CC-ROLE-EV] t=%.3f 透明の見分け %s: F → 右クリック（透明の入りから %.2f 秒 = F の %.1f 秒 + 0.3 を過ぎても透明が続いた）\"), Now, *P->GetName(), Now - Pr.CloakT, XGearCC::Alt::MirageSec);",
    "}",
])
s = sub_line(s, "敵のループを門で見送った %d ｜ 重さ", "敵のループを門で見送った %d ｜ 重さ", "敵のループを門で見送った %d・F → 右クリックへ倒した %d ｜ 重さ")
s = sub_line(s, "GFoeLoopBlocked, GPerfN > 0", "GFoeLoopBlocked, GPerfN > 0", "GFoeLoopBlocked, GCloakKindDrop, GPerfN > 0")
s = ins_after(s, "bGMfInit = false; GWarnNext = -1.0; bGUqInit = false;", [
    "// 🔴 監査 i L-i1: 世界の時計は世界ごとに 0 から = 前の世界の時刻を持ち越さない（上昇の守り・バリアの間と数・ミラージュの湧き・30 秒の行）。消す前の値 = 証人の行（何も持ち越していない時は出さない）",
    "if (GLastLiftT > -98.0 || GBlockRecent.Num() > 0 || GMirT[0] > -98.0 || GMirT[1] > -98.0 || GLogT > -98.0)",
    "{",
    "\tUE_LOG(LogTemp, Warning, TEXT(\"[CC-ROLE] 世界の始めに前の世界の時刻を消した: 上昇 %.1f・バリアの記録 %d（機体 %d）・ミラージュ %.1f / %.1f・30 秒の行 %.1f\"), GLastLiftT, GBlockRecent.Num(), GBlockLast.Num(), GMirT[0], GMirT[1], GLogT);",
    "}",
    "GLastLiftT = -99.0; GBlockLast.Reset(); GBlockRecent.Reset();",
    "GMirT[0] = -99.0; GMirT[1] = -99.0; GMirP[0] = FVector::ZeroVector; GMirP[1] = FVector::ZeroVector;",
    "bGAlPrev = false; bGGracePrev = false; GMeRole.Reset(); GLogT = -99.0;",
])
s = sub_line(s, "{ ++GLiftSkip; return true; }", "{ ++GLiftSkip; return true; }",
             "{ ++GLiftSkip; UE_LOG(LogTemp, Warning, TEXT(\"[CC-ROLE-EV] t=%.3f 上昇の音を鳴らし直さなかった（前の上昇から %.2f 秒）\"), Nw, Nw - GLastLiftT); return true; }")
save(n, s)
commit()
