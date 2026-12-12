# -*- coding: utf-8 -*-
# tune9 段 1（Ric 2026-12-13 08:05・docs/78 §5z-34 末尾・案 B）: 新しい走行を「運動の型 1」として足し、試合ごとにサーバーが型を決めて全員に配る。
#   既定 = 型 1（Ric の起動）。道具のラン（-XGearNoSavedSettings / -XGearSettingsFile=）は自動で型 0 = 今のゲートと基準をそのまま（チームの色の決め方と同じ見分け方）。
#   刻む機体は全部同じ型（人・bot・分身・台本・リグ）。型 1 の組 = コードの表をロールで引く（cvar を読まない = N-3）。
#   🔴 StepOnce の前の式には触らない（/fp:fast = 型 0 の道の字面を変えない）。新しい U の型（USTRUCT・UCLASS・UENUM・UFUNCTION）は足さない = 欄と口だけ。
#   🔴 運動のファイルには「G」+「CC」で始まる名前を書かない（台帳の歯止め n3_move_cvar_reads = 63 を数える正規表現に当たる）
import os
import sys

sys.path.insert(0, os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "tune4", "patches")))
import tp  # noqa: E402

NL, T = tp.NL, tp.TAB

# ════ GameState: 走行の型（全員・試合ごとに 1 回）════
s = tp.load("XGearCCGameState.h")
s = tp.ins_after(s, "UPROPERTY(Replicated) uint8 BlueTeam = 0;", [
    "UPROPERTY(Replicated) uint8 MoveKind = 255;            // 🔴 tune9 段 1（docs/78 §5z-34・案 B）: 走行の型 0 = 前の走行 / 1 = 新しい走行 / 255 = 未定（= 前の走行）。書くのはサーバーだけ（規則の Begin = 試合ごと・規則の無い世界は世界の時刻 1 秒）= 全員に同じ値",
])
tp.save("XGearCCGameState.h", s)
s = tp.load("XGearCCGameState.cpp")
s = tp.ins_after(s, "DOREPLIFETIME(AXGearCCGameState, BlueTeam);", [
    "DOREPLIFETIME(AXGearCCGameState, MoveKind);   // 🔴 tune9 段 1: 走行の型（全員・試合ごとに 1 回 = 1 バイト）",
])
tp.save("XGearCCGameState.cpp", s)

# ════ Cfg: サーバーの口 xgear.CCMoveKind ════
s = tp.load("XGearCCCfg.h")
s = tp.ins_after(s, "bool NetFirstHold();", [
    "int32 MoveKindWant(const TCHAR*& OutWhy);   // 🔴 tune9 段 1: 走行の型（xgear.CCMoveKind・−1 = 自動 = 1。道具のランは 0）= サーバーだけが読む（試合の始めに GameState::MoveKind へ）",
])
tp.save("XGearCCCfg.h", s)
s = tp.load("XGearCCCfg.cpp")
s = tp.ins_after(s, "bool NetFirstHold() { return GXGearCCNetFirstHold != 0; }", [
    "// 🔴 tune9 段 1（Ric 2026-12-13 08:05・docs/78 §5z-34・案 B）: 走行の型。−1 = 自動 = 1（新しい走行 = Ric の起動）。ただし道具のラン（-XGearNoSavedSettings か -XGearSettingsFile=）は 0",
    "//    = 今のゲートと基準を前の走行のまま回す（チームの色の決め方 XGearCCColorNoRoll と同じ見分け方）/ 0 = 前の走行 / 1 = 新しい走行。",
    "//    サーバーだけが読む = 規則の Begin（試合ごと）・規則の無い世界は世界の時刻 1 秒（-ExecCmds は最初のフレームの後に当たる = 0 秒では道具の指定を取りこぼす）",
    "static int32 GXGearCCMoveKind = -1;",
    "static FAutoConsoleVariableRef CVarXGearCCMoveKind(TEXT(\"xgear.CCMoveKind\"), GXGearCCMoveKind,",
    "\tTEXT(\"CC tune9 走行の型（サーバーが試合の始めに読んで全員に配る）: −1 = 自動（既定）= 1 = 新しい走行〔Space = 止まった所から 2.0 秒で各ロールの最高速・保つ・Space なしでも跳ね返る〕。道具のラン〔-XGearNoSavedSettings / -XGearSettingsFile=〕は 0 / 0 = 前の走行 / 1 = 新しい走行。替えたら試合を始め直す（xgear.CCMatch 0 → 1 か、マップを開き直す）\"));",
    "int32 MoveKindWant(const TCHAR*& OutWhy)",
    "{",
    "\tif (GXGearCCMoveKind == 0 || GXGearCCMoveKind == 1) { OutWhy = (GXGearCCMoveKind == 1) ? TEXT(\"口 xgear.CCMoveKind 1\") : TEXT(\"口 xgear.CCMoveKind 0\"); return GXGearCCMoveKind; }",
    "\tFString P;",
    "\tconst bool bTool = FParse::Param(FCommandLine::Get(), TEXT(\"XGearNoSavedSettings\")) || FParse::Value(FCommandLine::Get(), TEXT(\"XGearSettingsFile=\"), P);",
    "\tOutWhy = bTool ? TEXT(\"自動 = 道具のラン = 前の走行（型 0）\") : TEXT(\"自動 = 新しい走行（型 1・既定）\");",
    "\treturn bTool ? 0 : 1;",
    "}",
])
tp.save("XGearCCCfg.cpp", s)

# ════ 規則: 試合ごとに型を決める（出撃の秒読み = 全機が動けない間）════
s = tp.load("XGearCCRules.cpp")
s = tp.ins_after(s, "GS->BridgeFallTime = -1.f;", [
    "{",
    "\t// 🔴 tune9 段 1（docs/78 §5z-34・案 B）: 走行の型 = 試合ごとにサーバーが決めて全員に配る（この後 SetFrozenAll(true) = 出撃の秒読みの間は全機が動けない = 替わった型で踏む刻みは出撃から）",
    "\tconst TCHAR* WhyK = TEXT(\"\");",
    "\tconst uint8 Kind = uint8(XGearCCCfg::MoveKindWant(WhyK));",
    "\tconst bool bChg = GS->MoveKind != Kind;",
    "\tGS->MoveKind = Kind;",
    "\tUE_LOG(LogTemp, Warning, TEXT(\"[CC-MOVEKIND] 走行の型 = %d（%s・試合の始め%s）\"), int32(Kind), WhyK, bChg ? TEXT(\"・替わった\") : TEXT(\"\"));",
    "}",
], rel=0)
tp.save("XGearCCRules.cpp", s)

# ════ GameMode: 規則の無い世界の型（世界の時刻 1 秒で 1 回）════
s = tp.load("XGearCCGameMode.cpp")
s = tp.ins_before(s, "TickRig(DeltaSeconds);", [
    "// 🔴 tune9 段 1: 規則（試合）の無い世界の走行の型 = 世界の時刻 1 秒で 1 回（-ExecCmds は最初のフレームの後に当たる）。試合が始まると規則が決め直す",
    "if (!Rules)",
    "{",
    "\tAXGearCCGameState* GSm = AXGearCCGameState::Get(GetWorld());",
    "\tif (GSm && GSm->MoveKind == 255 && GetWorld()->GetTimeSeconds() >= 1.0)",
    "\t{",
    "\t\tconst TCHAR* WhyM = TEXT(\"\");",
    "\t\tGSm->MoveKind = uint8(XGearCCCfg::MoveKindWant(WhyM));",
    "\t\tUE_LOG(LogTemp, Warning, TEXT(\"[CC-MOVEKIND] 走行の型 = %d（%s・規則の無い世界 = 世界の時刻 1 秒）\"), int32(GSm->MoveKind), WhyM);",
    "\t}",
    "}",
])
tp.save("XGearCCGameMode.cpp", s)

# ════ 運動（.h）: 型・窓の刻みの数・状態の一覧 ════
s = tp.load("XGearCCMovement.h")
s = tp.rep(s, "X(int32, ClkStep) X(int32, OwnStopClk) \\", "X(int32, ClkStep) X(int32, OwnStopClk) X(int32, ProtoBounceN) X(int32, ProtoReturnN) \\")
s = tp.rep(s, "X(bool, bAutoLand) X(bool, bFlyDesc) X(bool, bSilence) X(bool, bFlyGraced) \\", "X(bool, bAutoLand) X(bool, bFlyDesc) X(bool, bSilence) X(bool, bFlyGraced) X(bool, bProtoPrevLock) \\")
s = tp.ins_after(s, T + "bool bProto = false;", [
    "// 🔴 tune9 段 1（docs/78 §5z-34・案 B）: 走行の型（機体が毎フレーム GameState::MoveKind から写す = 世界に 1 つ・状態の欄ではない = bFlyTune と同じ）。",
    "//    1 = 新しい走行 = 刻む機体は全部（人・bot・分身・台本・リグ・網の役を問わず）試作の式で踏む。組 = 機体がコードの表から書く（運動は cvar を読まない）",
    "uint8 MoveKind = 0;",
])
s = tp.rep(s, "float ProtoBounceT = 0.f, ProtoReturnT = 0.f;       // 跳ね返りの後の窓・Shift を離した後の窓（残り秒）",
           "int32 ProtoBounceN = 0, ProtoReturnN = 0;           // 跳ね返りの後の窓・Shift を離した後の窓（残りの刻みの数）。🔴 tune9 段 1: 秒から刻みの数へ（状態の一覧と持ち主へ配る欄 = 丸めの食い違いが出ない = 監査 c）")
tp.save("XGearCCMovement.h", s)

# ════ 運動（.cpp）════
s = tp.load("XGearCCMovement.cpp")
# 門: 型 1 = 網の役・bot・台本を問わない
s = tp.rep(s, "DashT <= 0.f && NetMode == ECCNetMode::Local && !bBotIn && !bScript && FixedDt > 0.f;",
           "DashT <= 0.f && (MoveKind == 1 || (NetMode == ECCNetMode::Local && !bBotIn && !bScript)) && FixedDt > 0.f;   /* 🔴 tune9 段 1: 型 1 = 刻む機体は全部（N-14）・型 0 の口の試作 = 前のまま人の手元の機体だけ */")
# 地上の刻み: 計器の待ちを止める（型 1）・窓 = 刻みの数
s = tp.rep(s, T + "bBoostLock = false;" + NL + T + "BoostIdleT += Dt;" + NL,
           T + "bBoostLock = false;" + NL + T + "BoostIdleT = (MoveKind == 1) ? FMath::Min(BoostIdleT + Dt, FMath::Max(BoostIdleT, BoostRegenDelay)) : BoostIdleT + Dt;   // 🔴 tune9 段 1（監査 c）: 型 1 の地上 = 待ちを回復の待ちで止める（読む所は「≥ 待ち」だけ = 動きは同じ・変わらない間は送られない）" + NL)
s = tp.rep(s, T + "ProtoBounceT = FMath::Max(0.f, ProtoBounceT - Dt);" + NL + T + "ProtoReturnT = FMath::Max(0.f, ProtoReturnT - Dt);" + NL,
           T + "if (ProtoBounceN > 0) { --ProtoBounceN; }   // 🔴 tune9 段 1: 窓 = 刻みの数（秒の引き算の丸めを両側で持たない）" + NL + T + "if (ProtoReturnN > 0) { --ProtoReturnN; }" + NL)
s = tp.rep(s, "const bool bBounceWin = ProtoBounceT > 0.f;", "const bool bBounceWin = ProtoBounceN > 0;")
s = tp.rep(s, "if (ProtoReturnT > 0.f) { WK *= FMath::Clamp(P.ReturnK, 0.1f, 4.f); }", "if (ProtoReturnN > 0) { WK *= FMath::Clamp(P.ReturnK, 0.1f, 4.f); }")
s = tp.rep(s, "if (bProtoPrevLock && !bHeadingLock) { ProtoReturnT = 0.6f; }", "if (bProtoPrevLock && !bHeadingLock) { ProtoReturnN = FMath::RoundToInt(0.6f / FMath::Max(Dt, 0.001f)); }")
s = tp.rep(s, "ProtoBounceT = FMath::Max(0.f, Proto.BounceCutS);", "ProtoBounceN = FMath::Max(0, FMath::RoundToInt(Proto.BounceCutS / FMath::Max(FixedDt, 0.001f)));", cnt=2)
# 照合の土台: 窓 2 つと前の Shift（持ち主だけの欄）
s = tp.ins_after(s, "B.FlyBaseZCm = S.FlyBaseZ; B.FlyEN = S.FlyEN; B.FlyGraceT = S.FlyGraceT; B.LandXCm = S.LandX; B.LandYCm = S.LandY; B.FlyAutoT = S.FlyAutoT;", [
    "B.ProtoBounceN = int32(S.PBounceN); B.ProtoReturnN = int32(S.PReturnN); B.bProtoPrevLock = (S.Flags2 & 32) != 0;   // 🔴 tune9 段 1（N-4）: 型 1 の窓と前の Shift = 正解の値（型 0 では 0 のまま）",
])
tp.save("XGearCCMovement.cpp", s)

# ════ 網の欄（.h）: 窓 2 つ（刻みの数 uint8）= 持ち主だけ ════
s = tp.load("XGearCCNet.h")
s = tp.rep(s, T + "UPROPERTY() float PanOwnT = 0.f;  // 自分で置いた所を仮のパネルとして踏む残り" + NL + "};",
           T + "UPROPERTY() float PanOwnT = 0.f;  // 自分で置いた所を仮のパネルとして踏む残り" + NL
           + T + "UPROPERTY() uint8 PBounceN = 0;   // 🔴 tune9 段 1: 型 1 の跳ね返りの後の窓（刻みの数・持ち主だけ・窓の間だけ変わる）" + NL
           + T + "UPROPERTY() uint8 PReturnN = 0;   // 🔴 tune9 段 1: 型 1 の Shift を離した後の窓（刻みの数・持ち主だけ）。前の刻みの Shift = Flags2 の 32" + NL + "};", cnt=2)   # NetOwn と NetState（同じ行で終わる 2 つ）
tp.save("XGearCCNet.h", s)

# ════ 機体 ════
s = tp.load("XGearCCPawn.cpp")
# 型 1 の組 = コードの表だけ（cvar を読まない）
_FT = [
    "// 🔴 tune9 段 1（docs/78 §5z-34・案 B・N-3）: 型 1 の組 = コードの表だけ（cvar を読まない = サーバーとクライアントで同じ値）。ロール → 組 = 4 回目の既定（アサルト・ディフェンダー・オペレーター 11 / サポート 9 / ジャマー 10）",
    "//    = CCProtoFill の口が全部 既定のときと同じ値（docs/78 §5z-34: 2.0 秒で各ロールの最高速・保つ・周期なし・Space なしでも跳ね返る・見えない壁でも・戻る速さの上限なし・4 m/s より遅い当たりは前の応答・浮き 18 cm）",
    "int32 CCProtoSetTable(int32 Role) { return (Role == 2) ? 9 : ((Role == 4) ? 10 : 11); }",
    "void CCProtoFillTable(UXGearCCMovement::FProtoCfg& C, int32 RoleIdx)",
    "{",
    "\tconst FCCProtoSet& S = GCCProtoSets[CCProtoSetTable(RoleIdx)];",
    "\tC.IdleMps = S.Idle; C.NormK = S.NormK; C.AccK = S.AccK; C.ThrustMps2 = S.Thrust; C.BoostK = S.BoostK; C.SlideGrip = S.Slide;",
    "\tC.BrakeK = S.BrakeK; C.Bounce = S.Bounce; C.ReturnK = S.ReturnK; C.TurnK = S.TurnK; C.CoastMps2 = S.Coast;",
    "\tC.Assist = S.Assist; C.bBoostFx = true; C.BounceMinMps = 4.f;",
    "\tC.BoostMode = S.Mode; C.FbBaseK = S.FbBase; C.FbGain = S.FbGain; C.CapK = S.CapK; C.BounceMaxMps = S.BounceMax;",
    "\tC.BaseAccK = S.BaseAcc; C.PulseSec = S.PulseSec; C.PeriodSec = (S.Period > 0.f) ? S.Period : 2.4f;",
    "\tC.PulseK = 1.f; C.CruiseK = (S.Cruise > 0.f) ? S.Cruise : 0.88f; C.OverDecK = S.OverDec;",
    "\tC.bBounceAlways = S.BounceAlways != 0; C.bZoneBounce = S.ZoneBounce != 0; C.BoostFxMode = 1;",
    "\tC.RampSec = S.RampSec; C.bPulseOn = (S.PulseOff == 0);",
    "\tGCCProtoLiftCm = S.LiftCm;   // 見た目の浮き（4 回目の組 = 18 cm・全部の組で同じ）",
    "}",
]
_A = T + T + "GCCProtoLiftCm = Pick(GXGearCCProtoLift, S.LiftCm);" + NL + T + "}" + NL
s = tp.rep(s, _A, _A + NL.join((T + x) if x else x for x in _FT) + NL)   # CCProtoFill の閉じの後（無名の名前空間の中・出荷の版にも在る）
# 入力の読み: 型 1 = 新しい走行の読み（Ctrl = ブレーキ・牛歩は運動の中・飛行中は Space だけでも前へ）。cvar の試作は型 0 の時だけ
s = tp.rep(s, T + "const bool bProtoMe = CCProtoWanted(this);" + NL,
           T + "const bool bKind1 = Move && Move->MoveKind == 1;   // 🔴 tune9 段 1: 型 1 = 新しい走行の入力の読み（4 回目の試作と同じ = Ctrl = ブレーキ・B は読まない・牛歩は運動の中・飛行中は Space だけでも前へ）" + NL
           + T + "const bool bProtoMe = !bKind1 && CCProtoWanted(this);   // 型 0 の口の試作（xgear.CCProto・スタンドアロンの人の機体だけ = 前のまま）" + NL
           + T + "const bool bKeysNew = bKind1 || bProtoMe;" + NL)
s = tp.rep(s, "const bool bBr = bProtoMe ? (PC->IsInputKeyDown(EKeys::LeftControl)", "const bool bBr = bKeysNew ? (PC->IsInputKeyDown(EKeys::LeftControl)")
s = tp.rep(s, "if (!bProtoMe && FMath::IsNearlyZero(T) && !bBr && XGearCCCfg::IdleFwdOn())", "if (!bKeysNew && FMath::IsNearlyZero(T) && !bBr && XGearCCCfg::IdleFwdOn())")
s = tp.rep(s, "if (bProtoMe && Move && Move->bFlying && FMath::IsNearlyZero(T) && bBoostKey && !bBr) { T = 1.f; }", "if (bKeysNew && Move && Move->bFlying && FMath::IsNearlyZero(T) && bBoostKey && !bBr) { T = 1.f; }")
s = tp.rep(s, "if (Move) { Move->bProto = bProtoMe; if (bProtoMe) { CCProtoFill(Move->Proto, RoleIdx); } }", "if (Move && !bKind1) { Move->bProto = bProtoMe; if (bProtoMe) { CCProtoFill(Move->Proto, RoleIdx); } }")
# Tick の頭: 型を写す・型 1 = 全機が新しい走行
s = tp.rep(s, T + "if (Move) { Move->bProto = false; }   // 🔴 tune7 段 B: 試作の旗は、入力を読んだ人の機体だけが下の PollInput で立て直す（bot・分身・リグ・シェルの画面の間 = 偽のまま）",
           T + "if (Move)" + NL + T + "{" + NL
           + T + T + "// 🔴 tune9 段 1（docs/78 §5z-34・案 B・N-14）: 走行の型 = GameState::MoveKind（サーバーが試合ごとに決めて全員に配った値・255 = 未定 = 前の走行）。" + NL
           + T + T + "//    刻む機体は全部同じ型（人・bot・分身・台本・リグ・仮配置）= 型 1 の組はコードの表をロールで引く（N-3）。型 0 = 前のまま（試作の旗は下の PollInput が人の機体にだけ立てる）" + NL
           + T + T + "const AXGearCCGameState* GSk = AXGearCCGameState::Get(GetWorld());" + NL
           + T + T + "Move->MoveKind = (GSk && GSk->MoveKind == 1) ? 1 : 0;" + NL
           + T + T + "Move->bProto = (Move->MoveKind == 1);" + NL
           + T + T + "if (Move->bProto) { CCProtoFillTable(Move->Proto, RoleIdx); }" + NL
           + T + "}")
# 見た目の浮き: 型 1 は他機も（刻む機体 = 自分の Space・クライアントの他機 = 全員への姿の旗 1 = 点火中 = 型 1 の地上では Space）
s = tp.rep(s, T + "if (bMe || bProtoWas || ProtoLiftZ != 0.f) { TickProto(DeltaSeconds); }",
           T + "if (bMe || ((!Move || Move->MoveKind != 1) && (bProtoWas || ProtoLiftZ != 0.f))) { TickProto(DeltaSeconds); }" + NL
           + T + "if (!bMe && Move && Move->MoveKind == 1)" + NL + T + "{" + NL
           + T + T + "// 🔴 tune9 段 1（監査 a の足す事実・N-10）: 他機の見た目の浮き = 新しく配る物は無い（全員への姿の旗 1「点火中」= 型 1 の地上では Space で浮いている・旗 4 = 降下中は浮かせない）" + NL
           + T + T + "const bool bUp = (Move->NetMode == UXGearCCMovement::ECCNetMode::ClientProxy) ? ((NetState.Flags & 1) != 0 && (NetState.Flags & 4) == 0) : Move->bProtoBoost;" + NL
           + T + T + "const float LiftWant = bUp ? GCCProtoLiftCm : 0.f;" + NL
           + T + T + "ProtoLiftZ += (LiftWant - ProtoLiftZ) * (1.f - FMath::Exp(-DeltaSeconds * 6.f));" + NL
           + T + T + "if (FMath::Abs(ProtoLiftZ) < 0.01f && LiftWant == 0.f) { ProtoLiftZ = 0.f; }" + NL
           + T + "}")
# 測りの踏み車（手元）はスタンドアロンだけ（網の世界で手元だけ動かすと食い違う）
s = tp.rep(s, "if (IsLocallyControlled() && Move && Move->bProto && !GCCProtoWrap.IsEmpty())", "if (IsLocallyControlled() && Move && Move->bProto && !GCCProtoWrap.IsEmpty() && GetNetMode() == NM_Standalone)")
# 予測の門: 型が届くまで自機の予測を始めない（監査 e-1・途中参加もこの門）
s = tp.rep(s, "const bool bNetGate0 = bViewReady && ConfigSerial > 0 && bNetStateSeen;",
           "const AXGearCCGameState* GSg = AXGearCCGameState::Get(GetWorld());" + NL + T + T + T + T
           + "const bool bNetGate0 = bViewReady && ConfigSerial > 0 && bNetStateSeen && GSg && GSg->MoveKind != 255;   // 🔴 tune9 段 1（監査 e-1）: 走行の型が届いてから（途中参加もこの門）")
s = tp.rep(s, "UE_LOG(LogTemp, Warning, TEXT(\"[CC-NET] 自機の予測を始める %s ｜ 順の証人: 盤面の見え 済み・設定の版 %d・最初の姿 済み ｜ 位置 (%.1f, %.1f, %.1f) cm・役割 %s\"),",
           "UE_LOG(LogTemp, Warning, TEXT(\"[CC-NET] 自機の予測を始める %s ｜ 順の証人: 盤面の見え 済み・設定の版 %d・最初の姿 済み・走行の型 %d ｜ 位置 (%.1f, %.1f, %.1f) cm・役割 %s\"),")
s = tp.rep(s, "*GetName(), int32(ConfigSerial), NetState.Pos.X, NetState.Pos.Y, NetState.Pos.Z, Roles[FMath::Clamp(RoleIdx, 0, RoleCount() - 1)].Name);",
           "*GetName(), int32(ConfigSerial), int32(GSg->MoveKind), NetState.Pos.X, NetState.Pos.Y, NetState.Pos.Z, Roles[FMath::Clamp(RoleIdx, 0, RoleCount() - 1)].Name);")
# サーバー: 窓 2 つと前の Shift を書く → 配る形へ写す / クライアント: 受けた値を NetState へ
s = tp.rep(s, "(Move->bFlyDesc ? 8 : 0) | (Move->bSilence ? 16 : 0);" + NL,
           "(Move->bFlyDesc ? 8 : 0) | (Move->bSilence ? 16 : 0) | (Move->bProtoPrevLock ? 32 : 0);   // 🔴 tune9 段 1: 32 = 型 1 の前の刻みの Shift（持ち主だけ）" + NL)
s = tp.ins_after(s, "NetState.PanT = Move->PanT; NetState.PanCdT = (Move->PanCdT > 0.5f)", [
    "NetState.PBounceN = uint8(FMath::Clamp(Move->ProtoBounceN, 0, 255)); NetState.PReturnN = uint8(FMath::Clamp(Move->ProtoReturnN, 0, 255));   // 🔴 tune9 段 1（N-4）: 型 1 の窓（刻みの数・持ち主だけ）",
])
s = tp.rep(s, "NetOwn.PanT = NetState.PanT; NetOwn.PanCdT = NetState.PanCdT; NetOwn.PanOwnT = NetState.PanOwnT;",
           "NetOwn.PanT = NetState.PanT; NetOwn.PanCdT = NetState.PanCdT; NetOwn.PanOwnT = NetState.PanOwnT;" + NL + T + T + "NetOwn.PBounceN = NetState.PBounceN; NetOwn.PReturnN = NetState.PReturnN;   // 🔴 tune9 段 1")
s = tp.rep(s, "NetState.PanT = NetOwn.PanT; NetState.PanCdT = NetOwn.PanCdT; NetState.PanOwnT = NetOwn.PanOwnT;   // 🔴 docs/78 §5z-17",
           "NetState.PanT = NetOwn.PanT; NetState.PanCdT = NetOwn.PanCdT; NetState.PanOwnT = NetOwn.PanOwnT;   // 🔴 docs/78 §5z-17" + NL + T + "NetState.PBounceN = NetOwn.PBounceN; NetState.PReturnN = NetOwn.PReturnN;   // 🔴 tune9 段 1")
# 食い違いの証人: 型と組の数（両側で同じはず）・押し合いの口（監査 e-9）
s = tp.rep(s, "TEXT(\"xgear.CCRoleHullK\"), TEXT(\"xgear.CCAssaultHullK\"), TEXT(\"xgear.CCKitAsset\"), TEXT(\"xgear.CCCoreScale\"), TEXT(\"xgear.CCBridge\") };",
           "TEXT(\"xgear.CCRoleHullK\"), TEXT(\"xgear.CCAssaultHullK\"), TEXT(\"xgear.CCKitAsset\"), TEXT(\"xgear.CCCoreScale\"), TEXT(\"xgear.CCBridge\"), TEXT(\"xgear.CCPawnPush\") };   // 🔴 tune9 段 1（監査 e-9）: 押し合いの口")
s = tp.rep(s, "UE_LOG(LogTemp, Warning, TEXT(\"[CC-PARITY] %s ｜ %s ｜ 役割 %d ｜ 数 VMax=",
           "const UXGearCCMovement::FProtoCfg& Pk = Move->Proto;" + NL + T
           + "const FString Kind = FString::Printf(TEXT(\"型 %d・組 Cap=%.4f;Ramp=%.4f;Idle=%.4f;Bnc=%.4f;BMin=%.4f;BMax=%.4f;Cut=%.4f;Ast=%d;Alw=%d;Zon=%d;Mode=%d;Crs=%.4f;Pls=%d;Fx=%d;Lift=%.1f\"), int32(Move->MoveKind),   // 🔴 tune9 段 1: 型と組の数（両側で同じはず）" + NL + T + T
           + "Move->MoveKind == 1 ? Pk.CapK : 0.f, Move->MoveKind == 1 ? Pk.RampSec : 0.f, Move->MoveKind == 1 ? Pk.IdleMps : 0.f, Move->MoveKind == 1 ? Pk.Bounce : 0.f, Move->MoveKind == 1 ? Pk.BounceMinMps : 0.f, Move->MoveKind == 1 ? Pk.BounceMaxMps : 0.f, Move->MoveKind == 1 ? Pk.BounceCutS : 0.f," + NL + T + T
           + "Move->MoveKind == 1 ? Pk.Assist : 0, (Move->MoveKind == 1 && Pk.bBounceAlways) ? 1 : 0, (Move->MoveKind == 1 && Pk.bZoneBounce) ? 1 : 0, Move->MoveKind == 1 ? Pk.BoostMode : 0, Move->MoveKind == 1 ? Pk.CruiseK : 0.f, (Move->MoveKind == 1 && Pk.bPulseOn) ? 1 : 0, Move->MoveKind == 1 ? Pk.BoostFxMode : 0, Move->MoveKind == 1 ? GCCProtoLiftCm : 0.f);" + NL + T
           + "UE_LOG(LogTemp, Warning, TEXT(\"[CC-PARITY] %s ｜ %s ｜ 役割 %d ｜ %s ｜ 数 VMax=")
s = tp.rep(s, "Side, *GetName(), RoleIdx, Move->VMaxMps, Move->AccMps2, Move->Omega0Deg,", "Side, *GetName(), RoleIdx, *Kind, Move->VMaxMps, Move->AccMps2, Move->Omega0Deg,")
tp.save("XGearCCPawn.cpp", s)

# ════ bot: 型 1 の地上は残量を見ない（写し = 頭は GameState を読まない = N-17）════
s = tp.load("XGearCCBot.h")
s = tp.rep(s, T + T + "float BoostMeter = 1.f;" + NL, T + T + "float BoostMeter = 1.f;" + NL + T + T + "bool bMeterFree = false;               // 🔴 tune9 段 1（Ric 2026-12-13・docs/78 §5z-34）: 型 1 の地上 = Space は残量を使わない = 頭は残量を見ない（目が運動から写す = N-17）" + NL)
tp.save("XGearCCBot.h", s)
s = tp.load("XGearCCBotEye.cpp")
s = tp.rep(s, T + T + "Out.BoostMeter = M->BoostMeter;" + NL, T + T + "Out.BoostMeter = M->BoostMeter;" + NL + T + T + "Out.bMeterFree = (M->MoveKind == 1) && !M->bFlying && M->DashT <= 0.f;   // 🔴 tune9 段 1: 型 1 の地上（飛行と突進は前の式 = 残量を使う）" + NL)
tp.save("XGearCCBotEye.cpp", s)
s = tp.load("XGearCCBotBrain.cpp")
s = tp.rep(s, "LeftM > 35.f && FMath::Abs(Err) < 12.f && Me.BoostMeter > 0.35f && !Me.bStunned;", "LeftM > 35.f && FMath::Abs(Err) < 12.f && (Me.bMeterFree || Me.BoostMeter > 0.35f) && !Me.bStunned;   // 🔴 tune9 段 1: 型 1 の地上は残量を見ない")
s = tp.rep(s, "Out.bBrake = false; Out.bBoost = Me.BoostMeter > 0.2f && FMath::Abs(ErrD) < 40.f;", "Out.bBrake = false; Out.bBoost = (Me.bMeterFree || Me.BoostMeter > 0.2f) && FMath::Abs(ErrD) < 40.f;   // 🔴 tune9 段 1: 型 1 の地上は残量を見ない")
tp.save("XGearCCBotBrain.cpp", s)

# ════ 分身: 型 1 = スロットルをそのまま写す（監査 e-5・N-10）════
s = tp.load("XGearCCSkills.cpp")
s = tp.rep(s, T + "const float Thr = (FMath::Abs(Of->Move->Throttle) > 0.05f) ? Of->Move->Throttle : ((Of->Move->FwdSpeedMps > 1.f) ? 0.4f : 0.f);",
           T + "const float Thr = (Of->Move->MoveKind == 1) ? Of->Move->Throttle : ((FMath::Abs(Of->Move->Throttle) > 0.05f) ? Of->Move->Throttle : ((Of->Move->FwdSpeedMps > 1.f) ? 0.4f : 0.f));   // 🔴 tune9 段 1（監査 e-5・N-10）: 型 1 = そのまま写す（牛歩は運動の中 = 0.4 に替えると分身が本体を追い越して本物が読める）")
tp.save("XGearCCSkills.cpp", s)

tp.commit()
