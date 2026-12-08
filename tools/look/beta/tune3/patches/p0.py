# -*- coding: utf-8 -*-
# tune3 段 0: 監査 tune2_b の軽い指摘 3 つ（コード）を直す + 判-D の 4（遠い所の陰性対照の枚）
#   1. 陰性対照の四角の被せ = xgear.CCHudDenyFx 3 をやめて、xgear.CCHudAuditBad のビット 8（Cheat の印・出荷の囲いの中）へ移す
#   4. 古い注釈（赤い被せ・450 ms・枚の並び・口の値）
#   6. Q の確かめを期限で捨てた時に 1 行出す + 証人の口（xgear.CCRigPanelReject 2 = 規則が退けた刻みに、その機体を倒す）
import tp

n = "XGearCCHUDLook.cpp"
s = tp.load(n)
s = tp.rep(s, "4 = 自機の板 U86 の中から外へ出る字（監査が落とす事を見せる）\"), ECVF_Cheat);",
           "4 = 自機の板 U86 の中から外へ出る字 / 8 = 置けない Q の揺れに四角の赤い被せを重ねる（枠の八角の外に出る = tune2 の最初の描き方）（監査が落とす事を見せる）\"), ECVF_Cheat);")
s = tp.rep(s, "// 🔴 tune2（docs/78 §5z-19）: 押せなかった枠の小さな揺れ = 160 ms・左右に 2 往復して減速で止まる（位置 + 赤い被せ = 透明度だけで見せない）",
           "// 🔴 tune2（docs/78 §5z-19）: 押せなかった枠の小さな揺れ = 160 ms・左右に 2 往復して減速で止まる（位置 + 枠の材の「暗くする」の欄 = 透明度だけで見せない・四角の板は重ねない）")
old = "if (DenyU >= 0.f && XGearCCCfg::HudDenyFx() == 3) { LTile(Canvas, Xs, Ys, S, S, FLinearColor(1.f, 0.22f, 0.18f, 0.38f * FMath::Square(1.f - DenyU))); }   // 陰性対照だけ（監査 tune2_a 破-1: 四角の被せは枠の八角の外に出る = 既定では描かない）"
i = s.index(old)
ind = s[s.rfind(tp.NL, 0, i) + 1:i]
s = s.replace(old, "#if !UE_BUILD_SHIPPING   // 監査 tune2_b 軽い 1: 陰性対照は監査の口（Cheat の印）へ移し、出荷の版に入れない" + tp.NL
              + ind + "if (DenyU >= 0.f && (GXGearCCHudAuditBad & 8)) { LTile(Canvas, Xs, Ys, S, S, FLinearColor(1.f, 0.22f, 0.18f, 0.38f * FMath::Square(1.f - DenyU))); }   // 陰性対照だけ（監査 tune2_a 破-1: 四角の被せは枠の八角の外に出る）" + tp.NL
              + "#endif")
tp.save(n, s)

n = "XGearCCCfg.cpp"
s = tp.load(n)
s = tp.rep(s, "2 = 「使えない」の音が鳴る時は全部 / 3 = 陰性対照（四角の赤い被せも描く = 枠の形の外に出る・確かめ用）\"));", "2 = 「使えない」の音が鳴る時は全部\"));")
s = tp.rep(s, "TEXT(\"CC test rig (tune2): 1 = the rules reject every speed-pad placement (witness for the server-side reject cue)\")",
           "TEXT(\"CC test rig (tune2): 1 = the rules reject every speed-pad placement (witness for the server-side reject cue) / 2 = also kill that pawn in the same tick (witness for the dropped check)\")")
s = tp.rep(s, "bool RigPanelReject() { return GXGearCCRigPanelReject != 0; }", "bool RigPanelReject() { return GXGearCCRigPanelReject != 0; }\nbool RigPanelRejectKill() { return GXGearCCRigPanelReject == 2; }")
s = tp.rep(s, "bool RigPanelReject() { return false; }", "bool RigPanelReject() { return false; }\nbool RigPanelRejectKill() { return false; }")
tp.save(n, s)
n = "XGearCCCfg.h"
s = tp.load(n)
s = tp.rep(s, "置けない Q の合図（xgear.CCHudDenyFx・0 無し / 1 置けない Q だけ / 2 全部）", "置けない Q の合図（xgear.CCHudDenyFx・0 無し / 1 置けない Q だけ / 2 「使えない」の音の時は全部）")
s = tp.ins_after(s, "bool RigPanelReject();", ["bool RigPanelRejectKill();          // 試しの口（tune3 段 0）: 退けた刻みにその機体を倒す"])
tp.save(n, s)

n = "XGearCCSkills.cpp"
s = tp.load(n)
s = tp.rep(s, "\t\tUE_LOG(LogTemp, Warning, TEXT(\"[CC-SKILL] t=%.2f 加速パネル %s → 置けない（%s）\"), T, *P->GetName(), Why);\n\t\tCancel();\n\t\treturn;\n",
           "\t\tUE_LOG(LogTemp, Warning, TEXT(\"[CC-SKILL] t=%.2f 加速パネル %s → 置けない（%s）\"), T, *P->GetName(), Why);\n\t\tCancel();\n"
           "\t\tif (XGearCCCfg::RigPanelRejectKill() && !P->bDead && P->IsPlayerControlled()) { UE_LOG(LogTemp, Warning, TEXT(\"[CC-RULE] t=%.2f 試しの口: 退けた刻みに %s を倒す（xgear.CCRigPanelReject 2）\"), T, *P->GetName()); Kill(P, nullptr, TEXT(\"試しの口\")); }\n"
           "\t\treturn;\n")
tp.save(n, s)

n = "XGearCCHUD.cpp"
s = tp.load(n)
s = tp.rep(s, "再使用が明けていて押した = 手元の運動が受けたか（60 ms 後）→ サーバーが置いたか（450 ms 後）を見て、置けなければ合図",
           "再使用が明けていて押した = 手元の運動が受けたか（60 ms 後）→ サーバーが置いたか（0.45 秒 か 往復の遅れ + 0.35 秒 の大きい方）を見て、置けなければ合図")
s = tp.rep(s, "\t\tif (PanChkStage != 0 && Now > PanChkAt2 + 0.6f) { PanChkStage = 0; ++PanDropped; }\n",
           "\t\tif (PanChkStage != 0 && Now > PanChkAt2 + 0.6f)\n"
           "\t\t{\n"
           "\t\t\tPanChkStage = 0; ++PanDropped;\n"
           "\t\t\tif (PanCueLogged < 60) { ++PanCueLogged; UE_LOG(LogTemp, Warning, TEXT(\"[CC-HUD] 置けない Q の確かめを捨てた（期限 = 待つ秒 + 0.6 秒を過ぎた・鳴らさない）｜ 押してから %.2f 秒 ｜ 累計: 押した %d・合図 手元 %d・サーバー %d・置けた %d・捨てた %d\"), Now - (PanChkAt - 0.06f), PanQPress, PanDenyLocal, PanDenySrv, PanOk, PanDropped); }   // 監査 tune2_b 軽い 6\n"
           "\t\t}\n")
tp.save(n, s)

n = "XGearCCGameMode.cpp"
s = tp.load(n)
s = tp.rep(s, "// 🔴 tune2: 口 10 = 置けない Q の合図（スキルの枠の揺れ）の画素の確かめ = 待ち 3・無し・進み 0.12・進み 0.37・無し（2 枚目）",
           "// 🔴 tune2・tune3 段 0: 口 10 = 置けない Q の合図（スキルの枠の揺れ）の画素の確かめ = 待ち 3・無し・隠した・進み 0.12・進み 0.37・陰性対照 2 枚（近い = 四角の被せ / 遠い = 得点の帯の左の光）・無し（2 枚目）")
s = tp.rep(s, "{ TEXT(\"dn_n\"), TEXT(\"xgear.CCHudDenyHold=0.12;xgear.CCHudDenyFx=3\") },", "{ TEXT(\"dn_n\"), TEXT(\"xgear.CCHudDenyHold=0.12;xgear.CCHudAuditBad=8\") },")
s = tp.ins_after(s, "{ TEXT(\"dn_n\"), TEXT(\"xgear.CCHudDenyHold=0.12;xgear.CCHudAuditBad=8\") },", [
    "{ TEXT(\"dn_f\"), TEXT(\"xgear.CCHudDenyHold=0.12;xgear.CCHudAuditBad=2\") },   // 遠い所の陰性対照（監査 tune2_b 判-D の 4）= 得点の帯の左の薄い光を足す = 読む道具が遠い所で落とす事を見る",
])
tp.save(n, s)
tp.commit()
print("p0 OK")
