# -*- coding: utf-8 -*-
"""段 4 の閉じの前: Ric の判定 docs/78 §5i-3（2026-11-20）=「敵の正確な HP は味方の分だけ配る（敵の HP は当てたときの分だけ届く）」。
   前 = 機体の HP を全員に複製していた（改造したクライアントなら全員の HP が見える）。
   後 = ① 機体の欄の HP は持ち主だけ（COND_OwnerOnly）
        ② 味方の HP = 味方だけに届く器（AXGearCCTeamState::AllyHP）。毎刻み書き、変わった所だけが送られる
        ③ 敵の HP = 当てた本人だけ（ApplyDamage の口 → ClientFoeHP）。同じ相手へは 0.1 秒に 1 回（ドローンは毎刻み当たる）・送り残しは窓が明けたら送る
        ④ スキャン中の敵の HP = 器の印（FXGearCCMark::HP）。docs/86 §6・docs/89 §7.3 の設計どおり（棒が出る間だけ届く）。
           🔴 §5i-3 の文言は「当てたときの分だけ」= 前の報告の問いがスキャンを書き落としていた → 推しで残す・戻す = xgear.CCMarkHP 0
   + 影分身の陰性対照（xgear.CCDecoyTell）は HP の上限を変える形へ（HP は敵に届かなくなった）
   + 台本 18（形 A）: 人 → 敵 E0 に 4 秒ごと 60・敵 E1 → 味方 A1 に 45・12 秒ごとに E1 を人のチームの印 4 秒。サーバーの行 [CC-HPS]・クライアントの行 [CC-HPV]（xgear.CCSkillProbe 1）
   + 台帳（複製の欄・口・敵に配らない名前・サーバーだけが書く値）と監査の道具の自己試験 2 例"""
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
    """prefix で始まる行（1 つだけ）を丸ごと new_line に替える（行の終わりの注記が長くて写し間違えるのを避ける）"""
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
s = rep(s, "	UPROPERTY(Replicated) float HP = 0.f;\n",
        "	UPROPERTY(Replicated) float HP = 0.f;          // 🔴 段 4（docs/78 §5i-3）: 持ち主だけに届く（COND_OwnerOnly）。味方 = 器の AllyHP / 敵 = 当てたとき ClientFoeHP・スキャン中 = 器の印\n", rel)
s = rep_line(s, "	UFUNCTION(Client, Unreliable) void ClientHit(AXGearCCPawn* Target, float Damage, bool bKill);",
             "	UFUNCTION(Client, Unreliable) void ClientHit(AXGearCCPawn* Target, float Damage, bool bKill);                                  // 当たった知らせ（撃った持ち主だけ）\n"
             "	UFUNCTION(Client, Unreliable) void ClientFoeHP(AXGearCCPawn* Target, int32 HPq);   // 🔴 当てた敵の HP（当てた本人だけ・docs/78 §5i-3）= 棒の 2 秒の値\n", rel)
s = rep_line(s, "	TMap<TWeakObjectPtr<AXGearCCPawn>, float> HitSeen;",
             "	TMap<TWeakObjectPtr<AXGearCCPawn>, FVector2f> HitSeen;   // 自分が当てた敵 → (棒を出す残り秒〔docs/89 §7.3 = 2 秒〕, 当てたときに届いた HP)\n"
             "	float HpProbeT = 0.f;             // 試しの行 [CC-HPV] の間隔\n", rel)
s = rep_line(s, "	bool bStunArmed = false;                  // スタンビーム:",
             "	bool bStunArmed = false;                  // スタンビーム: 押してから、離す・EN が切れる・使えなくなるまで\n"
             "	TWeakObjectPtr<class AXGearCCPawn> FoeHpTo;   // 🔴 当てた敵の HP を最後に送った相手・時刻・送り残し（同じ相手へは 0.1 秒に 1 回 = ドローンは毎刻み当たる）\n"
             "	float FoeHpAt = -1000.f;\n"
             "	bool bFoeHpPend = false;\n", rel)
save(p, crlf, s)
print("ok", rel)

# ================================================================ XGearCCPawn.cpp
rel = os.path.join(X, "XGearCCPawn.cpp")
p, crlf, s = load(rel)
s = rep(s, "	DOREPLIFETIME(AXGearCCPawn, HP);\n",
        "	DOREPLIFETIME_CONDITION(AXGearCCPawn, HP, COND_OwnerOnly);   // 🔴 段 4（docs/78 §5i-3・N-10）: 持ち主だけ。他機の HP はこの欄では届かない（0 のまま）\n", rel)
s = rep(s, "	if (Target) { HitSeen.Add(Target, 2.f); }   // 当てた敵の棒を 2 秒出す\n}\n",
        "}\n"
        "\n"
        "void AXGearCCPawn::ClientFoeHP_Implementation(AXGearCCPawn* Target, int32 HPq)\n"
        "{\n"
        "	if (Target) { HitSeen.Add(Target, FVector2f(2.f, float(HPq))); }   // 当てた敵の棒を 2 秒出す（値 = 当てたときに届いた HP）\n"
        "}\n", rel)
s = rep(s, "	for (auto It = HitSeen.CreateIterator(); It; ++It) { It.Value() -= DeltaSeconds; if (It.Value() <= 0.f || !It.Key().IsValid()) { It.RemoveCurrent(); } }\n",
        "	for (auto It = HitSeen.CreateIterator(); It; ++It) { It.Value().X -= DeltaSeconds; if (It.Value().X <= 0.f || !It.Key().IsValid()) { It.RemoveCurrent(); } }\n", rel)
HPV = r'''	// 🔴 段 4（docs/78 §5i-3）: HP の届き方の計器（xgear.CCSkillProbe 1・2 Hz）。敵の機体の欄の HP（届かない = 0）・敵の器から読める HP（届かない = 0）・当てた記録・印・味方の器
	if (Want == EM::ClientOwn && XGearCCSimStat::SkillProbe())
	{
		HpProbeT += Dt;
		if (HpProbeT >= 0.5f)
		{
			HpProbeT = 0.f;
			const AXGearCCGameState* GSh = AXGearCCGameState::Get(GetWorld());
			const float NowH = GSh ? GSh->Now() : 0.f;
			const AXGearCCTeamState* MineTs = AXGearCCTeamState::Get(GetWorld(), Team);
			int32 NFoe = 0, NFoeRaw = 0, NFoeCont = 0, NAlly = 0, NAllyCont = 0;
			FString HitS, MarkS, AllyS;
			for (TActorIterator<AXGearCCPawn> Pi(GetWorld()); Pi; ++Pi)
			{
				const AXGearCCPawn* O = *Pi;
				if (O == this || O->bDead || O->MaxHP <= 0.f) { continue; }
				const FString Tg = FString::Printf(TEXT("T%dR%d"), O->Team, O->RoleIdx);
				if (O->Team != Team)
				{
					++NFoe;
					if (O->HP != 0.f) { ++NFoeRaw; }
					for (TActorIterator<AXGearCCTeamState> Ti(GetWorld()); Ti; ++Ti) { if (int32(Ti->Team) != Team && Ti->FindHP(O) >= 0) { ++NFoeCont; break; } }
					if (const FVector2f* Hs = HitSeen.Find(const_cast<AXGearCCPawn*>(O))) { HitS += FString::Printf(TEXT(" %s:%.0f"), *Tg, Hs->Y); }
					if (MineTs) { const int32 Mh = MineTs->MarkHP(O, NowH); if (Mh >= 0) { MarkS += FString::Printf(TEXT(" %s:%d"), *Tg, Mh); } }
				}
				else
				{
					++NAlly;
					const int32 Ah = MineTs ? MineTs->FindHP(O) : -1;
					if (Ah >= 0) { ++NAllyCont; AllyS += FString::Printf(TEXT(" %s:%d"), *Tg, Ah); }
				}
			}
			UE_LOG(LogTemp, Warning, TEXT("[CC-HPV] t=%.2f 自機 HP %.0f / %.0f ｜ 敵 %d 機: 機体の欄の HP が 0 でない %d・敵の器から読めた %d ｜ 当てた記録 %d:%s ｜ 印の HP:%s ｜ 味方 %d 機: 器の HP %d:%s"),
			       GSh ? GSh->Elapsed() : 0.f, HP, MaxHP, NFoe, NFoeRaw, NFoeCont, HitSeen.Num(), *HitS, *MarkS, NAlly, NAllyCont, *AllyS);
		}
	}
'''
s = rep(s, "	Move->bTestNoSkillCmp = XGearCCSimStat::NoSkillCmp();\n", "	Move->bTestNoSkillCmp = XGearCCSimStat::NoSkillCmp();\n" + HPV, rel)
save(p, crlf, s)
print("ok", rel)

# ================================================================ XGearCCHUD.cpp
rel = os.path.join(X, "XGearCCHUD.cpp")
p, crlf, s = load(rel)
s = rep_line(s, "					if (!bAlly && !bMarked && !Me->HitSeen.Contains(const_cast<AXGearCCPawn*>(Ot))) { continue; }",
             "					// 🔴 段 4（docs/78 §5i-3・docs/86 §6）: 棒の値の出どころ = 味方 → 味方の器 / 印の付いた敵 → 器の印 / 当てた敵 → 当てたときに届いた値。機体の欄の HP は持ち主だけに届く（他機は 0）\n"
             "					float BarHP = -1.f;\n"
             "					if (bAlly) { BarHP = TsH ? float(TsH->FindHP(Ot)) : -1.f; }\n"
             "					else\n"
             "					{\n"
             "						if (bMarked && TsH && GsH) { BarHP = float(TsH->MarkHP(Ot, GsH->Now())); }\n"
             "						if (BarHP < 0.f) { if (const FVector2f* Hs = Me->HitSeen.Find(const_cast<AXGearCCPawn*>(Ot))) { BarHP = Hs->Y; } }\n"
             "					}\n"
             "					if (BarHP < 0.f) { continue; }   // 🔴 敵の棒は「自分が 2 秒以内に当てた敵」と「スキャン中の敵」だけ（docs/89 §7.3）\n", rel)
s = rep(s, "					DrawRect(Tc, Bx, By, Bw * FMath::Clamp(Ot->HP / Ot->MaxHP, 0.f, 1.f), Bh);\n",
        "					DrawRect(Tc, Bx, By, Bw * FMath::Clamp(BarHP / Ot->MaxHP, 0.f, 1.f), Bh);\n", rel)
save(p, crlf, s)
print("ok", rel)

# ================================================================ XGearCCTeamState.h / .cpp
rel = os.path.join(X, "XGearCCTeamState.h")
p, crlf, s = load(rel)
s = rep(s, "//   載せる物 = 見えている敵の印（スキャン・追尾ドローン）・着地の予定（オペレーターの飛行）。\n",
        "//   載せる物 = 見えている敵の印（スキャン・追尾ドローン）・着地の予定（オペレーターの飛行）・味方の影分身・🔴 味方の HP と印の付いた敵の HP（docs/78 §5i-3）。\n", rel)
s = rep(s, "	UPROPERTY() float EndTime = 0.f;   // 終わるサーバーの時刻\n};\n",
        "	UPROPERTY() float EndTime = 0.f;   // 終わるサーバーの時刻\n"
        "	UPROPERTY() int32 HP = -1;         // 🔴 印の付いた敵の HP（スキャン中の棒 = docs/86 §6）。−1 = 届けない（xgear.CCMarkHP 0）\n"
        "};\n", rel)
s = rep(s, "USTRUCT()\nstruct FXGearCCLandPlan\n{\n",
        "USTRUCT()\n"
        "struct FXGearCCTeamHP\n"
        "{\n"
        "	GENERATED_BODY()\n"
        "	UPROPERTY() TObjectPtr<AXGearCCPawn> Who;\n"
        "	UPROPERTY() int32 HP = 0;\n"
        "};\n"
        "\n"
        "USTRUCT()\nstruct FXGearCCLandPlan\n{\n", rel)
s = rep_line(s, "	UPROPERTY(Replicated) TArray<TObjectPtr<AXGearCCPawn>> Decoys;",
             "	UPROPERTY(Replicated) TArray<TObjectPtr<AXGearCCPawn>> Decoys;   // 味方の影分身（味方の画面では「分身」と分かる。敵には届かない）\n"
             "	UPROPERTY(Replicated) TArray<FXGearCCTeamHP> AllyHP;     // 🔴 味方の HP（味方の画面の棒・docs/78 §5i-3）。敵のクライアントにはアクタごと届かない\n", rel)
s = rep(s, "	bool IsMarked(const AXGearCCPawn* P, float Now) const;\n",
        "	bool IsMarked(const AXGearCCPawn* P, float Now) const;\n"
        "	int32 FindHP(const AXGearCCPawn* P) const;               // 味方の HP（器に無ければ −1）\n"
        "	int32 MarkHP(const AXGearCCPawn* P, float Now) const;    // 印の付いた敵の HP（印が無い・届けない設定なら −1）\n", rel)
s = rep_line(s, "	void ServerPrune(float Now);",
             "	void ServerPrune(float Now);                             // 終わった印・倒れた機体の印を消す\n"
             "	void ServerSetHP(const TArray<FXGearCCTeamHP>& In, bool bMarkHP);   // 味方の HP と、印の付いた敵の HP を書く（毎刻み・変わった所だけが送られる）\n", rel)
save(p, crlf, s)
print("ok", rel)

rel = os.path.join(X, "XGearCCTeamState.cpp")
p, crlf, s = load(rel)
s = rep(s, "	DOREPLIFETIME(AXGearCCTeamState, Decoys);\n", "	DOREPLIFETIME(AXGearCCTeamState, Decoys);\n	DOREPLIFETIME(AXGearCCTeamState, AllyHP);\n", rel)
s = s.rstrip("\n") + "\n" + r'''
int32 AXGearCCTeamState::FindHP(const AXGearCCPawn* P) const
{
	for (const FXGearCCTeamHP& E : AllyHP) { if (E.Who == P) { return E.HP; } }
	return -1;
}

int32 AXGearCCTeamState::MarkHP(const AXGearCCPawn* P, float Now) const
{
	for (const FXGearCCMark& M : Marks) { if (M.Target == P && Now < M.EndTime) { return M.HP; } }
	return -1;
}

void AXGearCCTeamState::ServerSetHP(const TArray<FXGearCCTeamHP>& In, bool bMarkHP)
{
	if (!HasAuthority()) { return; }
	// 並びが同じなら、変わった要素だけ書く（複製は前に送った値と比べて変わった所だけを送る = 毎刻み呼んでも、変わらない回は何も送らない）
	if (AllyHP.Num() != In.Num()) { AllyHP = In; }
	else
	{
		for (int32 i = 0; i < In.Num(); ++i) { if (AllyHP[i].Who != In[i].Who || AllyHP[i].HP != In[i].HP) { AllyHP[i] = In[i]; } }
	}
	for (FXGearCCMark& M : Marks)
	{
		const int32 H = (bMarkHP && M.Target && !M.Target->bDead) ? FMath::Clamp(FMath::CeilToInt(FMath::Max(M.Target->HP, 0.f)), 0, 32767) : -1;
		if (M.HP != H) { M.HP = H; }
	}
}
'''
save(p, crlf, s)
print("ok", rel)

# ================================================================ 規則
rel = os.path.join(X, "XGearCCRules.h")
p, crlf, s = load(rel)
s = rep_line(s, "	void TickBridgePush();",
             "	void TickBridgePush();       // 倒れてくる橋の下の機体を外へ押す（docs/89 §13.4-17）\n"
             "	void TickTeamHP();           // 🔴 docs/78 §5i-3: 味方の器へ味方の HP と印の付いた敵の HP を書く・当てた敵の HP の送り残しを送る\n"
             "	void SendFoeHP(class AXGearCCPawn* From, class AXGearCCPawn* Target, bool bForce);   // 当てた本人だけに相手の HP を送る（同じ相手へは 0.1 秒に 1 回）\n"
             "	int32 FoeHpSent = 0;         // 証人（送った回数）\n"
             "	TWeakObjectPtr<class AXGearCCPawn> TestHp[4];   // 台本 18: 人・E0・E1・A1\n"
             "	int32 TestHpCyc = -1, TestHpSlot = -1;\n", rel)
save(p, crlf, s)
print("ok", rel)

rel = os.path.join(X, "XGearCCRules.cpp")
p, crlf, s = load(rel)
s = rep(s, "	Target->HP -= Dealt;\n	if (Target->HP <= 0.f) { Kill(Target, From, Kind); }\n",
        "	Target->HP -= Dealt;\n"
        "	if (From && Dealt > 0.f) { SendFoeHP(From, Target, Target->HP <= 0.f); }   // 🔴 docs/78 §5i-3: 敵の HP は当てた本人だけに届く（棒の 2 秒）\n"
        "	if (Target->HP <= 0.f) { Kill(Target, From, Kind); }\n", rel)
save(p, crlf, s)
print("ok", rel)

rel = os.path.join(X, "XGearCCTuning.h")
p, crlf, s = load(rel)
s = rep_line(s, "		constexpr float BridgePushPastM = 3.f;",
             "		constexpr float FoeHpGapSec = 0.1f;   // 🔴 docs/78 §5i-3: 当てた敵の HP を同じ相手へ送る間隔の下限（ドローンは毎刻み当たる = 1 秒に 120 回にしない）\n"
             "		constexpr float BridgePushPastM = 3.f;   // 葉の下面がその機体より 3 m 以上 下 = もう通り過ぎた（押さない）\n", rel)
save(p, crlf, s)
print("ok", rel)

rel = os.path.join(X, "XGearCCSkills.cpp")
p, crlf, s = load(rel)
s = rep_line(s, "// 試し（陰性対照・サーバー・既定 0）: 1 = 影分身の HP を 1 にする",
             "// 試し（陰性対照・サーバー・既定 0）: 1 = 影分身の HP の上限を 1 にする（本体と違う欄が敵のクライアントに届く = 計器が「見分けられる」を見つけられる事を確かめる。HP は docs/78 §5i-3 から敵に届かない）\n", rel)
s = rep_line(s, "	TEXT(\"CC 網の試し（完成フェーズ 段 4 波 4・陰性対照）: 1 = 影分身の HP を 1 にする",
             "	TEXT(\"CC 網の試し（完成フェーズ 段 4 波 4・陰性対照）: 1 = 影分身の HP の上限を 1 にする（本体と違う欄）。既定 0\"));\n"
             "\n"
             "// 🔴 docs/78 §5i-3 と docs/86 §6 の食い違いの推し（既定 1）: 1 = スキャン中の敵の HP を、見ている側のチームの器の印に載せる（棒が出る）/ 0 = 載せない（敵の HP は当てたときだけ）\n"
             "static int32 GXGearCCMarkHP = 1;\n"
             "static FAutoConsoleVariableRef CVarXGearCCMarkHP(TEXT(\"xgear.CCMarkHP\"), GXGearCCMarkHP,\n"
             "	TEXT(\"CC スキャン中の敵の HP の棒（docs/86 §6・docs/89 §7.3）: 1 = 見ている側のチームに届ける（既定）/ 0 = 届けない（docs/78 §5i-3 の文言どおり = 当てたときだけ）\"));\n", rel)
s = rep(s, "	D->MaxHP = Of->MaxHP;\n	D->HP = (GXGearCCDecoyTell != 0) ? 1.f : Of->HP;\n",
        "	D->MaxHP = (GXGearCCDecoyTell != 0) ? 1.f : Of->MaxHP;   // 🔴 陰性対照の欄 = HP の上限（全員に届く）。HP は docs/78 §5i-3 から敵に届かない\n"
        "	D->HP = Of->HP;\n", rel)
TEAMHP = r'''void UXGearCCRules::SendFoeHP(AXGearCCPawn* From, AXGearCCPawn* Target, bool bForce)
{
	if (!From || !Target || From->Team == Target->Team || Target->bIsDecoy) { return; }
	FXGearCCSkillState& K = From->Sk;
	if (!bForce && K.FoeHpTo.Get() == Target && Now() - K.FoeHpAt < Skill::FoeHpGapSec) { K.bFoeHpPend = true; return; }   // 同じ相手へは 0.1 秒に 1 回（送り残しは TickTeamHP が送る）
	From->ClientFoeHP(Target, FMath::Clamp(FMath::CeilToInt(FMath::Max(Target->HP, 0.f)), 0, 32767));
	K.FoeHpTo = Target;
	K.FoeHpAt = Now();
	K.bFoeHpPend = false;
	++FoeHpSent;
}

void UXGearCCRules::TickTeamHP()
{
	// 🔴 docs/78 §5i-3: 機体の欄の HP は持ち主だけに届く。味方の HP は味方だけに届く器へ・印の付いた敵の HP は器の印へ（毎刻み書く = 変わった所だけが送られる）
	UWorld* W = GetWorld();
	if (!W) { return; }
	for (int32 t = 0; t < 2; ++t)
	{
		AXGearCCTeamState* Ts = TeamSt[t].Get();
		if (!Ts) { continue; }
		TArray<FXGearCCTeamHP> L;
		for (TActorIterator<AXGearCCPawn> It(W); It; ++It)
		{
			if (It->Team != t || It->bIsDecoy || It->MaxHP <= 0.f) { continue; }
			FXGearCCTeamHP E;
			E.Who = *It;
			E.HP = FMath::Clamp(FMath::CeilToInt(FMath::Max(It->HP, 0.f)), 0, 32767);
			L.Add(E);
		}
		L.Sort([](const FXGearCCTeamHP& A, const FXGearCCTeamHP& B) { return A.Who->GetUniqueID() < B.Who->GetUniqueID(); });   // 並びを毎回同じにする
		Ts->ServerSetHP(L, GXGearCCMarkHP != 0);
	}
	// 当てた敵の HP の送り残し（同じ相手へ続けて当てている間 = 0.1 秒ごとに最後の値）
	for (TActorIterator<AXGearCCPawn> It(W); It; ++It)
	{
		FXGearCCSkillState& K = It->Sk;
		if (K.bFoeHpPend && Now() - K.FoeHpAt >= Skill::FoeHpGapSec) { SendFoeHP(*It, K.FoeHpTo.Get(), true); K.bFoeHpPend = false; }
	}
}

'''
s = insert_before_line(s, "void UXGearCCRules::EnsureTeamStates()", TEAMHP, rel)
s = rep(s, "	EnsureTeamStates();\n	for (int32 t = 0; t < 2; ++t) { if (AXGearCCTeamState* Ts = TeamSt[t].Get()) { Ts->ServerPrune(Now()); } }\n",
        "	EnsureTeamStates();\n	for (int32 t = 0; t < 2; ++t) { if (AXGearCCTeamState* Ts = TeamSt[t].Get()) { Ts->ServerPrune(Now()); } }\n	TickTeamHP();\n", rel)
TEST18 = r'''	// ---- 試し（台本 18 = 形 A・HP の届き方 = docs/78 §5i-3）: 人の機体と相手を周回の道の上（拠点の外）へ置き、4 秒ごとに 人 → 敵 E0 へ 60（当てた本人だけに届く）・
	//      敵 E1 → 味方 A1 へ 45（味方の器）・12 秒ごとに E1 を人のチームの印 4 秒（器の印）。サーバーの行 = [CC-HPS]（値は届く値と同じ切り上げ）
	if (RuleTestMode() == 18 && InPlay())
	{
		AXGearCCPawn* H = nullptr;
		for (TActorIterator<AXGearCCPawn> It(W); It; ++It) { if (It->IsPlayerControlled() && !It->bDead && It->MaxHP > 0.f) { H = *It; break; } }
		auto Tag = [](const AXGearCCPawn* P) { return P ? (P->IsPlayerControlled() ? FString(TEXT("人")) : FString::Printf(TEXT("T%dR%d"), P->Team, P->RoleIdx)) : FString(TEXT("—")); };
		auto HPq = [](const AXGearCCPawn* P) { return P ? FMath::Clamp(FMath::CeilToInt(FMath::Max(P->HP, 0.f)), 0, 32767) : -1; };
		if (H && GS->Elapsed() >= 6.f)
		{
			if (!TestHp[0].IsValid())
			{
				TArray<AXGearCCPawn*> Foe, Ally;
				for (TActorIterator<AXGearCCPawn> It(W); It; ++It)
				{
					if (It->IsPlayerControlled() || It->bIsDecoy || It->MaxHP <= 0.f) { continue; }
					(It->Team == H->Team ? Ally : Foe).Add(*It);
				}
				Foe.Sort([](const AXGearCCPawn& A, const AXGearCCPawn& B) { return A.RoleIdx < B.RoleIdx; });
				Ally.Sort([](const AXGearCCPawn& A, const AXGearCCPawn& B) { return A.RoleIdx < B.RoleIdx; });
				if (Foe.Num() >= 2 && Ally.Num() >= 1)
				{
					TestHp[0] = H; TestHp[1] = Foe[0]; TestHp[2] = Foe[1]; TestHp[3] = Ally[0];
					UE_LOG(LogTemp, Warning, TEXT("[CC-HPS] t=%.2f 台本 18: 人 = %s（チーム %d）・E0 = %s・E1 = %s・A1 = %s"), GS->Elapsed(), *H->GetName(), H->Team, *Tag(Foe[0]), *Tag(Foe[1]), *Tag(Ally[0]));
				}
			}
			AXGearCCPawn* E0 = TestHp[1].Get();
			AXGearCCPawn* E1 = TestHp[2].Get();
			AXGearCCPawn* A1 = TestHp[3].Get();
			const UXGearCCBoard* Bd = UXGearCCBoard::Get(W);
			if (E0 && E1 && A1 && Bd && Bd->Loops.Num() > 0 && Bd->Loops[0].Pts.Num() >= 4)
			{
				const float El = GS->Elapsed();
				const int32 Cyc = FMath::FloorToInt(El / 4.f);
				if (Cyc != TestHpCyc)
				{
					TestHpCyc = Cyc;
					// 置き直し: 周回の道の点を順に試して、その機体の拠点の区画の外になる点へ（安全地帯の決まり = CanHarm に掛からない所）
					const auto& Pt = Bd->Loops[0].Pts;
					int32 k = 0;
					auto PutOut = [&](AXGearCCPawn* P)
					{
						for (; k < Pt.Num(); ++k) { if (FVector2D::Distance(P->MapXY(), FVector2D(Pt[k])) > 3.f) { P->PlaceAt(FVector2D(Pt[k]), 0.f); } if (!P->InOwnBaseZone()) { ++k; return true; } }
						return false;
					};
					const bool bPut = PutOut(H) && PutOut(E0) && PutOut(A1) && PutOut(E1);
					for (AXGearCCPawn* P : { E0, A1 }) { if (P->HP < 300.f) { P->HP = P->MaxHP; } }
					const float D0 = ApplyDamage(E0, 60.f, H, TEXT("試し 18"));
					const float D1 = ApplyDamage(A1, 45.f, E1, TEXT("試し 18"));
					UE_LOG(LogTemp, Warning, TEXT("[CC-HPS] t=%.2f 当てた: 人 → %s %.0f（残り %d）｜ 味方が受けた: %s → %s %.0f（残り %d）｜ 置けた %d"),
					       El, *Tag(E0), D0, HPq(E0), *Tag(E1), *Tag(A1), D1, HPq(A1), bPut ? 1 : 0);
					if (Cyc % 3 == 1)
					{
						MarkFor(H->Team, E1, 4.f);
						UE_LOG(LogTemp, Warning, TEXT("[CC-HPS] t=%.2f 印: %s を人のチームに 4 秒（HP %d）"), El, *Tag(E1), HPq(E1));
					}
				}
				const int32 Sl = FMath::FloorToInt(El * 4.f);
				if (Sl != TestHpSlot)
				{
					TestHpSlot = Sl;
					FString All;
					for (TActorIterator<AXGearCCPawn> It(W); It; ++It) { if (!It->bIsDecoy && It->MaxHP > 0.f && !It->bDead) { All += FString::Printf(TEXT(" %s:%d"), *Tag(*It), HPq(*It)); } }
					UE_LOG(LogTemp, Warning, TEXT("[CC-HPS] t=%.2f 毎刻:%s ｜ 送った %d"), El, *All, FoeHpSent);
				}
			}
		}
	}
'''
s = insert_before_line(s, "	// ---- 試し（台本 7 = 形 A の T4a）", TEST18, rel)
save(p, crlf, s)
print("ok", rel)

# ================================================================ 台帳
rp = os.path.join(REPO, "data", "cc_net_registry.json")
reg = json.load(io.open(rp, encoding="utf-8"))
for r in reg["replicated"]:
    if r["name"] == "AXGearCCPawn::HP":
        r["to"] = "持ち主だけ（COND_OwnerOnly）"
        r["note"] = ("機体の HP = サーバーの規則だけが書く。🔴 docs/78 §5i-3（Ric 2026-11-20）から持ち主だけ（前は全員 = 改造したクライアントには全員の HP が見えた）。"
                     "味方の HP = AXGearCCTeamState::AllyHP・敵の HP = 当てた本人だけに ClientFoeHP・スキャン中の敵 = 器の印（FXGearCCMark::HP）")
    if r["name"] == "AXGearCCTeamState::Marks":
        r["note"] = r["note"] + " ｜ 🔴 印の付いた敵の HP（FXGearCCMark::HP・スキャン中の棒 = docs/86 §6。xgear.CCMarkHP 0 で −1 = 届けない）"
names = {r["name"] for r in reg["replicated"]}
if "AXGearCCTeamState::AllyHP" not in names:
    reg["replicated"].append({"name": "AXGearCCTeamState::AllyHP", "to": "味方だけ（アクタの IsNetRelevantFor）", "rate": "変わったとき・上限 10 /s",
                              "note": "🔴 味方の HP（docs/78 §5i-3）。毎刻み書き、変わった要素だけが送られる。敵のクライアントにはアクタごと届かない（N-10）"})
for r in reg["rpcs"]:
    if r["name"] == "ClientHit":
        r["checks"] = "サーバーが、撃った持ち主だけに送る。中身 = 相手・減らした量・倒したか = HUD の当たりの印（弾の当たりだけ）。🔴 相手の HP は載せない（ClientFoeHP が運ぶ）"
if "ClientFoeHP" not in {r["name"] for r in reg["rpcs"]}:
    reg["rpcs"].append({"name": "ClientFoeHP", "class": "AXGearCCPawn", "dir": "Client", "reliable": False, "rate": "当てるたび・同じ相手へは 0.1 秒に 1 回（送り残しは窓が明けたら 1 回）",
                        "checks": "🔴 docs/78 §5i-3: サーバーの ApplyDamage だけが、当てた本人（持ち主）だけに送る。中身 = 相手・当てた後の HP（切り上げ）= HUD の棒の 2 秒の値。影分身には送らない（割れる）"})
for pat in ("^HP$", "AllyHP"):
    if pat not in reg["team_only"]:
        reg["team_only"].append(pat)
for ent in reg["team_only_actors"]:
    if ent["class"] == "AXGearCCTeamState" and "AllyHP" not in ent["members"]:
        ent["members"].append("AllyHP")
if not any(e["name"].startswith("味方の HP（AllyHP）") for e in reg["server_only_writes"]):
    reg["server_only_writes"].append({"name": "味方の HP（AllyHP）",
                                      "pattern": r"(->|\.)AllyHP\s*(=[^=]|\.(Add|Emplace|Insert|RemoveAt|RemoveAtSwap|Reset|Empty|SetNum)\w*\s*\()",
                                      "allow_files": [r"XGearCCTeamState\.cpp"]})
io.open(rp, "w", encoding="utf-8", newline="\n").write(json.dumps(reg, ensure_ascii=False, indent=1) + "\n")
print("ok registry")

# ================================================================ 監査の道具の自己試験（2 例）
rel = os.path.join("tools", "net", "xgear_net_audit.py")
p, crlf, s = load(rel)
s = rep(s, '            ("n10_team_only_leak", "XGearCCPawn.cpp", "\\nvoid _T4() { DOREPLIFETIME(AXGearCCPawn, bIsDecoy); }\\n"),\n',
        '            ("n10_team_only_leak", "XGearCCPawn.cpp", "\\nvoid _T4() { DOREPLIFETIME(AXGearCCPawn, bIsDecoy); }\\n"),\n'
        '            ("n10_team_only_leak", "XGearCCPawn.cpp", "\\nvoid _T10() { DOREPLIFETIME(AXGearCCPawn, HP); }\\n"),   # 🔴 docs/78 §5i-3: HP を全員へ戻したら名指しする\n'
        '            ("n1_server_only_writes", "XGearCCHUD.cpp", "\\nstatic void _T11(AXGearCCTeamState* T) { T->AllyHP.Reset(); }\\n"),\n', rel)
save(p, crlf, s)
print("ok", rel)
print("ok p91")
