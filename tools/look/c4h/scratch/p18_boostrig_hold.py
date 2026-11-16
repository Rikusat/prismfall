# -*- coding: utf-8 -*-
# C-4H p18: (1) 保持 = 船首から外すのは左右の動きだけ（上下だけの動きでは外さない = 見上げた直後に A / D で曲がっても視点は船体に付いてくる）
#           (2) エイムのリグに「上下だけ動かしても船首に付いたまま」の行
#           (3) ブーストの計器のリグ（段 16・盤面 A の全段に足す）= 押し続けて BoostSec で切れる・離すまで再点火しない・待ち + 回復で満・点火の下限
import io, os
from patchlib import rd, wr, rep

s, crlf, P = rd("XGearCCPawn.cpp")
s = rep(s, '''		if (bMoved && bAimNoseLock)
		{
			bAimNoseLock = false;''', '''		if (!FMath::IsNearlyZero(MX) && bAimNoseLock)      // 🔴 外すのは左右の動きだけ（上下だけなら船首に付いたまま）
		{
			bAimNoseLock = false;''')
wr(P, s, crlf)

s, crlf, P = rd("XGearCCGameMode.h")
s = rep(s, '''	void AimInject(const FKey& Axis, double Counts, float Dt);''', '''	void AimInject(const FKey& Axis, double Counts, float Dt);
	// ---- ブーストの計器のリグ（段 16）----
	void TickBoostRig(float Dt, AXGearCCPawn* P, const FXGearCCSpawn& S0);
	float BoostT0 = 0.f, BoostT1 = 0.f, BoostT2 = 0.f, BoostMeterAtPress = 0.f;
	int32 BoostStarts0 = 0, BoostOk = 0, BoostNg = 0, BoostStartsAtPress = 0;
	bool bBoostPressDone = false;''')
wr(P, s, crlf)

s, crlf, P = rd("XGearCCGameMode.cpp")
s = rep(s, '''			if (GXGearCCRig == 9) { RigQueue = { 6, 1, 2, 3, 4, 5, 7, 14 }; }''', '''			if (GXGearCCRig == 9) { RigQueue = { 6, 1, 2, 3, 4, 16, 5, 7, 14 }; }''')
s = rep(s, '''	case 15:  // 🔴 C-4H: コアの内部''', '''	case 16:  // 🔴 C-4H: ブーストの計器（切れる・再点火しない・回復・点火の下限）
		TickBoostRig(Dt, P, S0);
		break;

	case 15:  // 🔴 C-4H: コアの内部''')
# エイムのリグ: 段 6（中クリック）の後に「上下だけ」の行を足す（保持だけ）= 既存の段 7 の頭で測る
s = rep(s, '''	case 7:   // 保持だけ: 小さく動かす（付き直す角の半分）→ 外れる → 止めて RelockIdleSec + 0.5 秒 → 付き直す
		KeyInject(EKeys::SpaceBar, true);
		if (A.Mode != 2) { Next(); break; }
		if (AimT <= 0.2f) {''', '''	case 7:   // 保持だけ: 上下だけ動かす 0.2 秒 → 船首に付いたまま（中クリックの直後 = 付いている）
		KeyInject(EKeys::SpaceBar, true);
		if (A.Mode != 2) { Next(); break; }
		if (AimT <= 0.2f) { AimInject(EKeys::MouseY, 300.0 * Dt, Dt); }
		else if (AimT >= 0.5f)
		{
			Row(P->bAimNoseLock && FMath::Abs(P->AimPitchDeg) > 0.5f,
			    FString::Printf(TEXT("保持・上下だけ動かす: 船首に付く %d（1 が条件 = 上下の動きでは外れない）・照準の上下 %+.2f°（動いている事）"), P->bAimNoseLock ? 1 : 0, P->AimPitchDeg));
			Next();
		}
		break;
	case 8:   // 保持だけ: 小さく動かす（付き直す角の半分）→ 外れる → 止めて RelockIdleSec + 0.5 秒 → 付き直す
		KeyInject(EKeys::SpaceBar, true);
		if (A.Mode != 2) { Next(); break; }
		if (AimT <= 0.2f) {''')
ANCH = "// ════ 🔴 C-4H: エイムのリグ（段 14）════\n"
assert s.count(ANCH) == 1
BOOST = '''// ════ 🔴 C-4H: ブーストの計器のリグ（段 16）════
//   旋回半径・最高速のリグは計器を減らさない設定（xgear.CCBoostInf）で測る = 計器そのもの（Ric が選ぶ「長さ・回復」の数）はここで測る。
//   役割ごとに: ① 押し続けて切れるまでの秒 = BoostSec ② 押したまま 1 秒 = 再点火しない ③ 離して満になるまでの秒 = 待ち + 回復
//   ④ 計器が点火の下限より少ない間に押しても点火しない。場所 = 裏道（最高速のリグと同じ）。押すのは機体の操縦の口（SetDrive = 入力の先の同じ変数）
void AXGearCCGameMode::TickBoostRig(float Dt, AXGearCCPawn* P, const FXGearCCSpawn& S0)
{
	const float Sx = (S0.P.X <= 0.f) ? 1.f : -1.f;
	UXGearCCMovement* M = P->Move;
	if (RigPhase == 0)
	{
		if (RigSub == 0) { BoostOk = 0; BoostNg = 0; }
		if (RigSub >= RoleCount())
		{
			UE_LOG(LogTemp, Warning, TEXT("[CC-BOOST-RIG] 判定 %s ブーストの計器 %d / %d 行 ｜ 挙動の組 %d"), BoostNg == 0 ? TEXT("✅") : TEXT("🔴"), BoostOk, BoostOk + BoostNg, HandIdx());
			P->ApplyRole(0);
			RigNext();
			return;
		}
		GXGearCCBoostInf = 0;
		P->ApplyRole(RigSub);
		if (!M->HasBoost())
		{
			UE_LOG(LogTemp, Warning, TEXT("[CC-BOOST-RIG] 役割 %s: 挙動の組 %d = ブースト無し（測る物が無い）"), Roles[RigSub].Key, HandIdx());
			++RigSub;
			return;
		}
		P->PlaceAt(FVector2D(S0.P.X + Sx * 33.f, -66.f), 90.f);
		BoostStarts0 = M->BoostStarts;
		bBoostPressDone = false;
		RigPhase = 1; RigT = 0.f;
		return;
	}
	auto Row = [&](bool bOk, const FString& Msg)
	{
		(bOk ? BoostOk : BoostNg)++;
		UE_LOG(LogTemp, Warning, TEXT("[CC-BOOST-RIG] %s 役割 %s: %s"), bOk ? TEXT("✅") : TEXT("🔴"), Roles[RigSub].Key, *Msg);
	};
	if (RigPhase == 1)
	{
		// ① 押し続ける → 切れるまで
		P->SetDrive(1.f, 0.f, false, true);
		if (RigT > 0.1f && !M->bBoosting)
		{
			BoostT0 = RigT;
			Row(FMath::Abs(BoostT0 - M->BoostSec) <= 0.08f && M->BoostMeter <= 0.001f && M->bBoostLock && M->BoostStarts - BoostStarts0 == 1,
			    FString::Printf(TEXT("押し続けて切れるまで %.2f 秒（設計 %.2f 秒 ±0.08）・計器 %.2f・点火 %d 回・空の錠 %d ｜ そのときの速さ %.2f m/s（ブーストの最高速 %.2f）"),
			                    BoostT0, M->BoostSec, M->BoostMeter, M->BoostStarts - BoostStarts0, M->bBoostLock ? 1 : 0, M->FwdSpeedMps, M->BoostVMaxMps));
			RigPhase = 2; RigT = 0.f;
		}
		else if (RigT > 12.f) { Row(false, TEXT("12 秒 押しても切れない")); RigPhase = 2; RigT = 0.f; }
	}
	else if (RigPhase == 2)
	{
		// ② 押したまま 1 秒 = 再点火しない（計器は回復していく）
		P->SetDrive(1.f, 0.f, false, true);
		if (RigT >= 1.0f)
		{
			Row(M->BoostStarts - BoostStarts0 == 1 && !M->bBoosting,
			    FString::Printf(TEXT("押したまま 1.0 秒: 点火 %d 回のまま（1 が条件 = 離すまで再点火しない）・計器 %.2f"), M->BoostStarts - BoostStarts0, M->BoostMeter));
			RigPhase = 3; RigT = 0.f; BoostT1 = -1.f;
		}
	}
	else if (RigPhase == 3)
	{
		// ③ 離して止まる → 満になるまでの秒。④ 途中（計器が点火の下限の半分を超えた所）で 0.2 秒 押す = 点火しない
		const bool bPressWin = !bBoostPressDone && M->BoostMeter >= 0.5f * M->BoostMinStart && M->BoostMeter < M->BoostMinStart - 0.03f;
		if (bPressWin && BoostT1 < 0.f) { BoostT1 = RigT; BoostStartsAtPress = M->BoostStarts; BoostMeterAtPress = M->BoostMeter; }
		const bool bPress = (BoostT1 >= 0.f && RigT - BoostT1 <= 0.2f && !bBoostPressDone);
		if (BoostT1 >= 0.f && RigT - BoostT1 > 0.2f && !bBoostPressDone)
		{
			bBoostPressDone = true;
			Row(M->BoostStarts == BoostStartsAtPress,
			    FString::Printf(TEXT("点火の下限: 計器 %.2f（下限 %.2f より少ない）で 0.2 秒 押す → 点火 %d 回（0 が条件）"), BoostMeterAtPress, M->BoostMinStart, M->BoostStarts - BoostStartsAtPress));
		}
		// 押す間だけブレーキを離す（ブレーキ中はブーストが効かない = 押した事にならない）
		P->SetDrive(0.f, 0.f, !bPress, bPress);
		if (M->BoostMeter >= 0.999f)
		{
			// 押したまま 1 秒の間も「ブーストを切ってからの秒」は進んでいる = 待ち + 回復 の起点は切れた時
			const float Tot = RigT + 1.0f, Exp = M->BoostRegenDelay + M->BoostRegenSec;
			Row(FMath::Abs(Tot - Exp) <= 0.12f && bBoostPressDone,
			    FString::Printf(TEXT("切れてから満になるまで %.2f 秒（設計 = 待ち %.2f + 回復 %.2f = %.2f 秒 ±0.12）・点火の下限の行を測った %d"),
			                    Tot, M->BoostRegenDelay, M->BoostRegenSec, Exp, bBoostPressDone ? 1 : 0));
			++RigSub; RigPhase = 0; RigT = 0.f;
		}
		else if (RigT > 20.f) { Row(false, TEXT("20 秒 待っても満にならない")); ++RigSub; RigPhase = 0; RigT = 0.f; }
	}
}

'''
s = s.replace(ANCH, BOOST + ANCH)
wr(P, s, crlf)

P = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))), "xgear_gate_table.py")
g = io.open(P, encoding="utf-8").read()
g = rep(g, '''def v_cc_aim(lines):''', '''def v_cc_boost(lines):
    # 🔴 C-4H: ブーストの計器のリグ（段 16）= 役割ごとに 4 行（切れる・再点火しない・点火の下限・回復）
    m = [re.search(r'\\[CC-BOOST-RIG\\] 判定 (\\S+) ブーストの計器 (\\d+) / (\\d+) 行 ｜ 挙動の組 (\\d+)', l) for l in lines]
    m = [x for x in m if x]
    if not m:
        return None, '[CC-BOOST-RIG] 判定 の行が無い（xgear.CCRig 16 か 9 で走る）'
    x = m[-1]
    if x.group(3) == '0':
        return None, '挙動の組 %s = ブースト無し = 測る物が無い' % x.group(4)
    bad = [l.split('[CC-BOOST-RIG] ', 1)[1] for l in lines if '[CC-BOOST-RIG] 🔴' in l]
    d = [re.search(r'押し続けて切れるまで ([\\d.]+) 秒（設計 ([\\d.]+) 秒', l) for l in lines]
    r = [re.search(r'切れてから満になるまで ([\\d.]+) 秒（設計 = 待ち [\\d.]+ \\+ 回復 [\\d.]+ = ([\\d.]+) 秒', l) for l in lines]
    ok = (x.group(1) == '✅') and x.group(2) == x.group(3) and int(x.group(3)) >= 16 and not bad
    return ok, '%s / %s 行（4 役割 × 切れる・再点火しない・点火の下限・回復）・挙動の組 %s ｜ 切れるまで 実測 / 設計 秒: %s ｜ 満になるまで: %s%s' % (
        x.group(2), x.group(3), x.group(4), ' '.join('%s/%s' % (y.group(1), y.group(2)) for y in d if y), ' '.join('%s/%s' % (y.group(1), y.group(2)) for y in r if y),
        '' if ok else ' ｜ 🔴 ' + ' / '.join(b[:70] for b in bad))


def v_cc_aim(lines):''')
g = rep(g, '''    dict(key='cc_aim', title='エイム（合成のマウス入力）', find=r'\\[CC-AIM-RIG\\]', verdict=v_cc_aim),
''', '''    dict(key='cc_aim', title='エイム（合成のマウス入力）', find=r'\\[CC-AIM-RIG\\]', verdict=v_cc_aim),
    dict(key='cc_boost', title='ブーストの計器（切れる・再点火しない・点火の下限・回復）', find=r'\\[CC-BOOST-RIG\\]', verdict=v_cc_boost),
''')
g = rep(g, "KINDS_CC = {'cc_keys': '決定論的', 'cc_aim': '決定論的', ", "KINDS_CC = {'cc_keys': '決定論的', 'cc_aim': '決定論的', 'cc_boost': '決定論的', ")
io.open(P, "w", encoding="utf-8", newline="\n").write(g)
print("ok")
