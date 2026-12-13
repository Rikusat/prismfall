# -*- coding: utf-8 -*-
# tune9 段 2（Ric 2026-12-13 17:45・docs/78 §5z-36 の 3）: 段 2 の走行の直し（型 1 だけ・型 0 の道の字面は変えない）
#   (b) 落とし口の縁 = 橋の葉（CCK_CLS_BR_<名>_LEAF）のうち、落とし口の外接円 + 4.5 m の内の当たりは跳ね返さず前の「滑る」応答（Movement）
#   動く当たり = 進む壁の押し出しで、壁へ向かう速さが跳ね返りの下限を越えていたら、固い壁と同じに跳ね返す（f8 = 固まる前と後で同じ応答）（Movement）
#   (c) 巡回する分身 = 型 1 では進む強さを本体の今の意図（W・Space・Ctrl）に合わせる（Skills・口 xgear.CCDecoyIntent・計器 xgear.CCDecoyLog）
#   (a) 他機の見え = クライアントが置いた姿の船体の箱が静的な壁に入る量を直に測る + 入った分を外へ戻す（Pawn・口 xgear.CCProxyDepen）
#   (d) bot = 型 1 の跳ね返りの後 0.9 秒は壁に沿う向きへ舵・同じ所で 3 回目の跳ね返り = 詰まり → 少し後退して道を取り直す（Bot・口 xgear.CCBotK1Guide）
import os
import sys

sys.path.insert(0, os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "tune4", "patches")))
import tp  # noqa: E402

NL, T = tp.NL, tp.TAB

# ════ Movement.h ════
s = tp.load("XGearCCMovement.h")
s = tp.rep(s, "bool ProtoBounce(const FVector& N2, float Into);     // 壁: 跳ね返す",
           "bool ProtoBounce(const FVector& N2, float Into, bool bRimSlide = false);     // 🔴 tune9 段 2: bRimSlide = 落とし口の縁（跳ね返さず前の「滑る」）/ 壁: 跳ね返す")
s = tp.rep(s, "bool bProtoHitBounced = false, bProtoHitSpace = false;",
           "bool bProtoHitBounced = false, bProtoHitSpace = false;" + NL
           + T + "bool bProtoHitRim = false; int32 ProtoRimSlides = 0, ProtoWaveBounces = 0;   // 🔴 tune9 段 2（診断だけ）: 最後の当たりが落とし口の縁（滑った）か・縁で滑った回数・進む壁で跳ね返った回数")
tp.save("XGearCCMovement.h", s)

# ════ Movement.cpp ════
s = tp.load("XGearCCMovement.cpp")
s = tp.rep(s, "FORCENOINLINE bool UXGearCCMovement::ProtoBounce(const FVector& N2, float Into)" + NL,
           "// 🔴 tune9 段 2（Ric 2026-12-13 17:45・docs/78 §5z-36 の 3 (b)）: 型 1 の落とし口の縁 = 橋の葉（タグ CCK_CLS_BR_<名>_LEAF）のうち、落とし口の外接円 + 4.5 m の内の当たり" + NL
           + "//    = 跳ね返さず前（型 0）の「滑る」応答（盤面 B: 葉の車線から全開で入ると縁で跳ね返って入る速さが 7.4 m/s に落ちた = REPORT_tune9 §6-4 m）。盤面の静的な物だけを読む = サーバーと予測で同じ" + NL
           + "static bool CCRimSlideHit(const FHitResult& H)" + NL
           + "{" + NL
           + T + "const AActor* A = H.GetActor();" + NL
           + T + "if (!A) { return false; }" + NL
           + T + "bool bLeaf = false;" + NL
           + T + "for (const FName& Tg : A->Tags) { const FString S = Tg.ToString(); if (S.StartsWith(TEXT(\"CCK_CLS_BR_\")) && S.Contains(TEXT(\"_LEAF\"))) { bLeaf = true; break; } }" + NL
           + T + "if (!bLeaf) { return false; }" + NL
           + T + "return XGearCCExt::HatchAt(FVector2D(H.Location.X / 100.f, -H.Location.Y / 100.f), 4.5f) >= 0;" + NL
           + "}" + NL + NL
           + "FORCENOINLINE bool UXGearCCMovement::ProtoBounce(const FVector& N2, float Into, bool bRimSlide)" + NL)
s = tp.rep(s, "if (Into < -1.f * M2Cm) { ++ProtoHitSerial; ProtoHitKind = 0; ProtoHitInMps = Velocity.Size2D() / M2Cm; ProtoHitIntoMps = -Into / M2Cm; bProtoHitBounced = false; bProtoHitSpace = bProtoBoost; }" + NL
           + T + "if (!bLive || Into >= -MinMps * M2Cm) { return false; }" + NL,
           "if (Into < -1.f * M2Cm) { ++ProtoHitSerial; ProtoHitKind = 0; ProtoHitInMps = Velocity.Size2D() / M2Cm; ProtoHitIntoMps = -Into / M2Cm; bProtoHitBounced = false; bProtoHitSpace = bProtoBoost; bProtoHitRim = bRimSlide; }" + NL
           + T + "if (!bLive || Into >= -MinMps * M2Cm) { return false; }" + NL
           + T + "if (bRimSlide) { ++ProtoRimSlides; return false; }   // 🔴 tune9 段 2: 落とし口の縁 = 跳ね返さない = 呼び手が前の「滑る」応答を通る" + NL)
s = tp.rep(s, "if (Vn < -1.f * M2Cm) { ++ProtoHitSerial; ProtoHitKind = 2; ProtoHitInMps = Velocity.Size2D() / M2Cm; ProtoHitIntoMps = -Vn / M2Cm; bProtoHitBounced = false; bProtoHitSpace = bProtoBoost; }",
           "if (Vn < -1.f * M2Cm) { ++ProtoHitSerial; ProtoHitKind = 2; ProtoHitInMps = Velocity.Size2D() / M2Cm; ProtoHitIntoMps = -Vn / M2Cm; bProtoHitBounced = false; bProtoHitSpace = bProtoBoost; bProtoHitRim = false; }")
s = tp.rep(s, "if (bProto && ProtoBounce(N2, Into)) { }",
           "if (bProto && ProtoBounce(N2, Into, CCRimSlideHit(Hit))) { }   // 🔴 tune9 段 2: 落とし口の縁は滑る（型 0 は bProto が偽 = 通らない）")
s = tp.rep(s, "if (Vn < 0.f) { Velocity.X -= Nn.X * Vn; Velocity.Y -= Nn.Y * Vn; }",
           "if (Vn < 0.f)" + NL
           + T + T + "{" + NL
           + T + T + T + "// 🔴 tune9 段 2（docs/78 §5z-36 の 3 (d) 動く当たり・stage 0 の監査 (e)-3）: 型 1 = 壁へ向かう速さが跳ね返りの下限を越えたら、固まった後の壁と同じに跳ね返す（f8 = 固まる前と後で同じ応答）" + NL
           + T + T + T + "if (bProto && ProtoBounce(FVector(Nn.X, Nn.Y, 0.f), Vn)) { ++ProtoWaveBounces; }" + NL
           + T + T + T + "else { Velocity.X -= Nn.X * Vn; Velocity.Y -= Nn.Y * Vn; }" + NL
           + T + T + "}")
import re  # noqa: E402
assert len(re.findall(r"\bG(XGear)?CC[A-Z]\w+", s)) == 75 and sum(1 for _l in s.split(NL) if re.search(r"\bG(XGear)?CC[A-Z]\w+", _l)) == 63, "Movement の G*CC* の数（75 個・63 行 = 前のまま）"
tp.save("XGearCCMovement.cpp", s)

# ════ Pawn.cpp（他機の見え・[CC-HIT] の縁）════
s = tp.load("XGearCCPawn.cpp")
s = tp.rep(s, "static int32 GXGearCCSpdLog = 0, GXGearCCHitLog = 0, GXGearCCProxyLog = 0;",
           "static int32 GXGearCCSpdLog = 0, GXGearCCHitLog = 0, GXGearCCProxyLog = 0;" + NL
           + "// 🔴 tune9 段 2（Ric 2026-12-13 17:45・docs/78 §5z-36 の 3 (a)）: クライアントの他機の姿の船体の箱が静的な壁（床・天井でない面）に入ったら、入った分だけ外へ戻して置く（見えだけ）" + NL
           + "static int32 GXGearCCProxyDepen = 1;" + NL
           + "static FAutoConsoleVariableRef CVarXGearCCProxyDepen(TEXT(\"xgear.CCProxyDepen\"), GXGearCCProxyDepen, TEXT(\"CC tune9 段 2（docs/78 §5z-36）: クライアントの他機の姿が静的な壁に入っていたら外へ戻して置く（見えだけ・規則と当たりは変えない）。1 = 既定 / 0 = 前（入ったまま置く）。量は xgear.CCProxyLog 1 の [CC-PROXY] pen（戻す前）/ fix（戻した後）\"));")
s = tp.rep(s, "void AXGearCCPawn::TickNet(float Dt)" + NL,
           "// 🔴 tune9 段 2（docs/78 §5z-36 の 3 (a)）: 置く姿の船体の箱が静的な壁（床・天井でない面・機体と技の壁を除く）に入っている量（cm）= 「壁に潜って見える」を直に測る。" + NL
           + "//    bFix = 入った分だけ外へ戻す。OutPen = 戻す前の最大の入り / OutAfter = 戻した後にもう一度測った最大の入り（戻さない時 = OutPen）" + NL
           + "static void CCProxyWallPen(UWorld* W, const UBoxComponent* Hb, const AActor* Self, FVector& Pos, const FQuat& Rot, bool bFix, float& OutPen, float& OutAfter)" + NL
           + "{" + NL
           + T + "OutPen = 0.f; OutAfter = 0.f;" + NL
           + T + "if (!W || !Hb) { return; }" + NL
           + T + "const FCollisionShape Sh = FCollisionShape::MakeBox(Hb->GetScaledBoxExtent());" + NL
           + T + "const FCollisionQueryParams Q(SCENE_QUERY_STAT(XGearCCProxyPen), false, Self);" + NL
           + T + "FCollisionObjectQueryParams Obj; Obj.AddObjectTypesToQuery(ECC_WorldStatic); Obj.AddObjectTypesToQuery(ECC_WorldDynamic);" + NL
           + T + "const ECollisionChannel Ch = Hb->GetCollisionObjectType();" + NL
           + T + "for (int32 Pass = 0; Pass < 2; ++Pass)" + NL
           + T + "{" + NL
           + T + T + "TArray<FOverlapResult> Ov;" + NL
           + T + T + "W->OverlapMultiByObjectType(Ov, Pos, Rot, Obj, Sh, Q);" + NL
           + T + T + "FVector Sum = FVector::ZeroVector;" + NL
           + T + T + "float MaxD = 0.f;" + NL
           + T + T + "for (const FOverlapResult& O : Ov)" + NL
           + T + T + "{" + NL
           + T + T + T + "UPrimitiveComponent* C = O.GetComponent();" + NL
           + T + T + T + "if (!C || C->GetCollisionResponseToChannel(Ch) != ECR_Block) { continue; }" + NL
           + T + T + T + "const AActor* A = O.GetActor();" + NL
           + T + T + T + "if (A && (A->IsA(AXGearCCPawn::StaticClass()) || A->ActorHasTag(TEXT(\"CCWall\")))) { continue; }   // 機体・技の壁（動く当たり）は数えない" + NL
           + T + T + T + "FMTDResult M;" + NL
           + T + T + T + "if (!C->ComputePenetration(M, Sh, Pos, Rot)) { continue; }" + NL
           + T + T + T + "if (FMath::Abs(float(M.Direction.Z)) > 0.5f) { continue; }   // 床・天井に近い面 = 数えない" + NL
           + T + T + T + "const FVector Hz(M.Direction.X, M.Direction.Y, 0.f);" + NL
           + T + T + T + "const float D = M.Distance * float(Hz.Size());" + NL
           + T + T + T + "if (D <= 1.f) { continue; }" + NL
           + T + T + T + "MaxD = FMath::Max(MaxD, D);" + NL
           + T + T + T + "Sum += Hz.GetSafeNormal() * D;" + NL
           + T + T + "}" + NL
           + T + T + "if (Pass == 0) { OutPen = MaxD; } else { OutAfter = MaxD; }" + NL
           + T + T + "if (Pass == 0 && (!bFix || MaxD <= 0.f)) { OutAfter = MaxD; break; }" + NL
           + T + T + "if (Pass == 0) { Pos += Sum; }" + NL
           + T + "}" + NL
           + "}" + NL + NL
           + "void AXGearCCPawn::TickNet(float Dt)" + NL)
s = tp.rep(s, "Hull->SetWorldLocationAndRotation(P, FRotator(0.f, Y, 0.f), false, nullptr, ETeleportType::TeleportPhysics);" + NL
           + T + T + "Move->Velocity = V;" + NL,
           "float PenCm = 0.f, PenAfterCm = 0.f;   // 🔴 tune9 段 2（docs/78 §5z-36 の 3 (a)）: 壁に入った量（戻す前 / 戻した後）" + NL
           + T + T + "if (GXGearCCProxyDepen != 0 || GXGearCCProxyLog != 0) { CCProxyWallPen(GetWorld(), Hull, this, P, FRotator(0.f, Y, 0.f).Quaternion(), GXGearCCProxyDepen != 0, PenCm, PenAfterCm); }" + NL
           + T + T + "Hull->SetWorldLocationAndRotation(P, FRotator(0.f, Y, 0.f), false, nullptr, ETeleportType::TeleportPhysics);" + NL
           + T + T + "Move->Velocity = V;" + NL)
s = tp.rep(s, "UE_LOG(LogTemp, Warning, TEXT(\"[CC-PROXY] gt=%.3f %s x=%.3f y=%.3f ex=%.3f up=%d\"), GSp ? GSp->Elapsed() : 0.f, *NameTag, float(P.X) / 100.f, float(-P.Y) / 100.f, float(FMath::Max(0.0, Tr - Last.RecvT)), (NetState.Flags & 1) != 0 ? 1 : 0);",
           "UE_LOG(LogTemp, Warning, TEXT(\"[CC-PROXY] gt=%.3f %s x=%.3f y=%.3f ex=%.3f up=%d pen=%.3f fix=%.3f\"), GSp ? GSp->Elapsed() : 0.f, *NameTag, float(P.X) / 100.f, float(-P.Y) / 100.f, float(FMath::Max(0.0, Tr - Last.RecvT)), (NetState.Flags & 1) != 0 ? 1 : 0, PenCm / 100.f, PenAfterCm / 100.f);")
s = tp.rep(s, "跳ね返った %d Space %d step=%lld seq=%u x=%.2f y=%.2f\"), Gt, *NameTag, *GetName(), Move->ProtoHitSerial, Move->ProtoHitSerial - T9SeenHit, Move->ProtoHitKind," + NL
           + T + T + "       Move->ProtoHitInMps, Move->ProtoHitIntoMps, Move->bProtoHitBounced ? 1 : 0, Move->bProtoHitSpace ? 1 : 0, Move->SimSteps, Move->AckSeq, MapXY().X, MapXY().Y);",
           "跳ね返った %d Space %d step=%lld seq=%u x=%.2f y=%.2f 縁 %d 進む壁 %d\"), Gt, *NameTag, *GetName(), Move->ProtoHitSerial, Move->ProtoHitSerial - T9SeenHit, Move->ProtoHitKind," + NL
           + T + T + "       Move->ProtoHitInMps, Move->ProtoHitIntoMps, Move->bProtoHitBounced ? 1 : 0, Move->bProtoHitSpace ? 1 : 0, Move->SimSteps, Move->AckSeq, MapXY().X, MapXY().Y, Move->bProtoHitRim ? 1 : 0, Move->ProtoWaveBounces);   // 🔴 tune9 段 2: 縁で滑った・進む壁で跳ね返った回（後ろに足す = 前の読む道具の式のまま）")
if "#include \"Engine/OverlapResult.h\"" not in s:
    s = tp.rep(s, "#include \"Components/BoxComponent.h\"" + NL, "#include \"Components/BoxComponent.h\"" + NL + "#include \"Engine/OverlapResult.h\"   // 🔴 tune9 段 2: 他機の姿の壁の入り（FOverlapResult の完全型）" + NL)
tp.save("XGearCCPawn.cpp", s)

# ════ Skills.cpp（巡回する分身）════
s = tp.load("XGearCCSkills.cpp")
s = tp.rep(s, "static int32 GXGearCCDecoyTell = 0;" + NL,
           "static int32 GXGearCCDecoyTell = 0;" + NL
           + "// 🔴 tune9 段 2（Ric 2026-12-13 17:45・docs/78 §5z-36 の 3 (c)・R1）: 巡回する分身の進む強さ（型 1）。1 = 本体の今の意図（W・Space・Ctrl）に合わせる = 本体が手を離して牛歩の間は分身も牛歩（既定）/ 0 = 前（W の速さで走り続ける = 本物が読めた）" + NL
           + "static int32 GXGearCCDecoyIntent = 1, GXGearCCDecoyLog = 0;" + NL
           + "static FAutoConsoleVariableRef CVarXGearCCDecoyIntent(TEXT(\"xgear.CCDecoyIntent\"), GXGearCCDecoyIntent, TEXT(\"CC tune9 段 2（docs/78 §5z-36）: 巡回する分身の進む強さ（型 1・サーバーの決め）。1 = 本体の今の意図（W・Space・Ctrl）に合わせる（既定）/ 0 = 前（W の速さで走り続ける）\"));" + NL
           + "static FAutoConsoleVariableRef CVarXGearCCDecoyLog(TEXT(\"xgear.CCDecoyLog\"), GXGearCCDecoyLog, TEXT(\"CC tune9 段 2 の計器: 1 = 0.5 秒ごとに [CC-DECOY-SPD]（本体と分身の速さ・本体の入力）\"), ECVF_Cheat);" + NL)
s = tp.rep(s, "D->SetDrive(ThrP, FMath::Clamp(Dy / Tune::PatrolSteerFullDeg, -1.f, 1.f), false, Of->Move->bBoosting);",
           "if (Of->Move->MoveKind == 1 && GXGearCCDecoyIntent != 0)" + NL
           + T + T + "{" + NL
           + T + T + T + "// 🔴 tune9 段 2（docs/78 §5z-36 の 3 (c)・R1）: 型 1 = 本体の今の意図に合わせる（本体が W も Space も押していない = 牛歩・Ctrl = ブレーキ）。向きは分身の巡回のまま" + NL
           + T + T + T + "const bool bGo = Of->Move->Throttle > 0.05f || Of->Move->bBoosting;" + NL
           + T + T + T + "D->SetDrive(bGo ? ThrP : 0.f, FMath::Clamp(Dy / Tune::PatrolSteerFullDeg, -1.f, 1.f), Of->Move->bBrake, Of->Move->bBoosting);" + NL
           + T + T + "}" + NL
           + T + T + "else" + NL
           + T + T + "{" + NL
           + T + T + "D->SetDrive(ThrP, FMath::Clamp(Dy / Tune::PatrolSteerFullDeg, -1.f, 1.f), false, Of->Move->bBoosting);" + NL
           + T + T + "}")
s = tp.rep(s, "TunePatrolM += double(FMath::Abs(D->Move->FwdSpeedMps) * Dt);" + NL,
           "TunePatrolM += double(FMath::Abs(D->Move->FwdSpeedMps) * Dt);" + NL
           + "#if !UE_BUILD_SHIPPING" + NL
           + T + T + "if (GXGearCCDecoyLog != 0)   // 🔴 tune9 段 2 の計器（診断だけ）: 本体と分身の速さ = 見分けがつくか" + NL
           + T + T + "{" + NL
           + T + T + T + "static TMap<TWeakObjectPtr<AXGearCCPawn>, double> LogAt;" + NL
           + T + T + T + "const double Tn = GetWorld()->GetTimeSeconds();" + NL
           + T + T + T + "double& La = LogAt.FindOrAdd(D);" + NL
           + T + T + T + "if (Tn - La >= 0.5 || Tn < La)" + NL
           + T + T + T + "{" + NL
           + T + T + T + T + "La = Tn;" + NL
           + T + T + T + T + "const AXGearCCGameState* GSd = AXGearCCGameState::Get(GetWorld());" + NL
           + T + T + T + T + "UE_LOG(LogTemp, Warning, TEXT(\"[CC-DECOY-SPD] gt=%.2f %s 本体 %.2f m/s（W %.2f・Space %d・Ctrl %d）分身 %s %.2f m/s（型 %d・口 %d）\"), GSd ? GSd->Elapsed() : 0.f, *Of->NameTag, Of->Move->FwdSpeedMps, Of->Move->Throttle, Of->Move->bBoosting ? 1 : 0, Of->Move->bBrake ? 1 : 0," + NL
           + T + T + T + T + "       *D->GetName(), D->Move->FwdSpeedMps, int32(Of->Move->MoveKind), GXGearCCDecoyIntent);" + NL
           + T + T + T + "}" + NL
           + T + T + "}" + NL
           + "#endif" + NL)
tp.save("XGearCCSkills.cpp", s)

# ════ Bot（跳ね返りの後の舵・詰まり）════
s = tp.load("XGearCCBot.h")
s = tp.rep(s, "		float RespawnIn = -1.f;                 // 倒れている間 = 復帰までの秒" + NL,
           "		bool bK1Guide = false;                  // 🔴 tune9 段 2（docs/78 §5z-36 の 3 (d)）: 型 1 の跳ね返りの後の舵を使う（xgear.CCBotK1Guide 1 かつ 型 1）" + NL
           + "		int32 Bounces = 0;                      //    跳ね返った回数（運動の計器）" + NL
           + "		FVector2D BounceN = FVector2D::ZeroVector;   // 最後の跳ね返りの面の向き（盤面の向き = 自由な側）" + NL
           + "		float RespawnIn = -1.f;                 // 倒れている間 = 復帰までの秒" + NL)
s = tp.rep(s, "		float IdleSec = 0.f, AliveSec = 0.f, DistM = 0.f, BlockedSec = 0.f;" + NL,
           "		float IdleSec = 0.f, AliveSec = 0.f, DistM = 0.f, BlockedSec = 0.f;" + NL
           + "		// 🔴 tune9 段 2（docs/78 §5z-36 の 3 (d)）: 型 1 の跳ね返りの後の舵（覚え）と計器（舵を切った回・詰まり）" + NL
           + "		int32 K1BounceSeen = -1, K1JamRun = 0, K1JamN = 0, K1GuideN = 0;" + NL
           + "		float K1GuideT = 0.f, K1LastBounceClk = -100.f;" + NL
           + "		FVector2D K1GuideN2 = FVector2D::ZeroVector, K1LastBounceXY = FVector2D::ZeroVector;" + NL)
s = tp.rep(s, "	void Think(const FView& V, const FNav* Nav, const FParams& P, FBrainMem& M, float Dt, FCmd& Out);",
           "	void Think(const FView& V, const FNav* Nav, const FParams& P, FBrainMem& M, float Dt, FCmd& Out);" + NL
           + "	bool K1GuideOn();   // 🔴 tune9 段 2: xgear.CCBotK1Guide（XGearCCBots.cpp）")
tp.save("XGearCCBot.h", s)

s = tp.load("XGearCCBotEye.cpp")
s = tp.rep(s, "		Out.FlyEn = M->FlyEN;" + NL,
           "		Out.FlyEn = M->FlyEN;" + NL
           + "		Out.bK1Guide = (M->MoveKind == 1) && XGearCCBot::K1GuideOn();   // 🔴 tune9 段 2（docs/78 §5z-36 の 3 (d)）" + NL
           + "		Out.Bounces = M->ProtoBounces;" + NL
           + "		Out.BounceN = FVector2D(M->ProtoLastBounceNrm.X, -M->ProtoLastBounceNrm.Y);   // 世界 → 盤面（y を返す）" + NL)
tp.save("XGearCCBotEye.cpp", s)

s = tp.load("XGearCCBotBrain.cpp")
s = tp.rep(s, "	// 点のまわりを回る（輪の節が無い盤面の予備）" + NL,
           "	// 🔴 tune9 段 2（Ric 2026-12-13 17:45・docs/78 §5z-36 の 3 (d)）: 型 1 の壁は跳ね返す = 型 0 の「擦って進む」が無い（同じ種の試合で、コアの中の遮蔽の斜めの面の前を" + NL
           + "	//    行ったり来たりする詰まり 18 回 / 490 秒）。跳ね返った後 0.9 秒は、行きたい向きから壁へ向かう成分を除いた向き（壁に沿う）へ舵を切り、ブーストしない。" + NL
           + "	//    同じ所（前の跳ね返りから 5 m の内・6 秒の内）で 3 回目の跳ね返り = 詰まり → 0.6 秒後退して道を取り直す（前の「動けない」と同じ逃げ方）。型 0 は呼ばない" + NL
           + "	FORCENOINLINE void K1Guide(const FSelf& Me, FBrainMem& M, float Dt, const FVector2D& To, FCmd& Out)" + NL
           + "	{" + NL
           + "		if (Me.Bounces != M.K1BounceSeen)" + NL
           + "		{" + NL
           + "			const bool bFirst = M.K1BounceSeen < 0;" + NL
           + "			M.K1BounceSeen = Me.Bounces;" + NL
           + "			if (!bFirst)" + NL
           + "			{" + NL
           + "				M.K1GuideT = 0.9f; M.K1GuideN2 = Me.BounceN.GetSafeNormal(); ++M.K1GuideN;" + NL
           + "				const bool bSame = (M.Clock - M.K1LastBounceClk) <= 6.f && FVector2D::Distance(Me.Pos, M.K1LastBounceXY) <= 5.f;" + NL
           + "				M.K1JamRun = bSame ? M.K1JamRun + 1 : 1;" + NL
           + "				M.K1LastBounceClk = M.Clock; M.K1LastBounceXY = Me.Pos;" + NL
           + "				if (M.K1JamRun >= 3) { M.K1JamRun = 0; ++M.K1JamN; M.ReverseT = 0.6f; M.bHasGoal = false; M.K1GuideT = 0.f; }" + NL
           + "			}" + NL
           + "		}" + NL
           + "		if (M.K1GuideT <= 0.f || M.ReverseT > 0.f) { return; }" + NL
           + "		M.K1GuideT -= Dt;" + NL
           + "		FVector2D Dir = To - Me.Pos;" + NL
           + "		if (Dir.SizeSquared() < 0.01f || M.K1GuideN2.IsNearlyZero()) { return; }" + NL
           + "		Dir.Normalize();" + NL
           + "		const float In = float(FVector2D::DotProduct(Dir, M.K1GuideN2));" + NL
           + "		if (In < 0.f) { Dir -= M.K1GuideN2 * In; }" + NL
           + "		if (Dir.SizeSquared() < 0.04f) { Dir = FVector2D(-M.K1GuideN2.Y, M.K1GuideN2.X); }   // まっすぐ壁へ = 面に沿う向き" + NL
           + "		float ErrG = 0.f;" + NL
           + "		DriveTo(Me, Me.Pos + Dir.GetSafeNormal() * 8.f, Out, ErrG);" + NL
           + "		Out.Throttle = FMath::Min(Out.Throttle, 0.7f);" + NL
           + "		Out.bBoost = false;" + NL
           + "	}" + NL + NL
           + "	// 点のまわりを回る（輪の節が無い盤面の予備）" + NL)
s = tp.rep(s, "	// ---- 動けない: 進みたいのに 2 秒 1 m/s 未満 = 1 秒 後退して舵を逆へ → 道を取り直す ----" + NL,
           "	if (Me.bK1Guide && !bHold && !Me.bStunned && !Me.bDropping && !Me.bAir) { K1Guide(Me, M, Dt, bLocal ? LocalTo : M.LastTo, Out); }   // 🔴 tune9 段 2: 型 1 の跳ね返りの後の舵（型 0 は通らない）" + NL
           + "	// ---- 動けない: 進みたいのに 2 秒 1 m/s 未満 = 1 秒 後退して舵を逆へ → 道を取り直す ----" + NL)
tp.save("XGearCCBotBrain.cpp", s)

s = tp.load("XGearCCBots.cpp")
s = tp.rep(s, "static int32 GXGearCCBotPatrolDir = 1;" + NL,
           "// 🔴 tune9 段 2（Ric 2026-12-13 17:45・docs/78 §5z-36 の 3 (d)）: bot の型 1 の跳ね返りの後の舵と詰まりの逃げ（XGearCCBotBrain.cpp K1Guide）。1 = 使う（既定）/ 0 = 前" + NL
           + "static int32 GXGearCCBotK1Guide = 1;" + NL
           + "static FAutoConsoleVariableRef CVarXGearCCBotK1Guide(TEXT(\"xgear.CCBotK1Guide\"), GXGearCCBotK1Guide, TEXT(\"CC tune9 段 2（docs/78 §5z-36）: bot の型 1 の跳ね返りの後 0.9 秒は壁に沿う向きへ舵・同じ所で 3 回目の跳ね返り = 少し後退して道を取り直す。1 = 既定 / 0 = 前\"));" + NL
           + "bool XGearCCBot::K1GuideOn() { return GXGearCCBotK1Guide != 0; }" + NL
           + "static int32 GXGearCCBotPatrolDir = 1;" + NL)
s = tp.rep(s, "	UE_LOG(LogTemp, Warning, TEXT(\"[CC-BOT-EYE] 公平の計器: 分身が見えていた機会 %lld",
           "	{" + NL
           + "		// 🔴 tune9 段 2（docs/78 §5z-36 の 3 (d)）の計器: bot ごとの 跳ね返りの後に舵を切った回 / 詰まり（同じ所で 3 回目）= 結果の行（同じ種の比べの行）とは別の行" + NL
           + "		FString K1;" + NL
           + "		int32 KG = 0, KJ = 0;" + NL
           + "		for (const FBot& B : Bots) { if (const AXGearCCPawn* P = B.P.Get()) { K1 += FString::Printf(TEXT(\" %s=%d/%d\"), *P->NameTag, B.Mem.K1GuideN, B.Mem.K1JamN); KG += B.Mem.K1GuideN; KJ += B.Mem.K1JamN; } }" + NL
           + "		UE_LOG(LogTemp, Warning, TEXT(\"[CC-BOT-K1] 試合の終わり: 跳ね返りの後の舵 %d 回・詰まり %d 回（xgear.CCBotK1Guide %d）｜%s\"), KG, KJ, GXGearCCBotK1Guide, *K1);" + NL
           + "	}" + NL
           + "	UE_LOG(LogTemp, Warning, TEXT(\"[CC-BOT-EYE] 公平の計器: 分身が見えていた機会 %lld")
tp.save("XGearCCBots.cpp", s)

tp.commit()
