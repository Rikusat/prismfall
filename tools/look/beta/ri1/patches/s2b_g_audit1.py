# -*- coding: utf-8 -*-
"""RI1 段 2b G: 網の監査 1 巡目（tools/look/cc_final/net_audit_ri1_s2b_1.md）の返りの直し（C++）。
 ① 台本 74・76: 場の持ち主 E を、出撃点（自陣の拠点の内 = CanHarm が偽 = 場のダメージ 0）でなく、場の床の上（線の横 10 m）へ退ける
 ② 台本 74 の口 xgear.CCRi74Late = E の F を N 秒遅らせる（人が走り込んだ所で突き出しの 150 を当てる回 = 74p）
 ③ 台本 77 = 飛んでいる機体（オペレーターの奥の手）を場の上に留める → 降りて床に着く（「飛んでいる機体は効かない」の証拠・着いた後は効く = 同じ機体の陽性の対照）
 ④ サーバーの復帰の行に向き（盤面の向き・世界の向き）= C-441 の計器の比べる元
 ⑤ bSnapAimOwed を口の値に関係なく書く（倒れている間に口を替えると印が残った）
 ⑥ bXGearCCRigKillOnceDone を試合の始めに戻す
 ⑦ 古い字 3 か所
使い方: py -3 -X utf8 tools/look/beta/ri1/patches/s2b_g_audit1.py   （1 回だけ・もう当たっていれば止まる）
"""
import io
import os

ROOT = "tools/ue/cpp_src/XGear/"


def edit(p, subs):
    t = io.open(ROOT + p, encoding="utf-8", newline="").read()
    nl = "\r\n" if "\r\n" in t else "\n"   # Rules.cpp は CRLF
    subs = [(a.replace("\n", nl), b.replace("\n", nl)) for a, b in subs]
    for a, b in subs:
        assert t.count(a) == 1, (p, t.count(a), a[:140])
        t = t.replace(a, b)
    io.open(ROOT + p, "w", encoding="utf-8", newline="").write(t)
    print("ok", p, len(subs))


assert os.path.isdir(ROOT)
assert "xgear.CCRi74Late" not in io.open(ROOT + "XGearCCTestRi.cpp", encoding="utf-8").read(), "もう当たっている"

T77 = '''	// ════ 台本 77 飛んでいる機体（オペレーターの奥の手）を場の上に留める（RI1 段 2b・網の監査 1 巡目の後 = 「飛んでいる機体には効かない」の証拠）════
	//   M[0] D ディフェンダー = 場の真ん中から F / M[1] O 相手チームのオペレーター（役 3）= 場の上（局所 0, -6 m）で飛び始めて宙に留まる → 場 + 5.0 秒に右クリック = 降りて、場の床に着く
	//   M[2] G 同じチームの地上の機体 = 突き出す前から床の上（陽性の対照）。O も着いた後は毎秒 40 と遅さが始まるはず = 同じ機体・同じ計器の陽性の対照
	//   Tl（置いてからの秒）0.8 O の右クリック / 2.4 D の F / 場 + 5.0 O の右クリック / 場の終わり + 2.5 まとめ
	if (Mode == 77)
	{
		if (GRi.Step == 0)
		{
			if (T < 3.f) { return true; }
			AXGearCCPawn *D = nullptr, *O = nullptr, *G = nullptr;
			for (int32 Tm = 0; Tm < 2 && !G; ++Tm)
			{
				D = Pick(1, Tm, {});
				O = D ? Pick(3, 1 - Tm, {}) : nullptr;
				G = O ? Pick(-1, 1 - Tm, { O }) : nullptr;
			}
			if (!D || !O || !G) { Fail(TEXT("ディフェンダー・相手のオペレーター・相手の地上の機体がそろわない")); return true; }
			int64 Tr = 0;
			if (!RiTFindSite(W, 13.f, 22.f, 30.f, GRi.C, GRi.Yaw, Tr)) { Fail(TEXT("場（半径 13 m）の置く所が見つからない")); return true; }
			AddMon(D, TEXT("D 本人・真ん中")); AddMon(O, TEXT("O 敵・場の上の空")); AddMon(G, TEXT("G 敵・床の上"));
			GRi.PredPos = FVector(FMath::RoundToFloat(GRi.C.X), FMath::RoundToFloat(GRi.C.Y), GRi.C.Z);
			GRi.PredYaw = float(FMath::RoundToInt(FRotator::ClampAxis(GRi.Yaw)));
			Put(D, GRi.C, GRi.Yaw);
			D->Sk.Ult = 100.f;
			Put(O, RiTFieldLocalToWorld(GRi.PredPos, GRi.PredYaw, Ri::SlowRM, 0.f, -600.f), GRi.Yaw);
			Put(G, RiTFieldLocalToWorld(GRi.PredPos, GRi.PredYaw, Ri::SlowRM, 600.f, 500.f), GRi.Yaw);
			GRi.T0 = T;
			GRi.Rej0 = O->Move->FlyStarts; GRi.BaseRej = O->Move->FlyLands;
			GRi.Step = 1;
			UE_LOG(LogTemp, Warning, TEXT("[CC-RITEST] t=%.2f 台本 77（口 %d）: 場所 %s・向き %.0f°｜ D %s → 真ん中・O %s → 局所 (0, -6 m)・飛行の EN %.0f・G %s → 局所 (6, 5 m)"), T, RRi, *MapS(GRi.C), GRi.Yaw, *Nm(D), *Nm(O), O->Move->FlyEN, *Nm(G));
			return true;
		}
		HoldOthers();
		AXGearCCPawn* D = MonP(0); AXGearCCPawn* O = MonP(1); AXGearCCPawn* G = MonP(2);
		if (!D || !D->Move || !O || !O->Move || !G || !G->Move || D->bDead || O->bDead || G->bDead) { Fail(TEXT("台本の機体が居なくなった")); return true; }
		if (GRi.Step >= 9) { return true; }
		const float Tl = T - GRi.T0;
		const float Age = GRi.bHaveField ? Tn - GRi.Ts : -1.f;
		for (AXGearCCPawn* P : { D, O, G }) { Quiet(P); P->SetDrive(0.f, 0.f, true); }
		O->Move->bSkillAlt = (Tl >= 0.8f && Tl < 0.9f) || (Age >= 5.0f && Age < 5.1f);
		D->Move->bSkillF = !GRi.bHaveField && Tl >= 2.4f && Tl < 2.55f;
		if (!GRi.bHaveField)
		{
			for (int32 i = 0; i < GS->Fields.Num(); ++i)
			{
				if (!FieldOwners.IsValidIndex(i) || FieldOwners[i].Get() != D) { continue; }
				GRi.Fd = GS->Fields[i]; GRi.bHaveField = true; GRi.Ts = (GRi.Fd.Kind == 8) ? GRi.Fd.StartTime : Tn;
				for (FRiMon& Mn : GRi.M) { if (const AXGearCCPawn* P = Mn.P.Get()) { Mn.Hp0 = P->HP; } }
				GRi.HpAir77 = O->HP;
				GRi.PrevNow = double(Tn);
				UE_LOG(LogTemp, Warning, TEXT("[CC-RITEST] t=%.2f 台本 77: 場が置かれた = 種類 %d・半径 %.1f m・始め %.3f・終わり %.3f ｜ O 飛んでいる %d・床からの高さ %.1f m"),
				       T, int32(GRi.Fd.Kind), GRi.Fd.R, GRi.Fd.StartTime, GRi.Fd.EndTime, O->Move->bFlying ? 1 : 0, (float(O->GetActorLocation().Z) - O->Move->HalfHeightCm - float(GRi.Fd.Pos.Z)) / 100.f);
				break;
			}
			if (!GRi.bHaveField && Tl >= 4.5f) { Fail(TEXT("場が置かれない")); }
			return true;
		}
		const double Dt = (GRi.PrevNow >= 0.0) ? double(Tn) - GRi.PrevNow : 0.0;
		GRi.PrevNow = double(Tn);
		const bool bLive = Tn >= GRi.Fd.StartTime + XGearCCStake::EffectSec && Tn < GRi.Fd.EndTime;   // 場が効いている間
		const bool bAir = O->Move->bFlying || O->Move->bDropping;
		const float Hm77 = (float(O->GetActorLocation().Z) - O->Move->HalfHeightCm - float(GRi.Fd.Pos.Z)) / 100.f;
		const bool bInR = FVector::Dist2D(O->GetActorLocation(), FVector(GRi.Fd.Pos)) <= Ri::SlowRM * 100.f;
		if (bAir)
		{
			GRi.HpAir77 = O->HP;   // 宙に居た最後のフレームの HP
			if (bLive && bInR) { GRi.Air77 += Dt; GRi.HMax77 = FMath::Max(GRi.HMax77, Hm77); GRi.HMin77 = FMath::Min(GRi.HMin77, Hm77); if (O->Move->StakeSlowNow()) { ++GRi.SlowAir77; } }
		}
		else if (GRi.LandT77 < 0.f && Age > 5.f)
		{
			GRi.LandT77 = Tn;
			UE_LOG(LogTemp, Warning, TEXT("[CC-RITEST] t=%.2f 台本 77: O が床に着いた（場 + %.2f 秒・HP %.0f）"), T, Age, O->HP);
		}
		for (int32 i = 1; i < 3; ++i)
		{
			FRiMon& Mn = GRi.M[i];
			AXGearCCPawn* P = Mn.P.Get();
			if (RiTOnField(GRi.Fd, P, Tn)) { Mn.TouchSec += Dt; }
			if (P->Move->StakeSlowNow()) { Mn.SlowSec += Dt; }
			Mn.HpMin = FMath::Min(Mn.HpMin, P->HP);
		}
		if (Age >= GRi.NextLogT)
		{
			GRi.NextLogT = FMath::FloorToFloat(Age * 2.f) / 2.f + 0.5f;
			UE_LOG(LogTemp, Warning, TEXT("[CC-RITEST] t=%.2f 台本 77 場 + %.1f 秒 ｜ O 飛%d 降%d 高さ %.1f m 円の内 %d 遅%d HP %.0f EN %.0f ｜ G 床%d 遅%d HP %.0f"), T, Age, O->Move->bFlying ? 1 : 0, O->Move->bDropping ? 1 : 0, Hm77, bInR ? 1 : 0,
			       O->Move->StakeSlowNow() ? 1 : 0, O->HP, O->Move->FlyEN, RiTOnField(GRi.Fd, G, Tn) ? 1 : 0, G->Move->StakeSlowNow() ? 1 : 0, G->HP);
		}
		if (Tn >= GRi.Fd.EndTime + 2.5f)
		{
			GRi.Step = 9;
			const FRiMon& Mo = GRi.M[1]; const FRiMon& Mg = GRi.M[2];
			const float HpO = FMath::Min(Mo.HpMin, O->HP), HpG = FMath::Min(Mg.HpMin, G->HP);
			UE_LOG(LogTemp, Warning, TEXT("[CC-RITEST] 台本 77 まとめ（口 %d）: O %s ｜ 飛び始めた %d・降りた %d ｜ 効いている間に円の内の宙に居た %.2f 秒（床からの高さ %.1f〜%.1f m）・その間の HP の減り %.0f・遅かったフレーム %d・突き出しを受けた %s ｜ 着いた後: 床の上に居た %.2f 秒（× 40 = %.0f）・HP の減り %.0f・遅かった %.2f 秒"),
			       RRi, *Nm(O), O->Move->FlyStarts - GRi.Rej0, O->Move->FlyLands - GRi.BaseRej, GRi.Air77, GRi.HMin77 < 1.0e8f ? GRi.HMin77 : -1.f, GRi.HMax77, Mo.Hp0 - GRi.HpAir77, GRi.SlowAir77, RiTYN(O->Sk.StakeBurstAt >= GRi.Fd.StartTime),
			       Mo.TouchSec, Mo.TouchSec * Ri::SlowDps, GRi.HpAir77 - HpO, Mo.SlowSec);
			UE_LOG(LogTemp, Warning, TEXT("[CC-RITEST] 台本 77 まとめ（対照）: G %s ｜ 突き出しを受けた %s・床の上に居た %.2f 秒（× 40 = %.0f）・HP の減り %.0f・遅かった %.2f 秒 ｜ 場の種類 %d"),
			       *Nm(G), RiTYN(G->Sk.StakeBurstAt >= GRi.Fd.StartTime), Mg.TouchSec, Mg.TouchSec * Ri::SlowDps, Mg.Hp0 - HpG, Mg.SlowSec, int32(GRi.Fd.Kind));
			LogRi(TEXT("台本 77 の終わり"));
		}
		return true;
	}

'''

edit("XGearCCTestRi.cpp", [
    # ② 口
    ('static float GXGearCCRiFieldT0 = 8.f;\n',
     'static float GXGearCCRi74Late = 0.f;\n'
     'static FAutoConsoleVariableRef CVarXGearCCRi74Late(TEXT("xgear.CCRi74Late"), GXGearCCRi74Late,\n'
     '	TEXT("CC RI1 段 2b の台本 74（サーバーの命令にだけ置く）: 敵のディフェンダー E の F を N 秒遅らせる = 人の機体が走り込んだ所で突き出しの 150 を当てる回（74p = 2.7）。既定 0 = 人は突き出しの後に着く"), ECVF_Cheat);\n'
     'static float GXGearCCRiFieldT0 = 8.f;\n'),
    # ③ 控えの欄
    ('		int32 WhereBad = -1;   // 72（段 2b）: 「床の上に居るか」の表の外れた行\n',
     '		int32 WhereBad = -1;   // 72（段 2b）: 「床の上に居るか」の表の外れた行\n'
     '		// 77（飛んでいる機体）\n'
     '		double Air77 = 0.0; float HpAir77 = 0.f, HMin77 = 1.0e9f, HMax77 = 0.f, LandT77 = -1.f; int32 SlowAir77 = 0;\n'),
    ('	if (Mode < 70 || Mode > 76) { return false; }\n', '	if (Mode < 70 || Mode > 77) { return false; }\n'),
    # ① 74
    ('	//   人の機体 H（形 A のクライアントの自機）を開けた所の線の始めへ置き、敵のディフェンダー E の場（杭）を線の上に置く。E は置いたら出撃点へ戻す。\n',
     '	//   人の機体 H（形 A のクライアントの自機）を開けた所の線の始めへ置き、敵のディフェンダー E の場（杭）を線の上に置く。E は置いたら場の床の上の、線の横（局所 Y -10 m）へ退ける。\n'
     '	//     🔴 網の監査 段 2b 1 巡目: 前は E を出撃点へ戻していた = 自陣の拠点の内 = CanHarm が偽 = 形 A で場のダメージが 1 度も入っていなかった（減速だけ見て通していた）\n'
     '	//   xgear.CCRi74Late N = E の F を N 秒遅らせる（74p = 2.7 = 人が床に乗って 0.6 秒の所で突き出す = 150 を受ける）\n'),
    ('			if (Ow == E) { E->Move->bSkillF = (Tr >= 1.5f && Tr < 1.65f); }\n',
     '			const float Late74 = FMath::Clamp(GXGearCCRi74Late, 0.f, 8.f);\n'
     '			if (Ow == E) { E->Move->bSkillF = (Tr >= 1.5f + Late74 && Tr < 1.65f + Late74); }\n'),
    ('				if (Ow == E) { for (const FHome& Hm : Homes) { if (Hm.P.Get() == E) { E->PlaceAt(Hm.XY, Hm.Yaw); E->SetDrive(0.f, 0.f, true); Quiet(E); break; } } }   // 線の上から退ける（出撃点へ）\n',
     '				if (Ow == E) { Put(E, RiTFieldLocalToWorld(GRi.PredPos, GRi.PredYaw, Ri::SlowRM, 0.f, -1000.f), GRi.Yaw); }   // 線（局所 Y +5 m）の横 15 m へ退ける（🔴 出撃点へ戻さない = 拠点の内からは CanHarm が偽）\n'),
    ('(Ow == E) ? TEXT("E は出撃点へ戻した") :', '(Ow == E) ? (E->InOwnBaseZone() ? TEXT("🔴 E が自陣の拠点の内に居る = ダメージが入らない") : TEXT("E は線の横 15 m へ退けた（拠点の外）")) :'),
    ('			if (GRi.Step == 1 && Tr >= ((Ow == H) ? 8.0f : 4.0f)) {', '			if (GRi.Step == 1 && Tr >= ((Ow == H) ? 8.0f : 4.0f + Late74)) {'),
    # ① 76
    ('敵のディフェンダー E が中心で F（場あり）→ 置かれたら E を出撃点へ / + 2.2 キー', '敵のディフェンダー E が中心で F（場あり）→ 置かれたら E を線の横 10 m へ（🔴 出撃点 = 拠点の内 = ダメージ 0 だった・網の監査 段 2b 1 巡目）/ + 2.2 キー'),
    ('				for (const FHome& Hm : Homes) { if (Hm.P.Get() == E) { E->PlaceAt(Hm.XY, Hm.Yaw); E->SetDrive(0.f, 0.f, true); Quiet(E); break; } }   // 線の上から退ける（出撃点へ）\n',
     '				Put(E, RiTFieldLocalToWorld(GRi.C, GRi.Yaw, Ri::SlowRM, 0.f, -1000.f), GRi.Yaw);   // 線（真ん中）の横 10 m へ退ける\n'),
    # ③ 本体（75 の前）
    ('	// ════ 台本 75 確認部屋（Ric が窓で触る・測らない・終わらない）════\n', T77 + '	// ════ 台本 75 確認部屋（Ric が窓で触る・測らない・終わらない）════\n'),
])

edit("XGearCCRules.cpp", [
    # ④
    ('TEXT("[CC-RULE] t=%.2f 復帰 %s（チーム %s）→ 出撃点 (%.1f, %.1f)"), MatchT(), *P->GetName(), P->Team == 0 ? TEXT("A") : TEXT("B"), H.XY.X, H.XY.Y);',
     'TEXT("[CC-RULE] t=%.2f 復帰 %s（チーム %s）→ 出撃点 (%.1f, %.1f)・向き 盤面 %.1f°（世界 %.1f°）"), MatchT(), *P->GetName(), P->Team == 0 ? TEXT("A") : TEXT("B"), H.XY.X, H.XY.Y, H.Yaw, FRotator::NormalizeAxis(-H.Yaw));'),
    # ⑥
    ('static float GXGearCCRigKillHumanOnce = 0.f; static bool bXGearCCRigKillOnceDone = false;\n',
     'static float GXGearCCRigKillHumanOnce = 0.f; static TWeakObjectPtr<UWorld> GXGearCCRigKillOnceW;   // 🔴 網の監査 段 2b 1 巡目 気づき 10: 済んだ世界（前 = 世界をまたいで戻らない印 1 つ = 2 試合目に倒れない）\n'),
    ('	if (GXGearCCRigKillHumanOnce > 0.f && !bXGearCCRigKillOnceDone && MatchT() >= GXGearCCRigKillHumanOnce)\n',
     '	if (GXGearCCRigKillHumanOnce > 0.f && GXGearCCRigKillOnceW.Get() != GetWorld() && MatchT() >= GXGearCCRigKillHumanOnce)\n'),
    ('{ bXGearCCRigKillOnceDone = true; UE_LOG(', '{ GXGearCCRigKillOnceW = GetWorld(); UE_LOG('),
])

edit("XGearCCPawn.cpp", [
    # ⑤
    ('	if (GXGearCCSnapAim == 1) { P->bSnapAimOwed = bDeadSeen; }                                  // 🔴 C-441 ②: 倒れている = 戻さなかった → 復帰の知らせで戻す（生きている = 済み）\n',
     '	P->bSnapAimOwed = bDeadSeen && GXGearCCSnapAim == 1;   // 🔴 C-441 ②: 倒れている = 戻さなかった → 復帰の知らせで戻す（生きている = 済み）。🔴 監査 段 2b 1 巡目 気づき 8: 口の値に関係なく書く（倒れている間に口を替えると印が残った）\n'),
])

edit("XGearCCPawn.h", [
    ('128 杭に触れて遅い /', '128 スローフィールドの上か、出て 2 秒の内で遅い /'),
])
edit("XGearCCSkillsRi.cpp", [
    ('= 配った値（FVector_NetQuantize）と同じ数 = 両側の Touch が同じ', '= 配った値（FVector_NetQuantize）と同じ数 = 両側の XGearCCStake::Where が同じ'),
])
edit("XGearCCRules.h", [
    ('（天蓋の HP・ほかは 0）', '（天蓋 = HP / 🔴 RI1 種類 8 = 突き出しの 150 を出したか〔0 / 1〕/ ほかは 0）'),
])
print("済み")
