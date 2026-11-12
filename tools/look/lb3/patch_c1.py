# -*- coding: utf-8 -*-
"""L-B（Ric 2026-11-13・docs/80 §13.12）: 結晶の上限を下げる口（上限の材の値 + 縁の光）/ 空の層の縞 / 遠景の山の岩の層を外す / 滝の白い面 /
   不具合（縁の岩が台地の中に立つ・ハローの梁のすき間）/ ビット 4096（沈んだ広場の円筒の裾の岩）"""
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


patch(r"tools\ue\18_build_cc_kit.py", [
    # ---- 結晶: 上限の材の値（MPC GemHi）と縁の光（GemLo3.w）
    ('''float kDens = lerp(Lo.x, 1.0, rich);
float kLayer = lerp(Lo.y, 1.0, rich);
float kSat = lerp(Lo.z, 1.0, rich);
float kMilk = lerp(Lo.w, 1.0, rich);''',
     '''float kDens = lerp(Lo.x, Hi.x, rich);
float kLayer = lerp(Lo.y, Hi.y, rich);
float kSat = lerp(Lo.z, Hi.z, rich);
float kMilk = lerp(Lo.w, Hi.w, rich);'''),
    ('''float3 col = Fr * lerp(FlatC, G.env(V + 2.0 * cosv * Nf, sd, sc, kEnv), kGloss);''',
     '''float3 col = Fr * lerp(FlatC, G.env(V + 2.0 * cosv * Nf, sd, sc, kEnv), kGloss);
col += float3(0.92, 0.88, 1.0) * (Lo3.w * pow(1.0 - cosv, 3.0));      // 縁の光（輪郭と面の縁が明るい = ガラスの縁）'''),
    ('''("Lo3", _mpc_vec(m, mpc, "GemLo3", -1300, 1200)),''', '''("Lo3", _mpc_vec(m, mpc, "GemLo3", -1300, 1200)), ("Hi", _mpc_vec(m, mpc, "GemHi", -1300, 1280)),'''),
    ('''("GemLo", GEM_LO), ("GemLo2", GEM_LO2), ("GemLo3", GEM_LO3)):''', '''("GemLo", GEM_LO), ("GemLo2", GEM_LO2), ("GemLo3", GEM_LO3), ("GemHi", GEM_HI)):'''),
    ('''GEM_LO3 = (0.10, 0.24, 1.7, 0.0)''',
     '''GEM_LO3 = (0.10, 0.24, 1.7, 0.0)       # .w = 縁の光（Ric 2026-11-13）
# 🔴 Ric 2026-11-13（docs/80 §13.12）: 結晶が濃すぎる = 上限（rich 1）の材の値を下げる（下限はそのまま）。上限の 中の濃さ / 層のコントラスト / 彩度 / 乳白 = C++ が書く（XGearTuning::LB::CC::Gem*Hi）
GEM_HI = (1.0, 1.0, 1.0, 1.0)'''),
    # ---- 空の層: 高い雲の筋が「水平の細い縞」に読まれた → 引き伸ばしを弱め・量を減らし・霞の帯を太く
    ('''    float f = S.fbm(float2(pr.x * 0.30, pr.y * 1.45) + Tm * float2(0.0020, 0.0006));
    float f2 = S.fbm(float2(pr.x * 0.9, pr.y * 4.2) + 31.7);
    float cov = smoothstep(0.60 - 0.12 * Cir, 0.84 - 0.06 * Cir, f + 0.22 * (f2 - 0.5));
    float a2 = cov * smoothstep(0.02, 0.16, z) * (1.0 - 0.6 * smoothstep(0.70, 0.95, z)) * 0.62 * saturate(Cir);''',
     '''    float f = S.fbm(float2(pr.x * 0.55, pr.y * 0.95) + Tm * float2(0.0020, 0.0006));
    float f2 = S.fbm(float2(pr.x * 1.3, pr.y * 2.1) + 31.7);
    float cov = smoothstep(0.64 - 0.10 * Cir, 0.88 - 0.06 * Cir, f + 0.18 * (f2 - 0.5));
    float a2 = cov * smoothstep(0.06, 0.24, z) * (1.0 - 0.6 * smoothstep(0.70, 0.95, z)) * 0.48 * saturate(Cir);'''),
    ('''    float hz = lerp(S.fbm(float2(dn.x * 3.0, z * 42.0) + 7.7), S.fbm(float2(dn.y * 3.0 + 13.0, z * 42.0) + 3.1), dn.x * dn.x);
    float a3 = smoothstep(0.50, 0.78, hz) * smoothstep(0.0, 0.015, z) * (1.0 - smoothstep(0.09, 0.20, z)) * 0.40 * saturate(Cir);''',
     '''    float hz = lerp(S.fbm(float2(dn.x * 2.2, z * 9.0) + 7.7), S.fbm(float2(dn.y * 2.2 + 13.0, z * 9.0) + 3.1), dn.x * dn.x);
    float a3 = smoothstep(0.45, 0.80, hz) * smoothstep(0.0, 0.03, z) * (1.0 - smoothstep(0.08, 0.22, z)) * 0.26 * saturate(Cir);'''),
    # ---- 遠景の山（RIDGE2・3 と R1 の山塊）= 手続き生成のまま・岩の層は掛けない（批評 =「縞が走査線のように見える」・Ric 2026-11-13 = 形のばらつきが効いている）
    ('''"CLIFF": (1.0, 2.4, 1.0), "RIDGE1": (1.0, 3.2, 1.0), "RIDGE2": (1.0, 7.0, 1.0), "RIDGE3": (1.0, 12.0, 1.0)}''',
     '''"CLIFF": (1.0, 2.4, 1.0)}'''),
    ('VER = "L-B-2d"', 'VER = "L-B-3a"'),
])

# 滝（WATER = 台地の白い面）: 白い無地の板 → 半透明の霞の筋
s = io.open(R + r"tools\ue\18_build_cc_kit.py", encoding="utf-8").read()
old = '''        elif is_gem2:
            mat = make_gem_mat(f"M_CCK_{name}_{cls}", c, mpc, gem_tab, int(c.get("crystal2_cid") or 2))      # 標の結晶 = 類の発光の色'''
assert s.count(old) == 1
s = s.replace(old, old + '''
        elif cls == "WATER":
            mat = make_fall_mat(f"M_CCK_{name}_{cls}")      # 🔴 不具合（C-207「台地の白い面」）: 滝 = 白い無地の板 → 半透明の霞の筋''')
old = '''def make_lb_sky_mat(name, mpc):'''
assert s.count(old) == 1
s = s.replace(old, '''LB_FALL_HLSL = r"""
float3 P = Pw * 0.01;
float u = (P.x + P.y) * 0.7;
float c0 = floor(u / 2.2);
float s0 = frac(sin(c0 * 91.7) * 43758.5453);
float fu = frac(u / 2.2);
float edge = smoothstep(0.0, 0.25, fu) * smoothstep(1.0, 0.75, fu);
float nz = 0.5 + 0.5 * sin(P.z * 0.30 + Tm * 1.3 + s0 * 20.0);
float a = (0.22 + 0.30 * s0) * (0.55 + 0.45 * nz) * (0.5 + 0.5 * edge);
return float4(0.80, 0.79, 0.96, a);
"""


def make_fall_mat(name):
    """滝（台地の側面の板）= 半透明・無灯火の霞の筋（縦に流れる）"""
    m, path = _new_mat(name)
    m.set_editor_property("blend_mode", unreal.BlendMode.BLEND_TRANSLUCENT)
    m.set_editor_property("shading_model", unreal.MaterialShadingModel.MSM_UNLIT)
    m.set_editor_property("two_sided", True)
    cu = _ex(m, unreal.MaterialExpressionCustom, -900, 0)
    cu.set_editor_property("code", LB_FALL_HLSL)
    cu.set_editor_property("output_type", unreal.CustomMaterialOutputType.CMOT_FLOAT4)
    cu.set_editor_property("description", "LBFall")
    wires = [("Pw", _ex(m, unreal.MaterialExpressionWorldPosition, -1400, 0)), ("Tm", _ex(m, unreal.MaterialExpressionTime, -1400, 100))]
    ins = []
    for nm, _e in wires:
        ci = unreal.CustomInput()
        ci.set_editor_property("input_name", nm)
        ins.append(ci)
    cu.set_editor_property("inputs", ins)
    for nm, e in wires:
        if not mel.connect_material_expressions(e, "", cu, nm):
            raise RuntimeError(f"🔴 滝の材 {name}: 入力 {nm} がつながらない")
    _out(_mask(m, cu, -500, -40, rr=True, gg=True, bb=True), unreal.MaterialProperty.MP_EMISSIVE_COLOR)
    _out(_mask(m, cu, -500, 80, aa=True), unreal.MaterialProperty.MP_OPACITY)
    mel.recompile_material(m)
    eal.save_asset(path)
    return m


def make_lb_sky_mat(name, mpc):''')
io.open(R + r"tools\ue\18_build_cc_kit.py", "w", encoding="utf-8", newline="\n").write(s)
n += 2

# ---- export: 不具合 2 件（CFG なし）
patch(r"tools\c2n\kit\export_ue.py", [
    ('''    # 🔴 L-B 段 2: 置かれた資産を当たりの箱へ組む''',
     '''    # 🔴 不具合の直し（C-207・CFG なし）
    #   ① 縁の外の岩（rim_rock の遠い段 = 半径 430〜930m）が台地（MESAS = 半径 520〜1420m）の中に立ち、台地の斜面から四角く突き出ていた（框 xrc）→ 台地の足跡 × 1.15 + 岩の差し渡しの半分の内の岩を置かない
    #   ② ハローの梁の区画の間に縦のすき間（框 xhp）→ 梁を長さ方向に 3.5% 長くして突き合わせを重ねる
    import sys as _sys
    _sys.path.insert(0, os.path.join(REPO, "tools", "c2n", "designer"))
    import design_default as _DD
    mesas_ = [(sx_ * _DD.th(dist_, az_)[0], sy_ * _DD.th(dist_, az_)[1], rad_) for (az_, dist_, _zt, rad_, _ns, _nf) in _DD.MESAS for sx_ in (1, -1) for sy_ in (1, -1)]
    n_in_mesa = 0
    keep_ = []
    for i_ in inst:
        if i_["kind"] == "rim_rock" and any(math.hypot(i_["x"] - mx_, i_["y"] - my_) < 1.15 * mr_ + 0.5 * max(float(i_["sx"]) * A[i_["key"]]["L"], float(i_["sy"]) * A[i_["key"]]["T"]) for mx_, my_, mr_ in mesas_):
            n_in_mesa += 1
            continue
        if i_["kind"] == "beam":
            i_ = dict(i_, sx=float(i_["sx"]) * 1.035)
        keep_.append(i_)
    inst = keep_
    print("[CC-FIX] 台地の中に立つ縁の岩 %d 個を置かない（台地 %d）・ハローの梁 %d 本を長さ × 1.035（区画の間のすき間）" % (n_in_mesa, len(mesas_), sum(1 for i_ in inst if i_["kind"] == "beam")))
    # 🔴 L-B 段 2: 置かれた資産を当たりの箱へ組む'''),
])

# ---- 段 2 ビット 4096: 沈んだ広場の円筒の裾に岩（霧から立つ岩肌・当たり無し・走れる面から 2m 以上）
patch(r"tools\c2n\kit\cc_stage2.py", [
    ('''LB_TOUCH, LB_STRUCT, LB_DENS = 128, 256, 2048''', '''LB_TOUCH, LB_STRUCT, LB_DENS, LB_HALO = 128, 256, 2048, 4096
DRUM_KEYS = ("CC_RIMROCK_02", "CC_RIMROCK_04", "CC_RIMROCK_07", "CC_RIMROCK_03")      # 背のある岩 = 沈んだ広場の円筒の裾（敵対役 =「持ち上がった太鼓に見える」）
DRUM_N = 22'''),
    ('''    "s2_rock": (524288, "ROCK", True, LB_DENS),
}''', '''    "s2_rock": (524288, "ROCK", True, LB_DENS),
    "s2_drum": (1048576, "ROCK", True, LB_HALO),
}'''),
    ('''    if recc:
        lines.append("[S2-ROCK]''',
     '''    # ---- 沈んだ広場の円筒（CLIFF・半径 = B.plaza の r）の裾の岩: 霧の上面の下から立ち、広場の縁の下 1m で止まる
    pl = getattr(B, "plaza", None)
    n_d = n_d_skip = 0
    if pl:
        px0, py0, pr0 = float(pl[0]), float(pl[1]), float(pl[2])
        for j in range(DRUM_N):
            h = (j * 2654435761 + 97) & 0xFFFFFFFF
            a = 2.0 * math.pi * (j + 0.5) / DRUM_N + 0.10 * (((h >> 4) % 100) / 100.0 - 0.5)
            key = DRUM_KEYS[(h >> 9) % len(DRUM_KEYS)]
            _t, e, _c = local(key)
            hgt = 7.0 + 3.5 * ((h >> 14) % 100) / 100.0                    # 岩の高さ m
            u = hgt / e[2]
            rr = pr0 + 0.30 * e[1] * u
            x, y = px0 + rr * math.cos(a), py0 + rr * math.sin(a)
            half = 0.5 * max(e[0], e[1]) * u
            if any(walk(x + (half + 2.0) * math.cos(b), y + (half + 2.0) * math.sin(b)) for b in np.linspace(0, 2 * math.pi, 12, endpoint=False)) or walk(x, y):
                n_d_skip += 1
                continue
            inst.append(_inst("s2_drum", key, "drum_%d" % j, x, y, -13.0, math.degrees(a) + 90.0 + float((h >> 20) % 40) - 20.0, u, u, u))
            n_d += 1
        lines.append("[S2-DRUM] 沈んだ広場の円筒の裾の岩（ビット %d・当たり無し）: %d 個（走れる面の 2m 以内 %d は置かない）・底 −13m・高さ 7〜10.5m" % (LB_HALO, n_d, n_d_skip))
    if recc:
        lines.append("[S2-ROCK]'''),
])
patch(r"tools\c2n\kit\cc_slots.py", [
    ('''    "s2_rock": (524288, "ROCK", True),            # 結晶の母岩（CC_RIMROCK・当たり無し）''',
     '''    "s2_rock": (524288, "ROCK", True),            # 結晶の母岩（CC_RIMROCK・当たり無し）
    "s2_drum": (1048576, "ROCK", True),           # 沈んだ広場の円筒の裾の岩（当たり無し）'''),
])

patch(r"tools\ue\cpp_src\XGear\XGearCCGameMode.cpp", [
    ('''				                       XGearLookLB::P(TEXT("GemGlitLobe"), XGearTuning::LB::CC::GemGlitLobe), 0.f);
				const bool bG6 = KI->SetVectorParameterValue(FName(TEXT("GemLo3")), GL3);''',
     '''				                       XGearLookLB::P(TEXT("GemGlitLobe"), XGearTuning::LB::CC::GemGlitLobe), XGearLookLB::P(TEXT("GemRim"), XGearTuning::LB::CC::GemRim));
				const bool bG6 = KI->SetVectorParameterValue(FName(TEXT("GemLo3")), GL3);
				// 🔴 Ric 2026-11-13（docs/80 §13.12）: 上限（濃淡 1）の材の値 = 中の濃さ・層のコントラスト・彩度・乳白（下限は GemLo のまま）
				const FLinearColor GHi(XGearLookLB::P(TEXT("GemDensHi"), XGearTuning::LB::CC::GemDensHi), XGearLookLB::P(TEXT("GemLayerHi"), XGearTuning::LB::CC::GemLayerHi),
				                       XGearLookLB::P(TEXT("GemSatHi"), XGearTuning::LB::CC::GemSatHi), XGearLookLB::P(TEXT("GemMilkHi"), XGearTuning::LB::CC::GemMilkHi));
				const bool bG7 = KI->SetVectorParameterValue(FName(TEXT("GemHi")), GHi);
				UE_LOG(LogTemp, Warning, TEXT("[LB-GEM] 上限の材の値: 中の濃さ %.2f・層のコントラスト %.2f・彩度 %.2f・乳白 %.2f ｜ 縁の光 %.2f%s"), GHi.R, GHi.G, GHi.B, GHi.A, GL3.A,
				       bG7 ? TEXT("") : TEXT(" ｜ 🔴 MPC に GemHi が無い（18 を建て直す）"));'''),
    ('''	static const TCHAR* LBStoneCls[] = { TEXT("PIER"), TEXT("CLIFF"), TEXT("RIDGE1"), TEXT("RIDGE2"), TEXT("RIDGE3"), TEXT("CRADLE") };''',
     '''	static const TCHAR* LBStoneCls[] = { TEXT("PIER"), TEXT("CLIFF"), TEXT("CRADLE") };   // 🔴 Ric 2026-11-13: 山と台地（RIDGE1〜3）は手続き生成のまま = 岩の層を掛けない'''),
    ('''InList(Cls, LBStoneCls, 6))''', '''InList(Cls, LBStoneCls, 3))'''),
])
patch(r"tools\ue\cpp_src\XGear\XGearTuning.h", [
    ('''		constexpr int32 DefaultBits = Stage1Bits + 128 + 256 + 512 + 1024 + 2048;''', '''		constexpr int32 DefaultBits = Stage1Bits + 128 + 256 + 512 + 1024 + 2048 + 4096;   // = 8191'''),
    ('''			constexpr float GemDensLo        = 0.60f;   // 中の濃さ（吸収の倍率）''',
     '''			// 🔴 上限（濃淡 1）の材の値（Ric 2026-11-13 = 濃すぎる → 上限を下げる・透明感を優先）。値は掃引の後に決める（REPORT_LB_3）
			constexpr float GemDensHi        = 1.00f;
			constexpr float GemLayerHi       = 1.00f;
			constexpr float GemSatHi         = 1.00f;
			constexpr float GemMilkHi        = 1.00f;
			constexpr float GemRim           = 0.f;     // 縁の光
			constexpr float GemDensLo        = 0.60f;   // 中の濃さ（吸収の倍率）'''),
])
print("patched", n)
