"""
25_import_cc_ui_parts — CORE CONQUEST の HUD の部品（Ric が置いた UI の絵・docs/94）を取り込み、部品を描く材を 2 つ作る（β P2・2026-11-23）。

入力 = assets/ui/core_conquest/_game/T_CC_*.png + parts.json（tools/ui/xgear_ui_prep.py の生成物 = 原本を切って縮めた物）
作る物（/Game/XGear/UI/CC・git には入れない）:
  T_CC_<ID> … テクスチャ。sRGB・BC7・UI の組・流さない（never stream）・端は clamp。正方形（2 の累乗）= ミップあり / 9 スライスの枠と帯 = ミップなし
  M_CC_UI_Icon  … 紋章・印: 明るさからチームの色を付ける（暗い〜中 = チームの色 × 明るさ・明るい所 = 白 = 光の芯を残す）。掛け算でない（シアンの絵 × 赤 = 黒く濁る）
  M_CC_UI_Skill … スキルの枠: 暗い藍の板 + 絵（枠の穴の内・絵ごとの背景の板の形のばらつきを穴の外へ出す）+ 再使用の扇（残りの側を暗く・境に細い光）
                  + 枠 U51 + 使える光（枠の外側のぼかし = 枠のアルファを読む）+ 光の走り（奥の手 = 虹）
🔴 content 22 の決まり: 在る資産を同じ名前で建て直して保存すると UE が落ちる = 中身が同じなら触らない（元の絵のハッシュを資産の印に持つ）・違えば先に消す。
🔴 0 件の ✅ を出さない: 部品が 1 枚も無い・材が作れない = 例外で落とす。
🔴 v2（Ric 2026-11-24 = 古い枠と紋章の撤廃）: parts.json に無い部品のテクスチャ（T_CC_U<番号>[_<枝>]）を /Game/XGear/UI/CC から消す = 名指しで印字。
   材（M_CC_*）と、ほかの道具が作る T_CC_（効果の絵ほか = この置き場の外）には触らない。消すのは材を作り直した後（材の既定の絵が消える物を指さない）
"""
import json
import os
import re
import unreal

VER = "v1"   # テクスチャの印（sha + VER）= 変えると全部を取り込み直す。消す工程は印を変えずに足した（スクリプトの版 = 下の SCRIPT_VER）
SCRIPT_VER = "v5"   # v3（Ric 2026-11-25）: ガラスの板の材 M_CC_UI_Glass / 🔴 v4（Ric 2026-12-14・HUD4）: すりガラスの材 M_CC_UI_Glass4・M_CC_UI_Glass4P
REPO = r"C:\Users\佐藤　陸\prismfall\prismfall"
SRC = os.path.join(REPO, "assets", "ui", "core_conquest", "_game")
DST = "/Game/XGear/UI/CC"

at = unreal.AssetToolsHelpers.get_asset_tools()
mel = unreal.MaterialEditingLibrary
eal = unreal.EditorAssetLibrary
TAG = "XGearSrcSha"
MTAG = "XGearMatVer"

ICON_HLSL = """
float4 t = Texture2DSample(Tex, TexSampler, UV);
float l = dot(t.rgb, float3(0.30, 0.55, 0.15));
float3 tc = TeamCol.rgb * saturate(l * 1.7);
float hi = saturate((l - 0.62) / 0.38);
tc = lerp(tc, float3(1.0, 1.0, 1.0), hi);
float3 c = lerp(t.rgb, tc, TintK) * Bright;
c = lerp(c, TeamCol.rgb, Sil);
return float4(c, t.a * TeamCol.a);
"""

# 🔴 見え 6（Ric 2026-11-25・docs/94 §2.8 の追記 2 の決まり 1）: ガラスの板 = 縁と光は明るいまま、板の中だけを透かす。
#    絵の明るさ（線形の輝度）が L0 より暗い所 = 板の中（不透明度 × InK）/ L1 より明るい所 = 縁の線・光の点・反射の筋（不透明度そのまま）。
#    絵の藍の中 = 輝度 0.04・チームの色の面（U81 の青 0.08・赤 0.04）・縁の線 0.6 以上 → L0 0.10・L1 0.40
GLASS_HLSL = """
float4 t = Texture2DSample(Tex, TexSampler, UV);
float l = dot(t.rgb, float3(0.30, 0.55, 0.15));
float e = smoothstep(L0, L1, l);
float a = t.a * lerp(InK, 1.0, e) * Alpha;
return float4(t.rgb * Bright, a);
"""

# 🔴 HUD4（Ric 2026-12-14・docs/94 §2.15・hud4/README.txt）: すりガラス = 下から 景色 → 板の形の所にすりガラス（暗い色 DarkK・白の混ぜ WhiteK・斜めの反射 ReflK）→ 上の縁の照り（GlintK）。
#    重ねは「上に置く」を下から順に（色 × 不透明度の和）= 出す色 = 和 ÷ 不透明度・出す不透明度 = 不透明度 × Alpha（Slate の半透明の混ぜ = 1 回）
GLASS4_CORE = """
float m = Texture2DSample(Mask, MaskSampler, UV).a;
float g = saturate(Texture2DSample(Glint, GlintSampler, UV).a * GlintK);
float a1 = saturate(DarkK * m);
P = DarkCol.rgb * a1 + P * (1.0 - a1); A = a1 + A * (1.0 - a1);
float a2 = saturate(WhiteK * m);
P = float3(1.0, 1.0, 1.0) * a2 + P * (1.0 - a2); A = a2 + A * (1.0 - a2);
float d = UV.x * Diag.x + UV.y * Diag.y;
float band = saturate(1.0 - abs(d - Diag.z) / max(Diag.w, 0.001));
float a3 = saturate(ReflK * band * m);
P = float3(1.0, 1.0, 1.0) * a3 + P * (1.0 - a3); A = a3 + A * (1.0 - a3);
P = float3(1.0, 1.0, 1.0) * g + P * (1.0 - g); A = g + A * (1.0 - g);
return float4(pow(max(P / max(A, 0.0001), 0.0), 2.2), saturate(A * Alpha));   // 🔴 重ねは画面の色の空間・出す時だけ線形へ（Slate が画面の色へ直す = README の下見と同じ重ね）
"""
GLASS4_HLSL = "float3 P = float3(0.0, 0.0, 0.0); float A = 0.0;" + GLASS4_CORE
# post buffer = 試合の画の写し（半分の解像度 = 写す時に 2 × 2 の平均）を、板の形の内だけ 7 × 7 の点で σ = BlurPx（画面の画素）のガウスにぼかして不透明に敷く
GLASS4P_HLSL = """
float3 P = float3(0.0, 0.0, 0.0); float A = 0.0;
float m0 = Texture2DSample(Mask, MaskSampler, UV).a;
[branch] if (m0 > 0.002)
{
    float3 acc = float3(0.0, 0.0, 0.0); float ws = 0.0;
    float2 st = InvScr.xy * (BlurPx * 0.6);
    [unroll] for (int j = -3; j <= 3; ++j)
    {
        [unroll] for (int i = -3; i <= 3; ++i)
        {
            float w = exp(-0.18 * (i * i + j * j));
            acc += Texture2DSampleLevel(Post, PostSampler, SUV + float2(i, j) * st, 0.0).rgb * w;
            ws += w;
        }
    }
    P = (acc / ws) * m0; A = m0;   // 🔴 写しの色 = 画面に出る色のまま（重ねも画面の色の空間・出す時に線形へ）
}
""" + GLASS4_CORE

# 🔴 HUD4 段 B（store_v1 の README）: 輪の満ち = 絵（白い輪）を 12 時から時計回りに Frac まで（継ぎ目は周の 0.4 % でぼかす）・色 Col（線形）
RADIAL_HLSL = """
float4 t = Texture2DSample(Tex, TexSampler, UV);
float2 d = UV - 0.5;
float f = frac(atan2(d.x, -d.y) * 0.15915494 + 1.0);
float m = (Frac >= 0.9995) ? 1.0 : saturate((Frac - f) * 250.0 + 0.5) * step(0.0005, Frac);
return float4(t.rgb * Col.rgb, t.a * Col.a * m);
"""

# 🔴 HUD4b 段 H（Ric 2026-12-15・docs/94 §2.20）: 地図 = 回す・寄せる・丸く切る（板の UV → 自機を中心に回して寄せた絵の UV）
MAPROT_HLSL = """
float2 d = UV - float2(0.5, 0.5);
float r = length(d);
float m = saturate((Rad - r) / max(fwidth(r), 1e-5) + 0.5);
float2 p = UV - float2(0.5, 0.5 + Off);
float c = cos(Ang), s = sin(Ang);
float2 q = float2(c * p.x - s * p.y, s * p.x + c * p.y) * Zoom + Ctr.xy;
float inq = step(0.0, q.x) * step(q.x, 1.0) * step(0.0, q.y) * step(q.y, 1.0);
float4 t = Texture2DSampleLevel(Tex, TexSampler, q, 0.0);
float la = t.a * Col.a * inq;
float ab = la + Bg.a * (1.0 - la);
float3 rgb = (t.rgb * Col.rgb * la + Bg.rgb * Bg.a * (1.0 - la)) / max(ab, 1e-4);
return float4(rgb, ab * m);
"""

SKILL_HLSL = """
float2 f = (UV - 0.5) * Pad + 0.5;
float inF = step(0.0, f.x) * step(f.x, 1.0) * step(0.0, f.y) * step(f.y, 1.0);
float hh = Hole.w - Hole.y;
float dl = f.x - Hole.x, dr = Hole.z - f.x, dt = f.y - Hole.y, db = Hole.w - f.y;
float drc = min(min(dl, dr), min(dt, db));
float dch = min(min((dl + dt) - HoleCh.x * hh, (dr + dt) - HoleCh.y * hh), min((dr + db) - HoleCh.z * hh, (dl + db) - HoleCh.w * hh)) * 0.70710678;
float dh = min(drc, dch);
float inH = saturate(dh / (fwidth(dh) + 1e-5) + 0.5);
float2 hc = float2(Hole.x + Hole.z, Hole.y + Hole.w) * 0.5;
float hs = max(Hole.z - Hole.x, Hole.w - Hole.y);
float2 auv = (f - hc) / hs / ArtZoom + 0.5;
float4 art = Texture2DSample(Art, ArtSampler, saturate(auv)) * HasArt;
float la = dot(art.rgb, float3(0.30, 0.55, 0.15));
float3 artc = lerp(art.rgb, float3(la, la, la) * 0.6, Dim) * (1.0 - 0.5 * Dim);
float3 col = lerp(PlateCol.rgb, artc, art.a);
float a = max(PlateCol.a, art.a) * inH;
float2 v = f - hc;
float ang = atan2(v.x, -v.y);
float fr = frac(ang / 6.2831853 + 1.0);
float cool = step(0.0005, CdK) * step(CdK, 0.9995);
float rem = step(CdK, fr) * cool;
float la2 = dot(col, float3(0.30, 0.55, 0.15));
col = lerp(col, float3(la2, la2, la2) * 0.18, rem * inH);          // 残りの側 = 暗く色を抜く（v4: 0.28 では暗い絵の上で扇が見えなかった = 批評 1 の役 C）
col += (1.0 - rem) * cool * inH * float3(0.05, 0.08, 0.12);         // 済んだ側 = 少し明るく（差を付ける）
float rr = length(v) / hs;
float edgeArc = abs(fr - CdK) * 6.2831853 * rr;
float lineK = saturate(1.0 - edgeArc / 0.035) * cool * inH * step(0.05, rr);
col += lineK * float3(0.85, 0.95, 1.0) * 1.2;
float4 fr4 = Texture2DSample(Frame, FrameSampler, saturate(f)) * inF;
float bo = 1.0 + Ready * 0.55 + Flash * 1.10 + Ult * 0.30;
float3 fc = fr4.rgb * bo * (1.0 - 0.45 * Dim);
fc = lerp(fc, fc * float3(1.15, 0.95, 0.40) + float3(0.30, 0.20, 0.0), Ult * 0.65);
col = lerp(col * inH, fc, fr4.a);
a = max(a, fr4.a);
float g = 0.0;
[unroll] for (int k = 0; k < 8; ++k)
{
    float t = k * 0.78539816;
    float2 o = float2(cos(t), sin(t));
    g += Texture2DSampleLevel(Frame, FrameSampler, saturate(f + o * 0.045), 2.0).a;
    g += Texture2DSampleLevel(Frame, FrameSampler, saturate(f + o * 0.09), 3.0).a * 0.55;
}
g = saturate(g / 5.0) * (1.0 - fr4.a);
float gk = saturate(Ready * 0.85 + Flash * 1.0 + Ult * 0.95);
float3 gc = lerp(GlowCol.rgb, float3(1.0, 0.80, 0.30), Ult);
float gA = g * gk * GlowCol.a;
col = lerp(gc, col, smoothstep(0.0, 0.25, a));   // 光は板と枠の外だけ・明るい色のまま薄く（暗い色で重ねると明るい背景でかえって暗くなる = v1 / 板の上にも 8% 混ぜると線形の色では大きく灰色に浮く = v2）
a = max(a, gA);
float sw = saturate(1.0 - abs((f.x + (f.y - 0.5) * 0.35) - Sweep) / 0.10) * step(0.0, Sweep);
float3 rb = 0.5 + 0.5 * cos(6.2831853 * (f.x * 1.2 + float3(0.0, 0.33, 0.67)));
float3 swc = lerp(float3(1.0, 1.0, 1.0), rb * 1.3, Ult);
col += swc * sw * 0.65 * max(fr4.a, inH * 0.45);
return float4(col, saturate(a));
"""


def ex(m, cls, x, y):
    e = mel.create_material_expression(m, cls, x, y)
    if e is None:
        raise RuntimeError(f"🔴 式を作れない: {cls}")
    return e


def tex_size(tex, path):
    """テクスチャの大きさ。🔴 editor はテクスチャを裏でコンパイルする = 読み込んだ直後の blueprint_get_size_x は仮の絵（32 四方）を返す
       （2 回目の実行 = 取り込みを飛ばした回に 256 が 32 と読めて止まった・imported_size も読めなかった）
       → 資産の登録簿の札 Dimensions（「256x256」= 元の絵の大きさ・コンパイルの状態によらない）を先に読む"""
    try:
        ad = eal.find_asset_data(path)
        v = ad.get_tag_value("Dimensions") if ad else None
        if isinstance(v, tuple):
            v = v[-1]
        if v and "x" in str(v):
            a, b = str(v).lower().split("x")[:2]
            return int(float(a)), int(float(b)), "Dimensions"
    except Exception as e:  # noqa: BLE001
        unreal.log_warning(f"[CC-UI] Dimensions の札が読めない {path}: {e!r}")
    try:
        p = tex.get_editor_property("imported_size")
        if p is not None and p.x > 0 and p.y > 0:
            return int(p.x), int(p.y), "imported_size"
    except Exception:  # noqa: BLE001
        pass
    return tex.blueprint_get_size_x(), tex.blueprint_get_size_y(), "blueprint_get_size"


def import_textures(man):
    if not eal.does_directory_exist(DST):
        eal.make_directory(DST)
    n_imp = n_keep = n_px = 0
    mem = 0.0
    for p in man["parts"]:
        pot = bool(p.get("pot"))
        for f in p["files"]:
            name, sha = f["name"], f["sha"]
            path = f"{DST}/{name}"
            png = os.path.join(SRC, name + "." + f.get("ext", "png"))   # 🔴 2026-11-24: タイトルの背景は JPEG（写真）
            if not os.path.exists(png):
                raise RuntimeError(f"🔴 生成物が無い: {png}（tools/ui/xgear_ui_prep.py を先に）")
            tex = eal.load_asset(path) if eal.does_asset_exist(path) else None
            if tex and eal.get_metadata_tag(tex, TAG) == sha + VER:
                n_keep += 1
            else:
                if tex:
                    eal.delete_asset(path)   # 🔴 違えば先に消す（同じ名前で建て直さない）
                task = unreal.AssetImportTask()
                task.filename = png
                task.destination_path = DST
                task.destination_name = name
                task.automated = True
                task.save = False
                task.replace_existing = False
                at.import_asset_tasks([task])
                tex = eal.load_asset(path)
                if not tex:
                    raise RuntimeError(f"🔴 取り込めない: {png}")
                tex.set_editor_property("srgb", True)
                tex.set_editor_property("compression_settings", unreal.TextureCompressionSettings.TC_BC7)
                tex.set_editor_property("lod_group", unreal.TextureGroup.TEXTUREGROUP_UI)
                tex.set_editor_property("mip_gen_settings", unreal.TextureMipGenSettings.TMGS_SIMPLE_AVERAGE if pot else unreal.TextureMipGenSettings.TMGS_NO_MIPMAPS)
                tex.set_editor_property("never_stream", True)
                tex.set_editor_property("address_x", unreal.TextureAddress.TA_CLAMP)
                tex.set_editor_property("address_y", unreal.TextureAddress.TA_CLAMP)
                eal.set_metadata_tag(tex, TAG, sha + VER)
                if not eal.save_loaded_asset(tex):
                    raise RuntimeError(f"🔴 保存できない: {path}")
                n_imp += 1
            sx, sy, how = tex_size(tex, path)
            if (sx, sy) != (f["w"], f["h"]):
                raise RuntimeError(f"🔴 大きさが違う: {path} = {sx}x{sy}（{how}・生成物 {f['w']}x{f['h']}）")
            n_px += sx * sy
            mem += sx * sy * (4.0 / 3.0 if pot else 1.0)   # BC7 = 1 バイト / 画素・ミップ 4/3
    unreal.log_warning(f"[CC-UI] 部品のテクスチャ {n_imp + n_keep} 枚（取り込んだ {n_imp}・前と同じで触らなかった {n_keep}）・画素 計 {n_px / 1e6:.2f} M・GPU の見積もり（BC7・ミップ込み）{mem / 1048576.0:.2f} MB")
    if n_imp + n_keep == 0:
        raise RuntimeError("🔴 部品が 1 枚も無い")
    return n_imp


def make_material(name, hlsl, scalars, vectors, textures, mver, extra=None):
    path = f"{DST}/{name}"
    if eal.does_asset_exist(path):
        old = eal.load_asset(path)
        if old and eal.get_metadata_tag(old, MTAG) == mver:
            unreal.log_warning(f"[CC-UI] {name} は同じ版（{mver}）= 触らない")
            return False
        eal.delete_asset(path)
    m = at.create_asset(name, DST, unreal.Material, unreal.MaterialFactoryNew())
    m.set_editor_property("material_domain", unreal.MaterialDomain.MD_UI)
    m.set_editor_property("blend_mode", unreal.BlendMode.BLEND_TRANSLUCENT)
    cu = ex(m, unreal.MaterialExpressionCustom, -600, 0)
    cu.set_editor_property("code", hlsl)
    cu.set_editor_property("output_type", unreal.CustomMaterialOutputType.CMOT_FLOAT4)
    cu.set_editor_property("description", name)
    wires = [("UV", ex(m, unreal.MaterialExpressionTextureCoordinate, -1200, -300))]
    y = -200
    for nm, dv in scalars:
        p = ex(m, unreal.MaterialExpressionScalarParameter, -1200, y)
        p.set_editor_property("parameter_name", nm)
        p.set_editor_property("default_value", float(dv))
        wires.append((nm, p))
        y += 90
    for nm, dv in vectors:
        p = ex(m, unreal.MaterialExpressionVectorParameter, -1200, y)
        p.set_editor_property("parameter_name", nm)
        p.set_editor_property("default_value", unreal.LinearColor(*dv))
        ap = ex(m, unreal.MaterialExpressionAppendVector, -950, y)
        if not mel.connect_material_expressions(p, "", ap, "A") or not mel.connect_material_expressions(p, "A", ap, "B"):
            raise RuntimeError(f"🔴 {name}.{nm}: RGB と A をまとめられない")
        wires.append((nm, ap))
        y += 200
    for tx in textures:
        nm, tex_path = tx[0], tx[1]
        p = ex(m, unreal.MaterialExpressionTextureObjectParameter, -1200, y)
        p.set_editor_property("parameter_name", nm)
        t = eal.load_asset(tex_path)
        if not t:
            raise RuntimeError(f"🔴 {name}.{nm}: 既定のテクスチャが無い {tex_path}")
        p.set_editor_property("texture", t)
        p.set_editor_property("sampler_type", tx[2] if len(tx) > 2 else unreal.MaterialSamplerType.SAMPLERTYPE_COLOR)
        wires.append((nm, p))
        y += 200
    outs = {}
    for (nm, cls, out) in (extra or []):
        e = ex(m, cls, -1200, y)
        wires.append((nm, e))
        outs[nm] = out
        y += 120
    ins = []
    for nm, _e in wires:
        ci = unreal.CustomInput()
        ci.set_editor_property("input_name", nm)
        ins.append(ci)
    cu.set_editor_property("inputs", ins)
    for nm, e in wires:
        if not mel.connect_material_expressions(e, outs.get(nm, "") if extra else "", cu, nm):
            raise RuntimeError(f"🔴 {name}: 入力 {nm} がつながらない")
    rgb = ex(m, unreal.MaterialExpressionComponentMask, -300, -40)
    rgb.set_editor_property("r", True); rgb.set_editor_property("g", True); rgb.set_editor_property("b", True); rgb.set_editor_property("a", False)
    al = ex(m, unreal.MaterialExpressionComponentMask, -300, 80)
    al.set_editor_property("r", False); al.set_editor_property("g", False); al.set_editor_property("b", False); al.set_editor_property("a", True)
    if not mel.connect_material_expressions(cu, "", rgb, "") or not mel.connect_material_expressions(cu, "", al, ""):
        raise RuntimeError(f"🔴 {name}: 出力の取り出しがつながらない")
    if not mel.connect_material_property(rgb, "", unreal.MaterialProperty.MP_EMISSIVE_COLOR):
        raise RuntimeError(f"🔴 {name}: 色の出力がつながらない")
    if not mel.connect_material_property(al, "", unreal.MaterialProperty.MP_OPACITY):
        raise RuntimeError(f"🔴 {name}: 不透明度の出力がつながらない")
    mel.recompile_material(m)
    eal.set_metadata_tag(m, MTAG, mver)
    if not eal.save_asset(path):
        raise RuntimeError(f"🔴 {name}: 保存できない")
    unreal.log_warning(f"[CC-UI] {name} を作った（{mver}）")
    return True


PART_RE = re.compile(r"^T_CC_U\d\d(_\w+)?$")


def delete_orphans(man):
    """parts.json に無い部品のテクスチャを消す（撤廃した部品の取り込み）。名指しで印字・消せない = 例外で落とす（黙って残さない）"""
    want = {f["name"] for p in man["parts"] for f in p["files"]}
    gone, kept = [], 0
    for path in sorted(eal.list_assets(DST, recursive=False, include_folder=False)):
        name = path.split("/")[-1].split(".")[0]
        if not PART_RE.match(name):
            continue
        if name in want:
            kept += 1
            continue
        full = f"{DST}/{name}"
        if not eal.delete_asset(full):
            raise RuntimeError(f"🔴 消せない: {full}")
        gone.append(name)
    unreal.log_warning(f"[CC-UI] 表から外れた部品のテクスチャを消した: {' '.join(gone) if gone else 'なし（0 枚）'} ｜ 残した部品 {kept} 枚")
    return gone


def main():
    unreal.log_warning(f"=== 25_import_cc_ui_parts {SCRIPT_VER} START ===")
    man_p = os.path.join(SRC, "parts.json")
    if not os.path.exists(man_p):
        raise RuntimeError(f"🔴 parts.json が無い: {man_p}（tools/ui/xgear_ui_prep.py を先に）")
    man = json.load(open(man_p, encoding="utf-8"))
    import_textures(man)
    hole = next((p["hole"] for p in man["parts"] if p["id"] == "U51"), None)
    if not hole:
        raise RuntimeError("🔴 スキルの枠 U51 の穴の測りが parts.json に無い")
    hb, hc = hole["box"], hole["chamfer"]
    make_material("M_CC_UI_Icon", ICON_HLSL,
                  [("TintK", 1.0), ("Bright", 1.0), ("Sil", 0.0)],
                  [("TeamCol", (0.45, 0.75, 1.0, 1.0))],
                  [("Tex", f"{DST}/T_CC_U62")], "icon-v2")
    make_material("M_CC_UI_Skill", SKILL_HLSL,
                  [("HasArt", 1.0), ("CdK", 0.0), ("Ready", 1.0), ("Flash", 0.0), ("Dim", 0.0), ("Sweep", -1.0), ("Ult", 0.0), ("ArtZoom", 1.18), ("Pad", 1.22)],
                  [("PlateCol", (0.010, 0.016, 0.060, 0.92)), ("GlowCol", (0.80, 0.93, 1.0, 1.0)),
                   ("Hole", (hb[0], hb[1], hb[2], hb[3])), ("HoleCh", (hc[0], hc[1], hc[2], hc[3]))],
                  [("Art", f"{DST}/T_CC_U21"), ("Frame", f"{DST}/T_CC_U51")], "skill-v5-%s" % (",".join("%.4f" % v for v in hb + hc)))
    # 🔴 見え 6: ガラスの板の材（板が 1 枚でも在れば作る。無い = 作らない = HUD は見え 5 の板で描く）
    glass = [p for p in man["parts"] if p.get("kind") in ("glass", "glass5")]
    if glass:
        make_material("M_CC_UI_Glass", GLASS_HLSL,
                      [("InK", 0.40), ("Bright", 1.0), ("Alpha", 1.0), ("L0", 0.10), ("L1", 0.40)],
                      [],
                      [("Tex", f"{DST}/{glass[0]['files'][0]['name']}")], "glass-v1")
        unreal.log_warning(f"[CC-UI] ガラスの板 {len(glass)} 種（{' '.join(p['id'] for p in glass)}）")
    else:
        unreal.log_warning("[CC-UI] ガラスの板が 1 枚も無い（frame/new_frame/）= M_CC_UI_Glass は作らない")
    # 🔴 HUD4（Ric 2026-12-14）: すりガラスの材 2 つ（部品 T_CC_H4_* が在る時だけ）
    h4 = [p for p in man["parts"] if p["id"].startswith("H4_") and p["id"].endswith("_mask")]
    if h4:
        g4_s = [("WhiteK", 0.06), ("DarkK", 0.18), ("GlintK", 0.55), ("ReflK", 0.05), ("Alpha", 1.0)]
        g4_v = [("DarkCol", (0.039, 0.055, 0.086, 1.0)), ("Diag", (0.75, 0.45, 0.42, 0.10))]
        g4_t = [("Mask", f"{DST}/T_CC_H4_player_panel_mask"), ("Glint", f"{DST}/T_CC_H4_player_panel_glint")]
        make_material("M_CC_UI_Glass4", GLASS4_HLSL, g4_s, g4_v, g4_t, "glass4-v2")
        make_material("M_CC_UI_Glass4P", GLASS4P_HLSL, g4_s + [("BlurPx", 6.9)], g4_v + [("InvScr", (1.0 / 1920.0, 1.0 / 1080.0, 0.0, 0.0))],
                      g4_t + [("Post", "/Engine/EngineResources/SlatePost0_RT", unreal.MaterialSamplerType.SAMPLERTYPE_LINEAR_COLOR)], "glass4p-v3",
                      extra=[("SUV", unreal.MaterialExpressionScreenPosition, "ViewportUV")])
        unreal.log_warning(f"[CC-UI] HUD4 のすりガラスの材 2 つ（板の形 {len(h4)} 枚）")
        mp = [p for p in man["parts"] if p["id"] == "H4MP_map_halo_b"]
        if mp:
            make_material("M_CC_UI_MapRot", MAPROT_HLSL, [("Rad", 0.5), ("Off", 0.15), ("Ang", 0.0), ("Zoom", 0.5)], [("Col", (1.0, 1.0, 1.0, 1.0)), ("Ctr", (0.5, 0.5, 0.0, 0.0)), ("Bg", (0.012, 0.016, 0.028, 0.50))],
                          [("Tex", f"{DST}/T_CC_H4MP_map_halo_b")], "maprot-v2")
        else:
            unreal.log_warning("[CC-UI] 地図の絵（H4MP_map_halo_b）が無い = M_CC_UI_MapRot は作らない")
        ring = [p for p in man["parts"] if p["id"] == "H4S_store_hold_ring_fill"]
        if ring:
            make_material("M_CC_UI_Radial", RADIAL_HLSL, [("Frac", 0.6)], [("Col", (1.0, 1.0, 1.0, 1.0))], [("Tex", f"{DST}/T_CC_H4S_store_hold_ring_fill")], "radial-v1")
        else:
            unreal.log_warning("[CC-UI] 長押しの輪の絵（H4S_store_hold_ring_fill）が無い = M_CC_UI_Radial は作らない")
    else:
        unreal.log_warning("[CC-UI] HUD4 の部品が無い = すりガラスの材は作らない（HUD3 のまま）")
    delete_orphans(man)
    unreal.log_warning(f"=== 25_import_cc_ui_parts {SCRIPT_VER} END（正常終了・保存済み）===")


main()
