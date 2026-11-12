# -*- coding: utf-8 -*-
"""L-B: 敵対役の指摘の直し（盤面 B）+ 段 3 の前半（PRISMFALL = F-2 へ仕組みを写す・値はモード別）"""
import io

R = r"C:\Users\佐藤　陸\prismfall\prismfall" + "\\"
n = 0


def patch(fn, pairs):
    global n
    s = io.open(R + fn, encoding="utf-8").read()
    for old, new in pairs:
        assert s.count(old) == 1, (fn, s.count(old), old[:90])
        s = s.replace(old, new)
        n += 1
    io.open(R + fn, "w", encoding="utf-8", newline="\n").write(s)


# ================================================================ 盤面 B（敵対役 = tools/look/lb3/result_ADV.md）
patch(r"tools\ue\18_build_cc_kit.py", [
    # 1 位（影響 5）: 盤面の外と下が「影を受ける平らな地面」に見える
    #   ① 雲の層のいちばん下の 1 枚 = 奥行きの溶け 2.2m → 0.9m・不透明度 1.0（橋脚の続きと底・下の面に落ちた影が透けていた）
    ('''    {"z": -9.3, "op": (0.94, 1.00), "cut": -1.0, "k": 1.0, "fade": 2.2, "per": (60.0, 18.0), "v": 1.0, "off": 0.0, "gain": 0.88},''',
     '''    {"z": -9.3, "op": (1.00, 1.00), "cut": -1.0, "k": 1.0, "fade": 0.9, "per": (60.0, 18.0), "v": 1.0, "off": 0.0, "gain": 0.88},'''),
    #   ② 外の雲海（CLOUD = 灯火のある不透明の面 = 縁の岩の影を受けていた）→ 無灯火（内の雲の層と同じ雑音・同じ色 = 環に沿った色の切り替えも消える）
    ('''LB_SKY_HLSL = r"""''',
     '''def make_cloud_lb_mat(name, c, mist):
    """L-B ビット 4: 外の雲海 = 無灯火・不透明（影を受けない）。雑音と色 = 雲の層 v2 のいちばん下の 1 枚と同じ（世界の座標 = 内と外がつながる）"""
    m, path = _new_mat(name)
    m.set_editor_property("shading_model", unreal.MaterialShadingModel.MSM_UNLIT)
    lay = LB_MIST_LAYERS[0]
    sp = mist.get("speed") or [0.006, 0.0045]
    wp = _ex(m, unreal.MaterialExpressionWorldPosition, -2400, 0)
    t = _ex(m, unreal.MaterialExpressionTime, -2400, 300)

    def noise_layer(period_m, vx, vy, y, off):
        drift = _mul(m, t, _k3(m, (vx * M2CM, vy * M2CM, 0.0), -2200, y + 80), -2000, y)
        pos = _add(m, _add(m, wp, _k3(m, (off * M2CM, 0.37 * off * M2CM, 0.0), -2200, y + 160), -2000, y + 120), drift, -1800, y)
        n_ = _ex(m, unreal.MaterialExpressionNoise, -1600, y, scale=1.0 / (period_m * M2CM), quality=2, levels=3, output_min=0.0, output_max=1.0,
                 noise_function=unreal.NoiseFunction.NOISEFUNCTION_GRADIENT_TEX, turbulence=False, level_scale=2.2)
        _link(pos, n_, "")
        return n_
    v_ = float(lay["v"])
    n1 = noise_layer(lay["per"][0], sp[0] * v_, sp[1] * v_, 0, lay["off"])
    n2 = noise_layer(lay["per"][1], -sp[1] * v_, sp[0] * v_, 400, 1.7 * lay["off"])
    n_raw = _add(m, _mul(m, n1, _k1(m, 0.65, -1400, 60), -1300, 0), _mul(m, n2, _k1(m, 0.35, -1400, 460), -1300, 400), -1100, 200)
    nn = _un(m, unreal.MaterialExpressionSaturate, _mul(m, _op(m, unreal.MaterialExpressionSubtract, n_raw, _k1(m, 0.30, -1100, 300), -1000, 220),
                                                        _k1(m, 2.5, -1000, 300), -900, 220), -800, 220)
    dark = c.get("emis") or [0.56, 0.51, 0.74]
    light = c.get("base") or [0.92, 0.90, 0.97]
    g_ = float(lay["gain"])
    _out(_lerp(m, _k3(m, [g_ * v for v in dark], -1000, -200), _k3(m, [g_ * v for v in light], -1000, -100), nn, -700, -100), unreal.MaterialProperty.MP_EMISSIVE_COLOR)
    _out(_k3(m, (0.0, 0.0, 0.0), -700, -300), unreal.MaterialProperty.MP_BASE_COLOR)
    mel.recompile_material(m)
    eal.save_asset(path)
    return m


LB_SKY_HLSL = r"""'''),
    ('''        if cls in ("BASE_A", "BASE_B"):''',
     '''        if cls == "CLOUD":
            make_cloud_lb_mat(f"M_CCK_{name}_{cls}_LB", (js.get("mat_only") or {}).get("MIST") or {}, js.get("mist") or {})      # 🔴 敵対役 1 位: 外の雲海を無灯火へ
        if cls in ("BASE_A", "BASE_B"):'''),
    ('VER = "L-B-3b"', 'VER = "L-B-3c"'),
])
patch(r"tools\c2n\kit\cc_stage2.py", [
    # 滝（台地の側面の筋 = 敵対役 3 位「貼った筋」「旗に見える」）= 大気のビットが入の間は出さない
    ('''X_CLASSES = {"WALL": LB_TOUCH,''', '''X_CLASSES = {"WATER": 4, "WALL": LB_TOUCH,'''),
])
patch(r"tools\c2n\kit\crystal_gen.py", [
    # 敵対役 2 位「濃い群れがまだ残っている」+ Ric 2026-11-13「全体的に濃度を落とす」= 濃淡の配り方を全体に 0.8 倍（下限 0 はそのまま・場所の規則は同じ）
    ('''RICH_KIND_DEFAULT = 0.50''', '''RICH_KIND_DEFAULT = 0.50
RICH_SCALE = 0.80         # 🔴 Ric 2026-11-13（docs/80 §13.12）: 全体的に濃度を落とす = 群生の濃淡を一律 × 0.80（いちばん濃い群れ 1.00 → 0.80）'''),
])
s = io.open(R + r"tools\c2n\kit\crystal_gen.py", encoding="utf-8").read()
i0 = s.index("def richness(kind, x, tier):")
i1 = s.index("def richness_core(")
body = s[i0:i1]
assert body.count("return ") == 1, body
body2 = body.replace("return ", "return RICH_SCALE * ")
s = s[:i0] + body2 + s[i1:]
io.open(R + r"tools\c2n\kit\crystal_gen.py", "w", encoding="utf-8", newline="\n").write(s)
n += 1

patch(r"tools\ue\cpp_src\XGear\XGearCCGameMode.cpp", [
    ('''		else if (BoardName && bLBStone && !bAssetActor && InList(Cls, LBStoneCls, 3))''',
     '''		else if (BoardName && Cls == TEXT("CLOUD") && IsKitBoard() && XGearLookLB::On(XGearLookLB::Atmos))
		{
			// 🔴 敵対役 1 位: 外の雲海が灯火のある面 = 縁の岩の影を受けて「平らな地面」に読めた → 無灯火の写し（18 の M_CCK_<盤面>_CLOUD_LB）
			const FString N = FString::Printf(TEXT("M_CCK_%s_CLOUD_LB"), **BoardName);
			Use = LoadObject<UMaterialInterface>(nullptr, *FString::Printf(TEXT("/Game/XGear/CC/KitMaterials/%s.%s"), *N, *N));
			if (!Use) { ++NLAMiss; }
		}
		else if (BoardName && bLBStone && !bAssetActor && InList(Cls, LBStoneCls, 3))'''),
])
patch(r"tools\ue\cpp_src\XGear\XGearTuning.h", [
    ('''			constexpr float AOMin            = 0.30f; ''', '''			constexpr float AOMin            = 0.45f; '''),
    # ---- 段 3 の前半: PRISMFALL（F-2）の値
    ('''		namespace CC
		{
			// ── ビット 1 光の釣り合い''',
     '''		// 🔴 段 3 の前半（Ric 2026-11-13）: PRISMFALL（F-2）へ写す仕組みの値（モード別）。F-2 は今の暗さのまま = 光の釣り合い・影・大気・空（1・2・4・8）は写さない
		namespace PF
		{
			constexpr float Floor            = 1.f;     // ビット 16: 走路の石の肌理（不揃いの敷石の目地・石ごとの明暗・粗さの斑）の量。0 = 前の単色の材と同じ
			constexpr float Pool             = 1.f;     // ビット 32: 縁の発光の線から床へ落ちる色の溜まりの量。0 = 無し
		}
		namespace CC
		{
			// ── ビット 1 光の釣り合い'''),
])

# ================================================================ 段 3 の前半: XGearLookLB（PF の口・交互の撮影）
s = io.open(R + r"tools\ue\cpp_src\XGear\XGearLookLB.cpp", encoding="utf-8").read()
old = '''int32 XGearLookLB::Generation() { return GGen; }'''
assert s.count(old) == 1
s = s.replace(old, old + '''

// 🔴 段 3 の前半（PRISMFALL = F-2）: 走路の材（10_build_f2 の M_F2_TrackV102）が MPC_XGearLook の LBFloor / LBPool を読む。
//    値はモード別（XGearTuning::LB::PF）。xgear.LB のビット 16（床）/ 32（発光）で切れる（0 = 前の単色の材と同じ画）。確認部屋も同じ世界 = 同じ値。TITLE には掛けない。
//    交互の撮影（前後を同じランで）: xgear.LBSeq "0:-1" = xgear.LBSeqSec 秒ごとに xgear.LB を並びの値へ（L-A の xgear.LASeq と同じ作法）
static FString GXGearLBSeq;
static FAutoConsoleVariableRef CVarXGearLBSeq(TEXT("xgear.LBSeq"), GXGearLBSeq, TEXT("L-B: xgear.LB を並びの値へ順に切り替える（例 \\"0:-1\\"）= 同じランの前後の撮影"));
static float GXGearLBSeqSec = 3.f;
static FAutoConsoleVariableRef CVarXGearLBSeqSec(TEXT("xgear.LBSeqSec"), GXGearLBSeqSec, TEXT("L-B: xgear.LBSeq の 1 段の秒"));
static float GXGearLBSeqStart = 0.f;
static FAutoConsoleVariableRef CVarXGearLBSeqStart(TEXT("xgear.LBSeqStart"), GXGearLBSeqStart, TEXT("L-B: xgear.LBSeq を始める実秒（起動から）"));

void XGearLookLB::TickWorld(UWorld* W)
{
	if (!W) { return; }
	static double SeqT0 = -1.0;
	static int32 SeqIdx = -1;
	if (!GXGearLBSeq.IsEmpty())
	{
		const double NowR = FPlatformTime::Seconds();
		if (SeqT0 < 0.0) { SeqT0 = NowR; }
		const double El = NowR - SeqT0 - GXGearLBSeqStart;
		TArray<FString> Vals;
		static const TCHAR* SeqDelims[] = { TEXT(":"), TEXT(";"), TEXT(","), TEXT(" ") };
		GXGearLBSeq.Replace(TEXT("\\""), TEXT("")).ParseIntoArray(Vals, SeqDelims, 4, true);
		if (El >= 0.0 && Vals.Num() > 0)
		{
			const int32 Idx = int32(El / FMath::Max(0.25, double(GXGearLBSeqSec)));
			if (Idx != SeqIdx)
			{
				SeqIdx = Idx;
				GXGearLB = FCString::Atoi(*Vals[Idx % Vals.Num()]);
				UE_LOG(LogTemp, Warning, TEXT("[LB-SEQ] 実秒 %.2f（起動から）→ xgear.LB %d（段 %d）"), NowR - SeqT0, GXGearLB, Idx);
			}
		}
	}
	Poll();
	if (XGearLookLA::Mode(W) != XGearLookLA::EMode::PF) { return; }
	static TWeakObjectPtr<UMaterialParameterCollection> Mpc;
	static TWeakObjectPtr<UWorld> LastW;
	static float LastF = -9.f, LastP = -9.f;
	static bool bMissLogged = false;
	const float F = On(Floor) ? P(TEXT("PFFloor"), XGearTuning::LB::PF::Floor) : 0.f;
	const float Pl = On(Emis) ? P(TEXT("PFPool"), XGearTuning::LB::PF::Pool) : 0.f;
	if (LastW.Get() == W && F == LastF && Pl == LastP) { return; }
	if (!Mpc.IsValid()) { Mpc = LoadObject<UMaterialParameterCollection>(nullptr, TEXT("/Game/XGear/Materials/MPC_XGearLook.MPC_XGearLook")); }
	if (!Mpc.IsValid())
	{
		if (!bMissLogged) { bMissLogged = true; UE_LOG(LogTemp, Error, TEXT("[LB-PF] 🔴 MPC_XGearLook が無い = 走路の石の肌理と光の溜まりは効いていない（content の 10 / 16）")); }
		return;
	}
	UMaterialParameterCollectionInstance* I = W->GetParameterCollectionInstance(Mpc.Get());
	if (!I) { return; }
	const bool b1 = I->SetScalarParameterValue(FName(TEXT("LBFloor")), F);
	const bool b2 = I->SetScalarParameterValue(FName(TEXT("LBPool")), Pl);
	float RF = -1.f, RP = -1.f;
	I->GetScalarParameterValue(FName(TEXT("LBFloor")), RF);
	I->GetScalarParameterValue(FName(TEXT("LBPool")), RP);
	LastW = W; LastF = F; LastP = Pl;
	UE_LOG(LogTemp, Warning, TEXT("[LB-PF] PRISMFALL（F-2）: xgear.LB %d ｜ 走路の石の肌理 %.2f（読み戻し %.2f）・縁の線の光の溜まり %.2f（読み戻し %.2f）%s ｜ 光の釣り合い・影・大気・空・結晶 v2 は写していない（F-2 は今の暗さのまま・承認済みの結晶の見えは凍結）"),
	       Bits(), F, RF, Pl, RP, (b1 && b2) ? TEXT("") : TEXT(" ｜ 🔴 MPC に LBFloor / LBPool が無い（10_build_f2 を建て直す）"));
}''')
old = '''#include "XGearTuning.h"
#include "HAL/IConsoleManager.h"'''
assert s.count(old) == 1
s = s.replace(old, old + '''
#include "XGearLookLA.h"
#include "Engine/World.h"
#include "Materials/MaterialParameterCollection.h"
#include "Materials/MaterialParameterCollectionInstance.h"''')
io.open(R + r"tools\ue\cpp_src\XGear\XGearLookLB.cpp", "w", encoding="utf-8", newline="\n").write(s)
n += 2
patch(r"tools\ue\cpp_src\XGear\XGearLookLB.h", [
    ('''	int32 Generation();''', '''	int32 Generation();
	void TickWorld(class UWorld* W);   // 段 3 の前半: PRISMFALL（F-2）の走路の材の値（MPC_XGearLook）+ xgear.LBSeq（交互の撮影）。全モードで毎フレーム呼ぶ（XGearLook）'''),
])
patch(r"tools\ue\cpp_src\XGear\XGearLook.cpp", [
    ('''	XGearLookLA::TickWorld(W, Dt);   // 🔴 L-A（docs/80）: 世代・読み戻しの行''',
     '''	XGearLookLA::TickWorld(W, Dt);   // 🔴 L-A（docs/80）: 世代・読み戻しの行
	XGearLookLB::TickWorld(W);       // 🔴 L-B 段 3 の前半: PRISMFALL の走路の材の値・交互の撮影'''),
])
s = io.open(R + r"tools\ue\cpp_src\XGear\XGearLook.cpp", encoding="utf-8").read()
if '#include "XGearLookLB.h"' not in s:
    old = '#include "XGearLookLA.h"'
    assert s.count(old) == 1
    s = s.replace(old, old + '\n#include "XGearLookLB.h"')
    io.open(R + r"tools\ue\cpp_src\XGear\XGearLook.cpp", "w", encoding="utf-8", newline="\n").write(s)
    n += 1

# ================================================================ 段 3 の前半: 10_build_f2（走路の材）
patch(r"tools\ue\10_build_f2.py", [
    ('''    m_track = make_simple_mat("M_F2_TrackV102", (0.055, 0.052, 0.075), 0.28, metal=0.45)''',
     '''    # 🔴 L-B 段 3 の前半（Ric 2026-11-13・docs/80 §13 の帰結 = 仕組みを PRISMFALL へ写す・値はモード別）: 走路 = 単色の材 → 石の肌理（不揃いの敷石）+ 縁の発光の線の光の溜まり。
    #    量は MPC_XGearLook の LBFloor / LBPool（C++ = XGearLookLB::TickWorld が xgear.LB のビット 16 / 32 と XGearTuning::LB::PF から書く）。
    #    🔴 既定値 0 = 前の単色の材と同じ画（色 0.055 / 0.052 / 0.075・粗さ 0.28・金属 0.45 のまま）= TITLE・エディタ・C++ が書かない世界は前のまま。
    #    PRISMFALL 法との関係: 光の溜まりは発光の線（光源）の脇だけ = 光源の法則（docs/13 §25y）の内。床の筋・濡れた床は憲法 docs/80 §2 の 2.4・2.5 で解除済み。
    #    粗さは「床」（下限）を掛けない（C-94）= 平均 0.28 のまわりの斑（0.22〜0.36）と目地だけ。
    LB_TRACK_HLSL = r"""
float2 p = Pw.xy * 0.01;
float pw = length(fwidth(p));
float2 q = p / CellM;
float2 iq = floor(q);
float2 fq = frac(q);
float d1 = 9.0; float d2 = 9.0; float2 id = float2(0.0, 0.0);
for (int j = -1; j <= 1; j++)
{
    for (int i = -1; i <= 1; i++)
    {
        float2 g = float2(i, j);
        float2 c = iq + g;
        float2 o = frac(sin(float2(dot(c, float2(127.1, 311.7)), dot(c, float2(269.5, 183.3)))) * 43758.5453);
        float2 r = g + 0.15 + 0.7 * o - fq;
        float dd = dot(r, r);
        if (dd < d1) { d2 = d1; d1 = dd; id = c; }
        else if (dd < d2) { d2 = dd; }
    }
}
float edge = (sqrt(d2) - sqrt(d1)) * CellM * 0.5;
float wj = max(JointM, 0.75 * pw);
float joint = saturate(1.0 - edge / wj) * saturate(JointM / wj);
float h = frac(sin(dot(id, float2(12.9898, 78.233))) * 43758.5453);
float2 q3 = p / 0.5 + 31.7;
float2 i3 = floor(q3); float2 f3 = frac(q3); f3 = f3 * f3 * (3.0 - 2.0 * f3);
float a0 = frac(sin(dot(i3, float2(127.1, 311.7))) * 43758.5453);
float a1 = frac(sin(dot(i3 + float2(1, 0), float2(127.1, 311.7))) * 43758.5453);
float a2 = frac(sin(dot(i3 + float2(0, 1), float2(127.1, 311.7))) * 43758.5453);
float a3 = frac(sin(dot(i3 + float2(1, 1), float2(127.1, 311.7))) * 43758.5453);
float g1 = lerp(lerp(a0, a1, f3.x), lerp(a2, a3, f3.x), f3.y);
float det = (h - 0.5) + 0.6 * (g1 - 0.5) * saturate(0.5 / max(2.0 * pw, 1e-4));
float2 ap = abs(p);
float2 qq = ap - (LoopA - LoopRC);
float dl = length(max(qq, 0.0)) + min(max(qq.x, qq.y), 0.0) - LoopRC;
float eo = abs(abs(dl) - (LoopW * 0.5 - 0.5));
float ec = min(abs(ap.x - (ChordW * 0.5 - 0.5)), abs(ap.y - (ChordW * 0.5 - 0.5)));
float e = (abs(dl) <= LoopW * 0.5) ? eo : min(eo, ec);
float pool = exp(-e / PoolM);
return float4(det, joint, pool, 0.0);
"""

    def make_lb_track_mat(name, base_rgb, rough, metal):
        path = f"{MAT_DIR}/{name}"
        if eal.does_asset_exist(path):
            if not eal.delete_asset(path):
                raise RuntimeError(f"🔴 {name}: 既存アセットを削除できません（UE の二重起動を確認）path={path}")
        m = at.create_asset(name, MAT_DIR, unreal.Material, unreal.MaterialFactoryNew())
        if m is None:
            raise RuntimeError(f"🔴 {name}: create_asset が None")
        # MPC_XGearLook（16_build_look_roughness と共用）に LBFloor / LBPool を足す（無ければ作る・ほかのスカラは残す）
        mpc_path = f"{MAT_DIR}/MPC_XGearLook"
        if eal.does_asset_exist(mpc_path):
            mpc = eal.load_asset(mpc_path)
        else:
            mpc = at.create_asset("MPC_XGearLook", MAT_DIR, unreal.MaterialParameterCollection, unreal.MaterialParameterCollectionFactoryNew())
        assert mpc, "MPC_XGearLook を作れない / 読めない"
        params = list(mpc.get_editor_property("scalar_parameters"))
        names = [str(q.get_editor_property("parameter_name")) for q in params]
        for pn in ("LBFloor", "LBPool"):
            if pn not in names:
                q = unreal.CollectionScalarParameter()
                q.set_editor_property("parameter_name", pn)
                q.set_editor_property("default_value", 0.0)
                params.append(q)
        mpc.set_editor_property("scalar_parameters", params)
        eal.save_asset(mpc_path, only_if_is_dirty=False)

        def ex(cls_, x, y):
            return mel.create_material_expression(m, cls_, x, y)

        def k1(v, x, y):
            e_ = ex(unreal.MaterialExpressionConstant, x, y)
            e_.set_editor_property("r", float(v))
            return e_

        def k3(v, x, y):
            e_ = ex(unreal.MaterialExpressionConstant3Vector, x, y)
            e_.set_editor_property("constant", unreal.LinearColor(v[0], v[1], v[2], 1.0))
            return e_

        def mp(pn, x, y):
            e_ = ex(unreal.MaterialExpressionCollectionParameter, x, y)
            e_.set_editor_property("collection", mpc)
            e_.set_editor_property("parameter_name", pn)
            return e_

        def op(cls_, a_, b_, x, y):
            e_ = ex(cls_, x, y)
            mel.connect_material_expressions(a_, "", e_, "A")
            mel.connect_material_expressions(b_, "", e_, "B")
            return e_

        def mask(src, ch, x, y):
            e_ = ex(unreal.MaterialExpressionComponentMask, x, y)
            for c_ in "rgba":
                e_.set_editor_property(c_, c_ == ch)
            mel.connect_material_expressions(src, "", e_, "")
            return e_

        def lerp(a_, b_, t_, x, y):
            e_ = ex(unreal.MaterialExpressionLinearInterpolate, x, y)
            mel.connect_material_expressions(a_, "", e_, "A")
            mel.connect_material_expressions(b_, "", e_, "B")
            mel.connect_material_expressions(t_, "", e_, "Alpha")
            return e_
        cu = ex(unreal.MaterialExpressionCustom, -1300, 0)
        cu.set_editor_property("code", LB_TRACK_HLSL)
        cu.set_editor_property("output_type", unreal.CustomMaterialOutputType.CMOT_FLOAT4)
        cu.set_editor_property("description", "LBTrack")
        wires = [("Pw", ex(unreal.MaterialExpressionWorldPosition, -1700, 0)), ("CellM", k1(2.4, -1700, 80)), ("JointM", k1(0.02, -1700, 140)),
                 ("LoopA", k1(LOOP_A, -1700, 200)), ("LoopRC", k1(LOOP_RC, -1700, 260)), ("LoopW", k1(LOOP_W, -1700, 320)), ("ChordW", k1(CHORD_W, -1700, 380)),
                 ("PoolM", k1(0.9, -1700, 440))]
        ins = []
        for nm, _e in wires:
            ci = unreal.CustomInput()
            ci.set_editor_property("input_name", nm)
            ins.append(ci)
        cu.set_editor_property("inputs", ins)
        for nm, e_ in wires:
            if not mel.connect_material_expressions(e_, "", cu, nm):
                raise RuntimeError(f"🔴 {name}: 入力 {nm} がつながらない")
        det, joint, pool = mask(cu, "r", -1000, -80), mask(cu, "g", -1000, 0), mask(cu, "b", -1000, 80)
        kf, kp = mp("LBFloor", -1000, 200), mp("LBPool", -1000, 280)
        jk = op(unreal.MaterialExpressionMultiply, joint, kf, -820, 20)
        # 色 = 元の色 × (1 + 量 × 0.22 × 肌理) × lerp(1, 0.6, 目地 × 量)
        val = op(unreal.MaterialExpressionAdd, k1(1.0, -820, -200), op(unreal.MaterialExpressionMultiply, op(unreal.MaterialExpressionMultiply, det, k1(0.22, -1000, -160), -900, -140), kf, -820, -140), -700, -180)
        col = op(unreal.MaterialExpressionMultiply, op(unreal.MaterialExpressionMultiply, k3(base_rgb, -820, -300), val, -600, -240), lerp(k1(1.0, -700, -80), k1(0.6, -700, -40), jk, -600, -60), -460, -160)
        mel.connect_material_property(col, "", unreal.MaterialProperty.MP_BASE_COLOR)
        # 粗さ = 元の粗さ + 量 × 0.14 × 肌理（0.22〜0.36 の斑）・目地は 0.6 へ
        rr = op(unreal.MaterialExpressionAdd, k1(rough, -820, 380), op(unreal.MaterialExpressionMultiply, op(unreal.MaterialExpressionMultiply, det, k1(0.14, -1000, 420), -900, 440), kf, -820, 440), -700, 400)
        mel.connect_material_property(lerp(rr, k1(0.6, -700, 480), jk, -600, 440), "", unreal.MaterialProperty.MP_ROUGHNESS)
        mel.connect_material_property(k1(metal, -600, 560), "", unreal.MaterialProperty.MP_METALLIC)
        # 光の溜まり = 縁の発光の線の色 × 量 × 0.20 × exp(−距離 ÷ 0.9m)
        em = op(unreal.MaterialExpressionMultiply, op(unreal.MaterialExpressionMultiply, k3([0.20 * v for v in PURPLE], -820, 640), pool, -700, 660), kp, -600, 680)
        mel.connect_material_property(em, "", unreal.MaterialProperty.MP_EMISSIVE_COLOR)
        try:
            m.set_editor_property("used_with_nanite", True)
        except Exception as e:  # noqa: BLE001
            unreal.log_warning(f"{name}: used_with_nanite 設定不可 {e!r}")
        mel.recompile_material(m)
        eal.save_asset(path)
        unreal.log_warning(f"[F2] L-B 段 3: 走路の材 {name} = 石の肌理 + 光の溜まり（量 = MPC_XGearLook.LBFloor / LBPool・既定 0 = 前の単色の材と同じ画）")
        return m

    m_track = make_lb_track_mat("M_F2_TrackV102", (0.055, 0.052, 0.075), 0.28, 0.45)'''),
])
print("patched", n)
