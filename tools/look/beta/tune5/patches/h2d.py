# -*- coding: utf-8 -*-
# Ric 2026-12-10（試合中の HUD の部品）: 網の監査 h1（tools/look/cc_final/net_audit_tune5_h1.md = 破り 0・判断できない 2・指摘 6）の直し。
#   指摘 1 = 印の絵が在って棒の絵が無い時は、丸ごと前の線の形へ戻す（紋章が消えたまま前の棒が盾に重なる枝を無くす）
#   指摘 2 = 当たりの数の置き場を、部品の印の右の外へ（前は ▽ の半径で決めていた = 盾の絵に重なる計算）
#   指摘 3 = 画面の上の端の敵で、印の絵の上が切れない（棒と印を一緒に下へ寄せる）
#   指摘 5 = 色の決め方の口 xgear.CCHudTeamArt に ECVF_Cheat（出荷の版では既定の 0 のまま = 確かめの口 2 を使えない）
#   指摘 6 = 重さ: 部品を描く呼び（Canvas へ渡す所）に掛かったゲームスレッドの時間を数え、10 秒ごとの記録に 1 フレームあたりの ms を出す
import os
import sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "tune4", "patches"))
import tp  # noqa: E402

NL, T = tp.NL, tp.TAB
s = tp.load("XGearCCHUD.cpp")

# 指摘 1
s = tp.ins_after(s, "UTexture2D* MkBar = MkTex ? XGearCCHudMatchTex(2, XGearCCHudArtCol(Ot->Team, Me->Team), 0) : nullptr;", [
    "if (!MkBar) { MkTex = nullptr; }   // 網の監査 h1 指摘 1: 棒の絵が無い = 印も前の線の形へ丸ごと戻す（半分だけ部品にしない）",
])
# 指摘 3
s = tp.rep(s, "const float MkBarTop = float(Sp.Y) + R - MkBarH;",
           "const float MkArtH = MkW * (XGearCCHudPartsGen::HM_Box[MkCi][MkRi][3] - XGearCCHudPartsGen::HM_Box[MkCi][MkRi][1]) / FMath::Max(1.f, XGearCCHudPartsGen::HM_Box[MkCi][MkRi][2] - XGearCCHudPartsGen::HM_Box[MkCi][MkRi][0]);   // 印の絵の高さ" + NL +
           T * 5 + "const float MkBarTop = FMath::Max(float(Sp.Y) + R - MkBarH, MkArtH + H * 0.016f);")
s = tp.rep(s, "= 印が上下に跳ねない", "= 印が上下に跳ねない。網の監査 h1 指摘 3: 画面の上の端の敵 = 絵の上が切れない所まで棒と印を一緒に下へ寄せる")
# 指摘 2
s = tp.rep(s, "Sp.X + R * 1.8f", "Sp.X + (MkTex ? MkW * 0.72f : R * 1.8f)", cnt=2)
# 指摘 5
s = tp.rep(s, "1 = チームの番号で決める（A = 青の絵・B = 赤の絵）/ 2 = 確かめの口 = 絵だけ逆（自分 = 赤の絵・相手 = 青の絵）\"));",
           "1 = チームの番号で決める（A = 青の絵・B = 赤の絵）/ 2 = 確かめの口 = 絵だけ逆（自分 = 赤の絵・相手 = 青の絵）\"), ECVF_Cheat);")
# 指摘 6
s = tp.ins_after(s, "static int32 GXGearCCHudMatchN[4] = { 0, 0, 0, 0 };", [
    "static double GXGearCCHudMatchSec = 0.0;   // 記録（網の監査 h1 指摘 6）: 部品を Canvas へ渡す呼びに掛かった時間の和（ゲームスレッド・秒）",
])
s = tp.rep(s, T + "FCanvasTileItem Ti(FVector2D(X, Y), Tx->GetResource(), FVector2D(Wd, Ht), FVector2D(U0, V0), FVector2D(U1, V1), Col);" + NL +
           T + "Ti.BlendMode = SE_BLEND_Translucent;" + NL +
           T + "C->DrawItem(Ti);",
           T + "const double T0 = FPlatformTime::Seconds();" + NL +
           T + "FCanvasTileItem Ti(FVector2D(X, Y), Tx->GetResource(), FVector2D(Wd, Ht), FVector2D(U0, V0), FVector2D(U1, V1), Col);" + NL +
           T + "Ti.BlendMode = SE_BLEND_Translucent;" + NL +
           T + "C->DrawItem(Ti);" + NL +
           T + "GXGearCCHudMatchSec += FPlatformTime::Seconds() - T0;")
s = tp.rep(s, "｜ この 10 秒: 照準 %d フレーム・敵の印 %d・体力の棒 %d・前の線の形の敵の印 %d\"),",
           "｜ この 10 秒: 照準 %d フレーム・敵の印 %d・体力の棒 %d・前の線の形の敵の印 %d ｜ 部品を描く呼びの重さ（ゲームスレッド）= 1 フレームあたり %.4f ms\"),")
s = tp.rep(s, "GXGearCCHudMatchN[0], GXGearCCHudMatchN[1], GXGearCCHudMatchN[2], GXGearCCHudMatchN[3]);",
           "GXGearCCHudMatchN[0], GXGearCCHudMatchN[1], GXGearCCHudMatchN[2], GXGearCCHudMatchN[3], GXGearCCHudMatchSec * 1000.0 / double(FMath::Max(1, GXGearCCHudMatchN[0])));")
s = tp.rep(s, "GXGearCCHudMatchN[0] = GXGearCCHudMatchN[1] = GXGearCCHudMatchN[2] = GXGearCCHudMatchN[3] = 0;",
           "GXGearCCHudMatchN[0] = GXGearCCHudMatchN[1] = GXGearCCHudMatchN[2] = GXGearCCHudMatchN[3] = 0;" + NL + T * 5 + "GXGearCCHudMatchSec = 0.0;")
tp.save("XGearCCHUD.cpp", s)
tp.commit()
