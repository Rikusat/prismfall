# -*- coding: utf-8 -*-
"""C-2N-D / C-2N-E: 置く物の一覧（設計の B.slots = 真実源）→ 資産のインスタンス（盤面の座標 m・向き・各軸の倍率）。export_ue が呼ぶ。

  資産の寸法 = conform 済みの assets/ai_processed/cc_kit/<鍵>_ai.glb を測る（L = glTF の X・T = Z・H = Y・原点 = 底の中心）。
  UE の軸（18 が確かめる）: L → X・T → Y・H → Z（glTF (X, Y, Z) → UE (X, Z, Y)·100 = 印 MARKER の写像と同じ）。向き = 盤面の東から反時計回り（UE の yaw = −向き）。
    → 局所の (u, v, h) の盤面の位置: (x + u·cosψ + v·sinψ, y + u·sinψ − v·cosψ, z + h)（ψ = 向き）

  🔴 置き方（種類ごと・Ric 裁定 2026-11-08・docs/78 §5b = 幾何 = CC の手続き / 有機 = 棚の資産）:
    構造物（柱・門・橋脚・遮蔽）= 資産の箱を設計の箱へ各軸で合わせる（比率が発注と違う物は cc_kit_intake が名指し）。C-2N-E: 既定は手続き生成・資産は CFG（xgear.CCKitAsset）
    縁（C-2N-E）: 🔴 積み石の塔（C-172）をやめた = 崖（CC_Cliff_01・02・03）を自然の比率で（雲海から平らな頂まで・伸ばさない）置く。
      崖の錨 = 縁の結晶の点（rim_anchor）。結晶は位置を変えない（crystal_gen のまま）= 崖の頂の平らな部分に載るよう、崖の高さ（z）を結晶の根元の下の面で決める。
      陣営の公平: 青と赤の写し（y の鏡）= 同じ崖・同じ大きさ・向きを鏡へ（−ψ）。東と西の写し（x の鏡）は別々に引く（飾り = C-2N-C の作法）。
      岩（CC_RimRock_01〜08）: 崖の足元（縁の置き場 rim_ring の位置 = 雲海の上の岩）・台地の縁・崖の頂の岩 = 散らす。
      遺跡・小物: 崖の頂（走れる面の外・遠景側）。柵の資産 = 届かない水道橋の床の縁の飾り（設計の rail の置き場）。遠景の巨大構造 = 候補（既定 OFF）。
    🔴 形が合わない物を黙って伸ばさない: 崖は等倍で高さが決まる（雲海 〜 頂 = 倍率が決まる）= 足跡の幅も等倍で決まる。
"""
import hashlib
import io
import math
import os
import random
import sys
import zlib

KIT = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(os.path.dirname(os.path.dirname(KIT)))
sys.path.insert(0, os.path.join(REPO, "tools"))
import cc_kit_intake as KI  # noqa: E402
import cc_beams as CB  # noqa: E402   # 🔴 C-2N-F: ハローの梁（資産 CC_BEAM_01 / 02 を橋脚の上に並べる規則）

# 🔴 C-4H 段 6: 段 6 の 4 種類の既定（True = 既定で資産 = C++ の CCK_PXOFF と CCK_MOVE が入った後 / False = 既定は段 5 のまま = C++ が入る前に content を回すとき）
S6_DEFAULT = True
# 種類 → (xgear.CCKitAsset のビット, 元の類 = 材の表の行・群れ, 既定の見え = ビットが立つ)
# 🔴 C-2N-F（Ric 2026-11-11・docs/78 §5b 改訂 = 盤面の物は結晶を除き全部 Ric の資産へ）: 柱・門・橋脚・遮蔽の既定 = 資産（1 + 2 + 4 + 8 = 15）。
#    手続き生成は CFG で戻せる（ビットを切る）。見えない当たり・引き伸ばし・カメラが機体を隠す率は部品ごとに REPORT_C2NF の表（合わない部品は名指し = 黙って戻さない）
#    🔴 C-2N-G（Ric 2026-11-11 判定 M1）: 遮蔽だけ手続き生成へ戻す（資産の見えない当たり 26.3% = 出し直し docs/81 #1〜#4 が届くまで）= ビット 8 の既定を切る。
#       門・柱・橋脚は資産のまま。判定 M5 = 外環の柵の既定を腰壁（512）へ（手すり 2048 は壁の中に隠れる = 既定を切る）
KINDS = {
    "pylon": (1, "TRIM", True),
    "rim_gate": (2, "TRIM", True),
    "halo_pier": (4, "PIER", True),
    "cover": (8, "COVER", False),
    "rim_rock": (16, "ROCK", True),
    "ruin": (32, "RUIN", True),
    "rail": (64, "RUIN", True),
    "debris": (128, "RUIN", True),
    "giant": (256, "FAR_STRUCT", False),
    # 🔴 C-2N-E: 外環の柵の見え = 2 案。既定 = 手すり（2048）。壁（512）は案: 機体が縁に背を向けるとカメラ（柵の当たりはカメラを止めない）が柵の外へ出て、
    #    壁が機体を丸ごと隠した（e4 の xch・xci = 走行の框で実測）。壁は体積の数（機体の高さの帯で 0%）は満たす = REPORT_C2NE §1
    # 🔴 C-2N-G（Ric 判定 M5）: 外環の柵の既定 = 腰壁（512 = 見え + 壁の形の当たり〔床 −0.3〜+1.2m〕+ 射線〔Visibility〕を止める = 18 の腰壁の箱）。手すり（2048）は既定を切る
    #    （C-2N-F の 31487 = 両方立てた状態では手すりの柱が壁の内の面と同じ面に重なる）。手すりへ戻す = 512 を引いて 2048 を足す
    # 🔴 C-2P（Ric 2026-11-15・docs/78 §5c.4）: 外環の壁はすべて撤去 = 既定 OFF。縁は「壁は無いが落ちない」= 背の高い見えない箱（床 −2〜+2.5m・射線とカメラは通す = ビット 512 が切のときの当たり）。
    #    「見えない当たりを作らない」（docs/78 §5b）の例外は外環の縁の落下止めだけ。戻す = xgear.CCKitAsset に 512 + 32768 を足す（前後の計測用）
    "fence_outer": (512, "WALL", False),          # 外環の柵の見え = 壁（箱と同じ足跡・床 +1.2m）= C-2N-G の既定 → C-2P で既定 OFF
    "fence_inner": (1024, "WALL", False),         # ほかの縁の柵の見え = 壁（既定 OFF = 見えない当たりのまま・名指し）
    "fence_rail_outer": (2048, "WALL", False),    # 外環の柵の見え = 手すり（design_n1 §1.2 ⑥・柱 + 横桟 3 段・見通せる）= C-2N-E/F の既定・C-2N-G で案へ
    # 🔴 C-2N-F: ハローの梁 = 資産（CC_BEAM_01 / 02 を cc_beams の規則で並べる）。切る = 手続き生成の床板（BRIDGE の環）
    "beam": (4096, "BRIDGE", True),
    # 🔴 C-2N-F: 盤面の下の地面（台地の円柱 + 段丘 + 滝 = 茶色の地面）= 既定で取り除く（ビットが立つ = 無い）。切る（ビットを引く）= 前の地面が戻る（当たりは元から無い）
    "ground": (8192, "CLIFF", True),
    # 🔴 C-2N-F: 盤面の下の霧の層（雲の海・半透明の面 = PXA）= 既定で在る。切る = 性能の前後・前の見え（地面を戻すときは 8192 も引く）
    "mist": (16384, "MIST", True),
    # 🔴 L-B 段 2（cc_stage2.py = 置かれた資産を「置き方 X」で組む）。見えは xgear.LB の段 2 のビット（128 触れる部品 / 256 触れない構造 / 2048 結晶の母岩）が入のときだけ
    #    （18 がタグ CCK_LB2_<ビット> を焼く）。ここのビットは xgear.CCKitAsset の口（種類ごとに切る）
    "s2_waist": (32768, "WALL", False),           # 腰壁 172 区画（CC_WAISTWALL_01 + PARAPET_01・短い区画 02）= 🔴 C-2P で既定 OFF（外環の壁の撤去）
    "s2_parapet": (65536, "WALL", True),          # 胸壁 24 区画（CC_PARAPET_01）
    "s2_cover": (131072, "COVER", True),          # 遮蔽 18 基（CC_COVER_BOX_10B）
    "s2_halo": (262144, "PIER", True),            # ハローの橋脚 16 本（基部 02 + 軸 03 の 2 段）
    "s2_rock": (524288, "ROCK", True),            # 結晶の母岩（CC_RIMROCK・当たり無し）
    "s2_drum": (1048576, "ROCK", True),           # 沈んだ広場の円筒の裾の岩（当たり無し）
    # 🔴 L-C 段 C（Ric 2026-11-15・docs/80 §13.14 = 置かれた docs/81 v3 の資産を予算の内で組む）。見え = xgear.LB のビット 8192（近い台地）/ 16384（遮蔽の混ぜ）
    "s3_cover": (2097152, "COVER", True),         # 遮蔽 18 基 = CC_COVER_BOX_10B + CC_WALL_FLUSH_01 + CC_WALL_FLUSH_03 を混ぜる（当たりは前の箱のまま）
    # 🔴 C-4H（Ric 2026-11-16 = docs/81 #45・#9〜#12 を置いた）: 前の割り当て（s3_mesa）は 1 つも変えずに残し、既定だけ切る。新しい割り当ては別の種類（別のビット）で出す。
    #    組み込み前に戻す = xgear.CCKitAsset 8351991（= C-2P を閉じたときの既定: s3_mesa 入・s4_mesa 切・s4_cpier 切）。🔴 s3_mesa と s4_mesa を両方立てると台地が二重に出る
    "s3_mesa": (4194304, "RIDGE1", False),        # 近い台地 20 か所 = CC_MESA_01・03・04（当たり無し・影を落とさない・docs/81 §4b の回し方）= 前の割り当て（C-4H で既定 OFF）
    "s4_mesa": (8388608, "RIDGE1", True),         # 近い台地 20 か所の新しい割り当て = 候補に CC_MESA_02 を足して同じ決まりを回す（隣どうしの同じ資産 4 → 0）
    "s4_cpier": (16777216, "PIER", True),         # 道の橋脚（類 PIER の箱 163 = 前からの道 159 + 中州の入口の橋 4）→ CC_CAUSEWAY_PIER_M01・M02・N01・N02（当たり無し）
    # 🔴 C-4H 段 4（Ric 2026-11-17 = 可動橋の部品 9 体 = docs/81 E4〜E14）: 仮の形の類（PH_SOLID・PH_STONE）は 1 つも変えずに残し、新しいビットで資産へ出し分ける（tools/c2n/kit/cc_stage5.py）。
    # 🔴 C-4H 段 6（Ric 2026-11-18 = E 系 13 体を置いた・tools/c2n/kit/cc_stage6.py）: 前の類・前の割り当ては 1 つも変えずに残し、資産へ出し分ける。
    #    🔴 段 6 は C++ の 2 つ（CCK_PXOFF_<ビット> = そのビットが入なら隠す・CCK_MOVE_<名>_LEAF / _ARM = 葉・腕と一緒に動かす）が要る = assets_report6.md §C++。
    # 🔴 β ビットの整理（Ric 2026-11-25 夜・docs/80 13.20 の判定 = 可動橋の残りとハローの新しい部品を入れる前に「空きの無い資産の切り替えビットを整理する版」）:
    #    可動橋の部品の 5 種類（s5_tower・s5_stone・s6_support・s6_leaf・s6_fit = 前 2^25〜2^29 の 5 ビット）を 2^25 の 1 ビットへ畳んだ（= 可動橋の資産を出す口は 1 つ）。
    #    E16（s6_corbel = 2^30）は前のまま単独（葉が立った姿で宙に浮く = 単独で切れる）。🔴 空いた 4 ビット = 2^26（67108864）・2^27（134217728）・2^28（268435456）・2^29（536870912）。
    #    予約: 2^26 = 可動橋の残り（E13 閂・E14 落とし口の襟・葉の桁）/ 2^27 = ハローの新しい支柱と繋ぎ（H1・H2・H3）/ 2^28・2^29 = 空き。2^31 は使えない（int32）。
    #    既定 = 前の 2143252727 − 2^26 − 2^27 − 2^28 − 2^29 = 1136619767（見えは前と同じ = 既定は全部入 = 前も全部入）。
    #    🔴 前の数の口は使わない（2143252727・129986807・29323511 = 2^26〜2^29 を含む = 後で入れる部品を巻き込む）: 可動橋の資産を全部切 = 1136619767 − 33554432 − 1073741824 = 29323511（偶然前の「段 4 の前」と同じ数）。
    #    前の「段 5 だけ / 段 6 だけ」の切り分けの口は無くなった（全部入か全部切だけ）。戻す = この 5 行のビットを前の 2^26〜2^29 へ（content 18）
    "s5_tower": (33554432, "PH_SOLID", True),     # E4 軸の塔 CC_TB_TOWER_01（◎ = 物差しの内・塔 1 本 = 3 段 × 4 本）。当たり = 前の箱（類 PH_SOLID・見えだけ隠す）
    "s5_stone": (33554432, "PH_STONE", True),     # E5 腕・E6 重り・E9 巻き上げ機の小屋（+ 橋脚の材の足）・E10 受け台（当たり無し）。前 = 67108864（2^26）
    "s6_support": (33554432, "PH_STONE", S6_DEFAULT),  # 受けの塔 = #40〜#43 の 2 組（動かない・当たり無し・🔴 PXOFF が要る）。前 = 134217728（2^27）
    "s6_leaf": (33554432, "PH_STONE", S6_DEFAULT),     # 葉と動く物 = E8 肋・E11 車止め ◎（当たり = 前の葉の箱のまま・CCK_MOVE_<名>_LEAF = C++ が葉の角で回す）。前 = 268435456（2^28）
    "s6_fit": (33554432, "PH_STONE", S6_DEFAULT),      # 金具 = E18 塔の頂の軸受け 4・E19 索の留め金具 8（葉 4 = CCK_MOVE_<名>_LEAF・腕 4 = CCK_MOVE_<名>_ARM）。前 = 536870912（2^29）
    # 🔴 β の盤面の見えの直し（Ric 2026-11-22〜23・docs/78 §5o-6）: 渓谷（CC_FAR_CANYON_01 × 2・02 × 1）。空きのビットが無い = 近い台地（s4_mesa）と同じビットを使う
    #    （遠い岩の景色 = 同じ口で切れる）。渓谷だけを切る口 = C++ の xgear.CCCanyon（タグ CCK_CANYON）
    "s7_canyon": (8388608, "RIDGE1", True),
    "s6_corbel": (1073741824, "PH_STONE", S6_DEFAULT),  # E16 葉の先の受け 2（動かない・当たり無し・光の輪 B の外 3m = 結晶とコアに近い・葉が立った姿で宙に浮く = 単独で切れる）
    # 🔴 β 盤面の改良（Ric 2026-11-25・docs/80 13.20 ③）: 結晶の台の荒い岩（四角い台の箱の代わり）/ 雲の中から生える群れの根元の荒い岩。
    #    空きのビットが無い = 結晶の母岩（s2_rock）と同じビットを使う（同じ「結晶の根元の岩」の口で切れる）。単独の口 = xgear.LB のビット 32768（cc_stage2.LB_PED）
    "s8_ped": (524288, "ROCK", True),
    "s8_reef": (524288, "ROCK", True),
    # 🔴 β F3（Ric 2026-11-26 = 置かれた H1・H2・E2・E13・E14 の組んだ下書き・tools/c2n/kit/cc_stage9.py）: 🔴 既定は切（今のゲームの見えと当たりは前のまま）= 空けたビットの予約どおり。
    #    ハロー（2^27）= 支柱 32 + 繋ぎ 8 + 梁と繋ぎの当たりの箱（C++ がこのビットで当たりを有効にする）・前の柱の見えを隠す（CCK_PXOFF）/ 可動橋の残り（2^26）= 閂 E13・襟 E14 /
    #    台座（2^28）= E2。色 = 類の色（BRIDGE = 梁と同じ・PH_STONE / PH_SOLID = 可動橋の部品と同じ）。入れて見る = xgear.CCKitAsset に 134217728 / 67108864 / 268435456 を足す（全部 = 1606381815）
    # 🔴 Ric 2026-11-26（docs/80 §13.20 の続き = REPORT_beta_field3 を部屋で見て「OK です。進めてください」）: 3 つとも既定で入。既定 = 1136619767 + 2^26 + 2^27 + 2^28 = 1606381815。
    #    前の既定（組んだ下書きを切 = β F3 の前の見えと当たり）へ戻す = xgear.CCKitAsset 1136619767（サーバーとクライアントの両方に = 2^27 は梁の当たりの箱も切り替える）
    "s9_halo": (134217728, "BRIDGE", True),
    "s9_bridge": (67108864, "PH_STONE", True),
    "s9_plinth": (268435456, "PH_SOLID", True),
}


def default_mask():
    """既定の xgear.CCKitAsset の値（🔴 単一の真実源 = KINDS。C++ の既定 −1 = これを建てた時のタグで読む）"""
    m = 0
    for v in KINDS.values():
        if v[2]:
            m |= v[0]      # 🔴 和でなくビットの OR（s7_canyon が s4_mesa と同じビット = 和だと 2 回数える）
    return m


Z_CLOUD = -60.0
Z_ROCK_BOTTOM = Z_CLOUD - 2.0        # 崖・岩の底（雲海の少し下）
ROCK_SEED = 20261108
SIM_YAW = 30.0
SIM_SCALE = 0.15
SIM_NEAR = 80.0                      # 岩の隣どうし
SIM_NEAR_CLIFF = 200.0               # 崖（差し渡しが 60m 超）の隣どうし
ROCK_TRIES = 60
# ---------------- 古い「積み石」（C-2N-D・C-172 で Ric が却下）は環境変数で戻せる（docs/70 の作法 = 消さない）
ROCK_VCAP = 1.6
ROCK_JITTER = (0.90, 1.15)
ROCK_STACK_MAX = 5
ROCK_STACK_WIDEN = (1.10, 1.30)
ROCK_STACK_OVERLAP = 0.30
# ---------------- 崖の塊（C-2N-E）
MASSIF_TRIES = 1500
# 🔴 C-2N-E: 崖の主の種類 = 頂の平らな広さ（実測の格子 h ≥ 0.85 × hmax）が結晶の根元の円より広い物だけ:
#    CC_CLIFF_01 = 頂の帯 42%・CC_CLIFF_03 = 12%（矩形の頂）/ 🔴 CC_CLIFF_02 = 頂の中が空洞（h ≥ 0.85 の面積 14% が外の縁だけ・中央の高さ 0.06）= 結晶を載せられない → 遠くの崖だけ
MAIN_CLIFFS = ("CC_CLIFF_01", "CC_CLIFF_03")
SHOULDER_CLIFFS = ("CC_CLIFF_01", "CC_CLIFF_03")
PLATEAU_CLEAR = 234.0                # 崖の足跡の内の縁 ≥ この半径（台地 r 226 + 8m の雲海の隙間 = 崖が台地に触れない）
TOP_FLAT = 0.86                      # 崖の足跡のうち「平らな頂」と見なす割合（結晶の根元が入る範囲）
HMIN_FRAC = 0.74                     # 崖の頂の面の高さ ≥ これ × 資産の高さ = 頂の平らな部分
ANCHOR_TOP_TOL = (-0.3, 2.5)         # 崖の面 − 結晶の台の頂（z 4.4）の許す幅（下 = 浮く / 上 = 埋まる）m


def _sha(p):
    h = hashlib.sha256()
    with open(p, "rb") as fh:
        for b in iter(lambda: fh.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def assets(with_tex=True, moss=None):
    """conform 済みの資産を測る（置き場の一覧 = 登録簿から導く）。with_tex = 基本色のテクスチャの平均（線形）も。
       moss = 材の表の MOSS（t0・t1）= 岩・崖の「石の平均」（苔の重み w で除いた平均 = 石を表の ROCK の色へ合わせる倍率の元）"""
    out = {}
    import cc_kit_derive as KD      # 🔴 β F3: conform 済みから作った写し（別の鍵）も資産として測る
    regs = list(KI.registry()) + [{"key": k_, "group": v_["group"]} for k_, v_ in KD.DERIVED.items()]
    for r in regs:
        p = os.path.join(KI.OUT_SUB, r["key"] + "_ai.glb")
        if not os.path.exists(p):
            out[r["key"]] = {"group": r["group"], "missing": True}
            continue
        m = KI.measure(p, r["group"])
        a = {"group": r["group"], "file": os.path.relpath(p, REPO).replace(os.sep, "/"), "L": m["ext"][0], "T": m["ext"][2], "H": m["ext"][1],
             "tris": m["tris"], "sha": _sha(p)}
        if with_tex:
            st = tex_stats(p, moss if r["group"] in ("rock", "cliff") else None)
            a.update(st)
        out[r["key"]] = a
    return out


def tex_stats(path, moss=None, size=512):
    """基本色のテクスチャの平均（線形）。moss = {t0, t1} なら 苔の重み w = saturate((R − B − t0) / (t1 − t0)) で分けた 石の平均・苔の面積も"""
    import numpy as np
    from PIL import Image
    js, bn, _ = KI.read_glb(path)
    mats = js.get("materials", [])
    bct = mats[0].get("pbrMetallicRoughness", {}).get("baseColorTexture", {}).get("index") if mats else None
    src = js["textures"][bct]["source"] if bct is not None else 0
    im = js["images"][src]
    bv = js["bufferViews"][im["bufferView"]]
    data = bn[bv.get("byteOffset", 0): bv.get("byteOffset", 0) + bv["byteLength"]]
    a = np.asarray(Image.open(io.BytesIO(data)).convert("RGB").resize((size, size), Image.BILINEAR), dtype=np.float64) / 255.0
    lin = np.where(a <= 0.04045, a / 12.92, ((a + 0.055) / 1.055) ** 2.4).reshape(-1, 3)
    out = {"tex_mean": [round(float(v), 5) for v in lin.mean(axis=0)]}
    if moss and moss.get("t0") is not None:
        w = np.clip((lin[:, 0] - lin[:, 2] - moss["t0"]) / (moss["t1"] - moss["t0"]), 0.0, 1.0)
        ws = 1.0 - w
        out["stone_mean"] = [round(float(v), 5) for v in (lin * ws[:, None]).sum(axis=0) / max(1e-9, ws.sum())]
        out["moss_cov"] = round(float(w.mean()), 4)
    return out


# ------------------------------------------------------------------ 資産の面の高さの地図（崖の頂に結晶を載せる = 実物の形で確かめる）
_HM = {}


def _grid(key):
    """資産の上から見た高さ（glTF の Y）の格子。戻り = dict(xmin, zmin, dx, dz, H（h の 2 次元・面が無い所 −1）・hmax・frac（面の有る格子の割合）)"""
    if key in _HM:
        return _HM[key]
    import numpy as np
    p = os.path.join(KI.OUT_SUB, key + "_ai.glb")
    js, bn, _ = KI.read_glb(p)
    P, T = KI.geometry(js, bn)
    pts = np.array(P)
    xmin, xmax = float(pts[:, 0].min()), float(pts[:, 0].max())
    zmin, zmax = float(pts[:, 2].min()), float(pts[:, 2].max())
    nx = nz = 96
    dx, dz = (xmax - xmin) / nx, (zmax - zmin) / nz
    H = np.full((nz, nx), -1.0)
    for a, b, c in T:
        ax, ay, az = P[a]
        bx, by, bz = P[b]
        cx, cy, cz = P[c]
        i0 = max(0, int(math.floor((min(ax, bx, cx) - xmin) / dx)))
        i1 = min(nx - 1, int(math.floor((max(ax, bx, cx) - xmin) / dx)))
        j0 = max(0, int(math.floor((min(az, bz, cz) - zmin) / dz)))
        j1 = min(nz - 1, int(math.floor((max(az, bz, cz) - zmin) / dz)))
        den = (bz - cz) * (ax - cx) + (cx - bx) * (az - cz)
        if abs(den) < 1e-14:
            continue
        for j in range(j0, j1 + 1):
            zp = zmin + (j + 0.5) * dz
            for i in range(i0, i1 + 1):
                xp = xmin + (i + 0.5) * dx
                l1 = ((bz - cz) * (xp - cx) + (cx - bx) * (zp - cz)) / den
                l2 = ((cz - az) * (xp - cx) + (ax - cx) * (zp - cz)) / den
                l3 = 1.0 - l1 - l2
                if l1 < -1e-6 or l2 < -1e-6 or l3 < -1e-6:
                    continue
                y = l1 * ay + l2 * by + l3 * cy
                if y > H[j, i]:
                    H[j, i] = y
    g = {"xmin": xmin, "zmin": zmin, "dx": dx, "dz": dz, "nx": nx, "nz": nz, "H": H, "hmax": float(pts[:, 1].max()), "frac": float((H >= 0).mean())}
    _HM[key] = g
    return g


def _h_at(g, u, v):
    """局所 (u, v)（資産の単位）の面の高さ（−1 = 面が無い）。近傍 3 × 3 の最大（穴の縁の 1 格子のはずれを避ける）"""
    i = int(math.floor((u - g["xmin"]) / g["dx"]))
    j = int(math.floor((v - g["zmin"]) / g["dz"]))
    best = -1.0
    for jj in range(j - 1, j + 2):
        for ii in range(i - 1, i + 2):
            if 0 <= ii < g["nx"] and 0 <= jj < g["nz"]:
                best = max(best, float(g["H"][jj, ii]))
    return best


def _local(px, py, cx, cy, yaw):
    c, s = math.cos(math.radians(yaw)), math.sin(math.radians(yaw))
    dx, dy = px - cx, py - cy
    return dx * c + dy * s, dx * s - dy * c


def _world(u, v, cx, cy, yaw):
    c, s = math.cos(math.radians(yaw)), math.sin(math.radians(yaw))
    return cx + u * c + v * s, cy + u * s - v * c


def _corners(cx, cy, yaw, hl, ht):
    return [_world(sg_u * hl, sg_v * ht, cx, cy, yaw) for sg_u, sg_v in ((1, 1), (1, -1), (-1, -1), (-1, 1))]


def _in_rect(px, py, cx, cy, yaw, hl, ht, margin=0.0):
    u, v = _local(px, py, cx, cy, yaw)
    return abs(u) <= hl + margin and abs(v) <= ht + margin


def _ydiff(a, b):
    return abs(((a - b + 180.0) % 360.0) - 180.0)


def _similar(p, q):
    return (p["key"] == q["key"] and _ydiff(p["yaw"], q["yaw"]) < SIM_YAW
            and abs(p["sx"] / q["sx"] - 1.0) < SIM_SCALE)


def _dist(p, q):
    return math.hypot(p["x"] - q["x"], p["y"] - q["y"])


def _near_limit(p):
    return SIM_NEAR_CLIFF if p.get("role", "").startswith("cliff") else SIM_NEAR


def pair_stats(inst, mirror_pairs=()):
    """似た対（同じ種類・向きの差 < SIM_YAW・大きさの比 < SIM_SCALE）: 全体 / 並び（隣どうし = 岩 ≤ 80m・崖 ≤ 200m）/ そのうち陣営の写し"""
    mp = {tuple(sorted(p)) for p in mirror_pairs}
    allp = near = mir = 0
    for i in range(len(inst)):
        for j in range(i + 1, len(inst)):
            if _similar(inst[i], inst[j]):
                allp += 1
                d = _dist(inst[i], inst[j])
                if d <= _near_limit(inst[i]):
                    near += 1
                if (inst[i]["name"], inst[j]["name"]) in mp or (inst[j]["name"], inst[i]["name"]) in mp:
                    mir += 1
    return {"all": allp, "near": near, "mirror": mir}


def pairs_by_key(inst):
    """種類ごとの似た対（資産の種類ごと = Ric の指示）"""
    out = {}
    keys = sorted({i["key"] for i in inst})
    for k in keys:
        L = [i for i in inst if i["key"] == k]
        st = pair_stats(L)
        out[k] = dict(st, n=len(L))
    return out


def procedural_rock_pairs(slots):
    """前（手続き生成の岩）の似た対: 同じ (ring, k) の写しは同じ形（同じ乱数の種）・向き = 置き場の向き・大きさ = 同じ"""
    inst = [{"name": s["name"], "key": "ring%d_k%d" % (s["ring"], s["k"]), "yaw": s["yaw"], "sx": 1.0, "x": s["x"], "y": s["y"]}
            for s in slots if s["kind"] == "rim_rock"]
    return pair_stats(inst)


def _mirror_y(o):
    m = dict(o)
    m["name"] = o["name"] + "_my"
    m["y"] = -o["y"]
    m["yaw"] = (-o["yaw"]) % 360.0
    return m


def _cliff_top(o, A, u_l, v_l):
    """崖の頂の面の盤面の高さ（局所の u_l, v_l = m）"""
    g = _grid(o["key"])
    h = _h_at(g, u_l / o["sx"], v_l / o["sy"])
    return None if h < 0.0 else o["z"] + h * o["sz"]


ROOT_FLOAT_MAX = 0.30               # 崖の面の下に結晶の根元が浮く量の上限（m）= [C2NC-FLOAT] と同じ基準
# 🔴 p249（Ric 2026-11-23「近い岩を床より下げる」）: 縁の崖と肩の崖の底 = 設計の rim_meta["rim_drop"] だけ下（形は等倍のまま = 結晶の錨も同じだけ下がっている）。_resolve_rim が書く
ZB_NEAR = Z_ROCK_BOTTOM
FAR_TOP_CAP = -2.0                  # 下げた版: 遠くの崖（設計の第 3 の輪）の頂の上限 m（床より上へ出さない）
RUIN_BASE_KEYS = ("CC_RIMROCK_02", "CC_RIMROCK_04", "CC_RIMROCK_03", "CC_RIMROCK_07", "CC_RIMROCK_01")      # 遺跡の台 = 丈のある岩（1 つ・積まない = C-172）
RUIN_BASE_EMBED = 6.0               # 台の底を、下げた崖の頂へ埋める深さ m
RUIN_BASE_VMAX = 1.8                # 台の縦の伸ばしの上限（幅の倍率に対して）


def _ruin_base(rng, ruin, A, z_cliff_top):
    """下げた崖の上に、今の高さのまま残す遺跡の台（岩の資産 1 つ）。足跡の 9 点（中心 + 縁の 8 点）の下の岩の面が、遺跡の底から 浮き ≤ 0.3 m・埋まり ≤ 3.5 m に入る、いちばん細い岩を探す。
       戻り = (インスタンス, 浮きの最大 m, 埋まりの最大 m, 幅 m) / 見つからなければ None"""
    ar = A[ruin["key"]]
    hl, ht = 0.5 * ar["L"] * ruin["sx"], 0.5 * ar["T"] * ruin["sy"]
    pts = [(0.0, 0.0)] + [(su * hl * 0.9, sv * ht * 0.9) for su, sv in ((1, 1), (1, -1), (-1, -1), (-1, 1), (1, 0), (-1, 0), (0, 1), (0, -1))]
    wpts = [_world(u, v, ruin["x"], ruin["y"], ruin["yaw"]) for u, v in pts]
    zb = z_cliff_top - RUIN_BASE_EMBED
    best = None
    keys = [k for k in RUIN_BASE_KEYS if k in A and not A[k].get("missing")]
    for width in (14.0, 16.0, 18.0, 20.0, 22.0, 24.0, 27.0, 30.0):
        if width < 2.0 * max(hl, ht) * 0.9:
            continue
        for key in keys:
            a = A[key]
            g = _grid(key)
            s = width / max(a["L"], a["T"])
            for _t in range(24):
                yaw = rng.uniform(0.0, 360.0)
                hs = []
                for wx, wy in wpts:
                    ul, vl = _local(wx, wy, ruin["x"], ruin["y"], yaw)
                    hs.append(_h_at(g, ul / s, vl / s))
                if min(hs) <= 0.0:
                    continue
                # 縦の倍率 = いちばん低い点の面が、遺跡の底 − 0.3 m に届く最小（浮かない）
                sz = (ruin["z"] - 0.3 - zb) / min(hs)
                if not (0.75 * s <= sz <= RUIN_BASE_VMAX * s):
                    continue
                bury = zb + max(hs) * sz - ruin["z"]
                if bury > 3.5:
                    continue
                peak = zb + g["hmax"] * sz - ruin["z"]      # p249b: the rock's highest point above the ruin base (keep the base low and narrow)
                score = (peak + 0.25 * width, bury)
                if best is None or score < best[0]:
                    best = (score, {"kind": "rim_rock", "key": key, "name": ruin["name"] + "_base", "x": ruin["x"], "y": ruin["y"], "z": zb, "yaw": yaw,
                                    "sx": s, "sy": s, "sz": sz, "role": "ruin_base", "peak": peak}, 0.3, bury, width)
    return None if best is None else best[1:]
ROOT_DEPTH = 0.05                   # 根元の下端 = cluster_z − (0.35 r0 + ROOT_DEPTH)（c2nc の [C2NC-FLOAT] と同じ）


def _root_bottoms(group):
    """結晶の根元の点 = (x, y, 根元の下端の z)（設計 = crystal_gen.cluster の実物）"""
    out = []
    for an in group:
        cz = an.get("cluster_z", an["z"] - 0.4)
        for (rx, ry, r0) in an.get("roots") or [(an["x"], an["y"], 0.5)]:
            out.append((rx, ry, cz - (0.35 * r0 + ROOT_DEPTH)))
    return out


def _fit_massif(rng, group, A, keys, scale_fixed=None, avoid=None, mirror_y=False):
    """結晶の点の群れ（1〜2 点）を頂に載せる崖を 1 つ探す（種類・向き・位置を乱数で試す・🔴 等倍 = 高さは雲海 → 頂で決まり、足跡の幅も決まる）。
       戻り = インスタンス 1 つ（role = cliff）。条件: 根元の円が頂の平らな範囲（足跡の TOP_FLAT）に入る・頂の面の高さの揺れが小さい・足跡の内の縁が台地の外（PLATEAU_CLEAR）"""
    cx0 = sum(g["x"] for g in group) / len(group)
    cy0 = sum(g["y"] for g in group) / len(group)
    ang0 = math.atan2(cy0, cx0)
    r0 = math.hypot(cx0, cy0)
    z_a = group[0]["z"]       # 結晶の台の頂 z 4.4
    best = None
    for _t in range(MASSIF_TRIES):
        key = rng.choice(keys)
        a = A[key]
        g = _grid(key)
        # 倍率（等倍）: 頂の高さの目標 z_a を崖の代表の面の高さ（平らな部分の中央値 ≈ hmax × 0.95）で合わせる → 足跡の幅も同じ倍率
        s0 = (z_a - ZB_NEAR) / (g["hmax"] * 0.95)
        s = scale_fixed if scale_fixed else s0 * rng.uniform(0.96, 1.14)
        yaw = rng.uniform(0.0, 360.0)
        out_off = rng.uniform(4.0, 34.0)
        tan_off = rng.uniform(-22.0, 22.0)
        cx = cx0 + out_off * math.cos(ang0) - tan_off * math.sin(ang0)
        cy = cy0 + out_off * math.sin(ang0) + tan_off * math.cos(ang0)
        hl, ht = a["L"] * s / 2.0, a["T"] * s / 2.0
        if min(math.hypot(px, py) for px, py in _corners(cx, cy, yaw, hl, ht)) < PLATEAU_CLEAR:
            continue
        ok = True
        margin = 1e9
        roots = _root_bottoms(group)
        hs, rb = [], []
        for (rx, ry, rz) in roots:
            ur, vr = _local(rx, ry, cx, cy, yaw)
            mg = min(TOP_FLAT * hl - abs(ur), TOP_FLAT * ht - abs(vr))
            margin = min(margin, mg)
            if mg < 0.0:
                ok = False
                break
            h = _h_at(g, ur / s, vr / s)
            if h < HMIN_FRAC * g["hmax"]:
                ok = False
                break
            hs.append(h)
            rb.append(rz)
        if not ok:
            continue
        h_spread = (max(hs) - min(hs)) * s
        if h_spread > 6.0:           # 頂が荒れすぎている（結晶が浮く / 埋まる）
            continue
        # 縦の倍率: 🔴 すべての根元が崖の面に載る（浮かない）最小の倍率（面 ≥ 根元の下端 − ROOT_FLOAT_MAX）。足跡の倍率との差は ± 12% の内（伸ばさない）
        sz = max((rz - ROOT_FLOAT_MAX - ZB_NEAR) / h_i for rz, h_i in zip(rb, hs))
        if not (0.88 * s <= sz <= 1.12 * s):
            continue
        cand = {"kind": "rim_rock", "key": key, "name": "", "x": cx, "y": cy, "z": ZB_NEAR, "yaw": yaw, "sx": s, "sy": s, "sz": sz, "role": "cliff", "h_spread": h_spread}
        if avoid and any(_similar(cand, p) and _dist(cand, p) <= SIM_NEAR_CLIFF for p in avoid):
            continue
        score = margin - 0.3 * h_spread - 0.002 * abs(s - s0) * s0
        if best is None or score > best[0]:
            best = (score, cand)
    return best[1] if best else None


def _anchor_report(o, group, A, out):
    """結晶の根元ごとの 面 − 根元の下端（負 = 根元が浮く）。 min = 最も浮く根元 / max = 最も埋まる根元"""
    g = _grid(o["key"])
    for (rx, ry, rz) in _root_bottoms(group):
        ur, vr = _local(rx, ry, o["x"], o["y"], o["yaw"])
        h = _h_at(g, ur / o["sx"], vr / o["sy"])
        out.append({"key": o["key"], "gap": (o["z"] + h * o["sz"]) - rz if h >= 0.0 else None})


def _cliff_rect(o, A):
    a = A[o["key"]]
    return o["x"], o["y"], o["yaw"], a["L"] * o["sx"] / 2.0, a["T"] * o["sy"] / 2.0


def _resolve_rim(slots, A, meta, rep):
    """縁（C-2N-E）: 崖の塊 + 岩 + 遺跡 + 小物。陣営の写し（y の鏡）は同じ形を鏡へ・東と西（x の鏡）は別の乱数"""
    global ZB_NEAR
    rim_drop = float((meta or {}).get("rim_drop", 0.0))      # p249: 縁の結晶の群れ（錨）は設計がこの m だけ下げてある
    ZB_NEAR = Z_ROCK_BOTTOM - rim_drop
    ruin_bases = []
    anchors = [s for s in slots if s["kind"] == "rim_anchor"]
    ring_slots = [s for s in slots if s["kind"] == "rim_rock"]
    cliffs_all = sorted(k for k, a in A.items() if a.get("group") == "cliff" and not a.get("missing"))
    rocks = sorted(k for k, a in A.items() if a.get("group") == "rock" and not a.get("missing"))
    ruins = sorted(k for k, a in A.items() if a.get("group") == "ruin" and not a.get("missing"))
    debris = sorted(k for k, a in A.items() if a.get("group") == "debris" and not a.get("missing"))
    if not cliffs_all or not rocks:
        rep["missing"].append("CC_CLIFF_* / CC_RIMROCK_*")
        return []
    main_keys = [k for k in cliffs_all if k in MAIN_CLIFFS] or cliffs_all
    rng = random.Random(ROCK_SEED + 1)
    src_all, cliffs_for_tops = [], []       # y > 0 の半分（source）= あとで y の鏡を足す
    anchor_rows = []
    massif_count = 0
    fail = []
    main_usage, cliff_placed = {}, []
    for sx in (1, -1):
        rng_half = random.Random(ROCK_SEED + 7 if sx > 0 else ROCK_SEED + 13)
        ans = [a_ for a_ in anchors if (a_["x"] * sx > 0 and a_["y"] > 0)]
        ans.sort(key=lambda a_: math.atan2(a_["y"], abs(a_["x"])))
        # 🔴 崖の頂の平らな広さ（実測 22〜27m 幅 × 45〜60m）は結晶の点 1 つ分 → 点ごとに主の崖を 1 つ（隣どうしは重なって 1 つの塊に読める）
        groups = [[a_] for a_ in ans]
        placed_mains = []
        for gi, grp in enumerate(groups):
            # 種類を偏らせない: 使った数の少ない種類から試す / 🔴 似た向きの同じ種類を隣に置かない
            keys_try = sorted(main_keys, key=lambda k_: main_usage.get(k_, 0))
            o = None
            for kk_ in keys_try:
                o = _fit_massif(rng_half, grp, A, [kk_], avoid=cliff_placed)
                if o is not None:
                    break
            if o is None:
                o = _fit_massif(rng_half, grp, A, main_keys)
            if o is None:
                fail.append("x%+d g%d (%d 点)" % (sx, gi, len(grp)))
                continue
            o["name"] = "cliff_x%+d_%d" % (sx, gi)
            placed_mains.append((o, grp))
            cliff_placed.append(o)
            main_usage[o["key"]] = main_usage.get(o["key"], 0) + 1
            massif_count += 1
        # 肩の崖（主の崖の脇に、低い頂の別の崖 = 平らな頂の塊を広げる・まっすぐな壁に見せない）
        for gi, (m_o, grp) in enumerate(placed_mains):
            mcx, mcy, _my, mhl, mht = _cliff_rect(m_o, A)
            for sh in range(2):
                if rng_half.random() < 0.25:
                    continue
                key = rng_half.choice([k for k in cliffs_all if k in SHOULDER_CLIFFS] or cliffs_all)
                a = A[key]
                g = _grid(key)
                for _t in range(60):
                    dtop = rng_half.uniform(4.0, 26.0)      # 🔴 C-2N-E 敵対的レビュー 1: 頂の高さがそろって環状の城壁に見えた = 肩の崖の頂の差を広げる（主の崖は結晶の台の z 4.4 で決まる）
                    top_z = grp[0]["z"] - dtop
                    s = (top_z - ZB_NEAR) / (g["hmax"] * 0.97) * rng_half.uniform(0.95, 1.05)
                    yaw = rng_half.uniform(0.0, 360.0)
                    ang = math.atan2(mcy, mcx) + (1 if sh == 0 else -1) * math.radians(rng_half.uniform(8.0, 18.0))
                    rad = math.hypot(mcx, mcy) + rng_half.uniform(-8.0, 22.0)
                    cx, cy = rad * math.cos(ang), rad * math.sin(ang)
                    hl, ht = a["L"] * s / 2.0, a["T"] * s / 2.0
                    if min(math.hypot(px, py) for px, py in _corners(cx, cy, yaw, hl, ht)) < PLATEAU_CLEAR:
                        continue
                    # 他の結晶の点の上に肩を置かない（頂が結晶の台より高くならない = dtop ≥ 3 なので埋めないが、狭い肩に結晶が載るのを避ける）
                    if any(_in_rect(an["x"], an["y"], cx, cy, yaw, hl * 0.98, ht * 0.98, 4.0) for an in ans):
                        continue
                    # 🔴 肩も手前の x / y の軸（門・拠点の見通し）に寄せない
                    if abs(math.degrees(math.atan2(cy, abs(cx)))) < 18.0:
                        continue
                    o2 = {"kind": "rim_rock", "key": key, "name": "cliff_x%+d_%d_sh%d" % (sx, gi, sh), "x": cx, "y": cy, "z": ZB_NEAR, "yaw": yaw, "sx": s, "sy": s,
                          "sz": s, "role": "cliff_shoulder"}
                    if any(_similar(o2, p) and _dist(o2, p) <= SIM_NEAR_CLIFF for p in cliff_placed):
                        continue
                    src_all.append(o2)
                    cliff_placed.append(o2)
                    break
        for o, grp in placed_mains:
            src_all.append(o)
            _anchor_report(o, grp, A, anchor_rows)
            cliffs_for_tops.append((o, grp))

    # ---------------- 遠くの岩の柱（設計の第 3 の輪 = 雲から立つ岩）= 崖の資産を等倍で（細い柱に伸ばさない）。尖塔は遠景だけ（CC_CLIFF_03 を優先）
    far_slots = [s for s in ring_slots if s.get("ring") == 24 and s["my"] > 0]
    for s in far_slots:
        rng_f = random.Random(ROCK_SEED + 31 + s["k"] * 3 + (0 if s["mx"] > 0 else 1))
        key = "CC_CLIFF_03" if rng_f.random() < 0.6 and "CC_CLIFF_03" in cliffs_all else rng_f.choice(cliffs_all)
        g = _grid(key)
        need = (min(s["z_top"], FAR_TOP_CAP) if rim_drop > 0.0 else s["z_top"]) - Z_ROCK_BOTTOM      # p249: 下げた版 = 遠くの崖も床より上へ出さない
        sc = need / g["hmax"]
        src_all.append({"kind": "rim_rock", "key": key, "name": s["name"], "x": s["x"], "y": s["y"], "z": Z_ROCK_BOTTOM, "yaw": rng_f.uniform(0.0, 360.0), "sx": sc, "sy": sc, "sz": sc, "role": "cliff_far"})

    # ---------------- y の鏡（青と赤）の崖: 主の崖は鏡の側の結晶の点の下の面で向きと位置を探し直す（資産は回転で置く = 鏡像にしない・陣営の公平 = 種類と大きさ）
    #   肩・遠くの崖は鏡へそのまま（結晶を載せない）。🔴 崖の頂の岩・遺跡・小物は鏡しない = 鏡の側の崖の実物の頂で置き直す（C-2N-E の 1 本目: 鏡した頂の岩が、向きを変えた鏡の側の崖の縁から浮いた）
    placed_all = []
    mirror_pairs = []
    mains_all = list(cliffs_for_tops)
    for o in src_all:
        placed_all.append(o)
        m = _mirror_y(o)
        if o["role"] == "cliff":
            grp2 = next(g_ for o_, g_ in cliffs_for_tops if o_ is o)
            mirrored = [dict(an, y=-an["y"], roots=[(rx, -ry, r0) for rx, ry, r0 in (an.get("roots") or [])]) for an in grp2]
            m2 = _fit_massif(random.Random(zlib.crc32(o["name"].encode("utf-8"))), mirrored, A, [o["key"]], scale_fixed=o["sx"],
                             avoid=[q for q in placed_all if q["role"].startswith("cliff")] + cliff_placed)
            if m2 is not None:
                m2["name"] = m["name"]
                m = m2
            else:
                fail.append("鏡 %s" % o["name"])
            _anchor_report(m, mirrored, A, anchor_rows)
            mains_all.append((m, mirrored))
        placed_all.append(m)
        mirror_pairs.append((o["name"], m["name"]))

    # ---------------- 岩 = 崖の足元（設計の第 1・2 の輪の置き場のうち、崖の足跡の外）+ 台地の縁
    rects = [_cliff_rect(o, A) for o in placed_all if o["role"] in ("cliff", "cliff_shoulder")]
    rock_inst = []
    n_skip_in_cliff = 0

    def in_any_rect(x, y, margin):
        return any(_in_rect(x, y, rx, ry, ryaw, rhl, rht, margin) for rx, ry, ryaw, rhl, rht in rects)

    def place_rock(role, name, x, y, key_pool, width_range, z_rule, rng_r):
        """岩を 1 つ置く: 似た隣（同じ種類・向き・大きさ）を避けて種類と向きを引き直す。z_rule(a, s) → (底の z, sz)"""
        cand = None
        for _try in range(ROCK_TRIES):
            key = key_pool[rng_r.randrange(len(key_pool))]
            a = A[key]
            yaw = rng_r.uniform(0.0, 360.0)
            s = rng_r.uniform(*width_range) / max(a["L"], a["T"])
            z, sz = z_rule(key, a, s)
            cand = {"kind": "rim_rock", "key": key, "name": name, "x": x, "y": y, "z": z, "yaw": yaw, "sx": s, "sy": s, "sz": sz, "role": role}
            # 🔴 鏡（y の写し）にする岩は、自分の鏡とも似た隣にならない（軸の近くの台地の縁の岩 = 鏡との距離 80m 未満）
            mir_bad = role in ("rock_foot", "rock_rim") and _similar(cand, _mirror_y(cand)) and _dist(cand, _mirror_y(cand)) <= SIM_NEAR
            pool = rock_inst + [_mirror_y(q) for q in rock_inst if q["role"] in ("rock_foot", "rock_rim")]   # 鏡の側の岩とも比べる
            if not mir_bad and not any(_similar(cand, p) and _dist(cand, p) <= SIM_NEAR for p in pool):
                break
        rock_inst.append(cand)
        return cand

    # ① 崖の足元（雲海の上の岩）: 第 1・2 の輪の置き場（足跡の外 = 鏡の側の崖の足跡も見る）。頂は雲海 + 8〜28m
    chunky = [k for k in rocks if A[k]["H"] / max(A[k]["L"], A[k]["T"]) >= 0.30] or rocks
    flat = [k for k in rocks if A[k]["H"] / max(A[k]["L"], A[k]["T"]) < 0.30] or rocks
    rng_a = random.Random(ROCK_SEED + 3)
    for s in ring_slots:
        if s.get("ring") == 24 or s["my"] < 0:
            continue
        if in_any_rect(s["x"], s["y"], 6.0) or in_any_rect(s["x"], -s["y"], 6.0):
            n_skip_in_cliff += 1
            continue

        def z_rule(key, a, sc):
            top = Z_CLOUD + rng_a.uniform(8.0, 28.0)
            return Z_ROCK_BOTTOM, (top - Z_ROCK_BOTTOM) / a["H"]
        place_rock("rock_foot", s["name"], s["x"], s["y"], chunky, (max(s["L"], s["T"]) * 0.8, max(s["L"], s["T"]) * 1.15), z_rule, rng_a)

    # ② 台地の縁（r 226 の少し内外・丈の低い岩 = まん丸の縁を崩す）: 門の軸・拠点の軸・滝の角を避ける
    Rp = float(meta.get("plateau_r", 226.0))
    falls = meta.get("falls_deg") or []
    rng_b = random.Random(ROCK_SEED + 5)
    n_rim_try = int(meta.get("rim_rocks", 44))           # y > 0 の半周ぶん（y の鏡で 2 倍）
    placed = 0
    for k in range(n_rim_try * 3):
        ang = rng_b.uniform(4.0, 176.0)
        if placed >= n_rim_try:
            break
        if abs(ang - 90.0) < 11.0 or ang < 10.0 or ang > 170.0:
            continue
        if any(_ydiff(ang, f_) < 5.0 for f_ in falls):
            continue
        r_ = Rp + rng_b.uniform(-2.5, 6.0)
        x, y = r_ * math.cos(math.radians(ang)), r_ * math.sin(math.radians(ang))
        if any(_dist({"x": x, "y": y}, q) < 11.0 for q in rock_inst if q["role"] == "rock_rim"):
            continue

        def z_rule2(key, a, sc):
            zb = -19.0 + rng_b.uniform(-2.0, 2.0)
            top = zb + a["H"] * sc
            sz = sc if top <= -2.5 else (-2.5 - zb) / a["H"]
            return zb, sz
        place_rock("rock_rim", "rimrock_%03d" % k, x, y, chunky if rng_b.random() < 0.7 else flat, (6.0, 20.0), z_rule2, rng_b)
        placed += 1
    rep.setdefault("rim_notes", {})["rim_rock_placed"] = placed
    for o in rock_inst:
        placed_all.append(o)
        m = _mirror_y(o)
        placed_all.append(m)
        mirror_pairs.append((o["name"], m["name"]))

    # ③ 崖の頂の岩（結晶の根元を避ける）・遺跡・小物 = 主の崖ごと（鏡の側も崖の実物の頂で）。🔴 足跡の下が全部 崖の平らな頂（縁に掛けない = 浮かない）
    top_inst = []
    ruin_keys_landmark = [k for k in ("CC_RUIN_01", "CC_RUIN_02", "CC_RUIN_03", "CC_RUIN_05") if k in ruins]
    TOP_AVOID = 7.0
    n_top_reject = [0]
    for mi, (o, grp) in enumerate(mains_all):
        rng_c = random.Random(zlib.crc32(("top:" + o["name"]).encode("utf-8")))
        g_top = _grid(o["key"])
        a = A[o["key"]]
        hl, ht = a["L"] * o["sx"] / 2.0, a["T"] * o["sy"] / 2.0

        def top_z(wx, wy):
            ul, vl = _local(wx, wy, o["x"], o["y"], o["yaw"])
            h = _h_at(g_top, ul / o["sx"], vl / o["sy"])
            return None if h < HMIN_FRAC * g_top["hmax"] else o["z"] + h * o["sz"]

        def pick_top_point(rad):
            """頂の平らな範囲の中で、結晶の点から TOP_AVOID 以上離れ、半径 rad の足跡（8 点）が全部 頂の面（高さの差 ≤ 2m）に載る点"""
            for _t in range(120):
                ul = rng_c.uniform(-0.70 * hl, 0.70 * hl)
                vl = rng_c.uniform(-0.70 * ht, 0.70 * ht)
                wx, wy = _world(ul, vl, o["x"], o["y"], o["yaw"])
                if any(math.hypot(wx - an["x"], wy - an["y"]) < an["reach"] + TOP_AVOID + rad for an in grp):
                    continue
                zc = top_z(wx, wy)
                if zc is None:
                    continue
                ok = True
                for k in range(8):
                    aa = 2.0 * math.pi * k / 8.0
                    zk = top_z(wx + rad * math.cos(aa), wy + rad * math.sin(aa))
                    if zk is None or abs(zk - zc) > 2.0:
                        ok = False
                        break
                if ok:
                    return wx, wy, zc
                n_top_reject[0] += 1
            return None

        def add_top_rock(j):
            w_max = 9.0
            tp = pick_top_point(0.45 * w_max)
            if not tp:
                return
            wx, wy, wz = tp

            def z_top(key, a2, sc):
                return wz - 0.22 * a2["H"] * sc, sc
            place_rock("rock_top", "%s_toprock%d" % (o["name"], j), wx, wy, chunky if rng_c.random() < 0.75 else flat, (3.5, w_max), z_top, rng_c)
            # 頂の岩は rock_inst に残す（あとの岩が似た隣を避ける相手にする）= 鏡はしない（鏡の側は崖ごとに置く）

        for j in range(rng_c.randint(2, 3)):
            add_top_rock(j)
        # ──── 遺跡 = 頂の目印（柱・アーチ・壁・方尖塔のどれか）+ 崩れた小物。全部の塊に置かない（並びを作らない）
        if ruin_keys_landmark and rng_c.random() < 0.72:
            key = ruin_keys_landmark[rng_c.randrange(len(ruin_keys_landmark))]
            ar = A[key]
            h_target = {"CC_RUIN_01": rng_c.uniform(13.0, 19.0), "CC_RUIN_02": rng_c.uniform(11.0, 16.0), "CC_RUIN_03": rng_c.uniform(8.0, 12.0), "CC_RUIN_05": rng_c.uniform(15.0, 22.0)}[key]
            sc = h_target / ar["H"]
            tp = pick_top_point(0.5 * sc * max(ar["L"], ar["T"]))
            if tp:
                wx, wy, wz = tp
                yaw = rng_c.uniform(0.0, 360.0)
                ruin_o = {"kind": "ruin", "key": key, "name": "%s_ruin" % o["name"], "x": wx, "y": wy, "z": wz - 0.35 + rim_drop, "yaw": yaw, "sx": sc, "sy": sc, "sz": sc, "role": "ruin"}
                top_inst.append(ruin_o)      # p249: 目印の遺跡は今の高さのまま（崖だけ下がる）
                if rim_drop > 0.0:
                    rb_ = _ruin_base(random.Random(zlib.crc32(("base:" + ruin_o["name"]).encode("utf-8"))), ruin_o, A, wz)
                    if rb_ is None:
                        ruin_bases.append({"name": ruin_o["name"], "ok": False})
                    else:
                        top_inst.append(rb_[0])
                        ruin_bases.append({"name": ruin_o["name"], "ok": True, "key": rb_[0]["key"], "float": rb_[1], "bury": rb_[2], "width": rb_[3],
                                           "top": ruin_o["z"] + rb_[0]["peak"], "v": rb_[0]["sz"] / rb_[0]["sx"], "r": math.hypot(wx, wy)})
                # 足元の小物（崩れた石・ドラム）= 目印の遺跡のすぐ脇（足跡の下が頂の面の点だけ）
                extra = [k for k in ("CC_RUIN_04", "CC_RUIN_06") if k in ruins] + debris
                if extra and rng_c.random() < 0.8:
                    k2 = extra[rng_c.randrange(len(extra))]
                    a2 = A[k2]
                    w2 = rng_c.uniform(5.0, 12.0) if a2["group"] != "debris" else rng_c.uniform(8.0, 16.0)
                    s2 = w2 / max(a2["L"], a2["T"])
                    for _t in range(12):
                        ang = rng_c.uniform(0.0, 2.0 * math.pi)
                        d = sc * max(ar["L"], ar["T"]) * 0.75 + rng_c.uniform(1.0, 3.0)
                        x2, y2 = wx + d * math.cos(ang), wy + d * math.sin(ang)
                        z2 = top_z(x2, y2)
                        if z2 is None:
                            continue
                        if not all((top_z(x2 + 0.4 * w2 * math.cos(b_), y2 + 0.4 * w2 * math.sin(b_)) or -1e9) > z2 - 2.0 for b_ in (0.0, 1.57, 3.14, 4.71)):
                            continue
                        kind = "debris" if a2["group"] == "debris" else "ruin"
                        top_inst.append({"kind": kind, "key": k2, "name": "%s_rx" % o["name"], "x": x2, "y": y2, "z": z2 - 0.15, "yaw": rng_c.uniform(0.0, 360.0),
                                         "sx": s2, "sy": s2, "sz": s2, "role": kind})
                        break
        # ──── 崖の頂の小物（遺跡のない塊にも）
        if debris and rng_c.random() < 0.55:
            k3 = debris[rng_c.randrange(len(debris))]
            a3 = A[k3]
            w3 = rng_c.uniform(10.0, 22.0)
            s3 = w3 / max(a3["L"], a3["T"])
            tp = pick_top_point(0.45 * w3)
            if tp:
                wx, wy, wz = tp
                top_inst.append({"kind": "debris", "key": k3, "name": "%s_deb" % o["name"], "x": wx, "y": wy, "z": wz - 0.12, "yaw": rng_c.uniform(0.0, 360.0), "sx": s3, "sy": s3, "sz": s3, "role": "debris"})
    placed_all.extend([q for q in rock_inst if q["role"] == "rock_top"])
    placed_all.extend(top_inst)

    # ---------------- 報告（結晶の根元の下の崖の面 / 使った資産 / 似た対）
    gaps = [r["gap"] for r in anchor_rows if r["gap"] is not None]
    rep["rim_drop"] = {"m": rim_drop, "ruin_bases": ruin_bases}
    rep["cliffs"] = {
        "massifs": len(mains_all), "n_cliffs_main": sum(1 for q in placed_all if q["role"] == "cliff"), "n_shoulder": sum(1 for q in placed_all if q["role"] == "cliff_shoulder"),
        "n_far": sum(1 for q in placed_all if q["role"] == "cliff_far"), "n_foot": sum(1 for q in placed_all if q["role"] == "rock_foot"),
        "n_rim": sum(1 for q in placed_all if q["role"] == "rock_rim"), "n_top": sum(1 for q in placed_all if q["role"] == "rock_top"),
        "ruins": sum(1 for q in placed_all if q["kind"] == "ruin"), "debris": sum(1 for q in placed_all if q["kind"] == "debris"),
        "skip_in_cliff": n_skip_in_cliff, "anchors": len(anchors), "anchors_on_cliff": sum(len(g_) for _o, g_ in mains_all), "fail": fail,
        "top_reject": n_top_reject[0],
        "root_gap": {"n": len(gaps), "float_max": -min(gaps) if gaps else None, "float_n": sum(1 for v in gaps if v < -ROOT_FLOAT_MAX - 1e-3), "bury_max": max(gaps) if gaps else None, "bury_med": sorted(gaps)[len(gaps) // 2] if gaps else None},
        "pairs_by_key": pairs_by_key(placed_all),
        "keys": {k: sum(1 for q in placed_all if q["key"] == k) for k in sorted({q["key"] for q in placed_all})},
    }
    return placed_all


def _resolve_rim_stack(rocks, A, rep):
    """旧（C-2N-D）の積み石の塔。環境変数 CC_RIM_STACK=1 のときだけ（C-172 で Ric が却下 = 既定にしない・コードは消さない = docs/70）"""
    rock_keys = sorted(k for k, a in A.items() if a.get("group") == "rock" and not a.get("missing") and k in ("CC_RIMROCK_01", "CC_RIMROCK_02", "CC_RIMROCK_03", "CC_RIMROCK_04"))
    rng = random.Random(ROCK_SEED)
    tops, extra, mirror_pairs, gaps, vneed = [], [], [], [], []
    by_base = {}
    for s in rocks:
        by_base.setdefault((s["ring"], s["k"], s["mx"]), []).append(s)
    for base in sorted(by_base):
        grp = sorted(by_base[base], key=lambda s: -s["my"])
        s0 = grp[0]
        for _try in range(ROCK_TRIES):
            key = rock_keys[rng.randrange(len(rock_keys))]
            a = A[key]
            yaw0 = rng.uniform(0.0, 360.0)
            jit = rng.uniform(*ROCK_JITTER)
            s_h = max(s0["L"], s0["T"]) / max(a["L"], a["T"]) * jit
            need = s0["z_top"] - s0["z"]
            v_need = need / (a["H"] * s_h)
            v = min(max(v_need, 1.0), ROCK_VCAP)
            stack = [(key, yaw0, s_h, v, s0["z_top"])]
            zb = s0["z_top"] - a["H"] * s_h * v
            while zb > s0["z"] + 1.0 and len(stack) < ROCK_STACK_MAX:
                pk, _py, ps, pv, pt = stack[-1]
                k2 = [k for k in rock_keys if k != pk][rng.randrange(len(rock_keys) - 1)]
                a2 = A[k2]
                y2 = rng.uniform(0.0, 360.0)
                s2 = ps * rng.uniform(*ROCK_STACK_WIDEN)
                top2 = zb + ROCK_STACK_OVERLAP * A[pk]["H"] * ps * pv
                v2 = min(max((top2 - s0["z"]) / (a2["H"] * s2), 1.0), ROCK_VCAP)
                stack.append((k2, y2, s2, v2, top2))
                zb = top2 - a2["H"] * s2 * v2
            cand = []
            for s in grp:
                mirror = s["my"] != s0["my"]
                for lvl, (kk, yy, ss, vv, tt) in enumerate(stack):
                    zz = tt - A[kk]["H"] * ss * vv
                    cand.append({"kind": "rim_rock", "key": kk, "name": s["name"] + ("" if lvl == 0 else "_s%d" % lvl), "x": s["x"], "y": s["y"],
                                 "z": zz, "yaw": ((-yy) % 360.0) if mirror else yy, "sx": ss, "sy": ss, "sz": ss * vv, "v": vv,
                                 "v_need": v_need, "gap": zz - s["z"], "ring": s["ring"], "level": lvl})
            near_bad = any(_similar(c, p) and _dist(c, p) <= SIM_NEAR for c in cand for p in tops + extra)
            pair_bad = any(_similar(cand[i], cand[j]) and _dist(cand[i], cand[j]) <= SIM_NEAR for i in range(len(cand)) for j in range(i + 1, len(cand)))
            if not near_bad and not pair_bad:
                break
        tops.extend(c for c in cand if c["level"] == 0)
        extra.extend(c for c in cand if c["level"] > 0)
    rep["rock"] = {"n": len(tops), "n_all": len(tops) + len(extra)}
    return tops + extra


def resolve(slots, A, meta=None):
    """slots（設計）+ A（資産の寸法）→ (インスタンス, 報告)。足りない資産は 🔴 で止める（黙ってプロキシにしない = docs/13 §16.5）"""
    meta = meta or {}
    inst, rep = [], {"missing": [], "rock": {}}
    ring_slots = [s for s in slots if s["kind"] == "rim_rock"]
    skip = ("rim_rock", "rim_anchor", "rail", "giant", "beam")
    for s in slots:
        if s["kind"] in skip:
            continue
        a = A.get(s["key"])
        if not a or a.get("missing"):
            rep["missing"].append(s["key"])
            continue
        inst.append({"kind": s["kind"], "key": s["key"], "name": s["name"], "x": s["x"], "y": s["y"], "z": s["z"], "yaw": s["yaw"] % 360.0,
                     "sx": s["L"] / a["L"], "sy": s["T"] / a["T"], "sz": s["H"] / a["H"]})
    # ---- 縁
    if os.environ.get("CC_RIM_STACK") == "1":
        inst.extend(_resolve_rim_stack(ring_slots, A, rep))
    elif ring_slots:
        inst.extend(_resolve_rim(slots, A, meta, rep))
    # ---- 柵の資産（機体が届かない床の縁の飾り）= 一様の倍率（slot の L = 長さ）。CC_RAIL_01（整った手すり）を主に、CC_RAIL_02（崩れた板）をときどき
    rail_keys = sorted(k for k, a in A.items() if a.get("group") == "rail" and not a.get("missing"))
    rng_r = random.Random(ROCK_SEED + 41)
    for s in [q for q in slots if q["kind"] == "rail"]:
        if not rail_keys:
            rep["missing"].append("CC_RAIL_*")
            break
        key = rail_keys[0] if rng_r.random() < 0.82 else rail_keys[-1]
        a = A[key]
        sc = s["L"] / a["L"]
        inst.append({"kind": "rail", "key": key, "name": s["name"], "x": s["x"], "y": s["y"], "z": s["z"], "yaw": s["yaw"] % 360.0, "sx": sc, "sy": sc, "sz": sc, "role": "rail"})
    # ---- 🔴 C-2N-F: ハローの梁（弧ごとの置き場 → cc_beams の規則で区画へ）
    inst.extend(CB.resolve_beams(slots, A, rep))
    # ---- 遠景の巨大構造（候補・既定 OFF）= 高さ合わせの一様の倍率（比率が発注と違う = 名指し）
    for s in [q for q in slots if q["kind"] == "giant"]:
        a = A.get(s["key"])
        if not a or a.get("missing"):
            rep["missing"].append(s["key"])
            continue
        sc = s["H"] / a["H"]
        inst.append({"kind": "giant", "key": s["key"], "name": s["name"], "x": s["x"], "y": s["y"], "z": s["z"], "yaw": s["yaw"] % 360.0, "sx": sc, "sy": sc, "sz": sc, "role": "giant"})
    rep["n_used_keys"] = sorted({i["key"] for i in inst})
    if ring_slots:
        rep["rock"]["pairs_before"] = procedural_rock_pairs(slots)
    return inst, rep


def report_lines(rep):
    out = []
    rd = rep.get("rim_drop") or {}
    if rd.get("m", 0.0) > 0.0:
        bs = rd.get("ruin_bases") or []
        bad = [b["name"] for b in bs if not b.get("ok")]
        out.append("[CC-RIMDROP] 縁の崖と結晶を %.0f m 下げた（Ric 2026-11-23）｜ 今の高さのまま残した目印の遺跡 %d つ = 下だけ岩の台: %s%s" % (
            rd["m"], len(bs), " / ".join("%s（%s・幅 %.0f m・縦 × %.2f・頂 %+.1f m・r %.0f・浮き ≤ %.1f・埋まり %.1f m）" % (b["name"], b["key"], b["width"], b["v"], b["top"], b["r"], b["float"], b["bury"]) for b in bs if b.get("ok")),
            (" ｜ 🔴 台が見つからない（遺跡が宙に浮く）: " + ", ".join(bad)) if bad else ""))
    if rep.get("missing"):
        out.append("[CC-SLOT] 🔴 資産が無い: %s（tools/cc_kit_intake.py を先に）" % ", ".join(sorted(set(rep["missing"]))))
    c = rep.get("cliffs") or {}
    if c:
        out.append("[CC-SLOT] 縁（崖）: 塊 %d（主の崖 %d・肩 %d・遠くの崖 %d）｜ 岩 = 崖の足元 %d・台地の縁 %d・崖の頂 %d ｜ 遺跡 %d・小物 %d ｜ 崖の足跡の中で省いた置き場 %d ｜ 崖を作れなかった組 %s ｜ 頂の点で足跡が縁に掛かって引き直した数 %d"
                   % (c["massifs"], c["n_cliffs_main"], c["n_shoulder"], c["n_far"], c["n_foot"], c["n_rim"], c["n_top"], c["ruins"], c["debris"], c["skip_in_cliff"], c["fail"] or "なし", c.get("top_reject", 0)))
        rg = c["root_gap"]
        out.append("[CC-SLOT] 結晶の点 %d のうち崖に載った %d ｜ 根元の実物 %d 本（面 − 根元の下端）: 🔴 浮く最大 %.2fm（0.30m を越えた根元 %d 本）・埋まる中央 %.2fm・最大 %.2fm"
                   % (c["anchors"], c["anchors_on_cliff"], rg["n"], rg["float_max"], rg["float_n"], rg["bury_med"], rg["bury_max"]))
        kk = "・".join("%s %d" % (k.replace("CC_", ""), n) for k, n in c["keys"].items())
        out.append("[CC-SLOT] 種類ごとの数: %s" % kk)
        pk = c["pairs_by_key"]
        bad = [k for k, v in pk.items() if v["near"] > 0]
        out.append("[CC-SLOT] 似た対（資産の種類ごと・向きの差 < 30°・大きさの比 < 15%%・隣 = 岩 ≤ 80m / 崖 ≤ 200m）: 隣どうしで似た対のある種類 %d ｜ %s"
                   % (len(bad), "・".join("%s %d/%d" % (k.replace("CC_", ""), pk[k]["near"], pk[k]["all"]) for k in sorted(pk))))
    r = rep.get("rock") or {}
    if r.get("n"):
        out.append("[CC-SLOT] 🔴 積み石の塔（CC_RIM_STACK=1 = C-2N-D の見え）: 頂の岩 %d・全 %d 個" % (r["n"], r["n_all"]))
    b = rep.get("beams") or {}
    if b:
        sz = b["size"]
        out.append("[CC-SLOT] 梁（C-2N-F・cc_beams）: 区画 %d（01 %d・02 %d）= %d 列 × 幅 %.1fm ｜ 一様の倍率 01 ×%.2f（%.1f × %.1f × %.1fm）・02 ×%.2f（%.1f × %.1f × %.1fm）｜ 長さの引き伸ばし 最大 %.3f（上限 %.2f・超えた区画 %d）｜ 足 = 橋脚の上 %d・宙 %d・体の下の橋脚 %d ｜ 同じ形の並び（同じ資産・同じ向きの連）最長 %d・3 以上の連 %d ｜ tris %s"
                   % (b["n"], b["by_key"][CB.STD], b["by_key"][CB.DMG], b["rows"], b["row_w"], b["scale"][CB.STD], *sz[CB.STD], b["scale"][CB.DMG], *sz[CB.DMG],
                      b["stretch_max"], b["stretch_limit"], b["bad"], b["feet_pier"], b["feet_float"], b["piers_under_body"], b["run_longest"], b["runs_ge3"], format(b["tris"], ",")))
        if b["bad"]:
            out.append("[CC-SLOT] 🔴 梁の引き伸ばしが上限を超えた区画 %d（黙って伸ばさない = 設計の区画の数を直す）" % b["bad"])
    return out
