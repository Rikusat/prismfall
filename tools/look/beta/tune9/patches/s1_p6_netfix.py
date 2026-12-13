# -*- coding: utf-8 -*-
# tune9 段 1（形 A の 1 本目 net_A0 = 遅れ 0 の読み）:
#   ① サーバーの遠くの機体は、最初の入力が届く前も無入力で刻む = 型 1 では無入力 = 牛歩で 2 m/s 進む → クライアントの予測の始めに 1 回の戻し（6.7 cm・札「その他」）
#      → 型 1 だけ、最初の入力の前の無入力の刻みはブレーキ（止まったまま = 予測の始まりの姿と合う）。型 0 = 前のまま（字面も同じ枝）
#   ② SnapToNet（置き直しで跳ぶ）は今の刻みの数 SimSteps のまま踏み直した分を足す = 跳ぶたびに台本の刻みと試作の印が先へずれる（監査 tune9 設計 e の読み 9）
#      → 届いた番号のときの控えの SimSteps から数え直す（両方の型の網の予測・台本の刻みだけが変わる・状態の欄の運動の式は変わらない）
#   ③ 台本 41: Space の前に 1 秒の無操作（r 480〜599 = ブレーキを外す = 牛歩 2 m/s から押す = Ric の「止まった所から 2.0 秒」と同じ始まり）
#   ④ 直線の測り: 船体の部品そのもので掃く（ComponentSweepMulti = 運動の掃きと同じ当たり）+ 床の続きは 2 m ごと・床の向き 0.7 以上・隣との段差 0.6 m まで・始めの床から ±1.5 m
#   🔴 運動のファイルに「G」+「CC」の名前を書かない
import os
import sys

sys.path.insert(0, os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "tune4", "patches")))
import tp  # noqa: E402

NL, T = tp.NL, tp.TAB

s = tp.load("XGearCCMovement.cpp")
s = tp.rep(s, "if (bNetFirstHold && AckSeq == 0) { ApplyInput(FCCInput()); }   // 🔴 tune2: 最初の入力の前 = 番号は 0 のまま",
           "if (bNetFirstHold && AckSeq == 0) { FCCInput Z0; Z0.bBrake = (MoveKind == 1); ApplyInput(Z0); }   // 🔴 tune2: 最初の入力の前 = 番号は 0 のまま。🔴 tune9 段 1: 型 1 = 無入力は牛歩で進む = ブレーキで止めておく（予測の始まりの姿と合う・型 0 = 前のまま）")
s = tp.rep(s, T + "RestoreState(B);" + NL + T + "AdoptNetFall(bMineDropping, S);" + NL + T + "History.Reset();" + NL,
           T + "RestoreState(B);" + NL + T + "AdoptNetFall(bMineDropping, S);" + NL
           + T + "for (const FCCSaved& Hs : History) { if (Hs.Seq == S.Seq) { SimSteps = Hs.After.SimSteps; break; } }   // 🔴 tune9 段 1（監査 tune9 設計 e-9）: 刻みの数は届いた番号の控えから数え直す（今の値のまま踏み直した分を足すと、跳ぶたびに台本の刻みと試作の印が先へずれた）" + NL
           + T + "History.Reset();" + NL)
s = tp.rep(s, "if (RelStep >= 600 && RelStep < 2040) { S.bBrake = false; S.bBoost = true; }",
           "if (RelStep >= 480 && RelStep < 600) { S.bBrake = false; }   // 1 秒の無操作 = 牛歩 2 m/s（Ric の「止まった所」）" + NL + T + T + "else if (RelStep >= 600 && RelStep < 2040) { S.bBrake = false; S.bBoost = true; }")
tp.save("XGearCCMovement.cpp", s)

s = tp.load("XGearCCGameMode.cpp")
# 掃き = 船体の部品そのもの（運動の SafeMoveUpdatedComponent と同じ当たり）
s = tp.rep(s, "const bool bHit = W->SweepSingleByChannel(H, S0, S0 + Dir * (MaxM * 100.f), FRotator(0.f, WYaw, 0.f).Quaternion(), Ch, FCollisionShape::MakeBox(Ext), QP, RP);" + NL
           + T + T + T + T + T + "const float L = bHit ? float(H.Distance) / 100.f : MaxM;",
           "TArray<FHitResult> Hs;" + NL
           + T + T + T + T + T + "FComponentQueryParams CQ(SCENE_QUERY_STAT(CCStraightProbeC), Me);" + NL
           + T + T + T + T + T + "for (TActorIterator<AXGearCCPawn> Ip(W); Ip; ++Ip) { CQ.AddIgnoredActor(*Ip); }" + NL
           + T + T + T + T + T + "W->ComponentSweepMulti(Hs, Me->Hull, S0, S0 + Dir * (MaxM * 100.f), FRotator(0.f, WYaw, 0.f).Quaternion(), CQ);   // 🔴 船体の部品そのもの = 運動の掃きと同じ当たり" + NL
           + T + T + T + T + T + "float L = MaxM;" + NL
           + T + T + T + T + T + "for (const FHitResult& Hx : Hs) { if (Hx.bBlockingHit) { L = FMath::Min(L, float(Hx.Distance) / 100.f); } }" + NL
           + T + T + T + T + T + "if (k == 0 && NSweep <= 1) { (void)H; }")
s = tp.rep(s, "if (!FloorAt(Ln.S + D2 * d, Fz) || FMath::Abs(Fz - Ln.Z) > 50.f) { break; }",
           "if (!FloorAt(Ln.S + D2 * d, Fz) || FMath::Abs(Fz - Ln.Z) > 150.f || FMath::Abs(Fz - Zp) > 60.f) { break; }   // 🔴 床の続き = 隣との段差 0.6 m まで・始めの床から ±1.5 m（盆地の緩い傾き = 運動は床に沿う）" + NL
           + T + T + T + T + "Zp = Fz;")
s = tp.rep(s, "float Ok = 0.f;" + NL + T + T + T + "for (float d = 2.f; d <= Ln.Len; d += 2.f)",
           "float Ok = 0.f, Zp = Ln.Z;" + NL + T + T + T + "for (float d = 2.f; d <= Ln.Len; d += 2.f)")
s = tp.rep(s, "if (H.ImpactNormal.Z < 0.95f) { return false; }", "if (H.ImpactNormal.Z < 0.7f) { return false; }   // 走れる面（運動の「床に近い面」= 法線の上向き ≥ 0.7）")
s = tp.rep(s, "for (int32 i = 0; i < FMath::Min(200, All.Num()); ++i)", "for (int32 i = 0; i < All.Num(); ++i)   // 🔴 60 m 以上の全部の線を床の続きで切る（掃きの長さの上位だけでは、当たりの無い外向きの線が並ぶ）")
s = tp.rep(s, "TEXT(\"[CC-STRAIGHT] 最長 = %.0f m（250 m の直線 %s）\"), Cut.Num() > 0 ? Cut[0].Len : 0.f,",
           "TEXT(\"[CC-STRAIGHT] 最長 = %.0f m（250 m の直線 %s）｜ 参考: 掃きだけの最長 %.0f m（床の続きで切る前）\"), Cut.Num() > 0 ? Cut[0].Len : 0.f,")
s = tp.rep(s, "(Cut.Num() > 0 && Cut[0].Len >= 250.f) ? TEXT(\"在る\") : TEXT(\"無い\"));",
           "(Cut.Num() > 0 && Cut[0].Len >= 250.f) ? TEXT(\"在る\") : TEXT(\"無い\"), All.Num() > 0 ? All[0].Len : 0.f);")
tp.save("XGearCCGameMode.cpp", s)
tp.commit()
