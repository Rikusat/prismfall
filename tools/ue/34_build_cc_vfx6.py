"""
34_build_cc_vfx6 — VFX の本作成・1 回目（docs/96 §6.25・Rb 2026-12-28）の新しい絵・網・材（名前の頭 X6）を建てる。

作る物（全部 /Game/XGear/VFX2・git には入れない = 毎回ここから作る）:
  T_X2_X6…（絵）・SM_X2_X6…（網）・M_X2_X6…_N（材）
  絵と網 = 外の Python（numpy）の tools/vfx/x6_build.py が C:\\xgear_tools\\vfx_x2\\x6 へ描いた物を取り込む（鍵と sha で確かめる）
  材の式 = tools/vfx/x6_shaders.py（下見 = tools/vfx/x6_look.py が同じ表を描く）
🔴 段 30・33 とは別の段 = 今ある材・網・効果を 1 つも作り直さない。ノードの繋ぎ方の関数だけを段 33（と、段 33 が借りる段 30）の台本から借りる。
🔴 省略の決まり（docs/52 §3 の 3 つの条件）: 資産 1 つごとに、元（式・数・絵と網のファイル・組み立ての台本）の指紋を資産の中の札（x6sha）に書く。
  次の回は ① 指紋を計算し直し ② 今の資産を実際に読み込んで中の札と比べ ③ 同じ時だけ省いて、省いた数を必ず書く。無理に全部作る = 環境の口 XG_X6_FORCE=1。
環境の口（一部だけ作る）: XG_X6_TEX / XG_X6_MESHES / XG_X6_MATS = 名前,名前。どれか 1 つでも在れば、名指しの無い種類は作らない。
🔴 0 件の ✅ を出さない: 1 つでも作れなければ例外で落とす。
"""
import ast
import hashlib
import json
import os
import runpy
import subprocess
import sys

import unreal

REPO = r"C:\Users\佐藤　陸\prismfall\prismfall"
VFXDIR = os.environ.get("XG_X6_SRC", REPO + r"\tools\vfx")
OUT = r"C:\xgear_tools\vfx_x2\x6"
UED = REPO + r"\tools\ue"
SRC33 = UED + r"\33_build_cc_vfx5.py"

# 段 33 の台本から関数と借り物だけを走らせる（最後の「main()」の行は入れない）
_tree = ast.parse(open(SRC33, encoding="utf-8").read())
_keep = [n for n in _tree.body if not (isinstance(n, ast.Expr) and isinstance(n.value, ast.Call) and getattr(n.value.func, "id", "") == "main")]
F = {"__name__": "cc_vfx5_borrowed"}
exec(compile(ast.Module(body=_keep, type_ignores=[]), "33_build_cc_vfx5.py", "exec"), F)
G = F["G"]
ex, link, custom, mask, near_fade, mpc_scalar = (G[k] for k in ("ex", "link", "custom", "mask", "near_fade", "mpc_scalar"))
con, vel_gate, STAGE, read_arr, VPDEF = (F[k] for k in ("con", "vel_gate", "STAGE", "read_arr", "VPDEF"))
DIR = G["DIR"]
mel, eal, at = G["mel"], G["eal"], G["at"]

sys.path.insert(0, VFXDIR)          # x6_shaders は x5_shaders を import する
X6S = runpy.run_path(VFXDIR + r"\x6_shaders.py")

# 絵: 名前 → (U を繰り返す, V を繰り返す, 圧縮しない)。もやの絵だけは圧縮しない（なめらかな濃淡が 4 画素の升に崩れる）
X6_TEX = {"X6Wsp": (True, True, False), "X6Mst": (True, True, True), "X6Flo": (True, True, False), "X6Crk": (False, False, False), "X6Veil": (True, True, False)}
TAG = "x6sha"


def fsha(p):
    h = hashlib.sha256()
    with open(p, "rb") as fh:
        for b in iter(lambda: fh.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def ksha(*parts):
    h = hashlib.sha256()
    for p in parts:
        h.update(str(p).encode("utf-8")); h.update(b"\0")
    return h.hexdigest()[:40]


BASE_MAT = ksha(*[fsha(p) for p in (UED + r"\34_build_cc_vfx6.py", SRC33, UED + r"\30_build_cc_vfx2.py", VFXDIR + r"\x1_shaders.py", VFXDIR + r"\x2_shaders.py")])
BASE_MESH = ksha(fsha(UED + r"\cpp_src\XGear\XGearCCVfxBuild.cpp"), "mesh-v1")
BASE_TEX = "tex-v1"
FORCE = os.environ.get("XG_X6_FORCE", "") == "1"
SKIP = {"絵": 0, "網": 0, "材": 0}


def same(path, key, kind):
    """今の資産を実際に読み込み、中の札が同じ時だけ真（在るだけ・時刻では省かない）"""
    if FORCE or not eal.does_asset_exist(path):
        return False
    a = eal.load_asset(path)
    if a is None or eal.get_metadata_tag(a, TAG) != key:
        return False
    SKIP[kind] += 1
    return True


def stamp(path, key):
    a = eal.load_asset(path)
    if a is None:
        raise RuntimeError(f"🔴 {path} を読み込めない（作った直後）")
    eal.set_metadata_tag(a, TAG, key)
    if not eal.save_asset(path, only_if_is_dirty=False):
        raise RuntimeError(f"🔴 {path} を保存できない")


def run_build():
    """外の Python で絵と網を作る（省ける物は省く = 道具が鍵と sha で決めて、省いた組を必ず 1 行書く）"""
    r = subprocess.run(["py", "-3", "-X", "utf8", VFXDIR + r"\x6_build.py", OUT], capture_output=True, text=True, encoding="utf-8", errors="replace")
    for ln in (r.stdout or "").splitlines():
        unreal.log_warning(f"[CC-VFX6] {ln[:260]}")
    if r.returncode != 0:
        raise RuntimeError(f"🔴 X6 の絵と網を作れない（x6_build.py rc={r.returncode}）: {(r.stdout or '')[-300:]} {(r.stderr or '')[-900:]}")
    with open(OUT + r"\x6_manifest.json", encoding="utf-8") as fh:
        return json.load(fh)


def x6_textures(names):
    todo = []
    for nm in names:
        fn = OUT + "\\T_X2_" + nm + ".png"
        if not os.path.exists(fn):
            raise RuntimeError(f"🔴 絵が無い: {fn}")
        key = ksha(BASE_TEX, fsha(fn), X6_TEX[nm])
        if not same(f"{DIR}/T_X2_{nm}", key, "絵"):
            todo.append((nm, fn, key))
    tasks = []
    for nm, fn, _ in todo:
        t = unreal.AssetImportTask()
        for k, v in dict(filename=fn, destination_path=DIR, destination_name="T_X2_" + nm, automated=True, replace_existing=True, save=False).items():
            t.set_editor_property(k, v)
        tasks.append(t)
    if tasks:
        at.import_asset_tasks(tasks)
    for nm, _, key in todo:
        wu, wv, raw = X6_TEX[nm]
        path = f"{DIR}/T_X2_{nm}"
        tex = eal.load_asset(path)
        if tex is None:
            raise RuntimeError(f"🔴 絵を取り込めない: {path}")
        tex.set_editor_property("srgb", False)
        tex.set_editor_property("compression_settings", unreal.TextureCompressionSettings.TC_VECTOR_DISPLACEMENTMAP if raw else unreal.TextureCompressionSettings.TC_BC7)
        tex.set_editor_property("lod_group", unreal.TextureGroup.TEXTUREGROUP_WORLD)
        tex.set_editor_property("never_stream", True)
        tex.set_editor_property("address_x", unreal.TextureAddress.TA_WRAP if wu else unreal.TextureAddress.TA_CLAMP)
        tex.set_editor_property("address_y", unreal.TextureAddress.TA_WRAP if wv else unreal.TextureAddress.TA_CLAMP)
        stamp(path, key)
        unreal.log_warning(f"[CC-VFX6] 絵 T_X2_{nm}: {tex.blueprint_get_size_x()} × {tex.blueprint_get_size_y()}{'・圧縮なし' if raw else '・BC7'}")
    return len(todo)


def x6_meshes(names):
    n = 0
    for nm in names:
        path = f"{DIR}/SM_X2_{nm}"
        key = ksha(BASE_MESH, fsha(f"{OUT}\\{nm}.f32"), fsha(f"{OUT}\\{nm}.i32"))
        if same(path, key, "網"):
            continue
        v, t = read_arr(f"{OUT}\\{nm}.f32", "f"), read_arr(f"{OUT}\\{nm}.i32", "i")
        if len(v) % 18 or len(t) % 3 or not len(t):
            raise RuntimeError(f"🔴 {nm}: 数が合わない（頂点の数 {len(v)}・番号 {len(t)}）")
        line = unreal.XGearCCVfxBuild.build_mesh("SM_X2_" + nm, v.tolist(), t.tolist())
        unreal.log_warning(f"[CC-VFX6] {line}")
        if not line.startswith("✅"):
            raise RuntimeError(f"🔴 網を建てられない: {line}")
        if f"面 {len(t) // 3}（建った面 {len(t) // 3}）" not in line:
            raise RuntimeError(f"🔴 {nm}: 面の数が違う = 面積 0 の三角が捨てられた（渡した {len(t) // 3}）: {line}")
        stamp(path, key)
        n += 1
    return n


# 背景の色（ほかの透ける物より前に写した画面）を o 画素（縦 1080 の画面で）ずらして読む。式の色には後で露出の倍率が掛かるので、先に割っておく
SCNDEF = ("#define SVP6 (Parameters.SvPosition.xy)\n"
          "#define SCN6(o) (DecodeSceneColorForMaterialNode(clamp(SvPositionToBufferUV(Parameters.SvPosition) + (o) * (ResolvedView.ViewSizeAndInvSize.y / 1080.0) * View.BufferSizeAndInvSize.zw, View.BufferBilinearUVMinMax.xy, View.BufferBilinearUVMinMax.zw)) / max(Exk6 * GN6, 1e-4))\n")
SVPDEF = "#define SVP6 (Parameters.SvPosition.xy)\n"
# o 画素（縦 1080 の画面で）ずれた所の場面の深さ（33 の SDO5 と同じ読み方）。SPX6 = 縦 1080 の 1 画素が、描いている画面の何画素か
SDPDEF = ("#define SPX6 (ResolvedView.ViewSizeAndInvSize.y / 1080.0)\n"
          "#define SDP6(o) CalcSceneDepth(clamp(SvPositionToBufferUV(Parameters.SvPosition) + (o) * SPX6 * View.BufferSizeAndInvSize.zw, View.BufferBilinearUVMinMax.xy, View.BufferBilinearUVMinMax.zw))\n")


def x6_custom(m, d, name, code, inputs, out_type, x, y, desc, prelude):
    """式のノード 1 つ: 入力 + 数の口 + 4 つ組の口 + 絵（+ 背景の色の口）"""
    px = out_type == unreal.CustomMaterialOutputType.CMOT_FLOAT4
    scn = px and "SCN6(" in code
    if scn and not d.get("scn"):
        raise RuntimeError(f"🔴 {name}: 背景の色を読むのに scn=True が無い")
    head = "#define GN6 %.4f\n" % (1.0 if d.get("raw") else GAIN6) + SCNDEF if scn else (SVPDEF if px and "SVP6" in code else "")
    if px and "SDP6(" in code:
        if "Sdp" not in inputs:
            raise RuntimeError(f"🔴 {name}: 隣の深さを読むのに入力 Sdp が無い")
        head += SDPDEF
    if px and "VELP5" in code:      # 「動きの記録」を書く段の見分け（33 と同じ）
        head += VPDEF
    if px and d.get("vel") and "Sdp" in inputs:      # 動きの記録を書く材では SceneDepth のノードが使えない（エンジンが断る）= 式の中で直に読む。記録を書く段は深さの面へ書いている最中なので読まない（遠い深さで置き換える）
        inputs = [i for i in inputs if i != "Sdp"]
        head += ("#if defined(STEREO_MOTION_VECTORS)\n#undef SDP6\n#define SDP6(o) 1000000.0\nfloat Sdp = 1000000.0;\n"
                 "#else\nfloat Sdp = CalcSceneDepth(SvPositionToBufferUV(Parameters.SvPosition));\n#endif\n")
    tex = list(d.get("tex", [])) if px else []
    names = list(inputs) + list(d.get("params", {})) + list(d.get("vparams", {})) + tex + (["Exk6", "Scn6"] if scn else [])
    body = G["XS"]["PRELUDE"] + " " + prelude + " " + code
    cu = custom(m, head + body, out_type, names, x, y, desc)
    yy = y - 400
    for nm in inputs:
        if nm == "Pf":      # 今のコマ = 0・「前のコマの位置」を計算している時 = 1（面の中の流れを動きの記録に書く口 flow 用）
            pf = ex(m, unreal.MaterialExpressionPreviousFrameSwitch, x - 500, yy)
            for v_, pin_ in ((0.0, "Current Frame"), (1.0, "Previous Frame")):
                c_ = ex(m, unreal.MaterialExpressionConstant, x - 720, yy); c_.set_editor_property("r", v_)
                link(c_, "", pf, pin_, name); yy += 60
            link(pf, "", cu, nm, name); yy += 110
            continue
        link(G["x2_input"](m, nm, x - 500, yy, d, "N", name), "", cu, nm, name); yy += 110
    for nm, dv in d.get("params", {}).items():
        e = ex(m, unreal.MaterialExpressionScalarParameter, x - 500, yy); e.set_editor_property("parameter_name", nm); e.set_editor_property("default_value", float(dv))
        link(e, "", cu, nm, name); yy += 90
    for nm, dv in d.get("vparams", {}).items():
        e = ex(m, unreal.MaterialExpressionVectorParameter, x - 800, yy); e.set_editor_property("parameter_name", nm)
        e.set_editor_property("default_value", unreal.LinearColor(float(dv[0]), float(dv[1]), float(dv[2]), float(dv[3])))
        ap = ex(m, unreal.MaterialExpressionAppendVector, x - 500, yy)
        link(e, "", ap, "A", name); link(e, "A", ap, "B", name)
        link(ap, "", cu, nm, name); yy += 130
    for nm in tex:
        t = eal.load_asset(f"{DIR}/T_X2_{nm}")
        if t is None:
            raise RuntimeError(f"🔴 {name}: 絵 T_X2_{nm} が無い")
        e = ex(m, unreal.MaterialExpressionTextureObject, x - 500, yy)
        e.set_editor_property("texture", t)
        e.set_editor_property("sampler_type", unreal.MaterialSamplerType.SAMPLERTYPE_LINEAR_COLOR if nm in X6_TEX else unreal.MaterialSamplerType.SAMPLERTYPE_MASKS)
        link(e, "", cu, nm, name); yy += 130
    if scn:         # Scn6 = 式では使わないが、この口をつながないとエンジンが画面を写さない（材の「画面の色を使う」印）
        link(mpc_scalar(m, "ExpK", x - 500, yy), "", cu, "Exk6", name); yy += 90
        sc = ex(m, unreal.MaterialExpressionSceneColor, x - 500, yy)
        link(sc, "", cu, "Scn6", name)
    return cu


GAIN6 = float(X6S["GAIN6"])      # 自分の光の倍率（露出の倍率 ExpK とは別・数の出どころは x6_shaders.py）


def gain6(m, src, name):
    mu = ex(m, unreal.MaterialExpressionMultiply, 200, 860)
    link(src, "", mu, "A", name)
    mu.set_editor_property("const_b", GAIN6)
    return mu


def make_x6(key, d):
    """材 1 つ。lit6 = 場面の光を受ける不透明（追加の出力 = 法線・粗さ・金属・陰り・自分の光）/ scn = 背景を曲げる / raw = 式が場面の光まで決める"""
    name = f"M_X2_{key}_N"
    m, path = G["new_mat"](name)
    lit, scn = bool(d.get("lit6")), bool(d.get("scn"))
    P = unreal.MaterialProperty
    m.set_editor_property("blend_mode", unreal.BlendMode.BLEND_OPAQUE if lit else unreal.BlendMode.BLEND_TRANSLUCENT)
    m.set_editor_property("shading_model", unreal.MaterialShadingModel.MSM_DEFAULT_LIT if lit else unreal.MaterialShadingModel.MSM_UNLIT)
    m.set_editor_property("two_sided", not bool(d.get("onesided")))
    if d.get("nodepth"):
        m.set_editor_property("disable_depth_test", True)
    if d.get("vel") and not lit:
        m.set_editor_property("output_translucent_velocity", True)
        m.set_editor_property("opacity_mask_clip_value", 0.5)
    if lit:
        m.set_editor_property("tangent_space_normal", False)
        m.set_editor_property("has_pixel_animation", True)      # 面の中を光が流れる = 残像の処理（TSR）に「動きの記録に無い動き」と教える（波の縁が 1 コマだけ千切れるのを防ぐ）
    cu = x6_custom(m, d, name, d["code"], d["inputs"], unreal.CustomMaterialOutputType.CMOT_FLOAT4, -1100, 100, f"X6{key}", G["X2S"]["PRELUDE2"])
    ao = []
    for on, w in d.get("outs", []):
        co = unreal.CustomOutput()
        co.set_editor_property("output_name", on)
        co.set_editor_property("output_type", unreal.CustomMaterialOutputType.CMOT_FLOAT1 if w == 1 else unreal.CustomMaterialOutputType.CMOT_FLOAT3)
        ao.append(co)
    if ao:
        cu.set_editor_property("additional_outputs", ao)
    rgb = mask(m, cu, True, -700, 40, name)
    if lit:
        for pin, prop, what in ((None, P.MP_BASE_COLOR, "基の色"), ("oNw", P.MP_NORMAL, "法線"), ("oRo", P.MP_ROUGHNESS, "粗さ"), ("oMe", P.MP_METALLIC, "金属"), ("oAo", P.MP_AMBIENT_OCCLUSION, "陰り"), ("oSp", P.MP_SPECULAR, "映り込みの強さ"), ("oEm", P.MP_EMISSIVE_COLOR, "自分の光")):
            con(rgb if pin is None else cu, pin or "", prop, name, what)
    else:
        con(rgb if d.get("raw") else G["times_expk"](m, gain6(m, rgb, name), name), "", P.MP_EMISSIVE_COLOR, name, "発光")
        nf = d.get("nf") or (70.0, 150.0)
        al = mask(m, cu, False, -700, 220, name)
        if d.get("vel"):
            al = vel_gate(m, al, name, d["vel"])
        con(near_fade(m, al, name, near=float(nf[0]), span=float(nf[1])), "", P.MP_OPACITY, name, "不透明度")
    if d.get("wpo"):
        STAGE["vs"] = True
        # DT6 と入力 Pf = 前のコマの形を計算する時だけ時刻を 1 コマ戻す（時刻の口 P0 は前のコマの計算でも今の値 = そのままだと「止まっている」と記録され、速い弧が残像の処理で薄まる）
        wo = x6_custom(m, d, name, ("\n#define DT6 (ResolvedView.DeltaTime)\n" if "DT6" in d["wpo"] else "") + d["wpo"], d["wpo_inputs"], unreal.CustomMaterialOutputType.CMOT_FLOAT3, -1100, 1500, f"X6Wpo{key}", G["X2S"]["PRELUDE2_VS"])
        if d.get("flow"):    # 面の中の流れ: 前のコマの位置だけを流れの分ずらす（今の形は動かない）
            fl = x6_custom(m, d, name, "\n#define DT6 (ResolvedView.DeltaTime)\n" + d["flow"], ["UV2", "Lp", "Pf"], unreal.CustomMaterialOutputType.CMOT_FLOAT3, -1100, 2300, f"X6Flow{key}", G["X2S"]["PRELUDE2_VS"])
            ad = ex(m, unreal.MaterialExpressionAdd, -760, 1700)
            link(wo, "", ad, "A", name); link(fl, "", ad, "B", name)
            wo = ad
        STAGE["vs"] = False
        tr = ex(m, unreal.MaterialExpressionTransform, -600, 1500)
        tr.set_editor_property("transform_source_type", unreal.MaterialVectorCoordTransformSource.TRANSFORMSOURCE_LOCAL)
        tr.set_editor_property("transform_type", unreal.MaterialVectorCoordTransform.TRANSFORM_WORLD)
        link(wo, "", tr, "", name)
        con(tr, "", P.MP_WORLD_POSITION_OFFSET, name, "押し出し")
    mel.recompile_material(m)
    return path


def main():
    unreal.log_warning(f"=== 34_build_cc_vfx6 {X6S.get('VER', '?')} START ===")
    want = {k: [s.strip() for s in os.environ.get("XG_X6_" + k, "").split(",") if s.strip()] for k in ("TEX", "MESHES", "MATS")}
    some = any(want.values())
    if not eal.does_directory_exist(DIR):
        raise RuntimeError(f"🔴 {DIR} が無い（content の工程 30 を先に）")
    for a in ("T_X2_Noise", "SM_X2_X5Quad"):
        if not eal.does_asset_exist(f"{DIR}/{a}"):
            raise RuntimeError(f"🔴 前からある資産 {a} が無い（content の工程 30・33 を先に）")
    G["ensure_mpc"]()
    man = run_build()
    outs = [o for g in man.values() for o in g["out"]]
    tn = {o[0][2:] for o in outs if o[0].startswith("T:")}
    if tn != set(X6_TEX):
        raise RuntimeError(f"🔴 絵の表 X6_TEX と帳面が違う: 表に無い {sorted(tn - set(X6_TEX))}・帳面に無い {sorted(set(X6_TEX) - tn)}")
    meshes = sorted(o[0] for o in outs if o[1].endswith(".f32") and ":" not in o[0])
    if not meshes:
        raise RuntimeError("🔴 帳面 x6_manifest.json に網が 1 つも無い")
    mats = dict(X6S["MATS"])
    for k, all_ in (("TEX", list(X6_TEX)), ("MESHES", meshes), ("MATS", list(mats))):
        for n in want[k]:
            if n not in all_:
                raise RuntimeError(f"🔴 XG_X6_{k}: 名前が表に無い: {n}")
    n_t = x6_textures(want["TEX"] or ([] if some else list(X6_TEX)))
    n_m = x6_meshes(want["MESHES"] or ([] if some else meshes))
    done = []
    for key in (want["MATS"] or ([] if some else list(mats))):
        d = mats[key]
        path = f"{DIR}/M_X2_{key}_N"
        ks = ksha(BASE_MAT, "GAIN6=%r" % GAIN6, key, json.dumps(d, sort_keys=True, ensure_ascii=False, default=str))
        if same(path, ks, "材"):
            continue
        make_x6(key, d)
        stamp(path, ks)
        done.append(key)
    if n_t + n_m + len(done) + sum(SKIP.values()) == 0:
        raise RuntimeError("🔴 作った物も省いた物も 0")
    unreal.log_warning(f"[CC-VFX6] 省いた物（資産を読み込んで中の札が元と同じ）: 絵 {SKIP['絵']}・網 {SKIP['網']}・材 {SKIP['材']} ｜ 作った材: {', '.join(done) or 'なし'}")
    unreal.log_warning(f"=== 34_build_cc_vfx6 {X6S.get('VER', '?')} END（正常終了・保存済み・絵 {n_t}・網 {n_m}・材 {len(done)}{'・一部だけ' if some else ''}）===")


main()
