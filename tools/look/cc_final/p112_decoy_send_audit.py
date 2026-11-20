# -*- coding: utf-8 -*-
"""監査 段 6 B-1・C-1 の「直す前に計器で再現」= 計器だけを足す（直しは p113）。
   B-1: [CC-DECOY-REP] は分身が出て 0.3 秒後の 1 回だけ = 「写した直後」に比べていた（構造上いつも同じ = 空振りの合格）。
        → 規則の回りの終わり（成績が進んだ後 = 送る直前）に、生きている分身を毎回り比べて、名札の欄の違いを欄ごとに数える。
          集計の行 = [CC-DECOY-REP] 送る直前（毎回り）: 比べた回数 N・名札の欄の違い = 欄=回数…（分身が消えた・割れた・試合の終わりに出す）
   C-1: スタンビームの「使った回数」が相手を探している間毎刻み増える疑い → 導線の台本 3（xgear.CCFlowRig 3）= サポートを選び、相手の居ない所で E を 3 秒押し続ける。
        音の数（[CC-SOUND] 試合の終わりの beam_stun）で数える。"""
import os
import re

REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", ".."))
X = os.path.join("tools", "ue", "cpp_src", "XGear")


def load(rel):
    p = os.path.join(REPO, rel)
    raw = open(p, "rb").read()
    return p, (b"\r\n" in raw), raw.decode("utf-8").replace("\r\n", "\n")


def save(p, crlf, s):
    if crlf:
        s = s.replace("\n", "\r\n")
    open(p, "wb").write(s.encode("utf-8"))


def rep(s, old, new, rel):
    c = s.count(old)
    if c != 1:
        raise SystemExit("PATCH FAIL %s expected 1 found %d :: %r" % (rel, c, old[:90]))
    return s.replace(old, new)


rel = os.path.join(X, "XGearCCRules.h")
p, crlf, s = load(rel)
s = rep(s, "	void CompareDecoyRep(class AXGearCCPawn* D, class AXGearCCPawn* Of);",
        "	void CompareDecoyRep(class AXGearCCPawn* D, class AXGearCCPawn* Of, bool bQuiet = false, TArray<FString>* OutDiff = nullptr);", rel)
s = rep(s, "	int32 DecoyRepChecked = 0, DecoyRepIdDiff = 0;   // 証人\n",
        "	int32 DecoyRepChecked = 0, DecoyRepIdDiff = 0;   // 証人\n"
        "	// 🔴 監査 段 6 B-1: 送る直前（規則の回りの終わり）に毎回り比べる = 写した直後の 1 回では見えない違い（1 刻みの遅れ）を数える\n"
        "	void AuditDecoyRepSend();\n"
        "	void LogDecoyRepSend(const TCHAR* Why);\n"
        "	TMap<FString, int32> DecoyRepSendDiff;\n"
        "	int32 DecoyRepSendN = 0;\n", rel)
save(p, crlf, s)
print("ok", rel)

rel = os.path.join(X, "XGearCCSkills.cpp")
p, crlf, s = load(rel)
s = rep(s, "void UXGearCCRules::CompareDecoyRep(AXGearCCPawn* D, AXGearCCPawn* Of)\n",
        "void UXGearCCRules::CompareDecoyRep(AXGearCCPawn* D, AXGearCCPawn* Of, bool bQuiet, TArray<FString>* OutDiff)\n", rel)
s = rep(s, "	++DecoyRepChecked;\n	DecoyRepIdDiff += DiffId.Num();\n",
        "	if (bQuiet) { if (OutDiff) { *OutDiff = DiffId; } return; }   // 🔴 監査 段 6 B-1: 送る直前の毎回りの比べ（集計は呼ぶ側）\n"
        "	++DecoyRepChecked;\n	DecoyRepIdDiff += DiffId.Num();\n", rel)
s = rep(s, "			D->Destroy();\n			DecoyList.RemoveAt(i);\n		}\n",
        "			D->Destroy();\n			DecoyList.RemoveAt(i);\n			LogDecoyRepSend(TEXT(\"分身が消えた\"));\n		}\n", rel)
s = rep(s, "	Decoy->Destroy();\n}\n",
        "	Decoy->Destroy();\n	LogDecoyRepSend(TEXT(\"分身が割れた\"));\n}\n"
        "\n"
        "// 🔴 監査 段 6 B-1: 規則の回りの終わり（成績・制圧が進んだ後 = 送る直前）に、生きている分身を毎回り比べる\n"
        "void UXGearCCRules::AuditDecoyRepSend()\n"
        "{\n"
        "	for (const TWeakObjectPtr<AXGearCCPawn>& Dw : DecoyList)\n"
        "	{\n"
        "		AXGearCCPawn* D = Dw.Get();\n"
        "		AXGearCCPawn* Of = D ? D->DecoyOf.Get() : nullptr;\n"
        "		if (!D || !Of || D->IsActorBeingDestroyed() || Now() - D->DecoyBornAt < 0.3f) { continue; }\n"
        "		TArray<FString> Df;\n"
        "		CompareDecoyRep(D, Of, true, &Df);\n"
        "		++DecoyRepSendN;\n"
        "		for (const FString& N : Df) { DecoyRepSendDiff.FindOrAdd(N) += 1; }\n"
        "	}\n"
        "}\n"
        "\n"
        "void UXGearCCRules::LogDecoyRepSend(const TCHAR* Why)\n"
        "{\n"
        "	if (DecoyRepSendN == 0) { return; }\n"
        "	FString Rows;\n"
        "	for (const TPair<FString, int32>& Kv : DecoyRepSendDiff) { Rows += FString::Printf(TEXT(\"%s%s=%d\"), Rows.IsEmpty() ? TEXT(\"\") : TEXT(\"・\"), *Kv.Key, Kv.Value); }\n"
        "	UE_LOG(LogTemp, Warning, TEXT(\"[CC-DECOY-REP] 送る直前（毎回り）%s: 比べた回数 %d・名札の欄の違い = %s\"), Why, DecoyRepSendN, Rows.IsEmpty() ? TEXT(\"—\") : *Rows);\n"
        "}\n", rel)
save(p, crlf, s)
print("ok", rel)

rel = os.path.join(X, "XGearCCRules.cpp")
p, crlf, s = load(rel)
s = rep(s, "	TickCore(Dt);\n	TickSubs(Dt);\n", "	TickCore(Dt);\n	TickSubs(Dt);\n	AuditDecoyRepSend();   // 🔴 監査 段 6 B-1: 送る直前に毎回り比べる\n", rel)
s = rep(s, "	LogFF(TEXT(\"試合の終わり\"));\n}\n", "	LogFF(TEXT(\"試合の終わり\"));\n	LogDecoyRepSend(TEXT(\"試合の終わり\"));\n}\n", rel)
save(p, crlf, s)
print("ok", rel)

# 導線の台本 3（スタンビームの空押し = C-1 の再現）
rel = os.path.join(X, "XGearCCGameMode.cpp")
p, crlf, s = load(rel)
s = rep(s, "RigPress(GXGearCCFlowRig == 2 ? EKeys::Four : EKeys::Five, GXGearCCFlowRig == 2 ? TEXT(\"4（オペレーター = 味方の bot が譲る）\") : TEXT(\"5（ジャマー）\"));",
        "RigPress(GXGearCCFlowRig == 3 ? EKeys::Three : (GXGearCCFlowRig == 2 ? EKeys::Four : EKeys::Five), GXGearCCFlowRig == 3 ? TEXT(\"3（サポート = 監査 C-1 の台本）\") : (GXGearCCFlowRig == 2 ? TEXT(\"4（オペレーター = 味方の bot が譲る）\") : TEXT(\"5（ジャマー）\")));", rel)
s = rep(s, "		if (GXGearCCFlowRig != 0 && GSf && GSf->Phase == EXGearCCPhase::Playing)\n		{\n			const float E = GSf->Elapsed();\n",
        "		if (GXGearCCFlowRig == 3 && GSf && GSf->Phase == EXGearCCPhase::Playing)\n"
        "		{\n"
        "			// 🔴 監査 段 6 C-1 の台本: 相手の居ない所で E（スタンビーム）を 3 秒押し続ける = 「使った」が 1 回だけか\n"
        "			const float E3 = GSf->Elapsed();\n"
        "			if (!bFlowRigFire && E3 >= 4.f) { bFlowRigFire = true; KeyInject(EKeys::E, true); UE_LOG(LogTemp, Warning, TEXT(\"[CC-FLOW-RIG] 試合で E を押し続ける（相手の居ない所・3 秒）\")); }\n"
        "			if (bFlowRigFire && !bFlowRigFireUp && E3 >= 7.f) { bFlowRigFireUp = true; KeyInject(EKeys::E, false); UE_LOG(LogTemp, Warning, TEXT(\"[CC-FLOW-RIG] E を離した\")); }\n"
        "		}\n"
        "		else if (GXGearCCFlowRig != 0 && GSf && GSf->Phase == EXGearCCPhase::Playing)\n		{\n			const float E = GSf->Elapsed();\n", rel)
save(p, crlf, s)
print("ok", rel)
print("ok p112")
