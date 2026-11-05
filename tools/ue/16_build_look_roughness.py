"""
v201 ③ — 材質の roughness の床（docs/13 §26.5 / docs/59 C-94 / Ric 2026-11-05「A22 の下見どおり入れてよい」）

何をするか
----------
  roughness' = 床 + (1 − 床) × roughness      （= Lerp(床, 1, 元の Roughness)）
  床は Material Parameter Collection `MPC_XGearLook.RoughnessFloor`（既定 0 = 変更前と同じ画）。
  実行時に C++（XGearLook.cpp）が `xgear.LookV` / `xgear.LookRoughFloor` に従って書く。

  ① MPC を作る（無ければ）
  ② 資産のマスター材（MASTERS）の Roughness の入力に Lerp を**その場で**挟む
     🔴 作り直さない（01 は削除 → 作成で MI の親が外れる・10 / 11 は「無ければ作る」）。挟むだけなら MI はそのまま。
  ③ Interchange が取り込んだ MIC（tripo_material_* = スケルタル資産のガーディアン・ルナ・活性 PE、原マテリアルを保つ拾得物・王、
     F-1 / F-2 の構造物）は、エンジンの glTF の親（/InterchangeAssets/gltf/MaterialInstances/MI_Default_Opaque[_DS] → M_Default）を使っている。
     エンジンの資産は書き換えない → 基材と中間 MI を /Game へ複製して Lerp を挟み、/Game/XGear の MIC の親をそちらへ張り替える。
     パラメータ名は同じなので、MIC の上書き（テクスチャ・係数）はそのまま効く。

なぜ r.Roughness.Min（下見に使った計器）を製品にしないか
----------------------------------------------------
  シェーダの側が `USE_EDITOR_SHADERS` の中にある（MaterialTemplate.ush の GetMaterialRoughness）。
  焼いたビルドには入らない = 出荷すると黙って消える。

🔴 冪等: 2 回目は何も保存しない（挟んだ式に付けた札 TAG で判定）。
🔴 0 件の ✅ を出さない: 張り替えた / 既に張り替えてある MIC が 1 つも無ければ落とす（12 が先に走っている前提）。
🔴 掛からない材を黙って残さない: /Game/XGear の MIC で、親が /InterchangeAssets/gltf のまま残ったら落とす。
🔴 掛けていない材（名指し）: 走路・網・地形の単色材（M_F2_* / M_F1_*）と、発光だけの材（M_XG_Glow ほか = Unlit）。
   下見（r.Roughness.Min）は走路にも掛かっていた。走路の反射は docs/23 §5-4（鏡面文法）の持ち物なので、ここでは触らない（docs/59 C-96）。
"""
import unreal

MAT_DIR = "/Game/XGear/Materials"
MPC_NAME = "MPC_XGearLook"
MPC_PATH = f"{MAT_DIR}/{MPC_NAME}"
PARAM = "RoughnessFloor"
TAG = "XGLookRoughFloor"                 # 挟んだ式の Desc（冪等の判定に使う）
ROOT = "/Game/XGear"
ENGINE_GLTF = "/InterchangeAssets/gltf/"
# 資産のマスター材（実行時の census [LOOK-MAT] で名指したもの）
MASTERS = [
    f"{MAT_DIR}/M_XGear_Crystal",        # 02 が取り込む静的資産（PE・拾得物・王・RELIC ほか）
    f"{MAT_DIR}/M_XG_GearMask4",         # 11 = 機体（発光マスク）
    f"{MAT_DIR}/M_XG_GearCore4",         # 10 = 彩度キーの内部発光
]

at = unreal.AssetToolsHelpers.get_asset_tools()
mel = unreal.MaterialEditingLibrary
eal = unreal.EditorAssetLibrary
MP = unreal.MaterialProperty


def log(s):
    unreal.log_warning("[16] " + s)


def cls(o):
    return o.get_class().get_name() if o else "None"


# ---------------------------------------------------------------- ① MPC
def ensure_mpc():
    made = False
    if eal.does_asset_exist(MPC_PATH):
        mpc = eal.load_asset(MPC_PATH)
    else:
        mpc = at.create_asset(MPC_NAME, MAT_DIR, unreal.MaterialParameterCollection,
                              unreal.MaterialParameterCollectionFactoryNew())
        made = True
    assert mpc, "MPC を作れない / 読めない: " + MPC_PATH
    params = list(mpc.get_editor_property("scalar_parameters"))
    names = [str(p.get_editor_property("parameter_name")) for p in params]
    if PARAM not in names:
        p = unreal.CollectionScalarParameter()
        p.set_editor_property("parameter_name", PARAM)
        p.set_editor_property("default_value", 0.0)      # 🔴 既定 0 = 変更前と同じ画（C++ が書かない世界 = TITLE・エディタ）
        params.append(p)
        mpc.set_editor_property("scalar_parameters", params)
        eal.save_asset(MPC_PATH, only_if_is_dirty=False)
        made = True
    back = [(str(p.get_editor_property("parameter_name")), float(p.get_editor_property("default_value")))
            for p in mpc.get_editor_property("scalar_parameters")]
    assert (PARAM, 0.0) in back, "MPC の読み戻しが違う: %r" % back
    log("MPC %s: %s ｜ スカラ %r" % (MPC_PATH, "作った" if made else "既にある", back))
    return mpc, made


# ---------------------------------------------------------------- ② Lerp を挟む
def _make_lerp(mat, mpc, x, y):
    cp = mel.create_material_expression(mat, unreal.MaterialExpressionCollectionParameter, x, y + 140)
    cp.set_editor_property("collection", mpc)
    cp.set_editor_property("parameter_name", PARAM)          # PostEditChange が ParameterId を引く
    cp.set_editor_property("desc", TAG)
    try:
        gid = cp.get_editor_property("parameter_id")
        assert str(gid) != str(unreal.Guid()), "CollectionParameter の ParameterId が空（MPC にその名が無い）"
    except AttributeError:
        pass
    except Exception as e:  # noqa: BLE001
        if isinstance(e, AssertionError):
            raise
        log("⚠ parameter_id を読めない（%r）= 焼きの成否は実行時の [LOOK-MAT] と GBuffer で見る" % e)
    lerp = mel.create_material_expression(mat, unreal.MaterialExpressionLinearInterpolate, x + 220, y)
    lerp.set_editor_property("const_b", 1.0)                 # B = 1（未接続のとき使う定数）
    lerp.set_editor_property("desc", TAG)
    assert mel.connect_material_expressions(cp, "", lerp, "A"), "床 → Lerp.A を繋げない"
    return lerp


def _desc(node):
    try:
        return str(node.get_editor_property("desc"))
    except Exception:  # noqa: BLE001
        return ""


def patch_material(path, mpc):
    """戻り = 'patched' / 'already'。繋げなければ例外（黙って残さない）。"""
    mat = eal.load_asset(path)
    assert mat and cls(mat) == "Material", "マスター材が無い / Material でない: %s (%s)" % (path, cls(mat))
    use_ma = bool(mat.get_editor_property("use_material_attributes"))
    if not use_ma:
        node = mel.get_material_property_input_node(mat, MP.MP_ROUGHNESS)
        assert node, "%s: Roughness に何も繋がっていない（床を挟む場所が無い）" % path
        if cls(node) == "MaterialExpressionLinearInterpolate" and _desc(node) == TAG:
            return "already"
        out = mel.get_material_property_input_node_output_name(mat, MP.MP_ROUGHNESS)
        x = int(node.get_editor_property("material_expression_editor_x")) + 260
        y = int(node.get_editor_property("material_expression_editor_y")) + 60
        lerp = _make_lerp(mat, mpc, x, y)
        assert mel.connect_material_expressions(node, out, lerp, "Alpha"), "%s: 元の Roughness → Lerp.Alpha を繋げない" % path
        assert mel.connect_material_property(lerp, "", MP.MP_ROUGHNESS), "%s: Lerp → Roughness を繋げない" % path
        how = "Roughness ← Lerp(床, 1, %s.%s)" % (node.get_name(), out or "(既定)")
    else:
        node = mel.get_material_property_input_node(mat, MP.MP_MATERIAL_ATTRIBUTES)
        assert node, "%s: MaterialAttributes に何も繋がっていない" % path
        if cls(node) == "MaterialExpressionMakeMaterialAttributes" and _desc(node) == TAG:
            return "already"
        out = mel.get_material_property_input_node_output_name(mat, MP.MP_MATERIAL_ATTRIBUTES)
        x = int(node.get_editor_property("material_expression_editor_x")) + 320
        y = int(node.get_editor_property("material_expression_editor_y"))
        brk = mel.create_material_expression(mat, unreal.MaterialExpressionBreakMaterialAttributes, x, y)
        brk.set_editor_property("desc", TAG)
        assert mel.connect_material_expressions(node, out, brk, ""), "%s: 元の属性 → Break を繋げない" % path
        mk = mel.create_material_expression(mat, unreal.MaterialExpressionMakeMaterialAttributes, x + 620, y)
        mk.set_editor_property("desc", TAG)
        lerp = _make_lerp(mat, mpc, x + 300, y + 400)
        assert mel.connect_material_expressions(brk, "Roughness", lerp, "Alpha"), "%s: Break.Roughness → Lerp.Alpha を繋げない" % path
        names = [str(n) for n in mel.get_material_expression_input_names(mk)]
        assert "Roughness" in names, "%s: Make に Roughness の入力が無い: %r" % (path, names)
        miss = []
        for nm in names:
            if nm == "Roughness":
                ok = mel.connect_material_expressions(lerp, "", mk, nm)
            else:
                ok = mel.connect_material_expressions(brk, nm, mk, nm)
            if not ok:
                miss.append(nm)
        # 🔴 1 本でも素通しできない属性があれば、その属性は既定値に落ちる = 見えが変わる → 入れない
        assert not miss, "%s: Break → Make で繋げない属性がある（見えが変わる）: %r" % (path, miss)
        assert mel.connect_material_property(mk, "", MP.MP_MATERIAL_ATTRIBUTES), "%s: Make → MaterialAttributes を繋げない" % path
        how = "MaterialAttributes ← Make(Break(%s) の %d 属性を素通し・Roughness だけ Lerp(床, 1, 元))" % (node.get_name(), len(names))
    mel.recompile_material(mat)
    eal.save_asset(path, only_if_is_dirty=False)
    log("挟んだ: %s ｜ %s" % (path, how))
    return "patched"


def verify_material(path):
    mat = eal.load_asset(path)
    if bool(mat.get_editor_property("use_material_attributes")):
        node = mel.get_material_property_input_node(mat, MP.MP_MATERIAL_ATTRIBUTES)
        return cls(node) == "MaterialExpressionMakeMaterialAttributes" and _desc(node) == TAG
    node = mel.get_material_property_input_node(mat, MP.MP_ROUGHNESS)
    return cls(node) == "MaterialExpressionLinearInterpolate" and _desc(node) == TAG


# ---------------------------------------------------------------- ③ glTF の親を /Game へ
def our_base_path(engine_base):
    return "%s/M_XGLook_%s" % (MAT_DIR, engine_base.get_name().replace("M_", "", 1))


def our_mi_path(engine_mi):
    return "%s/MI_XGLook_%s" % (MAT_DIR, engine_mi.get_name().replace("MI_", "", 1))


def ensure_gltf_parent(engine_parent, mpc, stat):
    """エンジンの glTF の親（MI か Material）に対応する /Game の複製を返す（無ければ作って Lerp を挟む）。"""
    base = engine_parent if cls(engine_parent) == "Material" else engine_parent.get_base_material()
    assert base and base.get_path_name().startswith(ENGINE_GLTF), "glTF の親の基材が想定外: %s" % (base.get_path_name() if base else None)
    bpath = our_base_path(base)
    if not eal.does_asset_exist(bpath):
        assert eal.duplicate_asset(base.get_path_name().split(".")[0], bpath), "複製できない: %s → %s" % (base.get_path_name(), bpath)
        stat["dup"].append(bpath)
        log("複製した: %s → %s" % (base.get_path_name(), bpath))
    r = patch_material(bpath, mpc)
    stat[r].append(bpath)
    our_base = eal.load_asset(bpath)
    if cls(engine_parent) == "Material":
        return our_base
    # 中間の MI（MI_Default_Opaque など = ブレンドモード等の上書きを持つ）も複製して親を差し替える
    assert engine_parent.get_editor_property("parent") == base, \
        "glTF の MI の親が基材の直下でない（2 段以上）: %s" % engine_parent.get_path_name()
    mpath = our_mi_path(engine_parent)
    if not eal.does_asset_exist(mpath):
        assert eal.duplicate_asset(engine_parent.get_path_name().split(".")[0], mpath), "複製できない: %s" % mpath
        stat["dup"].append(mpath)
    mi = eal.load_asset(mpath)
    if mi.get_editor_property("parent") != our_base:
        mel.set_material_instance_parent(mi, our_base)
        mel.update_material_instance(mi)
        eal.save_asset(mpath, only_if_is_dirty=False)
        log("中間 MI: %s ｜ 親 → %s" % (mpath, bpath))
    return mi


def reparent_skeletal(mpc, stat):
    cache = {}
    n_re, n_ok, left = 0, 0, []
    for ap in (eal.list_assets(ROOT, recursive=True) or []):
        ad = eal.find_asset_data(ap)
        if str(ad.asset_class_path.asset_name) != "MaterialInstanceConstant":
            continue
        mic = eal.load_asset(ap)
        par = mic.get_editor_property("parent") if mic else None
        if not par:
            continue
        pp = par.get_path_name()
        if ap.startswith(MAT_DIR + "/MI_XGLook_"):
            continue                                   # 自分が作った中間 MI は数えない
        if pp.startswith(MAT_DIR + "/MI_XGLook_") or pp.startswith(MAT_DIR + "/M_XGLook_"):
            n_ok += 1
            continue
        if not pp.startswith(ENGINE_GLTF):
            continue
        if pp not in cache:
            cache[pp] = ensure_gltf_parent(par, mpc, stat)
        mel.set_material_instance_parent(mic, cache[pp])
        mel.update_material_instance(mic)
        eal.save_asset(ap.split(".")[0], only_if_is_dirty=False)
        back = eal.load_asset(ap).get_editor_property("parent")
        if back != cache[pp]:
            left.append(ap)
        else:
            n_re += 1
            log("張り替えた: %s ｜ 親 %s → %s" % (ap.split(".")[0], pp.split(".")[0], cache[pp].get_path_name().split(".")[0]))
    return n_re, n_ok, left


def census_parents():
    """/Game/XGear の MIC の親ごとの数（掛かる材 / 掛からない材を名指す）。"""
    from collections import Counter
    cnt = Counter()
    for ap in (eal.list_assets("/Game/XGear", recursive=True) or []):
        ad = eal.find_asset_data(ap)
        if str(ad.asset_class_path.asset_name) != "MaterialInstanceConstant":
            continue
        a = eal.load_asset(ap)
        b = a.get_base_material() if a else None
        cnt[b.get_path_name().split(".")[0] if b else "None"] += 1
    return cnt


# ---------------------------------------------------------------- main
stat = {"patched": [], "already": [], "dup": []}
mpc, mpc_made = ensure_mpc()
for m in MASTERS:
    stat[patch_material(m, mpc)].append(m)
n_re, n_ok, left = reparent_skeletal(mpc, stat)

# ---- 検査（保存のあと読み直す。0 件の ✅ を出さない）----
bad = [m for m in MASTERS if not verify_material(m)]
assert not bad, "🔴 Lerp が挟まっていないマスター材: %r" % bad
# 🔴 複製した glTF の基材は、張り替えが 0 件の回（2 回目以降）も必ず読み直す（初版は張り替えた回しか見ていなかった）
gl = sorted(set(a.split(".")[0] for a in (eal.list_assets(MAT_DIR, recursive=False) or [])
                if a.rsplit("/", 1)[-1].startswith("M_XGLook_")))
assert gl, "🔴 /Game へ複製した glTF の基材（M_XGLook_*）が 1 本も無い"
badg = [m for m in gl if not verify_material(m)]
assert not badg, "🔴 Lerp が挟まっていない glTF の複製: %r" % badg
assert not left, "🔴 親を張り替えられなかった MIC: %r" % left
assert n_re + n_ok > 0, "🔴 glTF の親を持つ MIC が 0 件（02 / 12 が先に走っていない）= 0 件の ✅ にしない"
cnt = census_parents()
eng = {k: v for k, v in cnt.items() if k.startswith("/InterchangeAssets") or k.startswith("/Engine")}
assert not any(k.startswith(ENGINE_GLTF) for k in eng), "🔴 親がエンジンの glTF 材のまま残った MIC がある: %r" % eng
covered = set(MASTERS) | set(gl)
for k, v in cnt.most_common():
    log("MIC の基材 %4d 件  %s  %s" % (v, k, "床あり" if k in covered else "床なし"))
log("まとめ: MPC %s ｜ 挟んだ %d（%s）｜ 既に挟んである %d ｜ 複製 %d ｜ MIC 張り替え %d・張り替え済み %d ｜ エンジンの親のまま %d"
    % ("作った" if mpc_made else "既存", len(stat["patched"]), ", ".join(p.rsplit("/", 1)[-1] for p in stat["patched"]) or "なし",
       len(stat["already"]), len(stat["dup"]), n_re, n_ok, sum(eng.values())))
log("END（正常終了）")
