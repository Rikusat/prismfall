# -*- coding: utf-8 -*-
"""監査 段 4 波 4 B-1 の (e)(f) を動いた形で確かめる計器と試し（直しは p94 で入った。ここは計器だけ）:
   (f) ミラージュの分身の速さ: [CC-DECOY-REP] の行の終わりに「速さの倍率 本物 / 分身」（台本 14 のミラージュの分身 = 本物と同じ 1.25 のはず）
   (e) パルスは分身にも封印の旗: 台本 19 の並べた列で、2 回目の並びの直後にジャマー（人でない）が E を押す → 0.6 秒後に
       「J の敵で J から 16 m の内の 本物 / 分身 のうち、状態の旗 4 が立った数」を出す。分身は J の敵のチームの機体から出す（= パルスが当たる側）"""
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
s = rep(s, "	int32 TestPushCyc = -1, TestPushLeft = 0;   // 台本 19（押し合いの相手の一覧）\n",
        "	int32 TestPushCyc = -1, TestPushLeft = 0;   // 台本 19（押し合いの相手の一覧）\n"
        "	float TestPulseT = -1.f;                     // 台本 19: J が E を押した時刻（パルスが分身にも旗を立てるか）\n"
        "	TWeakObjectPtr<class AXGearCCPawn> TestPulseJ;\n", rel)
save(p, crlf, s)
print("ok", rel)

rel = os.path.join(X, "XGearCCSkills.cpp")
p, crlf, s = load(rel)
# (f) 速さの倍率を行の終わりに
s = rep(s, "	UE_LOG(LogTemp, Warning, TEXT(\"[CC-DECOY-REP] t=%.2f 分身 %s（元 %s・%s・ロール %d）: 比べた欄 名札 %d・動き %d（持ち主だけ・再生だけで除いた %d・位置などで除いた %s）｜ 違う名札の欄 %d: %s ｜ 違う動きの欄 %d: %s\"),\n",
        "	UE_LOG(LogTemp, Warning, TEXT(\"[CC-DECOY-REP] t=%.2f 分身 %s（元 %s・%s・ロール %d）: 比べた欄 名札 %d・動き %d（持ち主だけ・再生だけで除いた %d・位置などで除いた %s）｜ 違う名札の欄 %d: %s ｜ 違う動きの欄 %d: %s ｜ 速さの倍率 本物 %.2f・分身 %.2f\"),\n", rel)
s = rep(s, "	       DiffId.Num(), DiffId.Num() ? *FString::Join(DiffId, TEXT(\"・\")) : TEXT(\"—\"), DiffMove.Num(), DiffMove.Num() ? *FString::Join(DiffMove, TEXT(\"・\")) : TEXT(\"—\"));\n",
        "	       DiffId.Num(), DiffId.Num() ? *FString::Join(DiffId, TEXT(\"・\")) : TEXT(\"—\"), DiffMove.Num(), DiffMove.Num() ? *FString::Join(DiffMove, TEXT(\"・\")) : TEXT(\"—\"),\n"
        "	       Of->Move ? Of->Move->SpeedK : -1.f, D->Move ? D->Move->SpeedK : -1.f);   // 🔴 B-1 (f): ミラージュの分身は本物と同じ × 1.25（速さは複製の欄でなく動きで見える）\n", rel)
# (e) 台本 19: 分身は J の敵から出す・2 回目の並びの直後に J が E
s = rep(s, "				for (int32 k = 0; ND < 3 && k < NReal; ++k) { if (!Np[k]->bIsDecoy) { if (AXGearCCPawn* Dn = SpawnDecoy(Np[k], 0.f, 3.f)) { Np.Add(Dn); ++ND; } } }\n",
        "				// 分身は、ジャマー（人でない）の敵のチームの機体から出す = 2 回目の並びの後のパルスが当たる側（B-1 (e) の確かめ）\n"
        "				AXGearCCPawn* Jm = nullptr;\n"
        "				for (AXGearCCPawn* P : Np) { if (!P->bIsDecoy && P->RoleIdx == 4) { Jm = P; break; } }\n"
        "				for (int32 k = 0; ND < 3 && k < NReal; ++k) { if (!Np[k]->bIsDecoy && (!Jm || Np[k]->Team != Jm->Team)) { if (AXGearCCPawn* Dn = SpawnDecoy(Np[k], 0.f, 3.f)) { Np.Add(Dn); ++ND; } } }\n"
        "				if (Jm && TestPulseT < 0.f && Cyc >= 2) { TestPulseT = GS->Elapsed(); TestPulseJ = Jm; }   // 2 回目の並びの直後に E\n", rel)
s = rep(s, "			for (AXGearCCPawn* P : Np) { P->SetDrive(0.f, 0.f, true); }   // 止めておく（分身も）\n",
        "			for (AXGearCCPawn* P : Np) { P->SetDrive(0.f, 0.f, true); }   // 止めておく（分身も）\n"
        "			if (AXGearCCPawn* Jp = TestPulseJ.Get())\n"
        "			{\n"
        "				const float Pt = GS->Elapsed() - TestPulseT;\n"
        "				if (Jp->Move) { Jp->Move->bSkillE = (Pt >= 0.05f && Pt < 0.15f); }\n"
        "				if (Pt >= 0.6f && Pt < 0.6f + 1.f / 30.f && !TestPulseLogged)\n"
        "				{\n"
        "					TestPulseLogged = true;\n"
        "					int32 NR = 0, NRs = 0, ND2 = 0, NDs = 0;\n"
        "					for (TActorIterator<AXGearCCPawn> It(W); It; ++It)\n"
        "					{\n"
        "						AXGearCCPawn* E = *It;\n"
        "						if (E == Jp || E->bDead || E->IsActorBeingDestroyed() || E->Team == Jp->Team) { continue; }\n"
        "						if (FVector::Dist2D(E->GetActorLocation(), Jp->GetActorLocation()) > Skill::PulseRM * 100.f) { continue; }\n"
        "						if (E->bIsDecoy) { ++ND2; if (E->StatusBits & 4) { ++NDs; } }\n"
        "						else { ++NR; if (E->StatusBits & 4) { ++NRs; } }\n"
        "					}\n"
        "					UE_LOG(LogTemp, Warning, TEXT(\"[CC-SKILL] t=%.2f 台本 19: パルスの後 = 封印の旗が立った 本物 %d / %d 機・分身 %d / %d 体（%s の敵で 16 m の内）\"), MatchT(), NRs, NR, NDs, ND2, *Jp->GetName());\n"
        "				}\n"
        "			}\n", rel)
save(p, crlf, s)
print("ok", rel)

rel = os.path.join(X, "XGearCCRules.h")
p, crlf, s = load(rel)
s = rep(s, "	TWeakObjectPtr<class AXGearCCPawn> TestPulseJ;\n", "	TWeakObjectPtr<class AXGearCCPawn> TestPulseJ;\n	bool TestPulseLogged = false;\n", rel)
save(p, crlf, s)
print("ok", rel)
print("ok p95")
