# -*- coding: utf-8 -*-
# tune8: 網の監査（tools/look/cc_final/net_audit_tune8.md =「このまま通してよい」）の軽い指摘のうち、安く直せる物。
#   軽い 1 = スタンドアロンでない世界で試作の口を入れた時に 1 回だけ行を出す + 古い文を直す
#   軽い 5 = 倒した敵の印の控え: 「輪を 0.5 秒 描かなかったら消す」は、同じ倒れの中で輪が隠れた時（Esc の画面など）にも消えた → 復帰の時刻（配られている値）が変わったら別の倒れ、に替える
#   軽い 6 = 船体の上へ置き直した味方の名札も、復帰待ちの輪の中では描かない
#   軽い 8 = 古い札（H を押した・Hud3Killer のコメント・[CC-HUD3] の「v5 の役」）
import os
import sys

sys.path.insert(0, os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "tune4", "patches")))
import tp  # noqa: E402

T = tp.TAB
NL = tp.NL

s = tp.load("XGearCCPawn.cpp")
a = T * 2 + "if (const UWorld* Ws = P->GetWorld()) { if (Ws->GetNetMode() != NM_Standalone) { return false; } }"
assert s.count(a) == 1, s.count(a)
b = (T * 2 + "if (const UWorld* Ws = P->GetWorld())" + NL
     + T * 2 + "{" + NL
     + T * 3 + "if (Ws->GetNetMode() != NM_Standalone)" + NL
     + T * 3 + "{" + NL
     + T * 4 + "static bool bWarnedNet = false;" + NL
     + T * 4 + "if (!bWarnedNet) { bWarnedNet = true; UE_LOG(LogTemp, Error, TEXT(\"[CC-PROTO] 🔴 スタンドアロンの世界でない（網の形 %d = 親・サーバー・クライアント）= 操作の試作は効かない（今の操作のまま）。試作はスタンドアロンの世界で 1 人の時だけ\"), int32(Ws->GetNetMode())); }" + NL
     + T * 4 + "return false;" + NL
     + T * 3 + "}" + NL
     + T * 2 + "}")
s = s.replace(a, b)
n1 = s.count("試作はスタンドアロンか親の自機だけ")
assert n1 == 1, n1
s = s.replace("試作はスタンドアロンか親の自機だけ", "試作はスタンドアロンの世界で 1 人の時だけ")
tp.save("XGearCCPawn.cpp", s)

s = tp.load("XGearCCHUDLook.cpp")
a = (T * 2 + "const float RtK = GetWorld()->GetTimeSeconds();" + NL
     + T * 2 + "if (RtK - LookRingDrawT > 0.5f) { LookDeadT = -1.f; }" + NL
     + T * 2 + "LookRingDrawT = RtK;" + NL)
assert s.count(a) == 1, s.count(a)
b = (T * 2 + "// 🔴 tune8（監査 tune8 軽い 5）: 別の倒れの見分け = 復帰の時刻（全員に配られている値）が変わった時。前の形（輪を 0.5 秒 描かなかったら消す）は、同じ倒れの中で輪が隠れた時（Esc の画面など）にも控えを消し、残りの復帰待ちの間 印が出なかった" + NL
     + T * 2 + "const float RaK = Me->NetSkill.RespawnAt;" + NL
     + T * 2 + "if (FMath::Abs(RaK - LookRingDrawT) > 0.25f) { LookDeadT = -1.f; LookRingDrawT = RaK; }" + NL)
s = s.replace(a, b)
s = tp.rep(s, "・版 %d・v5 の役 %d）", "・版 %d・その版の役 %d）")
tp.save("XGearCCHUDLook.cpp", s)

s = tp.load("XGearCCHUD.h")
s = tp.rep(s, "// LookRingDrawT = 復帰の輪を最後に描いた世界の秒（tune8・監査 tune7 軽い 7）", "// LookRingDrawT = 控えを取った倒れの復帰の時刻（これが変わったら別の倒れ = 控えを消す・tune8・監査 tune7 軽い 7 → tune8 軽い 5）")
tp.save("XGearCCHUD.h", s)

s = tp.load("XGearCCHUD.cpp")
a = T * 6 + "const float NPxA = (LookNamePx() > 0.f) ? LookNamePx() : H * 0.0205f;"
assert s.count(a) == 1, s.count(a)
b = (T * 6 + "if (Me->bDead && XGearCCCfg::Hud3Live() && XGearCCCfg::Hud3RingClear() != 0)" + NL
     + T * 6 + "{" + NL
     + T * 7 + "// 🔴 tune8（監査 tune8 軽い 6）: 船体の上へ置き直した味方の名札も、復帰待ちの輪の中では描かない（敵の印と同じ判定）" + NL
     + T * 7 + "const float UrA = H / 900.f, DxA = Xc - W * 0.5f, DyA = Yt - 447.f * UrA, RrA = 128.f * UrA + H * 0.060f;" + NL
     + T * 7 + "if (DxA * DxA + DyA * DyA < RrA * RrA) { continue; }" + NL
     + T * 6 + "}" + NL
     + a)
s = s.replace(a, b)
tp.save("XGearCCHUD.cpp", s)

s = tp.load("XGearCCGameMode.cpp")
s = tp.rep(s, 'Done(TEXT("H を押した"))', 'Done(TEXT("落とし口の練習のキー（G・仮）を押した"))')
tp.save("XGearCCGameMode.cpp", s)

s = tp.load("XGearCCCfg.h")
i = s.find("int32 Hud3Killer();")
assert i > 0
j = s.find(NL, i)
s = s[:i] + "int32 Hud3Killer();                 // xgear.CCHud3Killer（2 = 既定 = 倒した敵のデフォルメの機体 + 倒した敵のチームの色の枠 / 1 = tune7 = 倒した敵のひし形の印 / 0 = その前 = 自分の印）" + s[j:]
tp.save("XGearCCCfg.h", s)
tp.commit()
print("c1 ok")
