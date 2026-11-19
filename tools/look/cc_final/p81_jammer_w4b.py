# -*- coding: utf-8 -*-
"""段 4 波 4 その 2: ジャマー（Q ★ 影分身・E ジャミングパルス・F ミラージュ・特性 薄い影）+ 台本 14。
   - 分身 = 同じクラスの機体をサーバーが出す。🔴 「分身である」（bIsDecoy）は複製しない = 敵のクライアントには他機と同じ欄だけが届く（HP・ロール・機体の鍵・チーム = 本体と同じ）
       ・1 体は直進・1 体は舵を切る・6 秒で消える・本体が倒れたら消える
       ・敵の弾・スキルが 1 回当たると割れる（ApplyDamage の口）→ 撃った敵に 3 秒の印（ジャマーのチームの器）
       ・制圧・スキャン・回復・味方のビームの相手に数えない。味方には「分身」と分かる（味方だけに配る器の Decoys）
   - ジャミングパルス: r 16 m の敵に 3 秒の封印（スキルが使えない・ビームが切れる・出しているドローンが消える）。再使用 18 秒
   - ミラージュ: 30 m 以内の味方（自分も）に分身 1 体ずつ + 3 秒 速さ × 1.25
   - 薄い影: ジャマーに付く印の時間は半分"""
import io
import json
import os
REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", ".."))
X = os.path.join("tools", "ue", "cpp_src", "XGear")


def fix(rel, pairs):
    p = os.path.join(REPO, rel)
    raw = open(p, "rb").read()
    crlf = b"\r\n" in raw
    s = raw.decode("utf-8").replace("\r\n", "\n")
    for old, new in pairs:
        c = s.count(old)
        if c != 1:
            raise SystemExit("PATCH FAIL %s expected 1 found %d :: %r" % (rel, c, old[:90]))
        s = s.replace(old, new)
    if crlf:
        s = s.replace("\n", "\r\n")
    open(p, "wb").write(s.encode("utf-8"))
    print("ok", rel)


fix(os.path.join(X, "XGearCCTuning.h"), [
    ("		// ディフェンダー\n",
     "		// ジャマー\n"
     "		constexpr float CloneSec = 6.f, CloneCdSec = 16.f, CloneMarkSec = 3.f, CloneSteer = 0.6f;\n"
     "		constexpr float PulseRM = 16.f, PulseSec = 3.f, PulseCdSec = 18.f;\n"
     "		constexpr float MirageRM = 30.f, MirageSec = 3.f, MirageSpeedK = 1.25f;\n"
     "		constexpr float ThinShadowK = 0.5f;   // 薄い影: ジャマーに付く印の時間\n"
     "		// ディフェンダー\n"),
])
fix(os.path.join(X, "XGearCCPawn.h"), [
    ("	float ScanReadyAt = 0.f, DroneReadyAt = 0.f, RayFreeUntil = 0.f;",
     "	float CloneReadyAt = 0.f, PulseReadyAt = 0.f, MirageUntil = 0.f;   // ジャマー: 再使用 / 受ける側: ミラージュの速さの終わり\n"
     "	float ScanReadyAt = 0.f, DroneReadyAt = 0.f, RayFreeUntil = 0.f;"),
    ("	// ---- 🔴 段 4: スキル ----\n",
     "	// ---- 🔴 段 4 波 4: 影分身（サーバーだけの欄 = 🔴 複製しない。敵のクライアントには他機と同じ欄だけが届く）----\n"
     "	bool bIsDecoy = false;\n"
     "	float DecoyEndTime = 0.f;\n"
     "	TWeakObjectPtr<AXGearCCPawn> DecoyOf;\n"
     "	// ---- 🔴 段 4: スキル ----\n"),
])
fix(os.path.join(X, "XGearCCTeamState.h"), [
    ("	UPROPERTY(Replicated) TArray<FXGearCCLandPlan> Lands;    // 着地の予定（味方の画面にだけ描く）\n",
     "	UPROPERTY(Replicated) TArray<FXGearCCLandPlan> Lands;    // 着地の予定（味方の画面にだけ描く）\n"
     "	UPROPERTY(Replicated) TArray<TObjectPtr<AXGearCCPawn>> Decoys;   // 味方の影分身（味方の画面では「分身」と分かる。敵には届かない）\n"),
])
fix(os.path.join(X, "XGearCCTeamState.cpp"), [
    ("	DOREPLIFETIME(AXGearCCTeamState, Lands);\n", "	DOREPLIFETIME(AXGearCCTeamState, Lands);\n	DOREPLIFETIME(AXGearCCTeamState, Decoys);\n"),
])
fix(os.path.join(X, "XGearCCRules.h"), [
    ("	void TickAssault(AXGearCCPawn* P, float Dt, bool bCan, uint8 Edge);\n",
     "	void TickAssault(AXGearCCPawn* P, float Dt, bool bCan, uint8 Edge);\n"
     "	void TickJammer(AXGearCCPawn* P, float Dt, bool bCan, uint8 Edge);\n"
     "	void TickDecoys();\n"
     "	AXGearCCPawn* SpawnDecoy(AXGearCCPawn* Of, float Steer, float SideM);\n"
     "	void PopDecoy(AXGearCCPawn* Decoy, AXGearCCPawn* By);\n"
     "	void MarkFor(int32 TeamOfViewer, AXGearCCPawn* Target, float Sec);   // 印を付ける（薄い影 = ジャマーは半分）\n"
     "	TArray<TWeakObjectPtr<AXGearCCPawn>> DecoyList;\n"
     "	int32 DecoysMade = 0, DecoysPopped = 0, Silenced = 0;   // 証人（台本）\n"),
])
fix(os.path.join(X, "XGearCCRules.cpp"), [
    ("	if (!CanHarm(From, Target)) { return 0.f; }   // 🔴 敵対の効果の口（スキルの状態の付与も同じ関数を通る）\n",
     "	if (!CanHarm(From, Target)) { return 0.f; }   // 🔴 敵対の効果の口（スキルの状態の付与も同じ関数を通る）\n"
     "	if (Target->bIsDecoy) { PopDecoy(Target, From); return 0.f; }   // 🔴 段 4 波 4: 影分身は 1 回当たると割れる（撃った敵に印）\n"),
    ("	if (P->Move && P->Move->bFlying) { return false; }   // 🔴 段 4 波 3: 飛んでいる機体は制圧に数えない\n", "	if (P->Move && P->Move->bFlying) { return false; }   // 🔴 段 4 波 3: 飛んでいる機体は制圧に数えない\n	if (P->bIsDecoy) { return false; }                   // 🔴 段 4 波 4: 影分身は数えない\n"),
    ("			if (!It->bDead && !(It->Move && It->Move->bFlying) && FVector2D::Distance(", "			if (!It->bDead && !It->bIsDecoy && !(It->Move && It->Move->bFlying) && FVector2D::Distance("),
    ("void UXGearCCRules::TickTest()\n{\n",
     "void UXGearCCRules::TickTest()\n{\n"
     "	if (GXGearCCRuleTest == 14 && InPlay())\n"
     "	{\n"
     "		// 台本 14（スキル 波 4 = ジャマー）: B のジャマー（J）・B のアサルト（Ba）・A の人でない 3 機（E0 = 撃つ役・E1 = サポート・Eo = オペレーター）。コアの内部\n"
     "		//   4 = J が Q（分身 2）/ 5〜6 = E0 が分身を撃つ（割れる → E0 に 3 秒の印）/ 10 = 残りの分身が消える（6 秒）\n"
     "		//   12 = J が E（パルス: E1 は 11.7 m = 封印・E0 は 30 m = 掛からない）/ 13 = E1 が Q（封印の内 = 出ない）/ 16 = E1 が Q（出る）\n"
     "		//   20 = J が F（ミラージュ: J と Ba に分身 1 体ずつ + 速さ × 1.25 を 3 秒）/ 26 = Eo が Q（スキャン: J の印は半分 = 2.5 秒）\n"
     "		TArray<AXGearCCPawn*> A, B;\n"
     "		AXGearCCPawn* Human = nullptr;\n"
     "		for (const FHome& H : Homes) { if (AXGearCCPawn* P = H.P.Get()) { if (P->IsPlayerControlled()) { Human = P; } else { (P->Team == 0 ? A : B).Add(P); } } }\n"
     "		AXGearCCPawn* J = nullptr; AXGearCCPawn* Ba = nullptr; AXGearCCPawn* E1 = nullptr; AXGearCCPawn* Eo = nullptr; AXGearCCPawn* E0 = nullptr;\n"
     "		for (AXGearCCPawn* P : B) { if (P->RoleIdx == 4 && !J) { J = P; } else if (P->RoleIdx == 0 && !Ba) { Ba = P; } }\n"
     "		for (AXGearCCPawn* P : A) { if (P->RoleIdx == 2 && !E1) { E1 = P; } else if (P->RoleIdx == 3 && !Eo) { Eo = P; } else if (!E0) { E0 = P; } }\n"
     "		if (!J || !Ba || !E0 || !E1 || !Eo || !J->Move) { return; }\n"
     "		const float T = GS->Elapsed();\n"
     "		float ZF = 0.f;\n"
     "		const bool bLevel = J->InteriorFloorZM(ZF);\n"
     "		auto Put = [&](AXGearCCPawn* P, float Xm, float Ym, float Yaw) { if (bLevel) { P->PlaceAtLevel(FVector2D(Xm, Ym), Yaw, ZF); } else { P->PlaceAt(FVector2D(Xm, Ym), Yaw); } };\n"
     "		AXGearCCPawn* D0 = nullptr;\n"
     "		int32 NDec = 0;\n"
     "		for (const TWeakObjectPtr<AXGearCCPawn>& Dw : DecoyList) { if (Dw.IsValid()) { ++NDec; if (!D0) { D0 = Dw.Get(); } } }\n"
     "		const AXGearCCTeamState* TsA = TeamSt[0].Get();\n"
     "		const AXGearCCTeamState* TsB = TeamSt[1].Get();\n"
     "		auto Mark = [&](const TCHAR* What)\n"
     "		{\n"
     "			UE_LOG(LogTemp, Warning, TEXT(\"[CC-SKILL] t=%.2f 台本 %d: %s ｜ 分身 %d（出した %d・割れた %d）・B の器の印 %d・E0 の HP %.1f・E1 の状態 %d・封印した %d・Ba の速さ %.2f（最高速 %.2f）・A の器: J の印 %d・Ba の印 %d・味方に見える分身 %d\"), T, TestStep, What,\n"
     "			       NDec, DecoysMade, DecoysPopped, TsB ? TsB->Marks.Num() : -1, E0->HP, int32(E1->StatusBits), Silenced, Ba->Move ? Ba->Move->FwdSpeedMps : 0.f, Ba->Move ? Ba->Move->VMaxMps : 0.f,\n"
     "			       (TsA && TsA->IsMarked(J, Now())) ? 1 : 0, (TsA && TsA->IsMarked(Ba, Now())) ? 1 : 0, TsB ? TsB->Decoys.Num() : -1);\n"
     "			++TestStep;\n"
     "		};\n"
     "		auto PutAll = [&]() { Put(J, 14.f, 0.f, 180.f); Put(Ba, 14.f, 8.f, 180.f); Put(E0, -16.f, 0.f, 0.f); Put(E1, 4.f, 6.f, 0.f); Put(Eo, -16.f, 10.f, 0.f); if (Human) { Put(Human, 26.f, -8.f, 180.f); } Ba->SetDrive(0.f, 0.f, true); };\n"
     "		if (TestStep == 0 && T >= 3.f) { PutAll(); Mark(TEXT(\"置いた\")); }\n"
     "		else if (TestStep == 1 && T >= 4.5f) { Mark(TEXT(\"J が Q を押した後（分身 2）\")); }\n"
     "		else if (TestStep == 2 && T >= 6.3f) { Mark(TEXT(\"E0 が分身を撃った後（1 体 割れる・E0 に印・E0 の弾は J に当たっていない）\")); }\n"
     "		else if (TestStep == 3 && T >= 9.6f) { Mark(TEXT(\"印の 3 秒の後\")); }\n"
     "		else if (TestStep == 4 && T >= 10.4f) { Mark(TEXT(\"分身の 6 秒の後（分身 0）\")); }\n"
     "		else if (TestStep == 5 && T >= 11.8f) { PutAll(); Mark(TEXT(\"置き直した\")); }\n"
     "		else if (TestStep == 6 && T >= 13.5f) { Mark(TEXT(\"J が E を押した後・E1 が Q を押した後（E1 は封印 = ビームは出ない）\")); }\n"
     "		else if (TestStep == 7 && T >= 15.6f) { Mark(TEXT(\"封印の 3 秒の後\")); }\n"
     "		else if (TestStep == 8 && T >= 16.5f) { Mark(TEXT(\"E1 が Q を押した後（ビームが出る = 陽性対照）\")); }\n"
     "		else if (TestStep == 9 && T >= 19.8f) { PutAll(); J->Sk.Ult = 100.f; Mark(TEXT(\"置き直した・J の奥の手を満に\")); }\n"
     "		else if (TestStep == 10 && T >= 22.5f) { Mark(TEXT(\"J が F を押して 2.5 秒（分身 2・Ba の速さ × 1.25）\")); }\n"
     "		else if (TestStep == 11 && T >= 25.5f) { Mark(TEXT(\"ミラージュの 3 秒の後（Ba の速さは元）\")); Ba->SetDrive(0.f, 0.f, true); }\n"
     "		else if (TestStep == 12 && T >= 25.8f) { PutAll(); Mark(TEXT(\"置き直した（スキャンの前）\")); }\n"
     "		else if (TestStep == 13 && T >= 27.f) { Mark(TEXT(\"Eo がスキャンした 1 秒後（J も Ba も印）\")); }\n"
     "		else if (TestStep == 14 && T >= 29.f) { Mark(TEXT(\"3 秒後（J の印は消えている = 半分・Ba は残る）\")); }\n"
     "		else if (TestStep == 15 && T >= 31.5f) { Mark(TEXT(\"5.5 秒後（Ba の印も消えている）\")); }\n"
     "		else if (TestStep == 16 && T >= 32.f) { Mark(TEXT(\"台本の終わり\")); }\n"
     "		J->Move->bSkillQ = (T >= 4.f && T < 4.1f);\n"
     "		J->Move->bSkillE = (T >= 12.f && T < 12.1f);\n"
     "		J->Move->bSkillF = (T >= 20.f && T < 20.1f);\n"
     "		J->Move->FireYawDeg = 180.f; J->Move->FirePitchDeg = 0.f;\n"
     "		if (E1->Move) { E1->Move->bSkillQ = (T >= 13.f && T < 13.3f) || (T >= 16.f && T < 16.3f); const FRotator Re = (Eo->GetActorLocation() - E1->GetActorLocation()).Rotation(); E1->Move->FireYawDeg = Re.Yaw; E1->Move->FirePitchDeg = Re.Pitch; }\n"
     "		if (Eo->Move) { Eo->Move->bSkillQ = (T >= 26.f && T < 26.1f); }\n"
     "		if (E0->Move)\n"
     "		{\n"
     "			E0->Move->bFire = (T >= 5.f && T < 6.f) && D0 != nullptr;\n"
     "			if (D0) { const FRotator Rb = (D0->GetActorLocation() - (E0->GetActorLocation() + FVector(0.f, 0.f, 30.f))).Rotation(); E0->Move->FireYawDeg = Rb.Yaw; E0->Move->FirePitchDeg = Rb.Pitch; }\n"
     "		}\n"
     "		if (T >= 20.3f && T < 25.5f) { Ba->SetDrive(1.f, 1.f, false); }   // 円を描いて走る（速さだけを見る）\n"
     "		return;\n"
     "	}\n"),
])
fix(os.path.join(X, "XGearCCSkills.cpp"), [
    # 味方の相手・回復・スキャンは分身を数えない
    ("		if (T == P || T->bDead || (T->Team == P->Team) != bAlly) { continue; }\n		if (!bAlly && !CanHarm(P, T)) { continue; }   // 🔴 敵対の効果の口（拠点の安全地帯）\n",
     "		if (T == P || T->bDead || (T->Team == P->Team) != bAlly) { continue; }\n		if (bAlly && T->bIsDecoy) { continue; }   // 味方は分身と分かる = 繋がない\n		if (!bAlly && !CanHarm(P, T)) { continue; }   // 🔴 敵対の効果の口（拠点の安全地帯）\n"),
    ("			if (T == P || T->bDead || T->Team != P->Team || T->MaxHP <= 0.f) { continue; }\n", "			if (T == P || T->bDead || T->bIsDecoy || T->Team != P->Team || T->MaxHP <= 0.f) { continue; }\n"),
    ("	if (!Target || Target->bDead || Amount <= 0.f) { return 0.f; }\n	const float Done = FMath::Min(Amount, Target->MaxHP - Target->HP);\n", "	if (!Target || Target->bDead || Target->bIsDecoy || Amount <= 0.f) { return 0.f; }\n	const float Done = FMath::Min(Amount, Target->MaxHP - Target->HP);\n"),
    ("				if (It->bDead || It->Team == P->Team) { continue; }\n				if (FVector::Dist(It->GetActorLocation(), P->GetActorLocation()) > Skill::ScanRM * 100.f) { continue; }\n				Ts->ServerMark(*It, Now() + Skill::ScanSec);\n",
     "				if (It->bDead || It->bIsDecoy || It->Team == P->Team) { continue; }   // 🔴 影分身は映らない = 見破れる\n				if (FVector::Dist(It->GetActorLocation(), P->GetActorLocation()) > Skill::ScanRM * 100.f) { continue; }\n				MarkFor(P->Team, *It, Skill::ScanSec);\n"),
    # 突進・衝撃: 分身は口で割れる = その後は触らない
    ("			const float Dm = ApplyDamage(E, Skill::DashDamage, P, TEXT(\"ブレードラッシュ\"));\n", "			const float Dm = ApplyDamage(E, Skill::DashDamage, P, TEXT(\"ブレードラッシュ\"));\n			if (!IsValid(E) || E->IsActorBeingDestroyed()) { continue; }   // 影分身は割れた\n"),
    ("			ApplyDamage(E, Skill::ImpactDamage, P, TEXT(\"ゲートインパクト\"));\n			if (!E->bDead) {", "			ApplyDamage(E, Skill::ImpactDamage, P, TEXT(\"ゲートインパクト\"));\n			if (IsValid(E) && !E->IsActorBeingDestroyed() && !E->bDead) {"),
    ("void UXGearCCRules::EnsureTeamStates()\n",
     "void UXGearCCRules::MarkFor(int32 TeamOfViewer, AXGearCCPawn* Target, float Sec)\n"
     "{\n"
     "	AXGearCCTeamState* Ts = TeamSt[FMath::Clamp(TeamOfViewer, 0, 1)].Get();\n"
     "	if (!Ts || !Target) { return; }\n"
     "	Ts->ServerMark(Target, Now() + Sec * ((Target->RoleIdx == 4) ? Skill::ThinShadowK : 1.f));   // 薄い影: ジャマーに付く印は半分\n"
     "	++MarksMade;\n"
     "}\n"
     "\n"
     "AXGearCCPawn* UXGearCCRules::SpawnDecoy(AXGearCCPawn* Of, float Steer, float SideM)\n"
     "{\n"
     "	UWorld* W = GetWorld();\n"
     "	if (!W || !Of || !Of->Move) { return nullptr; }\n"
     "	FActorSpawnParameters SP;\n"
     "	SP.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;\n"
     "	const FVector Loc = Of->GetActorLocation() + Of->GetActorRightVector() * (SideM * 100.f);\n"
     "	AXGearCCPawn* D = W->SpawnActor<AXGearCCPawn>(Of->GetClass(), Loc, Of->GetActorRotation(), SP);\n"
     "	if (!D) { return nullptr; }\n"
     "	// 🔴 敵のクライアントに届く欄は本体と同じ（チーム・ロール・機体の鍵・HP）。「分身である」はサーバーだけ\n"
     "	D->bIsDecoy = true;\n"
     "	D->DecoyOf = Of;\n"
     "	D->DecoyEndTime = Now() + Skill::CloneSec;\n"
     "	D->Configure(Of->Team, Of->RoleIdx, Of->GearKey);\n"
     "	D->MaxHP = Of->MaxHP;\n"
     "	D->HP = Of->HP;\n"
     "	D->SetDrive(1.f, Steer, false);\n"
     "	if (D->Move) { D->Move->Velocity = Of->Move->Velocity; }\n"
     "	DecoyList.Add(D);\n"
     "	++DecoysMade;\n"
     "	return D;\n"
     "}\n"
     "\n"
     "void UXGearCCRules::PopDecoy(AXGearCCPawn* Decoy, AXGearCCPawn* By)\n"
     "{\n"
     "	if (!Decoy || !Decoy->bIsDecoy || Decoy->IsActorBeingDestroyed()) { return; }\n"
     "	++DecoysPopped;\n"
     "	if (By) { MarkFor(Decoy->Team, By, Skill::CloneMarkSec); }   // 撃った敵に 3 秒の印（分身の側のチームに見える）\n"
     "	UE_LOG(LogTemp, Warning, TEXT(\"[CC-SKILL] t=%.2f 影分身が割れた（%s の分身 ← %s）\"), MatchT(), Decoy->DecoyOf.IsValid() ? *Decoy->DecoyOf->GetName() : TEXT(\"?\"), By ? *By->GetName() : TEXT(\"—\"));\n"
     "	Decoy->Destroy();\n"
     "}\n"
     "\n"
     "void UXGearCCRules::TickDecoys()\n"
     "{\n"
     "	for (int32 i = DecoyList.Num() - 1; i >= 0; --i)\n"
     "	{\n"
     "		AXGearCCPawn* D = DecoyList[i].Get();\n"
     "		if (!D || D->IsActorBeingDestroyed()) { DecoyList.RemoveAt(i); continue; }\n"
     "		AXGearCCPawn* Of = D->DecoyOf.Get();\n"
     "		if (Now() >= D->DecoyEndTime || !Of || Of->bDead)\n"
     "		{\n"
     "			UE_LOG(LogTemp, Warning, TEXT(\"[CC-SKILL] t=%.2f 影分身が消えた（%s）\"), MatchT(), (Now() >= D->DecoyEndTime) ? TEXT(\"時間\") : TEXT(\"本体が倒れた\"));\n"
     "			D->Destroy();\n"
     "			DecoyList.RemoveAt(i);\n"
     "		}\n"
     "	}\n"
     "	// 味方に見える分身の一覧（味方だけに配る器）\n"
     "	for (int32 t = 0; t < 2; ++t)\n"
     "	{\n"
     "		AXGearCCTeamState* Ts = TeamSt[t].Get();\n"
     "		if (!Ts) { continue; }\n"
     "		TArray<TObjectPtr<AXGearCCPawn>> Cur;\n"
     "		for (const TWeakObjectPtr<AXGearCCPawn>& Dw : DecoyList) { if (Dw.IsValid() && Dw->Team == t) { Cur.Add(Dw.Get()); } }\n"
     "		if (Cur != Ts->Decoys) { Ts->Decoys = Cur; }\n"
     "	}\n"
     "}\n"
     "\n"
     "void UXGearCCRules::TickJammer(AXGearCCPawn* P, float Dt, bool bCan, uint8 Edge)\n"
     "{\n"
     "	UWorld* W = GetWorld();\n"
     "	FXGearCCSkillState& K = P->Sk;\n"
     "	const float T = MatchT();\n"
     "	// ---- Q ★ 影分身: 2 体（1 体は直進・1 体は舵を切る）・6 秒 ----\n"
     "	if (bCan && (Edge & 1) != 0)\n"
     "	{\n"
     "		if (Now() < K.CloneReadyAt) { UE_LOG(LogTemp, Warning, TEXT(\"[CC-SKILL] t=%.2f 影分身 %s → 使えない（再使用まで %.1f 秒）\"), T, *P->GetName(), K.CloneReadyAt - Now()); }\n"
     "		else\n"
     "		{\n"
     "			const float Sg = (P->Move->Steer >= 0.f) ? -1.f : 1.f;   // 本体の舵と反対へ\n"
     "			SpawnDecoy(P, 0.f, 3.f);\n"
     "			SpawnDecoy(P, Sg * Skill::CloneSteer, -3.f);\n"
     "			K.CloneReadyAt = Now() + Skill::CloneCdSec;\n"
     "			UE_LOG(LogTemp, Warning, TEXT(\"[CC-SKILL] t=%.2f 影分身 %s（2 体・%.0f 秒）\"), T, *P->GetName(), Skill::CloneSec);\n"
     "		}\n"
     "	}\n"
     "	// ---- E ジャミングパルス: r 16 m の敵に 3 秒の封印 ----\n"
     "	if (bCan && (Edge & 2) != 0)\n"
     "	{\n"
     "		if (Now() < K.PulseReadyAt) { UE_LOG(LogTemp, Warning, TEXT(\"[CC-SKILL] t=%.2f ジャミングパルス %s → 使えない（再使用まで %.1f 秒）\"), T, *P->GetName(), K.PulseReadyAt - Now()); }\n"
     "		else\n"
     "		{\n"
     "			int32 N = 0;\n"
     "			const FVector Here = P->GetActorLocation();\n"
     "			for (TActorIterator<AXGearCCPawn> It(W); It; ++It)\n"
     "			{\n"
     "				AXGearCCPawn* E = *It;\n"
     "				if (E == P || E->bDead || E->bIsDecoy || !CanHarm(P, E)) { continue; }\n"
     "				const FVector To = E->GetActorLocation() - Here;\n"
     "				if (FMath::Abs(To.Z) > 600.f || To.Size2D() > Skill::PulseRM * 100.f) { continue; }\n"
     "				E->Sk.SilenceT = Skill::PulseSec;\n"
     "				for (const TWeakObjectPtr<AXGearCCDrone>& Dw : Drones) { if (Dw.IsValid() && Dw->Owner0.Get() == E) { Dw->Destroy(); } }   // 出しているドローンが消える\n"
     "				++N; ++Silenced;\n"
     "			}\n"
     "			K.PulseReadyAt = Now() + Skill::PulseCdSec;\n"
     "			FXGearCCField Fd;\n"
     "			Fd.Pos = Here;\n"
     "			Fd.R = Skill::PulseRM;\n"
     "			Fd.EndTime = Now() + 0.45f;\n"
     "			Fd.Kind = 5;\n"
     "			Fd.Team = int8(P->Team);\n"
     "			GS->Fields.Add(Fd);\n"
     "			FieldOwners.Add(P);\n"
     "			FieldHP.Add(0.f);\n"
     "			UE_LOG(LogTemp, Warning, TEXT(\"[CC-SKILL] t=%.2f ジャミングパルス %s（r %.0f m・敵 %d 機に %.0f 秒の封印）\"), T, *P->GetName(), Skill::PulseRM, N, Skill::PulseSec);\n"
     "		}\n"
     "	}\n"
     "	// ---- F ミラージュ（奥の手）: 30 m 以内の味方（自分も）に分身 1 体ずつ + 3 秒 速さ × 1.25 ----\n"
     "	if (bCan && (Edge & 4) != 0 && K.Ult >= 100.f)\n"
     "	{\n"
     "		K.Ult = 0.f;\n"
     "		int32 N = 0;\n"
     "		TArray<AXGearCCPawn*> Allies;\n"
     "		for (TActorIterator<AXGearCCPawn> It(W); It; ++It) { if (!It->bDead && !It->bIsDecoy && It->Team == P->Team && FVector::Dist(It->GetActorLocation(), P->GetActorLocation()) <= Skill::MirageRM * 100.f) { Allies.Add(*It); } }\n"
     "		for (AXGearCCPawn* Al : Allies)\n"
     "		{\n"
     "			SpawnDecoy(Al, Skill::CloneSteer, 3.f);\n"
     "			Al->Sk.MirageUntil = Now() + Skill::MirageSec;\n"
     "			++N;\n"
     "		}\n"
     "		UE_LOG(LogTemp, Warning, TEXT(\"[CC-SKILL] t=%.2f ミラージュ %s（味方 %d 機に分身 1 体ずつ + %.0f 秒 速さ × %.2f）\"), T, *P->GetName(), N, Skill::MirageSec, Skill::MirageSpeedK);\n"
     "	}\n"
     "}\n"
     "\n"
     "void UXGearCCRules::EnsureTeamStates()\n"),
    ("		if (FMath::Clamp(P->RoleIdx, 0, RoleCount() - 1) == 2) { TickSupport(P, Dt, bCan, Edge); }\n",
     "		if (P->bIsDecoy) { continue; }   // 影分身はスキルを持たない\n"
     "		if (FMath::Clamp(P->RoleIdx, 0, RoleCount() - 1) == 4) { TickJammer(P, Dt, bCan, Edge); }\n"
     "		if (FMath::Clamp(P->RoleIdx, 0, RoleCount() - 1) == 2) { TickSupport(P, Dt, bCan, Edge); }\n"),
    ("	TickDrones(Dt);\n", "	TickDrones(Dt);\n	TickDecoys();\n"),
    ("		P->Move->SpeedK = float(FMath::RoundToInt(K.SlowKTick * (K.bSpeedBuffTick ? Skill::RepairSpeedK : 1.f) * 100.f)) / 100.f;   // 0.01 刻み（配る値と同じ）\n",
     "		P->Move->SpeedK = float(FMath::RoundToInt(K.SlowKTick * (K.bSpeedBuffTick ? Skill::RepairSpeedK : 1.f) * ((Now() < K.MirageUntil) ? Skill::MirageSpeedK : 1.f) * 100.f)) / 100.f;   // 0.01 刻み（配る値と同じ）\n"),
    ("		P->Sk.CanopyReadyAt = Old.CanopyReadyAt; P->Sk.ScanReadyAt = Old.ScanReadyAt; P->Sk.DroneReadyAt = Old.DroneReadyAt; P->Sk.BreakReadyAt = Old.BreakReadyAt;\n",
     "		P->Sk.CanopyReadyAt = Old.CanopyReadyAt; P->Sk.ScanReadyAt = Old.ScanReadyAt; P->Sk.DroneReadyAt = Old.DroneReadyAt; P->Sk.BreakReadyAt = Old.BreakReadyAt;\n"
     "		P->Sk.CloneReadyAt = Old.CloneReadyAt; P->Sk.PulseReadyAt = Old.PulseReadyAt;\n"),
    ("	for (const TWeakObjectPtr<AXGearCCDrone>& Dr : Drones) { if (Dr.IsValid()) { Dr->Destroy(); } }\n",
     "	for (const TWeakObjectPtr<AXGearCCDrone>& Dr : Drones) { if (Dr.IsValid()) { Dr->Destroy(); } }\n"
     "	for (const TWeakObjectPtr<AXGearCCPawn>& Dc : DecoyList) { if (Dc.IsValid()) { Dc->Destroy(); } }\n"
     "	DecoyList.Reset();\n"),
])
fix(os.path.join(X, "XGearCCHUD.cpp"), [
    ("					const FLinearColor Tc = XGearCCCfg::TeamColor(Ot->Team, Me->Team);\n",
     "					// 🔴 段 4 波 4: 味方の影分身は、味方の画面では薄い印（HP の棒なし）。敵の画面では本物と同じ（器が届かない）\n"
     "					const bool bDecoyAlly = bAlly && TsH && TsH->Decoys.Contains(Ot);\n"
     "					const FLinearColor Tc = XGearCCCfg::TeamColor(Ot->Team, Me->Team) * (bDecoyAlly ? 0.45f : 1.f);\n"),
    ("					if (!bAlly && !bMarked && !Me->HitSeen.Contains(const_cast<AXGearCCPawn*>(Ot))) { continue; }", "					if (bDecoyAlly) { continue; }\n					if (!bAlly && !bMarked && !Me->HitSeen.Contains(const_cast<AXGearCCPawn*>(Ot))) { continue; }"),
])
rp = os.path.join(REPO, "data", "cc_net_registry.json")
reg = json.load(io.open(rp, encoding="utf-8"))
have = {r["name"] for r in reg["replicated"]}
if "AXGearCCTeamState::Decoys" not in have:
    reg["replicated"].append({"name": "AXGearCCTeamState::Decoys", "to": "味方だけ（アクタの IsNetRelevantFor）", "rate": "変わったとき・上限 10 /s", "note": "味方の影分身の一覧（味方の画面で「分身」と分かる）。🔴 敵のクライアントにはアクタごと届かない = 敵には分身と本物の区別が配られない（N-10）"})
for e in reg.get("team_only_actors", []):
    if e["class"] == "AXGearCCTeamState" and "Decoys" not in e["members"]:
        e["members"].append("Decoys")
names = {e["name"] for e in reg["server_only_writes"]}
if "影分身の欄（サーバーだけ・複製しない）" not in names:
    reg["server_only_writes"].append({"name": "影分身の欄（サーバーだけ・複製しない）", "pattern": "(->|\\.)(bIsDecoy|DecoyEndTime|DecoyOf)\\s*=[^=]", "allow_files": ["XGearCCSkills\\.cpp"]})
    reg["server_only_writes"].append({"name": "味方に見える分身の一覧（Decoys）", "pattern": "(->|\\.)Decoys\\s*=[^=]", "allow_files": ["XGearCCSkills\\.cpp"]})
io.open(rp, "w", encoding="utf-8", newline="\n").write(json.dumps(reg, ensure_ascii=False, indent=1) + "\n")
print("ok registry")
# 道具: 「敵に配らない名前」の見張りは、味方だけに配るアクタ（team_only_actors = 関係の関数で守っている）の中の欄を数えない
#   （名前の表の "Decoy" は、機体など全員に配るアクタに分身の欄が出たら 🔴 にするための物。器の Decoys は味方にしか届かない）
fix("tools/net/xgear_net_audit.py", [
    ("    bad = sorted(k for k, v in reps.items() if v[\"cond\"] == \"ALL\" and any(re.search(p, k.split(\"::\")[1]) for p in reg.get(\"team_only\", [])))\n",
     "    guarded = {e[\"class\"] for e in reg.get(\"team_only_actors\", [])}   # 関係の関数で守っているアクタ（下の n10_team_only_actor が見張る）\n"
     "    bad = sorted(k for k, v in reps.items() if v[\"cond\"] == \"ALL\" and k.split(\"::\")[0] not in guarded and any(re.search(p, k.split(\"::\")[1]) for p in reg.get(\"team_only\", [])))\n"),
])
print("ok p81")
