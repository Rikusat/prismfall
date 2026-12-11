# -*- coding: utf-8 -*-
# tune8 段 A-1・A-2（Ric 2026-12-12 00:34）:
#   A-1 デフォルメの機体 v6（既定）= xgear.CCHudChibiVer 6（5 = v5・1 = v1）
#   A-2 復帰の輪の印 = 自分を倒した敵のデフォルメの機体（v6）を、倒した敵のチームの色の枠で、輪の上の中央に（xgear.CCHud3Killer 2 = 既定・1 = tune7 = v5 のひし形の印 + 自チームの色の枠・0 = その前）
#   + 監査 tune7 の軽い 7: 倒した敵の印の控えが、HUD3 が描かれない間に生き返ってもう一度倒れた時に前の相手のまま残る道を塞ぐ（輪を描かなかった間が 0.5 秒 在れば控えを消す）
import os
import sys

sys.path.insert(0, os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "tune4", "patches")))
import tp  # noqa: E402

T = tp.TAB
NL = tp.NL

# ---- Cfg ----
s = tp.load("XGearCCCfg.cpp")
s = tp.rep(s, "static int32 GXGearCCHudChibiVer = 5;", "static int32 GXGearCCHudChibiVer = 6;   // 🔴 tune8（Ric 2026-12-12 00:34）: v6 = アサルトとジャマーの画の入れ替わりを直した物")
s = tp.rep(s, "デフォルメの機体の画の版。5 = 既定 = v5（2 層 = 機体が枠をくぐる・T_CC_HC5B_ / HC5F_）/ 1 = v1",
           "デフォルメの機体の画の版。6 = 既定 = v6（2 層・アサルトとジャマーの画を正しい役へ・T_CC_HC6B_ / HC6F_）/ 5 = v5（2 層・アサルトとジャマーが入れ替わっている・T_CC_HC5B_ / HC5F_）/ 1 = v1")
s = tp.rep(s, "static int32 GXGearCCHud3Killer = 1;", "static int32 GXGearCCHud3Killer = 2;   // 🔴 tune8（Ric 2026-12-12 00:34）")
s = tp.rep(s, "復帰の輪の印。1 = 既定 = 自分を倒した敵のロールの印（敵チームの色）を輪の上に離して出す・倒した相手が居ない時は出さない / 0 = 前",
           "復帰の輪の印。2 = 既定 = 自分を倒した敵のデフォルメの機体を、倒した敵のチームの色の枠で、輪の上の中央に出す（Ric 2026-12-12 00:34）・倒した相手が居ない時は出さない / 1 = tune7 = 倒した敵のロールのひし形の印（枠は自チームの色）/ 0 = その前")
tp.save("XGearCCCfg.cpp", s)
s = tp.load("XGearCCCfg.h")
s = tp.rep(s, "// xgear.CCHudChibiVer（5 = v5 の 2 層 / 1 = v1 の 1 層）", "// xgear.CCHudChibiVer（6 = v6 の 2 層 = 既定 / 5 = v5 の 2 層 / 1 = v1 の 1 層）")
tp.save("XGearCCCfg.h", s)

# ---- HUD.h: 輪を最後に描いた時刻 ----
s = tp.load("XGearCCHUD.h")
s = tp.rep(s, "float LookDeadT = -1.f, LookKillerDt = 99.f;", "float LookDeadT = -1.f, LookKillerDt = 99.f, LookRingDrawT = -99.f;   // LookRingDrawT = 復帰の輪を最後に描いた世界の秒（tune8・監査 tune7 軽い 7）")
tp.save("XGearCCHUD.h", s)

# ---- HUDLook ----
s = tp.load("XGearCCHUDLook.cpp")
a = (T * 2 + 'static const TCHAR* Bs[5] = { TEXT("HC5B_assault"), TEXT("HC5B_defender"), TEXT("HC5B_support"), TEXT("HC5B_operator"), TEXT("HC5B_jammer") };' + NL
     + T * 2 + 'static const TCHAR* Fs[5] = { TEXT("HC5F_assault"), TEXT("HC5F_defender"), TEXT("HC5F_support"), TEXT("HC5F_operator"), TEXT("HC5F_jammer") };' + NL
     + T * 2 + "const int32 N5 = XGearCCHudPartsGen::HudChibi5_N;" + NL
     + T * 2 + "if (XGearCCCfg::HudChibiVer() != 5 || XGearCCCfg::HudChibiTest() != 0 || N5 <= 0 || (XGearCCCfg::HudChibi() & Place) == 0 || Role < 0) { return false; }" + NL
     + T * 2 + "const int32 Ri = FMath::Clamp(Role, 0, 4);" + NL
     + T * 2 + "if (!HasPart(Bs[Ri]) || !HasPart(Fs[Ri])) { return false; }" + NL
     + T * 2 + "OutBase = Bs[Ri]; OutFront = Fs[Ri];")
b = (T * 2 + "// 🔴 tune8（Ric 2026-12-12 00:34）: 版 6 = v6（アサルトとジャマーの画を正しい役へ）= 既定。版 5 = v5（入れ替わったまま = 前へ戻す口）。作りは同じ 2 層" + NL
     + T * 2 + 'static const TCHAR* Bs[2][5] = { { TEXT("HC5B_assault"), TEXT("HC5B_defender"), TEXT("HC5B_support"), TEXT("HC5B_operator"), TEXT("HC5B_jammer") },' + NL
     + T * 2 + '                                  { TEXT("HC6B_assault"), TEXT("HC6B_defender"), TEXT("HC6B_support"), TEXT("HC6B_operator"), TEXT("HC6B_jammer") } };' + NL
     + T * 2 + 'static const TCHAR* Fs[2][5] = { { TEXT("HC5F_assault"), TEXT("HC5F_defender"), TEXT("HC5F_support"), TEXT("HC5F_operator"), TEXT("HC5F_jammer") },' + NL
     + T * 2 + '                                  { TEXT("HC6F_assault"), TEXT("HC6F_defender"), TEXT("HC6F_support"), TEXT("HC6F_operator"), TEXT("HC6F_jammer") } };' + NL
     + T * 2 + "const int32 Ver = XGearCCCfg::HudChibiVer();" + NL
     + T * 2 + "const int32 Vi = (Ver == 6) ? 1 : 0;" + NL
     + T * 2 + "const int32 N5 = (Ver == 6) ? int32(XGearCCHudPartsGen::HudChibi6_N) : int32(XGearCCHudPartsGen::HudChibi5_N);" + NL
     + T * 2 + "if ((Ver != 5 && Ver != 6) || XGearCCCfg::HudChibiTest() != 0 || N5 <= 0 || (XGearCCCfg::HudChibi() & Place) == 0 || Role < 0) { return false; }" + NL
     + T * 2 + "const int32 Ri = FMath::Clamp(Role, 0, 4);" + NL
     + T * 2 + "if (!HasPart(Bs[Vi][Ri]) || !HasPart(Fs[Vi][Ri])) { return false; }" + NL
     + T * 2 + "OutBase = Bs[Vi][Ri]; OutFront = Fs[Vi][Ri];")
s = tp.rep(s, a, b)
s = tp.rep(s, "XGearCCCfg::HudChibiVer(), int32(XGearCCHudPartsGen::HudChibi5_N), GH3ChibiN[0]",
           "XGearCCCfg::HudChibiVer(), (XGearCCCfg::HudChibiVer() == 6) ? int32(XGearCCHudPartsGen::HudChibi6_N) : int32(XGearCCHudPartsGen::HudChibi5_N), GH3ChibiN[0]")

# 復帰の輪の印
a = T * 2 + "if (LookDeadT < 0.f) { LookDeadT = NowK; LookKillerDt = 99.f; LookKillerTeam = -1; LookKillerRole = -1; LookKillerName.Reset(); }"
b = (T * 2 + "// 🔴 tune8（監査 tune7 軽い 7）: 輪を 0.5 秒より長く描いていなかった = 別の倒れ（生きている間ずっと HUD3 が描かれず、控えを消す枝を通らなかった時）= 控えを消す" + NL
     + T * 2 + "const float RtK = GetWorld()->GetTimeSeconds();" + NL
     + T * 2 + "if (RtK - LookRingDrawT > 0.5f) { LookDeadT = -1.f; }" + NL
     + T * 2 + "LookRingDrawT = RtK;" + NL
     + a)
s = tp.rep(s, a, b)
s = tp.rep(s, "//   = 行が 1 フレーム遅れて届いても拾う・復帰待ちが行の寿命より長くても消えない・後から来た同じ名前の行（自分の分身）に替わらない",
           "//   = 行が 1 フレーム遅れて届いても拾う・復帰待ちが行の寿命より長くても消えない・後から来た同じ名前の行に替わらない（分身が割れても行は出ない = 規則の Kill の中だけ）")
a = (T * 3 + "H3Part(TEXT(\"H3_respawn_socket\"), Cx - SkR[0] * Ss, Sy - SkR[1] * Ss, Ss, 1.f, true);" + NL
     + T * 3 + "if (!H3MarkFit(LookKillerTeam, Mine, LookKillerRole, Cx, Sy, (SkR[2] - 3.f) * Ss * 0.92f, 1.f, true)) { H3Mark(HudMarkPart(LookKillerTeam, Mine, LookKillerRole), Cx, Sy, 58.f * U, 1.f, true); }")
assert s.count(a) == 1, s.count(a)
b = (T * 3 + "// 🔴 tune8（Ric 2026-12-12 00:34「青のディフェンダーに倒されたのであれば青枠のディフェンダーが真ん中中央に映る、が正です。やっぱり新アイコンではなくデフォルメアイコンにしてよいです。」）:" + NL
     + T * 3 + "//   口 2（既定）= 枠 = 倒した敵のチームの色（キルログと同じ道 = TeamIsBlue(倒した敵, 自分)）・中身 = 倒した敵のデフォルメの機体（今の版）。描く順 = 暗い板 → 地 → 枠 → 機首の側。口 1 = tune7（自チームの色の枠 + v5 のひし形の印）" + NL
     + T * 3 + "const bool bK2 = XGearCCCfg::Hud3Killer() >= 2;" + NL
     + T * 3 + "const bool bKeepRed = GH3Red;" + NL
     + T * 3 + "if (bK2) { GH3Red = !XGearCCCfg::TeamIsBlue(LookKillerTeam, Mine); }" + NL
     + T * 3 + "const TCHAR* K5b = nullptr; const TCHAR* K5f = nullptr;" + NL
     + T * 3 + "const bool bK5 = bK2 && H3Chibi5(LookKillerRole, 15, K5b, K5f);" + NL
     + T * 3 + "H3PartBack(TEXT(\"H3_respawn_socket\"), Cx - SkR[0] * Ss, Sy - SkR[1] * Ss, Ss, 1.f, true);" + NL
     + T * 3 + "if (bK5) { H3Chibi5At(K5b, Cx, Sy, SkR[2] * Ss, 1.f, 1.f, true); }" + NL
     + T * 3 + "H3PartFrame(TEXT(\"H3_respawn_socket\"), Cx - SkR[0] * Ss, Sy - SkR[1] * Ss, Ss, 1.f, true);" + NL
     + T * 3 + "GH3Red = bKeepRed;" + NL
     + T * 3 + "if (bK5) { H3Chibi5At(K5f, Cx, Sy, SkR[2] * Ss, 1.f, 1.f, true); ++GH3KillerChibiN; }" + NL
     + T * 3 + "else if (!H3MarkFit(LookKillerTeam, Mine, LookKillerRole, Cx, Sy, (SkR[2] - 3.f) * Ss * 0.92f, 1.f, true)) { H3Mark(HudMarkPart(LookKillerTeam, Mine, LookKillerRole), Cx, Sy, 58.f * U, 1.f, true); }")
s = s.replace(a, b)
s = tp.rep(s, "int32 GH3KillerN = 0;           // 記録: 復帰の輪に「倒した敵の印」を描いたフレーム",
           "int32 GH3KillerN = 0;           // 記録: 復帰の輪に「倒した敵の印」を描いたフレーム" + NL + T + "int32 GH3KillerChibiN = 0;      // 記録: そのうち、デフォルメの機体で描いたフレーム（tune8）")
s = tp.rep(s, "・倒した敵の印（口 %d）%d フレーム\"),", "・倒した敵の印（口 %d）%d フレーム（うちデフォルメの機体 %d）\"),")
s = tp.rep(s, "GH3ChibiN[3], XGearCCCfg::Hud3Killer(), GH3KillerN);", "GH3ChibiN[3], XGearCCCfg::Hud3Killer(), GH3KillerN, GH3KillerChibiN);")
s = tp.rep(s, "GH3ChibiN[0] = GH3ChibiN[1] = GH3ChibiN[2] = GH3ChibiN[3] = 0; GH3KillerN = 0;", "GH3ChibiN[0] = GH3ChibiN[1] = GH3ChibiN[2] = GH3ChibiN[3] = 0; GH3KillerN = 0; GH3KillerChibiN = 0;")
tp.save("XGearCCHUDLook.cpp", s)
tp.commit()
print("a2 ok")
