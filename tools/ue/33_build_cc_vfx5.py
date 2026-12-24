"""
33_build_cc_vfx5 — VFX の磨き込み（docs/96 §6.16・Rb 2026-12-23）の新しい絵・網・材（名前の頭 X5）を建てる。

作る物（全部 /Game/XGear/VFX2・git には入れない = 毎回ここから作る）:
  T_X2_X5…（絵 7 枚）・SM_X2_X5…（網 17 個）・M_X2_X5…_<A|F|N>（材）
  絵と網 = 外の Python（numpy）の tools/vfx/x5_build.py が C:\\xgear_tools\\vfx_x2\\x5 へ描いた物を取り込む（鍵と sha で確かめる）
  材の式 = tools/vfx/x5_shaders.py（下見 = tools/vfx/x5_look.py が同じ表を描く）
🔴 段 30 とは別の段 = 今ある材・網・効果を 1 つも作り直さない（段 30 の全部の建て直しは約 28 分）。ノードの繋ぎ方の関数だけを段 30 の台本から借りる（実行の行は走らせない）。
環境の口（一部だけ作る）: XG_X5_TEX / XG_X5_MESHES / XG_X5_MATS = 名前,名前。どれか 1 つでも在れば、名指しの無い種類は作らない。
🔴 0 件の ✅ を出さない: 1 つでも作れなければ例外で落とす。
"""
import array
import ast
import json
import os
import runpy
import subprocess

import unreal

REPO = r"C:\Users\佐藤　陸\prismfall\prismfall"
VFXDIR = os.environ.get("XG_X5_SRC", REPO + r"\tools\vfx")
OUT = r"C:\xgear_tools\vfx_x2\x5"
SRC30 = REPO + r"\tools\ue\30_build_cc_vfx2.py"

# 段 30 の台本から、取り込みの行・関数・定数だけを借りる（最後の「main() を走らせる行」は入れない）
_tree = ast.parse(open(SRC30, encoding="utf-8").read())
_keep = [n for n in _tree.body if isinstance(n, (ast.Import, ast.ImportFrom, ast.FunctionDef, ast.Assign))]
G = {"__name__": "cc_vfx2_borrowed"}
exec(compile(ast.Module(body=_keep, type_ignores=[]), "30_build_cc_vfx2.py", "exec"), G)
ex, link, custom, mask, new_mat, near_fade, mpc_scalar = (G[k] for k in ("ex", "link", "custom", "mask", "new_mat", "near_fade", "mpc_scalar"))
_input30 = G["x2_input"]
DIR = G["DIR"]
mel, eal, at = G["mel"], G["eal"], G["at"]

X5S = runpy.run_path(VFXDIR + r"\x5_shaders.py")

# 絵: 名前 → (U を繰り返す, V を繰り返す)
X5_TEX = {"X5Flat": (False, False), "X5MacA": (False, False), "X5MacB": (False, False), "X5Ctr": (False, False), "X5SlA": (True, True), "X5SlB": (True, True), "X5Crk": (True, True), "X5Fct": (True, True), "X5Frs": (True, True), "X5WlR": (False, False), "X5Rnd": (True, True), "X5Sws": (True, True)}
X5_RAW = {"X5Rnd"}   # 数の表として読む絵 = 圧縮しない・段を作らない


STAGE = {"vs": False}   # 押し出しの式（頂点の段）を組み立てている間だけ True


def x5_input(m, nm, x, y, d, team, name):
    """段 30 に無い入力だけ足す: Exk = 露出に合わせた倍率（材の表 ExpK）/ Lp = 押し出す前の網の中の位置（段 30 の PreSkinnedPosition は頂点の段でしか読めない = 画素の段は LocalPosition）"""
    if nm == "Exk":
        return mpc_scalar(m, "ExpK", x, y)
    if nm == "Lp" and not STAGE["vs"]:
        lp = ex(m, unreal.MaterialExpressionLocalPosition, x, y)
        lp.set_editor_property("included_offsets", unreal.PositionIncludedOffsets.EXCLUDE_OFFSETS)
        lp.set_editor_property("local_origin", unreal.LocalPositionOrigin.INSTANCE)
        return lp
    if STAGE["vs"] and nm in d.get("prev", ("P0",)):
        # 押し出しの時刻 = 前のコマの分も渡す（動く頂点の「動きの向き」が正しく出て、残像でぼけない）
        cur = _input30(m, nm, x - 460, y, d, team, name)
        dt = ex(m, unreal.MaterialExpressionDeltaTime, x - 460, y + 70)
        sb = ex(m, unreal.MaterialExpressionSubtract, x - 260, y + 40)
        link(cur, "", sb, "A", name); link(dt, "", sb, "B", name)
        sw = ex(m, unreal.MaterialExpressionPreviousFrameSwitch, x, y)
        link(cur, "", sw, "Current Frame", name); link(sb, "", sw, "Previous Frame", name)
        return sw
    return _input30(m, nm, x, y, d, team, name)


G["x2_input"] = x5_input   # x2_custom（借りた関数）が呼ぶ口を差し替える


def run_build():
    """外の Python で絵と網を作る（省ける物は省く = 道具が鍵と sha で決めて、省いた組を必ず 1 行書く）"""
    r = subprocess.run(["py", "-3", "-X", "utf8", VFXDIR + r"\x5_build.py", OUT], capture_output=True, text=True, encoding="utf-8", errors="replace")
    for ln in (r.stdout or "").splitlines():
        unreal.log_warning(f"[CC-VFX5] {ln[:260]}")
    if r.returncode != 0:
        raise RuntimeError(f"🔴 X5 の絵と網を作れない（x5_build.py rc={r.returncode}）: {(r.stdout or '')[-300:]} {(r.stderr or '')[-900:]}")
    with open(OUT + r"\x5_manifest.json", encoding="utf-8") as fh:
        return json.load(fh)


def read_arr(path, tc):
    a = array.array(tc)
    with open(path, "rb") as fh:
        a.frombytes(fh.read())
    return a


def x5_textures(names):
    tasks = []
    for nm in names:
        fn = OUT + "\\T_X2_" + nm + ".png"
        if not os.path.exists(fn):
            raise RuntimeError(f"🔴 絵が無い: {fn}")
        t = unreal.AssetImportTask()
        t.set_editor_property("filename", fn)
        t.set_editor_property("destination_path", DIR)
        t.set_editor_property("destination_name", "T_X2_" + nm)
        t.set_editor_property("automated", True)
        t.set_editor_property("replace_existing", True)
        t.set_editor_property("save", False)
        tasks.append(t)
    at.import_asset_tasks(tasks)
    for nm in names:
        wu, wv = X5_TEX[nm]
        path = f"{DIR}/T_X2_{nm}"
        tex = eal.load_asset(path)
        if tex is None:
            raise RuntimeError(f"🔴 絵を取り込めない: {path}")
        tex.set_editor_property("srgb", False)
        tex.set_editor_property("compression_settings", unreal.TextureCompressionSettings.TC_VECTOR_DISPLACEMENTMAP if nm in X5_RAW else unreal.TextureCompressionSettings.TC_MASKS)
        if nm in X5_RAW:
            tex.set_editor_property("mip_gen_settings", unreal.TextureMipGenSettings.TMGS_NO_MIPMAPS)
        tex.set_editor_property("lod_group", unreal.TextureGroup.TEXTUREGROUP_WORLD)   # 床と壁の絵 = 斜めから見る = aniso で読む組（段 1d の学び）
        tex.set_editor_property("never_stream", True)
        tex.set_editor_property("address_x", unreal.TextureAddress.TA_WRAP if wu else unreal.TextureAddress.TA_CLAMP)
        tex.set_editor_property("address_y", unreal.TextureAddress.TA_WRAP if wv else unreal.TextureAddress.TA_CLAMP)
        if not eal.save_asset(path):
            raise RuntimeError(f"🔴 {path} を保存できない")
        unreal.log_warning(f"[CC-VFX5] 絵 T_X2_{nm}: {tex.blueprint_get_size_x()} × {tex.blueprint_get_size_y()}")
    return len(names)


NANV = ("X5Slab", "X5ChunkB", "X5ChunkS")   # Nanite の網 <名>Nv も建てる物（同じ頂点と三角）


def x5_meshes(names):
    for nm in names:
        v, t = read_arr(f"{OUT}\\{nm}.f32", "f"), read_arr(f"{OUT}\\{nm}.i32", "i")
        if len(v) % 18 or len(t) % 3 or not len(t):
            raise RuntimeError(f"🔴 {nm}: 数が合わない（頂点の数 {len(v)}・番号 {len(t)}）")
        line = unreal.XGearCCVfxBuild.build_mesh("SM_X2_" + nm, v.tolist(), t.tolist())
        unreal.log_warning(f"[CC-VFX5] {line}")
        if not line.startswith("✅"):
            raise RuntimeError(f"🔴 網を建てられない: {line}")
        if nm.endswith("Nn"):          # 影だけの軽い網（Nanite）: 建った面は控えの網の数なので、Nanite の中身が在る事だけを見る
            if "・Nanite" not in line:
                raise RuntimeError(f"🔴 {nm}: Nanite で建っていない: {line}")
        elif f"面 {len(t) // 3}（建った面 {len(t) // 3}）" not in line:
            raise RuntimeError(f"🔴 {nm}: 面の数が違う = 面積 0 の三角が捨てられた（渡した {len(t) // 3}）: {line}")
        if not eal.save_asset(f"{DIR}/SM_X2_{nm}"):
            raise RuntimeError(f"🔴 SM_X2_{nm} を保存できない")
        if nm in NANV:
            line = unreal.XGearCCVfxBuild.build_mesh(f"SM_X2_{nm}Nv", v.tolist(), t.tolist())
            unreal.log_warning(f"[CC-VFX5] {line}")
            if not line.startswith("✅") or "・Nanite" not in line:
                raise RuntimeError(f"🔴 {nm}Nv: Nanite で建っていない: {line}")
            if not eal.save_asset(f"{DIR}/SM_X2_{nm}Nv"):
                raise RuntimeError(f"🔴 SM_X2_{nm}Nv を保存できない")
    return len(names)


def con(node, pin, prop, name, what):
    if not mel.connect_material_property(node, pin, prop):
        raise RuntimeError(f"🔴 {name}: {what} がつながらない（{pin!r}）")


def vel_gate(m, al, name, th):
    """濃さの出口: 「動きの向き」を書く段だけ、濃さが VT を越える画素を 1・ほかを 0 にする（色を塗る段は濃さのまま）。
    薄い面ごしに見える機体や床まで向きを書くと、時間で重ねる縁の処理がそこの履歴を捨てて、奥の物が粗い粒に崩れる（2026-12-23 の撮り a8）"""
    vt = ex(m, unreal.MaterialExpressionScalarParameter, -700, 320); vt.set_editor_property("parameter_name", "VT"); vt.set_editor_property("default_value", float(th))
    cu = G["custom"](m, "#if defined(STEREO_MOTION_VECTORS)\nreturn Al > VT ? 1.0 : 0.0;\n#else\nreturn Al;\n#endif", unreal.CustomMaterialOutputType.CMOT_FLOAT1, ["Al", "VT"], -520, 260, "X5Vel")
    link(al, "", cu, "Al", name); link(vt, "", cu, "VT", name)
    return cu


FMDEF = "#define FMAP5(q) Texture2DSampleLevel(FMap, FMapSampler, (q) / 3000.0 + 0.5, 0.0)\n"
# 隣の画素の奥行き（o = ずらす画素・画面の右下が +）と、画面の右・上の向き、焦点の画素。式の中の名は下見（tools/vfx/x5_look.py の SD5）と同じ。使う材は SceneDepth の口 Sdp を持つ事
SDDEF = ("#define SDO5(o) CalcSceneDepth(clamp(SvPositionToBufferUV(Parameters.SvPosition) + (o) * View.BufferSizeAndInvSize.zw, View.BufferBilinearUVMinMax.xy, View.BufferBilinearUVMinMax.zw))\n"
         "#define VR5 ((float3)ResolvedView.ViewRight)\n#define VU5 ((float3)ResolvedView.ViewUp)\n#define FP5 (0.5 * ResolvedView.ViewSizeAndInvSize.x * ResolvedView.ViewToClip[0][0])\n")


# VELP5 = 「動きの向き」を書く段だけ 1（式の頭で、濃さだけの短い形を返して抜ける = 重い色の計算を 2 度しない）
VPDEF = "#if defined(STEREO_MOTION_VECTORS)\n#define VELP5 1\n#else\n#define VELP5 0\n#endif\n"


def x5_custom(m, d, team, name, code, inputs, out_type, x, y, desc, prelude):
    """段 30 の x2_custom と同じ + 床の地図の口 FMap（部品ごとに絵を差し替えられる = C++ が場ごとの地図を入れる。既定 = 平らな床）"""
    fm, sd, vp = "FMAP5(" in code, "SDO5(" in code, "VELP5" in code
    if not fm and not sd and not vp and not (X5_RAW & set(d.get("tex", []))):
        return G["x2_custom"](m, d, team, name, code, inputs, out_type, x, y, desc, prelude)
    if sd and "Sdp" not in inputs:
        raise RuntimeError(f"🔴 {name}: 隣の画素の奥行きを読む式に Sdp の口が無い")
    px = out_type == unreal.CustomMaterialOutputType.CMOT_FLOAT4
    names = list(inputs) + list(d.get("params", {})) + list(d.get("vparams", {})) + (list(d.get("tex", [])) if px else []) + (["FMap"] if fm else [])
    cu = G["custom"](m, (FMDEF if fm else "") + (SDDEF if sd else "") + (VPDEF if vp else "") + G["XS"]["PRELUDE"] + " " + prelude + " " + code, out_type, names, x, y, desc)
    yy = y - 400
    for nm in inputs:
        link(G["x2_input"](m, nm, x - 500, yy, d, team, name), "", cu, nm, name); yy += 110
    for nm, dv in d.get("params", {}).items():
        e = ex(m, unreal.MaterialExpressionScalarParameter, x - 500, yy); e.set_editor_property("parameter_name", nm); e.set_editor_property("default_value", float(dv))
        link(e, "", cu, nm, name); yy += 90
    for nm, dv in d.get("vparams", {}).items():
        e = ex(m, unreal.MaterialExpressionVectorParameter, x - 800, yy); e.set_editor_property("parameter_name", nm)
        e.set_editor_property("default_value", unreal.LinearColor(float(dv[0]), float(dv[1]), float(dv[2]), float(dv[3])))
        ap = ex(m, unreal.MaterialExpressionAppendVector, x - 500, yy)
        link(e, "", ap, "A", name); link(e, "A", ap, "B", name)
        link(ap, "", cu, nm, name); yy += 130
    for nm in ((list(d.get("tex", [])) if px else []) + (["FMap"] if fm else [])):
        tex = eal.load_asset(f"{DIR}/T_X2_{'X5Flat' if nm == 'FMap' else nm}")
        if tex is None:
            raise RuntimeError(f"🔴 {name}: 絵 T_X2_{'X5Flat' if nm == 'FMap' else nm} が無い")
        e = ex(m, unreal.MaterialExpressionTextureObjectParameter if nm == "FMap" else unreal.MaterialExpressionTextureObject, x - 500, yy)
        if nm == "FMap":
            e.set_editor_property("parameter_name", "FMap")
        e.set_editor_property("texture", tex)
        e.set_editor_property("sampler_type", unreal.MaterialSamplerType.SAMPLERTYPE_LINEAR_COLOR if nm in X5_RAW else unreal.MaterialSamplerType.SAMPLERTYPE_MASKS)
        link(e, "", cu, nm, name); yy += 130
    return cu


def make_x5(key, d, team):
    """材 1 つ。lit5 = 場面の光を受ける不透明（式の追加の出力 = 法線・粗さ・陰り・自分の光）/ raw = 式が場面の光まで決める（光を足す倍率を後から掛けない）"""
    name = f"M_X2_{key}_{team}"
    m, path = new_mat(name)
    lit5, opq, masked = bool(d.get("lit5")), bool(d.get("opaque")), bool(d.get("masked"))
    P = unreal.MaterialProperty
    m.set_editor_property("blend_mode", unreal.BlendMode.BLEND_MASKED if masked else (unreal.BlendMode.BLEND_OPAQUE if (lit5 or opq) else unreal.BlendMode.BLEND_TRANSLUCENT))
    m.set_editor_property("shading_model", unreal.MaterialShadingModel.MSM_DEFAULT_LIT if lit5 else unreal.MaterialShadingModel.MSM_UNLIT)
    m.set_editor_property("two_sided", not bool(d.get("onesided")))
    if d.get("nodepth"):
        m.set_editor_property("disable_depth_test", True)
    if d.get("vel") and not lit5 and not opq and not masked:
        # 半透明にも「動きの向き」を書く（濃さがこの値を越える画素だけ）= 時間で重ねる縁の処理が、動く線を残像でぼかさない
        m.set_editor_property("output_translucent_velocity", True)
        m.set_editor_property("opacity_mask_clip_value", 0.5)
    if lit5:
        m.set_editor_property("tangent_space_normal", False)   # 式が世界の向きの法線を返す
    cu = x5_custom(m, d, team, name, d["code"], d["inputs"], unreal.CustomMaterialOutputType.CMOT_FLOAT4, -1100, 100, f"X5{key}", G["X2S"]["PRELUDE2"])
    outs = list(d.get("outs", []))
    if outs:
        ao = []
        for on, w in outs:
            co = unreal.CustomOutput()
            co.set_editor_property("output_name", on)
            co.set_editor_property("output_type", unreal.CustomMaterialOutputType.CMOT_FLOAT1 if w == 1 else unreal.CustomMaterialOutputType.CMOT_FLOAT3)
            ao.append(co)
        cu.set_editor_property("additional_outputs", ao)
    rgb = mask(m, cu, True, -700, 40, name)
    if lit5:
        con(rgb, "", P.MP_BASE_COLOR, name, "基の色")
        con(cu, "oNw", P.MP_NORMAL, name, "法線")
        con(cu, "oRo", P.MP_ROUGHNESS, name, "粗さ")
        con(cu, "oAo", P.MP_AMBIENT_OCCLUSION, name, "陰り")
        con(cu, "oEm", P.MP_EMISSIVE_COLOR, name, "自分の光")
        if masked:
            con(mask(m, cu, False, -700, 220, name), "", P.MP_OPACITY_MASK, name, "抜き")
    else:
        em = rgb if d.get("raw") else G["times_expk"](m, rgb, name)
        con(em, "", P.MP_EMISSIVE_COLOR, name, "発光")
        if not opq:
            nf = d.get("nf") or (70.0, 150.0)
            al = mask(m, cu, False, -700, 220, name)
            if d.get("fade"):      # 消える時の口（材の数 Fade・既定 1）
                fe = ex(m, unreal.MaterialExpressionScalarParameter, -900, 420); fe.set_editor_property("parameter_name", "Fade"); fe.set_editor_property("default_value", 1.0)
                mu = ex(m, unreal.MaterialExpressionMultiply, -640, 380); link(al, "", mu, "A", name); link(fe, "", mu, "B", name); al = mu
            if d.get("vel"):
                al = vel_gate(m, al, name, d["vel"])
            con(near_fade(m, al, name, near=float(nf[0]), span=float(nf[1])), "", P.MP_OPACITY, name, "不透明度")
    if d.get("wpo"):
        STAGE["vs"] = True
        wo = x5_custom(m, d, team, name, d["wpo"], d["wpo_inputs"], unreal.CustomMaterialOutputType.CMOT_FLOAT3, -1100, 1500, f"X5Wpo{key}", G["X2S"]["PRELUDE2_VS"])
        STAGE["vs"] = False
        tr = ex(m, unreal.MaterialExpressionTransform, -600, 1500)
        tr.set_editor_property("transform_source_type", unreal.MaterialVectorCoordTransformSource.TRANSFORMSOURCE_LOCAL)
        tr.set_editor_property("transform_type", unreal.MaterialVectorCoordTransform.TRANSFORM_WORLD)
        link(wo, "", tr, "", name)
        con(tr, "", P.MP_WORLD_POSITION_OFFSET, name, "押し出し")
    if d.get("usage") == "nanite" or d.get("nanite"):
        mel.set_material_usage(m, unreal.MaterialUsage.MATUSAGE_NANITE)
    if d.get("nanite"):      # 押し出しの上限 cm = 小さな塊ごとの囲みを広げる量（0 のままだと、押し上げた塊が「床の下に隠れている」と見なされて消える）
        m.set_editor_property("max_world_position_offset_displacement", float(d["nanite"]))
    mel.recompile_material(m)
    if not eal.save_asset(path):
        raise RuntimeError(f"🔴 {path} を保存できない")
    return path


def main():
    unreal.log_warning(f"=== 33_build_cc_vfx5 {X5S.get('VER', '?')} START ===")
    want = {k: [s for s in os.environ.get("XG_X5_" + k, "").split(",") if s.strip()] for k in ("TEX", "MESHES", "MATS")}
    some = any(want.values())
    if not eal.does_directory_exist(DIR):
        raise RuntimeError(f"🔴 {DIR} が無い（content の工程 30 を先に）")
    if not eal.does_asset_exist(f"{DIR}/T_X2_Noise"):
        raise RuntimeError("🔴 前からある絵 T_X2_Noise が無い（content の工程 30 を先に）")
    G["ensure_mpc"]()
    man = run_build()
    meshes = sorted(o[0] for g in man.values() for o in g["out"] if o[1].endswith(".f32") and ":" not in o[0])   # 帳面の行 = [名前, ファイル, sha256, 数]・「T:」= 絵・「Z:」= 杭の表
    if not meshes:
        raise RuntimeError("🔴 帳面 x5_manifest.json に網が 1 つも無い")
    for k, all_ in (("TEX", list(X5_TEX)), ("MESHES", meshes), ("MATS", list(X5S["MATS"]))):
        for n in want[k]:
            if n not in all_:
                raise RuntimeError(f"🔴 XG_X5_{k}: 名前が表に無い: {n}")
    n_t = x5_textures(want["TEX"] or ([] if some else list(X5_TEX)))
    n_m = x5_meshes(want["MESHES"] or ([] if some else meshes))
    raw = read_arr(OUT + r"\spk.f32", "f")
    n_s = len(raw) // (16 * 4)   # 杭 1 本 = 置き場 1 + 向き 1 + 面 14（どれも 4 つ組）
    if n_s < 100 or len(raw) != n_s * 16 * 4:
        raise RuntimeError(f"🔴 spk.f32 の数が合わない: {len(raw)}")
    row = [tuple(raw[i:i + 4]) for i in range(0, len(raw), 4)]
    spk = {"S": row[:n_s], "A": row[n_s:n_s * 2], "PL": row[n_s * 2:]}
    X5S["tables"](spk)
    mats = []
    for key in (want["MATS"] or ([] if some else list(X5S["MATS"]))):
        d = X5S["MATS"][key]
        for team in (("A", "F") if d.get("team") else ("N",)):
            mats.append(make_x5(key, d, team))
    unreal.log_warning(f"=== 33_build_cc_vfx5 {X5S.get('VER', '?')} END（正常終了・保存済み・絵 {n_t}・網 {n_m}・材 {len(mats)}{'・一部だけ' if some else ''}）===")


main()
