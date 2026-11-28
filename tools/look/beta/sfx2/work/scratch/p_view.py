# -*- coding: utf-8 -*-
# 音の第 2 段: XGearCCCombatView（自機の弾の印・溜めの唸り・面に当たった）・XGearCCHUD（試しの表・受け口の行）・p_sfx_read（口 2）
import io


def patch(p, pairs):
    t = io.open(p, encoding="utf-8").read()
    for a, b in pairs:
        assert t.count(a) == 1, (p, a[:90], t.count(a))
        t = t.replace(a, b)
    io.open(p, "w", encoding="utf-8", newline="\n").write(t)
    print("ok", p)


patch("tools/ue/cpp_src/XGear/XGearCCCombatView.h", [
    ('''	struct FTracer { FVector Pos = FVector::ZeroVector, Dir = FVector::ForwardVector, Dir0 = FVector::ForwardVector; float Travel = 0.f; int32 Weapon = 0, Team = 0; bool bLocalOwn = false; TWeakObjectPtr<AXGearCCPawn> Shooter;
''', '''	struct FTracer { FVector Pos = FVector::ZeroVector, Dir = FVector::ForwardVector, Dir0 = FVector::ForwardVector; float Travel = 0.f; int32 Weapon = 0, Team = 0; bool bLocalOwn = false; TWeakObjectPtr<AXGearCCPawn> Shooter;
	                 bool bSndOwn = false;   // 音の第 2 段: 自機の弾の筋か（主射撃の音と同じ条件 = 分身でない・手元・人が操る。bLocalOwn は親の手元の bot も真 = 音には使わない）
'''),
])

patch("tools/ue/cpp_src/XGear/XGearCCCombatView.cpp", [
    ('''	if (Shooter && !Shooter->bIsDecoy && Shooter->IsLocallyControlled() && Shooter->IsPlayerControlled())
	{
		XGearCCSound::Play(XGearCCSound::EId(int32(XGearCCSound::EId::ShotAssault) + FMath::Clamp(int32(Shooter->RoleIdx), 0, 4)));
	}
''', '''	const bool bSndOwn = Shooter && !Shooter->bIsDecoy && Shooter->IsLocallyControlled() && Shooter->IsPlayerControlled();   // 自機の弾（主射撃の音・音の第 2 段の出来事が同じ条件を読む）
	if (bSndOwn)
	{
		XGearCCSound::Play(XGearCCSound::EId(int32(XGearCCSound::EId::ShotAssault) + FMath::Clamp(int32(Shooter->RoleIdx), 0, 4)));
		// 🔴 音の第 2 段（口 2 の時だけ・見えだけ）: 撃ち始めの溜めの唸り = 前の自機の弾から間があいていたら同じ刻みに鳴らす（弾は待たせない）・撃ち終わりの尾は音の Tick が数える
		XGearCCSound::NoteOwnShot(GetWorld(), Shooter, FMath::Clamp(int32(Shooter->RoleIdx), 0, 4), Weapon);
	}
'''),
    ('''		T.bLocalOwn = bLocal;
		T.Shooter = Shooter;
''', '''		T.bLocalOwn = bLocal;
		T.bSndOwn = bSndOwn;
		T.Shooter = Shooter;
'''),
    ('''			if (XGearCCVfx::On(W)) { XGearCCVfx::Hit(W, B2, -T.Dir, T.Team, XGearCCCfg::LocalTeam(W), T.Weapon, false, 0.f); } else
			Flashes.Add(Fc);
				if (T.Fx.IsValid()) { XGearCCVfx::TracerEnd(W, T.Fx.Get()); }
''', '''			if (XGearCCVfx::On(W)) { XGearCCVfx::Hit(W, B2, -T.Dir, T.Team, XGearCCCfg::LocalTeam(W), T.Weapon, false, 0.f); } else
			Flashes.Add(Fc);
				if (T.bSndOwn) { XGearCCSound::NoteOwnSurfaceHit(W, B2); }   // 音の第 2 段: 自機の弾が敵の天蓋の面で止まった = 面に当たった（見えだけ）
				if (T.Fx.IsValid()) { XGearCCVfx::TracerEnd(W, T.Fx.Get()); }
'''),
    ('''			if (T.bLocalOwn && P && !P->bDead) { ++LocalHits; }   // 手元では当たって見えた（ダメージは付けない）
''', '''			if (T.bLocalOwn && P && !P->bDead) { ++LocalHits; }   // 手元では当たって見えた（ダメージは付けない）
			if (T.bSndOwn && !P) { XGearCCSound::NoteOwnSurfaceHit(W, Hit.ImpactPoint); }   // 音の第 2 段: 自機の弾が機体でない面で止まった（機体に当たった音はサーバーの当たりで別に鳴る = ここでは鳴らさない）
'''),
])

patch("tools/ue/cpp_src/XGear/XGearCCHUD.cpp", [
    ('''		UE_LOG(LogTemp, Warning, TEXT("[CC-SOUND] 受け口を作った（HUD・2D・前の合成の声 12・名前の表 %d・口 xgear.CCSfxSet %d）"), int32(EId::Count), XGearCCSound::IsNew() ? 1 : 0);
''', '''		UE_LOG(LogTemp, Warning, TEXT("[CC-SOUND] 受け口を作った（HUD・2D・前の合成の声 12・名前の表 %d・口 xgear.CCSfxSet %d）"), int32(EId::Count), XGearCCSound::IsStage2() ? 2 : (XGearCCSound::IsNew() ? 1 : 0));
'''),
    ('''		while (SndTestIdx < int32(EId::Count) && (XGearCCSound::IsLoop(EId(SndTestIdx)) || (!bNew && SndTestIdx >= XGearCCSound::OldCount))) { ++SndTestIdx; }   // ループ = 一発の口では鳴らない / 前の音 = 前の 33 個だけ
''', '''		while (SndTestIdx < int32(EId::Count) && (XGearCCSound::IsLoop(EId(SndTestIdx)) || (!bNew && SndTestIdx >= XGearCCSound::OldCount)
		                                         || (!XGearCCSound::IsStage2() && SndTestIdx >= XGearCCSound::Stage1Count))) { ++SndTestIdx; }   // ループ = 一発の口では鳴らない / 前の音 = 前の 33 個だけ / 第 2 段だけの音 = 口 2 の時だけ
'''),
])

patch("tools/look/beta/board/p_sfx_read.py", [
    ('''    if m: tog.append((t, int(m.group(2)), float(m.group(1))))
''', '''    if m: tog.append((t, 1 if int(m.group(2)) != 0 else 0, float(m.group(1))))   # 音の第 2 段: 口 2（第 2 段）も「新」の相に数える
'''),
])
