"""
23_build_cc_ui — CORE CONQUEST の HUD の UI 用の材を作る（完成フェーズ 段 6 b の続き・docs/92 §1・§8）。

作る物（/Game/XGear/UI・git には入れない = 毎回ここから作る）:
  M_CC_UI_Plate … 「切り子の板」1 枚の材（UI の領域）。板・計器・光の走りを 1 つの式で描く:
      - 形 = 四角の対角の 2 隅（左上・右下）を 45° で落とす（落とす長さ = Chamfer × 高さ）。縁はなめらか（画素の幅でぼかす）。
      - 縁の光 = 上の辺と落とした角にだけ細い明るい線（EdgeW × 高さ）。
      - 計器 = Fill（0〜1）まで FillCol で満ちる・満ちた先端に明るい 1 本・Ghost（残像）まで薄く残る。
      - 光の走り = Sweep（0〜1・負 = 無し）の位置を斜めの光が横切る（使えるようになった合図・奥の手 = 虹）。
  値は C++（XGearCCHudWidget）が動的インスタンスに書く。

🔴 0 件の ✅ を出さない: 材が作れなければ例外で落とす。
"""
import unreal

VER = "v1"
DIR = "/Game/XGear/UI"
NAME = "M_CC_UI_Plate"

at = unreal.AssetToolsHelpers.get_asset_tools()
mel = unreal.MaterialEditingLibrary
eal = unreal.EditorAssetLibrary

# 入力: UV・Aspect（幅 ÷ 高さ）・Chamfer・EdgeW・Fill・Ghost・Sweep・Rainbow・Tint(rgba)・FillCol(rgba)・EdgeCol(rgba)
HLSL = """
float2 s = float2(max(Aspect, 0.01), 1.0);
float2 q = UV * s;
float d1 = (q.x + q.y) - Chamfer;
float d2 = ((s.x - q.x) + (1.0 - q.y)) - Chamfer;
float dc = min(d1, d2) * 0.7071;
float dr = min(min(q.x, s.x - q.x), min(q.y, 1.0 - q.y));
float d = min(dc, dr);
float aa = fwidth(d) + 1e-4;
float inside = saturate(d / aa);
float eTop = 1.0 - saturate(q.y / max(EdgeW, 1e-4));
float eCh = 1.0 - saturate(dc / max(EdgeW, 1e-4));
float edge = saturate(max(eTop, eCh)) * EdgeCol.a;
float f = step(UV.x, Fill) * step(0.0005, Fill);
float g = step(UV.x, Ghost) * (1.0 - f) * step(0.0005, Ghost);
float tip = saturate(1.0 - abs(UV.x - Fill) * s.x / 0.05) * step(0.0005, Fill) * step(Fill, 0.9995);
float3 body = Tint.rgb;
float bodyA = Tint.a;
body = lerp(body, FillCol.rgb, f * FillCol.a);
bodyA = lerp(bodyA, max(bodyA, FillCol.a), f);
body = lerp(body, FillCol.rgb * 0.55 + 0.25, g * 0.75);
bodyA = lerp(bodyA, max(bodyA, 0.7), g);
body += tip * 0.9;
float shade = 1.0 - 0.22 * UV.y;
body *= shade;
float sw = saturate(1.0 - abs((UV.x + (UV.y - 0.5) * 0.35 / s.x) - Sweep) * s.x / 0.45) * step(0.0, Sweep);
float3 rb = 0.5 + 0.5 * cos(6.2832 * (UV.x * 1.2 + float3(0.0, 0.33, 0.67)));
float3 swc = lerp(float3(1.0, 1.0, 1.0), rb * 1.3, Rainbow);
float3 col = body + EdgeCol.rgb * edge + swc * sw * 0.85;
float a = saturate(bodyA + edge * 0.9 + sw * 0.5) * inside;
return float4(col, a);
"""

SCALARS = [("Aspect", 4.0), ("Chamfer", 0.18), ("EdgeW", 0.045), ("Fill", 0.0), ("Ghost", 0.0), ("Sweep", -1.0), ("Rainbow", 0.0)]
VECTORS = [("Tint", (0.02, 0.03, 0.06, 0.6)), ("FillCol", (0.45, 0.85, 0.55, 0.95)), ("EdgeCol", (0.85, 0.92, 1.0, 0.9))]


def ex(m, cls, x, y):
    e = mel.create_material_expression(m, cls, x, y)
    if e is None:
        raise RuntimeError(f"🔴 式を作れない: {cls}")
    return e


def main():
    unreal.log_warning(f"=== 23_build_cc_ui {VER} START ===")
    if not eal.does_directory_exist(DIR):
        eal.make_directory(DIR)
    path = f"{DIR}/{NAME}"
    if eal.does_asset_exist(path):
        eal.delete_asset(path)
    m = at.create_asset(NAME, DIR, unreal.Material, unreal.MaterialFactoryNew())
    m.set_editor_property("material_domain", unreal.MaterialDomain.MD_UI)
    m.set_editor_property("blend_mode", unreal.BlendMode.BLEND_TRANSLUCENT)
    cu = ex(m, unreal.MaterialExpressionCustom, -600, 0)
    cu.set_editor_property("code", HLSL)
    cu.set_editor_property("output_type", unreal.CustomMaterialOutputType.CMOT_FLOAT4)
    cu.set_editor_property("description", "CCUIPlate")
    wires = [("UV", ex(m, unreal.MaterialExpressionTextureCoordinate, -1100, -200))]
    y = -100
    for nm, dv in SCALARS:
        p = ex(m, unreal.MaterialExpressionScalarParameter, -1100, y)
        p.set_editor_property("parameter_name", nm)
        p.set_editor_property("default_value", float(dv))
        wires.append((nm, p))
        y += 90
    vec_nodes = []
    for nm, dv in VECTORS:
        p = ex(m, unreal.MaterialExpressionVectorParameter, -1100, y)
        p.set_editor_property("parameter_name", nm)
        p.set_editor_property("default_value", unreal.LinearColor(*dv))
        # ベクトルの値は RGB の口と A の口が別 = 4 成分へまとめ直す（Append）
        ap = ex(m, unreal.MaterialExpressionAppendVector, -850, y)
        if not mel.connect_material_expressions(p, "", ap, "A") or not mel.connect_material_expressions(p, "A", ap, "B"):
            raise RuntimeError(f"🔴 {nm}: RGB と A をまとめられない")
        wires.append((nm, ap))
        y += 200
    ins = []
    for nm, _e in wires:
        ci = unreal.CustomInput()
        ci.set_editor_property("input_name", nm)
        ins.append(ci)
    cu.set_editor_property("inputs", ins)
    for nm, e in wires:
        if not mel.connect_material_expressions(e, "", cu, nm):
            raise RuntimeError(f"🔴 入力 {nm} がつながらない")
    rgb = ex(m, unreal.MaterialExpressionComponentMask, -300, -40)
    rgb.set_editor_property("r", True); rgb.set_editor_property("g", True); rgb.set_editor_property("b", True); rgb.set_editor_property("a", False)
    al = ex(m, unreal.MaterialExpressionComponentMask, -300, 80)
    al.set_editor_property("r", False); al.set_editor_property("g", False); al.set_editor_property("b", False); al.set_editor_property("a", True)
    if not mel.connect_material_expressions(cu, "", rgb, "") or not mel.connect_material_expressions(cu, "", al, ""):
        raise RuntimeError("🔴 出力の取り出しがつながらない")
    if not mel.connect_material_property(rgb, "", unreal.MaterialProperty.MP_EMISSIVE_COLOR):
        raise RuntimeError("🔴 色の出力がつながらない")
    if not mel.connect_material_property(al, "", unreal.MaterialProperty.MP_OPACITY):
        raise RuntimeError("🔴 不透明度の出力がつながらない")
    mel.recompile_material(m)
    if not eal.save_asset(path):
        raise RuntimeError("🔴 保存できない")
    unreal.log_warning(f"=== 23_build_cc_ui {VER} END（正常終了・保存済み・{path}）===")


main()
