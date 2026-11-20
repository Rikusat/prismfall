# -*- coding: utf-8 -*-
"""§5k-3 の陰性対照の場面 = 台本 21（xgear.CCRuleTest 21）。台本 14 では分身が本物と一緒にコアの内部（壁で囲んだ筒）に閉じ込められ、
   「名札の同じ機体のうち内部がちょうど 1」が 1351 回りで 0 回 = 見分ける機会が無かった（陰性対照が空振りになる）。
   台本 21: B のジャマー（J）をコアの内部の床（中心から 4 m）に置いて止め、4 秒に Q（分身 2）→ 4.3 秒に分身をコアの外（30 m 先）へ置いて止める
   = 本物だけが内部（制圧の秒が増える）・分身は外。ほかの bot は止める（分身を撃ち割らない）。"""
import os
REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", ".."))
p = os.path.join(REPO, "tools", "ue", "cpp_src", "XGear", "XGearCCRules.cpp")
raw = open(p, "rb").read()
crlf = b"\r\n" in raw
s = raw.decode("utf-8").replace("\r\n", "\n")
a = "	if (GXGearCCRuleTest == 14 && InPlay())\n	{\n"
assert s.count(a) == 1
b = r'''	if (GXGearCCRuleTest == 21 && InPlay())
	{
		// 台本 21（docs/78 §5k-3 の陰性対照の場面）: 本物のジャマーだけがコアの内部・名札の同じ分身はコアの外
		AXGearCCPawn* J = nullptr;
		for (const FHome& H : Homes) { if (AXGearCCPawn* P = H.P.Get()) { if (!P->IsPlayerControlled() && P->Team == 1 && P->RoleIdx == 4 && !J) { J = P; } } }
		if (!J || !J->Move) { return; }
		const float T = GS->Elapsed();
		for (const FHome& H : Homes) { if (AXGearCCPawn* P = H.P.Get()) { if (P != J && !P->IsPlayerControlled()) { P->SetDrive(0.f, 0.f, true); if (P->Move) { P->Move->bFire = false; } } } }   // ほかの bot は止める（分身を撃ち割らない）
		J->SetDrive(0.f, 0.f, true);
		J->Move->bSkillQ = (T >= 4.f && T < 4.1f);
		if (TestStep == 0 && T >= 3.f)
		{
			float ZF = 0.f;
			if (J->InteriorFloorZM(ZF)) { J->PlaceAtLevel(FVector2D(4.f, 0.f), 180.f, ZF); } else { J->PlaceAt(FVector2D(4.f, 0.f), 180.f); }
			++TestStep;
			UE_LOG(LogTemp, Warning, TEXT("[CC-SKILL] t=%.2f 台本 21: J（%s）をコアの内部の床に置いた（内部 %d）"), MatchT(), *J->NameTag, InCore(J) ? 1 : 0);
		}
		else if (TestStep == 1 && T >= 4.3f)
		{
			int32 K = 0;
			for (const TWeakObjectPtr<AXGearCCPawn>& Dw : DecoyList)
			{
				AXGearCCPawn* D = Dw.Get();
				if (!D || D->DecoyOf.Get() != J) { continue; }
				D->PlaceAt(FVector2D(30.f + 4.f * float(K), 20.f), 0.f);
				D->SetDrive(0.f, 0.f, true);
				++K;
			}
			++TestStep;
			UE_LOG(LogTemp, Warning, TEXT("[CC-SKILL] t=%.2f 台本 21: 分身 %d 体をコアの外へ置いた（本物だけが内部 = 内部 %d）"), MatchT(), K, InCore(J) ? 1 : 0);
		}
		else if (TestStep == 2 && T >= 10.5f)
		{
			++TestStep;
			UE_LOG(LogTemp, Warning, TEXT("[CC-SKILL] t=%.2f 台本 21: 台本の終わり（分身は 6 秒で消える）"), MatchT());
			LogDecoyTab(TEXT("台本 21 の終わり"));
		}
		for (const TWeakObjectPtr<AXGearCCPawn>& Dw : DecoyList) { if (AXGearCCPawn* D = Dw.Get()) { if (TestStep >= 2) { D->SetDrive(0.f, 0.f, true); } } }
		return;
	}
'''
s = s.replace(a, b + a)
if crlf:
    s = s.replace("\n", "\r\n")
open(p, "wb").write(s.encode("utf-8"))
print("ok p117")
