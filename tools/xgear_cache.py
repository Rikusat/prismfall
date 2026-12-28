#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""xgear_cache.py — v53 §3: `ready` の**省略**を安全に行うための唯一の判定器。

🔴 このプロジェクトは**キャッシュで 2 度焼かれている**:
   - 不具合34: `copy2` が mtime を保存 → UBT が「古い」と誤判定して再コンパイルせず、
     [PERFW] 計測器が**黙ってバイナリから消えた**。
   - 不具合52: `make_simple_mat` の「存在したら早期 return」で、材のパラメータ改訂が
     **永久に反映されなかった**（機雷がクリーム玉のまま / SPRINTER が旧 512 テクスチャのまま）。

同じ穴を三度掘らないため、docs/52 §3a が**省略の三条件**を先に縛った。本モジュールは
その三条件を**構造として**実装する（呼び出し側が守り忘れられない形にする）:

  1. **内容ハッシュで判定する**（mtime・存在の有無で判定しない）
     → 入力ダイジェスト = スクリプト本体 + 宣言した入力ファイル群 + 効く環境変数。
  2. **スキップ後に成果物そのものを読んで検査する**（キャッシュのメタ情報を信じない）
     → 受領書に記録した成果物を**実際に開いて**ダイジェストを取り直し、件数まで突き合わせる。
        1 件でも欠け／増え／変わっていたら **自動でフル実行へフォールバック**。
  3. **スキップした事実と根拠をログに出す**（silent skip 禁止）
     → `explain()` が必ず理由を返す。呼び出し側は理由を必ず印字する。

さらに本作固有の穴を 2 つ塞ぐ:
  - **成果物 0 件の受領書を書かない**。0 件の受領書は「常に検証を通る」= 永久 silent skip になる。
  - **依存関係**: 上流スクリプトが実際に走った回は、下流を skip させない
    （02 が資産を入れ直した後の 10/11/13 は必ず走る）。

ダイジェストの取り方 = `asset_ledger.py` と同じ **fast 方式（bytes + 先頭/末尾 1MiB）**。
成果物は 4.28 GB / 435 ファイルあり全読みは秒を食うが、fast なら実読 ≈0.5 GB で済む。
**メタ情報ではなく中身を読んでいる**ので条件 2 を満たす（サイズだけの比較とは別物）。
"""
from __future__ import annotations

import fnmatch
import glob
import hashlib
import json
import os
import sys

for _s in (sys.stdout, sys.stderr):
    try:
        _s.reconfigure(errors="replace")
    except Exception:  # noqa: BLE001
        pass

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CONTENT = r"C:\UE\XGear5\Content\XGear"
RECEIPT_DIR = r"C:\UE\XGear5\Saved\cc_receipts"
CHUNK = 1024 * 1024   # 先頭/末尾 1MiB（asset_ledger と同じ）

SCHEMA = 3   # 受領書の書式版。上げると全受領書が無効化される（安全側 = 必ず走る）

# ---------------------------------------------------------------- 宣言表
# 🔴 入力は**広めに宣言する**（狭くして取りこぼすと「黙って古いまま」= 不具合52 の再来）。
#    広すぎて余計に走るのは、遅いだけで嘘は出ない。安全側はこちら。
INPUTS = {
    "02_import_ai_assets.py": ["assets/ai_processed/*.glb"],
    # 🔴 v197 §1b: F-1 の建材 = 平坦版 field（一方向工程の出力）+ cry1。平坦版が変われば 07 は必ず走る。
    "07_build_field.py": ["assets/ai_processed/field/field_f1_flat.glb", "assets/crystals/ai3d/*.glb",
                          "data/field_f1_flat.json"],
    "10_build_f2.py": ["assets/ai_processed/*.glb", "assets/crystals/ai3d/*.glb",
                       "assets/ai_models/*.glb"],
    # 🔴 v115: GEAR_* を宣言に足す。これが無いと**新しい機体を置いても工程が省略される**
    #   （docs/52 §3 = 省略の三条件「内容ハッシュで判定」が、宣言から漏れた資産に効かない）。
    "11_reimport_gears.py": ["assets/ai_processed/GM_*_ai.glb",
                             "assets/ai_processed/GEAR_*_ai.glb",
                             "assets/ai_processed/emissive_masks/*.png"],
    "12_import_guardian_motions.py": ["data/guardian_motions.txt", "data/active_pe.txt"],
    "13_build_king_gate_mat.py": [],          # 手続きのみ（実質の入力 = 02 の成果物 = 依存で表現）
    "14_import_ui_thumbs.py": ["assets/ui/gear_select/*"],
    # 🔴 v136: 入力は**スクリプト自身だけ**（外部資産を読まない純生成の工程）。
    #   それでも宣言する = 工程を書き換えたら必ず作り直される（= 省略の三条件①）。
    "15_build_vertex_emissive.py": ["tools/ue/15_build_vertex_emissive.py"],
    # 🔴 v201 ③: 材質の roughness の床。入力はスクリプト自身（マスター材へ Lerp を挟む・glTF の親を /Game へ複製して張り替える）。
    #   挟む相手（10 / 11 のマスター材・12 のスケルタル資産の MIC）は依存で表す。
    "16_build_look_roughness.py": ["tools/ue/16_build_look_roughness.py"],
    # 🔴 C-2: CORE CONQUEST の盤面。入力 = tools/cc_layout.py の生成物（配置ファイルが変われば JSON が変わり、17 は必ず走る）
    "17_build_cc_basin.py": ["data/cc_*.build.json"],
    # 🔴 C-2N-B: 設計の道具の形をそのまま建てる盤面（builder = kit）。入力 = 建材の JSON（設計の内容ハッシュを持つ）とスクリプト自身
    "18_build_cc_kit.py": ["data/cc_*.build.json", "tools/ue/18_build_cc_kit.py"],
    # 🔴 C-2N-D: 盤面の資産の取り込み（CC の列だけ）。入力 = conform 済みの glb とスクリプト自身（PRISMFALL の 02 の入力 assets/ai_processed/*.glb の外）
    "20_import_cc_kit.py": ["assets/ai_processed/cc_kit/*.glb", "tools/ue/20_import_cc_kit.py"],
    # 🔴 L-A ビット 2: LUT の取り込み（入力 = LUT の表とスクリプト自身）
    "19_build_look_la.py": ["data/look/LUT_*.png", "tools/ue/19_build_look_la.py"],
    # 🔴 完成フェーズ 段 4: CC の見えの器の材（入力 = スクリプト自身）
    "21_build_cc_view_emissive.py": ["tools/ue/21_build_cc_view_emissive.py"],
    # 🔴 段 6 c: Niagara の効果（入力 = スクリプト自身 + 効果の表を持つ C++ = 表を変えたら必ず作り直す）/ 段 6 b: HUD の UI 用の材
    "22_build_cc_vfx.py": ["tools/ue/22_build_cc_vfx.py", "tools/ue/cpp_src/XGear/XGearCCVfxBuild.cpp"],
    "30_build_cc_vfx2.py": ["tools/ue/30_build_cc_vfx2.py", "tools/vfx/x1_shaders.py", "tools/ue/cpp_src/XGear/XGearCCVfxBuild.cpp",
                            "tools/vfx/x2_shaders.py", "tools/vfx/x2_meshes.py", "tools/vfx/x2_textures.py"],   # 素材の回（docs/78 §5z-10）: 入力に足していなかった = 式を直したのに工程が飛ばされた（m1_c2）   # P1 VFX（docs/78 §5z-8）
    "23_build_cc_ui.py": ["tools/ue/23_build_cc_ui.py"],
    # 🔴 β P2（docs/94）: Ric の UI の部品 = 整えた生成物（ready が xgear_ui_prep.py を前に回す）とスクリプト自身。原本を差し替えたら必ず取り込み直す
    "25_import_cc_ui_parts.py": ["assets/ui/core_conquest/_game/*", "tools/ue/25_import_cc_ui_parts.py"],
    "24_build_cc_team_rim.py": ["tools/ue/24_build_cc_team_rim.py"],   # 段 7: 機体のチームの縁の光の材
    "27_import_cc_sfx.py": ["assets/audio/cc/new/*.wav", "data/audio/cc_sfx_manifest.json", "tools/ue/27_import_cc_sfx.py"],   # β 音の作り直し: 効果音の WAV
    # 🔴 音の第 2 段（docs/78 §5z-4）: 芯の音 37 個の WAV（版つき）+ 突合の表 + 設計（版の数の出どころ）+ スクリプト自身
    "28_import_cc_sfx2.py": ["assets/audio/cc/new2/*.wav", "data/audio/cc_sfx_manifest2.json", "data/audio/cc_sfx_specs2.json", "tools/ue/28_import_cc_sfx2.py"],
    "29_import_cc_sfx3.py": ["assets/audio/cc/new3/*.wav", "data/audio/cc_sfx_manifest3.json", "data/audio/cc_sfx_specs3.json", "tools/ue/29_import_cc_sfx3.py"],   # 音の第 3 段
    # 🔴 RI1 VFX の磨き込み（docs/96 §6.16・Rb 2026-12-23）: X5 の絵・網・材（名前の頭 X5）。段 30 の関数・前の式の頭（PRELUDE2）・杭と壁の形の元も入力に数える
    "33_build_cc_vfx5.py": ["tools/ue/33_build_cc_vfx5.py", "tools/ue/30_build_cc_vfx2.py", "tools/vfx/x5_build.py", "tools/vfx/x5_shaders.py", "tools/vfx/x1_shaders.py", "tools/vfx/x2_shaders.py",
                             "tools/vfx/x2_meshes.py", "tools/vfx/wall_crest.py", "tools/ue/cpp_src/XGear/XGearCCVfxBuild.cpp"],
    # 🔴 VFX の本作成・1 回目（docs/96 §6.25・Rb 2026-12-28）: X6 の絵・網・材（名前の頭 X6）。段 33・30 の関数・借りる式と網の道具・船体の元の glb の読み手（x5_build）も入力に数える
    "34_build_cc_vfx6.py": ["tools/ue/34_build_cc_vfx6.py", "tools/ue/33_build_cc_vfx5.py", "tools/ue/30_build_cc_vfx2.py", "tools/vfx/x6_build.py", "tools/vfx/x6_shaders.py", "tools/vfx/x5_build.py", "tools/vfx/x5_shaders.py",
                             "tools/vfx/x1_shaders.py", "tools/vfx/x2_shaders.py", "tools/ue/cpp_src/XGear/XGearCCVfxBuild.cpp"],
    "31_import_cc_voice.py": ["assets/audio/cc/voice/*.wav", "data/audio/cc_voice_manifest.json", "tools/ue/31_import_cc_voice.py"],   # Ric の音（ElevenLabs）
    "32_import_cc_amb.py": ["assets/audio/cc/amb/*.wav", "data/audio/cc_amb_manifest.json", "tools/ue/32_import_cc_amb.py"],   # Ric の環境音（ElevenLabs Sound Effects v3・docs/78 §5z-21）
    # ready の前段（UE を使わない工程）
    "motion_conform": ["assets/ai_processed/guardian_motions/*.glb",
                       "assets/ai_processed/pe_active_motions/*.glb"],
}

# 12 は**ステージング済み**モーション（motion_conform の出力）を読む。実際に読む物を入力にする。
STAGED_INPUT = {"12_import_guardian_motions.py": ["*.glb"]}

# 依存 = 「これが走った回は、自分も走る」（上流が資産を入れ直したら下流の前提が変わる）
DEPENDS_ON = {
    "07_build_field.py": ["02_import_ai_assets.py"],   # v197: 02 が資産を入れ直したら F1 も建て直す
    "10_build_f2.py": ["02_import_ai_assets.py"],
    "11_reimport_gears.py": ["02_import_ai_assets.py"],
    "13_build_king_gate_mat.py": ["02_import_ai_assets.py"],
    "12_import_guardian_motions.py": ["motion_conform"],
    "17_build_cc_basin.py": ["02_import_ai_assets.py"],   # C-2: 02 が機体・RELIC を入れ直したら盤面と機体の実測も作り直す
    "18_build_cc_kit.py": ["20_import_cc_kit.py"],         # 🔴 C-2N-D: 20 が資産を入れ直したら盤面のインスタンスと材も作り直す
    # 🔴 v201 ③: 上流がマスター材や MIC を作り直したら、床の Lerp / 親の張り替えを必ず掛け直す（冪等 = 既に済んでいれば何も保存しない）
    "16_build_look_roughness.py": ["02_import_ai_assets.py", "07_build_field.py", "10_build_f2.py", "11_reimport_gears.py",
                                   "12_import_guardian_motions.py"],
}

# 効く環境変数（設定されていたら**挙動が変わる**ものだけ = ダイジェストに混ぜる）
# 🔴 `XG_MOTION_SRC` は**入れない**。中身ではなく**パス文字列**なので、
#    ready の内側（設定済み）と外側の道具（未設定）で同じ受領書が別ダイジェストになり、
#    「書いた直後の受領書が自分で無効になる」= 永久に省略できない状態を作る（実測で踏んだ）。
#    参照先の中身は STAGED_INPUT が実ファイルとして hash しているので、安全性は落ちない。
ENV_KEYS = ("XG_REIMPORT", "XG_MOTION_REIMPORT", "XG_MOTION_REIMPORT_ANIM",
            "XG_ALLOW_MISSING_GLB", "XG_F2_TRACK", "XG_SKEL_SKIP",
            "XG_X5_TEX", "XG_X5_MESHES", "XG_X5_MATS", "XG_X6_TEX", "XG_X6_MESHES", "XG_X6_MATS")

# 成果物（UE プロジェクトの Content/XGear 相対）。**0 件になる宣言は受領書を書かせない**。
#   ⚠ 実配置は `AI/<key>/<key>_ai/{StaticMeshes,Textures,Materials}/*.uasset` の**深さ 4**。
#     `AI/*/*.uasset` では MI しか掴めず、**メッシュ/テクスチャの消失を検知できない**
#     （= 不具合51「旧 512 テクスチャが残ったまま」を再現しうる穴）→ 再帰で掴む。
ARTIFACTS = {
    "02_import_ai_assets.py": ["AI/**/*.uasset"],
    "07_build_field.py": ["F1/**/*.uasset", "Maps/XGear_F1.umap"],   # v197 §1b
    "10_build_f2.py": ["F2/**/*.uasset", "Maps/XGear_F2.umap", "Materials/*.uasset"],
    "11_reimport_gears.py": ["AI/*/masks/*.uasset", "Materials/M_XG_GearMask4.uasset",
                             "Materials/MI_GearMask4_*.uasset"],
    "12_import_guardian_motions.py": ["AI/*/skel/*.uasset"],
    "13_build_king_gate_mat.py": ["Materials/M_KingGateMask.uasset"],
    "14_import_ui_thumbs.py": ["UI/GearSelect/*.uasset"],
    "15_build_vertex_emissive.py": ["Materials/M_XG_VertexEmissive.uasset"],
    # 🔴 v201 ③: 16 が**その場で書き換える**材は 16 の持ち物にする（10 / 11 の受領書からは外す = 下の ARTIFACT_EXCLUDE）。
    #   Interchange の MIC（tripo_* = 親を /Game の複製へ張り替える）も 16 の持ち物。スケルタル資産の分（AI/*/skel/<rig>/Materials）は
    #   02 も 12 も見ていなかった階層 = ここで初めて持ち主が付く。
    "16_build_look_roughness.py": ["Materials/MPC_XGearLook.uasset", "Materials/M_XGLook_*.uasset", "Materials/MI_XGLook_*.uasset",
                                   "Materials/M_XGear_Crystal.uasset", "Materials/M_XG_GearMask4.uasset",
                                   "Materials/M_XG_GearCore4.uasset", "AI/*/skel/*/Materials/*.uasset",
                                   "AI/*/*/Materials/*.uasset", "F1/*/Materials/*.uasset", "F2/*/Materials/*.uasset"],
    # 🔴 C-2: CORE CONQUEST の盤面（レベル・材・機体の実測ファイル）
    "17_build_cc_basin.py": ["Maps/XGear_CC_*.umap", "CC/**/*.uasset", "Data/cc_gears.gen.txt"],
    # 🔴 C-2N-B: 設計の道具の盤面（マップ名は XGear_CCK_* = 17 の XGear_CC_* と重ならない）
    "18_build_cc_kit.py": ["Maps/XGear_CCK_*.umap", "CC/Kit/**/*.uasset", "CC/KitMaterials/*.uasset"],
    # 🔴 C-2N-D: 盤面の資産（20 = CC/KitAssets/<鍵>/ の StaticMesh・テクスチャ・Interchange の材）
    "20_import_cc_kit.py": ["CC/KitAssets/**/*.uasset"],
    # 🔴 L-A ビット 2: LUT（/Game/XGear/Look）
    "19_build_look_la.py": ["Look/*.uasset"],
    "21_build_cc_view_emissive.py": ["Materials/M_XG_CCViewEmissive.uasset"],
    "22_build_cc_vfx.py": ["VFX/*.uasset"],
    "30_build_cc_vfx2.py": ["VFX2/*.uasset"],
    "33_build_cc_vfx5.py": ["VFX2/*_X2_X5*.uasset"],   # RI1 VFX の磨き込みの資産だけ（段 30 の側は下の除外で数えない）
    "34_build_cc_vfx6.py": ["VFX2/*_X2_X6*.uasset"],   # VFX の本作成・1 回目の資産だけ（同じく段 30 の側は下の除外で数えない）
    "23_build_cc_ui.py": ["UI/M_CC_UI_Plate.uasset"],
    "25_import_cc_ui_parts.py": ["UI/CC/*.uasset"],
    "24_build_cc_team_rim.py": ["Materials/M_CC_TeamRim.uasset", "Materials/M_CC_TeamTint.uasset", "Materials/M_CC_AllySil.uasset"],   # p228: 壁越しの味方の影の材   # p226: 色の殻の材（欠けると色分けが出ない）
    "27_import_cc_sfx.py": ["Audio/CC/*.uasset"],   # β 音の作り直し: /Game/XGear/Audio/CC の SoundWave
    "28_import_cc_sfx2.py": ["Audio/CC2/*.uasset"],  # 音の第 2 段: /Game/XGear/Audio/CC2 の SoundWave（第 1 段の置き場とは別）
    "29_import_cc_sfx3.py": ["Audio/CC3/*.uasset"],  # 音の第 3 段: /Game/XGear/Audio/CC3 の SoundWave（前の段の置き場とは別）
    "31_import_cc_voice.py": ["Audio/Voice/*.uasset"],  # Ric の音: /Game/XGear/Audio/Voice の SoundWave
    "32_import_cc_amb.py": ["Audio/Amb/*.uasset"],  # Ric の環境音: /Game/XGear/Audio/Amb の SoundWave（7 本）
    # motion_conform の成果物は Content ではなく Saved/motion_conform（root を呼び出し側が渡す）
    "motion_conform": ["*.glb"],
}
# 他スクリプトの領分は自分の成果物から外す（無関係な再実行の連鎖を減らす。安全性は落とさない
# = 外した分は当の持ち主の受領書が見ている）
ARTIFACT_EXCLUDE = {
    # 🔴 v53 実測: Interchange の二段取込は `AI/<key>/skel/<motion>/…` と**さらに一段掘る**。
    #    `AI/*/skel/*.uasset` だけでは深い階層を除外できず、02 が 12 の領分を見てしまい
    #    「12 が走ると 02 も走る（→ 依存で 10/11/13 も走る）」という無駄な連鎖が起きた。
    #    安全側（走りすぎ）ではあるが、所有の境界は正しく引く。
    "02_import_ai_assets.py": ["AI/*/skel/**/*.uasset", "AI/*/masks/**/*.uasset",
                               "AI/*/skel/*.uasset", "AI/*/masks/*.uasset",
                               "AI/*/*/Materials/*.uasset"],   # v201 ③: Interchange の MIC は 16 が親を張り替える = 16 の持ち物
    "07_build_field.py": ["F1/*/Materials/*.uasset"],          # 同上
    # 🔴 v201 ③: 16 が Lerp を挟む材・16 が作る材は 16 の受領書が見る（10 が作る M_XG_GearCore4 は「無ければ作る」なので、
    #   消えた場合は 16 の実読検査が落ち、16 が走って「マスター材が無い」で 🔴 中断する = 黙って通らない）
    "10_build_f2.py": ["Materials/M_XG_GearMask4.uasset", "Materials/MI_GearMask4_*.uasset",
                       "Materials/M_KingGateMask.uasset",
                       "Materials/MPC_XGearLook.uasset", "Materials/M_XGLook_*.uasset", "Materials/MI_XGLook_*.uasset",
                       "Materials/M_XGear_Crystal.uasset", "Materials/M_XG_GearCore4.uasset",
                       "Materials/M_XG_CCViewEmissive.uasset",   # 完成フェーズ 段 4: 21 の領分（CC の材を足しても PRISMFALL の 10 を走らせない）
                       "F2/*/Materials/*.uasset"],
    "11_reimport_gears.py": ["Materials/M_XG_GearMask4.uasset"],
    "17_build_cc_basin.py": ["CC/Kit/**/*.uasset", "CC/KitMaterials/*.uasset",   # C-2N-B: 18 の領分
                             "CC/KitAssets/**/*.uasset"],                        # 🔴 C-2N-D: 20 の領分
    # RI1 VFX の磨き込み: 名前の頭 X5 は段 33 の持ち物（段 30 の受領書から外す）
    "30_build_cc_vfx2.py": ["VFX2/*_X2_X5*.uasset", "VFX2/*_X2_X6*.uasset"],   # X6 = 段 34 の持ち物
}


# ---------------------------------------------------------------- 基本
def fast_digest(path: str) -> str | None:
    """中身を読むダイジェスト（bytes + 先頭/末尾 1MiB）。読めなければ None。"""
    try:
        sz = os.path.getsize(path)
        h = hashlib.sha256()
        h.update(str(sz).encode())
        with open(path, "rb") as f:
            h.update(f.read(CHUNK))
            if sz > CHUNK * 2:
                f.seek(-CHUNK, os.SEEK_END)
                h.update(f.read(CHUNK))
        return h.hexdigest()
    except OSError:
        return None


def _expand(patterns, root):
    out = []
    for p in patterns:
        out.extend(glob.glob(os.path.join(root, p.replace("/", os.sep)), recursive=True))
    return sorted({os.path.normcase(os.path.abspath(p)) for p in out if os.path.isfile(p)})


def _digest_set(files, root):
    """(件数, 全体ハッシュ, {相対パス: ダイジェスト}) を返す。"""
    h = hashlib.sha256()
    per = {}
    for p in files:
        rel = os.path.relpath(p, root).replace(os.sep, "/")
        d = fast_digest(p) or "MISSING"
        per[rel] = d
        h.update(rel.encode("utf-8", "replace"))
        h.update(d.encode())
    return len(files), h.hexdigest(), per


def input_digest(script: str, staged_dir: str = "") -> tuple[str, int]:
    """入力ダイジェスト = スクリプト本体 + 宣言入力 + ステージング入力 + 環境変数。"""
    h = hashlib.sha256()
    h.update(f"schema{SCHEMA}".encode())
    sp = os.path.join(REPO, "tools", "ue", script)
    if not os.path.exists(sp):
        sp = os.path.join(REPO, "tools", script)   # motion_conform 等の擬似キー用
    if os.path.exists(sp):
        h.update((fast_digest(sp) or "MISSING").encode())
    n = 0
    for p in _expand(INPUTS.get(script, []), REPO):
        h.update(os.path.relpath(p, REPO).replace(os.sep, "/").encode("utf-8", "replace"))
        h.update((fast_digest(p) or "MISSING").encode())
        n += 1
    if staged_dir and script in STAGED_INPUT and os.path.isdir(staged_dir):
        for p in _expand(STAGED_INPUT[script], staged_dir):
            h.update(os.path.basename(p).encode("utf-8", "replace"))
            h.update((fast_digest(p) or "MISSING").encode())
            n += 1
    for k in ENV_KEYS:
        v = os.environ.get(k)
        if v is not None:
            h.update(f"{k}={v}".encode("utf-8", "replace"))
    return h.hexdigest(), n


def artifact_scan(script: str, root: str = CONTENT):
    """成果物の実ファイル一覧（除外適用後）。"""
    pats = ARTIFACTS.get(script)
    if pats is None:
        return None
    files = _expand(pats, root)
    ex = ARTIFACT_EXCLUDE.get(script, [])
    if ex:
        exf = set(_expand(ex, root))
        files = [p for p in files if p not in exf]
    return files


def _receipt_path(script):
    return os.path.join(RECEIPT_DIR, script.replace(".", "_") + ".json")


# ---------------------------------------------------------------- 判定
def explain(script: str, staged_dir: str = "", ran_this_session=(), root: str = CONTENT):
    """(skip 可否, 理由文字列) を返す。**理由は必ず返る**（silent skip 禁止 = 条件3）。"""
    for up in DEPENDS_ON.get(script, []):
        if up in ran_this_session:
            return False, f"上流 {up} が走った（前提が変わったので下流も走らせる）"
    rp = _receipt_path(script)
    if not os.path.exists(rp):
        return False, "受領書なし（初回・または受領書を消した）"
    try:
        with open(rp, encoding="utf-8") as f:
            r = json.load(f)
    except (OSError, ValueError) as e:
        return False, f"受領書が読めない（{e!r}）"
    if r.get("schema") != SCHEMA:
        return False, f"受領書の書式が旧版（{r.get('schema')} != {SCHEMA}）"
    cur, n_in = input_digest(script, staged_dir)
    if r.get("inputs") != cur:
        return False, f"入力ハッシュ不一致（宣言入力 {n_in} 件 / 前回 {str(r.get('inputs'))[:12]}… → 今回 {cur[:12]}…）"

    # ---- 条件2: 成果物そのものを読んで検査する ------------------------------------
    rec = r.get("artifacts") or {}
    if not rec:
        return False, "受領書に成果物 0 件（常に通る受領書は作らない = 永久 silent skip の防止）"
    files = artifact_scan(script, root)
    if files is None:
        return False, "成果物の宣言がない"
    now = {}
    for p in files:
        now[os.path.relpath(p, root).replace(os.sep, "/")] = None
    if len(now) != len(rec):
        return False, f"成果物の件数が違う（受領書 {len(rec)} → 実在 {len(now)}）"
    bad = None
    for rel, want in rec.items():
        ap = os.path.join(root, rel.replace("/", os.sep))
        got = fast_digest(ap)
        if got != want:
            bad = rel if got is not None else rel + "（不在）"
            break
    if bad:
        return False, f"成果物が期待と違う: {bad}"
    return True, f"内容ハッシュ一致（入力 {n_in} 件）/ 成果物 {len(rec)} 件を**実読**して検証 OK"


def write_receipt(script: str, staged_dir: str = "", root: str = CONTENT):
    """実行が成功した直後に呼ぶ。成果物 0 件なら**書かない**（永久 skip の芽を摘む）。"""
    files = artifact_scan(script, root)
    if files is None:
        return False, "成果物の宣言がない → 受領書を書かない（毎回走る）"
    if not files:
        return False, "🔴 成果物 0 件 → 受領書を書かない（0 件の受領書は常に検証を通ってしまう）"
    n, _, per = _digest_set(files, root)
    cur, n_in = input_digest(script, staged_dir)
    os.makedirs(RECEIPT_DIR, exist_ok=True)
    with open(_receipt_path(script), "w", encoding="utf-8") as f:
        json.dump({"schema": SCHEMA, "script": script, "inputs": cur,
                   "n_inputs": n_in, "artifacts": per}, f, ensure_ascii=False, indent=1)
    return True, f"受領書を記録（入力 {n_in} 件 / 成果物 {n} 件）"


def invalidate(script: str = ""):
    """--force / --cold 用。script 省略で全消し。"""
    if not os.path.isdir(RECEIPT_DIR):
        return 0
    n = 0
    for f in os.listdir(RECEIPT_DIR):
        if script and f != os.path.basename(_receipt_path(script)):
            continue
        try:
            os.remove(os.path.join(RECEIPT_DIR, f))
            n += 1
        except OSError:
            pass
    return n


# ---------------------------------------------------------------- 自己検査
def _selftest():
    """`py -3 tools/xgear_cache.py --selftest` — 宣言表の健全性を機械検査する。

    🔴 「変更 → 必ず走る」を守るには、まず**宣言表そのもの**が壊れていないことが要る。
    """
    bad = []
    for s in INPUTS:
        if s == "motion_conform":
            continue
        if not os.path.exists(os.path.join(REPO, "tools", "ue", s)):
            bad.append(f"INPUTS に実在しないスクリプト: {s}")
    for s in ARTIFACTS:
        if s not in INPUTS:
            bad.append(f"ARTIFACTS にあるが INPUTS に無い: {s}")
        if s == "motion_conform":
            continue   # root が実行時決定（Saved/motion_conform）なのでここでは走査しない
        files = artifact_scan(s)
        if files is not None and len(files) == 0:
            bad.append(f"⚠ 成果物 0 件（未ビルド or 宣言ミス）: {s} ← 受領書は書かれない = 毎回走る")
    for s in DEPENDS_ON:
        for up in DEPENDS_ON[s]:
            if up not in INPUTS:
                bad.append(f"DEPENDS_ON の上流が未知: {s} → {up}")
    for s in sorted(set(INPUTS) - {"motion_conform"}):
        d1, n1 = input_digest(s)
        d2, _ = input_digest(s)
        if d1 != d2:
            bad.append(f"入力ダイジェストが非決定的: {s}")
        print(f"  {s:34s} 入力 {n1:4d} 件 / digest {d1[:12]}… / 成果物 "
              f"{len(artifact_scan(s) or []):4d} 件")
    for b in bad:
        print("  " + b)
    hard = [b for b in bad if not b.startswith("⚠")]
    print(("🔴 NG %d 件" % len(hard)) if hard else "✅ 宣言表の自己検査 OK")
    return 1 if hard else 0


if __name__ == "__main__":
    if "--selftest" in sys.argv:
        sys.exit(_selftest())
    if "--invalidate" in sys.argv:
        print("受領書を %d 件削除" % invalidate())
        sys.exit(0)
    print(__doc__)
