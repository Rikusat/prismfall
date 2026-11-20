# -*- coding: utf-8 -*-
"""監査 段 4 波 4（net_audit_stage4_w4.md）の「直してから」3 件の計器だけ（🔴 直しは p94。先に直す前のビルドで、計器が違いを名指しする事を見る = 陰性対照）。
   B-1 影分身の見分け: 分身が出て 0.3 秒後に、サーバーで本物と分身の「敵のクライアントに届く欄」を全部比べる [CC-DECOY-REP]
        = GetLifetimeReplicatedProps（エンジンの分も）から、持ち主だけ・再生だけ・送らない欄を除いた全部。
        除く（名を出す）= 位置・向き・速度（ReplicatedMovement・AttachmentReplication・NetPose の Pos / Yaw / Vel）・Role / RemoteRole（エンジンが持ち主でない接続には SimulatedProxy に読み替える）。
        分ける = 名札の欄（同じであるべき = ゲートの行）と 動きの欄（StatusBits・BeamAlly・BeamFoe・NetPose.Flags = 行動で変わる）。自分を指す欄（Instigator）は「自分」どうしで同じと読む。
        前の台本 15 は 4 欄（HP・上限・鍵・状態の旗）だけを比べ、4 つとも構造上同じだった = 空振りの合格（docs/56 の類型 D）。
   B-2 押し合いの相手: 機体の側に「一覧に入った機体」を控える（PushListDbg）+ 台本 19 = 機体を詰めて並べ、接している組のうち一覧に無い組を数える。
   B-3 当てた敵の HP の送り残し: 台本 18 の偶数の周期に、同じ刻みで E0 へもう一度・別の敵 E1 へ 1 回（[CC-HPS] 二度当て）。"""
import io
import json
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


def rep_line(s, prefix, new_line, rel):
    hits = [m for m in re.finditer(r"(?m)^" + re.escape(prefix) + r"[^\n]*\n", s)]
    if len(hits) != 1:
        raise SystemExit("PATCH FAIL %s line-prefix expected 1 found %d :: %r" % (rel, len(hits), prefix[:90]))
    m = hits[0]
    return s[:m.start()] + new_line + s[m.end():]


def insert_before_line(s, prefix, block, rel):
    hits = [m for m in re.finditer(r"(?m)^" + re.escape(prefix), s)]
    if len(hits) != 1:
        raise SystemExit("PATCH FAIL %s insert-before expected 1 found %d :: %r" % (rel, len(hits), prefix[:90]))
    i = hits[0].start()
    return s[:i] + block + s[i:]


# ================================================================ XGearCCPawn.h
rel = os.path.join(X, "XGearCCPawn.h")
p, crlf, s = load(rel)
s = rep(s, "	TWeakObjectPtr<AXGearCCPawn> DecoyOf;\n",
        "	TWeakObjectPtr<AXGearCCPawn> DecoyOf;\n"
        "	float DecoyBornAt = 0.f;          // 出た時刻（サーバー）\n"
        "	bool bDecoyRepChecked = false;    // 敵に届く欄の比べを済ませた（[CC-DECOY-REP]・監査 段 4 波 4 B-1）\n", rel)
s = rep_line(s, "	int8 PushApplied = -1;",
             "	int8 PushApplied = -1;            // 船体の箱の Pawn のチャンネルの応答を切り替えた印（−1 = まだ）\n"
             "	TArray<TWeakObjectPtr<AXGearCCPawn>> PushListDbg;   // 計器（台本 19・監査 段 4 波 4 B-2）: 押し合いの相手の一覧に入った機体\n", rel)
save(p, crlf, s)
print("ok", rel)

# ================================================================ XGearCCPawn.cpp（押し合いの一覧の控え）
rel = os.path.join(X, "XGearCCPawn.cpp")
p, crlf, s = load(rel)
s = rep(s, "		Move->NOthers = 0;\n", "		Move->NOthers = 0;\n		PushListDbg.Reset();\n", rel)
s = rep(s, "				++Move->NOthers;\n", "				PushListDbg.Add(*It);\n				++Move->NOthers;\n", rel)
save(p, crlf, s)
print("ok", rel)

# ================================================================ 規則
rel = os.path.join(X, "XGearCCRules.h")
p, crlf, s = load(rel)
s = rep(s, "	int32 TestHpCyc = -1, TestHpSlot = -1;\n",
        "	int32 TestHpCyc = -1, TestHpSlot = -1;\n"
        "	int32 TestPushCyc = -1, TestPushLeft = 0;   // 台本 19（押し合いの相手の一覧）\n"
        "	void CompareDecoyRep(class AXGearCCPawn* D, class AXGearCCPawn* Of);   // 🔴 監査 段 4 波 4 B-1: 分身と本物の、敵のクライアントに届く欄を全部比べる\n"
        "	int32 DecoyRepChecked = 0, DecoyRepIdDiff = 0;   // 証人\n", rel)
save(p, crlf, s)
print("ok", rel)

rel = os.path.join(X, "XGearCCSkills.cpp")
p, crlf, s = load(rel)
s = rep(s, "#include \"EngineUtils.h\"\n", "#include \"EngineUtils.h\"\n#include \"Net/UnrealNetwork.h\"\n#include \"UObject/UnrealType.h\"\n", rel)
s = rep(s, "	D->DecoyEndTime = Now() + Skill::CloneSec;\n", "	D->DecoyEndTime = Now() + Skill::CloneSec;\n	D->DecoyBornAt = Now();\n", rel)
s = rep(s, "			D->Destroy();\n			DecoyList.RemoveAt(i);\n		}\n	}\n	// 味方に見える分身の一覧（味方だけに配る器）\n",
        "			D->Destroy();\n			DecoyList.RemoveAt(i);\n		}\n"
        "		else if (!D->bDecoyRepChecked && Now() - D->DecoyBornAt >= 0.3f) { D->bDecoyRepChecked = true; CompareDecoyRep(D, Of); }   // 出て 0.3 秒後（姿の欄が埋まった後）に 1 回\n"
        "	}\n	// 味方に見える分身の一覧（味方だけに配る器）\n", rel)
CMP = r'''void UXGearCCRules::CompareDecoyRep(AXGearCCPawn* D, AXGearCCPawn* Of)
{
	// 🔴 監査 段 4 波 4 B-1: 分身と本物の「敵のクライアントに届く欄」を全部比べる（選んだ欄でなく = 前の台本 15 は 4 欄だけで、構造上同じだった）
	//    比べる = 複製の欄の全部（GetLifetimeReplicatedProps = エンジンの分も）から、持ち主だけ・再生だけ・送らない欄を除いた物
	//    除く（名を出す）= 位置・向き・速度（ReplicatedMovement・AttachmentReplication・NetPose の Pos / Yaw / Vel）・Role / RemoteRole（エンジンが持ち主でない接続には SimulatedProxy に読み替えて送る）
	//    分ける = 名札の欄（同じであるべき）と 動きの欄（行動で変わる = StatusBits・BeamAlly・BeamFoe・NetPose.Flags）。自分を指す欄（Instigator = 機体そのもの）は「自分」どうしで同じと読む
	if (!D || !Of) { return; }
	UClass* C = D->GetClass();
	C->SetUpRuntimeReplicationData();
	TArray<FLifetimeProperty> LPs;
	D->GetLifetimeReplicatedProps(LPs);
	int32 NId = 0, NMove = 0, NSkip = 0;
	TArray<FString> DiffId, DiffMove, Skipped;
	auto IsMoveField = [](const FString& N) { return N == TEXT("StatusBits") || N == TEXT("BeamAlly") || N == TEXT("BeamFoe") || N == TEXT("NetPose.Flags"); };
	auto Same = [&](const FProperty* Pr, const void* A, const void* B, int32 Idx) -> bool
	{
		if (const FObjectPropertyBase* Op = CastField<FObjectPropertyBase>(Pr))
		{
			const UObject* Pa = Op->GetObjectPropertyValue_InContainer(A, Idx);
			const UObject* Pb = Op->GetObjectPropertyValue_InContainer(B, Idx);
			if (Pa == Of && Pb == D) { return true; }   // 自分を指す（Instigator）
			return Pa == Pb;
		}
		return Pr->Identical_InContainer(A, B, Idx);
	};
	for (const FLifetimeProperty& LP : LPs)
	{
		if (!C->ClassReps.IsValidIndex(LP.RepIndex)) { continue; }
		const FRepRecord& RR = C->ClassReps[LP.RepIndex];
		const FProperty* Pr = RR.Property;
		if (!Pr) { continue; }
		const FString Nm = Pr->GetName();
		const UStruct* Ow = Pr->GetOwnerStruct();
		const FString Full = FString::Printf(TEXT("%s::%s"), Ow ? *Ow->GetName() : TEXT("?"), *Nm);
		const ELifetimeCondition Cd = LP.Condition;
		if (Cd == COND_OwnerOnly || Cd == COND_AutonomousOnly || Cd == COND_ReplayOrOwner || Cd == COND_ReplayOnly || Cd == COND_Never) { ++NSkip; continue; }   // 敵には届かない
		if (Nm == TEXT("ReplicatedMovement") || Nm == TEXT("AttachmentReplication") || Nm == TEXT("Role") || Nm == TEXT("RemoteRole")) { Skipped.AddUnique(Nm); continue; }
		if (Nm == TEXT("NetPose"))
		{
			const FStructProperty* Sp = CastField<FStructProperty>(Pr);
			if (!Sp) { continue; }
			const void* A = Sp->ContainerPtrToValuePtr<void>(Of, RR.Index);
			const void* B = Sp->ContainerPtrToValuePtr<void>(D, RR.Index);
			for (TFieldIterator<FProperty> Fi(Sp->Struct); Fi; ++Fi)
			{
				const FString Sub = FString::Printf(TEXT("NetPose.%s"), *Fi->GetName());
				if (Fi->GetName() == TEXT("Pos") || Fi->GetName() == TEXT("Yaw") || Fi->GetName() == TEXT("Vel")) { Skipped.AddUnique(Sub); continue; }
				const bool bMv = IsMoveField(Sub);
				if (bMv) { ++NMove; } else { ++NId; }
				if (!Same(*Fi, A, B, 0)) { (bMv ? DiffMove : DiffId).Add(Sub); }
			}
			continue;
		}
		const bool bMv = IsMoveField(Nm);
		if (bMv) { ++NMove; } else { ++NId; }
		if (!Same(Pr, Of, D, RR.Index)) { (bMv ? DiffMove : DiffId).Add(Full); }
	}
	++DecoyRepChecked;
	DecoyRepIdDiff += DiffId.Num();
	UE_LOG(LogTemp, Warning, TEXT("[CC-DECOY-REP] t=%.2f 分身 %s（元 %s・%s・ロール %d）: 比べた欄 名札 %d・動き %d（持ち主だけ・再生だけで除いた %d・位置などで除いた %s）｜ 違う名札の欄 %d: %s ｜ 違う動きの欄 %d: %s"),
	       MatchT(), *D->GetName(), *Of->GetName(), Of->IsPlayerControlled() ? TEXT("人") : TEXT("bot"), Of->RoleIdx, NId, NMove, NSkip, *FString::Join(Skipped, TEXT("・")),
	       DiffId.Num(), DiffId.Num() ? *FString::Join(DiffId, TEXT("・")) : TEXT("—"), DiffMove.Num(), DiffMove.Num() ? *FString::Join(DiffMove, TEXT("・")) : TEXT("—"));
}

'''
s = insert_before_line(s, "void UXGearCCRules::PopDecoy(", CMP, rel)
# ---- 台本 18: 二度当て（B-3 の確かめ）
s = rep(s, "					for (AXGearCCPawn* P : { E0, A1 }) { if (P->HP < 300.f) { P->HP = P->MaxHP; } }\n",
        "					for (AXGearCCPawn* P : { E0, A1, E1 }) { if (P->HP < 300.f) { P->HP = P->MaxHP; } }\n", rel)
s = rep(s, "					       El, *Tag(E0), D0, HPq(E0), *Tag(E1), *Tag(A1), D1, HPq(A1), bPut ? 1 : 0);\n",
        "					       El, *Tag(E0), D0, HPq(E0), *Tag(E1), *Tag(A1), D1, HPq(A1), bPut ? 1 : 0);\n"
        "					if (Cyc % 2 == 0)\n"
        "					{\n"
        "						// 🔴 監査 段 4 波 4 B-3 の確かめ: 同じ刻みに E0 へもう一度（0.1 秒の間引きの窓の内 = 送り残し）→ 別の敵 E1 へ 1 回（相手が替わる）\n"
        "						const float D0b = ApplyDamage(E0, 25.f, H, TEXT(\"試し 18\"));\n"
        "						const float D2 = ApplyDamage(E1, 30.f, H, TEXT(\"試し 18\"));\n"
        "						UE_LOG(LogTemp, Warning, TEXT(\"[CC-HPS] t=%.2f 二度当て: 人 → %s もう一度 %.0f（残り %d）・別の敵 %s %.0f（残り %d）\"), El, *Tag(E0), D0b, HPq(E0), *Tag(E1), D2, HPq(E1));\n"
        "					}\n", rel)
# ---- 台本 19: 押し合いの相手の一覧（B-2 の確かめ）
TEST19 = r'''	// ---- 試し（台本 19 = 押し合いの相手の一覧・監査 段 4 波 4 B-2）: 3 秒ごとに、人でない機体の全部 + 分身 3 体を、周回の道の上に 1.5 m 刻みで 1 列に並べ、
	//      置いた次の回りから 3 回、「接している組（船体の半径の和より近い）のうち、押し合いの相手の一覧に入っていない組」を数える
	if (RuleTestMode() == 19 && InPlay())
	{
		const UXGearCCBoard* Bd = UXGearCCBoard::Get(W);
		if (Bd && Bd->Loops.Num() > 0 && Bd->Loops[0].Pts.Num() >= 2 && GS->Elapsed() >= 4.f)
		{
			TArray<AXGearCCPawn*> Np;
			for (TActorIterator<AXGearCCPawn> It(W); It; ++It) { if (!It->IsPlayerControlled() && !It->bDead && It->Move && It->MaxHP > 0.f && !It->IsActorBeingDestroyed()) { Np.Add(*It); } }
			Np.Sort([](const AXGearCCPawn& A, const AXGearCCPawn& B) { return A.GetUniqueID() < B.GetUniqueID(); });
			const int32 Cyc = FMath::FloorToInt(GS->Elapsed() / 3.f);
			if (Cyc != TestPushCyc)
			{
				TestPushCyc = Cyc;
				int32 ND = 0;
				for (AXGearCCPawn* P : Np) { if (P->bIsDecoy) { ++ND; } }
				const int32 NReal = Np.Num() - ND;
				for (int32 k = 0; ND < 3 && k < NReal; ++k) { if (!Np[k]->bIsDecoy) { if (AXGearCCPawn* Dn = SpawnDecoy(Np[k], 0.f, 3.f)) { Np.Add(Dn); ++ND; } } }
				const FVector2D S0 = FVector2D(Bd->Loops[0].Pts[0]), S1 = FVector2D(Bd->Loops[0].Pts[1]);
				const FVector2D Dir = (S1 - S0).GetSafeNormal();
				for (int32 k = 0; k < Np.Num(); ++k) { Np[k]->PlaceAt(S0 + Dir * (1.5f * float(k)), 0.f); }
				TestPushLeft = 4;
				UE_LOG(LogTemp, Warning, TEXT("[CC-SKILL] t=%.2f 台本 19: %d 機を 1.5 m 刻みで 1 列に並べた（分身 %d）"), MatchT(), Np.Num(), ND);
			}
			for (AXGearCCPawn* P : Np) { P->SetDrive(0.f, 0.f, true); }   // 止めておく（分身も）
			if (TestPushLeft > 0)
			{
				--TestPushLeft;
				if (TestPushLeft < 3)   // 置いた回りは前の一覧のまま = 次の回りから数える
				{
					int32 NC = 0, NMiss = 0, NFull = 0, NAll = 0;
					for (TActorIterator<AXGearCCPawn> It(W); It; ++It)
					{
						AXGearCCPawn* P = *It;
						if (P->bDead || P->IsActorBeingDestroyed() || !P->Move || !P->Move->bPushOn || !P->Hull) { continue; }
						++NAll;
						if (P->Move->NOthers >= 8) { ++NFull; }
						const FVector A = P->Hull->GetComponentLocation();
						const FVector Ea = P->Hull->GetScaledBoxExtent();
						for (TActorIterator<AXGearCCPawn> Jt(W); Jt; ++Jt)
						{
							AXGearCCPawn* O = *Jt;
							if (O == P || O->bDead || O->IsActorBeingDestroyed() || !O->Hull) { continue; }
							const FVector B = O->Hull->GetComponentLocation();
							if (FMath::Abs(A.Z - B.Z) > 300.f) { continue; }
							const FVector Eb = O->Hull->GetScaledBoxExtent();
							const float Rs = 0.5f * float(Ea.X + Ea.Y) + 0.5f * float(Eb.X + Eb.Y);
							if (FVector2D::Distance(FVector2D(A.X, A.Y), FVector2D(B.X, B.Y)) >= Rs) { continue; }
							++NC;
							if (!P->PushListDbg.Contains(O)) { ++NMiss; }
						}
					}
					UE_LOG(LogTemp, Warning, TEXT("[CC-SKILL] t=%.2f 台本 19: 接している組 %d・押し合いの相手の一覧に無い組 %d・一覧が 8 で埋まった機体 %d ｜ 押し合う機体 %d"), MatchT(), NC, NMiss, NFull, NAll);
				}
			}
		}
	}
'''
s = insert_before_line(s, "	// ---- 試し（台本 7 = 形 A の T4a）", TEST19, rel)
save(p, crlf, s)
print("ok", rel)

# ================================================================ 台帳（分身のサーバーだけの欄）
rp = os.path.join(REPO, "data", "cc_net_registry.json")
reg = json.load(io.open(rp, encoding="utf-8"))
n = 0
for e in reg["server_only_writes"]:
    if e["pattern"] == r"(->|\.)(bIsDecoy|DecoyEndTime|DecoyOf)\s*=[^=]":
        e["pattern"] = r"(->|\.)(bIsDecoy|DecoyEndTime|DecoyOf|DecoyBornAt|bDecoyRepChecked)\s*=[^=]"
        n += 1
if n != 1:
    raise SystemExit("PATCH FAIL registry: decoy pattern %d" % n)
io.open(rp, "w", encoding="utf-8", newline="\n").write(json.dumps(reg, ensure_ascii=False, indent=1) + "\n")
print("ok registry")
print("ok p93")
