# -*- coding: utf-8 -*-
"""RI1 段 2b C: 規則の台本 72・73・74・76 を「場の床の上」の決まり（docs/100 §12.3）に合わせる。1 回だけ当てる（s2b_b_rule.py の後）。
   使い方: py -3 -X utf8 tools/look/beta/ri1/patches/s2b_c_test.py"""
import io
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
    t = rd(n)
    i = t.find(a)
    j = t.find(b, i + 1)
    if i < 0 or j <= i or t.count(a) != 1:
        print("🔴 %s: 切り取れない（i %d・j %d・%d か所）: %s" % (n, i, j, t.count(a), a[:120]))
        sys.exit(1)
    files[n] = t[:i] + new + t[j:]


N = "XGearCCTestRi.cpp"
sub(N, '#include "XGearCCStakeTable.h"\n', "")
sub(N, "		const float Sc = Rm / XGearCCStakeTable::BaseRm;\n", "		const float Sc = Rm / Ri::SlowRM;\n")
sub(N, "* XGearCCStakeTable::BaseRm / FMath::Max(Rm, 0.1f);", "* Ri::SlowRM / FMath::Max(Rm, 0.1f);")
cut(N, "	XGearCCStake::FField RiTStakeField(const FXGearCCField& Fd)", "	float RiTSpeedMps(const AXGearCCPawn* P)",
    '''	XGearCCStake::FField RiTStakeField(const FXGearCCField& Fd)   // 波括弧の初期化 = 写しへの代入を網の監査の N-1（区画の終わる時刻）と取り違えさせない（XGearCCMovement.cpp のループと同じ）
	{
		return XGearCCStake::FField{ FVector(Fd.Pos), Fd.R, Fd.StartTime, Fd.EndTime };
	}
	bool RiTOnField(const FXGearCCField& Fd, const AXGearCCPawn* P, float Tn)   // このフレームの時刻で場の床の上に居るか（規則と同じ関数）
	{
		return P && P->Move && XGearCCStake::OnField(RiTStakeField(Fd), P->GetActorLocation(), P->Move->HalfHeightCm, P->Move->bFlying || P->Move->bDropping, Tn);
	}
	// 🔴 段 2b: 「場の床の上に居るか」の表（作り物の位置・時刻・高さ）= 縁・時刻・宙・上の階の陰性対照をまとめて見る。返り = 外れた行の数
	int32 RiTWhereTable(FString& Out)
	{
		using namespace XGearCCStake;
		const FField F{ FVector(1000.f, 2000.f, 300.f), 14.f, 100.f, 108.f };
		struct FRow { const TCHAR* N; float Dx, Dz; bool bAir; float T; EAt Want; };
		const FRow Rows[] = {
			{ TEXT("真ん中"), 0.f, 0.f, false, 103.f, EAt::On }, { TEXT("縁の内 13.9 m"), 1390.f, 0.f, false, 103.f, EAt::On }, { TEXT("縁の外 14.1 m"), 1410.f, 0.f, false, 103.f, EAt::Out },
			{ TEXT("予告の間 1.39 秒"), 0.f, 0.f, false, 101.39f, EAt::Time }, { TEXT("効き始め 1.41 秒"), 0.f, 0.f, false, 101.41f, EAt::On }, { TEXT("終わり"), 0.f, 0.f, false, 108.f, EAt::Time },
			{ TEXT("飛行・降下中"), 0.f, 0.f, true, 103.f, EAt::Air }, { TEXT("床 + 1.9 m"), 0.f, 190.f, false, 103.f, EAt::On }, { TEXT("上の階 + 2.1 m"), 0.f, 210.f, false, 103.f, EAt::Height },
			{ TEXT("床 − 1.4 m"), 0.f, -140.f, false, 103.f, EAt::On }, { TEXT("下の階 − 1.6 m"), 0.f, -160.f, false, 103.f, EAt::Height } };
		int32 Bad = 0;
		for (const FRow& R : Rows)
		{
			const EAt G = Where(F, FVector(1000.f + R.Dx, 2000.f, 300.f + 42.f + R.Dz), 42.f, R.bAir, R.T);
			if (G != R.Want) { ++Bad; Out += FString::Printf(TEXT(" ✗%s（%d・線 %d）"), R.N, int32(G), int32(R.Want)); }
		}
		Out += FString::Printf(TEXT(" %d 行のうち外れ %d"), int32(UE_ARRAY_COUNT(Rows)), Bad);
		return Bad;
	}
''')

# ════ 台本 72 ════
sub(N, "	//   M[0] D 本人・M[1] F1 敵（飛び出す前から束 18 → 4 秒で束の間へ）・M[2] F2 敵（出た後の 3 秒に束 30）・M[3] F3 敵（外から走って束 84・24・60 を抜ける）・M[4] F4 敵（束の間）・M[5] A1 味方（飛び出す前から束 36）\n"
       "	//   3.0 D は出撃点（自陣の拠点の区画の中）で奥の手 100 → 3.5 F（出せないはず）/ 4.0 場所 / 4.5 F（場）/ 場 + 1.0 F3 走る / + 3.0 F2 を束 30・D を束 48（本人の除外）/ + 4.0 F1 を束の間へ / + 8.0 場の終わり / + 11.5 まとめ\n",
    "	//   🔴 段 2b（docs/100 §12.3 = 場の床の上に居る間）: M[0] D 本人（真ん中に居続ける = 遅くならない）・M[1] F1 敵（突き出す前から床の上で止まっている = 150 + 毎秒 40 → 場 + 4 秒で縁の外 15.6 m へ = 2 秒は遅い）・\n"
    "	//   M[2] F2 敵（場 + 3 秒に床の上 = 後から入った = 150 なし・毎秒 40）・M[3] F3 敵（外から走り抜ける）・M[4] F4 敵（縁のすぐ外 14.5 m = 何も起きない）・M[5] A1 味方（床の上 = 遅い・ダメージなし）\n"
    "	//   3.0 D は出撃点（自陣の拠点の区画の中）で奥の手 100 → 3.5 F（出せないはず）/ 4.0 場所 / 4.5 F（場）/ 場 + 1.0 F3 走る / + 3.0 F2 を床の上へ / + 4.0 F1 を縁の外へ / + 8.0 場の終わり / + 11.5 まとめ\n")
sub(N, 'AddMon(D, TEXT("D 本人")); AddMon(F1, TEXT("F1 敵・飛び出す前から束 18")); AddMon(F2, TEXT("F2 敵・出た後に束 30")); AddMon(F3, TEXT("F3 敵・走り抜ける"));',
       'AddMon(D, TEXT("D 本人・真ん中")); AddMon(F1, TEXT("F1 敵・突き出す前から床の上")); AddMon(F2, TEXT("F2 敵・後から床の上")); AddMon(F3, TEXT("F3 敵・走り抜ける"));')
sub(N, 'AddMon(F4, TEXT("F4 敵・束の間")); AddMon(A1, TEXT("A1 味方・飛び出す前から束 36"));', 'AddMon(F4, TEXT("F4 敵・縁のすぐ外")); AddMon(A1, TEXT("A1 味方・床の上"));')
sub(N, '''			UE_LOG(LogTemp, Warning, TEXT("[CC-RITEST] t=%.2f 台本 72（口 %d）: D %s は出撃点（自陣の拠点の区画の中 = %s）・奥の手 100 → 3.5 F = 出せないはず"), T, RRi, *Nm(D), RiTYN(GRi.bBaseIn));
''', '''			UE_LOG(LogTemp, Warning, TEXT("[CC-RITEST] t=%.2f 台本 72（口 %d）: D %s は出撃点（自陣の拠点の区画の中 = %s）・奥の手 100 → 3.5 F = 出せないはず"), T, RRi, *Nm(D), RiTYN(GRi.bBaseIn));
			FString Tb; GRi.WhereBad = RiTWhereTable(Tb);
			UE_LOG(LogTemp, Warning, TEXT("[CC-RITEST] t=%.2f 台本 72: 「場の床の上に居るか」の表 =%s %s"), T, *Tb, GRi.WhereBad == 0 ? TEXT("✅") : TEXT("❌"));
''')
cut(N, "		const XGearCCStakeTable::FStake&K18 = XGearCCStakeTable::Stakes[18];\n", "		if (GRi.Step == 1)\n		{\n			D->Move->bSkillF = (T >= 3.5f && T < 3.65f);\n",
    "		// 場の局所の置き場（cm）: F1 → 縁の外・F2・F4（縁のすぐ外 14.5 m）・A1・F3 の線の横\n"
    "		constexpr float F1x = 600.f, F1y = 500.f, F1ox = 0.f, F1oy = -1560.f, F2x = -600.f, F2y = 500.f, F4x = 0.f, F4y = 1450.f, A1x = 0.f, A1y = 900.f, RunLy = -500.f;\n")
sub(N, "			GRi.RunY = K24.Y;\n			Put(F1, At(K18.X, K18.Y), GRi.Yaw);\n			Put(A1, At(K36.X, K36.Y), GRi.Yaw);\n",
       "			GRi.RunY = RunLy;\n			Put(F1, At(F1x, F1y), GRi.Yaw);\n			Put(A1, At(A1x, A1y), GRi.Yaw);\n			Put(F4, At(F4x, F4y), GRi.Yaw);\n")
cut(N, "			// 束の間 = 場の局所を 50 cm × 5° で探す", "			for (FRiMon& Mn : GRi.M) { if (const AXGearCCPawn* P = Mn.P.Get()) { Mn.Hp0 = P->HP; } }\n			GRi.M[2].Hp0 = -1.f;", "")
sub(N, "			GRi.M[2].Hp0 = -1.f;   // F2 は束 30 に置いた時から\n", "			GRi.M[2].Hp0 = -1.f;   // F2 は床の上に置いた時から\n")
sub(N, '''（走る線 後ろ %.0f m・前 %.0f m・線の引き %lld 本）｜ F1 → 束 18・A1 → 束 36・F3 → 線の始め（局所 Y %.0f cm = 束 24 の横）・束の間 %d か所（F4 → 1 つ目）"),
			       T, *MapS(GRi.C), GRi.Yaw, GRi.LineBack, GRi.LineFwd, Tr, GRi.RunY, GRi.NGap);''',
    '''（走る線 後ろ %.0f m・前 %.0f m・線の引き %lld 本）｜ F1・A1 → 床の上・F3 → 線の始め（局所 Y %.0f cm）・F4 → 縁のすぐ外 %.2f m"),
			       T, *MapS(GRi.C), GRi.Yaw, GRi.LineBack, GRi.LineFwd, Tr, GRi.RunY, F4y / 100.f);''')
sub(N, "			if (F2) { Put(F2, At(K30.X, K30.Y), GRi.Yaw); GRi.M[2].Hp0 = F2->HP; }\n			Put(D, At(K48.X, K48.Y), GRi.Yaw);\n", "			if (F2) { Put(F2, At(F2x, F2y), GRi.Yaw); GRi.M[2].Hp0 = F2->HP; }\n")
sub(N, 'F2 を束 30（出きった後 = 突き出しは受けないはず）・D 本人を束 48 へ（本人は遅くならないはず）"), T, Age);', 'F2 を床の上へ（後から入った = 150 は受けないはず）"), T, Age);')
sub(N, "			if (F1) { Put(F1, GRi.NGap >= 2 ? GRi.Gap2 : At(0.f, -1350.f), GRi.Yaw); }\n", "			if (F1) { Put(F1, At(F1ox, F1oy), GRi.Yaw); }\n")
sub(N, '場 + %.2f 秒 F1 を%s へ移した（離れて 2 秒は遅いはず）"), T, Age, GRi.NGap >= 2 ? TEXT("束の間 2") : TEXT("場の縁（束の間 2 が無い）"));', '場 + %.2f 秒 F1 を縁の外 %.1f m へ移した（出て 2 秒は遅いはず・ダメージは止まるはず）"), T, Age, FMath::Abs(F1oy) / 100.f);')
sub(N, "		// 毎フレームの控え（規則のダメージ = このフレームの時刻で Touch・運動 = 最後の刻みの触れた・遅さ）\n", "		// 毎フレームの控え（規則のダメージ = このフレームの時刻で床の上か・運動 = 最後の刻みの床の上か・遅さ）\n")
sub(N, "		const XGearCCStake::FField Sf = RiTStakeField(GRi.Fd);\n		for (int32 i = 0; i < GRi.M.Num(); ++i)\n", "		for (int32 i = 0; i < GRi.M.Num(); ++i)\n")
sub(N, "			const bool bFrame = b8 && XGearCCStake::Touch(Sf, RiTBoxOf(P), Tn, false);\n			const bool bStep", "			const bool bFrame = b8 && RiTOnField(GRi.Fd, P, Tn);\n			const bool bStep")
sub(N, "				const bool bFrame = b8 && XGearCCStake::Touch(Sf, RiTBoxOf(P), Tn, false);\n				Row +=", "				const bool bFrame = b8 && RiTOnField(GRi.Fd, P, Tn);\n				Row +=")
sub(N, "				const bool bBurst = b8 && (P->Sk.StakeBurstT0[0] == GRi.Fd.StartTime || P->Sk.StakeBurstT0[1] == GRi.Fd.StartTime);\n", "				const bool bBurst = b8 && P->Sk.StakeBurstAt >= GRi.Fd.StartTime;\n")
sub(N, '本人: 杭に触れていたフレーム %d のうち遅かった %d ｜ 束の間 %d か所 ｜ 終わり + 0.5 秒で配列から外れた %s"),', '本人: 床の上に居たフレーム %d のうち遅かった %d ｜ 表の外れ %d 行 ｜ 終わり + 0.5 秒で配列から外れた %s"),')
sub(N, "GRi.SelfTouchFrames, GRi.SelfSlowFrames, GRi.NGap, RiTYN(GRi.bGoneOk));", "GRi.SelfTouchFrames, GRi.SelfSlowFrames, GRi.WhereBad, RiTYN(GRi.bGoneOk));")

# ════ 台本 73 ════
sub(N, "			const XGearCCStakeTable::FStake&K24 = XGearCCStakeTable::Stakes[24];\n			Put(J, RiTFieldLocalToWorld(GRi.PredPos, GRi.PredYaw, Ri::SlowRM, K24.X, K24.Y), GRi.Yaw);\n",
       "			Put(J, RiTFieldLocalToWorld(GRi.PredPos, GRi.PredYaw, Ri::SlowRM, 600.f, 500.f), GRi.Yaw);   // 🔴 段 2b: 床の上（真ん中から 7.8 m）\n")
sub(N, "・J %s を束 24 へ\"),", "・J %s を床の上へ\"),")
sub(N, "				const XGearCCStakeTable::FStake&K24 = XGearCCStakeTable::Stakes[24];\n				Put(J, RiTFieldLocalToWorld(FVector(GRi.Fd.Pos), GRi.Fd.Yaw, FMath::Max(GRi.Fd.R, 1.f), 1550.f, K24.Y), GRi.Yaw);\n",
       "				Put(J, RiTFieldLocalToWorld(FVector(GRi.Fd.Pos), GRi.Fd.Yaw, FMath::Max(GRi.Fd.R, 1.f), 1550.f, 500.f), GRi.Yaw);\n")
sub(N, "RiTYN(J->Sk.StakeBurstT0[0] == GRi.Fd.StartTime || J->Sk.StakeBurstT0[1] == GRi.Fd.StartTime));", "RiTYN(J->Sk.StakeBurstAt >= GRi.Fd.StartTime));")

# ════ 台本 74 ════
sub(N, "			GRi.RunY = XGearCCStakeTable::Stakes[24].Y;\n", "			GRi.RunY = 500.f;   // 🔴 段 2b: 線 = 真ん中から横 5 m\n")
sub(N, "		if (GRi.Fd.Kind == 8 && XGearCCStake::Touch(RiTStakeField(GRi.Fd), RiTBoxOf(H), Tn, false)) { GRi.Touch74 += Dt74; }\n", "		if (GRi.Fd.Kind == 8 && RiTOnField(GRi.Fd, H, Tn)) { GRi.Touch74 += Dt74; }\n")

# ════ 台本 76（場ありの 3 回だけを回す口 = 形 A を短く）════
sub(N, "static float GXGearCCRiFieldT0 = 8.f;\n",
       "static int32 GXGearCCRiFieldC0 = 0;\n"
       "static FAutoConsoleVariableRef CVarXGearCCRiFieldC0(TEXT(\"xgear.CCRiFieldC0\"), GXGearCCRiFieldC0,\n"
       "	TEXT(\"CC RI1 段 2b の台本 76: 始める回（0 = 場なし 3 回 → 場あり 3 回 = 既定 / 3 = 場ありの 3 回だけ）\"), ECVF_Cheat);\n"
       "static float GXGearCCRiFieldT0 = 8.f;\n")
sub(N, "		const int32 C6 = (Tr >= 0.f) ? FMath::FloorToInt(Tr / 13.f) : -1;\n", "		const int32 C6 = (Tr >= 0.f) ? FMath::FloorToInt(Tr / 13.f) + FMath::Clamp(GXGearCCRiFieldC0, 0, 5) : -1;\n")
sub(N, "		const float Tl6 = Tr - 13.f * float(C6);\n", "		const float Tl6 = Tr - 13.f * float(C6 - FMath::Clamp(GXGearCCRiFieldC0, 0, 5));\n")
sub(N, "		int32 Cyc76 = -1; bool bCast76 = false;\n", "		int32 Cyc76 = -1; bool bCast76 = false;\n		int32 WhereBad = -1;   // 72（段 2b）: 「床の上に居るか」の表の外れた行\n")
sub(N, "	//              H は場の手前 22 m から走って杭の中の遅さを感じる。", "	//              H は場の手前 22 m から走って場の上の遅さを感じる。")

TH = "XGearCCTestRi.h"
sub(TH, "//   72 スローフィールド（ディフェンダーの F）: 杭に触れた敵に 150 が 1 回・毎秒 40・最高速 × 0.60・離れて 2 秒で戻る・味方は遅い（HP 不変）・本人は遅くならない\n//      ・杭の無い所（束の間）では効かない・自陣の拠点の中から出せない・「刻みの触れた」と「同じフレームの触れた」の食い違いの数（§14.14 問い 3 ⑥）\n",
         "//   72 スローフィールド（ディフェンダーの F・🔴 段 2b = docs/100 §12.3）: 場の床の上の敵に突き出しの 150 が 1 回・毎秒 40・最高速 × 0.60・出て 2 秒で戻る・味方は遅い（HP 不変）・本人は遅くならない\n//      ・縁のすぐ外では効かない・後から入った敵は 150 なし・自陣の拠点の中から出せない・「床の上に居るか」の表（縁・時刻・宙・上の階）・「刻みの床の上」と「同じフレームの床の上」の食い違いの数（§14.14 問い 3 ⑥）\n")
for n, t in files.items():
    io.open(R + n, "w", encoding="utf-8", newline="").write(t)
    print("OK", n)
left = [l for l in files[N].splitlines() if "StakeTable" in l or "K24" in l or "K18" in l or "RiTBoxOf" in l or "Touch(" in l or "NGap" in l or "Gap1" in l or "Gap2" in l]
print("残り（GRi の欄だけのはず）:", len(left))
for l in left:
    print("  ", l.strip()[:160])
