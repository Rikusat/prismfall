# -*- coding: utf-8 -*-
# tune9 段 2・網の監査 s2b（2 回目・tools/look/cc_final/net_audit_tune9_s2b.md）の軽い直し:
#   Lb1 = 分身が読む遠くの本体の意図 = 使った最後の入力（LastIn）→ この刻みに使った入力（StepIn）
#         （入力が 0.25 秒を越えて途切れた間 = 本体は空の入力で踏む = 牛歩・LastIn は前の値のまま = 分身だけ前の意図で動いた）
#         + 測る口 xgear.CCNetDropAt / CCNetDropLen（クライアント・台本の刻みの窓だけ包みを送らない・チート・出荷の版に無い）
#   Lb2 = 型 1 の「着地の後に動けない」は 3 秒で 3 m の行（[CC-FALL] 着地の 3 秒後）= 型 1 の 1 秒の行は ⚪ だけで赤にならない（ゲートの空振り）
#         + 落とし口の行列の型 1 の窓 3.0 → 3.25 秒（機体の 3 秒の行を次の試しの置き直しの前に出す）+ ゲートの道具が 3 秒の行も数える
#   R1 ④ = 本体が Space だけ = 分身も Space だけ（前 = W + Space = 加速が速い = 見分け）。口 xgear.CCDecoyIntent 2 = t9_2g の形
#   O-1 = 型 0 の写す分身（巡回しない枝・既定の外）も遠くの本体の使った入力（同じ不具合の形）。口 0 = 前の欄
#   L5 の証人 = [CC-PROXY] に mov（可動橋で除いた入り 1 cm 超の数）
#   O-2 = xgear_runlock の tasklist の読みに errors="replace"（UE が居ない時の日本語の文で読む糸が落ちていた・結果は偶然正しかった）
import io
import os
import re
import sys

sys.path.insert(0, os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "tune4", "patches")))
import tp  # noqa: E402

NL, T = tp.NL, tp.TAB
REPO = "C:/Users/佐藤　陸/prismfall/prismfall/"

# ---- Movement: この刻みに使った入力を控える（運動は読まない）----
h = tp.load("XGearCCMovement.h")
h = tp.rep(h, T + "FCCInput LastIn;" + NL,
           T + "FCCInput LastIn;" + NL
           + T + "FCCInput StepIn;               // 🔴 tune9 段 2 監査 s2b Lb1: この刻みに使った入力（ApplyInput の最後の 1 つ）= 規則の分身が読む遠くの本体の意図（入力が 0.25 秒を越えて途切れた間 = 空の入力 = 牛歩）。運動は読まない" + NL)
tp.save("XGearCCMovement.h", h)

m = tp.load("XGearCCMovement.cpp")
m = tp.rep(m, "void UXGearCCMovement::ApplyInput(const FCCInput& In)" + NL + "{" + NL,
           "void UXGearCCMovement::ApplyInput(const FCCInput& In)" + NL + "{" + NL
           + T + "StepIn = In;   // 🔴 tune9 段 2 監査 s2b Lb1: 使った入力を控える（読むのは規則の分身だけ）" + NL)
assert len(re.findall(r"\bG(XGear)?CC[A-Z]\w+", m)) == 75 and sum(1 for _l in m.split(NL) if re.search(r"\bG(XGear)?CC[A-Z]\w+", _l)) == 63, "Movement の G*CC* の数（75 / 63 行）が変わった"
tp.save("XGearCCMovement.cpp", m)

# ---- Skills: 分身 ----
k = tp.load("XGearCCSkills.cpp")
k = tp.rep(k, "if (M->NetMode == UXGearCCMovement::ECCNetMode::ServerRemote) { OutThr = M->LastIn.Throttle; OutBrake = M->LastIn.bBrake; }",
           "if (M->NetMode == UXGearCCMovement::ECCNetMode::ServerRemote) { OutThr = M->StepIn.Throttle; OutBrake = M->StepIn.bBrake; }   // 🔴 監査 s2b Lb1: この刻みに使った入力（入力が途切れた間 = 本体と同じ空の入力）")
k = tp.rep(k, T + T + "const bool bGo0 = Thr0 > 0.05f || Of->Move->bBoosting;",
           T + T + "const bool bGo0 = Thr0 > 0.05f || (GXGearCCDecoyIntent == 2 && Of->Move->bBoosting);   // 🔴 監査 s2b ④: 本体が Space だけ = 分身も Space だけ（口 2 = t9_2g = W + Space）")
k = tp.rep(k, T + T + T + "const bool bGo = ThrO > 0.05f || Of->Move->bBoosting;",
           T + T + T + "const bool bGo = ThrO > 0.05f || (GXGearCCDecoyIntent == 2 && Of->Move->bBoosting);   // 🔴 監査 s2b ④: 本体が Space だけ = 分身も Space だけ（前 = W + Space = 加速が速い）")
k = tp.rep(k, T + "float ThrK1 = 0.f; bool bBrkK1 = false; if (Of->Move->MoveKind == 1) { CCOwnerIntent(Of, ThrK1, bBrkK1); }   // 🔴 段 2（形 A）: 型 1 = 遠くのクライアントは使った最後の入力",
           T + "float ThrK1 = Of->Move->Throttle; bool bBrkK1 = Of->Move->bBrake; if (Of->Move->MoveKind == 1 || GXGearCCDecoyIntent != 0) { CCOwnerIntent(Of, ThrK1, bBrkK1); }   // 🔴 段 2（形 A）: 遠くのクライアントは使った入力。🔴 監査 s2b O-1: 型 0 の写す分身も（口 0 = 型 0 は前の欄・スタンドアロンは欄と同じ値）")
k = tp.rep(k, "? ThrK1 : ((FMath::Abs(Of->Move->Throttle) > 0.05f) ? Of->Move->Throttle : ((Of->Move->FwdSpeedMps > 1.f) ? 0.4f : 0.f));",
           "? ThrK1 : ((FMath::Abs(ThrK1) > 0.05f) ? ThrK1 : ((Of->Move->FwdSpeedMps > 1.f) ? 0.4f : 0.f));")
k = tp.rep(k, "(Of->Move->MoveKind == 1) ? bBrkK1 : Of->Move->bBrake, Of->Move->bBoosting);",
           "bBrkK1, Of->Move->bBoosting);")
k = tp.rep(k, "1 = 本体の今の意図（W・Space・Ctrl）に合わせる（既定）/ 0 = 前（W の速さで走り続ける）",
           "1 = 本体の今の意図（W・Space・Ctrl）に合わせる（既定・本体が Space だけ = 分身も Space だけ・遠くの本体 = この刻みに使った入力・🔴 監査 s2b O-1 = 型 0 の写す分身も）/ 2 = t9_2g（本体が Space だけの時 分身は W + Space）/ 0 = 前（W の速さで走り続ける）")
tp.save("XGearCCSkills.cpp", k)

# ---- Pawn: 型 1 の着地の後 = 3 秒で 3 m・可動橋で除いた入りの証人・包みを落とす測りの口 ----
p = tp.load("XGearCCPawn.cpp")
p = tp.rep(p, T + T + "FallPostT = 1.0f;" + NL + T + T + "FallPostXY = Q;",
           T + T + "FallPostT = (Move->MoveKind == 1) ? 3.0f : 1.0f;   // 🔴 tune9 段 2 監査 s2b Lb2: 型 1 = 3 秒で 3 m（型 0 = 前の 1 秒で 1 m）" + NL + T + T + "FallPostXY = Q;")
p = tp.rep(p, T + T + "FallPostT = 1.0f;" + NL + T + T + "FallPostXY = MapXY();",
           T + T + "FallPostT = (Move->MoveKind == 1) ? 3.0f : 1.0f;   // 🔴 tune9 段 2 監査 s2b Lb2" + NL + T + T + "FallPostXY = MapXY();")
p = tp.rep(p, "TEXT(\"[CC-FALL] 着地の 1 秒後 %s ｜ 速さ %.1f m/s・動いた %.1fm・その間の壁 %d 回・胴体の沈み（見た目）最大 %.1f cm ｜ %s\"),",
           "TEXT(\"[CC-FALL] 着地の %d 秒後 %s ｜ 速さ %.1f m/s・動いた %.1fm・その間の壁 %d 回・胴体の沈み（見た目）最大 %.1f cm ｜ %s\"),")
p = tp.rep(p, "*GetName(), SpeedMps(), Moved, Move->WallHits - FallPostWall0, -LandSinkMin, Moved >= 1.0f ? TEXT(\"✅ 動けている\") : ((Move->MoveKind == 1) ? TEXT(\"⚪ 1 秒では小さい（型 1 = 跳ね返りで向きが変わる・落とし口の行列は 3 秒で 3 m を見る）\") : TEXT(\"🔴 動けていない（挟まり?）\")));   // 🔴 監査 s2 L8: 速さの式は甘い = 外した",
           "(Move->MoveKind == 1) ? 3 : 1, *GetName(), SpeedMps(), Moved, Move->WallHits - FallPostWall0, -LandSinkMin,"
           + " (Move->MoveKind == 1) ? (Moved >= 3.0f ? TEXT(\"✅ 動けている（型 1 = 3 秒で 3 m）\") : TEXT(\"🔴 動けていない（型 1 = 3 秒で 3 m に届かない・挟まり?）\")) : (Moved >= 1.0f ? TEXT(\"✅ 動けている\") : TEXT(\"🔴 動けていない（挟まり?）\")));"
           + "   // 🔴 監査 s2 L8: 速さの式は甘い = 外した。🔴 監査 s2b Lb2: 型 1 = 3 秒の行（1 秒の ⚪ は赤にならない = ゲートの空振りだった）")
p = tp.rep(p, "static void CCProxyWallPen(UWorld* W, const UBoxComponent* Hb, const AActor* Self, FVector& Pos, const FQuat& Rot, bool bFix, float& OutPen, float& OutAfter)" + NL + "{" + NL + T + "OutPen = 0.f; OutAfter = 0.f;",
           "static void CCProxyWallPen(UWorld* W, const UBoxComponent* Hb, const AActor* Self, FVector& Pos, const FQuat& Rot, bool bFix, float& OutPen, float& OutAfter, int32& OutMov)" + NL + "{" + NL + T + "OutPen = 0.f; OutAfter = 0.f; OutMov = 0;   // 🔴 監査 s2b: OutMov = 可動橋で除いた入り（1 cm 超・戻す前）の数 = 除いた証人")
p = tp.rep(p, "if (bMov) { continue; } }   // 🔴 監査 s2 L5: 可動橋（葉・閂・筒）= 姿は 100 ms 前・橋は今の角 = 数えない",
           "if (bMov) { if (Pass == 0) { FMTDResult Mm; if (C->ComputePenetration(Mm, Sh, Pos, Rot) && FMath::Abs(float(Mm.Direction.Z)) <= 0.5f && Mm.Distance * float(FVector2D(Mm.Direction.X, Mm.Direction.Y).Size()) > 1.f) { ++OutMov; } } continue; } }   // 🔴 監査 s2 L5: 可動橋（葉・閂・筒）= 姿は 100 ms 前・橋は今の角 = 数えない（🔴 監査 s2b: 除いた入りは数える = 証人）")
p = tp.rep(p, "float PenCm = 0.f, PenAfterCm = 0.f;", "float PenCm = 0.f, PenAfterCm = 0.f; int32 PenMovN = 0;")
p = tp.rep(p, "GXGearCCProxyDepen != 0, PenCm, PenAfterCm); }", "GXGearCCProxyDepen != 0, PenCm, PenAfterCm, PenMovN); }")
p = tp.rep(p, " pen=%.3f fix=%.3f\"), ", " pen=%.3f fix=%.3f mov=%d\"), ")
p = tp.rep(p, "PenCm / 100.f, PenAfterCm / 100.f);", "PenCm / 100.f, PenAfterCm / 100.f, PenMovN);")
p = tp.rep(p, "static FAutoConsoleVariableRef CVarXGearCCProxyLog(TEXT(\"xgear.CCProxyLog\")",
           "#if !UE_BUILD_SHIPPING" + NL
           + "// 🔴 tune9 段 2 監査 s2b Lb1 の測り（クライアント・台本の機体だけ・出荷の版に無い）: 台本の刻み N から M 刻みの間、入力の包みを送らない（全部欠けた形 = サーバーは入力の途切れで踏む）" + NL
           + "static int32 GXGearCCNetDropAt = 0, GXGearCCNetDropLen = 180, GXGearCCNetDropN = 0;" + NL
           + "static FAutoConsoleVariableRef CVarXGearCCNetDropAt(TEXT(\"xgear.CCNetDropAt\"), GXGearCCNetDropAt, TEXT(\"CC tune9 段 2 監査 s2b の測り（クライアント・台本の機体だけ）: 台本の刻み N から xgear.CCNetDropLen 刻みの間、入力の包みを送らない（0 = 切・既定）\"), ECVF_Cheat);" + NL
           + "static FAutoConsoleVariableRef CVarXGearCCNetDropLen(TEXT(\"xgear.CCNetDropLen\"), GXGearCCNetDropLen, TEXT(\"CC tune9 段 2 監査 s2b の測り: 包みを送らない刻みの数（既定 180 = 1.5 秒）\"), ECVF_Cheat);" + NL
           + "#endif" + NL
           + "static FAutoConsoleVariableRef CVarXGearCCProxyLog(TEXT(\"xgear.CCProxyLog\")")
p = tp.rep(p, T + T + T + "ServerMove(Wire);" + NL + T + T + T + "++NetPackets;" + NL,
           T + T + T + "bool bDropPk = false;" + NL
           + "#if !UE_BUILD_SHIPPING" + NL
           + T + T + T + "if (GXGearCCNetDropAt > 0 && Move->bScript) { const int64 DropRel = Move->SimSteps - Move->ScriptStep0; bDropPk = DropRel >= GXGearCCNetDropAt && DropRel < int64(GXGearCCNetDropAt) + GXGearCCNetDropLen; }   // 🔴 監査 s2b Lb1 の測り" + NL
           + T + T + T + "if (bDropPk) { ++GXGearCCNetDropN; UE_LOG(LogTemp, Warning, TEXT(\"[CC-NET-DROP] 包みを送らない（台本の刻み %lld・この包みの新しい入力 %d・累計 %d 包み）\"), Move->SimSteps - Move->ScriptStep0, Move->Outbox.Num(), GXGearCCNetDropN); }" + NL
           + "#endif" + NL
           + T + T + T + "if (!bDropPk) { ServerMove(Wire); ++NetPackets; }" + NL)
tp.save("XGearCCPawn.cpp", p)

# ---- GameMode: 落とし口の行列の型 1 の窓 ----
g = tp.load("XGearCCGameMode.cpp")
g = tp.rep(g, "const float PostSec = (P->Move->MoveKind == 1) ? 3.0f : 1.3f;   // 🔴 tune9 段 2 監査 s2 L8: 型 1 = 3 秒（型 0 = 前の 1.3 秒）",
           "const float PostSec = (P->Move->MoveKind == 1) ? 3.25f : 1.3f;   // 🔴 tune9 段 2 監査 s2 L8: 型 1 = 3 秒（型 0 = 前の 1.3 秒）。🔴 監査 s2b Lb2: 3.25 秒 = 機体の「着地の 3 秒後」の行を次の試しの置き直しの前に出す")
tp.save("XGearCCGameMode.cpp", g)
tp.commit()


# ---- Python の道具 ----
def prep(path, pairs):
    raw = io.open(REPO + path, encoding="utf-8", newline="").read()
    crlf = "\r\n" in raw
    s = raw.replace("\r\n", "\n")
    for a, b in pairs:
        assert s.count(a) == 1, (path, a[:80], s.count(a))
        s = s.replace(a, b)
    io.open(REPO + path, "w", encoding="utf-8", newline="").write(s.replace("\n", "\r\n") if crlf else s)
    print("written", path)


prep("tools/xgear_gate_table.py", [
    ("    post = [l for l in lines if '[CC-FALL] 着地の 1 秒後' in l]\n",
     "    post = [l for l in lines if '[CC-FALL] 着地の 1 秒後' in l or '[CC-FALL] 着地の 3 秒後' in l]   # 🔴 tune9 段 2 監査 s2b Lb2: 型 1 = 3 秒で 3 m の行（型 1 の 1 秒の行は ⚪ だけ = 赤にならない空振りだった）\n"),
    ("・着地の 1 秒後に動けない %d・", "・着地の後に動けない %d（型 0 = 1 秒で 1 m・型 1 = 3 秒で 3 m）・"),
])
prep("tools/xgear_runlock.py", [
    ("        r = subprocess.run([\"tasklist\", \"/FI\", f\"PID eq {pid}\", \"/NH\"],\n                           capture_output=True, text=True, timeout=20)",
     "        r = subprocess.run([\"tasklist\", \"/FI\", f\"PID eq {pid}\", \"/NH\"],\n                           capture_output=True, text=True, errors=\"replace\", timeout=20)   # 🔴 tune9 段 2 監査 s2b O-2: 居ない時の日本語の文で読む糸が落ちていた（結果は偶然正しかった）"),
    ("            r = subprocess.run([\"tasklist\", \"/FI\", f\"IMAGENAME eq {name}\", \"/NH\"],\n                               capture_output=True, text=True, timeout=20)",
     "            r = subprocess.run([\"tasklist\", \"/FI\", f\"IMAGENAME eq {name}\", \"/NH\"],\n                               capture_output=True, text=True, errors=\"replace\", timeout=20)   # 🔴 監査 s2b O-2"),
])
prep("tools/look/beta/tune9/scripts/t9_proxypen.py", [
    ("pen=([\\d.\\-]+) fix=([\\d.\\-]+)\")", "pen=([\\d.\\-]+) fix=([\\d.\\-]+)(?: mov=(\\d+))?\")"),
    ("        ev, ev_fix = 0, 0\n", "        ev, ev_fix = 0, 0\n        mov_f, mov_n = 0, 0   # 🔴 監査 s2b: 可動橋で除いた入り（1 cm 超）のフレーム・数（行に mov が無い版 = 数えない）\n"),
    ("            if f > 0.0:\n                fixes.append(f)\n",
     "            if f > 0.0:\n                fixes.append(f)\n            if g[8] is not None and int(g[8]) > 0:\n                mov_f += 1\n                mov_n += int(g[8])\n"),
    ("max(fixes) if fixes else 0.0))\n",
     "max(fixes) if fixes else 0.0))\n        print(\"[T9-PROXYPEN-MOV] %s ｜ 可動橋で除いた入り（1 cm 超・戻す前）%d フレーム・%d 個（行に mov が無い版は 0）\" % (d, mov_f, mov_n))\n"),
])
print("ok s2_p8")
