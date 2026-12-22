# -*- coding: utf-8 -*-
"""RI1 段 2b B: スローフィールドの決まりを docs/100 §12.3 に替える（規則・運動の刻み・HUD の字・計器の行）。1 回だけ当てる。
   使い方: py -3 -X utf8 tools/look/beta/ri1/patches/s2b_b_rule.py"""
import io
import os
import sys

R = "tools/ue/cpp_src/XGear/"
files = {}


def rd(n):
    if n not in files:
        files[n] = io.open(R + n, encoding="utf-8", newline="").read().replace("\r\n", "\n")
    return files[n]


def sub(n, a, b, cnt=1):
    t = rd(n)
    if t.count(a) != cnt:
        print("🔴 %s: %d か所（%d のはず）: %s" % (n, t.count(a), cnt, a[:140]))
        sys.exit(1)
    files[n] = t.replace(a, b)


def cut(n, a, b, new):
    """a の始まりから b の始まりの前までを new に替える"""
    t = rd(n)
    i = t.find(a)
    j = t.find(b, i + 1)
    if i < 0 or j <= i or t.count(a) != 1:
        print("🔴 %s: 切り取れない（i %d・j %d・%d か所）: %s" % (n, i, j, t.count(a), a[:120]))
        sys.exit(1)
    files[n] = t[:i] + new + t[j:]


# ════ 場の床の上に居るか（1 か所）════
files["XGearCCStake.cpp"] = '''// 🔴 RI1 段 2b（docs/100 §12.3）: スローフィールドの「場の床の上に居るか」。説明は XGearCCStake.h
#include "XGearCCStake.h"

XGearCCStake::EAt XGearCCStake::Where(const FField& F, const FVector& CenterCm, float HalfHeightCm, bool bAir, float T)
{
	if (F.Rm <= 0.f || T - F.StartTime < EffectSec || T >= F.EndTime) { return EAt::Time; }
	const double Dx = CenterCm.X - F.Pos.X, Dy = CenterCm.Y - F.Pos.Y, R = double(F.Rm) * 100.0;
	if (Dx * Dx + Dy * Dy > R * R) { return EAt::Out; }              // 機体の真ん中が円の外
	if (bAir) { return EAt::Air; }                                   // 飛んでいる・降下中 = 床に乗っていない
	const double Bottom = CenterCm.Z - double(HalfHeightCm) - F.Pos.Z;   // 箱の底の、床からの高さ
	if (Bottom < -double(BelowM) * 100.0 || Bottom > double(AboveM) * 100.0) { return EAt::Height; }
	return EAt::On;
}
'''

# ════ 運動 ════
H = "XGearCCMovement.h"
sub(H, "	//    刻みの中で、刻みの時計の時刻で XGearCCStake::Touch（網と同じ杭の表）= 両側で同じ判定。触れた = 状態 StakeSlowClk を「この刻み + 離れた後の秒ぶん」・StakeSlowPct = 倍率 %。\n",
    "	//    🔴 段 2b（docs/100 §12.3）: 刻みの中で、刻みの時計の時刻で XGearCCStake::OnField（場の床の上に居るか）= 両側で同じ判定。乗っている刻み = 状態 StakeSlowClk を「この刻み + 出た後の秒ぶん」・StakeSlowPct = 倍率 %。\n")
sub(H, "	float StakeYawDeg[4] = { 0.f, 0.f, 0.f, 0.f };\n", "")
sub(H, "// 置いたサーバーの時刻（杭の te はここから）", "// 置いたサーバーの時刻（効き始め = ここから XGearCCStake::EffectSec 秒）")
sub(H, "// 離れた後も遅い秒（配られた値 = 区画の Len）", "// 出た後も遅い秒（配られた値 = 区画の Len）")
sub(H, "	bool bStakeTouchStep = false;  // 計器: 最後の刻みで杭に触れていた（刻みの中だけ・状態ではない）\n	int64 StakeTouchSteps = 0, StakeSlowSteps = 0;   // 証人: 触れていた刻み・遅かった刻み\n",
    "	bool bStakeTouchStep = false;  // 最後の刻みで場の床の上に居た（刻みの中だけ・状態ではない）= HUD の字「スローフィールドの上」/「あと x 秒」\n	int64 StakeTouchSteps = 0, StakeSlowSteps = 0;   // 証人: 乗っていた刻み・遅かった刻み\n")
sub(H, "// 🔴 RI1 段 2: 杭の減速の残り（秒・触れている間は離れた後の 2 秒のまま = HUD の状態の行）", "// 🔴 RI1 段 2: 場の減速の残り（秒・乗っている間は出た後の 2 秒のまま）")
sub(H, "	float StakeFactor();           // 🔴 RI1 段 2: スローフィールドの杭（触れたか・遅い間か）を 1 刻み進めて倍率を返す（StepOnce の外）\n",
    "	float StakeFactor();           // 🔴 RI1 段 2: スローフィールド（床の上か・遅い間か）を 1 刻み進めて倍率を返す（StepOnce の外）\n"
    "	void StakeBite(float T, float VF, float VNorm, float& Target, float& Rate) const;   // 🔴 段 2b: 型 1 の地上（ブーストなし）へ場の減速を確かに効かせる\n"
    "	float StakeBiteCap(float Sp2, float VCap, float Want, float Dt) const;              // 🔴 段 2b: 型 1 のブースト（ProtoBoostPulse）の上限の食いつき\n"
    "	float StakeBiteRate(float Rate) const;                                             // 🔴 段 2b: 型 0 の速さの戻り\n"
    "	void StakeBiteEnv(float Dt);                                                       // 🔴 段 2b: 型 0 の頭打ち\n")

M = "XGearCCMovement.cpp"
sub(M, "// 🔴 RI1 段 2（DESIGN_ri1.md §14.4・§14.14）: スローフィールドの杭。触れたかは刻みの時計の時刻で決める（フレームで決めない = 踏み直しの全刻みで同じ答え）。\n//    触れた = StakeSlowClk を「この刻み + 離れた後の秒ぶんの刻み」へ（伸ばすだけ）・倍率は小さい方。切れたら 0 に戻す（両側で同じ刻み）。\n//    自陣の拠点の区画の中 = 触れても数えない・遅い間でも効かない（進む壁と同じ表）。刻みの時計が無い前の作り（xgear.CCSimHz 0）= 触れている刻みだけ遅い\n",
    "// 🔴 RI1 段 2（DESIGN_ri1.md §14.4・§14.14）・段 2b（§15・docs/100 §12.3）: スローフィールド。床の上に居るかは刻みの時計の時刻で決める（フレームで決めない = 踏み直しの全刻みで同じ答え）。\n//    乗っている刻み = StakeSlowClk を「この刻み + 出た後の秒ぶんの刻み」へ（伸ばすだけ）・倍率は小さい方。切れたら 0 に戻す（両側で同じ刻み）。\n//    自陣の拠点の区画の中 = 乗っていても数えない・遅い間でも効かない（進む壁と同じ表）。刻みの時計が無い前の作り（xgear.CCSimHz 0）= 乗っている刻みだけ遅い\n")
cut(M, "		XGearCCStake::FBodyBox Bx;\n", "			bStakeTouchStep = true;\n",
    "		for (int32 i = 0; i < NStake; ++i)\n		{\n"
    "			const XGearCCStake::FField Fs{ StakePosCm[i], StakeRm[i], StakeT0S[i], StakeEndS[i] };   // 並び = Pos・Rm・StartTime・EndTime（手元の写し = 区画の欄への代入の見張り n1 に当たらない形・値は同じ）\n"
    "			if (!XGearCCStake::OnField(Fs, L0, HalfHeightCm, bFlying || bDropping, float(Tc))) { continue; }   // 🔴 段 2b: 杭に触れたか → 場の床の上に居るか（規則と同じ関数）\n")
sub(M, "// 🔴 監査 β §5t 破-1（N-4）: 刻みの時計を 1 刻み進める（刻みの前に呼ぶ）。",
    "// 🔴 RI1 段 2b（docs/100 §12.3「場の上に居る間 −4 割・ブーストの速さにも掛かる」）: 倍率は掛かっていたのに、速さが付いて来なかった所（直す前の実測: 型 1 の W で × 0.62 に着くのが縁から 18.9 m・1.23 秒）。\n"
    "//    元 = 目標より速い間の落ち方が 惰行の 6 m/s²（型 1）・12 m/s²（型 0）。場の遅さが立っている刻みだけ Ri::SlowBiteMps2 で落とす。× 0.60 の速さに着いた後は、どの型も前の落ち方のまま（ブレーキの代わりにしない）\n"
    "FORCENOINLINE void UXGearCCMovement::StakeBite(float T, float VF, float VNorm, float& Target, float& Rate) const\n"
    "{\n"
    "	if (FMath::Abs(T) <= 0.01f) { Target = FMath::Min(Proto.IdleMps * StakeKStep, VNorm); }        // 無操作（牛歩）も同じ倍率（前 = 2.0 m/s のまま）\n"
    "	if (VF > VNorm) { Rate = FMath::Max(Rate, XGearCC::Ri::SlowBiteMps2); }\n"
    "	else if (T < -0.01f && VF < -VNorm * RevRatioK) { Rate = FMath::Max(Rate, XGearCC::Ri::SlowBiteMps2); }\n"
    "}\n"
    "FORCENOINLINE float UXGearCCMovement::StakeBiteCap(float Sp2, float VCap, float Want, float Dt) const { return FMath::Max(VCap, FMath::Min(Want, Sp2 - XGearCC::Ri::SlowBiteMps2 * Dt)); }\n"
    "FORCENOINLINE float UXGearCCMovement::StakeBiteRate(float Rate) const { return FMath::Max(Rate, XGearCC::Ri::SlowBiteMps2); }\n"
    "FORCENOINLINE void UXGearCCMovement::StakeBiteEnv(float Dt) { EnvMps = FMath::Max(bBoosting ? BoostVMaxMps : VMaxMps, EnvMps - FMath::Max(0.f, XGearCC::Ri::SlowBiteMps2 - XGearCC::Skill::SlowBiteMps2) * Dt); }\n\n"
    "// 🔴 監査 β §5t 破-1（N-4）: 刻みの時計を 1 刻み進める（刻みの前に呼ぶ）。")
sub(M, "AccMps2 * 0.5f); }   // 無操作 = 牛歩\n", "AccMps2 * 0.5f); }   // 無操作 = 牛歩\n		if (StakeKStep != 1.f && !bBrake) { StakeBite(T, VF, VNorm, Target, Rate); }   // 🔴 RI1 段 2b: 場の上の減速の食いつき（場の遅さの刻みだけ）\n")
sub(M, "		if (Want != Sp2) { const float K = Want / Sp2; VF *= K; VR *= K; }\n	}\n	const float Drag = FMath::Max(0.f, P.ThrustMps2) / FMath::Max(1.f, VRef * FMath::Clamp(P.BoostK, 0.2f, 3.f));\n	float G = FMath::Max(0.f, P.SlideGrip) + Drag;\n	if ((P.Assist & 2) != 0 && FMath::Abs(VR) > P.SlideCapK * VCap) {",
    "		if (StakeKStep != 1.f && Sp2 > VCap) { Want = StakeBiteCap(Sp2, VCap, Want, Dt); }   // 🔴 RI1 段 2b: 場の上 = 上限（× 0.60）へ確かに落とす\n"
    "		if (Want != Sp2) { const float K = Want / Sp2; VF *= K; VR *= K; }\n	}\n	const float Drag = FMath::Max(0.f, P.ThrustMps2) / FMath::Max(1.f, VRef * FMath::Clamp(P.BoostK, 0.2f, 3.f));\n	float G = FMath::Max(0.f, P.SlideGrip) + Drag;\n	if ((P.Assist & 2) != 0 && FMath::Abs(VR) > P.SlideCapK * VCap) {")
sub(M, "（🔴 段 4: 減速の間は食いつきの速さで）（ブーストの後・スロットルを戻した）= ゆるく戻る\n",
    "（🔴 段 4: 減速の間は食いつきの速さで）（ブーストの後・スロットルを戻した）= ゆるく戻る\n			if (StakeKStep != 1.f) { Rate = StakeBiteRate(Rate); }   // 🔴 RI1 段 2b: 場の上\n")
sub(M, "		if (VF > 0.f && VF * VF + VR * VR > EnvMps * EnvMps)\n",
    "		if (StakeKStep != 1.f && !bLegacy) { StakeBiteEnv(Dt); }   // 🔴 RI1 段 2b: 場の上\n		if (VF > 0.f && VF * VF + VR * VR > EnvMps * EnvMps)\n")

P = "XGearCCPawn.cpp"
sub(P, "= 刻みの中で両側が同じ判定（XGearCCStake::Touch）。\n", "= 刻みの中で両側が同じ判定（🔴 段 2b: XGearCCStake::OnField = 床の上に居るか）。\n")
sub(P, "				Move->StakeYawDeg[i] = Fd.Yaw;\n", "")
PH = "XGearCCPawn.h"
sub(PH, "	float StakeBurstT0[2] = { -1.f, -1.f };                   // 受ける側: 150 を受けた場（置いた時刻で見分ける = 1 つの場につき 1 回）\n",
    "	float StakeBurstAt = -100.f;                              // 受ける側: 最後に突き出しの 150 を受けた時刻（計器・台本が読む = 規則は見ない。1 つの場につき 1 回 = 場の側の印）\n")

# ════ 数 ════
T = "XGearCCTuning.h"
sub(T, "		// スローフィールド（ディフェンダーの F・ビット 4）【決】半径 14 m・突き出しの 150 /【始】毎秒 40・× 0.60・離れて 2 秒・場 8 秒（上書き RiSlowDps・RiSlowPct・RiSlowHoldSec・RiSlowSec）\n",
    "		// スローフィールド（ディフェンダーの F・ビット 4・docs/100 §12.3）【決】半径 14 m・突き出しの 150 /【始】毎秒 40・× 0.60・出て 2 秒・場 8 秒（上書き RiSlowDps・RiSlowPct・RiSlowHoldSec・RiSlowSec）。効き始め = XGearCCStake::EffectSec\n")
sub(T, "		constexpr float SlowDps = 40.f, SlowPct = 60.f, SlowHoldSec = 2.f, SlowSec = 8.f;\n",
    "		constexpr float SlowDps = 40.f, SlowPct = 60.f, SlowHoldSec = 2.f, SlowSec = 8.f;\n"
    "		constexpr float SlowBiteMps2 = 30.f;       // 🔴 段 2b: 場の上で × 0.60 の速さまで落とす強さ m/s²（18.75 → 11.25 = 0.25 秒・約 3.8 m。ほかの減速の食いつき = Skill::SlowBiteMps2 12 は前のまま）\n")
sub(T, "配列から外すのは終わり + この秒（効きの終わりは刻みの Touch = 終わりの時刻）", "配列から外すのは終わり + この秒（効きの終わりは刻みの OnField = 終わりの時刻）")
sub(T, "// 🔴 RI1 段 2（DESIGN_ri1.md §14・docs/100 §12.1・§12.2）: 技 3 つ", "// 🔴 RI1 段 2（DESIGN_ri1.md §14・§15・docs/100 §12.1・§12.3）: 技 3 つ")
C = "XGearCCCfg.cpp"
sub(C, "スローフィールド（杭に触れた時だけ・150 / 毎秒 40 / 速さ × 0.60 / 離れて 2 秒・場 8 秒）", "スローフィールド（場の床の上に居る間・突き出し 150 を 1 回 / 毎秒 40 / 速さ × 0.60 / 出て 2 秒・場 8 秒 = docs/100 §12.3）")

# ════ 規則 ════
S = "XGearCCSkillsRi.cpp"
sub(S, "（触れたかは刻みの時計で XGearCCStake::Touch = 両側で同じ）", "（床の上に居るかは刻みの時計で XGearCCStake::OnField = 両側で同じ）")
cut(S, "	XGearCCStake::FField RiStakeOf(const FXGearCCField& Fd)\n", "// 🔴 RI1 段 2b の計器（読むだけ）: オーバードライブ 1 回ごとに 2 行",
    "	XGearCCStake::FField RiStakeOf(const FXGearCCField& Fd)\n	{\n		XGearCCStake::FField F;\n		F.Pos = FVector(Fd.Pos); F.Rm = Fd.R; F.StartTime = Fd.StartTime; F.EndTime = Fd.EndTime;\n		return F;\n	}\n}\n\n")
cut(S, "// 区画の種類 8 の周回（サーバーだけ）: 敵の機体ごと（CanHarm を通る物）に Touch。", "// 旗（全員）: 128 = 杭に触れて遅い",
    '''// 区画の種類 8 の周回（サーバーだけ・🔴 段 2b = docs/100 §12.3）: 場の床の上に居る敵の機体（CanHarm を通る物）へ
//   突き出しの瞬間（効き始めの最初の周回）= 全員に 150 を 1 回（印 = 場の側の FieldHP・サーバーだけ・天蓋の種類だけが読む欄 = 種類 8 では「150 を出した」）/ その後 = 毎秒 40（動いていても止まっていても同じ）。後から入った敵は 150 を受けない
void UXGearCCRules::TickStakeField(int32 Index, float Dt)
{
	if (!GS || !GS->Fields.IsValidIndex(Index)) { return; }
	const FXGearCCField Fd = GS->Fields[Index];   // 写し（ApplyDamage の中で配列が動いても読まない）
	const float Tn = Now();
	if (Tn >= Fd.EndTime || Tn - Fd.StartTime < XGearCCStake::EffectSec) { return; }
	AXGearCCPawn* Ow = FieldOwners.IsValidIndex(Index) ? FieldOwners[Index].Get() : nullptr;
	const XGearCCStake::FField F = RiStakeOf(Fd);
	const bool bBurst = FieldHP.IsValidIndex(Index) && FieldHP[Index] <= 0.f;
	if (bBurst) { FieldHP[Index] = 1.f; }
	int32 NBurst = 0;
	const float Dps = FMath::Max(XGearCCCfg::AltP(TEXT("RiSlowDps"), Ri::SlowDps), 0.f);   // 【始】
	auto Flush = [&](AXGearCCPawn* E, bool bForce)
	{
		FXGearCCSkillState& KE = E->Sk;
		if (KE.StakeDmgPend <= 0.f || (!bForce && Tn - KE.StakeMsgAt < Ri::SlowHitMsgSec)) { return; }
		if (AXGearCCPawn* Fm = KE.StakeDmgFrom.Get()) { if (RiHitMsg()) { Fm->ClientHit(E, KE.StakeDmgPend, E->bDead); } }
		KE.StakeDmgPend = 0.f;
		KE.StakeMsgAt = Tn;
	};
	for (TActorIterator<AXGearCCPawn> It(GetWorld()); It; ++It)
	{
		AXGearCCPawn* E = *It;
		if (E->bDead || !E->Move || int32(Fd.Team) == E->Team) { continue; }
		if (Ow ? !CanHarm(Ow, E) : E->InOwnBaseZone()) { continue; }   // 敵対の効果の口（自陣の拠点の区画の中には効かない）
		const XGearCCStake::EAt At = XGearCCStake::Where(F, E->GetActorLocation(), E->Move->HalfHeightCm, E->Move->bFlying || E->Move->bDropping, Tn);
		if (At != XGearCCStake::EAt::On)
		{
			if (At == XGearCCStake::EAt::Air) { RiFieldAirSec += double(Dt); }          // 計器: 円の内だが宙に居て外した（飛行・降下）
			else if (At == XGearCCStake::EAt::Height) { RiFieldHighSec += double(Dt); }  // 計器: 円の内だが床の高さの外（上の階・下の階・坂）
			Flush(E, false);
			continue;
		}
		FXGearCCSkillState& KE = E->Sk;
		if (bBurst)
		{
			KE.StakeBurstAt = Tn;
			SetHitSource(FVector(Fd.Pos));   // 当たりの源 = 場の真ん中
			const float Dm = ApplyDamage(E, Ri::SlowBurstDamage, Ow, TEXT("スローフィールド"));
			++NBurst;
			++RiBurstHits;
			RiBurstDmg += double(Dm);
			if (Ow && Dm > 0.f && RiHitMsg()) { Ow->ClientHit(E, Dm, E->bDead); }
			UE_LOG(LogTemp, Warning, TEXT("[CC-RI] t=%.2f スローフィールドの突き出し %s（%.0f）"), MatchT(), *E->GetName(), Dm);
			if (!IsValid(E) || E->IsActorBeingDestroyed() || E->bDead) { continue; }   // 影分身は割れた・倒れた
		}
		if (Dps <= 0.f) { continue; }
		SetHitSource(FVector(Fd.Pos));
		const float Dm = ApplyDamage(E, Dps * Dt, Ow, TEXT("スローフィールド"));
		++RiDotTicks;
		RiDotDmg += double(Dm);
		if (!IsValid(E) || E->IsActorBeingDestroyed()) { continue; }
		if (Dm > 0.f) { KE.StakeDmgPend += Dm; KE.StakeDmgFrom = Ow; }
		Flush(E, E->bDead);
	}
	if (bBurst) { UE_LOG(LogTemp, Warning, TEXT("[CC-RI] t=%.2f スローフィールドが突き出した（置いて %.2f 秒・床の上の敵 %d 機に 150）"), MatchT(), Tn - Fd.StartTime, NBurst); }
}

''')
sub(S, "// 旗（全員）: 128 = 杭に触れて遅い（", "// 旗（全員）: 128 = 場の上か、出て 2 秒の内で遅い（")
sub(S, "・杭に触れた %d 回（触れ始め・本物の機体）・遅くなった %d 回・遅かった機体の秒 %.1f（分身 %.1f は別）\"),", "・場に乗った %d 回（乗り始め・本物の機体）・遅くなった %d 回・遅かった機体の秒 %.1f（分身 %.1f は別）・円の内だが外した秒 宙 %.1f / 高さ %.1f\"),")
sub(S, "RiStakeTouchN, RiSlowOnN, RiStakeSlowSec, RiStakeSlowSecDecoy);", "RiStakeTouchN, RiSlowOnN, RiStakeSlowSec, RiStakeSlowSecDecoy, RiFieldAirSec, RiFieldHighSec);")
RH = "XGearCCRules.h"
sub(RH, "	double RiStakeSlowSecDecoy = 0.0;\n", "	double RiStakeSlowSecDecoy = 0.0;\n	double RiFieldAirSec = 0.0, RiFieldHighSec = 0.0;             // 🔴 段 2b の計器: 円の内に居たが 宙に居て / 床の高さの外で 効かなかった敵の秒\n")

# ════ HUD の字（場の上 = 秒を出さない・出た後 = 残りの秒）════
L = "XGearCCHUDLook.cpp"
ROW = 'Rows.Add({ FString::Printf(TEXT("減速・杭に触れた（離れて %.1f 秒）"), Me->Move ? Me->Move->StakeSlowLeftSec() : 0.f), 1 });'
NEW = 'Rows.Add({ (Me->Move && Me->Move->bStakeTouchStep) ? FString(TEXT("減速・スローフィールドの上")) : FString::Printf(TEXT("減速・あと %.1f 秒"), Me->Move ? Me->Move->StakeSlowLeftSec() : 0.f), 1 });'
sub(L, ROW, NEW, 2)
sub(L, "// 🔴 RI1 段 2（§14.5）: 杭の減速（触れている間は 2.0 のまま・離れると減る）", "// 🔴 RI1 段 2（§14.5）・段 2b: 場の上に居る間 = 秒なし / 出た後 = 残りの 2.0 → 0")
sub(L, "Its.Add({ 1, Me->Move ? Me->Move->StakeSlowLeftSec() : -1.f }); }   /* 🔴 RI1 段 2: 杭の減速 = 同じ印 + 残り秒 */",
    "Its.Add({ 1, (Me->Move && !Me->Move->bStakeTouchStep) ? Me->Move->StakeSlowLeftSec() : -1.f }); }   /* 🔴 RI1 段 2・段 2b: 場の減速 = 同じ印（場の上 = 秒なし・出た後 = 残り秒）*/")
K = "XGearCCSkills.cpp"
sub(K, "効きの終わり = 終わりの時刻（刻みの Touch）", "効きの終わり = 終わりの時刻（刻みの OnField）")
sub(K, "// 🔴 RI1 段 2（§14.2・§14.4）: 128 杭に触れて遅い /", "// 🔴 RI1 段 2（§14.2・§14.4・段 2b）: 128 場の上か出て 2 秒の内で遅い /")
V = "XGearCCCombatView6.cpp"
sub(V, "// 🔴 RI1 段 2（DESIGN_ri1.md §14.5）: 杭に触れた（旗 128）=", "// 🔴 RI1 段 2（DESIGN_ri1.md §14.5）・段 2b: 場の上に居る間と、出て 2 秒（旗 128）=")
V8 = "XGearCCCombatView8.cpp"
sub(V8, "杭に触れた機体の霜のフレーム", "場で遅い機体の霜のフレーム")

for n, t in files.items():
    io.open(R + n, "w", encoding="utf-8", newline="").write(t)
    print("OK", n)
for n in ("XGearCCStakeTable.h",):
    p = R + n
    if os.path.exists(p):
        os.remove(p)
        print("消した（git に残る）", n)
print("当てた")
