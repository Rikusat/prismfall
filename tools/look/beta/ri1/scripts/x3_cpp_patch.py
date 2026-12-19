# -*- coding: utf-8 -*-
"""RI1 段 1: C++ の差し込み（口 xgear.CCFxRi・見えの器の宣言と呼び出し・二重に出ている前の粒の門・配る版で閉じた口の一覧・材の色を線形へ）"""
import io

R = r"C:\Users\佐藤　陸\prismfall\prismfall"
X = R + r"\tools\ue\cpp_src\XGear" + "\\"


def patch(p, pairs):
    raw = io.open(p, encoding="utf-8", newline="").read()
    nl = "\r\n" if "\r\n" in raw else "\n"
    s = raw.replace("\r\n", "\n")
    for a, b in pairs:
        assert s.count(a) == 1, (p[-40:], a[:60], s.count(a))
        s = s.replace(a, b)
    io.open(p, "w", encoding="utf-8", newline="").write(s.replace("\n", nl))
    print("✅", p[len(R) + 1:], len(pairs))


# ---- 口 xgear.CCFxRi（0 = 今の見え / 1 = 新しい見え）----
patch(X + "XGearCCFx2.cpp", [
    ('''	int32 GFxGap = 1;   // 技の VFX の抜けを埋める回（Ric 2026-12-06）
''',
     '''	// 🔴 RI1 段 1（Ric 2026-12-20・docs/96 §6.8・設計 tools/look/beta/ri1/DESIGN_ri1.md §8.3・§10.1）: VFX の刷新の見えの組（X3）。0 = 今の見え（既定 = 既定を入れるのは最後の段）/ 1 = 新しい見え。
	//    段 1 で 1 の時に変わる物 = 二重に出ている前の道の粒（回復の場・アンカー・ドームが出た瞬間の NS_CC_Field_*）を出さない。段 2 からの技の見えもこの口。
	//    配る版（旗 XGEAR_WITH_PROBE = 0）では口ごと外す = 0 に固定（最後の段で 1 に固定へ替える）。
#if XGEAR_WITH_PROBE
	int32 GFxRi = 0;
	FAutoConsoleVariableRef CVarFxRi(TEXT("xgear.CCFxRi"), GFxRi, TEXT("CC RI1（docs/96 §6.8）: VFX の刷新の見えの組。0 = 今の見え（既定）/ 1 = 新しい見え（段 1 = 二重に出ている前の道の区画の粒を出さない）。xgear.CCFxGap が 1 の間だけ"));
#else
	const int32 GFxRi = 0;   // [配る版で閉じた口] xgear.CCFxRi
#endif
	int32 GFxGap = 1;   // 技の VFX の抜けを埋める回（Ric 2026-12-06）
'''),
    ('''bool TuneLook(const UWorld* W) { return GFxTuneLook != 0 && Gap(W); }
''',
     '''bool TuneLook(const UWorld* W) { return GFxTuneLook != 0 && Gap(W); }
bool RiLook(const UWorld* W) { return GFxRi != 0 && Gap(W); }   // 🔴 RI1: xgear.CCFxRi（VFX の刷新の見えの組）
'''),
])
patch(X + "XGearCCFx2.h", [
    ('''	bool TuneLook(const UWorld* W);''',
     '''	bool RiLook(const UWorld* W);     // 🔴 RI1（docs/96 §6.8）: xgear.CCFxRi（VFX の刷新の見えの組・0 = 今の見え = 既定）
	bool TuneLook(const UWorld* W);'''),
])

# ---- 見えの器: 宣言 ----
patch(X + "XGearCCCombatView.h", [
    ('''	int32 NTn3Hit = 0;   // 🔴 tune3: ドームの面で止まった見せ弾の数（当たりの光の証人）
''',
     '''	int32 NTn3Hit = 0;   // 🔴 tune3: ドームの面で止まった見せ弾の数（当たりの光の証人）
	// 🔴 RI1 段 1（X3・XGearCCCombatView8.cpp）: スローフィールドと回復の弾の見え。この段は確認部屋と撮りの口（xgear.CCRiDemo*）からだけ出す = 規則と網に触らない
	struct FX3Field { float T0 = 0.f; FVector Pos = FVector::ZeroVector; float Rm = 14.f; int32 Team = 0; float Seed = 0.f, YawDeg = 0.f, Life = 8.f; };
	struct FX3Heal { float T0 = 0.f, LockSec = 0.f, Dur = 1.8f; FVector From = FVector::ZeroVector, ToPos = FVector::ZeroVector; TWeakObjectPtr<class AXGearCCPawn> To; TArray<FVector4f> Trail; };
	TArray<FX3Field> X3Fields;
	TArray<FX3Heal> X3Heals;
	FX3Field X3PinF; FX3Heal X3PinH; int32 X3PinKind = 0;
	int32 X3ReadyState = 0, NX3[4] = { 0, 0, 0, 0 };   // 計器: 出した回数（場・弾）・描いたフレーム（場・弾）
	float X3LoopNext[2] = { 0.f, 0.f }, X3LogT = -99.f;
	bool X3Ready();   // X3 の資産が読めたか（使う時に初めて読む = 口を使わない試合では読まない）
	void TickX3(float Dt);
	bool DrawX3Field(uint32 Obj, const FX3Field& F, float Age, int32 LocalTeam);
	bool DrawX3Heal(uint32 Obj, FX3Heal& H, float Tt, float Tw);
'''),
])

# ---- 見えの器: 呼び出しと、二重に出ている前の粒の門 ----
patch(X + "XGearCCCombatView.cpp", [
    ('''	TickGap(DeltaSeconds);       // 技の VFX の抜けを埋める回（Ric 2026-12-06・XGearCCCombatView6.cpp）
''',
     '''	TickGap(DeltaSeconds);       // 技の VFX の抜けを埋める回（Ric 2026-12-06・XGearCCCombatView6.cpp）
	TickX3(DeltaSeconds);        // 🔴 RI1 段 1: X3 の見え（スローフィールド・回復の弾 = 口からだけ・XGearCCCombatView8.cpp）
'''),
    ('''				XGearCCVfx::Field(Wv, FVector(Fd.Pos), int32(Fd.Kind), Fd.R, int32(Fd.Team), Ltv);
''',
     '''				// 🔴 RI1 段 1（docs/96 §6.8・設計 §3.2 の #19）: この前の道の粒（NS_CC_Field_*）は、新しい道の効果（XGearCCCombatView3.cpp の Sk_Heal・Sk_Anchor・Sk_Canopy）と
				//    同じ瞬間に二重に出ていた = xgear.CCFxRi 1 では出さない（0 = 今の見え = 出す）
				if (XGearCCFx2::RiLook(Wv)) { ++NRiFieldSkip; continue; }
				XGearCCVfx::Field(Wv, FVector(Fd.Pos), int32(Fd.Kind), Fd.R, int32(Fd.Team), Ltv);
				++NRiFieldOld;
'''),
])
patch(X + "XGearCCCombatView.h", [
    ('''	bool X3Ready();   // X3 の資産が読めたか''',
     '''	int32 NRiFieldSkip = 0, NRiFieldOld = 0;   // 計器: 前の道の区画の粒を、出さなかった数（xgear.CCFxRi 1）・出した数（0）
	bool X3Ready();   // X3 の資産が読めたか'''),
])
patch(X + "XGearCCCombatView8.cpp", [
    ('''FTransform((FQuat(Face) * FQuat(FVector::UpVector, Tw * 1.4f)).Rotator(), To,''', '''FTransform((Face.Quaternion() * FQuat(FVector::UpVector, Tw * 1.4f)).Rotator(), To,'''),
    ('''		UE_LOG(LogTemp, Warning, TEXT("[CC-X3] 見えの計器（xgear.CCFxRi %d）: 出した = スローフィールド %d・回復の弾 %d ｜ 描いたフレーム = 場 %d・弾 %d ｜ 今 = 場 %d・弾 %d・止めた姿 %d（秒 %.2f）"),
		       XGearCCFx2::RiLook(W) ? 1 : 0, NX3[0], NX3[1], NX3[2], NX3[3], X3Fields.Num(), X3Heals.Num(), X3PinKind, GRiDemoT);''',
     '''		UE_LOG(LogTemp, Warning, TEXT("[CC-X3] 見えの計器（xgear.CCFxRi %d）: 出した = スローフィールド %d・回復の弾 %d ｜ 描いたフレーム = 場 %d・弾 %d ｜ 今 = 場 %d・弾 %d・止めた姿 %d（秒 %.2f）｜ 前の道の区画の粒 = 出した %d・出さなかった %d"),
		       XGearCCFx2::RiLook(W) ? 1 : 0, NX3[0], NX3[1], NX3[2], NX3[3], X3Fields.Num(), X3Heals.Num(), X3PinKind, GRiDemoT, NRiFieldOld, NRiFieldSkip);'''),
])

# ---- 材の色を線形の値へ（式の中の色はそのまま光の強さになる = sRGB の数を入れると白っぽく出る）----
patch(R + r"\tools\vfx\x2_shaders.py", [
    ('''ICE_D = "float3(0.376, 0.659, 0.863)"   # 氷の暗い所 #60A8DC''', '''ICE_D = "float3(0.117, 0.392, 0.716)"   # 氷の暗い所 #60A8DC（線形の値）'''),
    ('''ICE_L = "float3(0.973, 0.988, 1.0)"     # 氷の明るい所 #F8FCFF''', '''ICE_L = "float3(0.939, 0.973, 1.0)"     # 氷の明るい所 #F8FCFF（線形の値）'''),
    ('''ICE_GLOW = "float3(0.588, 0.910, 1.0)"  # 根元の光 #96E8FF''', '''ICE_GLOW = "float3(0.305, 0.807, 1.0)"  # 根元の光 #96E8FF（線形の値）'''),
])

# ---- 配る版で閉じた口の一覧 ----
patch(R + r"\tools\net\xgear_pkg_check.py", [
    ('''    ("xgear.CCProxyMotion", "閉じた口", 1),
''',
     '''    ("xgear.CCProxyMotion", "閉じた口", 1),
    # 🔴 RI1 段 1: VFX の刷新の見えの組の口（配る版 = 0 に固定）と、見えだけを出す口（開発の版だけ）
    ("xgear.CCFxRi", "閉じた口", 1),
    ("xgear.CCRiDemo", "開発の版だけ", 0), ("xgear.CCRiDemoPin", "開発の版だけ", 0), ("xgear.CCRiDemoT", "開発の版だけ", 0), ("xgear.CCRiDemoLoop", "開発の版だけ", 0),
'''),
])

# ---- content の工程 30: 網も材も「これだけ」を建てる口（全部の建て直しは約 28 分）----
patch(R + r"\tools\ue\30_build_cc_vfx2.py", [
    ('''    only = [k for k in os.environ.get("XG_X2_MATS", "").split(",") if k.strip()]
    if only:
        mats = []
''',
     '''    only = [k for k in os.environ.get("XG_X2_MATS", "").split(",") if k.strip()]
    # 🔴 RI1 段 1: XG_X2_MESHES=名前,名前 = その網だけを建てて保存する（XG_X2_MATS と一緒に使う = 新しい網と材を足した時に、全部を建て直さずに済む）
    only_m = [k for k in os.environ.get("XG_X2_MESHES", "").split(",") if k.strip()]
    if only_m:
        allm = X2M["build_all"]()
        for nm in only_m:
            if nm not in allm:
                raise RuntimeError(f"🔴 XG_X2_MESHES: 網の名前が表に無い: {nm}")
            line = unreal.XGearCCVfxBuild.build_mesh("SM_X2_" + nm, [float(x) for x in allm[nm].v], [int(x) for x in allm[nm].t])
            unreal.log_warning(f"[CC-VFXB2] {line}")
            if not line.startswith("✅"):
                raise RuntimeError(f"🔴 メッシュを建てられない: {line}")
            if not eal.save_asset(f"{DIR}/SM_X2_{nm}"):
                raise RuntimeError(f"🔴 SM_X2_{nm} を保存できない")
        unreal.log_warning(f"[CC-VFXB2] 素材の回: XG_X2_MESHES = {only_m} の網 {len(only_m)} 個だけを建てて保存した")
        if not only:
            unreal.log_warning(f"=== 30_build_cc_vfx2 素材の回 {X2S['VER']} END（正常終了・保存済み・網 {len(only_m)}・XG_X2_MESHES）===")
            return
    if only:
        mats = []
'''),
])
print("ok")
