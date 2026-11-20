# -*- coding: utf-8 -*-
"""Ric 2026-11-20 docs/78 §5l-1: ロールの乗り換え（A → B → A）= 再使用の時間と回数を持ち越す・奥の手のたまりだけ 0（今の作り = 監査 D-3 の推しのまま）。
   台本 xgear.CCRoleSwapTest 1（親の機械・規則が動いている試合）:
     3.0 秒 = 自機（アサルト）が E（アーマーブレイク・再使用 14 秒）を実キーの口で押す → 4.0 秒 = 使った直後の残りを記録
     5.0 秒 = 倒れる（xgear.CCHitTest 5・xgear.CCHitTestDmg 5000 = ダメージの口）→ 6.0 秒 = ジャマーへ乗り換え → 7.0 秒 = アサルトへ戻る
     7.2 秒 = 戻った後の E の残り・奥の手 → [CC-ROLE] 乗り換えの台本の行（持ち越した = 残り > 0.5 秒 = 満にならない）
   陰性対照 = xgear.CCRoleCarry 0（持ち越さない版 = 乗り換えのたびに全部明ける = 前の作り）→ 残り 0 = 満に戻った を名指し。"""
import os

REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", ".."))
X = os.path.join(REPO, "tools", "ue", "cpp_src", "XGear")


def edit(name, pairs):
    p = os.path.join(X, name)
    raw = open(p, "rb").read()
    crlf = b"\r\n" in raw
    s = raw.decode("utf-8").replace("\r\n", "\n")
    for a, b in pairs:
        c = s.count(a)
        if c != 1:
            raise SystemExit("PATCH FAIL %s %d :: %r" % (name, c, a[:80]))
        s = s.replace(a, b)
    if crlf:
        s = s.replace("\n", "\r\n")
    open(p, "wb").write(s.encode("utf-8"))
    print("ok", name)


edit("XGearCCRules.cpp", [
    ("static float GXGearCCHitTestDmg = 50.f;\n",
     "static int32 GXGearCCRoleCarry = 1;\n"
     "static FAutoConsoleVariableRef CVarXGearCCRoleCarry(TEXT(\"xgear.CCRoleCarry\"), GXGearCCRoleCarry,\n"
     "	TEXT(\"CC docs/78 §5l-1: 1 = 乗り換えは再使用の時間と回数を持ち越す・奥の手だけ 0（既定 = Ric の判定）/ 0 = 陰性対照 = 持ち越さない（乗り換えのたびに全部明ける = 前の作り）\"));\n"
     "static float GXGearCCHitTestDmg = 50.f;\n"),
    ("	ResetSkill(P, true);   // 🔴 監査 段 6 b D-3（推し・Ric が決めること）: 乗り換えは再使用と回数を持ち越す（スキルの時刻はロールごとの欄 = 混ざらない）\n"
     "	P->Sk.Ult = 0.f;       // docs/89 §5【決】乗り換えで奥の手のたまりは 0\n",
     "	if (GXGearCCRoleCarry != 0)\n"
     "	{\n"
     "		ResetSkill(P, true);   // 🔴 docs/78 §5l-1（Ric 2026-11-20 = 監査 段 6 b D-3 の推しのとおり）: 乗り換えは再使用と回数を持ち越す（スキルの時刻はロールごとの欄 = 混ざらない）\n"
     "		P->Sk.Ult = 0.f;       // docs/89 §5【決】乗り換えで奥の手のたまりは 0\n"
     "	}\n"
     "	else { ResetSkill(P, false); }   // 陰性対照（xgear.CCRoleCarry 0）= 持ち越さない = 全部明ける\n"),
])
edit("XGearCCGameMode.cpp", [
    ("static float GXGearCCHudShot = 0.f;\n",
     "static int32 GXGearCCRoleSwapTest = 0;\n"
     "static FAutoConsoleVariableRef CVarXGearCCRoleSwapTest(TEXT(\"xgear.CCRoleSwapTest\"), GXGearCCRoleSwapTest,\n"
     "	TEXT(\"CC docs/78 §5l-1 の台本: 1 = 自機（アサルト）が E → 倒れる → ジャマー → アサルト → 戻った後の E の残りと奥の手を [CC-ROLE] に（xgear.CCHitTest 5・xgear.CCHitTestDmg 5000 と一緒に）\"));\n"
     "static float GXGearCCHudShot = 0.f;\n"),
    ("	TickRoleRequests();       // 🔴 段 6 ②: ネット越しのロールの依頼\n",
     "	TickRoleRequests();       // 🔴 段 6 ②: ネット越しのロールの依頼\n"
     "	if (GXGearCCRoleSwapTest != 0 && RoleSwapStep < 6)\n"
     "	{\n"
     "		// 🔴 docs/78 §5l-1 の台本（親の機械）\n"
     "		const AXGearCCGameState* Gr = AXGearCCGameState::Get(GetWorld());\n"
     "		AXGearCCPawn* Mr = PlayerPawn();\n"
     "		if (Gr && Mr && Gr->MatchStartTime >= 0.f)\n"
     "		{\n"
     "			const float Er = Gr->Elapsed(), Nr = Gr->Now();\n"
     "			if (RoleSwapStep == 0 && Er >= 3.f) { RoleSwapStep = 1; KeyInject(EKeys::E, true); UE_LOG(LogTemp, Warning, TEXT(\"[CC-ROLE] 乗り換えの台本: %s が E を押した（実キーの口）\"), Roles[FMath::Clamp(int32(Mr->RoleIdx), 0, RoleCount() - 1)].Name); }\n"
     "			else if (RoleSwapStep == 1 && Er >= 3.2f) { RoleSwapStep = 2; KeyInject(EKeys::E, false); }\n"
     "			else if (RoleSwapStep == 2 && Er >= 4.f) { RoleSwapStep = 3; RoleSwapR0 = Mr->Sk.BreakReadyAt - Nr; UE_LOG(LogTemp, Warning, TEXT(\"[CC-ROLE] 乗り換えの台本: E を使った直後の残り %.1f 秒\"), RoleSwapR0); }\n"
     "			else if (RoleSwapStep == 3 && Er >= 6.f) { RoleSwapStep = 4; AssignRole(Mr, 4, TEXT(\"乗り換えの台本 A → B\"), false); }\n"
     "			else if (RoleSwapStep == 4 && Er >= 7.f) { RoleSwapStep = 5; AssignRole(Mr, 0, TEXT(\"乗り換えの台本 B → A\"), false); }\n"
     "			else if (RoleSwapStep == 5 && Er >= 7.2f)\n"
     "			{\n"
     "				RoleSwapStep = 6;\n"
     "				const float R1 = Mr->Sk.BreakReadyAt - Nr;\n"
     "				UE_LOG(LogTemp, Warning, TEXT(\"[CC-ROLE] 乗り換えの台本: 戻った後の E の残り %.1f 秒（使った直後 %.1f）・奥の手 %.0f・倒れている %d ｜ %s（xgear.CCRoleCarry %d）\"),\n"
     "				       R1, RoleSwapR0, Mr->Sk.Ult, Mr->bDead ? 1 : 0, R1 > 0.5f ? TEXT(\"持ち越した = 満にならない\") : TEXT(\"満に戻った\"),\n"
     "				       int32(IConsoleManager::Get().FindConsoleVariable(TEXT(\"xgear.CCRoleCarry\")) ? IConsoleManager::Get().FindConsoleVariable(TEXT(\"xgear.CCRoleCarry\"))->GetInt() : -1));\n"
     "			}\n"
     "		}\n"
     "	}\n"),
])
edit("XGearCCGameMode.h", [("	bool bHudShotDone = false;   // xgear.CCHudShot\n",
                            "	bool bHudShotDone = false;   // xgear.CCHudShot\n	int32 RoleSwapStep = 0;      // xgear.CCRoleSwapTest（docs/78 §5l-1）\n	float RoleSwapR0 = 0.f;\n")])
print("ok p126")
