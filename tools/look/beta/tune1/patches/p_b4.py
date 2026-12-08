# -*- coding: utf-8 -*-
# 段 4（bot・docs/78 §5z-17）= bot が新しい仕組みを使う。全部 bot が使うビット 64 かつ 128 の時だけ（127・0 では通らない）。頭は写し（FView）だけを読む・乱数は足さない
#   1) 敵の衛星攻撃の予告の輪（区画 4・相手の物）の中に居る → 輪の外へ出る
#   2) サポート: 加速パネルをコアの内部にも置く（§5z-17）/ 味方のパネルが行く先の近くに在れば踏んで行く（どの役も）
#   3) オペレーター: コアから 85 m の内（低空の区域）では飛び始めない・飛んだまま入ったら降りる（段 1 = 内部を低空で飛んで撃破された）
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from tp import *

s = load("XGearCCBot.h")
s = ins_after(s, "float Clock = 0.f;", ["int32 DodgeN = 0, PanelStepN = 0;         // 🔴 docs/78 §5z-17 段 4: 予告の輪から出た回り・パネルへ寄った回り（計器）"])
save("XGearCCBot.h", s)

s = load("XGearCCBotBrain.cpp")
# 2) パネルを置く所: ビット 128 = コアの内部でも
s = sub_line(s, "if (bT32 && (W.BitsTune & 64) != 0 && Me.CdQ <= 0.f && !Me.bInOwnBase && Me.Pos.Size() > W.ZoneRM + 6.f &&", "Me.Pos.Size() > W.ZoneRM + 6.f &&", "((W.BitsTune & 128) != 0 || Me.Pos.Size() > W.ZoneRM + 6.f) &&")
# 3) オペレーターの飛行
s = sub_line(s, "const bool bWant = !Me.bInOwnBase && Me.Pos.Size() > (bT4 ? 0.f : 52.f) &&", "Me.Pos.Size() > (bT4 ? 0.f : 52.f) &&", "Me.Pos.Size() > (bT4 ? (((W.BitsTune & 128) != 0) ? 85.f : 0.f) : 52.f) &&")
s = sub_line(s, "if ((!bWant && M.FlyT >= 2.f) || Me.FlyEn < 25.f || (!bT4 && Me.Pos.Size() < 50.f)) {", "(!bT4 && Me.Pos.Size() < 50.f)) {", "(!bT4 && Me.Pos.Size() < 50.f) || (bT4 && (W.BitsTune & 128) != 0 && Me.Pos.Size() < 80.f && M.FlyT >= 1.f)) {   /* 🔴 段 4: 低空の区域（85 m の内）へ飛んだまま入らない = 床 + 4 m は的になるだけ */")
# 1) + 2) 動きの上書き: 道の先を決めた後（動けないの判定の前）
s = ins_before(s, "// ---- 動けない: 進みたいのに 2 秒 1 m/s 未満 = 1 秒 後退して舵を逆へ → 道を取り直す ----", [
    "// 🔴 docs/78 §5z-17 段 4（bot が使うビット 64 かつ 128）: 写しの区画（全員に配られた物）だけを読む",
    "if ((W.BitsTune & 192) == 192 && !Me.bStunned && !Me.bDropping && !Me.bAir)",
    "{",
    "\t// 敵の衛星攻撃の予告の輪（区画 4・相手の物・着弾まで 2.2 秒の内）の中に居る = 輪の外へ（重なっていれば合わせた向き）",
    "\tFVector2D Push = FVector2D::ZeroVector;",
    "\tfor (const FFieldV& Zn : W.Zones)",
    "\t{",
    "\t\tif (Zn.Kind != 4 || Zn.bMine || Zn.EndIn > 2.2f) { continue; }",
    "\t\tconst FVector2D Dz = Me.Pos - Zn.Pos;",
    "\t\tconst float Dl = float(Dz.Size());",
    "\t\tif (Dl < Zn.R + 2.f) { Push += ((Dl > 0.3f) ? Dz / Dl : FVector2D(FMath::Cos(FMath::DegreesToRadians(Me.YawDeg)), FMath::Sin(FMath::DegreesToRadians(Me.YawDeg)))) * (Zn.R + 2.f - Dl); }",
    "\t}",
    "\tif (!Push.IsNearlyZero())",
    "\t{",
    "\t\tfloat ErrD = 0.f;",
    "\t\tDriveTo(Me, Me.Pos + Push.GetSafeNormal() * 12.f, Out, ErrD);",
    "\t\tOut.bBrake = false; Out.bBoost = Me.BoostMeter > 0.2f && FMath::Abs(ErrD) < 40.f;",
    "\t\tbHold = false; ++M.DodgeN;",
    "\t}",
    "\telse if (!bHold && Out.Throttle > 0.5f)",
    "\t{",
    "\t\t// 味方の加速パネル（区画 7）が行く向きの前 14 m の内・左右 5 m の内に在る = 踏んで行く（少し寄るだけ = 道を外れない）",
    "\t\tconst FVector2D Fw(FMath::Cos(FMath::DegreesToRadians(Me.YawDeg)), FMath::Sin(FMath::DegreesToRadians(Me.YawDeg)));",
    "\t\tfor (const FFieldV& Zn : W.Zones)",
    "\t\t{",
    "\t\t\tif (Zn.Kind != 7 || !Zn.bMine) { continue; }",
    "\t\t\tconst FVector2D Dz = Zn.Pos - Me.Pos;",
    "\t\t\tconst float Al = float(FVector2D::DotProduct(Dz, Fw)), Sd = FMath::Abs(float(FVector2D::CrossProduct(Fw, Dz)));",
    "\t\t\tif (Al < 3.f || Al > 14.f || Sd > 5.f || Sd < 1.f) { continue; }",
    "\t\t\tfloat ErrP = 0.f;",
    "\t\t\tDriveTo(Me, Zn.Pos, Out, ErrP);",
    "\t\t\t++M.PanelStepN;",
    "\t\t\tbreak;",
    "\t\t}",
    "\t}",
    "}",
])
save("XGearCCBotBrain.cpp", s)
commit()
