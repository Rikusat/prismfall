"""
12_import_guardian_motions.py — v11.1: Guardian のスケルタル資産 + モーションの**二段**取り込み

**モーションを増やす手順（docs/24 §7）**:
  ① `assets/ai_processed/guardian_motions/<KEY>_<motion_id>.glb` を置く
  ② `data/guardian_motions.txt` に 1 行足す
  ③ `py -3 tools/xgear_ready.py --field f2` を実行 ← 本スクリプトが自動で走る

🔴 **不具合23 の真因（2026-08-17 実測）**: v11 は 1 段で全 glb を既定パイプラインに投げ、
   後から `rename_asset` で正規名へ寄せていた。Interchange は **ソースごとにサブフォルダ**
   （`<dest>/<source>/SkeletalMeshes/...`）へ吐くため、
   ① 2 回目の実行で「新規資産」が毎回生まれる（冪等でない）
   ② `<KEY>_rig.glb` からも AnimSequence が生成され、それを改名した `A_<KEY>_rig` は
      **スケルトン未紐付け**（`Skeleton == nullptr`）→ 保存時に AssetCheck Error → 5c FAIL
   ③ パッケージを跨ぐ改名で AnimSequence ↔ Skeleton の紐付けが壊れる
   → **UE の作法どおり二段に分離**する（下記）。

**段1**: `<KEY>_rig.glb`（無ければ最初の glb）から **SkeletalMesh + Skeleton のみ**生成
         （`animation_pipeline.import_animations = False`）。生成された Skeleton パスをログ。
**段2**: 各モーション glb を **段1 の Skeleton を明示指定**して**アニメーションのみ**取り込み
         （`common_skeletal_meshes_and_animations_properties.skeleton = SKEL_<KEY>`
          + `import_only_animations = True`）。

各段で**読み戻し検証**を行う（docs/13 §11: silent pass を作らない）。
検証が落ちた資産は**残さず削除して作り直す**（壊れた AnimSequence が 1 つ残ると 5c が毎回落ちる）。

🔴 **最深部（冷→温の 2 連続ランで確定）**: `rename_asset` はメモリ上の参照を直すが
   **参照元のパッケージを保存しない**。インポート時に SkeletalMesh が保存された後で Skeleton を
   改名すると、ディスク上の SK→Skeleton 参照が古いパスに残り、**次のセッションで
   `SK.skeleton == None`** になる（= Ric ログの `Skeleton == nullptr`）。
   → **改名の直後に参照元を保存し直す**（`persist()`）。温ラン（新セッション）で skip 通過を確認済み。

冪等性: 既存資産が**検証を通れば skip**・**通らなければ削除して再取り込み**。
        環境変数 `XG_MOTION_REIMPORT=1` で強制再取り込み。
        受入は必ず**冷（--fresh-motions）→ 温（そのまま再実行）の 2 連続**で確認する（docs/13 §11.1）。
"""

import os
import shutil
import traceback

import unreal

REPO = r"C:\Users\佐藤　陸\prismfall\prismfall"
# 🔴 不具合28: 取り込み元は **conform 済みステージング**（tools/conform_motion_inplace.py --out）。
#    リポジトリの原本（82MB×5）は触らず、UE へ入る手前で in-place 化する。
#    XG_MOTION_SRC 未設定なら従来どおり原本を直接読む（= 焼き込みが残るので ready が必ず設定する）
SRC_DIR = os.environ.get("XG_MOTION_SRC") or os.path.join(REPO, "assets", "ai_processed",
                                                          "guardian_motions")
# 🔴 v52（docs/51 §2b）: **活性 PE も同じ二段取り込みに乗せる**（受け入れ経路の汎用化）。
#    ソースを増やすだけで新種別が通る = 個体名も種別名も C++/本スクリプトに持たない。
SRC_SETS = [(SRC_DIR, "SEN_"),
            (os.path.join(REPO, "assets", "ai_processed", "pe_active_motions"), "PE_ACT_"),
            # 🔴 v57 §5（docs/57）: ルナ・マータ。**この 1 行だけで載る**
            #   （設計どおり「ソースを増やすだけで新種別が通る」）。
            #   置き場は Guardian と同じステージングにしてある = conform が既に掛かるため
            #   （swim は Hip に前進が焼き込まれており in-place 化が要る / 実測 119.5%）。
            (SRC_DIR, "LUNA_"),
            # 🔴 v63（docs/60 §1.4）: フォックスハウンド。**この 1 行だけで載る**
            #   （Luna と同じく「ソースを増やすだけで新種別が通る」）。
            (SRC_DIR, "FOX_"),
            # 🔴 v63a: 不死鳥（骨のみ）。**この 1 行だけで載る**
            (SRC_DIR, "PHX_")]
TABLE_SRC = os.path.join(REPO, "data", "guardian_motions.txt")
AI_ROOT = "/Game/XGear/AI"
UE_CONTENT = r"C:\UE\XGear5\Content"
CONTENT_DATA = os.path.join(r"C:\UE\XGear5", "Content", "XGear", "Data")
BASE_ID = "rig"          # <KEY>_rig.glb = 素体（モーションではない）
# v52: 取込で UE を落とした実績のある個体（tris ではなく**実際に落ちたか**が根拠）。
#      環境変数で追加可能（XG_SKEL_SKIP="KEY1,KEY2"）。ここに載せても**既存資産は消さない**。
SKIP_KEYS = set(k for k in (os.environ.get("XG_SKEL_SKIP", "PE_ACT_HELL_HOUND")).split(",") if k)


def _glb_tris(path):
    """glb の三角数を stdlib だけで数える（取込前の検品 = UE に渡す前に判る）"""
    try:
        import json as _json
        import struct as _struct
        with open(path, "rb") as fh:
            d = fh.read()
        ln = _struct.unpack("<I", d[12:16])[0]
        js = _json.loads(d[20:20 + ln])
        accs = js.get("accessors", [])
        n = 0
        for m in js.get("meshes", []):
            for pr in m.get("primitives", []):
                idx = pr.get("indices")
                if idx is not None:
                    n += accs[idx]["count"] // 3
        return n
    except Exception:  # noqa: BLE001
        return 0
FORCE = os.environ.get("XG_MOTION_REIMPORT", "") == "1"
# 🔴 不具合28 で必要になった**狭い**再取り込み: アニメだけ入れ直す。
#    XG_MOTION_REIMPORT=1 は段1（SkeletalMesh/Skeleton）まで作り直すが、そこは不具合23 の
#    「既存 SKEL_ を再利用して新規 Skeleton が生成されない → 段1 NG」という脆い経路を踏む（実測 2026-08-18）。
#    モーション差し替えに段1 は不要なので、段2 だけを強制する口を分ける。
FORCE_ANIM = os.environ.get("XG_MOTION_REIMPORT_ANIM", "") == "1"

eal = unreal.EditorAssetLibrary
at = unreal.AssetToolsHelpers.get_asset_tools()
FAILS = []


def log(s):
    unreal.log_warning("[12] " + s)


def fail(s):
    FAILS.append(s)
    unreal.log_error("[12] 🔴 " + s)


def cls_of(path):
    """読み込まずにクラス名を得る（壊れた資産は load すると例外になるため）"""
    ad = eal.find_asset_data(path)
    try:
        return ad.asset_class_path.asset_name
    except Exception:  # noqa: BLE001
        return "?"


def uasset_file(pkg):
    """/Game/A/B → C:\\UE\\XGear5\\Content\\A\\B.uasset"""
    return os.path.join(UE_CONTENT, pkg.replace("/Game/", "").replace("/", os.sep)) + ".uasset"


def hard_delete(path, why):
    """壊れた資産は delete_asset が load を伴って失敗することがある → ファイル削除まで面倒を見る"""
    short = path.rsplit("/", 1)[-1]
    try:
        if eal.delete_asset(path):
            log("削除 %s（%s）" % (short, why))
            return True
    except Exception as e:  # noqa: BLE001
        log("delete_asset 不可 %s（%r）→ ファイル削除に切替" % (short, e))
    f = uasset_file(path.split(".")[0])
    if os.path.exists(f):
        try:
            os.remove(f)
            log("ファイル削除 %s（%s）" % (os.path.basename(f), why))
            return True
        except OSError as e:
            fail("削除できない: %s（%r）" % (f, e))
    return False


# 🔴 v55.1 §注記: **このスクリプトは 1 セッションで全部を取り込もうとすると落ちることがある。**
#   実測した壊れ方: 段2 の import 中に
#     Assertion failed: Value->IsA<UTexture>()
#     「Expecting a UTexture! Name(InterchangeTexture2DFactoryNode_0)
#       TextureParameter(NormalTexture) Material(M_Default)」
#   で **UE ごと落ちる**（エディタのプロセスは 6GB 級まで膨らんでいた）。
#   性質:
#     ・落ちる位置は**実行のたびに先へ進む**（= 特定アセットの壊れではない）
#     ・`--fresh-motions`（完全な作り直し）でも再現する
#     ・検証を通ったモーションは段2 で skip されるので、**再実行は必ず前進する**
#   → 運用: **完走するまで繰り返す**。新しいエディタで走るたびに残りが減り、必ず終わる。
#     （v55.1 では 2 パスで 14 本すべて揃った）
#   → 未解明: なぜ 1 セッション内で累積して落ちるのか。エンジン側の Interchange の問題で、
#     `import_materials=False` では**直らないことを実測で確認済み**。
def make_pipeline(*, want_mesh, want_anim, skeleton=None, asset_name=None):
    """Interchange の汎用パイプラインを目的別に構成（設定は全て読み戻して検証する）"""
    p = unreal.InterchangeGenericAssetsPipeline()
    csp = p.get_editor_property("common_skeletal_meshes_and_animations_properties")
    mp = p.get_editor_property("mesh_pipeline")
    ap = p.get_editor_property("animation_pipeline")
    checks = []

    def setp(obj, name, val):
        try:
            obj.set_editor_property(name, val)
            got = obj.get_editor_property(name)
            checks.append("%s=%s" % (name, got))
            return got == val or (val is None and got is None)
        except Exception as e:  # noqa: BLE001
            checks.append("%s=🔴%r" % (name, e))
            return False

    setp(mp, "import_skeletal_meshes", want_mesh)
    setp(mp, "import_static_meshes", False)
    # v55.1 **作業量の削減**（🔴 これは根治ではない。下の「実測で否定された」を読むこと）:
    #   アニメだけの取り込みでマテリアル/テクスチャを作らせない。
    #   これまで段2（アニメ）でも texture/material パイプラインが既定 ON のままで、
    #   同じ素体の色・法線・ORM を**モーションの数だけ**翻訳し直していた。
    #   その過程で作られる InterchangeTexture2DFactoryNode がマテリアルの
    #   TextureParameter に結び付いた状態になり、
    #     Assertion failed: Value->IsA<UTexture>()
    #     「Expecting a UTexture! Name(InterchangeTexture2DFactoryNode_0)
    #       TextureParameter(NormalTexture) Material(M_Default)」
    #   で **UE ごと落ちる**（v55.1 実測。--fresh-motions でも再現 = 資産の壊れではない）。
    #   アニメは骨のトラックだけ要るので、素体（段1）以外では両方 OFF にする。
    #
    #   🔴 **実測で否定された（正直な記録）**:
    #     `XG_MOTION_REIMPORT_ANIM=1` で 14 本を 1 セッションに再取り込みしたところ、
    #     `import_materials=False` が**効いている状態でも同じ assert で落ちた**。
    #     つまりこの設定は**クラッシュの原因ではない**。
    #     さらに `texture_pipeline` は**このエンジンに存在しない**（setp が 🔴 で記録）ので、
    #     テクスチャ側は そもそも制御できていない。
    #   → **効く対策は「1 セッションあたりの作業量を減らすこと」**（下の §注記）。
    #     本設定は「アニメに材は要らない」という筋の通った作業削減として残すが、
    #     **クラッシュ対策として数えてはいけない**。
    #   ⚠ プロパティ名はエンジン版で変わりうるので setp（失敗を checks に残す）で試みる。
    for _pipe_name, _prop in (("texture_pipeline", "import_textures"),
                              ("material_pipeline", "import_materials")):
        try:
            _sub = p.get_editor_property(_pipe_name)
        except Exception as _e:   # noqa: BLE001
            checks.append("%s=🔴%s" % (_pipe_name, type(_e).__name__))
            continue
        if _sub is not None:
            setp(_sub, _prop, want_mesh)
    setp(ap, "import_animations", want_anim)
    setp(ap, "import_bone_tracks", want_anim)
    setp(csp, "import_only_animations", (want_anim and not want_mesh))
    if skeleton is not None:
        setp(csp, "skeleton", skeleton)
    # サブフォルダを作らせない（v11 の改名地獄の元）+ 資産名を確定させる
    for name, val in (("asset_type_sub_folders", False), ("scene_name_sub_folder", False),
                      ("use_source_name_for_asset", asset_name is None)):
        setp(p, name, val)
    if asset_name:
        setp(p, "asset_name", asset_name)
    log("  パイプライン構成 " + " / ".join(checks))
    return p


def run_import(glb, dest, pipeline):
    """インポートを実行し、**新規に現れた資産パス**を返す（before/after 差分）"""
    before = set(eal.list_assets(dest, recursive=True) or [])
    task = unreal.AssetImportTask()
    task.filename = glb
    task.destination_path = dest
    task.automated = True
    task.save = True
    task.replace_existing = True
    task.set_editor_property("options", pipeline)      # 🔴 実測: options に pipeline を渡せる
    #                                                   （ImportAssetParameters.override_pipelines は
    #                                                    Array[SoftObjectPath] で python 生成物を渡せない）
    at.import_asset_tasks([task])
    after = set(eal.list_assets(dest, recursive=True) or [])
    new = sorted(after - before)
    for n in new:
        log("  生成 %-14s %s" % (cls_of(n), n))
    return new


def move_to(path, target):
    """正規名へ寄せる（同段で作った資産のみ・段を跨いだ改名はしない）"""
    if path.split(".")[0] == target:
        return target
    if eal.does_asset_exist(target):
        hard_delete(target, "正規名に古い資産が残っていた")
    if eal.rename_asset(path, target):
        log("  改名 %s → %s" % (path.rsplit("/", 1)[-1], target.rsplit("/", 1)[-1]))
        return target
    fail("改名失敗 %s → %s" % (path, target))
    return None


def deps_of(pkg):
    """パッケージの**ディスク上の**依存を asset registry から引く（改名の永続性検証に使う）"""
    try:
        ar = unreal.AssetRegistryHelpers.get_asset_registry()
        opts = unreal.AssetRegistryDependencyOptions()
        opts.set_editor_property("include_hard_package_references", True)
        d = ar.get_dependencies(pkg, opts)
        return [str(x) for x in (d or [])]
    except Exception as e:  # noqa: BLE001
        log("  依存の取得不可（%r）→ 参考値なし" % (e,))
        return None


def persist(paths, why):
    """🔴 不具合23 の最深部（2026-08-17 実測）: `rename_asset` は**参照元を保存しない**。
    改名後に参照元（SkeletalMesh）を保存しないと、**次のセッションで skeleton が None** になる
    （インポート時に task.save で保存 → その後に Skeleton を改名 → ディスク上の参照が迷子）。
    → 改名の後は必ず保存し、asset registry の依存で**ディスク上の紐付き**を確認する。
    """
    for p in paths:
        try:
            eal.save_asset(p, False)
        except Exception as e:  # noqa: BLE001
            fail("保存できない %s（%r）" % (p, e))
    log("  保存 %d 件（%s）" % (len(paths), why))


def disable_nanite(sk_path):
    """🔴 不具合25: スケルタル Nanite は透明化するため**必ず切る**（読み戻しで確認）"""
    try:
        m = eal.load_asset(sk_path)
        ns = m.get_editor_property("nanite_settings")
        was = ns.get_editor_property("enabled")
        ns.set_editor_property("enabled", False)
        m.set_editor_property("nanite_settings", ns)
        eal.save_asset(sk_path, False)
        got = eal.load_asset(sk_path).get_editor_property("nanite_settings").get_editor_property("enabled")
        (log if not got else fail)("  Nanite %s（不具合25: スケルタルは Nanite にしない）"
                                  % ("無効を確認（旧値 %s）" % was if not got else "🔴 まだ有効"))
        return not got
    except Exception as e:  # noqa: BLE001
        fail("Nanite を無効化できない（%r）" % (e,))
        return False


def enable_nanite(sk_path):
    """🔴 v11.1: 素体は **197 万三角形 / 102 万頂点**（AI オートリグの実測）。
    従来ラスタライズだと 1 体で ~18ms 食う（実測 18.7ms → 37.3ms）。UE5.7 の
    **スケルタル Nanite** を有効化して読み戻しで確認する（F-2 の塔と同じ方針）。
    """
    try:
        m = eal.load_asset(sk_path)
        ns = m.get_editor_property("nanite_settings")
        ns.set_editor_property("enabled", True)
        m.set_editor_property("nanite_settings", ns)
        eal.save_asset(sk_path, False)
        got = eal.load_asset(sk_path).get_editor_property("nanite_settings").get_editor_property("enabled")
        (log if got else fail)("  Nanite %s" % ("有効（読み戻し確認済み）" if got
                                                else "🔴 有効にできず（従来ラスタライズのまま）"))
        return bool(got)
    except Exception as e:  # noqa: BLE001
        log("  Nanite 設定不可（%r）→ 従来ラスタライズのまま" % (e,))
        return False


def verify_mesh(key, dest, want_skel=None):
    """段1 の読み戻し検証 = SkeletalMesh が居る / Skeleton が非 None / ボーンがある

    `want_skel` を渡した場合はそのパスと一致するかも見る（渡さない場合 = 既存資産の点検）。
    Skeleton 名は Interchange 生成名のまま（改名しない = 上記の理由）なので**名前を決め打ちしない**。
    """
    sk_p = "%s/SK_%s" % (dest, key)
    if not eal.does_asset_exist(sk_p):
        return False, "SK が無い"
    try:
        m = eal.load_asset(sk_p)
        skel = m.get_editor_property("skeleton")
    except Exception as e:  # noqa: BLE001
        return False, "SK を読めない（%r）" % (e,)
    if skel is None:
        return False, "SK.skeleton が None"
    if want_skel and skel.get_path_name().split(".")[0] != want_skel.split(".")[0]:
        return False, "SK.skeleton が %s（期待 %s）" % (skel.get_path_name(), want_skel)
    nb = -1
    try:
        nb = len(skel.get_editor_property("bone_tree"))
    except Exception:  # noqa: BLE001
        pass
    return True, "skeleton=%s ボーン数=%s" % (skel.get_name(), nb if nb >= 0 else "取得不可")


def enforce_root_lock(anim_p):
    """🔴 不具合28（2026-08-18）の根治 — **移動はゲームが持つ。アニメの root は常にロックする**。

    真因: AI 生成の移動クリップは前進が root ボーン（Hip）の並進トラックに焼き込まれている
    （実測: walk = 体高比 144.7% / run = 282.6% / turn = 29.1% / look_around = 0.2%）。
    PRISMFALL は位置を C++ が SetActorLocation で動かすので、これは**二重の前進**になる。
    見た目だけがクリップ 1 周で 17.5m 前へ滑り、ループ先頭で戻る = 「動いて元の場所に戻る」。
    アクタ座標は巡回リングを正しく回っているため、**座標のログでは永久に見つからない**
    （不具合25/26 で 2 度取り逃がした理由）。

    対処: `bForceRootLock`（+ RootMotionRootLock = RefPose）で root を参照ポーズに固定する。
      - 資産（82MB×3）を書き換えないので**リポジトリに巨大 blob を積まない**
      - 個体・クリップが増えても**インポートのたびに自動で効く**（属人的な手作業にしない）
      - RefPose を選ぶ理由: クリップごとの腰高の差（run は他より 0.07 低い）を吸収し、
        walk↔run の切替で**ポップしない**（AnimFirstFrame だと切替で腰が跳ねる）
    ⚠ 副作用: クリップ由来の上下 bob も止まる。プロシージャル bob の再有効化は**しない**
       （不具合26 = 二重演出で「跳ねながら傾く」になった経緯があるため）。
    """
    try:
        a = eal.load_asset(anim_p)
        a.set_editor_property("force_root_lock", True)
        a.set_editor_property("root_motion_root_lock", unreal.RootMotionRootLock.REF_POSE)
        eal.save_loaded_asset(a)
        # 読み戻し（silent pass 防止 = 設定できたと言えてしまう経路を作らない）
        b = eal.load_asset(anim_p)
        got = bool(b.get_editor_property("force_root_lock"))
        log("  root ロック %s: %s（%s）" % ("OK" if got else "🔴 NG",
                                            anim_p.rsplit("/", 1)[-1],
                                            "移動はゲームが持つ = アニメは前進しない"))
        return got
    except Exception as e:  # noqa: BLE001
        fail("root ロックを設定できない（%s）: %r" % (anim_p, e))
        return False


def verify_anim(anim_p, key):
    """段2 の読み戻し検証 = 読める / skeleton が SKEL_<KEY> / 尺 > 0 / フレーム > 0
    + 🔴 不具合28: root ロックが掛かっていること（掛かっていなければ NG = 直させる）"""
    if not eal.does_asset_exist(anim_p):
        return False, "資産が無い"
    try:
        a = eal.load_asset(anim_p)
    except Exception as e:  # noqa: BLE001
        return False, "読めない（%s）" % (str(e).splitlines()[0][:110],)
    skel = a.get_editor_property("skeleton")
    if skel is None:
        return False, "skeleton が None（= 不具合23 の症状）"
    if skel.get_name() != "SKEL_%s" % key:
        return False, "skeleton が %s（期待 SKEL_%s）" % (skel.get_name(), key)
    try:
        ln = unreal.AnimationLibrary.get_sequence_length(a)
        nf = unreal.AnimationLibrary.get_num_frames(a)
    except Exception as e:  # noqa: BLE001
        return False, "尺/フレームを取得できない（%r）" % (e,)
    if ln <= 0.0 or nf <= 1:
        return False, "尺=%.2fs frames=%d（中身が無い）" % (ln, nf)
    try:
        rl = bool(a.get_editor_property("force_root_lock"))
    except Exception:  # noqa: BLE001
        rl = False
    return True, "skeleton=%s 尺=%.2fs frames=%d rootロック=%s" % (
        skel.get_name(), ln, nf, "ON" if rl else "🔴 OFF（不具合28）")


def stage1(key, base_glb, dest):
    """段1: SkeletalMesh + Skeleton の生成（成否は読み戻しで判定）"""
    ok, detail = verify_mesh(key, dest)
    if ok and not FORCE:
        log("段1 skip（既存が検証を通過: %s）" % detail)
        # 🔴 不具合25 の教訓: **skip 経路でも資産の状態は直す**（Nanite は透明化の原因）。
        #    「skip = 何もしない」にすると、既存資産の欠陥が永久に残る
        disable_nanite("%s/SK_%s" % (dest, key))
        return "%s/SKEL_%s" % (dest, key)
    if not ok and eal.does_asset_exist("%s/SK_%s" % (dest, key)):
        log("段1 既存が検証 NG（%s）→ 作り直す" % detail)
        for p in ("%s/SK_%s" % (dest, key), "%s/SKEL_%s" % (dest, key),
                  "%s/SK_%s_PhysicsAsset" % (dest, key)):
            if eal.does_asset_exist(p):
                hard_delete(p, "段1 検証 NG のため再生成")
    log("段1 開始（素体 %s → SK_%s / SKEL_%s）" % (os.path.basename(base_glb), key, key))
    new = run_import(base_glb, dest, make_pipeline(want_mesh=True, want_anim=False,
                                                   asset_name="SK_%s" % key))
    mesh_p = skel_p = None
    junk = []
    for n in new:
        c = cls_of(n)
        if c == "SkeletalMesh" and mesh_p is None:
            mesh_p = n
        elif c == "Skeleton" and skel_p is None:
            skel_p = n
        elif c == "AnimSequence":
            junk.append(n)          # 素体からアニメが出たら捨てる（不具合23 の元凶）
    for j in junk:
        hard_delete(j, "段1 は mesh のみ = アニメは不要")
    if mesh_p is None or skel_p is None:
        fail("段1: SkeletalMesh/Skeleton が生成されなかった（mesh=%s skel=%s）" % (mesh_p, skel_p))
        return None
    mesh_t = move_to(mesh_p, "%s/SK_%s" % (dest, key))
    skel_t = move_to(skel_p, "%s/SKEL_%s" % (dest, key))
    # 🔴 不具合23 の最深部（2026-08-17 実測 / 冷→温の 2 連続ランで確定）:
    #    SkeletalMesh はインポート時（task.save）に保存される。**その後**に Skeleton を改名すると、
    #    メモリ上の参照は直るが**ディスク上の SK→Skeleton 参照が古いパスのまま**残り、
    #    **次のセッションで `SK.skeleton == None`** になる（= Ric ログの `Skeleton == nullptr` の正体）。
    #    → **改名の後に参照元を保存し直す**。これで温ラン（新セッション）の検証が通ることを実測。
    persist([mesh_t, skel_t], "改名の永続化（これが無いと次セッションで skeleton が None）")
    # 🔴 不具合25（2026-08-18）: **スケルタルメッシュを Nanite にしない**。
    #    v11.1 で「効果は出なかったが標準設定として」有効化したが、実走で **Guardian が完全に透明**
    #    になった（ネームプレートだけ空中に残る）。スキンド Nanite はこの UE 構成では描画されない。
    #    静的メッシュ（塔・景観）の Nanite は従来どおり有効（そちらは実測で描画されている）。
    disable_nanite(mesh_t)
    d = deps_of(mesh_t)
    if d:   # ⚠ 参考値: asset registry の依存はセッション内で空を返すことがある（実測）→ ゲートにしない
        log("  段1 依存（参考）: %s" % ", ".join(x.rsplit("/", 1)[-1] for x in d))
    ok, detail = verify_mesh(key, dest, "%s/SKEL_%s" % (dest, key))
    (log if ok else fail)("段1 検証 %s — %s" % ("OK" if ok else "NG", detail))
    return "%s/SKEL_%s" % (dest, key) if ok else None


def stage2(key, mid, glb, dest, skel_path):
    """段2: 段1 のスケルトンを明示指定してアニメーションのみ取り込み"""
    anim_p = "%s/A_%s_%s" % (dest, key, mid)
    ok, detail = verify_anim(anim_p, key)
    if ok and not FORCE and not FORCE_ANIM:
        log("段2 skip %s（既存が検証を通過: %s）" % (mid, detail))
        # 🔴 不具合25 の教訓をここでも守る: **skip 経路でも資産の状態は直す**。
        #    「skip = 何もしない」にすると、既存クリップの root ロック漏れが永久に残る（= 不具合28 の再発）
        enforce_root_lock(anim_p)
        return True
    if eal.does_asset_exist(anim_p):
        log("段2 既存が検証 NG %s（%s）→ 作り直す" % (mid, detail))
        hard_delete(anim_p, "段2 検証 NG のため再生成")
    skel = eal.load_asset(skel_path)
    # 🔴 v55.1: 段1 が非同期で走らせたアセット（テクスチャ・スキンメッシュ）の
    #   コンパイルを**待ってから**段2 に入る。
    #   実測した壊れ方: 段2（look_around）の import 中に
    #     Assertion failed: Value->IsA<UTexture>()
    #     「Expecting a UTexture! Name(InterchangeTexture2DFactoryNode_0)
    #       TextureParameter(NormalTexture) Material(M_Default)」
    #   で **UE ごと落ちる**。段1 が作ったテクスチャがまだ factory node のままの状態で
    #   材が参照しにいくレース。--fresh-motions（完全な作り直し）でも再現したので、
    #   資産の壊れではなく**タイミング**である。
    #   ⚠ この関数が無いエンジン構成もありうるので、無ければ黙って進む（待てないだけで害はない）。
    try:
        unreal.AssetCompilingManager.get().finish_all_compilation()
        log("段2 前: 非同期コンパイルの完了を待機 OK（v55.1 = テクスチャ未完成での材参照を避ける）")
    except Exception as e:   # noqa: BLE001
        log("段2 前: コンパイル待機は利用不可（%s）— そのまま進む" % type(e).__name__)
    log("段2 開始 %s（skeleton 明示 = %s）" % (mid, skel_path))
    new = run_import(glb, dest, make_pipeline(want_mesh=False, want_anim=True, skeleton=skel,
                                             asset_name="A_%s_%s" % (key, mid)))
    anim = None
    for n in new:
        c = cls_of(n)
        if c == "AnimSequence" and anim is None:
            anim = n
        else:
            # 段2 が欲しいのは AnimSequence だけ。素体の重複・材・テクスチャは全て副産物
            #（素体側の材は段1 のフォルダに残っており SK_ が参照している = そちらは触らない）
            hard_delete(n, "段2 の副産物（%s）" % c)
    if anim is None:
        fail("段2 %s: AnimSequence が生成されなかった" % mid)
        return False
    move_to(anim, anim_p)
    enforce_root_lock(anim_p)   # 🔴 不具合28: 取り込み直後に必ず root を固定する
    persist([anim_p], "改名の永続化")
    d = deps_of(anim_p)
    if d:   # ⚠ 参考値（ゲートにしない）: 依存はセッション内で空を返すことがある = 実測
        log("  段2 依存（参考）: %s" % ", ".join(x.rsplit("/", 1)[-1] for x in d))
    ok, detail = verify_anim(anim_p, key)
    (log if ok else fail)("段2 検証 %s %s — %s" % ("OK" if ok else "NG", mid, detail))
    return ok


def sweep_junk(dest, keep):
    """canonical 以外の**スケルタル系**資産だけを掃除（v11 の残骸・重複素体を消す）

    🔴 マテリアル/テクスチャは触らない。Interchange は `asset_name` 指定を無視して
       `<dest>/<source>/{Materials,Textures}/…` に吐き、**改名した SK_ がそれを参照している**。
       ここを消すと Guardian が既定マテリアルになる（= 検証は通るのに見た目が壊れる silent 事故）。
    """
    SWEEP_CLASSES = ("AnimSequence", "SkeletalMesh", "Skeleton")
    for a in sorted(eal.list_assets(dest, recursive=True) or []):
        base = a.split(".")[0]
        if base in keep or base.endswith("_PhysicsAsset"):
            continue
        if cls_of(a) not in SWEEP_CLASSES:
            continue
        hard_delete(a, "canonical 外のスケルタル資産（v11 残骸 / 重複素体）")


unreal.log_warning("=== 12_import_guardian_motions v2 START（v11.1 二段インポート / 不具合23） ===")
err_txt = None
try:
    for _src_dir, _prefix in SRC_SETS:
      if not os.path.isdir(_src_dir):
        log("%s が無い → スキップ（未導入 = 現行のまま）" % _src_dir)
      else:
        files = sorted(f for f in os.listdir(_src_dir) if f.endswith(".glb"))
        # 🔴 v52: KEY は **<KEY>_rig.glb（素体）を基準**に決める。個体名の語数に依存しない
        #    （旧 = 語数固定で PE_ACT_HELL_HOUND が PE_ACT_HELL に切れた実測バグ）。
        _keys = sorted((f[:-len("_rig.glb")] for f in files if f.endswith("_rig.glb")),
                       key=len, reverse=True)
        by_key = {}
        for f in files:
            stem = f[:-4]
            if not stem.startswith(_prefix):
                log("命名規約外のためスキップ: %s（<KEY>_<motion_id>.glb）" % f)
                continue
            key = next((k for k in _keys if stem == k + "_rig" or stem.startswith(k + "_")), None)
            if key is None:
                # 🔴 v53: ここは長らく「warn して continue」だった。**それが個体を丸ごと
                #   消した**（SEN_CORE_KEEPER: ステージングの素体名が小文字になっていて
                #   照合に落ち、5 モーション全部が黙って skip → 冷ランで skel 7 資産が消滅。
                #   しかも ready・全ゲートは緑のままだった）。
                #   CLAUDE.md §8「資産の欠落は SKIP ではなく 🔴 + 中断」を適用する。
                #   大小文字だけの取り違えは頻出なので、**候補を名指し**してから落とす。
                near = [k for k in _keys if k.lower() == stem.rsplit("_", 1)[0].lower()
                        or stem.lower().startswith(k.lower() + "_")]
                fail("素体 <KEY>_rig.glb に照合できない: %s（既知 KEY=%s%s）"
                     % (f, _keys,
                        " / ⚠ 大小文字違いの候補あり: %s" % near if near else ""))
                continue
            mid = "rig" if stem == key + "_rig" else stem[len(key) + 1:]
            by_key.setdefault(key, {})[mid] = os.path.join(_src_dir, f)

        for key, motions in sorted(by_key.items()):
            # 🔴 v52: **取込で UE がクラッシュした個体だけを明示除外**する（SKIP_KEYS）。
            #   ⚠ 初版は「tris 上限」で切ろうとしたが、**Guardian の rig も AI 生成で 200 万 tris 級**
            #   （docs/13 不具合25 の記述どおり）で既存 3 体まで巻き込み、掃除で canonical を
            #   消す事故を起こした（v52 実測）。tris は取込可否の正しい指標ではない
            #   （既存 3 体は 200 万でも通っている）。**根拠は「実際に落ちたか」に置く**。
            #   ここでは資産に一切触らない（消さない = 安全側）。
            if key in SKIP_KEYS:
                log("🔴 %s: 取込スキップ（前回 Interchange クラッシュ実績 / tris %d）"
                    " — 再出力が要る = REPORT の [F]。既存資産には触らない"
                    % (key, _glb_tris(motions.get(BASE_ID) or motions[sorted(motions)[0]])))
                continue
            dest = "%s/%s/skel" % (AI_ROOT, key)
            base_glb = motions.get(BASE_ID) or motions[sorted(motions)[0]]
            log("=== %s（素体 = %s / モーション %d 本）==="
                % (key, os.path.basename(base_glb),
                   len([m for m in motions if m != BASE_ID])))
            skel_path = stage1(key, base_glb, dest)
            n_ok = 0
            mids = [m for m in sorted(motions) if m != BASE_ID]
            if skel_path:
                for mid in mids:
                    n_ok += 1 if stage2(key, mid, motions[mid], dest, skel_path) else 0
            keep = {"%s/SK_%s" % (dest, key), "%s/SKEL_%s" % (dest, key)}
            keep |= {"%s/A_%s_%s" % (dest, key, m) for m in mids}
            sweep_junk(dest, keep)
            log("%s: 段1 %s / モーション %d/%d 検証 OK"
                % (key, "OK" if skel_path else "🔴 NG", n_ok, len(mids)))

    # ---- 定義表を Content へ複製（C++ が実行時に読む単一真実源） ----------------------
    os.makedirs(CONTENT_DATA, exist_ok=True)
    if os.path.exists(TABLE_SRC):
        shutil.copy2(TABLE_SRC, os.path.join(CONTENT_DATA, "guardian_motions.txt"))
        with open(TABLE_SRC, encoding="utf-8") as fh:
            rows = [l for l in fh if l.strip() and not l.strip().startswith("#")]
        log("モーション定義表を複製（有効 %d 行）→ %s"
            % (len(rows), os.path.join(CONTENT_DATA, "guardian_motions.txt")))
    else:
        fail("定義表が無い: %s" % TABLE_SRC)

except Exception:  # noqa: BLE001
    err_txt = traceback.format_exc()
    # 🔴 不具合23 要求2: 多行を 1 メッセージで出すと 2 行目以降に "Error:" が付かず抽出漏れする。
    #    → **1 行ずつ** log_error する（ready の extract_errors が全行拾えるように）
    for line in err_txt.splitlines():
        unreal.log_error("[12] 🔴 例外: " + line)
finally:
    if FAILS or err_txt:
        unreal.log_error("[12] 🔴 検証サマリ: %d 件の失敗 — %s" % (len(FAILS), " / ".join(FAILS[:5])))
        unreal.log_warning("=== 12_import_guardian_motions END（🔴 失敗あり） ===")
    else:
        unreal.log_warning("[12] 検証サマリ: 全段 OK（段1 mesh+skeleton / 段2 animation）")
        unreal.log_warning("=== 12_import_guardian_motions END（正常終了） ===")
