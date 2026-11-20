# -*- coding: utf-8 -*-
"""p146 — 監査 段 5 a（net_audit_stage5_a.md）の直し。
   B-3（直してから）: bot の目が敵の HP を「当てた本人に届いた数」でなく今の値で 2 秒読んでいた。
       → 枠（FFoeHpSlot）に送った数を控える（Sent）→ 目は Sent を読む → 許可表から HP を外す。
       計器: [CC-BOT-EYE] に「敵の HP を読んだ回・そのうち届いた数と違った回」。陰性対照 xgear.CCBotEyeHpLive 1 = 前の作り（今の値）= 違った回が出る事を名指し。
   道具の抜け道 1・2・6: 印の中で敵を引数に渡す呼び出しは許可表（bot_eye_foe_calls）・陰性対照の欄（bIsDecoy・HP）は行に条件（C.bCheat / C.bHpLive）が要る・頭の読み込みは許可表（bot_brain_includes）。
   後での物のうち、いま安く直せる物: L-5（置き直しで巻き戻しの控えを消す）・L-7（回す役が止まる道で bBotIn を戻す）・L-10（計器に本物の機会 / 撃った）・種の計算を uint32 で。
   B-1 のための計器: bot を回す重さ（xgear.CCBotCost 1 → [CC-BOTCOST]・時計は XGearCCSimStat）。
   py -3 -X utf8 tools/look/cc_final/p146_audit5a_fixes.py"""
import io
import json
import os
import sys

REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", ".."))
X = os.path.join(REPO, "tools", "ue", "cpp_src", "XGear")


def patch(path, reps):
    raw = open(path, "rb").read()
    crlf = b"\r\n" in raw
    s = raw.decode("utf-8").replace("\r\n", "\n")
    for a, b in reps:
        if s.count(a) != 1:
            raise SystemExit("🔴 %s: 錨が %d 個: %s" % (os.path.basename(path), s.count(a), a[:70]))
        s = s.replace(a, b)
    if crlf:
        s = s.replace("\n", "\r\n")
    open(path, "wb").write(s.encode("utf-8"))
    print("ok", os.path.basename(path))


def main():
    if "int32 Sent = -1" in io.open(os.path.join(X, "XGearCCPawn.h"), encoding="utf-8").read():
        print("もう当たっている")
        return 0
    # ---- B-3 ----
    patch(os.path.join(X, "XGearCCPawn.h"), [
        ("\tstruct FFoeHpSlot { TWeakObjectPtr<class AXGearCCPawn> T; float At = -1000.f; bool bPend = false; };",
         "\tstruct FFoeHpSlot { TWeakObjectPtr<class AXGearCCPawn> T; float At = -1000.f; bool bPend = false; int32 Sent = -1; };   // Sent = 当てた本人へ送った数（bot の目はこれを読む = 監査 段 5 a B-3）"),
    ])
    patch(os.path.join(X, "XGearCCSkills.cpp"), [
        ("\t\tFrom->ClientFoeHP(T, FMath::Clamp(FMath::CeilToInt(FMath::Max(T->HP, 0.f)), 0, 32767));\n\t\tSl.At = Now();\n",
         "\t\tSl.Sent = FMath::Clamp(FMath::CeilToInt(FMath::Max(T->HP, 0.f)), 0, 32767);   // 🔴 監査 段 5 a B-3: 送った数を控える（bot の目が読むのはこの数）\n"
         "\t\tFrom->ClientFoeHP(T, Sl.Sent);\n\t\tSl.At = Now();\n"),
        ("\t\tK.FoeHp[Si].T = Target;\n\t\tK.FoeHp[Si].At = -1000.f;\n\t\tK.FoeHp[Si].bPend = false;\n",
         "\t\tK.FoeHp[Si].T = Target;\n\t\tK.FoeHp[Si].At = -1000.f;\n\t\tK.FoeHp[Si].bPend = false;\n\t\tK.FoeHp[Si].Sent = -1;\n"),
    ])
    patch(os.path.join(X, "XGearCCBotEye.h"), [
        ("\t\tbool bCheat = false;      // 🔴 陰性対照（xgear.CCBotCheat 1）: 分身の真偽を写しに書く\n",
         "\t\tbool bCheat = false;      // 🔴 陰性対照（xgear.CCBotCheat 1）: 分身の真偽を写しに書く\n"
         "\t\tbool bHpLive = false;     // 🔴 陰性対照（xgear.CCBotEyeHpLive 1）: 敵の HP を今の値で読む（監査 段 5 a B-3 の前の作り）\n"
         "\t\tint64* HpReads = nullptr; // 計器: 敵の HP を「自分が当てた」で読んだ回\n"
         "\t\tint64* HpDiffs = nullptr; // 計器: そのうち、届いた数（最後に送った数）と違った回\n"),
    ])
    patch(os.path.join(X, "XGearCCBotEye.cpp"), [
        ("\t\t\t\tif (Sl.T.Get() == Foe && C.Now - Sl.At <= 2.f) { F.HPKnown = Foe->HP; break; }\n",
         "\t\t\t\tif (Sl.T.Get() != Foe || C.Now - Sl.At > 2.f || Sl.Sent < 0) { continue; }\n"
         "\t\t\t\tF.HPKnown = float(Sl.Sent);   // 当てた本人へ届いた数（当てるのをやめた後は止まったまま = 人の棒と同じ）\n"
         "\t\t\t\tif (C.bHpLive) { F.HPKnown = Foe->HP; }   // [BOT-EYE-NEG] 陰性対照のときだけ: 今の値（前の作り）\n"
         "\t\t\t\tif (C.HpReads) { ++*C.HpReads; }\n"
         "\t\t\t\tif (C.HpDiffs && FMath::Abs(F.HPKnown - float(Sl.Sent)) > 0.5f) { ++*C.HpDiffs; }\n"
         "\t\t\t\tbreak;\n"),
        ("\tif (Decoy.bCheatDecoy != Real.bCheatDecoy) { ++N; W += TEXT(\" bCheatDecoy\"); }\n",
         "\tif (Decoy.bCheatDecoy != Real.bCheatDecoy) { ++N; W += TEXT(\" bCheatDecoy\"); }\n"
         "\tif (Decoy.bScanCovered != Real.bScanCovered) { ++N; W += TEXT(\" bScanCovered\"); }   // 🔴 監査 段 5 a L-10: 円の内かどうかは位置だけで決まる = 並んで居れば同じはず\n"),
    ])
    # ---- 回す役 ----
    patch(os.path.join(X, "XGearCCBots.cpp"), [
        ("static int32 GXGearCCBotFreeze = -1;\n",
         "static int32 GXGearCCBotEyeHpLive = 0;\n"
         "static FAutoConsoleVariableRef CVarXGearCCBotEyeHpLive(TEXT(\"xgear.CCBotEyeHpLive\"), GXGearCCBotEyeHpLive,\n"
         "\tTEXT(\"CC bot の目の陰性対照（監査 段 5 a B-3）: 1 = 敵の HP を今の値で読む（前の作り）= 計器が「届いた数と違った」を名指しする。既定 0 = 当てた本人へ届いた数だけ\"));\n"
         "static int32 GXGearCCBotFreeze = -1;\n"),
        ("\tC.bCheat = GXGearCCBotCheat != 0;\n",
         "\tC.bCheat = GXGearCCBotCheat != 0;\n\tC.bHpLive = GXGearCCBotEyeHpLive != 0;\n\tC.HpReads = &EyeHpReads;\n\tC.HpDiffs = &EyeHpDiffs;\n"),
        ("\tif (Rules->TestModeOf() != 0)\n\t{\n",
         "\tif (Rules->TestModeOf() != 0)\n\t{\n"
         "\t\t// 🔴 監査 段 5 a L-7: 止まる道では、置いてあった入力を戻す（最後の入力を続けさせない）\n"
         "\t\tfor (FBot& B : Bots) { if (AXGearCCPawn* Pp = B.P.Get()) { if (Pp->Move) { Pp->Move->bBotIn = false; } } }\n"),
        ("\t\tB.Mem.Rng.Initialize(Seed * 7919 + Slot * 104729 + 17);\n",
         "\t\tB.Mem.Rng.Initialize(int32((uint32(Seed) * 7919u + uint32(Slot) * 104729u + 17u) & 0x7FFFFFFFu));   // 符号なしで計算（大きい種で int32 を越えない）\n"),
        ("\t\t\t\tif (!F.bLos || !XGearCCBotEye::IsDecoyId(W, F.Id, &OfId)) { continue; }\n",
         "\t\t\t\tif (!F.bLos) { continue; }\n"
         "\t\t\t\tif (!XGearCCBotEye::IsDecoyId(W, F.Id, &OfId))\n"
         "\t\t\t\t{\n"
         "\t\t\t\t\t// 本物（比べる相手 = 監査 段 5 a L-10）: 見えていた機会・狙って撃った\n"
         "\t\t\t\t\t++EyeRealSeen;\n"
         "\t\t\t\t\tif (B.Cmd.bFire && B.Mem.TargetId == F.Id) { ++EyeRealShot; }\n"
         "\t\t\t\t\tcontinue;\n"
         "\t\t\t\t}\n"),
        ("\tUE_LOG(LogTemp, Warning, TEXT(\"[CC-BOT-EYE] 公平の計器: 分身が見えていた機会 %lld・分身を狙って撃った %lld・分身と本物が同時に見えていた %lld・写しの欄の違い %lld%s%s ｜ 比べた欄 = ロール・HP の上限・陰性対照の旗 / 除いた欄 = 位置・向き・速度・番号・見通し・印・撃った時刻・帯・HP（行動で変わる）｜ 陰性対照 xgear.CCBotCheat %d\"),\n"
         "\t       EyeDecoySeen, EyeDecoyShot, EyeBoth, EyeDiff, EyeDiffWhat.IsEmpty() ? TEXT(\"\") : TEXT(\" =\"), *EyeDiffWhat, GXGearCCBotCheat);\n",
         "\tUE_LOG(LogTemp, Warning, TEXT(\"[CC-BOT-EYE] 公平の計器: 分身が見えていた機会 %lld・分身を狙って撃った %lld（本物 = 機会 %lld・撃った %lld）・分身と本物が同時に見えていた %lld・写しの欄の違い %lld%s%s ｜ 比べた欄 = ロール・HP の上限・スキャンの円の内・陰性対照の旗 / 除いた欄 = 位置・向き・速度・高さ・番号・見通し・印・状態の旗・撃った時刻・帯・HP（行動で変わる）｜ 陰性対照 xgear.CCBotCheat %d\"),\n"
         "\t       EyeDecoySeen, EyeDecoyShot, EyeRealSeen, EyeRealShot, EyeBoth, EyeDiff, EyeDiffWhat.IsEmpty() ? TEXT(\"\") : TEXT(\" =\"), *EyeDiffWhat, GXGearCCBotCheat);\n"
         "\tUE_LOG(LogTemp, Warning, TEXT(\"[CC-BOT-EYE] 敵の HP の読み（自分が当てた直後 2 秒）: 読んだ %lld 回・そのうち届いた数と違った %lld 回 ｜ 陰性対照 xgear.CCBotEyeHpLive %d\"), EyeHpReads, EyeHpDiffs, GXGearCCBotEyeHpLive);\n"),
    ])
    patch(os.path.join(X, "XGearCCBot.h"), [
        ("\tint64 EyeDecoySeen = 0, EyeDecoyShot = 0, EyeBoth = 0, EyeDiff = 0;\n",
         "\tint64 EyeDecoySeen = 0, EyeDecoyShot = 0, EyeBoth = 0, EyeDiff = 0, EyeRealSeen = 0, EyeRealShot = 0, EyeHpReads = 0, EyeHpDiffs = 0;\n"),
    ])
    # ---- L-5: 置き直しで巻き戻しの控えを消す ----
    patch(os.path.join(X, "XGearCCPawn.cpp"), [
        ("void AXGearCCPawn::PlaceAt(const FVector2D& InMapXY, float InMapYawDeg)\n{\n",
         "void AXGearCCPawn::PlaceAt(const FVector2D& InMapXY, float InMapYawDeg)\n{\n\tRew.Reset();   // 🔴 監査 段 5 a L-5: 置き直し = 巻き戻しの控え（前の場所の姿）を消す\n"),
    ])
    # ---- bot を回す重さ（時計は XGearCCSimStat）----
    patch(os.path.join(X, "XGearCCSimStat.h"), [
        ("\tint32 EntropySeed();                 // サーバーが決める試合の種（引数の種が無いとき）\n",
         "\tint32 EntropySeed();                 // サーバーが決める試合の種（引数の種が無いとき）\n"
         "\t// 🔴 監査 段 5 a B-1: bot を回す重さ（目 + 頭 + 入力）と規則の回りの重さ。xgear.CCBotCost 1 → 10 秒ごとに [CC-BOTCOST]\n"
         "\tstruct FBotScope { uint64 T0 = 0; int32 Kind = 0; FBotScope(int32 InKind); ~FBotScope(); };   // Kind 0 = bot / 1 = 規則\n"),
    ])
    patch(os.path.join(X, "XGearCCSimStat.cpp"), [
        ("int32 XGearCCSimStat::EntropySeed() {",
         "static int32 GXGearCCBotCost = 0;\n"
         "static FAutoConsoleVariableRef CVarXGearCCBotCost(TEXT(\"xgear.CCBotCost\"), GXGearCCBotCost,\n"
         "\tTEXT(\"CC 計器: 1 = bot を回す重さと規則の回りの重さを 10 秒ごとに [CC-BOTCOST] に出す（1 回 = エンジンの 1 フレーム）。既定 0\"));\n"
         "static uint64 GBotCyc[2] = { 0, 0 }, GBotMax[2] = { 0, 0 };\n"
         "static int64 GBotN[2] = { 0, 0 };\n"
         "static double GBotT0 = -1.0;\n"
         "XGearCCSimStat::FBotScope::FBotScope(int32 InKind) : Kind(InKind) { if (GXGearCCBotCost != 0) { T0 = FPlatformTime::Cycles64(); } }\n"
         "XGearCCSimStat::FBotScope::~FBotScope()\n"
         "{\n"
         "\tif (GXGearCCBotCost == 0 || T0 == 0) { return; }\n"
         "\tconst uint64 D = FPlatformTime::Cycles64() - T0;\n"
         "\tGBotCyc[Kind] += D; GBotMax[Kind] = FMath::Max(GBotMax[Kind], D); ++GBotN[Kind];\n"
         "\tconst double NowS = FPlatformTime::Seconds();\n"
         "\tif (GBotT0 < 0.0) { GBotT0 = NowS; }\n"
         "\tif (Kind == 1 && NowS - GBotT0 >= 10.0)\n"
         "\t{\n"
         "\t\tconst double Us = FPlatformTime::GetSecondsPerCycle64() * 1e6;\n"
         "\t\tUE_LOG(LogTemp, Warning, TEXT(\"[CC-BOTCOST] 窓 %.1f 秒（実時間）｜ bot（目 + 頭 + 入力）: 1 回 平均 %.0f µs・最大 %.0f µs（%lld 回）｜ 規則の回り: 1 回 平均 %.0f µs・最大 %.0f µs（%lld 回）\"),\n"
         "\t\t       NowS - GBotT0, GBotN[0] > 0 ? double(GBotCyc[0]) * Us / double(GBotN[0]) : 0.0, double(GBotMax[0]) * Us, GBotN[0],\n"
         "\t\t       GBotN[1] > 0 ? double(GBotCyc[1]) * Us / double(GBotN[1]) : 0.0, double(GBotMax[1]) * Us, GBotN[1]);\n"
         "\t\tGBotT0 = NowS; GBotCyc[0] = GBotCyc[1] = 0; GBotMax[0] = GBotMax[1] = 0; GBotN[0] = GBotN[1] = 0;\n"
         "\t}\n"
         "}\n"
         "int32 XGearCCSimStat::EntropySeed() {"),
    ])
    patch(os.path.join(X, "XGearCCGameMode.cpp"), [
        ("\t\t\tBots->Tick(DeltaSeconds);\n\t\t}\n\t\tRules->Tick(DeltaSeconds);\n",
         "\t\t\tXGearCCSimStat::FBotScope BotCost(0);\n\t\t\tBots->Tick(DeltaSeconds);\n\t\t}\n\t\t{\n\t\t\tXGearCCSimStat::FBotScope RuleCost(1);\n\t\t\tRules->Tick(DeltaSeconds);\n\t\t}\n"),
    ])
    # ---- 台帳と道具 ----
    rp = os.path.join(REPO, "data", "cc_net_registry.json")
    reg = json.load(io.open(rp, encoding="utf-8"))
    reg["bot_eye_foe_fields"] = ["Team", "bDead", "MaxHP", "GetUniqueID", "GetActorLocation", "GetActorRotation", "GetVelocity", "RoleIdx", "StatusBits", "BeamAlly", "BeamFoe", "LastFireT"]
    reg["bot_eye_foe_neg_fields"] = ["bIsDecoy", "HP"]
    reg["bot_eye_foe_calls"] = ["IsMarked", "MarkHP", "AddIgnoredActor"]
    reg["bot_brain_includes"] = ["XGearCCBot.h", "XGearCCTuning.h"]
    reg["_bot_eye_note"] = ("段 5（docs/89 §10.1-2・N-17）: bot の目が敵の機体から読んでよい欄 = 敵のクライアントに届く欄（チーム・撃破・HP の上限・ロール・状態の旗・帯の相手・姿 = 位置 / 向き / 速度）"
                            "+ 見える出来事（LastFireT = 弾を出した）。敵の HP は機体から読まない = 当てた本人へ送った数（枠の Sent）か、スキャンの印の数（味方だけの器）。"
                            "bot_eye_foe_neg_fields = 陰性対照の行だけ（印 [BOT-EYE-NEG] + 行に C.bCheat か C.bHpLive の条件）。bot_eye_foe_calls = 印の中で敵を引数に渡してよい呼び出し。"
                            "bot_brain_includes = 頭が読み込んでよいヘッダ。道具（xgear_net_audit.py の n17_*）が突き合わせる")
    json.dump(reg, io.open(rp, "w", encoding="utf-8", newline="\n"), ensure_ascii=False, indent=1)
    print("ok cc_net_registry.json")
    tp = os.path.join(REPO, "tools", "net", "xgear_net_audit.py")
    patch(tp, [
        ('            for m in re.finditer(r"\\bFoe->(\\w+)", code):\n'
         '                if m.group(1) not in allow:\n'
         '                    bad.append("XGearCCBotEye.cpp:%d（Foe->%s は許可表に無い）" % (i, m.group(1)))\n'
         '            if re.search(r"bIsDecoy|DecoyOf", code) and "[BOT-EYE-NEG]" not in l:\n'
         '                bad.append("XGearCCBotEye.cpp:%d（分身の真偽を、陰性対照の印なしで読む）" % i)\n',
         '            for m in re.finditer(r"\\bFoe->(\\w+)", code):\n'
         '                if m.group(1) in neg_ok:\n'
         '                    # 陰性対照の欄 = 印 [BOT-EYE-NEG] + 同じ行に陰性対照の条件（C.bCheat / C.bHpLive）が要る（監査 段 5 a の抜け道 2）\n'
         '                    if "[BOT-EYE-NEG]" not in l or not re.search(r"\\bC\\.b(Cheat|HpLive)\\b", code):\n'
         '                        bad.append("XGearCCBotEye.cpp:%d（Foe->%s を、陰性対照の印と条件なしで読む）" % (i, m.group(1)))\n'
         '                elif m.group(1) not in allow:\n'
         '                    bad.append("XGearCCBotEye.cpp:%d（Foe->%s は許可表に無い）" % (i, m.group(1)))\n'
         '            # 敵を引数に渡す呼び出しは許可表の名前だけ（監査 段 5 a の抜け道 1）\n'
         '            for m in re.finditer(r"(\\w+)\\(([^()]*)\\)", code):\n'
         '                if re.search(r"\\bFoe\\b(?!->)", m.group(2)) and m.group(1) not in calls_ok and m.group(1) not in ("if", "for", "while", "return"):\n'
         '                    bad.append("XGearCCBotEye.cpp:%d（敵を %s( ) に渡している = 許可表に無い呼び出し）" % (i, m.group(1)))\n'),
        ('    allow = set(reg.get("bot_eye_foe_fields", []))\n',
         '    allow = set(reg.get("bot_eye_foe_fields", []))\n'
         '    neg_ok = set(reg.get("bot_eye_foe_neg_fields", []))\n'
         '    calls_ok = set(reg.get("bot_eye_foe_calls", []))\n'),
        ('    row("n17_brain_knows_pawn", "N-17", n, w, "bot の頭が機体・世界・規則のクラスに触る所（写しだけを読む決まり）")\n',
         '    # 頭の読み込みは許可表のヘッダだけ（監査 段 5 a の抜け道 6 = 禁じる名前の表より固い）\n'
         '    inc_ok = set(reg.get("bot_brain_includes", []))\n'
         '    for i, l in enumerate(F.get("XGearCCBotBrain.cpp", "").split("\\n"), 1):\n'
         '        mi = re.match(r\'\\s*#\\s*include\\s*[<"]([^>"]+)[>"]\', l)\n'
         '        if mi and mi.group(1) not in inc_ok and not re.search(r"XGearCC(Pawn|Rules|GameState|TeamState)\\.h", l):   # 上の名前の表で数えた行は二重に数えない\n'
         '            n += 1\n'
         '            w.append("XGearCCBotBrain.cpp:%d（#include %s は許可表に無い）" % (i, mi.group(1)))\n'
         '    row("n17_brain_knows_pawn", "N-17", n, w, "bot の頭が機体・世界・規則のクラスに触る所・許可表に無いヘッダを読み込む所（写しだけを読む決まり）")\n'),
        ('            ("n17_eye_foe_fields", "XGearCCBotEye.cpp", "\\t\\tif (Foe->bIsDecoy) { continue; }\\n", "\\t\\tFFoe F;\\n"),   # 印の中で、分身の真偽を陰性対照の印なしで読む\n',
         '            ("n17_eye_foe_fields", "XGearCCBotEye.cpp", "\\t\\tif (Foe->bIsDecoy) { continue; }\\n", "\\t\\tFFoe F;\\n"),   # 印の中で、分身の真偽を陰性対照の印なしで読む\n'
         '            ("n17_eye_foe_fields", "XGearCCBotEye.cpp", "\\t\\tif (Foe->bIsDecoy) { continue; }   // [BOT-EYE-NEG]\\n", "\\t\\tFFoe F;\\n"),   # 🔴 監査 段 5 a: 印だけ付けて条件が無い\n'
         '            ("n17_eye_foe_fields", "XGearCCBotEye.cpp", "\\t\\tF.HPKnown = Foe->HP;\\n", "\\t\\tFFoe F;\\n"),   # 🔴 監査 段 5 a B-3: 敵の HP を機体から読む\n'
         '            ("n17_eye_foe_fields", "XGearCCBotEye.cpp", "\\t\\tF.bMarked = C.Rules->InCoreOf(Foe);\\n", "\\t\\tFFoe F;\\n"),   # 🔴 監査 段 5 a の抜け道 1: 敵を許可表に無い関数へ渡す\n'
         '            ("n17_brain_knows_pawn", "XGearCCBotBrain.cpp", "\\n#include \\"XGearCCExt.h\\"\\n"),   # 🔴 監査 段 5 a の抜け道 6: 禁じる名前の表に無いヘッダ\n'),
    ])
    return 0


if __name__ == "__main__":
    sys.exit(main())
