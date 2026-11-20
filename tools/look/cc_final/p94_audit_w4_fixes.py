# -*- coding: utf-8 -*-
"""監査 段 4 波 4（net_audit_stage4_w4.md）の直し。計器（p93）で直す前のビルドを測った後に当てる。
   B-1 影分身の見分け（直す前 = [CC-DECOY-REP]: bot のジャマー → ConfigSerial / 人のジャマー → Owner・PlayerState・Controller・NetPose.Serial）:
        ① SpawnDecoy で本物の写し = 設定の版・置き直しの番号・封印・破甲・ミラージュの終わり・状態の旗
        ② ミラージュは味方の速さを先に書いてから分身を出す（写しに入る）③ パルスは分身にも封印の旗を立てる（効くのは旗だけ）
        ④ エンジンが全員に配る PlayerState・Controller・Owner を持ち主だけへ（ResetReplicatedLifetimeProperty）
        ⑤ 灯の「自機」= IsLocallyControlled（前 = IsPlayerControlled = 人の機体なら他人の機体でも自機の灯）+ 変わったら塗り直す
   B-2 押し合いの相手 = 届く距離（半径の和 + 4 m）の内を近い順に 8 機（前 = アクタの並びの先頭から 8 機。直す前 = 台本 19 で接している 18 組のうち 4 組が一覧に無い）
   B-3 当てた敵の HP = 相手ごとの枠 4 つ（時刻と送り残し）。枠を譲る時に送り残しが在れば先に送る（直す前 = 二度当ての後の手元が 1 回目の後の値）
   記録の直し: C-1 撃破で押しと突進を消す / C-7 橋の数を読む前に既定へ / C-11 分身には印を付けない・消えかけの機体の印を消す / C-13 器は設定が済んだ機体だけに届く
   R-1 の推し: 印の HP はスキャンの印だけ（docs/89 §7.3・docs/86 §6）。xgear.CCMarkHP 0 = 届けない / 1 = スキャンの印だけ（既定）/ 2 = 印の全部（前の形）
   C-14 台帳の行（エンジンの複製・分身の機体・書き込みの見張り 4 つ・注・器の頻度）+ 台本 18 に HP の無い印（E0）"""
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


def cut(s, start, end, new, rel):
    if s.count(start) != 1:
        raise SystemExit("PATCH FAIL %s start %d :: %r" % (rel, s.count(start), start[:80]))
    a = s.index(start)
    b = s.index(end, a + len(start))
    return s[:a] + new + s[b:]


# ================================================================ XGearCCPawn.h
rel = os.path.join(X, "XGearCCPawn.h")
p, crlf, s = load(rel)
s = rep(s, "	TWeakObjectPtr<class AXGearCCPawn> FoeHpTo;   // 🔴 当てた敵の HP を最後に送った相手・時刻・送り残し（同じ相手へは 0.1 秒に 1 回 = ドローンは毎刻み当たる）\n"
           "	float FoeHpAt = -1000.f;\n"
           "	bool bFoeHpPend = false;\n",
        "	// 🔴 当てた敵の HP を送った相手ごとの時刻と送り残し（同じ相手へは 0.1 秒に 1 回 = ドローンは毎刻み当たる）。監査 段 4 波 4 B-3: 前は相手 1 つ = 別の敵に当てると送り残しが落ちた\n"
        "	struct FFoeHpSlot { TWeakObjectPtr<class AXGearCCPawn> T; float At = -1000.f; bool bPend = false; };\n"
        "	FFoeHpSlot FoeHp[4];\n", rel)
s = rep(s, "	bool bDecoyRepChecked = false;    // 敵に届く欄の比べを済ませた（[CC-DECOY-REP]・監査 段 4 波 4 B-1）\n",
        "	bool bDecoyRepChecked = false;    // 敵に届く欄の比べを済ませた（[CC-DECOY-REP]・監査 段 4 波 4 B-1）\n"
        "	bool bLookLocalSeen = false;      // 灯を塗った時の「この機械で操っている」（変わったら塗り直す = 監査 段 4 波 4 B-1 (d)）\n", rel)
save(p, crlf, s)
print("ok", rel)

# ================================================================ XGearCCPawn.cpp
rel = os.path.join(X, "XGearCCPawn.cpp")
p, crlf, s = load(rel)
s = rep(s, "	DOREPLIFETIME_CONDITION(AXGearCCPawn, NetOwn, COND_OwnerOnly);   // 🔴 持ち主だけ（N-10）\n",
        "	DOREPLIFETIME_CONDITION(AXGearCCPawn, NetOwn, COND_OwnerOnly);   // 🔴 持ち主だけ（N-10）\n"
        "	// 🔴 監査 段 4 波 4 B-1 (c): エンジンが全員に配る PlayerState・Controller・Owner は人の機体だけ非 null = 影分身（null）と見分けられた → 持ち主だけへ\n"
        "	//    （他機の手元では、ほかの人の機体も bot と同じに見える。名札を作るときは CC の欄で配り、分身にも写す）\n"
        "	ResetReplicatedLifetimeProperty(StaticClass(), APawn::StaticClass(), FName(TEXT(\"PlayerState\")), COND_OwnerOnly, OutLifetimeProps);\n"
        "	ResetReplicatedLifetimeProperty(StaticClass(), APawn::StaticClass(), FName(TEXT(\"Controller\")), COND_OwnerOnly, OutLifetimeProps);\n"
        "	ResetReplicatedLifetimeProperty(StaticClass(), AActor::StaticClass(), FName(TEXT(\"Owner\")), COND_OwnerOnly, OutLifetimeProps);\n", rel)
s = rep(s, "	const bool bMe = IsPlayerControlled();\n",
        "	const bool bMe = IsLocallyControlled();   // 🔴 監査 段 4 波 4 B-1 (d): 「自機」= この機械で操っている機体（前 = IsPlayerControlled = 人の機体なら他人の機体でも自機の灯だった）\n"
        "	bLookLocalSeen = bMe;\n", rel)
s = rep(s, "	if (IsLocallyControlled() && IsPlayerControlled()) { AXGearCCCombatView::Get(GetWorld()); }\n",
        "	if (IsLocallyControlled() && IsPlayerControlled()) { AXGearCCCombatView::Get(GetWorld()); }\n"
        "	if (bLookApplied && IsLocallyControlled() != bLookLocalSeen) { ApplyTeamLook(); }   // 持ち主が届いた・外れた = 灯を塗り直す\n", rel)
OLD_PUSH = ("			for (TActorIterator<AXGearCCPawn> It(GetWorld()); It && Move->NOthers < 8; ++It)\n"
            "			{\n"
            "				if (*It == this || It->bDead || !It->Hull) { continue; }\n"
            "				const FVector Op = It->Hull->GetComponentLocation();\n"
            "				if (FMath::Abs(Op.Z - Here.Z) > 300.f) { continue; }\n"
            "				const FVector Eo = It->Hull->GetScaledBoxExtent();\n"
            "				Move->OtherCm[Move->NOthers] = FVector2D(Op.X, Op.Y);\n"
            "				Move->OtherRCm[Move->NOthers] = 0.5f * float(Eo.X + Eo.Y);\n"
            "				PushListDbg.Add(*It);\n"
            "				++Move->NOthers;\n"
            "			}\n")
NEW_PUSH = r'''			// 🔴 監査 段 4 波 4 B-2: 相手 = 届く距離（半径の和 + 4 m）の内を近い順に 8 機（前 = アクタの並びの先頭から 8 機 = 分身で 9 機を越えると接している機体が落ち、並びは両側で違った）
			struct FPushCand { float D2; FVector2D P; float R; AXGearCCPawn* Who; };
			TArray<FPushCand, TInlineAllocator<24>> Cand;
			for (TActorIterator<AXGearCCPawn> It(GetWorld()); It; ++It)
			{
				if (*It == this || It->bDead || !It->Hull) { continue; }
				const FVector Op = It->Hull->GetComponentLocation();
				if (FMath::Abs(Op.Z - Here.Z) > 300.f) { continue; }
				const FVector Eo = It->Hull->GetScaledBoxExtent();
				const float Ro = 0.5f * float(Eo.X + Eo.Y);
				const float D2 = float(FVector2D::DistSquared(FVector2D(Op.X, Op.Y), FVector2D(Here.X, Here.Y)));
				const float Reach = Move->PushRCm + Ro + XGearCC::Skill::PushListReachCm;
				if (D2 > Reach * Reach) { continue; }
				Cand.Add(FPushCand{ D2, FVector2D(Op.X, Op.Y), Ro, *It });
			}
			Cand.Sort([](const FPushCand& A, const FPushCand& B) { return A.D2 < B.D2; });
			for (const FPushCand& Cn : Cand)
			{
				if (Move->NOthers >= 8) { break; }
				Move->OtherCm[Move->NOthers] = Cn.P;
				Move->OtherRCm[Move->NOthers] = Cn.R;
				PushListDbg.Add(Cn.Who);
				++Move->NOthers;
			}
'''
s = rep(s, OLD_PUSH, NEW_PUSH, rel)
save(p, crlf, s)
print("ok", rel)

# ================================================================ 定数
rel = os.path.join(X, "XGearCCTuning.h")
p, crlf, s = load(rel)
s = rep_line(s, "		constexpr float FoeHpGapSec = 0.1f;",
             "		constexpr float FoeHpGapSec = 0.1f;   // 🔴 docs/78 §5i-3: 当てた敵の HP を同じ相手へ送る間隔の下限（ドローンは毎刻み当たる = 1 秒に 120 回にしない）\n"
             "		constexpr float PushListReachCm = 400.f;   // 🔴 監査 段 4 波 4 B-2: 押し合いの相手に入れる距離 = 半径の和 + 4 m（1 フレームの間に動く分 + 追い付きの刻みの分の余白）\n", rel)
save(p, crlf, s)
print("ok", rel)

# ================================================================ 器（印の出どころ・HP の届け方・関係）
rel = os.path.join(X, "XGearCCTeamState.h")
p, crlf, s = load(rel)
s = rep(s, "	UPROPERTY() int32 TargetHP = -1;   // 🔴 印の付いた敵の HP",
        "	UPROPERTY(NotReplicated) float HpEndTime = 0.f;   // 🔴 HP を載せてよい印（スキャン）の終わり（サーバーだけ = R-1 の推し）\n"
        "	UPROPERTY() int32 TargetHP = -1;   // 🔴 印の付いた敵の HP", rel)
s = rep_line(s, "	void ServerMark(AXGearCCPawn* Target, float EndTime);",
             "	void ServerMark(AXGearCCPawn* Target, float EndTime, bool bWithHP);   // 印を付ける（在れば延ばす）。bWithHP = スキャンの印（HP を載せてよい）\n", rel)
s = rep_line(s, "	void ServerSetHP(const TArray<FXGearCCTeamHP>& In, bool bMarkHP);",
             "	void ServerSetHP(const TArray<FXGearCCTeamHP>& In, int32 MarkHpMode, float Now);   // 味方の HP と印の付いた敵の HP を書く（0 = 印に HP なし / 1 = スキャンの印だけ / 2 = 印の全部）\n", rel)
save(p, crlf, s)
print("ok", rel)

rel = os.path.join(X, "XGearCCTeamState.cpp")
p, crlf, s = load(rel)
s = rep(s, "	return VP && Team >= 0 && VP->Team == int32(Team);\n",
        "	return VP && VP->ConfigSerial > 0 && Team >= 0 && VP->Team == int32(Team);   // 🔴 監査 段 4 波 4 C-13: 設定が済んだ機体だけ（Team の既定 0 の窓 = 器に味方の HP が乗ったので閉じる）\n", rel)
s = rep(s, "void AXGearCCTeamState::ServerMark(AXGearCCPawn* Target, float EndTime)\n{\n	if (!HasAuthority() || !Target) { return; }\n"
           "	for (FXGearCCMark& M : Marks) { if (M.Target == Target) { M.EndTime = FMath::Max(M.EndTime, EndTime); return; } }\n"
           "	FXGearCCMark M;\n	M.Target = Target;\n	M.EndTime = EndTime;\n	Marks.Add(M);\n}\n",
        "void AXGearCCTeamState::ServerMark(AXGearCCPawn* Target, float EndTime, bool bWithHP)\n{\n	if (!HasAuthority() || !Target) { return; }\n"
        "	for (FXGearCCMark& M : Marks) { if (M.Target == Target) { M.EndTime = FMath::Max(M.EndTime, EndTime); if (bWithHP) { M.HpEndTime = FMath::Max(M.HpEndTime, EndTime); } return; } }\n"
        "	FXGearCCMark M;\n	M.Target = Target;\n	M.EndTime = EndTime;\n	M.HpEndTime = bWithHP ? EndTime : 0.f;\n	Marks.Add(M);\n}\n", rel)
s = rep(s, "if (!Marks[i].Target || Marks[i].Target->bDead || Now >= Marks[i].EndTime) { Marks.RemoveAt(i); }",
        "if (!Marks[i].Target || Marks[i].Target->bDead || Marks[i].Target->IsActorBeingDestroyed() || Now >= Marks[i].EndTime) { Marks.RemoveAt(i); }", rel)   # 🔴 C-11: 割れた分身の印も消す
s = rep(s, "void AXGearCCTeamState::ServerSetHP(const TArray<FXGearCCTeamHP>& In, bool bMarkHP)\n",
        "void AXGearCCTeamState::ServerSetHP(const TArray<FXGearCCTeamHP>& In, int32 MarkHpMode, float Now)\n", rel)
s = rep(s, "		const int32 H = (bMarkHP && M.Target && !M.Target->bDead) ? FMath::Clamp(FMath::CeilToInt(FMath::Max(M.Target->HP, 0.f)), 0, 32767) : -1;\n",
        "		// 🔴 R-1 の推し: HP を載せるのはスキャンの印の間だけ（docs/89 §7.3「スキャン中の敵」・docs/86 §6）。ドローンの張り付き・分身の割れの印は印だけ\n"
        "		const bool bWant = (MarkHpMode == 2) || (MarkHpMode == 1 && Now < M.HpEndTime);\n"
        "		const int32 H = (bWant && M.Target && !M.Target->bDead) ? FMath::Clamp(FMath::CeilToInt(FMath::Max(M.Target->HP, 0.f)), 0, 32767) : -1;\n", rel)
save(p, crlf, s)
print("ok", rel)

# ================================================================ 規則
rel = os.path.join(X, "XGearCCRules.h")
p, crlf, s = load(rel)
s = rep_line(s, "	void MarkFor(int32 TeamOfViewer",
             "	void MarkFor(int32 TeamOfViewer, AXGearCCPawn* Target, float Sec, bool bWithHP = false);   // 見ている側のチームの器に印（bWithHP = スキャン = HP を載せてよい）\n", rel)
save(p, crlf, s)
print("ok", rel)

rel = os.path.join(X, "XGearCCRules.cpp")
p, crlf, s = load(rel)
s = rep(s, "Target->Move->bFlyDesc = false; Target->Move->FlyGraceT = 0.f; }\n",
        "Target->Move->bFlyDesc = false; Target->Move->FlyGraceT = 0.f; Target->Move->ExtT = 0.f; Target->Move->DashT = 0.f; }   // 🔴 監査 C-1: 撃破で押しと突進も消す\n", rel)
save(p, crlf, s)
print("ok", rel)

rel = os.path.join(X, "XGearCCExt.cpp")
p, crlf, s = load(rel)
s = rep(s, "	GBridges.Reset();\n	GBrParamLogged = false;\n",
        "	GBridges.Reset();\n	GBrParamLogged = false;\n"
        "	GBrWCm = 1000.f; GBrHeadWCm = 1800.f; GBrHeadLenCm = 900.f; GBrThickCm = 160.f;   // 🔴 監査 C-7: 次の盤面に行が無ければ既定へ（前の盤面の値を持ち越さない）\n", rel)
save(p, crlf, s)
print("ok", rel)

rel = os.path.join(X, "XGearCCSkills.cpp")
p, crlf, s = load(rel)
# ---- R-1 の CFG
s = rep_line(s, "// 🔴 docs/78 §5i-3 と docs/86 §6 の食い違いの推し（既定 1）",
             "// 🔴 docs/78 §5i-3 と docs/86 §6 の食い違いの推し（既定 1）: 印の付いた敵の HP の棒 = 0 届けない / 1 スキャンの印だけ（docs/89 §7.3・docs/86 §6）/ 2 印の全部（ドローン・分身の割れも = 監査 波 4 R-1 の前の形）\n", rel)
s = rep_line(s, "	TEXT(\"CC スキャン中の敵の HP の棒（docs/86 §6・docs/89 §7.3）",
             "	TEXT(\"CC 印の付いた敵の HP の棒（docs/86 §6・docs/89 §7.3）: 0 = 届けない（docs/78 §5i-3 の文言どおり = 当てたときだけ）/ 1 = スキャンの印だけ（既定）/ 2 = 印の全部（ドローンの張り付き・分身の割れも）\"));\n", rel)
s = rep(s, "	Ts->ServerMark(Target, Now() + Sec * ((Target->RoleIdx == 4) ? Skill::ThinShadowK : 1.f));   // 薄い影: ジャマーに付く印は半分\n",
        "	Ts->ServerMark(Target, Now() + Sec * ((Target->RoleIdx == 4) ? Skill::ThinShadowK : 1.f), bWithHP);   // 薄い影: ジャマーに付く印は半分\n", rel)
s = rep(s, "void UXGearCCRules::MarkFor(int32 TeamOfViewer, AXGearCCPawn* Target, float Sec)\n",
        "void UXGearCCRules::MarkFor(int32 TeamOfViewer, AXGearCCPawn* Target, float Sec, bool bWithHP)\n", rel)
s = rep(s, "				MarkFor(P->Team, *It, Skill::ScanSec);\n", "				MarkFor(P->Team, *It, Skill::ScanSec, true);   // スキャン = HP を載せてよい印\n", rel)
s = rep(s, "			if (AXGearCCTeamState* Ts = TeamSt[FMath::Clamp(int32(D->Team), 0, 1)].Get()) { Ts->ServerMark(Tg, Now() + 0.5f); }\n",
        "			if (!Tg->bIsDecoy) { if (AXGearCCTeamState* Ts = TeamSt[FMath::Clamp(int32(D->Team), 0, 1)].Get()) { Ts->ServerMark(Tg, Now() + 0.5f, false); } }   // 🔴 監査 C-11: 分身には印を付けない（割るだけ）\n", rel)
s = rep(s, "				for (TActorIterator<AXGearCCPawn> It(W); It; ++It) { if (!It->bDead && It->Team != t) { Ts->ServerMark(*It, Now() + 3.f); } }\n",
        "				for (TActorIterator<AXGearCCPawn> It(W); It; ++It) { if (!It->bDead && It->Team != t) { Ts->ServerMark(*It, Now() + 3.f, false); } }\n", rel)
s = rep(s, "		Ts->ServerSetHP(L, GXGearCCMarkHP != 0);\n", "		Ts->ServerSetHP(L, GXGearCCMarkHP, Now());\n", rel)
# ---- B-1 の写し
s = rep(s, "	D->HP = Of->HP;\n	D->SetDrive(1.f, Steer, false);\n",
        "	D->HP = Of->HP;\n"
        "	// 🔴 監査 段 4 波 4 B-1: 敵に届く欄は本物の写しにする（[CC-DECOY-REP] が名指しした欄 = 設定の版・置き直しの番号）+ 状態の旗の元（封印・破甲・ミラージュの速さ）\n"
        "	D->ConfigSerial = Of->ConfigSerial;\n"
        "	if (D->Move && Of->Move) { D->Move->PlaceSerial = Of->Move->PlaceSerial; }\n"
        "	D->Sk.SilenceT = Of->Sk.SilenceT;\n"
        "	D->Sk.ArmorBreakUntil = Of->Sk.ArmorBreakUntil;\n"
        "	D->Sk.MirageUntil = Of->Sk.MirageUntil;\n"
        "	D->StatusBits = Of->StatusBits;\n"
        "	D->SetDrive(1.f, Steer, false);\n", rel)
s = rep(s, "			SpawnDecoy(Al, Skill::CloneSteer, 3.f);\n			Al->Sk.MirageUntil = Now() + Skill::MirageSec;\n",
        "			Al->Sk.MirageUntil = Now() + Skill::MirageSec;   // 🔴 監査 B-1 (f): 速さを先に書く = 分身の写しに入る（分身も × 1.25）\n			SpawnDecoy(Al, Skill::CloneSteer, 3.f);\n", rel)
s = rep(s, "				if (E == P || E->bDead || E->bIsDecoy || !CanHarm(P, E)) { continue; }\n",
        "				if (E == P || E->bDead || !CanHarm(P, E)) { continue; }\n", rel)
s = rep(s, "				E->Sk.SilenceT = Skill::PulseSec;\n				for (const TWeakObjectPtr<AXGearCCDrone>& Dw : Drones)",
        "				E->Sk.SilenceT = Skill::PulseSec;\n"
        "				if (E->bIsDecoy) { continue; }   // 🔴 監査 B-1 (e): 分身にも封印の旗（効くのは旗だけ = スキルは無い）。ドローンと数には入れない\n"
        "				for (const TWeakObjectPtr<AXGearCCDrone>& Dw : Drones)", rel)
# ---- B-3 の枠
NEW_SEND = r'''void UXGearCCRules::SendFoeHP(AXGearCCPawn* From, AXGearCCPawn* Target, bool bForce)
{
	if (!From || !Target || From->Team == Target->Team || Target->bIsDecoy) { return; }
	FXGearCCSkillState& K = From->Sk;
	auto SendNow = [this, From](FXGearCCSkillState::FFoeHpSlot& Sl)
	{
		Sl.bPend = false;
		AXGearCCPawn* T = Sl.T.Get();
		if (!T) { return; }
		From->ClientFoeHP(T, FMath::Clamp(FMath::CeilToInt(FMath::Max(T->HP, 0.f)), 0, 32767));
		Sl.At = Now();
		++FoeHpSent;
	};
	// 🔴 監査 段 4 波 4 B-3: 相手ごとの枠（4 つ）。無ければ空きの枠、無ければ送った時刻がいちばん古い枠を譲る（譲る枠に送り残しが在れば先に送る = 落とさない）
	int32 Si = -1;
	for (int32 i = 0; i < 4 && Si < 0; ++i) { if (K.FoeHp[i].T.Get() == Target) { Si = i; } }
	if (Si < 0)
	{
		for (int32 i = 0; i < 4 && Si < 0; ++i) { if (!K.FoeHp[i].T.IsValid()) { Si = i; } }
		if (Si < 0)
		{
			Si = 0;
			for (int32 i = 1; i < 4; ++i) { if (K.FoeHp[i].At < K.FoeHp[Si].At) { Si = i; } }
			if (K.FoeHp[Si].bPend) { SendNow(K.FoeHp[Si]); }
		}
		K.FoeHp[Si].T = Target;
		K.FoeHp[Si].At = -1000.f;
		K.FoeHp[Si].bPend = false;
	}
	FXGearCCSkillState::FFoeHpSlot& Sl = K.FoeHp[Si];
	if (!bForce && Now() - Sl.At < Skill::FoeHpGapSec) { Sl.bPend = true; return; }   // 同じ相手へは 0.1 秒に 1 回（送り残しは TickTeamHP が送る）
	SendNow(Sl);
}

'''
s = cut(s, "void UXGearCCRules::SendFoeHP(AXGearCCPawn* From, AXGearCCPawn* Target, bool bForce)\n", "void UXGearCCRules::TickTeamHP()\n", NEW_SEND, rel)
s = rep(s, "	for (TActorIterator<AXGearCCPawn> It(W); It; ++It)\n	{\n		FXGearCCSkillState& K = It->Sk;\n"
           "		if (K.bFoeHpPend && Now() - K.FoeHpAt >= Skill::FoeHpGapSec) { SendFoeHP(*It, K.FoeHpTo.Get(), true); K.bFoeHpPend = false; }\n	}\n",
        "	for (TActorIterator<AXGearCCPawn> It(W); It; ++It)\n	{\n"
        "		for (FXGearCCSkillState::FFoeHpSlot& Sl : It->Sk.FoeHp)\n"
        "		{\n"
        "			if (Sl.bPend && Now() - Sl.At >= Skill::FoeHpGapSec) { Sl.bPend = false; if (AXGearCCPawn* T = Sl.T.Get()) { SendFoeHP(*It, T, true); } }\n"
        "		}\n	}\n", rel)
# ---- 台本 18: HP の無い印（E0）
s = rep(s, "						MarkFor(H->Team, E1, 4.f);\n",
        "						MarkFor(H->Team, E1, 4.f, true);   // スキャンの印 = HP を載せてよい\n"
        "						MarkFor(H->Team, E0, 4.f, false);  // 🔴 HP の無い印（ドローンの張り付き・分身の割れと同じ）= 印の HP は届かない\n", rel)
s = rep(s, "						UE_LOG(LogTemp, Warning, TEXT(\"[CC-HPS] t=%.2f 印: %s を人のチームに 4 秒（HP %d）\"), El, *Tag(E1), HPq(E1));\n",
        "						UE_LOG(LogTemp, Warning, TEXT(\"[CC-HPS] t=%.2f 印: %s を人のチームに 4 秒（HP %d）・HP の無い印 %s\"), El, *Tag(E1), HPq(E1), *Tag(E0));\n", rel)
save(p, crlf, s)
print("ok", rel)

# ================================================================ 台帳（C-14 + B-1 + R-1）
rp = os.path.join(REPO, "data", "cc_net_registry.json")
reg = json.load(io.open(rp, encoding="utf-8"))
inh = {e["name"] for e in reg["inherited"]}
add_inh = [
    {"name": "APawn::PlayerState（エンジンの複製）", "to": "持ち主だけ（ResetReplicatedLifetimeProperty で COND_OwnerOnly）",
     "rate": "変わったとき",
     "note": "🔴 監査 段 4 波 4 B-1 (c): エンジンの既定は全員（UE_5.7 Pawn.cpp:1281）= 人の機体だけ非 null で、bot と影分身（null）と見分けられた → 持ち主だけ。他機の手元では、ほかの人の機体も IsPlayerControlled() が偽 = 名札を作るときは CC の欄で配り、分身にも写す"},
    {"name": "APawn::Controller・AActor::Owner（エンジンの複製）", "to": "持ち主だけ（ResetReplicatedLifetimeProperty で COND_OwnerOnly）",
     "rate": "変わったとき",
     "note": "🔴 監査 段 4 波 4 B-1 (c): エンジンの既定は全員（Pawn.cpp:1282・ActorReplication.cpp:542）= 人の機体だけ PlayerController を指していた（敵の手元では解けない参照でも、番号の有無で見分けられる形）→ 持ち主だけ"},
    {"name": "AXGearCCPawn（影分身 = 同じクラスの機体を規則が出す）", "to": "全員（bAlwaysRelevant）",
     "rate": "機体の姿 30 /s・設定の欄は出たとき",
     "note": "ジャマーの Q で 2 体・F で 30 m の内の味方の数まで・6 秒。1 チーム同時に最大 6 体 = 機体の複製が最大 +12（下りは未測定 = 監査 段 4 波 4 J-4）。🔴 敵に届く欄は本物の写し（B-1）= 出て 0.3 秒後にサーバーが全部の欄を比べる [CC-DECOY-REP]（名札の欄の違い 0 がゲートの行）"},
]
for e in add_inh:
    if e["name"] not in inh:
        reg["inherited"].append(e)
sow = {e["name"] for e in reg["server_only_writes"]}
add_sow = [
    {"name": "突進の残りと向き・押しの長さ（運動の状態）", "pattern": r"Move->(DashT|DashDirX|DashDirY|ExtT0)\s*(=[^=]|\*=|\+=|-=)",
     "allow_files": [r"XGearCCRules\.cpp", r"XGearCCSkills\.cpp", r"XGearCCMovement\.cpp"]},
    {"name": "突進できる役（機体が毎フレーム入れる設定 = 両側で同じ）", "pattern": r"(->|\.)bDashRole\s*=[^=]", "allow_files": [r"XGearCCPawn\.cpp"]},
    {"name": "印の付いた敵の HP（FXGearCCMark::TargetHP）", "pattern": r"(->|\.)TargetHP\s*=[^=]", "allow_files": [r"XGearCCTeamState\.cpp"]},
    {"name": "設定の版・置き直しの番号（影分身は本物の写し = 監査 段 4 波 4 B-1）", "pattern": r"(->|\.)(ConfigSerial|PlaceSerial)\s*=[^=]",
     "allow_files": [r"XGearCCPawn\.cpp", r"XGearCCMovement\.cpp", r"XGearCCSkills\.cpp", r"XGearCCGameMode\.(cpp|h)"]},
]
for e in add_sow:
    if e["name"] not in sow:
        reg["server_only_writes"].append(e)
for r in reg["replicated"]:
    if r["name"] == "AXGearCCPawn::NetOwn":
        r["note"] = ("照合の欄 = 使った入力の番号・くり返し・舵の利き・頭打ち・ブーストの残量と待ち・落下の欄・飛行（基準の床・EN・猶予・着地の点）・外からの押し（ExtVX・ExtVY・ExtT・ExtT0）・"
                     "突進（DashT・DashCdT・DashDirX・DashDirY）・Flags2（1 ブースト不可 / 2 飛行 / 4 自動着地 / 8 降下 / 16 封印）。🔴 敵に配らない（N-10）")
    elif r["name"] == "AXGearCCPawn::StatusBits":
        r["note"] = "状態の旗（見え）: 1 麻痺・2 減速・4 封印・8 破甲。🔴 影分身にも本物と同じに立てる（封印・破甲・ミラージュは出た時に写す・パルスは分身にも旗 = 監査 段 4 波 4 B-1 (e)）"
    elif r["name"] == "AXGearCCPawn::ConfigSerial":
        r["note"] = "設定の版（クライアントは 1 以上を待ってから予測を始める）。🔴 bot は Configure を通らない = 0・人は 1 以上 → 影分身は本物の写し（監査 段 4 波 4 B-1 (a)）"
    elif r["name"] in ("AXGearCCTeamState::Team", "AXGearCCTeamState::Marks", "AXGearCCTeamState::Lands"):
        r["rate"] = "変わったとき・上限 10 /s"
io.open(rp, "w", encoding="utf-8", newline="\n").write(json.dumps(reg, ensure_ascii=False, indent=1) + "\n")
print("ok registry")
print("ok p94")
