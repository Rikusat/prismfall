# -*- coding: utf-8 -*-
# 段 4 の計器（数えるだけ・決めに効かない）:
#   1) コアの中（中心から区域の半径の内に居る相手へ）の主射撃のダメージを役ごとに + 重散弾のコアの中の粒（10 m 未満 / その先）= Ric「ディフェンダーの、コアの中の近距離での強さを数で」
#   2) bot が予告の輪から出ようとした直後（1.5 秒の内）に落ち始めた回数（監査 6 軽い 5 = 輪から出る向きは落とし口・縁を見ていない）
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from tp import *

s = load("XGearCCRules.h")
s = ins_after(s, "double TuneSgDamage = 0.0, TuneSgWallDamage = 0.0;", [
    "double TuneWpnDmg[5] = { 0.0, 0.0, 0.0, 0.0, 0.0 }, TuneCoreDmg[5] = { 0.0, 0.0, 0.0, 0.0, 0.0 };   // 計器: 主射撃が機体に入れたダメージ（役ごと・分身の弾は除く）・うち相手がコアの区域の中",
    "int64 TuneSgCoreHits[2] = { 0, 0 }; double TuneSgCoreDamage = 0.0;                                   // 計器: 重散弾がコアの区域の中の相手に当てた粒（10 m 未満 / その先）とダメージ",
])
save("XGearCCRules.h", s)

s = load("XGearCCCombat.cpp")
s = ins_before(s, '#include "XGearCCWall.h"', ['#include "XGearCCBoard.h"   // 段 4 の計器: コアの区域の半径'])
s = ins_after(s, "if (Wp.bFalloffAll) { ++TuneSgHits[(Dist < 10.f) ? 0 : ((Dist < 20.f) ? 1 : ((Dist < 30.f) ? 2 : 3))]; TuneSgDamage += Amt; }", [
    "{",
    "\t// 🔴 docs/78 §5z-17 段 4 の計器（数えるだけ）: コアの区域の中に居る相手への主射撃",
    "\tconst UXGearCCBoard* Bz = UXGearCCBoard::Get(GetWorld());",
    "\tconst bool bInCore = Bz && T->MapXY().Size() <= Bz->ZoneRM;",
    "\tconst int32 Ro = (Pr.Owner.IsValid() && Pr.DmgK == 1.f) ? FMath::Clamp(int32(Pr.Owner->RoleIdx), 0, 4) : -1;",
    "\tif (Ro >= 0) { TuneWpnDmg[Ro] += Amt; if (bInCore) { TuneCoreDmg[Ro] += Amt; } }",
    "\tif (Wp.bFalloffAll && bInCore) { ++TuneSgCoreHits[(Dist < 10.f) ? 0 : 1]; TuneSgCoreDamage += Amt; }",
    "}",
])
save("XGearCCCombat.cpp", s)

s = load("XGearCCSkills.cpp")
s = ins_before(s, "UE_LOG(LogTemp, Warning, TEXT(\"[CC-TUNE] %s: 加速パネル 置いた %d・置けなかった %d・4 枚目で消えた %d・踏まれた %d 回\")", [
    "UE_LOG(LogTemp, Warning, TEXT(\"[CC-TUNE] %s: コアの区域の中の相手への主射撃のダメージ（役ごと・分身の弾は除く）= アサルト %.0f / ディフェンダー %.0f / サポート %.0f / オペレーター %.0f / ジャマー %.0f ｜ 全部の場所 = %.0f / %.0f / %.0f / %.0f / %.0f ｜ 重散弾がコアの中の相手に当てた粒 10 m 未満 %lld・その先 %lld・ダメージ %.0f\"),",
    "       Why, TuneCoreDmg[0], TuneCoreDmg[1], TuneCoreDmg[2], TuneCoreDmg[3], TuneCoreDmg[4], TuneWpnDmg[0], TuneWpnDmg[1], TuneWpnDmg[2], TuneWpnDmg[3], TuneWpnDmg[4], TuneSgCoreHits[0], TuneSgCoreHits[1], TuneSgCoreDamage);",
])
save("XGearCCSkills.cpp", s)

s = load("XGearCCBot.h")
s = sub_line(s, "int32 DodgeN = 0, PanelStepN = 0;", "int32 DodgeN = 0, PanelStepN = 0;", "int32 DodgeN = 0, PanelStepN = 0, DodgeSeen = 0, FallSeen = -1, DodgeFallN = 0, FallAllN = 0; float DodgeAgo = 100.f;")
save("XGearCCBot.h", s)

s = load("XGearCCBots.cpp")
s = ins_after(s, "else { Think(B.View, Nav.Get(), B.Par, B.Mem, Dt, B.Cmd); }", [
    "{",
    "\t// 🔴 段 4 の計器（数えるだけ）: 予告の輪から出ようとした直後（1.5 秒の内）に落ち始めた回数",
    "\tif (B.Mem.DodgeN != B.Mem.DodgeSeen) { B.Mem.DodgeSeen = B.Mem.DodgeN; B.Mem.DodgeAgo = 0.f; } else { B.Mem.DodgeAgo += Dt; }",
    "\tif (B.Mem.FallSeen < 0) { B.Mem.FallSeen = P->Move->FallStarts; }",
    "\tif (P->Move->FallStarts != B.Mem.FallSeen) { B.Mem.FallSeen = P->Move->FallStarts; ++B.Mem.FallAllN; if (B.Mem.DodgeAgo < 1.5f) { ++B.Mem.DodgeFallN; } }",
    "}",
])
OLD = "int64 Dg = 0, Ps = 0; int32 NDg = 0, NPs = 0;"
NEW = "int64 Dg = 0, Ps = 0; int32 NDg = 0, NPs = 0, NFallD = 0, NFallA = 0;"
s = rep(s, OLD, NEW)
s = rep(s, "NPs += (B.Mem.PanelStepN > 0) ? 1 : 0; }", "NPs += (B.Mem.PanelStepN > 0) ? 1 : 0; NFallD += B.Mem.DodgeFallN; NFallA += B.Mem.FallAllN; }")
s = rep(s, "・味方の加速パネルへ寄った回り %lld（%d 機）\"), Dg, NDg, Ps, NPs);", "・味方の加速パネルへ寄った回り %lld（%d 機）｜ 落ち始めた %d 回・うち輪から出ようとした直後 1.5 秒の内 %d 回\"), Dg, NDg, Ps, NPs, NFallA, NFallD);")
save("XGearCCBots.cpp", s)
commit()
