# -*- coding: utf-8 -*-
# tune9 段 2・網の監査 s2（tools/look/cc_final/net_audit_tune9_s2.md）の直し:
#   L2 進む壁の押しの当たり = 種類 3（壁 0 と分ける）/ L3 クライアントの [CC-PROTO-HIT] に縁・進む壁 / L4 ProtoBounces を状態の一覧へ
#   L5 他機の押し戻しは動く当たり（可動橋 CCK_CLS_BR_*・CCK_MOVE_*）を数えない・同じ向きの面の重なりは成分ごとの最大で足す
#   L6 文（0.9 秒 → 1.5 秒か 5 m）/ L8 落とし口の行列の型 1 = 着地の後 3 秒・3 m（中心へ舵を切って抜ける）+ 陰性対照 xgear.CCHatchRigEscape 3（着地の後に止まる → 赤）
#   L9 CCRimSlideHit に FORCENOINLINE / L10 分身の生まれた時のスロットルも本体の意図（型 1・口 1）
import os
import sys

sys.path.insert(0, os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "tune4", "patches")))
import tp  # noqa: E402

NL, T = tp.NL, tp.TAB

# ════ Movement（L2・L4・L9）════
s = tp.load("XGearCCMovement.h")
s = tp.rep(s, "X(int32, ProtoBounceN) X(int32, ProtoReturnN)", "X(int32, ProtoBounceN) X(int32, ProtoReturnN) X(int32, ProtoBounces)")   # 🔴 監査 s2 L4: bot が読む跳ね返りの数も踏み直しで戻す
s = tp.rep(s, "（73 個 + 位置・向き・速度）", "（74 個 + 位置・向き・速度。🔴 tune9 段 2 監査 s2 L4 = ProtoBounces を足した）")
tp.save("XGearCCMovement.h", s)

s = tp.load("XGearCCMovement.cpp")
s = tp.rep(s, "static bool CCRimSlideHit(const FHitResult& H)", "static FORCENOINLINE bool CCRimSlideHit(const FHitResult& H)   // 🔴 監査 s2 L9: StepOnce の中へ展開させない（§5t b274 の作法）")
s = tp.rep(s, "			if (bProto && ProtoBounce(FVector(Nn.X, Nn.Y, 0.f), Vn)) { ++ProtoWaveBounces; }" + NL
           + "			else { Velocity.X -= Nn.X * Vn; Velocity.Y -= Nn.Y * Vn; }",
           "			const int32 HitSer0 = ProtoHitSerial;" + NL
           + "			const bool bWaveBnc = bProto && ProtoBounce(FVector(Nn.X, Nn.Y, 0.f), Vn);" + NL
           + "			if (ProtoHitSerial != HitSer0) { ProtoHitKind = 3; }   // 🔴 監査 s2 L2: 進む壁の押しの当たり = 種類 3（壁 0 と分けて数える）" + NL
           + "			if (bWaveBnc) { ++ProtoWaveBounces; }" + NL
           + "			else { Velocity.X -= Nn.X * Vn; Velocity.Y -= Nn.Y * Vn; }")
import re  # noqa: E402
assert len(re.findall(r"\bG(XGear)?CC[A-Z]\w+", s)) == 75 and sum(1 for _l in s.split(NL) if re.search(r"\bG(XGear)?CC[A-Z]\w+", _l)) == 63, "Movement の G*CC* の数（75 個・63 行 = 前のまま）"
tp.save("XGearCCMovement.cpp", s)

# ════ Pawn（L3・L5・L8 のログ）════
s = tp.load("XGearCCPawn.cpp")
s = tp.rep(s, "UE_LOG(LogTemp, Warning, TEXT(\"[CC-PROTO-HIT] n=%d 種類 %s ｜ 当たる前 %.2f m/s（面へ %.2f）→ 後 %.2f m/s ｜ 跳ね返った %d・Space %d ｜ 位置 (%.1f, %.1f) 高さ %.2f m\"),",
           "UE_LOG(LogTemp, Warning, TEXT(\"[CC-PROTO-HIT] n=%d 種類 %s ｜ 当たる前 %.2f m/s（面へ %.2f）→ 後 %.2f m/s ｜ 跳ね返った %d・Space %d ｜ 位置 (%.1f, %.1f) 高さ %.2f m ｜ 縁 %d・進む壁 %d\"),   // 🔴 監査 s2 L3: 縁・進む壁（クライアントの側の証人）")
s = tp.rep(s, "Move->ProtoHitSerial, Move->ProtoHitKind == 2 ? TEXT(\"見えない壁\") : TEXT(\"壁\"), Move->ProtoHitInMps, Move->ProtoHitIntoMps, Move->Velocity.Size2D() / M2Cm,",
           "Move->ProtoHitSerial, Move->ProtoHitKind == 2 ? TEXT(\"見えない壁\") : (Move->ProtoHitKind == 3 ? TEXT(\"進む壁\") : TEXT(\"壁\")), Move->ProtoHitInMps, Move->ProtoHitIntoMps, Move->Velocity.Size2D() / M2Cm,")
s = tp.rep(s, "Move->bProtoHitBounced ? 1 : 0, Move->bProtoHitSpace ? 1 : 0, Mh.X, Mh.Y, GetActorLocation().Z / M2Cm);",
           "Move->bProtoHitBounced ? 1 : 0, Move->bProtoHitSpace ? 1 : 0, Mh.X, Mh.Y, GetActorLocation().Z / M2Cm, Move->bProtoHitRim ? 1 : 0, Move->ProtoWaveBounces);")
s = tp.rep(s, "if (A && (A->IsA(AXGearCCPawn::StaticClass()) || A->ActorHasTag(TEXT(\"CCWall\")))) { continue; }   // 機体・技の壁（動く当たり）は数えない",
           "if (A && (A->IsA(AXGearCCPawn::StaticClass()) || A->ActorHasTag(TEXT(\"CCWall\")))) { continue; }   // 機体・技の壁（動く当たり）は数えない" + NL
           + T + T + T + "if (A) { bool bMov = false; for (const FName& Tg : A->Tags) { const FString Ts = Tg.ToString(); if (Ts.StartsWith(TEXT(\"CCK_CLS_BR_\")) || Ts.StartsWith(TEXT(\"CCK_MOVE_\"))) { bMov = true; break; } } if (bMov) { continue; } }   // 🔴 監査 s2 L5: 可動橋（葉・閂・筒）= 姿は 100 ms 前・橋は今の角 = 数えない")
s = tp.rep(s, "		FVector Sum = FVector::ZeroVector;" + NL,
           "		FVector Sum = FVector::ZeroVector, SumNeg = FVector::ZeroVector;   // 🔴 監査 s2 L5: 成分ごとの最大（同じ向きの面の重なりで 2 倍に押さない）" + NL)
s = tp.rep(s, "			Sum += Hz.GetSafeNormal() * D;" + NL,
           "			const FVector Pd = Hz.GetSafeNormal() * D;" + NL
           + "			Sum.X = FMath::Max(Sum.X, Pd.X); Sum.Y = FMath::Max(Sum.Y, Pd.Y); SumNeg.X = FMath::Min(SumNeg.X, Pd.X); SumNeg.Y = FMath::Min(SumNeg.Y, Pd.Y);" + NL)
s = tp.rep(s, "		if (Pass == 0) { Pos += Sum; }", "		if (Pass == 0) { Pos += Sum + SumNeg; }")
s = tp.rep(s, "(Moved >= 1.0f || (Move->MoveKind == 1 && SpeedMps() >= 1.f)) ? TEXT(\"✅ 動けている\") : TEXT(\"🔴 動けていない（挟まり?）\"));   // 🔴 tune9 段 2: 型 1 = 速さ 1 m/s 以上も（跳ね返りで向きが変わる）",
           "Moved >= 1.0f ? TEXT(\"✅ 動けている\") : ((Move->MoveKind == 1) ? TEXT(\"⚪ 1 秒では小さい（型 1 = 跳ね返りで向きが変わる・落とし口の行列は 3 秒で 3 m を見る）\") : TEXT(\"🔴 動けていない（挟まり?）\")));   // 🔴 監査 s2 L8: 速さの式は甘い = 外した")
tp.save("XGearCCPawn.cpp", s)

# ════ GameMode（L8 = 落とし口の行列の型 1 の窓と陰性対照）════
s = tp.load("XGearCCGameMode.cpp")
s = tp.rep(s, "const bool bMovedOk = Moved >= 1.f || (P->Move->MoveKind == 1 && P->SpeedMps() >= 1.f);   // 🔴 tune9 段 2（docs/78 §5z-36 の 4）: 型 1 = 跳ね返りで向きが変わる = 速さ 1 m/s 以上も動けている（挟まりと分ける）。型 0 は前の式",
           "const bool bMovedOk = Moved >= ((P->Move->MoveKind == 1) ? 3.f : 1.f);   // 🔴 tune9 段 2 監査 s2 L8: 型 1 = 着地の後 3 秒・中心へ舵を切って 3 m（跳ね返りで向きが変わる = 1.3 秒・真っ直ぐでは測れない）。型 0 は前の式（1.3 秒・1 m）")
s = tp.rep(s, "TEXT(\"CC 落とし口の入り方の行列（段 17）・C-4H 段 6: 内部の段差（遮蔽の上・結晶の輪の根元）に着地したら、内部の床へ戻るまで人のようにコアの中心へ舵を切る（1 = 既定）/ 0 = 前と同じ真っ直ぐ押す / 2 = 陰性対照 = 保留の間はブレーキで止まる（戻れない = 🔴 で数えるか）\"));",
           "TEXT(\"CC 落とし口の入り方の行列（段 17）・C-4H 段 6: 内部の段差（遮蔽の上・結晶の輪の根元）に着地したら、内部の床へ戻るまで人のようにコアの中心へ舵を切る（1 = 既定）/ 0 = 前と同じ真っ直ぐ押す / 2 = 陰性対照 = 保留の間はブレーキで止まる（戻れない = 🔴 で数えるか）/ 3 = 陰性対照（tune9 段 2・型 1）= 着地の後ブレーキで止まる（3 m 動けない = 🔴 で数えるか）\"));")
s = tp.rep(s, "		else if (T.bKeys) { KW = true; }" + NL
           + "		else { P->SetDrive(1.f, 0.f, false); }" + NL
           + "		const bool bAfterRet = !bHatchPendSeen || HatchRetT >= 1.0f;" + NL
           + "		if ((HatchT >= 1.3f && !bPend && bAfterRet) || HatchT >= 8.0f) {",
           "		else if (P->Move->MoveKind == 1 && GXGearCCHatchRigEscape == 3) { if (!T.bKeys) { P->SetDrive(0.f, 0.f, true); } }   // 🔴 tune9 段 2 監査 s2 L8: 陰性対照 = 着地の後に止まる（実キーの試しは何も押さない）" + NL
           + "		else if (P->Move->MoveKind == 1)" + NL
           + "		{" + NL
           + "			// 🔴 tune9 段 2 監査 s2 L8: 型 1 = 着地の後は人のようにコアの中心へ舵を切って抜ける（真っ直ぐ押すと内部の壁で跳ね返り続ける = 動けるかを測れない）。実キーの試しは W + A / D" + NL
           + "			const float ErrC1 = ErrTo(FVector2D::ZeroVector);" + NL
           + "			if (T.bKeys) { KW = true; KA = (ErrC1 > 6.f); KD = (ErrC1 < -6.f); }" + NL
           + "			else { P->SetDrive(1.f, FMath::Clamp(-ErrC1 / RigSteerDeg, -1.f, 1.f), false); }" + NL
           + "		}" + NL
           + "		else if (T.bKeys) { KW = true; }" + NL
           + "		else { P->SetDrive(1.f, 0.f, false); }" + NL
           + "		const bool bAfterRet = !bHatchPendSeen || HatchRetT >= 1.0f;" + NL
           + "		const float PostSec = (P->Move->MoveKind == 1) ? 3.0f : 1.3f;   // 🔴 tune9 段 2 監査 s2 L8: 型 1 = 3 秒（型 0 = 前の 1.3 秒）" + NL
           + "		if ((HatchT >= PostSec && !bPend && bAfterRet) || HatchT >= 8.0f) {")
tp.save("XGearCCGameMode.cpp", s)

# ════ Skills（L10）════
s = tp.load("XGearCCSkills.cpp")
s = tp.rep(s, "	D->SetDrive(1.f, Steer, false, (RTune & 16) != 0 && Of->Move->bBoosting);",
           "	if (Of->Move->MoveKind == 1 && GXGearCCDecoyIntent != 0)   // 🔴 tune9 段 2 監査 s2 L10: 生まれた時も本体の今の意図（型 1・口 1）" + NL
           + "	{" + NL
           + "		const bool bGo0 = Of->Move->Throttle > 0.05f || Of->Move->bBoosting;" + NL
           + "		D->SetDrive(bGo0 ? 1.f : 0.f, Steer, Of->Move->bBrake, (RTune & 16) != 0 && Of->Move->bBoosting);" + NL
           + "	}" + NL
           + "	else" + NL
           + "	{" + NL
           + "	D->SetDrive(1.f, Steer, false, (RTune & 16) != 0 && Of->Move->bBoosting);")
s = tp.rep(s, "（最初の刻みで切れると、残量が線の下の時に点け直せない）" + NL,
           "（最初の刻みで切れると、残量が線の下の時に点け直せない）" + NL + "	}" + NL)
tp.save("XGearCCSkills.cpp", s)

# ════ L6（文）════
s = tp.load("XGearCCBots.cpp")
s = tp.rep(s, "bot の型 1 の跳ね返りの後 0.9 秒は壁に沿う向きへ舵・同じ所で 3 回目の跳ね返り = 少し後退して道を取り直す。1 = 既定 / 0 = 前",
           "bot の型 1 の跳ね返りの後、1.5 秒か跳ね返った所から 5 m 離れるまでは、壁に沿う向きへ舵・速さ 3.5 m/s 以下（7 m/s 超はブレーキ）・同じ所で 3 回目の跳ね返り = 0.6 秒後退して道を取り直す。1 = 既定 / 0 = 前")
tp.save("XGearCCBots.cpp", s)
s = tp.load("XGearCCBotBrain.cpp")
s = tp.rep(s, "跳ね返った後 0.9 秒は、行きたい向きから壁へ向かう成分を除いた向き（壁に沿う）へ舵を切り、ブーストしない。",
           "跳ね返った後 1.5 秒か跳ね返った所から 5 m 離れるまでは、行きたい向きから壁へ向かう成分を除いた向き（壁に沿う）へ舵を切り、速さ 3.5 m/s 以下（7 m/s 超はブレーキ）・ブーストしない（監査 s2 L6 = 文を今の作りへ）。")
tp.save("XGearCCBotBrain.cpp", s)

tp.commit()
