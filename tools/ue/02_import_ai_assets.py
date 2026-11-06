"""
P2 タスク2+3 — AI 資産の一括インポート + Nanite 有効化 + マテリアルインスタンス割当
（UE エディタの Python コンソールで実行 / 再実行可能・冪等）

前提: 01_build_master_material.py (v2) 実行済み / glTF Importer 有効 /
      🔴 Uniform Scale = 100（m→cm）でインポートされること（APEX 疎通時と同じ設定）。

v3 (2026-08-14b) — 「v2 再実行後も白・割当ログが出ない」の実測を受けた修正:
  ① 🔴 オーバーライド方式を変更: MEL の set_material_instance_texture_parameter_value を
     やめ、MI の texture_parameter_values 配列を【直接セット】する。
     配列エントリ自体がオーバーライド（= MI エディタのチェックボックス ON と同値）なので、
     「値は入るがオーバーライドフラグが立たない」疑いを構造的に排除する。
  ② 🔴 セット後に get_material_instance_texture_parameter_value で【読み戻し検証】し、
     渡したテクスチャとパスが一致するかを体ごとにログ出力（自己申告でなく実測）。
  ③ 🔴 開始/終了バナー（log_warning = 黄色）+ 実行ファイルパス（__file__）を出力。
     「どのバージョンのどのファイルが実行されたか」を Output Log で機械的に確定できる。
     ⚠ v2 の報告ループは無条件実行なので、v2 が走っていればログは必ず出るはず。
       出ていない = 実行された 02 が v2 ではない（別コピー / Recent の旧エントリ）か、
       Output Log の検索語ズレ（v2 の実フォーマットは「[体名] OK」で「OK: 体名」ではない）。
  ④ 体ごとに処理開始行を即時ログ（クラッシュ位置の特定用）。MI の親のパスも実測出力。

v2 からの継続分: 突合の部分一致+別名対応 / 親の毎回張り直し / ORM sRGB オフ・
Normal Compression 強制 / 突合失敗時の Texture2D 全名出力。

やること（対象 13 GLB = Point Enemy 7 + 機体進化 6）:
  ① assets/ai_processed/*.glb → /Game/XGear/AI/{Key}/ へ自動インポート
  ② 各 StaticMesh に Nanite 有効化
  ③ M_XGear_Crystal のインスタンス MI_XGear_{Key} を作り、テクスチャを割当・メッシュに適用
"""

import os

import unreal

VER = "v3 (2026-08-14b)"
try:
    _self = __file__
except NameError:
    _self = "(不明 — コンソール直接実行)"
unreal.log_warning(f"=== 02_import_ai_assets {VER} START === file={_self}")

REPO = r"C:\Users\佐藤　陸\prismfall\prismfall"          # ← 環境が違う場合ここだけ直す
SRC = os.path.join(REPO, "assets", "ai_processed")
DST_ROOT = "/Game/XGear/AI"
MAT = "/Game/XGear/Materials/M_XGear_Crystal"

# ══════════ 🔴 v190 §1b: EVO 機体のキーは**登録簿から導く**（べた書きしない）══════════
#   これが v190 で見つかった 2 つ目の穴:
#     v174（leviathan）も v179（SLP）も、**この列に手で 1 行足して**取り込んでいた。
#     = 新しい色が置かれても、ここを編集しない限り**入力集合に入らない**。
#     yellow_baloon はまさにそれで、content 工程が「内容ハッシュ一致 = SKIP」と言い続けた
#     （工程の省略判定は正しく、**yellow を入力として知らなかった**だけ）。
#   🔴 docs/65 §1.2「件数を決め打ちしない」の違反。資産が増えてもコードを触らない形にする。
#   → data/evo_models.txt（採用行 + 候補行の両方）からキーを作る。
#     キー = ファイル名の拡張子を外して大文字化（既存の命名と同じ規則）。
def _evo_keys_from_registry():
    """登録簿のファイル名からキー列を作る（採用・候補の両方。取り込みは候補にも要る）。"""
    import re as _re
    reg = os.path.join(REPO, "data", "evo_models.txt")
    out = []
    if not os.path.exists(reg):
        unreal.log_warning("[02] 🔴 登録簿が無い: %s" % reg)
        return out
    with open(reg, encoding="utf-8", errors="replace") as fh:
        for ln in fh:
            ln = ln.strip()
            if ln.startswith("#pending "):
                continue
            body = ln[1:].strip() if ln.startswith("#") else ln   # 候補行（# 始まり）も拾う
            if not body or "|" not in body:
                continue
            fld = [x.strip() for x in body.split("|")]
            if len(fld) < 3 or not fld[0].endswith("_baloon"):
                continue
            fn = fld[2]
            if not fn.lower().endswith(".glb"):
                continue
            # 🔴 原本（tris 1.4M 級）は取り込まない。註に「取り込まない」と書かれた行は飛ばす。
            if len(fld) > 3 and "取り込まない" in fld[3]:
                continue
            key = _re.sub(r"[^A-Za-z0-9]", "_", fn[:-4]).upper()
            if key not in out:
                out.append(key)
    return out


# ══════════ 🔴 C-2: CORE CONQUEST 専用機体の鍵は**原本の置き場の一覧から導く**（べた書きしない）══════════
#   docs/78 §5b「ファイル名 = ロール。登録簿を別に持たない」= assets/ai_models/core_conquest/gears/<ROLE>_01.glb が登録簿。
#   鍵 = CC_<ROLE>_01。読むのは受け入れ済みの assets/ai_processed/CC_<ROLE>_01_ai.glb（tools/cc_gear_intake.py が
#   1 機ずつ機首を測り、回転と原点だけで conform した物）。受け入れがまだなら下のループが 🔴 MISSING で止める
#   （黙ってプロキシにしない = docs/13 §16.5）。Ric が残り 2 機（SUPPORT / OPERATOR）を置けば、ここを触らずに載る。
def _cc_gear_keys():
    d = os.path.join(REPO, "assets", "ai_models", "core_conquest", "gears")
    if not os.path.isdir(d):
        return []
    return sorted("CC_" + os.path.splitext(f)[0].upper() for f in os.listdir(d) if f.lower().endswith(".glb"))


KEYS = _evo_keys_from_registry() + _cc_gear_keys() + [
    # Point Enemy 7
    "MON_CRYSTAL_SPIDER", "MON_SHARD_GOLEM", "MON_SHIELD_CRAB", "MON_PRISM_SENTRY",
    "MON_CRYSTAL_BEHEMOTH", "MON_CRUSHER_TITAN", "MON_APEX_OVERLORD",
    # （HARVESTER 枠は AI 版なし = P1 素体。WASP/MINION は未生成）
    # 機体進化 6（TIER0=GM_SPINNER は P1 素体のためここに含めない）
    "GM_EVO_01", "GM_EVO_02", "GM_EVO_03",
    "GM_EVO_R01", "GM_EVO_R02", "GM_EVO_R03",
    # 巡回者（2026-08-15 先行 conform / 全高 12.0 m = docs/00 §5g.2）
    "SEN_CRUSHER_WARDEN",
    # F-1 Guardian 2体（2026-08-16 暫定 P0-1 / KEEPER 10.0h / HOUND 差し渡し 8.0）
    "SEN_CORE_KEEPER", "SEN_VOID_LANCER", "MON_SHARD_HOUND",
    # v19: 王の扉（docs/30 §4.1 / 裁定 K-8 = 案D）。**テクスチャ分類は classify() が
    # Normal → ORM の順で判定するので "NormalGL" が ORM に誤配されない**（docs/16 §8j の罠）
    "KING_GATE_01",
    # v24: 王の柱（docs/30 §18 / docs/17 §K-06）
    "KING_PILLAR_01",
    # v25: 王の目（docs/30 §4.2）。**1 メッシュ = 瞳の分離なし** → 眼球ごと回して注視する
    "KING_EYE_01",
    # v29.1: turf ball 1号機（docs/31 v2.1 §5 の 3 手 = glb → registry → ready）
    "TURF_01_std",
    # v34.1: ブレード弾体 1号刃（docs/34 §1b。検品 = tris 3,270 / 原点=重心 / 無彩色 p90 彩度 0.144）
    "BLADE_01_std",
    # v35: セムテックス（docs/35。検品 = REPORT_v34_1 ■7 = tris 29,918 受理・無彩色 p90 0.036。
    # 寸法はランタイム正規化 SMTX_BodySpanM が担う = 資産無加工の verbatim 複製を processed へ）
    "SEMTEX_01_std",
    # v37.1: 三球ボーラスの球（docs/37 §1a。raw = capture_net/ が正典・検品 = tris 19,415
    # 〔目安 8k 超過 → PERFW 実測で採否 = blade/semtex と同法〕・無彩色・conform 0.2m 焼き）
    "NET_BALL_01",
    # v40 §4: 捕獲ドローン本体（docs/40 §4。raw = capture_drone/DRONE_01_std.glb が正典・
    # 検品 = tris 29,983〔規格 25k 超過 → Nanite に逃げず PERFW 実測で採否 = semtex/net_ball と同法〕・
    # 無彩色白・matrix 個体 ×1.8926 を conform で 1.0m へ焼き・上面マウント/下向きアームは規約位置で算出）
    "DRONE_01_std",
    # 🔴 v62-15 §1: フィールドアイテム 3 種（Ric 配置済み・v62-14 で検品 → 本版で取込）。
    #   raw = assets/ai_models/items/{boost,net,turf}/。**v46 §4 の受け入れ枠をここで解禁**した
    #   （旧枠は `item_speed/ITEM_SPEED_01` を想定していたが、実際に届いたのは
    #     `items/boost/ITEM_BOOST_01` = パスも名も違う。枠のコメントは実態へ書き換える）。
    #   検品（v62-14）= tris 15,250 / 14,527 / 14,744（上限 20k 内）・skin/bone/anim 0（静的）・
    #   最大辺 1.0（正規化済み）→ **verbatim 複製**（寸法はランタイム正規化が担う = KING_01 と同法）。
    #   🔴 原マテリアル保持（Tripo 焼き込みの単一スロット。勝手に再着色しない = King §3 同法）。
    "ITEM_BOOST_01",   # 加速（v62-12 §4 = 空中に出て撃たれて落ちる）
    "ITEM_NET_01",     # ネット強化（同上）
    "TURF_FUSED_01",   # 強化 turfball（v62-14 §3 = 融合後の姿）
    # 🔴 v55 §2b: 残骸粒の破片（Ric 生成・後日配置 = docs/54 §2b）。
    #   raw = assets/ai_models/debris_shard/SHARD_01.glb
    #   規格 = **0.18m conform** / 原点 = 重心 / tris ≤8,000（最大 16 個 × 複数執行 = 同時多数）/
    #        PBR / **無彩色発光**（色はランタイム注入）/ 出荷 uasset 実測 / AddToRoot
    #   到着 → 検品 → ai_processed へ → 下 1 行を解禁。
    #   ※ 未到着のままここを解禁しない（欠落ゲート XG_ALLOW_MISSING_GLB を黙らせない = docs/13 §16）
    #   ※ ランタイム側（XGearOrb）は**既に SHARD_01 を先に探す**ので、
    #     インポートさえ通れば C++ の変更なしで三角錐から差し替わる。
    # 🔴 v56: **生 glb は到着済み**（assets/ai_models/debris_shard/SHARD_01.glb・台帳登録済み）。
    #   ただし解禁は **ai_processed/SHARD_01_ai.glb（検品・conform 済み）**が要る。
    #   v57 検品: glb_inspect 実測 **tris 8,893 = 規格 8,000 の 11% 超過**。
    #   docs/54 §2b の上限は目安であり、確立済みの同法（semtex 29,918 / net_ball 19,415 /
    #   drone 29,983 = **目安超過 → PERFW 実測で採否**）に従って受理。
    #   同時多数の最悪（16 粒 × 複数執行）でも 14 万 tris 級 = Hell_Hound（144 万）の 1/10 以下。
    #   verbatim 複製（無加工・寸法はランタイム正規化 V56::DebrisSizeForEvo が担う = semtex と同法）。
    #   色はランタイム注入（XGearMakeGlowMid）なので無彩色要件は実機 glow_check で確認。
    "SHARD_01",
    # 🔴 v48 §4: マッシュ（Ric 生成・原色維持 = 赤/白が識別色・無彩色規約の対象外〔台帳明記〕。
    # verbatim 複製 = 寸法はランタイム正規化 MashSpanM が担う = semtex と同法）
    "ITEM_MASH_02",   # v51 §6b: 石像へ再作成（旧 01 は Ric 削除済み）
    # 🔴 v62 §4: 王（ボス本体）。docs/58 §4「王の降臨」。Ric 再出力 = **19,485 tris・静的・リグなし**
    #   （初版 1.5M は取込不可で [F] 再出力 → 16k 級で受領）。verbatim 複製 = 寸法/軸はランタイム
    #   正規化（AXGearKing が SM バウンズから目標 span へスケール = semtex/mash と同法・不具合36）。
    #   降臨/浮遊/眼追従/冠回転は手続きアニメ（蓋の眼 XGearKingLid を流用）。宝珠は結晶メッシュ流用。
    "KING_01",
    # 🔴 v62-6 §受け入れ: 王の宝珠（意匠差し替え）。Ric 生成 = 18,806 tris・静的・リグなし。
    #   AXGearKingOrb の描画メッシュを本資産へ（現行の SHARD/Cone 流用は退役・台帳保持）。
    #   verbatim 複製 = 寸法はランタイム正規化（KingOrbSpanM が担う = KING_01 と同法）。
    "KING_ORB_01",
    # 🔴 v198 §1: RELIC（docs/74 §2.1 / Ric 配置 2026-11-04 = assets/ai_models/relic/RELIC_01.glb）。
    #   検品（glb_inspect / 取込前に実測）= tris 23,544・静的（skin/bone/anim 0）・画像 3（Color/ORM/NormalGL）・
    #   raw bbox 0.373 × 0.987 × 0.419（最大辺 0.987 ≈ 正規化済み）・原点 ≈ 重心（y −0.059）。
    #   conform_static_front（回転のみ・BIN 不変）→ verbatim 複製。寸法はランタイム正規化（xgear.RelicSizeM が担う =
    #   KING_01 / ITEM 同法）。🔴 原マテリアル保持（金 = 資産の色のまま。質感は v201）。接地しない物体 = 浮く。
    "RELIC_01",
    # 🔴 v82 §2 受け入れ: セントリーガン（Ric 配置済み）。raw = assets/ai_models/killstreak/sentry/
    #   検品（取込前に実測 = Hell_Hound 144 万の前例があるため先に測る）:
    #     **tris 19,183**（上限 20k 内）/ **skins 0・animations 0 = 静的 → StaticMesh**/
    #     materials 1 / 最大辺 **0.998**（正規化済み）/ **長軸比 1.74**（球域 0.85〜1.18 の外）/
    #     bounds 中心 ≒ 原点（0, -0.003, -0.001）・**底 Z = -0.500 = 中心基準の資産**
    #   → **verbatim 複製**（無加工・寸法はランタイム正規化が担う = KING_01 と同法）。
    #   🔴 **原マテリアル保持**（塗り替えない）。白い発光線は UE 側で自機色に染める。
    #   🔴 接地オフセット: 中心基準なので **Anchor=Center** を明示して装着する（C-34 の再発防止）。
    "SENTRY_01",
    # 🔴 v100 §4 受け入れ: 中ボス CROWNBEARER（Ric 配置済み / docs/62 §3）。
    #   raw = assets/ai_models/king/CROWNBEARER_01.glb
    #   検品（取込前に実測 = Hell_Hound 144 万の前例があるため先に測る）:
    #     **tris 22,970** / **skins 0・animations 0 = 静的 → StaticMesh** /
    #     materials 1（tripo 原マテリアル）/ 最大辺 **1.000**（正規化済み）/
    #     **長軸比 1.80**（球域 0.85〜1.18 の外 = 球に見える懸念なし）/
    #     bounds 中心 ≒ 原点 (-0.001, 0.000, -0.001)・**底 Z = -0.279 = 中心基準の資産**
    #   🔴 **tris が 22,970 で「≤20k」の発注規格を 14.9% 超えているが reject しない。**
    #     正典 docs/13 §90 =「`tris_measured` は**予算超過でも reject しない** —
    #     UE 実測で問題が出た時のリメッシュ判断材料として記録するだけ」。
    #     前例も一致: SEMTEX_01_std **29,918** / Hell_hound_walk **25,599** が既に出荷済み、
    #     docs/39・40 の発注規格は **≤25,000**。KING_01 は 19,485。
    #     → **実測値を記録して受け入れる**（[F] として報告）。**勝手に減量もしない**。
    #   → **verbatim 複製**（無加工・寸法はランタイム正規化が担う = KING_01 と同法）。
    #   🔴 **原マテリアル保持**（塗り替えない）。
    #   🔴 接地オフセット: 中心基準なので **Anchor=Center** を明示（C-34 の再発防止）。
    "CROWNBEARER_01",
    # 🔴 v106 §3 受け入れ: 這い寄る鎖（Ric 配置済み / docs/63 §3.1 改訂）。
    #   raw = assets/ai_models/killstreak/chain/CHAIN_01.glb
    #   検品（取込前に実測）:
    #     **tris 22,235**（基準 docs/13 §90 + docs/39・40 = ≤25,000 → **内**）/
    #     **skins 0・animations 0 = 静的 → StaticMesh**（Serpentine リグは**無し**）/
    #     materials 1（tripo 原マテリアル・**塗り替えない**）/ 最大辺 **1.000**（正規化済み）/
    #     **長軸比 3.45**（細長い = 蛇の輪郭。球域 0.85〜1.18 の外）/
    #     **底 Z = -0.500 = 中心基準の資産** → **Anchor=Center** を明示（C-34 の再発防止）
    #   🔴 骨が無いので**這う動きは UE の手続き**で作る（狐の歩容と同じ原則 =
    #     位相を**進んだ距離**で進め、原理的に滑らない構造にする）。
    "CHAIN_01",
    # 🔴 v107 §2 受け入れ: 8 機目の機体（Ric 配置済み）。raw = assets/ai_models/gear/GEAR_08.glb
    #   検品（取込前に実測）:
    #     **tris 23,013**（基準 docs/13 §90 + docs/39・40 = ≤25,000 → **内**）/
    #     **skins 0・animations 0 = 静的 → StaticMesh**（リグ無し → 手続きで動かす）/
    #     materials 1（tripo 原マテリアル・**塗り替えない**）/ 最大辺 **0.981**（正規化済み）/
    #     **長軸比 2.04**（球域 0.85〜1.18 の外 = 至近で球に見える懸念なし）/
    #     **底 Z = -0.490 = 中心基準** → **Anchor=Center** を明示（C-34 の再発防止）
    #   正典名 = **SIEGE**（profile の Name 列。glb のファイル名は GEAR_08 のまま = Ric 配置を尊重）
    "GEAR_08",
    # 🔴 v115 §2 受け入れ: 9 機目の機体（Ric 配置済み）。raw = assets/ai_models/gear/GEAR_09.glb
    #   検品（取込前に実測）:
    #     **tris 21,792**（基準 docs/13 §90 + docs/39・40 = ≤25,000 → **内**）/
    #     **skins 0・joints 0・animations 0 = 静的 → StaticMesh**（リグ無し）/
    #     materials 1（tripo 原マテリアル・**塗り替えない**）/ 最大辺 **0.981**（正規化済み）/
    #     実寸 **0.647 × 0.242 × 0.981m**（GEAR_08 の 0.916 × 0.482 に対し断面 約 1/3 = 細身）/
    #     **底 Z = -0.490 = 中心基準** → 🔴 **Anchor=Center** を明示（C-34 の再発防止）
    #   正典名 = **CORONA**（profile の Name 列。glb のファイル名は GEAR_09 のまま = Ric 配置を尊重）
    #   性能枠 = **3-1-5**（射撃だけが 1/5 に未到達だった = 機械で名指しした唯一の空き軸）
    "GEAR_09",
]

PARAM = {"Color": "BaseColorTex", "ORM": "ORMTex", "NormalGL": "NormalTex"}


def classify(name):
    # 🔴 判定順は Normal → ORM → Color 固定: "orm" は "n(orm)al" の部分文字列なので、
    #    ORM を先に判定すると Normal テクスチャを ORM に誤配する
    n = name.lower()
    if "normal" in n:
        return "NormalGL"
    if "orm" in n or "roughness" in n or "metallic" in n or "occlusion" in n:
        return "ORM"
    if "color" in n or "albedo" in n or "diffuse" in n:
        return "Color"
    return None


def set_texture_overrides(mi, mapping):
    """mapping = {パラメータ名: Texture2D}。texture_parameter_values 配列を直接書く。
    配列エントリ自体がオーバーライドなので、フラグの立て忘れが構造的に起きない。"""
    arr = []
    for pname, tex in mapping.items():
        info = unreal.MaterialParameterInfo()
        info.set_editor_property("name", pname)
        pv = unreal.TextureParameterValue()
        pv.set_editor_property("parameter_info", info)
        pv.set_editor_property("parameter_value", tex)
        arr.append(pv)
    mi.set_editor_property("texture_parameter_values", arr)


at = unreal.AssetToolsHelpers.get_asset_tools()
eal = unreal.EditorAssetLibrary
mel = unreal.MaterialEditingLibrary
mat = eal.load_asset(MAT)
assert mat, "M_XGear_Crystal がありません。先に 01 (v2) を実行してください"

report = []
missing = []          # v26: 🔴 欠落は「SKIP」ではない（下記参照）
for key in KEYS:
    unreal.log(f"[{key}] 処理開始")
    glb = os.path.join(SRC, key + "_ai.glb")
    dst = f"{DST_ROOT}/{key}"
    row = {"key": key}
    try:
        if not os.path.exists(glb):
            # 🔴 v26: 以前はここで "SKIP (glb なし)" と言って**続行**していた。
            #    v26 で glb を git 管理から外した（docs/13 §16）ので、これは
            #    「新しい環境では全機が黙ってプロキシになる」経路になる = 不具合27 と同じ絵。
            #    **黙って甘くなる検査は黙って落ちる検査より危険**（CLAUDE.md §6）。
            row["result"] = "🔴 MISSING (glb なし)"
            missing.append(key)
            unreal.log_error(f"[02] 🔴 glb が無い: {glb} — docs/13 §16.3 の復旧手順へ")
            report.append(row)
            continue
        # ① インポート（冪等: 既存ならスキップ。作り直しは /Game/XGear/AI/{Key} を削除して再実行）
        existing = eal.list_assets(dst, recursive=True)
        meshes = [a for a in existing if eal.find_asset_data(a).asset_class_path.asset_name == "StaticMesh"] if existing else []
        if not meshes:
            task = unreal.AssetImportTask()
            task.filename = glb
            task.destination_path = dst
            task.automated = True
            task.save = True
            task.replace_existing = True
            at.import_asset_tasks([task])
            existing = eal.list_assets(dst, recursive=True)
            meshes = [a for a in existing if eal.find_asset_data(a).asset_class_path.asset_name == "StaticMesh"]
        assert meshes, "StaticMesh がインポートされていない"
        mesh = eal.load_asset(meshes[0])

        # ② Nanite 有効化（v33: 変更があったときだけメッシュを dirty 扱いにする）
        need_mesh_save = False
        ns = mesh.get_editor_property("nanite_settings")
        if not ns.get_editor_property("enabled"):
            ns.set_editor_property("enabled", True)
            mesh.set_editor_property("nanite_settings", ns)
            need_mesh_save = True
        row["nanite"] = True

        # ③ テクスチャ突合（部分一致・別名対応）
        texs = {"Color": None, "ORM": None, "NormalGL": None}
        all_tex_names = []
        for a in existing:
            ad = eal.find_asset_data(a)
            if ad.asset_class_path.asset_name == "Texture2D":
                n = str(ad.asset_name)
                all_tex_names.append(n)
                slot = classify(n)
                if slot and texs[slot] is None:
                    texs[slot] = (n, eal.load_asset(a))

        # 型の強制（ズレていると Sampler Type 不一致で白に戻る）
        if texs["ORM"] and texs["ORM"][1].get_editor_property("srgb"):
            texs["ORM"][1].set_editor_property("srgb", False)
            eal.save_loaded_asset(texs["ORM"][1])
        if texs["NormalGL"]:
            t = texs["NormalGL"][1]
            if t.get_editor_property("compression_settings") != unreal.TextureCompressionSettings.TC_NORMALMAP:
                t.set_editor_property("compression_settings", unreal.TextureCompressionSettings.TC_NORMALMAP)
                t.set_editor_property("srgb", False)
                eal.save_loaded_asset(t)

        # MI 作成 + 親の張り直し（01 v2 のマスター作り直しで親が外れているため毎回）
        mi_path = f"{dst}/MI_XGear_{key}"
        if eal.does_asset_exist(mi_path):
            mi = eal.load_asset(mi_path)
        else:
            mi = at.create_asset(f"MI_XGear_{key}", dst, unreal.MaterialInstanceConstant,
                                 unreal.MaterialInstanceConstantFactoryNew())
        mel.set_material_instance_parent(mi, mat)
        parent = mi.get_editor_property("parent")
        row["parent"] = parent.get_path_name() if parent else "🔴 None"

        # 割当（配列直接セット）→ 読み戻し検証
        mapping = {PARAM[slot]: texs[slot][1] for slot in PARAM if texs[slot]}
        set_texture_overrides(mi, mapping)
        mel.update_material_instance(mi)
        assign = {}
        for slot, pname in PARAM.items():
            if not texs[slot]:
                assign[slot] = "未検出"
                continue
            got = mel.get_material_instance_texture_parameter_value(mi, pname)
            if got and got.get_path_name() == texs[slot][1].get_path_name():
                assign[slot] = f"{texs[slot][0]} → {pname}: OK(読み戻し一致)"
            else:
                assign[slot] = (f"{texs[slot][0]} → {pname}: 🔴 NG(読み戻し = "
                                f"{got.get_path_name() if got else 'None'})")
        row["textures"] = assign
        if any(texs[s] is None for s in texs):
            row["texture2d_全名"] = all_tex_names   # 突合失敗の診断用

        # 🔴 v33 不具合35 根本対処（破損 3 件の共通窓）: 旧実装は毎コンテンツ実行で全メッシュを
        #    無条件 set_material + save していた（TURF_01=49MB 等）。エディタの強制終了・kill と
        #    重なると部分書き込み = uasset 破損（KING_PILLAR_01 / MON_SHARD_HOUND ×2 と同型）。
        #    割当が既に一致していれば**書かない** = 書き込み窓そのものを閉じる。
        for i in range(mesh.get_num_sections(0)):
            cur = mesh.get_material(i)
            if not cur or cur.get_path_name() != mi.get_path_name():
                mesh.set_material(i, mi)
                need_mesh_save = True
        if need_mesh_save:
            eal.save_asset(meshes[0])
        eal.save_asset(mi_path)
        good = all(texs[s] for s in texs) and all("OK" in v for v in assign.values())
        row["result"] = "OK" if good else "OK(要確認 — 上記の NG/未検出 参照)"
    except Exception as e:  # noqa: BLE001  1体の失敗で全体を止めない（報告して続行）
        row["result"] = "ERROR: " + repr(e)
    report.append(row)

unreal.log_warning(f"=== 02_import_ai_assets {VER} 結果 ===")
for r in report:
    unreal.log(f"[{r['key']}] {r.get('result')}  parent={r.get('parent', '-')}")
    for slot, msg in r.get("textures", {}).items():
        unreal.log(f"    {slot}: {msg}")
    if "texture2d_全名" in r:
        unreal.log(f"    Texture2D 全名: {r['texture2d_全名']}")
if missing:
    # 🔴 v26: 欠落があるまま「END」と言わない。ここを素通りさせると
    #    「ビルドは通ったが中身の無い版」で Ric に検収させることになる。
    unreal.log_error(
        f"[02] 🔴 glb 欠落 {len(missing)}/{len(KEYS)} 件: {', '.join(missing)}")
    unreal.log_error(
        "[02] 資産は git に入っていない（Ric 裁定 2026-08-20 / docs/13 §16）。"
        "`py -3 tools/asset_ledger.py --check` で台帳と突合し、docs/13 §16.3 で復旧すること")
    if os.environ.get("XG_ALLOW_MISSING_GLB") != "1":
        raise SystemExit(
            f"02_import_ai_assets: glb 欠落 {len(missing)} 件のため中断"
            "（意図的に進めるなら XG_ALLOW_MISSING_GLB=1）")
unreal.log_warning(f"=== 02_import_ai_assets {VER} END ===")
unreal.log("⚠ START〜END を丸ごと CC へ貼り付けてください（NG / 未検出 / ERROR 行が特に重要）")
unreal.log("次: XGear_AssetGallery を開き直して白の解消を確認 → Nanite 可視化 / stat fps")
