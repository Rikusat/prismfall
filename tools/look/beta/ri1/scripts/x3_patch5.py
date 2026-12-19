# -*- coding: utf-8 -*-
"""RI1 段 1: 実時間の撮り c1 を見ての直し
  ① クラゲの糸 = 過ぎた道を「時間」でなく「道のり」でたどる（速い弾で糸が 8 m の線になった）
  ② 弾を大きく（傘の半径 0.62 → 0.85 m・20 m 先で小さすぎた）
  ③ 範囲の縁の線（自チームの色）を太く + 外へ薄い光（14 m 先で 1〜2 画素しか無かった）
  ④ 副と地の層の粒を出した数をログに（出ているかを数で確かめる）
  ⑤ リボンの試しは出し続ける口から外す（1 本の撮りで描かれなかった = 糸は帯で描く。口 xgear.CCRiDemo 3 は残す）"""
import io

R = r"C:\Users\佐藤　陸\prismfall\prismfall"
X = R + r"\tools\ue\cpp_src\XGear" + "\\"


def patch(p, pairs):
    raw = io.open(p, encoding="utf-8", newline="").read()
    nl = "\r\n" if "\r\n" in raw else "\n"
    s = raw.replace("\r\n", "\n")
    for a, b in pairs:
        assert s.count(a) == 1, (p[-40:], a[:70], s.count(a))
        s = s.replace(a, b)
    io.open(p, "w", encoding="utf-8", newline="").write(s.replace("\n", nl))
    print("✅", p[len(R) + 1:], len(pairs))


patch(R + r"\tools\vfx\x2_shaders.py", [
    ('''    " float rl = (1.0 - smoothstep(0.035, 0.11, abs(dd0 - rf))) * Rim.a * F.eo((P0 - 1.15) / 0.25, 0.0) * (1.0 - saturate(P1 / 0.15) * step(0.0, P1));"
    " col = lerp(col, Rim.rgb * RK, rl); al = max(al, rl * 0.95);"''',
     '''    " float rk = Rim.a * F.eo((P0 - 1.15) / 0.25, 0.0) * (1.0 - saturate(P1 / 0.15) * step(0.0, P1));"
    " float rl = (1.0 - smoothstep(0.10, 0.20, abs(dd0 - rf))) * rk;"                                  # 硬い線（幅 約 0.3 m）
    " float rg = (1.0 - smoothstep(0.0, 0.75, abs(dd0 - rf))) * rk * 0.38 * step(dd0, rf + 0.75);"     # 線のまわりの薄い光
    " col = lerp(col, Rim.rgb * RK, saturate(rl + rg)); al = max(al, max(rl * 0.96, rg));"'''),
])

patch(X + "XGearCCCombatView.h", [
    ('''	int32 X3ReadyState = 0, NX3[4] = { 0, 0, 0, 0 };   // 計器: 出した回数（場・弾）・描いたフレーム（場・弾）''',
     '''	int32 X3ReadyState = 0, NX3[4] = { 0, 0, 0, 0 };   // 計器: 出した回数（場・弾）・描いたフレーム（場・弾）
	int32 NX3Fx[6] = { 0, 0, 0, 0, 0, 0 };            // 計器: 副と地の粒を出した数（もや・かけら・昇る粒・砕け・クラゲの欠片・クラゲの当たり）'''),
])

patch(X + "XGearCCCombatView8.cpp", [
    # ④ 粒の数
    ('''			for (int32 k = 0; k < 3; ++k) { XGearCCFx2::GapFx(W, TEXT("X3Frost"), At(G), UpRot, true); }''',
     '''			for (int32 k = 0; k < 3; ++k) { XGearCCFx2::GapFx(W, TEXT("X3Frost"), At(G), UpRot, true); ++NX3Fx[0]; }'''),
    ('''			for (int32 k = 0; k < 2; ++k) { XGearCCFx2::GapFx(W, TEXT("X3Chip"), At(Fr), UpRot, true); }''',
     '''			for (int32 k = 0; k < 2; ++k) { XGearCCFx2::GapFx(W, TEXT("X3Chip"), At(Fr), UpRot, true); ++NX3Fx[1]; }'''),
    ('''UpRot, true); }
		}
		if (EndAge >= 0.f && EndAge <= 0.45f && EndAge >= F.NextShat)''',
     '''UpRot, true); ++NX3Fx[2]; }
		}
		if (EndAge >= 0.f && EndAge <= 0.45f && EndAge >= F.NextShat)'''),
    ('''			for (int32 k = 0; k < 5; ++k) { XGearCCFx2::GapFx(W, TEXT("X3Shatter"), At(Fr * (0.80f + 0.20f * FMath::Frac(0.37f * float(F.EmitN)))), UpRot, true); }''',
     '''			for (int32 k = 0; k < 5; ++k) { XGearCCFx2::GapFx(W, TEXT("X3Shatter"), At(Fr * (0.80f + 0.20f * FMath::Frac(0.37f * float(F.EmitN)))), UpRot, true); ++NX3Fx[3]; }'''),
    ('''			XGearCCFx2::GapFx(GetWorld(), TEXT("X3JellyShard"), Pos - Dir * (Sz * 30.f), FRotationMatrix::MakeFromX(-Dir).Rotator(), true);''',
     '''			XGearCCFx2::GapFx(GetWorld(), TEXT("X3JellyShard"), Pos - Dir * (Sz * 30.f), FRotationMatrix::MakeFromX(-Dir).Rotator(), true); ++NX3Fx[4];'''),
    ('''		if (bLive && !H.bHitFx) { H.bHitFx = true; XGearCCFx2::GapFx(GetWorld(), TEXT("X3JellyHit"), P3, FRotator(-90.f, 0.f, 0.f), true); }''',
     '''		if (bLive && !H.bHitFx) { H.bHitFx = true; XGearCCFx2::GapFx(GetWorld(), TEXT("X3JellyHit"), P3, FRotator(-90.f, 0.f, 0.f), true); ++NX3Fx[5]; }'''),
    ('''今 = 場 %d・弾 %d・止めた姿 %d（秒 %.2f）｜ 前の道の区画の粒 = 出した %d・出さなかった %d"),
		       XGearCCFx2::RiLook(W) ? 1 : 0, NX3[0], NX3[1], NX3[2], NX3[3], X3Fields.Num(), X3Heals.Num(), X3PinKind, GRiDemoT, NRiFieldOld, NRiFieldSkip);''',
     '''今 = 場 %d・弾 %d・止めた姿 %d（秒 %.2f）｜ 前の道の区画の粒 = 出した %d・出さなかった %d ｜ 副と地の粒 = もや %d・かけら %d・昇る粒 %d・砕け %d・クラゲの欠片 %d・クラゲの当たり %d"),
		       XGearCCFx2::RiLook(W) ? 1 : 0, NX3[0], NX3[1], NX3[2], NX3[3], X3Fields.Num(), X3Heals.Num(), X3PinKind, GRiDemoT, NRiFieldOld, NRiFieldSkip, NX3Fx[0], NX3Fx[1], NX3Fx[2], NX3Fx[3], NX3Fx[4], NX3Fx[5]);'''),
    # ② 弾を大きく
    ('''	const float Sz = 0.62f * (1.f - 0.25f * U) * XEo(Tt / 0.15f);   // 傘の半径 m（近づくほど少し小さく）''',
     '''	const float Sz = 0.85f * (1.f - 0.22f * U) * XEo(Tt / 0.15f);   // 傘の半径 m（近づくほど少し小さく・撮り b2 = 0.62 は 20 m 先で小さすぎた）'''),
    # ① 糸 = 道のりでたどる
    ('''		auto Past = [&](float Lag) -> FVector
		{
			const float Want = Tw - Lag;
			for (int32 i = H.Trail.Num() - 1; i >= 0; --i) { if (H.Trail[i].W <= Want) { return FVector(H.Trail[i].X, H.Trail[i].Y, H.Trail[i].Z); } }
			return H.Trail.Num() > 0 ? FVector(H.Trail[0].X, H.Trail[0].Y, H.Trail[0].Z) : Pos;
		};''',
     '''		// 過ぎた道を「道のり cm」でたどる（時間でたどると、速い弾で糸が何 m にも伸びた = 撮り c1）
		auto Past = [&](float BackCm) -> FVector
		{
			FVector Prev = Pos; float Acc = 0.f;
			for (int32 i = H.Trail.Num() - 1; i >= 0; --i)
			{
				const FVector Pi(H.Trail[i].X, H.Trail[i].Y, H.Trail[i].Z);
				const float Seg = float(FVector::Dist(Prev, Pi));
				if (Acc + Seg >= BackCm) { return (Seg > 0.01f) ? Prev + (Pi - Prev) * ((BackCm - Acc) / Seg) : Pi; }
				Acc += Seg; Prev = Pi;
			}
			return Prev - Dir * (BackCm - Acc);   // 控えが足りない間（出た直後）= 進む向きの後ろへ
		};'''),
    ('''				const float Lag = 0.12f * float(s + 1);
				const float Sw = FMath::Sin(Tw * 7.f + float(k) * 1.7f + float(s) * 0.9f) * (5.f + 5.f * float(s));
				const FVector B = Past(Lag) + Off * (1.f - 0.22f * float(s + 1)) - Up * (14.f * float(s + 1)) + FVector(Sw, -Sw * 0.6f, 0.f);''',
     '''				const float Back = Sz * (55.f + 60.f * float(s + 1));   // 傘の大きさに比べた道のり（糸の長さ = 傘の約 2 倍）
				const float Sw = FMath::Sin(Tw * 7.f + float(k) * 1.7f + float(s) * 0.9f) * (5.f + 5.f * float(s));
				const FVector B = Past(Back) + Off * (1.f - 0.22f * float(s + 1)) - Up * (14.f * float(s + 1)) + FVector(Sw, -Sw * 0.6f, 0.f);'''),
    ('''				DrawX2Beam(XK(Obj, 20 + k * 3 + s), A, B, FLinearColor(Lime.R, Lime.G, Lime.B, 0.85f - 0.22f * float(s)), 7.f - 1.6f * float(s), 0.f, 1.f, 0.f, 0.6f);''',
     '''				DrawX2Beam(XK(Obj, 20 + k * 3 + s), A, B, FLinearColor(Lime.R, Lime.G, Lime.B, 0.85f - 0.22f * float(s)), 9.f - 2.2f * float(s), 0.f, 1.f, 0.f, 0.6f);'''),
    # 止めた姿の控え = 位置だけ使う（時刻は使わなくなった）
    # ⑤ リボンの試しを出し続ける口から外す
    ('''		if ((GRiDemoLoop & 4) != 0 && Tw >= X3LoopNext[2]) { X3LoopNext[2] = Tw + 6.f; MakeRibbon(); }
''', ''''''),
    ('''ビットの和。1 = スローフィールドを 9.5 秒ごとに / 2 = 回復の弾を 3.5 秒ごとに / 4 = リボンの試しを 6 秒ごとに 出し続ける。0 = 既定"), ECVF_Cheat);''',
     '''ビットの和。1 = スローフィールドを 9.5 秒ごとに / 2 = 回復の弾を 3.5 秒ごとに 出し続ける。0 = 既定"), ECVF_Cheat);'''),
])
print("ok")
