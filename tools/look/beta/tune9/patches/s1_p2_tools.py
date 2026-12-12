# -*- coding: utf-8 -*-
# tune9 段 1（Ric 2026-12-13 08:05）: 測る道具 4 つ（REPORT_tune9 §4 の ①〜④）+ 直線の測り + 他機の見えの行。診断だけ = 運動の式・状態・網の欄は変えない。
#   ① サーバーのコンソールの口（口〔RPC〕にしない・出荷の版に無い）: xgear.CCNetPlace（決めた刻みで置き直す）・xgear.CCNetWrap（速度を残す踏み車）
#   ② 刻みごとの速さの行 [CC-SPD]（サーバーの遠くの機体・自機の予測・台本の機体）+ 当たりと跳ね返りの行 [CC-HIT] / [CC-BOUNCE]（サーバー・スタンドアロン）
#   ③ クライアントの台本 xgear.CCScript 41（刻みの番号だけで決まる入力 = 置き直しと同じ番号）
#   ④ 照合（Rep = 0）の速さの差 [CC-NETV]（クライアント）
#   直線 = xgear.CCStraightProbe（UE の当たりで箱を掃く）/ 他機の見え = [CC-PROXY]（クライアントが置いた他機の位置）
#   🔴 運動のファイルには「G」+「CC」で始まる名前を書かない（n3 の歯止め）・時刻を読まない（n3_move_reads_clock）
import os
import sys

sys.path.insert(0, os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "tune4", "patches")))
import tp  # noqa: E402

NL, T = tp.NL, tp.TAB

# ════ 運動（.h）════
s = tp.load("XGearCCMovement.h")
s = tp.ins_after(s, "bool ProtoBounce(const FVector& N2, float Into);", [
    "// 🔴 tune9 段 1 の測る道具（診断だけ = 状態の欄ではない・運動の式は読まない）",
    "int32 SpdLogEvery = 0;                               // ② > 0 = その刻みごとに [CC-SPD] を出す（機体が書く = サーバーの遠くの機体・自機の予測・台本の機体だけ・踏み直しの刻みは出さない）",
    "void LogSpdStep(uint32 Seq);",
    "FVector ProtoLastBouncePos = FVector::ZeroVector;    // 最後の跳ね返りの位置（船体の中心・世界 cm）と面の向き（自由な側へ）= 他機の見えの測り",
    "FVector2D ProtoLastBounceNrm = FVector2D::ZeroVector;",
    "int64 NetV0N = 0, NetV0Over = 0;                    // ④ 照合（Rep = 0 = 番号のときの姿）の回数・速さの差が 0.05 m/s を越えた回数",
    "double NetV0Sum = 0.0;",
    "float NetV0Max = 0.f, NetV0WinMax = 0.f;             // 速さの差の最大 m/s（累計・窓）",
])
tp.save("XGearCCMovement.h", s)

# ════ 運動（.cpp）════
s = tp.load("XGearCCMovement.cpp")
# ② 刻みごとの速さ（実の刻みだけ = 踏み直しの刻みは通らない所）
s = tp.rep(s, T + T + T + "WaveStepBack = 0;" + NL + T + T + T + "++SimSteps;" + NL + T + T + T + "if (NetMode == ECCNetMode::ClientOwn)" + NL,
           T + T + T + "WaveStepBack = 0;" + NL + T + T + T + "++SimSteps;" + NL
           + T + T + T + "if (SpdLogEvery > 0 && (SimSteps % SpdLogEvery) == 0) { LogSpdStep((NetMode == ECCNetMode::ClientOwn) ? NetIn.Seq : ((NetMode == ECCNetMode::ServerRemote) ? AckSeq : uint32(FMath::Max<int64>(0, SimSteps - ScriptStep0)))); }   // 🔴 tune9 段 1 の道具 ②（診断だけ）" + NL
           + T + T + T + "if (NetMode == ECCNetMode::ClientOwn)" + NL)
# 台本 41 は 105 秒（12600 刻み）まで
s = tp.rep(s, "if (Rel >= 7200) { bScript = false; ApplyInput(FCCInput()); }",
           "if (Rel >= ((XGearCCSimStat::ScriptMode() >= 40) ? 12600 : 7200)) { bScript = false; ApplyInput(FCCInput()); }   /* 🔴 tune9 段 1: 台本 41 = 105 秒 */")
# ③ 台本 41
s = tp.rep(s, T + T + "if (RelStep < 6000 && (RelStep % 600) >= 540) { In.Throttle = 0.3f; }" + NL + T + "}" + NL + T + "return In;" + NL,
           T + T + "if (RelStep < 6000 && (RelStep % 600) >= 540) { In.Throttle = 0.3f; }" + NL + T + "}" + NL
           + T + "if (XGearCCSimStat::ScriptMode() == 41)" + NL + T + "{" + NL
           + T + T + "// 🔴 tune9 段 1 の道具 ③（網の試合の走行の測り）: 刻みの番号だけで決まる入力。置き直しはサーバーの道具 ①（xgear.CCNetPlace）が同じ番号の表で行う" + NL
           + T + T + "//   0〜599 = ブレーキ（置き直しの窓）/ 600〜2039 = Space だけ 12 秒（止まった所から加速 → 保つ）/ 2040〜2279 = ブレーキ" + NL
           + T + T + "//   2280 + 840 k（k = 0〜11 = 場面）: +0〜119 = ブレーキ（置き直しの窓）/ +120〜743 = キー 5.2 秒（k が偶数 = Space・奇数 = W）/ +744〜839 = ブレーキ" + NL
           + T + T + "FCCInput S;" + NL
           + T + T + "S.bBrake = true;" + NL
           + T + T + "if (RelStep >= 600 && RelStep < 2040) { S.bBrake = false; S.bBoost = true; }" + NL
           + T + T + "else if (RelStep >= 2280 && RelStep < 2280 + 840 * 12)" + NL
           + T + T + "{" + NL
           + T + T + T + "const int64 Kc = (RelStep - 2280) / 840, Oc = (RelStep - 2280) % 840;" + NL
           + T + T + T + "if (Oc >= 120 && Oc < 744) { S.bBrake = false; if ((Kc % 2) == 0) { S.bBoost = true; } else { S.Throttle = 1.f; } }" + NL
           + T + T + "}" + NL
           + T + T + "return S;" + NL
           + T + "}" + NL
           + T + "return In;" + NL)
# 他機の見えの測り: 最後の跳ね返りの位置と面の向き
s = tp.rep(s, T + "++ProtoBounces;" + NL + T + "++ProtoZoneBounces;" + NL,
           T + "++ProtoBounces;" + NL + T + "++ProtoZoneBounces;" + NL
           + T + "ProtoLastBouncePos = UpdatedComponent ? UpdatedComponent->GetComponentLocation() : FVector::ZeroVector; ProtoLastBounceNrm = FVector2D(Nx, Ny);   // 🔴 tune9 段 1（診断だけ）: 見えない壁 = 区画の外向き = 自由な側" + NL)
s = tp.rep(s, T + "++ProtoBounces;" + NL + T + "bProtoHitBounced = true;" + NL,
           T + "++ProtoBounces;" + NL + T + "bProtoHitBounced = true;" + NL
           + T + "ProtoLastBouncePos = UpdatedComponent ? UpdatedComponent->GetComponentLocation() : FVector::ZeroVector; ProtoLastBounceNrm = FVector2D(N2.X, N2.Y);   // 🔴 tune9 段 1（診断だけ）: 当たった面の向き = 自由な側" + NL)
# ② の行の本体
s = tp.ins_before(s, "void UXGearCCMovement::StepOnce(float Dt)", [
    "// 🔴 tune9 段 1 の道具 ②（診断だけ）: 刻みごとの速さ。側 = S サーバーの遠くの機体 / C 自機の予測（実の刻み・踏み直しは出さない）/ L 台本の機体（スタンドアロン）。番号 = 使った入力の番号（台本の機体 = 台本の刻み）",
    "//   x・y = 盤面の m（世界の x ÷ 100・− y ÷ 100）。cap = 今の上限（型 1 の Space の刻み）・bn / rn = 窓の残りの刻み・bnc = 跳ね返った数・hit = 当たりの通し番号",
    "FORCENOINLINE void UXGearCCMovement::LogSpdStep(uint32 Seq)",
    "{",
    "\tif (!UpdatedComponent) { return; }",
    "\tconst FVector L = UpdatedComponent->GetComponentLocation();",
    "\tconst TCHAR* Side = (NetMode == ECCNetMode::ServerRemote) ? TEXT(\"S\") : ((NetMode == ECCNetMode::ClientOwn) ? TEXT(\"C\") : TEXT(\"L\"));",
    "\tUE_LOG(LogTemp, Warning, TEXT(\"[CC-SPD] %s %s step=%lld seq=%u v=%.4f vf=%.4f vr=%.4f thr=%.3f str=%.3f bst=%d brk=%d lock=%d boosting=%d up=%d bn=%d rn=%d bnc=%d hit=%d cap=%.3f x=%.3f y=%.3f yaw=%.3f k=%d fly=%d dash=%d\"),",
    "\t       Side, GetOwner() ? *GetOwner()->GetName() : TEXT(\"?\"), SimSteps, Seq, float(Velocity.Size2D()) / 100.f, FwdSpeedMps, SideSpeedMps, Throttle, Steer, bBoost ? 1 : 0, bBrake ? 1 : 0, bHeadingLock ? 1 : 0,",
    "\t       bBoosting ? 1 : 0, bProtoBoost ? 1 : 0, ProtoBounceN, ProtoReturnN, ProtoBounces, ProtoHitSerial, ProtoCapMps, float(L.X) / 100.f, float(-L.Y) / 100.f, float(UpdatedComponent->GetComponentRotation().Yaw), int32(MoveKind), bFlying ? 1 : 0, (DashT > 0.f) ? 1 : 0);",
    "}",
    "",
])
# ④ 照合（Rep = 0）の速さの差
s = tp.ins_after(s, "NetErrWinMaxCm = FMath::Max(NetErrWinMaxCm, PosErr);", [
    "if (S.Rep == 0)   // 🔴 tune9 段 1 の道具 ④（診断だけ）: 同じ番号の正解の速さと予測の速さの差（Rep = 0 = 番号のときの姿そのもの）",
    "{",
    "\tconst float Dv = float(FVector::Dist2D(Mine.Vel, S.Vel)) / 100.f;",
    "\t++NetV0N; NetV0Sum += double(Dv); NetV0Max = FMath::Max(NetV0Max, Dv); NetV0WinMax = FMath::Max(NetV0WinMax, Dv);",
    "\tif (Dv > 0.05f) { ++NetV0Over; }",
    "}",
])
tp.save("XGearCCMovement.cpp", s)

# ════ 機体 ════
s = tp.load("XGearCCPawn.h")
s = tp.ins_after(s, "int32 DetSerial = 0;", [
    "int32 T9SeenHit = 0, T9SeenBounce = 0;   // 🔴 tune9 段 1 の道具 ②（診断だけ）: [CC-HIT] / [CC-BOUNCE] を出した所までの通し番号",
])
tp.save("XGearCCPawn.h", s)
s = tp.load("XGearCCPawn.cpp")
s = tp.ins_after(s, "static int32 GXGearCCProtoMode = -1;", [
    "// 🔴 tune9 段 1 の測る道具（診断だけ・既定 0 = 出さない）",
    "static int32 GXGearCCSpdLog = 0, GXGearCCHitLog = 0, GXGearCCProxyLog = 0;",
    "static FAutoConsoleVariableRef CVarXGearCCSpdLog(TEXT(\"xgear.CCSpdLog\"), GXGearCCSpdLog, TEXT(\"CC tune9 道具 ②: N > 0 = N 刻みごとに [CC-SPD]（速さ・入力・窓・位置）を出す = サーバーの遠くの機体・自機の予測・台本の機体だけ（既定 0）\"));",
    "static FAutoConsoleVariableRef CVarXGearCCHitLog(TEXT(\"xgear.CCHitLog\"), GXGearCCHitLog, TEXT(\"CC tune9 道具 ②: 1 = 型 1 の当たり [CC-HIT] と跳ね返り [CC-BOUNCE] を出す（サーバー・スタンドアロン = 刻む全機体・既定 0）\"));",
    "static FAutoConsoleVariableRef CVarXGearCCProxyLog(TEXT(\"xgear.CCProxyLog\"), GXGearCCProxyLog, TEXT(\"CC tune9 他機の見えの測り: 1 = クライアントが置いた他機の位置を毎フレーム [CC-PROXY]（既定 0）\"));",
])
# Tick の頭（型を写した所）: ② の口を運動へ
s = tp.rep(s, T + T + "if (Move->bProto) { CCProtoFillTable(Move->Proto, RoleIdx); }" + NL + T + "}",
           T + T + "if (Move->bProto) { CCProtoFillTable(Move->Proto, RoleIdx); }" + NL
           + T + T + "Move->SpdLogEvery = (GXGearCCSpdLog > 0 && (Move->NetMode == UXGearCCMovement::ECCNetMode::ServerRemote || Move->NetMode == UXGearCCMovement::ECCNetMode::ClientOwn || Move->bScript)) ? GXGearCCSpdLog : 0;   // 🔴 tune9 段 1 の道具 ②" + NL
           + T + "}")
# 当たりと跳ね返りの行（サーバー・スタンドアロン = 刻む全機体）
s = tp.rep(s, T + "if (Move && RigSkillMask != 0)" + NL,
           "if (GXGearCCHitLog != 0 && Move && Move->MoveKind == 1 && HasAuthority() && Move->NetMode != UXGearCCMovement::ECCNetMode::ClientProxy)" + NL
           + "{" + NL
           + T + "// 🔴 tune9 段 1 の道具 ②（診断だけ）: 当たり（面へ 1 m/s より速い）と跳ね返り。gt = 試合の時刻（他機の見えの測りでクライアントの行と並べる）" + NL
           + T + "const AXGearCCGameState* GSh = AXGearCCGameState::Get(GetWorld());" + NL
           + T + "const float Gt = GSh ? GSh->Elapsed() : 0.f;" + NL
           + T + "if (Move->ProtoHitSerial != T9SeenHit)" + NL
           + T + "{" + NL
           + T + T + "UE_LOG(LogTemp, Warning, TEXT(\"[CC-HIT] gt=%.3f %s %s 通し %d（+%d）種類 %d 速さ %.2f 面へ %.2f 跳ね返った %d Space %d step=%lld seq=%u x=%.2f y=%.2f\"), Gt, *NameTag, *GetName(), Move->ProtoHitSerial, Move->ProtoHitSerial - T9SeenHit, Move->ProtoHitKind," + NL
           + T + T + "       Move->ProtoHitInMps, Move->ProtoHitIntoMps, Move->bProtoHitBounced ? 1 : 0, Move->bProtoHitSpace ? 1 : 0, Move->SimSteps, Move->AckSeq, MapXY().X, MapXY().Y);" + NL
           + T + T + "T9SeenHit = Move->ProtoHitSerial;" + NL
           + T + "}" + NL
           + T + "if (Move->ProtoBounces != T9SeenBounce)" + NL
           + T + "{" + NL
           + T + T + "const FVector Bp = Move->ProtoLastBouncePos;" + NL
           + T + T + "UE_LOG(LogTemp, Warning, TEXT(\"[CC-BOUNCE] gt=%.3f %s %s 回 %d（+%d）位置 x=%.3f y=%.3f 面 nx=%.3f ny=%.3f 戻る速さ %.2f step=%lld seq=%u\"), Gt, *NameTag, *GetName(), Move->ProtoBounces, Move->ProtoBounces - T9SeenBounce," + NL
           + T + T + "       float(Bp.X) / 100.f, float(-Bp.Y) / 100.f, Move->ProtoLastBounceNrm.X, -Move->ProtoLastBounceNrm.Y, Move->ProtoLastBounceMps, Move->SimSteps, Move->AckSeq);" + NL
           + T + T + "T9SeenBounce = Move->ProtoBounces;" + NL
           + T + "}" + NL
           + "}" + NL + T + "if (Move && RigSkillMask != 0)" + NL)
# 他機の見え: クライアントが置いた他機の位置
s = tp.rep(s, T + T + "Move->Velocity = V;" + NL + T + "}" + NL,
           T + T + "Move->Velocity = V;" + NL
           + T + T + "if (GXGearCCProxyLog != 0)   // 🔴 tune9 段 1（診断だけ）: 他機の見えの測り = 置いた位置（盤面の m）と試合の時刻" + NL
           + T + T + "{" + NL
           + T + T + T + "const AXGearCCGameState* GSp = AXGearCCGameState::Get(GetWorld());" + NL
           + T + T + T + "UE_LOG(LogTemp, Warning, TEXT(\"[CC-PROXY] gt=%.3f %s x=%.3f y=%.3f ex=%.3f up=%d\"), GSp ? GSp->Elapsed() : 0.f, *NameTag, float(P.X) / 100.f, float(-P.Y) / 100.f, float(FMath::Max(0.0, Tr - Last.RecvT)), (NetState.Flags & 1) != 0 ? 1 : 0);" + NL
           + T + T + "}" + NL
           + T + "}" + NL)
# ④ の行（クライアントの自機・5 秒ごと）
s = tp.ins_before(s, "UE_LOG(LogTemp, Warning, TEXT(\"[CC-NETQ] 自機 %s ｜ この窓", [
    "UE_LOG(LogTemp, Warning, TEXT(\"[CC-NETV] 自機 %s ｜ 照合（Rep 0）%lld 回 ｜ 速さの差 m/s: 最大 %.4f（この窓 %.4f）・平均 %.4f・0.05 を越えた %lld ｜ 走行の型 %d\"), *GetName(), Move->NetV0N, Move->NetV0Max, Move->NetV0WinMax,",
    "       Move->NetV0N > 0 ? Move->NetV0Sum / double(Move->NetV0N) : 0.0, Move->NetV0Over, int32(Move->MoveKind));   // 🔴 tune9 段 1 の道具 ④",
    "Move->NetV0WinMax = 0.f;",
])
s = tp.rep(s, "UE_LOG(LogTemp, Warning, TEXT(\"[CC-NET] 自機の台本を始める %s ｜ 予測の刻み %lld から\"), *GetName(), Move->NetOwnSteps);",
           "UE_LOG(LogTemp, Warning, TEXT(\"[CC-NET] 自機の台本を始める %s ｜ 予測の刻み %lld から・入力の番号 %u（台本の刻み 0 = 次の番号）\"), *GetName(), Move->NetOwnSteps, Move->InSeq);   // 🔴 tune9 段 1: 置き直しの番号の表と並べる")
tp.save("XGearCCPawn.cpp", s)

# ════ GameMode: 道具 ①（置き直し・踏み車）と直線の測り ════
s = tp.load("XGearCCGameMode.cpp")
s = tp.ins_after(s, "#include \"XGearCCPawn.h\"", [
    "#include \"Components/BoxComponent.h\"   // 🔴 tune9 段 1: 直線の測り（船体の箱で掃く）",
])
s = tp.ins_before(s, "void AXGearCCGameMode::BeginPlay()", [
    "#if !UE_BUILD_SHIPPING",
    "// ════ 🔴 tune9 段 1 の測る道具 ①（REPORT_tune9 §4・監査 e-8 = 口〔RPC〕にしない・サーバーのコンソールの口・出荷の版に無い）════",
    "//   xgear.CCNetPlace \"r:x:y:向き[:z];…\" = 刻み r で機体を盤面の (x, y) 向きへ置き直す（z = 層のある所の床の高さ m）。各機体に 1 回ずつ・置き直し = 番号が進む = クライアントは正解へ跳ぶ",
    "//     r = サーバーの遠くの機体 = 使った入力の番号 − xgear.CCNetPlaceS0（クライアントの台本の始まり ≒ 600）/ 台本の機体（スタンドアロン）= 台本の刻み",
    "//   xgear.CCNetWrap \"r0:r1:y0:y1\" = 刻み r0〜r1 の間、盤面の y が y1 を越えたら y0 へ戻す（速度と向きはそのまま・番号が進む = クライアントは正解へ跳ぶ）",
    "static TAutoConsoleVariable<FString> CVarXGearCCNetPlace(TEXT(\"xgear.CCNetPlace\"), TEXT(\"\"), TEXT(\"CC tune9 道具 ①（サーバー）: r:x:y:向き[:z];… = 刻み r で置き直す（遠くの機体 = 入力の番号 − xgear.CCNetPlaceS0 / 台本の機体 = 台本の刻み）\"));",
    "static int32 GXGearCCNetPlaceS0 = 600;",
    "static FAutoConsoleVariableRef CVarXGearCCNetPlaceS0(TEXT(\"xgear.CCNetPlaceS0\"), GXGearCCNetPlaceS0, TEXT(\"CC tune9 道具 ①: 遠くの機体の刻み = 使った入力の番号 − これ（クライアントの台本が始まる番号 ≒ 600）\"));",
    "static TAutoConsoleVariable<FString> CVarXGearCCNetWrap(TEXT(\"xgear.CCNetWrap\"), TEXT(\"\"), TEXT(\"CC tune9 道具 ①（サーバー）: r0:r1:y0:y1 = 刻み r0〜r1 の間、盤面の y が y1 を越えたら y0 へ戻す（速度はそのまま）\"));",
    "static void XGearCCNetToolTick(UWorld* W)",
    "{",
    "\tconst FString Pl = CVarXGearCCNetPlace.GetValueOnGameThread(), Wr = CVarXGearCCNetWrap.GetValueOnGameThread();",
    "\tif (!W || (Pl.IsEmpty() && Wr.IsEmpty()) || W->GetNetMode() == NM_Client) { return; }",
    "\tstruct FPl { int64 R = 0; FVector2D P = FVector2D::ZeroVector; float Yaw = 0.f; float Z = 0.f; bool bZ = false; };",
    "\tTArray<FPl> Pls;",
    "\t{",
    "\t\tTArray<FString> Items; Pl.ParseIntoArray(Items, TEXT(\";\"), true);",
    "\t\tfor (const FString& It1 : Items)",
    "\t\t{",
    "\t\t\tTArray<FString> F; It1.ParseIntoArray(F, TEXT(\":\"), true);",
    "\t\t\tif (F.Num() < 4) { continue; }",
    "\t\t\tFPl P; P.R = FCString::Atoi64(*F[0]); P.P = FVector2D(FCString::Atof(*F[1]), FCString::Atof(*F[2])); P.Yaw = FCString::Atof(*F[3]);",
    "\t\t\tif (F.Num() >= 5) { P.Z = FCString::Atof(*F[4]); P.bZ = true; }",
    "\t\t\tPls.Add(P);",
    "\t\t}",
    "\t}",
    "\tTArray<FString> Wf; Wr.ParseIntoArray(Wf, TEXT(\":\"), true);",
    "\tconst bool bWrap = Wf.Num() >= 4;",
    "\tconst int64 Wr0 = bWrap ? FCString::Atoi64(*Wf[0]) : 0, Wr1 = bWrap ? FCString::Atoi64(*Wf[1]) : 0;",
    "\tconst float Wy0 = bWrap ? FCString::Atof(*Wf[2]) : 0.f, Wy1 = bWrap ? FCString::Atof(*Wf[3]) : 0.f;",
    "\tstatic TMap<TWeakObjectPtr<AXGearCCPawn>, int32> Next;",
    "\tfor (TActorIterator<AXGearCCPawn> It(W); It; ++It)",
    "\t{",
    "\t\tAXGearCCPawn* P = *It;",
    "\t\tif (!P->Move || P->bIsDecoy) { continue; }",
    "\t\tint64 R = -1;",
    "\t\tif (P->Move->NetMode == UXGearCCMovement::ECCNetMode::ServerRemote) { R = int64(P->Move->AckSeq) - GXGearCCNetPlaceS0; }",
    "\t\telse if (P->Move->bScript) { R = P->Move->SimSteps - P->Move->ScriptStep0; }",
    "\t\tif (R < 0) { continue; }",
    "\t\tint32& K = Next.FindOrAdd(P);",
    "\t\twhile (K < Pls.Num() && R >= Pls[K].R)",
    "\t\t{",
    "\t\t\tconst FPl& Q = Pls[K];",
    "\t\t\tif (Q.bZ) { P->PlaceAtLevel(Q.P, Q.Yaw, Q.Z); } else { P->PlaceAt(Q.P, Q.Yaw); }",
    "\t\t\tUE_LOG(LogTemp, Warning, TEXT(\"[CC-NETPLACE] %s %s 刻み %lld（表 %lld・%d 番目）→ (%.1f, %.1f) 向き %.0f°%s ｜ 番号 %u・置き直しの番号 %d\"), *P->NameTag, *P->GetName(), R, Q.R, K, Q.P.X, Q.P.Y, Q.Yaw,",
    "\t\t\t       Q.bZ ? *FString::Printf(TEXT(\"・床 %.1f m\"), Q.Z) : TEXT(\"\"), P->Move->AckSeq, int32(P->Move->PlaceSerial));",
    "\t\t\t++K;",
    "\t\t}",
    "\t\tif (bWrap && R >= Wr0 && R < Wr1 && Wy1 > Wy0 && P->MapXY().Y > Wy1)",
    "\t\t{",
    "\t\t\tP->SetActorLocation(P->GetActorLocation() + FVector(0.f, (Wy1 - Wy0) * 100.f, 0.f), false, nullptr, ETeleportType::TeleportPhysics);   // 盤面の +y = 世界の −Y",
    "\t\t\t++P->Move->PlaceSerial;   // クライアントは正解へ跳ぶ（控えの入力を正解の姿から踏み直す = SnapToNet）",
    "\t\t\tUE_LOG(LogTemp, Warning, TEXT(\"[CC-NETWRAP] %s 刻み %lld 速さ %.3f m/s → y %.1f（番号 %u・置き直しの番号 %d）\"), *P->NameTag, R, float(P->Move->Velocity.Size2D()) / 100.f, P->MapXY().Y, P->Move->AckSeq, int32(P->Move->PlaceSerial));",
    "\t\t}",
    "\t}",
    "}",
    "// 🔴 tune9 段 1（REPORT_tune9 §4 の判断できない 1 つ）: 盤面の最長の直線 = 自機の船体の箱を、格子の点から 72 の向きへ掃く（当たり = 船体と同じ応答・機体は除く）→ 上位を床の続き（2 m ごと・±0.5 m）で切る",
    "//   xgear.CCStraightProbe [格子 m = 8] [長さの上限 m = 320]。スタンドアロンで 1 回（重い = 数秒〜数十秒）",
    "static FAutoConsoleCommandWithWorldAndArgs CmdXGearCCStraightProbe(TEXT(\"xgear.CCStraightProbe\"), TEXT(\"CC tune9: 盤面の最長の直線（船体の箱で掃く・床の続きで切る）= [CC-STRAIGHT]\"),",
    "\tFConsoleCommandWithWorldAndArgsDelegate::CreateLambda([](const TArray<FString>& A, UWorld* W)",
    "\t{",
    "\t\tconst float Grid = A.IsValidIndex(0) ? FMath::Max(2.f, FCString::Atof(*A[0])) : 8.f;",
    "\t\tconst float MaxM = A.IsValidIndex(1) ? FMath::Clamp(FCString::Atof(*A[1]), 20.f, 600.f) : 320.f;",
    "\t\tAPlayerController* PC = W ? W->GetFirstPlayerController() : nullptr;",
    "\t\tAXGearCCPawn* Me = PC ? Cast<AXGearCCPawn>(PC->GetPawn()) : nullptr;",
    "\t\tconst UXGearCCBoard* Bd = UXGearCCBoard::Get(W);",
    "\t\tif (!Me || !Me->Hull || !Bd || !Me->Move) { UE_LOG(LogTemp, Error, TEXT(\"[CC-STRAIGHT] 🔴 自機・船体・盤面が無い\")); return; }",
    "\t\tconst double T0 = FPlatformTime::Seconds();",
    "\t\tconst bool bWalk = Bd->WalkMin.X < Bd->WalkMax.X && Bd->WalkMin.Y < Bd->WalkMax.Y;",
    "\t\tconst FVector2D Bmin = bWalk ? Bd->WalkMin : Bd->BoundsMin, Bmax = bWalk ? Bd->WalkMax : Bd->BoundsMax;",
    "\t\tconst FVector Ext = Me->Hull->GetScaledBoxExtent();",
    "\t\tconst float HoverZ = Me->Move->HoverCm() + Ext.Z + 2.f;",
    "\t\tFCollisionQueryParams QP(SCENE_QUERY_STAT(CCStraightProbe), false);",
    "\t\tfor (TActorIterator<AXGearCCPawn> It(W); It; ++It) { QP.AddIgnoredActor(*It); }",
    "\t\tconst FCollisionResponseParams RP(Me->Hull->GetCollisionResponseToChannels());",
    "\t\tconst ECollisionChannel Ch = Me->Hull->GetCollisionObjectType();",
    "\t\tconst float Z0 = float(Me->GetActorLocation().Z);",
    "\t\tauto FloorAt = [&](const FVector2D& M, float& OutZ) -> bool",
    "\t\t{",
    "\t\t\tconst FVector P = UXGearCCBoard::MapToWorld(M, Z0);",
    "\t\t\tFHitResult H;",
    "\t\t\tif (!W->LineTraceSingleByChannel(H, FVector(P.X, P.Y, Z0 + 3000.0), FVector(P.X, P.Y, Z0 - 6000.0), Ch, QP, RP)) { return false; }",
    "\t\t\tif (H.ImpactNormal.Z < 0.95f) { return false; }",
    "\t\t\tOutZ = float(H.ImpactPoint.Z);",
    "\t\t\treturn true;",
    "\t\t};",
    "\t\tstruct FLn { float Len = 0.f; FVector2D S = FVector2D::ZeroVector; float Yaw = 0.f; float Z = 0.f; };",
    "\t\tTArray<FLn> All;",
    "\t\tint32 NStart = 0, NSweep = 0;",
    "\t\tfor (float X = Bmin.X; X <= Bmax.X; X += Grid)",
    "\t\t{",
    "\t\t\tfor (float Y = Bmin.Y; Y <= Bmax.Y; Y += Grid)",
    "\t\t\t{",
    "\t\t\t\tfloat Fz = 0.f;",
    "\t\t\t\tif (!FloorAt(FVector2D(X, Y), Fz)) { continue; }",
    "\t\t\t\t++NStart;",
    "\t\t\t\tconst FVector S0 = UXGearCCBoard::MapToWorld(FVector2D(X, Y), Fz + HoverZ);",
    "\t\t\t\tif (W->OverlapAnyTestByChannel(S0, FQuat::Identity, Ch, FCollisionShape::MakeBox(Ext * 0.98f), QP, RP)) { continue; }   // 始めの点が当たりの中",
    "\t\t\t\tfor (int32 k = 0; k < 72; ++k)",
    "\t\t\t\t{",
    "\t\t\t\t\tconst float MapYaw = 5.f * float(k);",
    "\t\t\t\t\tconst float WYaw = UXGearCCBoard::MapYawToWorld(MapYaw);",
    "\t\t\t\t\tconst FVector Dir = FRotator(0.f, WYaw, 0.f).Vector();",
    "\t\t\t\t\tFHitResult H;",
    "\t\t\t\t\t++NSweep;",
    "\t\t\t\t\tconst bool bHit = W->SweepSingleByChannel(H, S0, S0 + Dir * (MaxM * 100.f), FRotator(0.f, WYaw, 0.f).Quaternion(), Ch, FCollisionShape::MakeBox(Ext), QP, RP);",
    "\t\t\t\t\tconst float L = bHit ? float(H.Distance) / 100.f : MaxM;",
    "\t\t\t\t\tif (L >= 60.f) { FLn Ln; Ln.Len = L; Ln.S = FVector2D(X, Y); Ln.Yaw = MapYaw; Ln.Z = Fz; All.Add(Ln); }",
    "\t\t\t\t}",
    "\t\t\t}",
    "\t\t}",
    "\t\tAll.Sort([](const FLn& L1, const FLn& L2) { return L1.Len > L2.Len; });",
    "\t\t// 上位 200 本を床の続き（2 m ごと・始めの床から ±0.5 m・床の向き 0.95 以上）で切る",
    "\t\tTArray<FLn> Cut;",
    "\t\tfor (int32 i = 0; i < FMath::Min(200, All.Num()); ++i)",
    "\t\t{",
    "\t\t\tFLn Ln = All[i];",
    "\t\t\tconst FVector2D D2(FMath::Cos(FMath::DegreesToRadians(Ln.Yaw)), FMath::Sin(FMath::DegreesToRadians(Ln.Yaw)));",
    "\t\t\tfloat Ok = 0.f;",
    "\t\t\tfor (float d = 2.f; d <= Ln.Len; d += 2.f)",
    "\t\t\t{",
    "\t\t\t\tfloat Fz = 0.f;",
    "\t\t\t\tif (!FloorAt(Ln.S + D2 * d, Fz) || FMath::Abs(Fz - Ln.Z) > 50.f) { break; }",
    "\t\t\t\tOk = d;",
    "\t\t\t}",
    "\t\t\tLn.Len = Ok;",
    "\t\t\tCut.Add(Ln);",
    "\t\t}",
    "\t\tCut.Sort([](const FLn& L1, const FLn& L2) { return L1.Len > L2.Len; });",
    "\t\tUE_LOG(LogTemp, Warning, TEXT(\"[CC-STRAIGHT] 盤面 %s ｜ 格子 %.0f m・始めの点 %d・掃き %d・60 m 以上 %d 本 ｜ 船体 %.2f × %.2f × %.2f m・浮き %.2f m ｜ %.1f 秒\"),",
    "\t\t       *UXGearCCBoard::CCMapShort(W), Grid, NStart, NSweep, All.Num(), Ext.X / 50.f, Ext.Y / 50.f, Ext.Z / 50.f, HoverZ / 100.f, float(FPlatformTime::Seconds() - T0));",
    "\t\tint32 NOut = 0;",
    "\t\tfor (const FLn& Ln : Cut)",
    "\t\t{",
    "\t\t\tif (NOut >= 15) { break; }",
    "\t\t\t++NOut;",
    "\t\t\tUE_LOG(LogTemp, Warning, TEXT(\"[CC-STRAIGHT] %d: 長さ %.0f m（床の続き・当たりまで）｜ 始め (%.1f, %.1f) 向き %.0f° ｜ 床 %.2f m\"), NOut, Ln.Len, Ln.S.X, Ln.S.Y, Ln.Yaw, Ln.Z / 100.f);",
    "\t\t}",
    "\t\tUE_LOG(LogTemp, Warning, TEXT(\"[CC-STRAIGHT] 最長 = %.0f m（250 m の直線 %s）\"), Cut.Num() > 0 ? Cut[0].Len : 0.f, (Cut.Num() > 0 && Cut[0].Len >= 250.f) ? TEXT(\"在る\") : TEXT(\"無い\"));",
    "\t}));",
    "#endif",
    "",
])
s = tp.ins_before(s, "TickRig(DeltaSeconds);", [
    "#if !UE_BUILD_SHIPPING",
    "XGearCCNetToolTick(GetWorld());   // 🔴 tune9 段 1 の道具 ①（口が空なら何もしない）",
    "#endif",
])
tp.save("XGearCCGameMode.cpp", s)

tp.commit()
