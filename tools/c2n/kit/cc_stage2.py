# -*- coding: utf-8 -*-
"""L-B 段 2: 置かれた資産を盤面へ組む（Transform だけ・メッシュは触らない = docs/13）。真実源 = 設計の当たりの箱（走れる面・当たりは 1 頂点も変えない）。

  🔴 Ric 2026-11-12 19:09（docs/80 §13.11）: 「棚に無い物を待って止まらない。今ある資産で組める所まで組み、足りない物は発注表に書く」。
  置き方 = docs/82 §1.4 の「置き方 X」+ 物差し（cc_face_fit = 機体の高さの帯で、見えの面と当たりの面のずれ ±10cm）:
    ① 高さを当たりの箱に合わせる一様の倍率 ② 長さは n 個並べる（継ぎ目は OVERLAP_M だけ重ねる）
    ③ 両面が触れる部品（遮蔽）= 厚みを「帯の面の中央値」が当たりの両面に来る倍率 / 片面だけ触れる部品（胸壁・腰壁）= 厚みは一様のまま、道の側の面の中央値を当たりの道の側の面へ
  見えの切り替え = xgear.LB のビット（18 がタグ CCK_LB2_<ビット> = 段 2 の物 / CCK_LB2X_<ビット> = 段 2 が置き換える段 1 の見え を焼く）:
    128 触れる部品（腰壁 172 区画・胸壁 24 区画・遮蔽 18 基）/ 256 触れない構造（ハローの橋脚 16 = 基部 + 軸の 2 段）/ 2048 結晶の母岩（当たり無し・走れる面の外）

  py -3 -X utf8 tools/c2n/kit/cc_stage2.py [--verify]      # --verify = 置いた後の盤面の座標で、物差しを測り直す（変換の検算・全部の遮蔽と胸壁 + 腰壁は 8 区画ごと）
"""
import contextlib
import io
import json
import math
import os
import sys

import numpy as np

KIT = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(os.path.dirname(os.path.dirname(KIT)))
for _p in (KIT, os.path.join(REPO, "tools"), os.path.join(REPO, "tools", "c2n", "designer")):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import cc_face_fit as FF  # noqa: E402
import cc_kit_intake as KI  # noqa: E402
import cc_proc as CP  # noqa: E402

LB_TOUCH, LB_STRUCT, LB_DENS, LB_HALO = 128, 256, 2048, 4096
LB_MESA, LB_COVERMIX = 8192, 16384      # 🔴 L-C 段 C: 近い台地の資産 / 遮蔽の混ぜ（切る = L-B を閉じたときの見え = xgear.LB 8191）
DRUM_KEYS = ("CC_RIMROCK_02", "CC_RIMROCK_04", "CC_RIMROCK_07", "CC_RIMROCK_03")      # 背のある岩 = 沈んだ広場の円筒の裾（敵対役 =「持ち上がった太鼓に見える」）
DRUM_N = 22
# 資産の割り当て（cc_face_fit の合格の表 = tools/look/lb0/face_fit_ruler.txt）
KEY_WAIST = "CC_WAISTWALL_01"       # 腰壁（片面）: ずれ −2.1 / +0.9cm
# 🔴 Ric 2026-11-13（docs/80 §13.13）: 腰壁は同じ系統の 2 体に絞る = CC_WAISTWALL_01 と CC_PARAPET_01（どちらも「切石を水平の段に積み、平らな笠石を載せた壁」= 目地の向きと石の大きさが近い）。
#    外した 2 体 = CC_PARAPET_02（大きな粗い岩の塊 = 敵対役「腰壁の左 2 区画だけ岩肌の別模様」）・CC_COVER_BOX_10A（丸みのある乱積み + 割れた天端）。
#    並び = 同じ資産が 3 個以上続かない（下の place_single の規則）。折れ目の短い 28 区画だけは CC_WAISTWALL_02（01・PARAPET_01 では長さの倍率が 0.62〜0.68 = 幅の外）
KEYS_WAIST_MIX = ("CC_WAISTWALL_01", "CC_PARAPET_01")
#   🔴 批評 1 回目（N・4 体とも「同じ石積みの区画が同じ向きで 9 個以上並ぶ」）: 腰壁の物差しを通った資産（face_fit_ruler.txt の腰壁の行）を、区画と位置で決まる順に混ぜる
KEY_WAIST_SHORT = "CC_WAISTWALL_02"  # 腰壁の短い区画（柵の折れ目の 1.1〜1.4m・28 区画）= 01 では長さの倍率 0.62〜0.68（幅の外）→ 寸の詰まった 02（高さ 1.2m で長さ 1.70m）を倍率 0.80 以上で
KEY_PARAPET = "CC_PARAPET_01"       # 胸壁（片面）
KEY_COVER = "CC_COVER_BOX_10B"      # 遮蔽（両面 + 端）: 合格はこの 1 体だけ
# 🔴 L-C 段 C（docs/81 §0a の 7 = 遮蔽 18 基が 1 種だけ = 反復）: 物差しを通った 3 体（10B −5.8 / +8.0cm・FLUSH_01 −2.8 / +4.0・FLUSH_03 −2.4 / +3.7 = tools/look/lc1/face_fit_new.txt）を混ぜる。
#    CC_WALL_FLUSH_02 は遮蔽では厚みの倍率 1.80（上限 1.35）・面のずれ +19.7cm = 物差しの外 → 使わない（腰壁では通るが、腰壁は Ric の 2 体の裁定）。
#    決まり: 青と赤の鏡映の対（y → −y）は同じ資産（公平）/ 東と西は変える / 鍵 = (|x|, |y| の丸め, 西 W・東 E・軸の上 C)
COVER_MIX = {
    # 🔴 C-2P（docs/83・Ric 2026-11-15）: 闘技場の環の 8 基は無くなり（コアの輪の外は回廊）、内部の対角 4 基と中州 3 基 × 2 が足された。(|x|, |y|, 側) のいちばん近い行（2m 以内）で引く
    (12.0, 12.0, "W"): "CC_WALL_FLUSH_01", (12.0, 12.0, "E"): "CC_COVER_BOX_10B",          # コアの内部の対角（10m）
    (0.0, 146.0, "C"): "CC_COVER_BOX_10B",                                               # 中央レーン 1（10m）
    (0.0, 78.0, "C"): "CC_WALL_FLUSH_03",                                                # 中央レーン 2（坂の上・10m）
    (98.0, 0.0, "W"): "CC_WALL_FLUSH_01", (98.0, 0.0, "E"): "CC_WALL_FLUSH_03",            # 門前の広場（前のサブ拠点）の遮蔽（6m）
    (43.4, 120.5, "W"): "CC_COVER_BOX_10B", (43.4, 120.5, "E"): "CC_WALL_FLUSH_03",        # 側面の遮蔽（6m）
    (126.2, 114.9, "W"): "CC_WALL_FLUSH_03", (114.5, 95.7, "W"): "CC_COVER_BOX_10B", (137.0, 95.2, "W"): "CC_WALL_FLUSH_01",   # 中州（西の 2 つ・6m × 3）
}


def cover_mix_key(cx, cy):
    side = "C" if abs(cx) < 0.5 else ("W" if cx < 0 else "E")
    best = min((k for k in COVER_MIX if k[2] == side), key=lambda k: math.hypot(abs(cx) - k[0], abs(cy) - k[1]), default=None)
    if best is None or math.hypot(abs(cx) - best[0], abs(cy) - best[1]) > 2.0:
        return None
    return best
# 🔴 L-C 段 C: 近い台地（docs/81 §4b = 盤面の中心から 1,500m の内の 20 か所）。資産 = 置かれた 3 種（MESA_02・SPIRE_ROCK はまだ無い = 岩塔と尖岩は添えない）
MESA_KEYS = ("CC_MESA_01", "CC_MESA_03", "CC_MESA_04")
MESA_YAWS = (0.0, 73.0, 151.0, 212.0, 287.0)       # §4b の 2: 向き 5 通り
MESA_Z_CLOUD = -60.0                                # 外の雲海の面（cc_slots.Z_CLOUD）
MESA_BURY = 3.0                                     # 資産の底は雲海の面より少なくともこれだけ下（浮いて見えない）
MESA_TEX_CONTRAST = 0.5                             # 近い台地の資産のテクスチャの輝度の振れ（1 = そのまま / 0 = 無地）= 横縞が帯に読めない量（框 xrc・vA で決めた）
KEY_HALO_BASE, KEY_HALO_SHAFT = "CC_AQUEDUCT_PIER_02", "CC_AQUEDUCT_PIER_03"
HALO_BASE_H = 10.5                  # ハローの橋脚 24m = 基部 10.5m（霧の上に出るのは上の 5m）+ 軸 13.5m（一様の倍率・引き伸ばさない）
OVERLAP_M = 0.06                    # 継ぎ目の重ね（片側）
ROCK_KEYS = ("CC_RIMROCK_05", "CC_RIMROCK_06", "CC_RIMROCK_08", "CC_RIMROCK_01")     # 低い岩（高さ ÷ 長さ 0.12〜0.65）= 根元に半分埋める
ROCK_KINDS = ("rim", "rim_gate", "satellite", "shade", "cavity_low", "outer_cavity")     # 🔴 round 2: boxes (CLIFF) under cavity clusters read as plain pedestals -> rocks around the roots (only clusters above the mist)                                 # 地面のある群れだけ（梁・柱の冠の上と、霧の中の群れには置かない）
ROCK_MIN_Z = -8.0                   # 雲の層の上面（−8.1m）より上の群れだけ
# 🔴 β 盤面の改良（Ric 2026-11-25・docs/80 13.20 ③）: 「雲から生えているのは意匠と異なります」+ 近くの四角い岩をざらざらした岩へ。
#    ① 結晶の台の箱（設計の類 CRYS_PED = 陰の結晶列 8 × 4 m・衛星 7 × 5 m）→ 荒い岩の柱（s8_ped・箱の足跡と向き・頂 = 群れの根元 + 0.25m・底は雲の下）
#    ② 雲の中から生える群れ（根元 z −14 = 雲の層の下 = 母岩の無い群れ）→ 根元に雲から少し出る荒い岩（s8_reef・頂 −6.4m = 雲の上面 −8.1m の 1.7m 上 = 13.19 の「雲海から少し岩肌」）
#    見え = xgear.LB のビット 32768（入 = 既定 = 岩を出して箱を隠す / 切 = 前の見え）。当たり無し = 走れる面・射線・検査（B.solids）は 1 つも変えない
LB_PED = 32768
PED_KEYS = ("CC_RIMROCK_07", "CC_RIMROCK_02")     # 背のある荒い岩・頂が平ら寄り（頂の帯 = 高さの 90% の断面の最も狭い半幅 0.26 × 資産の長さ）
PED_BOX_BASES = ("shade_rock", "crys_rock")
PED_REEF_KINDS = ("satellite", "outer_cavity", "cavity_low")
PED_HIDE_Z = -10.5                  # 岩の底はここより下（雲の層のいちばん下の不透明な 1 枚 −9.3m の 1.2m 下 = 浮いて見えない）
PED_TOP_EMBED = 0.25                # ① 岩の頂 = 群れの根元 + これ（根を岩に埋める）
PED_REEF_TOP = -6.4                 # ② 岩の頂（雲の上面 −8.1m の 1.7m 上）
PED_REEF_TOP_LOW = (-7.9, -7.4)     # ② 先だけ雲から出る低い群れ（空洞の低い群れ = 頂 −7m 前後）: 岩の頂 = 結晶の頂 − 0.6m をこの範囲へ
PED_REEF_P = 60.0                   # ② 岩の頂の 0.4m 下で覆う結晶の軸の割合（パーセンタイル）
PED_MARGIN = 0.8
PED_STRETCH_MAX = 1.35              # 高さだけの引き伸ばしの上限（荒い岩の肌理が縦に伸びて見えない範囲）
PED_U = (5.0, 22.0)                 # ② 一様の倍率の下限・上限（岩の長さ ≈ 0.98 × 倍率 m）
KINDS = {   # 置く物の種類 → (xgear.CCKitAsset のビット, 元の類, 既定, xgear.LB のビット)
    "s2_waist": (32768, "WALL", False, LB_TOUCH),      # 🔴 C-2P: 外環の壁の撤去 = 既定 OFF（置いてはある = 前後の計測用）
    "s2_parapet": (65536, "WALL", True, LB_TOUCH),
    "s2_cover": (131072, "COVER", True, LB_TOUCH),
    "s2_halo": (262144, "PIER", True, LB_STRUCT),
    "s2_rock": (524288, "ROCK", True, LB_DENS),
    "s2_drum": (1048576, "ROCK", True, LB_HALO),
    "s3_cover": (2097152, "COVER", True, LB_COVERMIX),
    "s3_mesa": (4194304, "RIDGE1", False, LB_MESA),     # 🔴 C-4H: 前の割り当て = 既定 OFF（置いてはある = ビットで戻せる）
    "s4_mesa": (8388608, "RIDGE1", True, LB_MESA),      # 🔴 C-4H: 新しい割り当て（CC_MESA_02 入り）。xgear.LB の 8192 が切なら手続きの台地（類 RIDGE1）へ戻るのは前と同じ
    "s4_cpier": (16777216, "PIER", True, 0),            # 🔴 C-4H: 道の橋脚の資産。xgear.LB のビットには結ばない（結ぶと「資産のビット入 + LB のビット切」で橋脚が 1 本も出ない穴が出来る）
    "s8_ped": (524288, "ROCK", True, LB_PED),           # 🔴 β: 結晶の台の荒い岩（箱の代わり・影あり = 前の箱と同じ）
    "s8_reef": (524288, "ROCK", True, LB_PED),          # 🔴 β: 雲の中から生える群れの根元の荒い岩（影なし = 母岩と同じ）
}
# 🔴 C-4H: 近い台地の新しい割り当ての候補 = 前の 3 種 + 置かれた CC_MESA_02（docs/81 #45）
MESA_KEYS4 = MESA_KEYS + ("CC_MESA_02",)
# 新しい割り当ての作り方: "pairs" = 前の割り当てを写し、隣どうしが同じ資産の対だけ、片方（象限の番号が偶数の側 = 盤面の中心について点対称）を CC_MESA_02 へ替える（替わるのは 4 か所だけ）
#                         "ring"  = 候補に CC_MESA_02 を足して環の全体の決まりを回し直す（12 か所が替わる・CC_MESA_02 は 6 か所 = tools/look/c4h/assets_report.md §2 の [F]）
MESA4_MODE = "pairs"
# 🔴 C-4H: 道の橋脚（docs/81 #9〜#12）。測った形（tools/look/c4h/assets_report.md §1）: M01・M02 = 壁の形・アーチが貫通 / N01・N02 = 四角い塔・アーチは貫通していない（発注と違う = 名指し）
CPIER_M = ("CC_CAUSEWAY_PIER_M01", "CC_CAUSEWAY_PIER_M02")
CPIER_N = ("CC_CAUSEWAY_PIER_N01", "CC_CAUSEWAY_PIER_N02")
CPIER_EDGE_M = 0.5          # 橋脚の足跡は床の縁からこれだけ内（片側）= 道を横切る向きの長さの上限 = 床の幅 − 2 × これ
# 系統 → (資産の組, 床の幅 m〔設計の値: 中環 r 101〜115・側面 FR ± 7・中央レーン 24・外環 r 209〜221・門の道 12・中州の入口 12〕, 1 か所に並べる数)
CPIER_FAM = {"ring_pier": (CPIER_M, 14.0, 1), "flank_pier": (CPIER_M, 14.0, 1), "lane": (CPIER_M, 24.0, 2),
             "outer_pier": (CPIER_N, 12.0, 1), "gate": (CPIER_N, 12.0, 1), "isle": (CPIER_N, 12.0, 1)}
CPIER_KEEP = ("tb_",)       # 手続きのまま残す箱の名前の頭（可動橋の台の下の塊・軸の塔の足 = 段丘まで「今の橋脚の材」= docs/81 §2-E.1）
#                             系統ごと外すには CPIER_FAM からその行を消す（その系統の箱は類 PIER の残りの写しへ入り、手続きのまま出る）
CPIER_HUE_RATIO = 2.0       # 材の軸ごとの倍率（表の色 ÷ テクスチャの平均）の最大 ÷ 最小がこれを越える橋脚 = 表の色相 × テクスチャの輝度で描く（export_ue の asset_mats・切る = 大きい数にする）
# 段 2 が置き換える段 1 の見え（当たりは残る）: 類（アクタ）と、置く物の種類（資産のインスタンス）
X_CLASSES = {"WATER": 4, "WALL": LB_TOUCH, "PXA_FENCE_OUTER_WALL": LB_TOUCH, "PXA_FENCE_OUTER_GUNMETAL": LB_TOUCH,
             "PX_COVER_COVER": LB_TOUCH, "PX_COVER_GUNMETAL": LB_TOUCH, "PX_COVER_GLOW_W": LB_TOUCH}
X_KINDS = {"halo_pier": LB_STRUCT, "s2_cover": LB_COVERMIX}      # 🔴 L-C 段 C: 遮蔽の混ぜ（16384）が入のとき、前の遮蔽（10B だけの 18 基）を隠す
# 🔴 L-C 段 C: 近い台地の資産（8192）が入のとき、類 RIDGE1（遠い山塊 R1 + 手続きの台地）を隠し、RIDGE1F（遠い山塊 R1 だけ = export_ue が RIDGE1 から台地の三角形を除いて作る）を出す
X_CLASSES["RIDGE1"] = LB_MESA
X_CLASSES["CRYS_PED"] = LB_PED      # 🔴 β: 結晶の台の箱（設計の類 CRYS_PED）= 荒い岩（s8_ped）が入のとき隠す
ON_CLASSES = {"RIDGE1F": LB_MESA}

_LOCAL, _MAPS = {}, {}


def local(key):
    """conform 済みの glb → 局所の三角形（u = 長手・v = 短手〔glTF の z〕・h = 上・外接の箱の中心の底が原点）・3 辺・箱の中心のずれ（glb の原点から）"""
    if key not in _LOCAL:
        P, T = KI.geometry(*KI.read_glb(os.path.join(KI.OUT_SUB, key + "_ai.glb"))[:2])
        P = np.array(P, np.float64)
        mn, mx = P.min(0), P.max(0)
        c = np.array([(mx[0] + mn[0]) / 2, (mx[2] + mn[2]) / 2, mn[1]])
        Q = np.stack([P[:, 0] - c[0], P[:, 2] - c[1], P[:, 1] - c[2]], 1)
        _LOCAL[key] = ([tuple(tuple(Q[i]) for i in t) for t in T], (float(mx[0] - mn[0]), float(mx[2] - mn[2]), float(mx[1] - mn[1])), c)
    return _LOCAL[key]


def face_meds(key, Hb, L_piece):
    """帯の中の面の中央値（外接の面からのくぼみ ÷ 厚み・長さ）: −T・+T（v の小さい側・大きい側）と −L・+L（端）= cc_face_fit.fit と同じ帯・同じ端の除き方"""
    maps = _MAPS[key]
    N = FF.N
    z = (np.arange(N) + 0.5) / N * Hb
    band = (z >= FF.BAND_LO) & (z <= FF.BAND_HI)
    xs = (np.arange(N) + 0.5) / N
    edge = max(0.10 / max(1e-6, L_piece), 0.03)
    keep = (xs >= edge) & (xs <= 1.0 - edge)
    dmin, dmax = maps[1]
    rec = {"-T": dmin[keep][:, band], "+T": 1.0 - dmax[keep][:, band]}
    emin, emax = maps[0]
    rec.update({"-L": emin[:, band], "+L": 1.0 - emax[:, band]})
    return {k: (float(np.median(v[np.isfinite(v)])) if np.isfinite(v).any() else 0.0) for k, v in rec.items()}


def _inst(kind, key, name, cx, cy, z, yaw, sx, sy, sz):
    """箱の中心の底を (cx, cy, z) に置く（glb の原点が箱の中心からずれている分を戻す）。向き yaw = 東から反時計回り°（資産の +u）"""
    _t, _e, c = local(key)
    cs, sn = math.cos(math.radians(yaw)), math.sin(math.radians(yaw))
    u, v, h = c[0] * sx, c[1] * sy, c[2] * sz
    # 盤面 = 置き場 + u·(cos, sin) + v·(sin, −cos)（cc_part_check.asset_tris・18 の place_assets と同じ写像）
    return {"kind": kind, "key": key, "name": name, "x": cx - (u * cs + v * sn), "y": cy - (u * sn - v * cs), "z": z - h, "yaw": yaw % 360.0,
            "sx": sx, "sy": sy, "sz": sz}


def _fit(key, slot):
    tris, ext, _c = local(key)
    f = FF.fit(tris, ext, slot, _MAPS, key)
    return f, ext


def build(B, recc=None):
    """設計 B → 段 2 の資産のインスタンス。戻り = {"instances", "lines", "lb2", "report"}"""
    R = B.raster(res=1.0)

    def walk(x, y):
        i, j = int((x - R["x0"]) / R["res"]), int((y - R["y0"]) / R["res"])
        return 0 <= i < R["nx"] and 0 <= j < R["ny"] and R["cnt"][j, i] > 0

    def side_hits(cx, cy, L, T, yaw, sg):
        c, s = math.cos(math.radians(yaw)), math.sin(math.radians(yaw))
        hits = 0
        for k in range(9):
            t = ((k + 0.5) / 9 - 0.5) * L
            for off in (1.2, 1.8, 2.4):
                v = sg * (T / 2 + off)
                hits += walk(cx + t * c - v * s, cy + t * s + v * c)
        return hits / 27.0

    inst, lines, rep = [], [], {"slots": []}

    def place_single(kind, key, name, cx, cy, L, T, H, yaw, z0, key_short=None, mix=None):
        """片面だけ触れる部品（腰壁・胸壁）: 道の側 = 走れる面のある側"""
        hp, hm = side_hits(cx, cy, L, T, yaw, +1), side_hits(cx, cy, L, T, yaw, -1)
        sg = 1.0 if hp >= hm else -1.0
        f, ext = _fit(key, ("腰壁", 0.0, T, H, 1))
        u = H / ext[2]
        L_nat = ext[0] * u
        n = max(1, int(round(L / L_nat)))
        kL = (L / n + 2.0 * OVERLAP_M) / L_nat
        if kL < FF.KL_LO and key_short:
            # 短い区画 = 寸の詰まった資産へ。重ねを「長さの倍率 0.80」に届くまで広げる（折れ目の区画 = 両隣の壁の厚みの中へ入る）
            key = key_short
            f, ext = _fit(key, ("腰壁", 0.0, T, H, 1))
            u = H / ext[2]
            L_nat = ext[0] * u
            n = max(1, int(round(L / L_nat)))
            kL = max((L / n + 2.0 * OVERLAP_M) / L_nat, FF.KL_LO)
        face = "-T" if "-T" in f["face"] else "+T"
        med = face_meds(key, H, L_nat * kL)[face]
        T_vis = ext[1] * u
        d = T / 2.0 - T_vis * (0.5 - med)                      # 資産の中心を当たりの中心から道の側へ寄せる量
        # 資産の −v の面は、向き yaw のとき +法線の側を向く（盤面 = u·(cos, sin) + v·(sin, −cos)）
        yaw_i = yaw if ((face == "-T") == (sg > 0)) else yaw + 180.0
        c, s = math.cos(math.radians(yaw)), math.sin(math.radians(yaw))
        if mix and n >= 3:
            # 混ぜる: 資産ごとに 高さ → 一様の倍率・道の側の面の中央値を当たりの面へ。長さは順に詰め、区画に合うよう全部を同じ倍率で伸縮（幅 0.80〜1.25 の内だけ採る）
            hk = (int(round(abs(cx) * 10)) * 73856093 ^ int(round(abs(cy) * 10)) * 19349663) & 0x7FFFFFFF      # |x|・|y| = 鏡映の対は同じ並び
            seq, tot = [], 0.0
            while tot < L - 0.4:
                kq = mix[(hk + len(seq) * 5 + (hk >> (len(seq) % 13)) % 3) % len(mix)]
                if len(seq) >= 2 and seq[-1][0] == kq and seq[-2][0] == kq:      # 同じ資産を 3 個続けない
                    kq = [m_ for m_ in mix if m_ != kq][0]
                fq, eq = _fit(kq, ("腰壁", 0.0, T, H, 1))
                uq = H / eq[2]
                seq.append((kq, fq, eq, uq, eq[0] * uq))
                tot += eq[0] * uq
            ks = L / tot
            if FF.KL_LO <= ks * (1.0 + 2.0 * OVERLAP_M / (L / len(seq))) <= FF.KL_HI and FF.KL_LO <= ks:
                pos = -L / 2.0
                i0 = len(inst)
                for j, (kq, fq, eq, uq, Lq) in enumerate(seq):
                    Lp = Lq * ks
                    fc = "-T" if "-T" in fq["face"] else "+T"
                    mq = face_meds(kq, H, Lp + 2.0 * OVERLAP_M)[fc]
                    dq = T / 2.0 - eq[1] * uq * (0.5 - mq)
                    yq = yaw if ((fc == "-T") == (sg > 0)) else yaw + 180.0
                    t = pos + Lp / 2.0
                    pos += Lp
                    inst.append(_inst(kind, kq, "%s_%d" % (name, j), cx + t * c - sg * dq * s, cy + t * s + sg * dq * c, z0, yq, (Lp + 2.0 * OVERLAP_M) / eq[0], uq, uq))
                rep["slots"].append({"kind": kind, "key": "mix", "name": name, "cx": cx, "cy": cy, "L": L, "T": T, "H": H, "yaw": yaw, "z0": z0, "sides": [sg],
                                     "n": len(seq), "kL": ks, "kT": 1.0, "i0": i0, "walk": [hp, hm]})
                return len(seq), ks * (1.0 + 2.0 * OVERLAP_M / (L / len(seq))), f
        for j in range(n):
            t = ((j + 0.5) / n - 0.5) * L
            inst.append(_inst(kind, key, "%s_%d" % (name, j), cx + t * c - sg * d * s, cy + t * s + sg * d * c, z0, yaw_i, kL * u, u, u))
        rep["slots"].append({"kind": kind, "key": key, "name": name, "cx": cx, "cy": cy, "L": L, "T": T, "H": H, "yaw": yaw, "z0": z0, "sides": [sg],
                             "n": n, "kL": kL, "kT": 1.0, "i0": len(inst) - n, "walk": [hp, hm]})
        return n, kL, f

    def place_double(kind, key, name, cx, cy, L, T, H, yaw, z0):
        """両面 + 端が触れる部品（遮蔽）"""
        f, ext = _fit(key, ("遮蔽", L, T, H, 2))
        u = H / ext[2]
        n, kL, kT = int(f["n"]), float(f["kL"]), float(f["kT"])
        Lp = ext[0] * u * kL
        med = face_meds(key, H, Lp)
        T_vis = ext[1] * u * kT
        c, s = math.cos(math.radians(yaw)), math.sin(math.radians(yaw))
        o_n = T / 2.0 - T_vis / 2.0 + med["-T"] * T_vis        # +法線へ（−v の面の中央値を当たりの +法線の面へ）
        o_t = 0.5 * (med["+L"] - med["-L"]) * Lp               # 端の面の中央値を当たりの端へ
        for j in range(n):
            t = ((j + 0.5) / n - 0.5) * (n * Lp) + o_t
            inst.append(_inst(kind, key, "%s_%d" % (name, j), cx + t * c - o_n * s, cy + t * s + o_n * c, z0, yaw, kL * u, kT * u, u))
        rep["slots"].append({"kind": kind, "key": key, "name": name, "cx": cx, "cy": cy, "L": L, "T": T, "H": H, "yaw": yaw, "z0": z0, "sides": [1.0, -1.0],
                             "n": n, "kL": kL, "kT": kT, "i0": len(inst) - n})
        return n, kL, kT, f

    # ---- 遮蔽 18・胸壁 24（設計の当たりの箱）
    n_cov = n_par = 0
    kcov, kpar, kcov3 = [], [], []
    for s_ in B.solids:
        if len(s_.get("pts", ())) != 4 or not (s_["name"].startswith("parapet") or "cov" in s_["name"]):
            continue
        p = s_["pts"]
        ex, ey = (p[1][0] - p[0][0], p[1][1] - p[0][1]), (p[3][0] - p[0][0], p[3][1] - p[0][1])
        L, T = math.hypot(*ex), math.hypot(*ey)
        yaw = math.degrees(math.atan2(ex[1], ex[0]))
        if T > L:
            L, T, yaw = T, L, yaw + 90.0
        cx, cy = sum(q[0] for q in p) / 4.0, sum(q[1] for q in p) / 4.0
        H = s_["z1"] - s_["z0"]
        if s_["name"].startswith("parapet"):
            n, kL, _f = place_single("s2_parapet", KEY_PARAPET, s_["name"], cx, cy, L, T, H, yaw, s_["z0"])
            n_par += 1
            kpar.append(kL)
        else:
            n, kL, kT, _f = place_double("s2_cover", KEY_COVER, s_["name"], cx, cy, L, T, H, yaw, s_["z0"])
            n_cov += 1
            kcov.append((kL, kT))
            # 🔴 L-C 段 C: 同じ箱へ、混ぜた資産の版（ビット 16384）。当たりの箱・射線は前のまま（見えだけ）
            mk = cover_mix_key(cx, cy)
            assert mk is not None, "🔴 遮蔽の混ぜの表に無い置き場 (%.1f, %.1f)（%s）" % (cx, cy, s_["name"])
            n3, kL3, kT3, _f3 = place_double("s3_cover", COVER_MIX[mk], s_["name"], cx, cy, L, T, H, yaw, s_["z0"])
            kcov3.append((COVER_MIX[mk], n3, kL3, kT3))
    # ---- 腰壁 172 区画（外環の柵の腰壁の箱 = 床 −0.3〜+1.2m）
    kw = []
    for k, f_ in enumerate(getattr(B, "fence_waist", []) or []):
        floor = float(f_["z1"]) - CP.FENCE_H
        n, kL, _f = place_single("s2_waist", KEY_WAIST, "waist_%03d" % k, f_["cx"], f_["cy"], f_["len"], f_["thick"], CP.FENCE_H, f_["yaw"], floor, key_short=KEY_WAIST_SHORT, mix=KEYS_WAIST_MIX)
        kw.append(kL)
    by = {}
    for i in inst:
        by[i["kind"]] = by.get(i["kind"], 0) + 1
    if kw:
        n_short = sum(1 for q in rep["slots"] if q["key"] == KEY_WAIST_SHORT)
        lines.append(("[S2-TOUCH] 触れる部品（ビット %d）: 腰壁 %d 区画 → %s + 短い区画 " + KEY_WAIST_SHORT + " " + str(n_short) + " 個・計 %d 個（長さの倍率 %.2f〜%.2f）｜ 胸壁 %d 区画 → %s %d 個（%.2f〜%.2f）｜ 遮蔽 %d 基 → %s %d 個（長さ %.2f〜%.2f・厚み %.2f〜%.2f）") % (
            LB_TOUCH, len(kw), KEY_WAIST, by.get("s2_waist", 0), min(kw), max(kw), n_par, KEY_PARAPET, by.get("s2_parapet", 0), min(kpar), max(kpar),
            n_cov, KEY_COVER, by.get("s2_cover", 0), min(k[0] for k in kcov), max(k[0] for k in kcov), min(k[1] for k in kcov), max(k[1] for k in kcov)))
        bad = [v for v in kw + kpar + [k[0] for k in kcov] if not (FF.KL_LO <= v <= FF.KL_HI)] + [k[1] for k in kcov if not (1.0 / FF.KT_MAX <= k[1] <= FF.KT_MAX)]
        if bad:
            lines.append("[S2-TOUCH] 🔴 引き伸ばしの幅の外（長さ %.2f〜%.2f・厚み ÷%.2f〜×%.2f）: %d 件（%s）" % (FF.KL_LO, FF.KL_HI, FF.KT_MAX, FF.KT_MAX, len(bad),
                                                                                         " ".join("%.2f" % v for v in sorted(bad)[:12])))
        rep["stretch_bad"] = len(bad)
    if kcov3:
        by3 = {}
        for k_, n_, kl_, kt_ in kcov3:
            by3.setdefault(k_, []).append((n_, kl_, kt_))
        bad3 = [v for v in kcov3 if not (FF.KL_LO <= v[2] <= FF.KL_HI) or not (1.0 / FF.KT_MAX <= v[3] <= FF.KT_MAX)]
        lines.append("[S3-COVER] 遮蔽の混ぜ（ビット %d）: %d 基 = %s%s" % (LB_COVERMIX, len(kcov3), "・".join(
            "%s %d 基 %d 個（長さ %.2f〜%.2f・厚み %.2f）" % (k_, len(v_), sum(q[0] for q in v_), min(q[1] for q in v_), max(q[1] for q in v_), v_[0][2]) for k_, v_ in sorted(by3.items())),
            (" ｜ 🔴 引き伸ばしの幅の外 %d 基" % len(bad3)) if bad3 else " ｜ 引き伸ばしは幅の内"))
        rep["stretch_bad"] = int(rep.get("stretch_bad") or 0) + len(bad3)
    # ---- ハローの橋脚 16 = 基部（02）+ 軸（03）の 2 段（当たり無し・空洞の中）
    n_h = 0
    for s_ in getattr(B, "slots", []) or []:
        if s_.get("kind") != "halo_pier" or not s_.get("key"):
            continue
        x, y, z0, H = float(s_["x"]), float(s_["y"]), float(s_["z"]), float(s_["H"])
        yaw = float(s_.get("yaw", 0.0))
        _t, e2, _c = local(KEY_HALO_BASE)
        _t, e3, _c = local(KEY_HALO_SHAFT)
        u2 = HALO_BASE_H / e2[2]
        u3 = (H - HALO_BASE_H) / e3[2]
        inst.append(_inst("s2_halo", KEY_HALO_BASE, "halo_base_%d" % n_h, x, y, z0, yaw, u2, u2, u2))
        inst.append(_inst("s2_halo", KEY_HALO_SHAFT, "halo_shaft_%d" % n_h, x, y, z0 + HALO_BASE_H, yaw, u3, u3, u3))
        n_h += 1
    if n_h:
        _t, e2, _c = local(KEY_HALO_BASE)
        _t, e3, _c = local(KEY_HALO_SHAFT)
        lines.append("[S2-STRUCT] 触れない構造（ビット %d）: ハローの橋脚 %d 本 = 基部 %s（%.1f × %.1f × %.1fm）+ 軸 %s（%.1f × %.1f × %.1fm）= 一様の倍率（引き伸ばし 1.00）" % (
            LB_STRUCT, n_h, KEY_HALO_BASE, e2[0] * HALO_BASE_H / e2[2], e2[1] * HALO_BASE_H / e2[2], HALO_BASE_H,
            KEY_HALO_SHAFT, e3[0] * u3, e3[1] * u3, e3[2] * u3))
    # ---- 結晶の母岩（当たり無し = 走れる面から 2m 以上離れた群れだけ）
    n_r = n_skip_walk = n_skip_kind = 0
    for ci, rc in enumerate(recc or []):
        # p249: rim clusters are lowered by the design's rim_drop together with their cliffs -> judge them at their original height (keep the rocks around their roots)
        z_judge = float(rc["z"]) + (float((getattr(B, "rim_meta", None) or {}).get("rim_drop", 0.0)) if rc.get("kind") == "rim" else 0.0)
        if rc.get("kind") not in ROCK_KINDS or z_judge < ROCK_MIN_Z:
            n_skip_kind += 1
            continue
        size = float(rc["size"])
        sd = int(rc["seed"])
        sx_, sy_ = float(rc.get("sx", 1.0)), float(rc.get("sy", 1.0))
        rad = 0.30 * size
        if any(walk(rc["x"] + (rad + 2.0) * math.cos(a), rc["y"] + (rad + 2.0) * math.sin(a)) for a in np.linspace(0, 2 * math.pi, 16, endpoint=False)) or walk(rc["x"], rc["y"]):
            n_skip_walk += 1
            continue
        nrk = 2 + (sd % 2)
        for j in range(nrk):
            h = (sd * 2654435761 + j * 40503) & 0xFFFFFFFF
            key = ROCK_KEYS[(h >> 3) % len(ROCK_KEYS)]
            a = 2.0 * math.pi * (j + ((h >> 8) % 100) / 100.0) / nrk
            d = rad * (0.35 + 0.5 * ((h >> 16) % 100) / 100.0)
            _t, e, _c = local(key)
            w = size * (0.42 + 0.20 * ((h >> 24) % 100) / 100.0)          # 岩の差し渡し
            u = w / e[0]
            yaw = float((h >> 5) % 360)
            # 鏡映の対（青と赤）= 置き場と向きを写す（y → −y: 角 → −角）
            px, py = rc["x"] + sx_ * d * math.cos(a), rc["y"] + sy_ * d * math.sin(a)
            yw = yaw if sx_ * sy_ > 0 else -yaw
            inst.append(_inst("s2_rock", key, "crock_%d_%d" % (ci, j), px, py, float(rc["z"]) - 0.40 * e[2] * u, yw, u, u, u))
            n_r += 1
    # ---- 🔴 β（docs/80 13.20 ③）: 結晶の台の荒い岩（四角い台の箱の代わり）/ 雲の中から生える群れの根元の荒い岩
    place_ped(B, recc, inst, lines, rep, R)
    # ---- 沈んだ広場の円筒（CLIFF・半径 = B.plaza の r）の裾の岩: 霧の上面の下から立ち、広場の縁の下 1m で止まる
    pl = getattr(B, "plaza", None)
    n_d = n_d_skip = 0
    if pl:
        px0, py0, pr0 = float(pl[0]), float(pl[1]), float(pl[2])
        for j in range(DRUM_N):
            h = (j * 2654435761 + 97) & 0xFFFFFFFF
            a = 2.0 * math.pi * (j + 0.5) / DRUM_N + 0.10 * (((h >> 4) % 100) / 100.0 - 0.5)
            key = DRUM_KEYS[(h >> 9) % len(DRUM_KEYS)]
            _t, e, _c = local(key)
            hgt = 5.4 + 1.4 * ((h >> 14) % 100) / 100.0                    # 岩の高さ m（頭 = −7.6〜−6.2m = 闘技場の床 −5.9m より下 = 走れる面の脇に「当たらない見え」を出さない）
            u = hgt / e[2]
            rr = pr0 + 0.35 * e[1] * u + 0.4
            x, y = px0 + rr * math.cos(a), py0 + rr * math.sin(a)
            half = 0.5 * max(e[0], e[1]) * u
            # 岩は床より下 = 足跡が走れる面（広場へ下りる坂・道）に掛からなければよい（円筒の壁の外）
            if any(walk(x + q * half * math.cos(b), y + q * half * math.sin(b)) for b in np.linspace(0, 2 * math.pi, 12, endpoint=False) for q in (0.5, 1.0)
                   if math.hypot(x + q * half * math.cos(b) - px0, y + q * half * math.sin(b) - py0) > pr0 + 0.2) or (walk(x, y) and math.hypot(x - px0, y - py0) > pr0 + 0.2):
                n_d_skip += 1
                continue
            inst.append(_inst("s2_drum", key, "drum_%d" % j, x, y, -13.0, math.degrees(a) + 90.0 + float((h >> 20) % 40) - 20.0, u, u, u))
            n_d += 1
        lines.append("[S2-DRUM] 沈んだ広場の円筒の裾の岩（ビット %d・当たり無し）: %d 個（道・坂に掛かる %d は置かない）・底 −13m・高さ 5.4〜6.8m（頭は闘技場の床より下）" % (LB_HALO, n_d, n_d_skip))
    # ---- 🔴 L-C 段 C: 近い台地 20 か所（当たり無し・影を落とさない）= docs/81 §4b の回し方
    import design_default as _DD
    mesas = []
    for mi, (az, dist, ztop, rad, _ns, _nf) in enumerate(_DD.MESAS):
        x0, y0 = _DD.th(dist, az)
        for qi, (sx_, sy_) in enumerate(((1, 1), (-1, 1), (-1, -1), (1, -1))):
            mesas.append({"mi": mi, "qi": qi, "x": sx_ * x0, "y": sy_ * y0, "ztop": ztop, "rad": rad, "ang": math.degrees(math.atan2(sy_ * y0, sx_ * x0)) % 360.0})
    mesas.sort(key=lambda m_: m_["ang"])          # 方位の順（隣どうし = この並びの前後）
    ratio = {}
    for k_ in MESA_KEYS:
        _t, e_, _c = local(k_)
        ratio[k_] = (0.5 * (e_[0] + e_[1]) / e_[2], e_)
    # 🔴 1 回目（比の近い 2 つから選ぶだけ）は、背の低い資産（MESA_03・04 = 高さ ÷ 幅 0.54〜0.57）を背の高い台地（M0・M2・M4 = 0.65〜0.71）へ当て、
    #    頂が設計より 15〜18m 低い台地が 7 か所出た（框 xrc = いちばん近い台地が霧に沈んだ）。直し = 設計の頂を先に守る:
    #    ① 資産ごとに「幅で決めた倍率 × 1.12 まで広げても頂に届かない量」を出し、3m 以内の資産だけを候補にする（無ければ届かない量の最小）
    #    ② 候補の中で比の近い順・隣（方位の順）と違う資産を選ぶ。候補が隣と同じ 1 つしか無いときは同じ資産を許し、向きを変える（§4b の 2 = 向きで別の岩に見せる）
    #    ③ 倍率 = 幅で決めた値（±8%）。頂に届かなければ届くまで（上限 = 幅で決めた値 × 1.12）= 一様の倍率のまま
    MESA_UP = 1.12
    n_m, m_rows = 0, []

    def need_h(m_):
        return m_["ztop"] - (MESA_Z_CLOUD - MESA_BURY)

    def short(m_, k_):
        e_ = ratio[k_][1]
        return max(0.0, need_h(m_) - e_[2] * (2.0 * m_["rad"] * MESA_UP / (0.5 * (e_[0] + e_[1]))))

    # 環（方位の順の 20 か所）の全体で費用を最小にする: 点の費用 = 頂に届かない量（3m を越えたら 1m あたり 50）+ 比の差 / 辺の費用 = 隣が同じ資産 10
    def node_cost(m_, k_):
        want = 2.0 * m_["rad"] / (m_["ztop"] - MESA_Z_CLOUD)          # 設計の台地の 幅 ÷ 雲海の上の高さ
        sh = short(m_, k_)
        return (50.0 * sh if sh > 3.0 else sh) + abs(ratio[k_][0] - want)

    nk, nm_ = len(MESA_KEYS), len(mesas)
    best = None
    for k0 in range(nk):                                             # 最初の台地の資産を決め打ちして鎖にする
        cost = [[1e18] * nk for _ in range(nm_)]
        back = [[0] * nk for _ in range(nm_)]
        cost[0][k0] = node_cost(mesas[0], MESA_KEYS[k0])
        for j in range(1, nm_):
            for k in range(nk):
                c_n = node_cost(mesas[j], MESA_KEYS[k])
                for kp in range(nk):
                    c = cost[j - 1][kp] + c_n + (10.0 if kp == k else 0.0)
                    if c < cost[j][k]:
                        cost[j][k], back[j][k] = c, kp
        for k in range(nk):
            c = cost[nm_ - 1][k] + (10.0 if k == k0 else 0.0)          # 環の継ぎ目
            if best is None or c < best[0] - 1e-9:
                seq = [k]
                for j in range(nm_ - 1, 0, -1):
                    seq.append(back[j][seq[-1]])
                best = (c, seq[::-1])
    for j, m_ in enumerate(mesas):
        m_["key"] = MESA_KEYS[best[1][j]]
        m_["yaw"] = MESA_YAWS[(m_["mi"] * 2 + m_["qi"] * 3) % len(MESA_YAWS)]      # §4b の 2
    # 向き: 隣が同じ資産なら 2 段（146〜151°）ずらす / 鏡映の対（y → −y）で同じ資産 + 同じ向きも同じ
    for j, m_ in enumerate(mesas):
        pv = mesas[j - 1]
        if pv["key"] == m_["key"] and pv["yaw"] == m_["yaw"]:
            m_["yaw"] = MESA_YAWS[(MESA_YAWS.index(m_["yaw"]) + 2) % len(MESA_YAWS)]
    for m_ in mesas:
        tw = next(q for q in mesas if q["mi"] == m_["mi"] and abs(q["x"] - m_["x"]) < 1e-6 and abs(q["y"] + m_["y"]) < 1e-6)
        if m_["y"] > 0 and tw["key"] == m_["key"] and tw["yaw"] == m_["yaw"]:
            m_["yaw"] = MESA_YAWS[(MESA_YAWS.index(m_["yaw"]) + 3) % len(MESA_YAWS)]
    for j, m_ in enumerate(mesas):
        key, e_ = m_["key"], ratio[m_["key"]][1]
        hsh = (m_["mi"] * 2654435761 + m_["qi"] * 40503 + 17) & 0xFFFFFFFF
        k_r = 0.92 + 0.16 * ((hsh >> 8) % 100) / 100.0                  # §4b の 3: 設計の半径に合わせ ±8%（一様の倍率だけ）
        u0 = 2.0 * m_["rad"] / (0.5 * (e_[0] + e_[1]))
        u = max(u0 * k_r, min(need_h(m_) / e_[2], u0 * MESA_UP))         # 頂に届くまで（上限 × 1.12）
        H_a = e_[2] * u
        z_bot = min(m_["ztop"] - H_a, MESA_Z_CLOUD - MESA_BURY)          # 頂 = 設計の頂。それでも届かないときは底を雲海の下へ = 頂が下がる
        inst.append(_inst("s3_mesa", key, "mesa_%d_%d" % (m_["mi"], m_["qi"]), m_["x"], m_["y"], z_bot, m_["yaw"], u, u, u))
        m_rows.append((m_["mi"], m_["qi"], key, m_["yaw"], u, z_bot + H_a, m_["ztop"], u / u0))
        n_m += 1
    same_adj = sum(1 for j in range(len(mesas)) if mesas[j]["key"] == mesas[j - 1]["key"])
    same_mir = sum(1 for m_ in mesas if m_["y"] > 0 and any(q["mi"] == m_["mi"] and abs(q["x"] - m_["x"]) < 1e-6 and abs(q["y"] + m_["y"]) < 1e-6 and q["key"] == m_["key"] and q["yaw"] == m_["yaw"] for q in mesas))
    by_k = {}
    for r_ in m_rows:
        by_k[r_[2]] = by_k.get(r_[2], 0) + 1
    same_adj_yaw = sum(1 for j in range(len(mesas)) if mesas[j]["key"] == mesas[j - 1]["key"] and mesas[j]["yaw"] == mesas[j - 1]["yaw"])
    lines.append("[S3-MESA] 近い台地（ビット %d・当たり無し・影なし）: %d か所 = %s ｜ 一様の倍率 %.0f〜%.0f（設計の半径に対して × %.2f〜%.2f）｜ 頂 = 設計の頂との差 %+.1f〜%+.1fm ｜ 隣（方位の順）で同じ資産 %d（うち向きも同じ %d）・鏡映の対で同じ資産と向き %d ｜ 岩塔・尖岩（MESA_02・SPIRE_ROCK）は棚に無い = 添えていない" % (
        LB_MESA, n_m, "・".join("%s %d" % kv for kv in sorted(by_k.items())), min(r_[4] for r_ in m_rows), max(r_[4] for r_ in m_rows),
        min(r_[7] for r_ in m_rows), max(r_[7] for r_ in m_rows),
        min(r_[5] - r_[6] for r_ in m_rows), max(r_[5] - r_[6] for r_ in m_rows), same_adj, same_adj_yaw, same_mir))
    rep["mesa"] = [{"mi": r_[0], "qi": r_[1], "key": r_[2], "yaw": r_[3], "u": round(r_[4], 2), "top": round(r_[5], 1), "design_top": r_[6]} for r_ in m_rows]
    # ---- 🔴 C-4H: 近い台地の新しい割り当て（種類 s4_mesa）。前の割り当て（s3_mesa = 上の列）は 1 つも変えない
    a3 = mesa_assign(mesas, MESA_KEYS)
    for j, r_ in enumerate(m_rows):
        if a3[j]["key"] != r_[2] or a3[j]["yaw"] != r_[3] or abs(a3[j]["u"] - r_[4]) > 1e-9 or abs(a3[j]["top"] - r_[5]) > 1e-9:
            raise SystemExit("🔴 C-4H: mesa_assign（写し）が s3_mesa の節と違う結果（台地 M%d 象限 %d）= 写しが前の式とずれた → 建てない" % (r_[0], r_[1]))
    if MESA4_MODE == "pairs":
        seq4 = [a_["key"] for a_ in a3]
        for j in range(len(mesas)):
            if a3[j]["key"] == a3[j - 1]["key"]:
                seq4[j if mesas[j]["qi"] % 2 == 0 else j - 1] = "CC_MESA_02"
        a4 = mesa_assign(mesas, MESA_KEYS4, seq=seq4)
    else:
        a4 = mesa_assign(mesas, MESA_KEYS4)
    for j in range(len(mesas)):
        if a4[j]["key"] == a3[j]["key"]:
            a4[j]["yaw"] = a3[j]["yaw"]                    # 資産が替わらない台地 = 向きも前のまま（倍率と高さは資産と台地だけで決まる = 同じ）
    for j, m_ in enumerate(mesas):
        inst.append(_inst("s4_mesa", a4[j]["key"], "mesa4_%d_%d" % (m_["mi"], m_["qi"]), m_["x"], m_["y"], a4[j]["z_bot"], a4[j]["yaw"], a4[j]["u"], a4[j]["u"], a4[j]["u"]))
    chg = [j for j in range(len(mesas)) if a4[j]["key"] != a3[j]["key"]]
    adj4 = sum(1 for j in range(len(mesas)) if a4[j]["key"] == a4[j - 1]["key"])
    adj4y = sum(1 for j in range(len(mesas)) if a4[j]["key"] == a4[j - 1]["key"] and a4[j]["yaw"] == a4[j - 1]["yaw"])
    mir4 = sum(1 for j, m_ in enumerate(mesas) if m_["y"] > 0 and any(q["mi"] == m_["mi"] and abs(q["x"] - m_["x"]) < 1e-6 and abs(q["y"] + m_["y"]) < 1e-6
                                                                    and a4[jq]["key"] == a4[j]["key"] and a4[jq]["yaw"] == a4[j]["yaw"] for jq, q in enumerate(mesas)))
    by4 = {}
    for a_ in a4:
        by4[a_["key"]] = by4.get(a_["key"], 0) + 1
    v02 = [a_["vis"] for a_ in a4 if a_["key"] == "CC_MESA_02"]
    lines.append("[S4-MESA] 近い台地の新しい割り当て（" + MESA4_MODE + "・xgear.CCKitAsset のビット %d・xgear.LB のビット %d・当たり無し・影なし）: %d か所 = %s ｜ 前の割り当て（s3_mesa）から替わった台地 %d（%s）｜ 一様の倍率 %.0f〜%.0f（設計の半径に対して × %.2f〜%.2f）｜ 頂 = 設計の頂との差 %+.1f〜%+.1fm ｜ 隣（方位の順）で同じ資産 %d（うち向きも同じ %d）・鏡映の対で同じ資産と向き %d ｜ 雲海の上に出る高さ ÷ 資産の高さ %.0f〜%.0f%%%s" % (
        KINDS["s4_mesa"][0], LB_MESA, len(a4), "・".join("%s %d" % kv for kv in sorted(by4.items())), len(chg),
        "・".join("M%d 象限 %d" % (mesas[j]["mi"], mesas[j]["qi"]) for j in chg) or "なし", min(a_["u"] for a_ in a4), max(a_["u"] for a_ in a4),
        min(a_["k"] for a_ in a4), max(a_["k"] for a_ in a4), min(a_["top"] - m_["ztop"] for a_, m_ in zip(a4, mesas)), max(a_["top"] - m_["ztop"] for a_, m_ in zip(a4, mesas)),
        adj4, adj4y, mir4, 100.0 * min(a_["vis"] for a_ in a4), 100.0 * max(a_["vis"] for a_ in a4),
        ("（うち CC_MESA_02 = %.0f〜%.0f%% = 残りは雲海の下）" % (100.0 * min(v02), 100.0 * max(v02))) if v02 else ""))
    rep["mesa4"] = [{"mi": m_["mi"], "qi": m_["qi"], "key": a_["key"], "yaw": a_["yaw"], "u": round(a_["u"], 2), "top": round(a_["top"], 1), "design_top": m_["ztop"],
                     "vis": round(a_["vis"], 3), "prev_key": p_["key"], "prev_yaw": p_["yaw"]} for m_, a_, p_ in zip(mesas, a4, a3)]
    # ---- 🔴 C-4H: 道の橋脚（類 PIER の箱 → 資産）
    place_causeway(B, inst, lines, rep, walk)
    if recc:
        lines.append("[S2-ROCK] 結晶の母岩（ビット %d・当たり無し）: %d 個（群れ %d のうち 地面の無い種類・霧の中 %d・走れる面の 2m 以内 %d は置かない）" % (
            LB_DENS, n_r, len(recc), n_skip_kind, n_skip_walk))
    return {"instances": inst, "lines": lines, "report": rep,
            "lb2": {"kinds": {k: v[3] for k, v in KINDS.items() if v[3]}, "x_classes": dict(X_CLASSES), "x_kinds": dict(X_KINDS), "on_classes": dict(ON_CLASSES)}}


# ---------------------------------------------------------------- 🔴 β 盤面の改良（Ric 2026-11-25・docs/80 13.20 ③）
_TOPH = {}


def top_half(key, f=0.9):
    """資産の高さ f の帯（± 4%）の断面の「最も狭い向きの半幅」（箱の中心から・倍率 1 の m）= 岩の頂で覆える半径の単位"""
    k_ = (key, round(f, 3))
    if k_ not in _TOPH:
        tris, e, _c = local(key)
        P = np.array([p for t in tris for p in t], np.float64)
        band = P[np.abs(P[:, 2] - f * e[2]) < 0.04 * e[2]]
        best = 0.0
        if len(band) >= 8:
            best = 1e9
            for a in np.linspace(0.0, math.pi, 36, endpoint=False):
                pr = band[:, :2] @ np.array([math.cos(a), math.sin(a)])
                best = min(best, float(pr.max()), float(-pr.min()))
        _TOPH[k_] = max(0.0, best)
    return _TOPH[k_]


def _stems(rc, zw):
    """群れの結晶（crystal_gen2.cluster2 = 描く形と同じ式・盤面の座標）が高さ zw を通る所の、群れの中心からの距離 + 太さの半分 m の一覧と、結晶の頂の最大 z"""
    import crystal_gen2 as C2
    cs, _st = C2.cluster2(rc)
    cx, cy = float(rc["x"]), float(rc["y"])
    rs, ztop = [], -1e9
    for c in cs:
        O, ax, L, s = np.asarray(c["O"], np.float64), np.asarray(c["ax"], np.float64), float(c["L"]), float(c["s"])
        ztop = max(ztop, float(O[2] + ax[2] * L))
        if ax[2] < 1e-3:
            continue
        t = (zw - O[2]) / ax[2]
        if 0.0 <= t <= L:
            p = O[:2] + ax[:2] * t
            rs.append(math.hypot(p[0] - cx, p[1] - cy) + 0.5 * s)
    return rs, ztop


def place_ped(B, recc, inst, lines, rep, R):
    """🔴 β（docs/80 13.20 ③）: ① 結晶の台の箱（類 CRYS_PED）→ 荒い岩の柱（s8_ped）② 雲の中から生える群れ → 根元に雲から少し出る荒い岩（s8_reef）。
       当たり無し・走れる面と検査（B.solids）は変えない。決まり: 岩の底 ≤ PED_HIDE_Z（浮かない）/ 岩の頂 < 重なる走れる面の高さ（走れる面の上へ出ない = 触れない見えを作らない）"""
    if not recc:
        return
    boxes = [b_ for b_ in (getattr(B, "boxes", None) or []) if b_.get("base") in PED_BOX_BASES]
    rows, bad = [], []

    def deck_top(px, py):
        i, j = int((px - R["x0"]) / R["res"]), int((py - R["y0"]) / R["res"])
        if 0 <= i < R["nx"] and 0 <= j < R["ny"] and R["cnt"][j, i] > 0:
            return float(R["bot"][j, i])      # 重なる走れる面のいちばん低い面（橋の下の道も数える）
        return None

    for ci, rc in enumerate(recc):
        kind = rc.get("kind")
        x, y, z = float(rc["x"]), float(rc["y"]), float(rc["z"])
        bx = next((b_ for b_ in boxes if abs(b_["x"] - x) < 0.6 and abs(b_["y"] - y) < 0.6), None)
        if bx is None and not (kind in PED_REEF_KINDS and z < ROCK_MIN_Z):
            continue
        # 青と赤（y の写し）= 同じ資産・向きは写す / 東と西 = 別の引き（設計の群れの決まりと同じ向きの写し方）
        h = ((int(round(abs(x) * 10)) * 73856093) ^ (int(round(abs(y) * 10)) * 19349663) ^ ((1 if x < 0 else 2) * 83492791)) & 0xFFFFFFFF
        key = PED_KEYS[(h >> 4) % len(PED_KEYS)]
        _t, e, _c = local(key)
        th = top_half(key, 0.9) or 0.25
        if bx is not None:
            top = z + PED_TOP_EMBED
            need = top - PED_HIDE_Z
            u = max(bx["L"] / e[0], bx["T"] / e[1])
            if e[2] * u * PED_STRETCH_MAX < need:
                u = need / (e[2] * PED_STRETCH_MAX)
            sz = max(u, need / e[2])
            yaw = (bx["yaw"] + (180.0 if (h >> 9) & 1 else 0.0)) % 360.0
            rs, _zt = _stems(rc, z + 0.15)      # 根元のすぐ上（結晶の軸の起点 = 群れの根元の面 z）
            kind_i, what = "s8_ped", ("陰の結晶列" if bx["base"] == "shade_rock" else "衛星") + "の台"
        else:
            rs0, ztop_c = _stems(rc, PED_REEF_TOP - 0.4)
            top = PED_REEF_TOP if ztop_c >= PED_REEF_TOP + 3.0 else min(max(ztop_c - 0.6, PED_REEF_TOP_LOW[0]), PED_REEF_TOP_LOW[1])
            rs, _zt = _stems(rc, top - 0.4)
            need_r = (float(np.percentile(rs, PED_REEF_P)) if rs else 0.6) + PED_MARGIN
            need = top - PED_HIDE_Z
            u = min(PED_U[1], max(PED_U[0], need_r / th))
            sz = max(u, need / e[2])
            if sz > u * PED_STRETCH_MAX:
                u = min(PED_U[1], sz / PED_STRETCH_MAX)
                sz = max(u, need / e[2])
            yaw0 = float((h >> 5) % 360)
            yaw = yaw0 if y >= 0 else (-yaw0) % 360.0
            kind_i, what = "s8_reef", {"satellite": "衛星", "outer_cavity": "外の空洞", "cavity_low": "空洞の低い群れ"}.get(kind, kind) + "の根元"
        zb = top - e[2] * sz
        cover = (sum(1 for r_ in rs if r_ <= th * u) / len(rs)) if rs else 1.0
        # 走れる面の上へ出ないか（足跡の 2 つの円 × 16 向き + 中心）
        foot = 0.5 * max(e[0], e[1]) * u
        over = 0
        for q in (0.0, 0.5, 1.0):
            for a in (np.linspace(0, 2 * math.pi, 16, endpoint=False) if q > 0 else [0.0]):
                dt = deck_top(x + q * foot * math.cos(a), y + q * foot * math.sin(a))
                if dt is not None and top > dt - 0.3:
                    over += 1
        if zb > PED_HIDE_Z + 1e-6 or over:
            bad.append("%s (%.1f, %.1f) 底 %.2f・走れる面の上へ出る標本 %d" % (what, x, y, zb, over))
        inst.append(_inst(kind_i, key, "%s_%d" % (kind_i, ci), x, y, zb, yaw, u, u, sz))
        rows.append({"kind": kind_i, "what": what, "key": key, "x": round(x, 2), "y": round(y, 2), "u": round(u, 2), "sz": round(sz, 2), "top": round(top, 2), "bot": round(zb, 2),
                     "len_m": round(e[0] * u, 1), "cover": round(cover, 3), "stems": len(rs), "yaw": round(yaw, 1)})
    rep["ped"] = rows
    rep["ped_bad"] = bad
    for k_ in ("s8_ped", "s8_reef"):
        rr = [r_ for r_ in rows if r_["kind"] == k_]
        if not rr:
            continue
        by = {}
        for r_ in rr:
            by[r_["what"]] = by.get(r_["what"], 0) + 1
        lines.append("[S8-PED] %s（xgear.LB のビット %d・当たり無し）: %d 個 = %s ｜ 資産 %s ｜ 長さ %.1f〜%.1f m（一様の倍率 %.1f〜%.1f・高さの倍率 %.1f〜%.1f）｜ 頂 z %.2f〜%.2f・底 z %.1f〜%.1f（決まり ≤ %.1f）｜ 頂の 0.4m 下で岩が覆う結晶の軸 %.0f〜%.0f%%（%d〜%d 本）" % (
            "結晶の台の荒い岩（四角い台の箱の代わり）" if k_ == "s8_ped" else "雲の中から生える群れの根元の荒い岩",
            LB_PED, len(rr), "・".join("%s %d" % kv for kv in sorted(by.items())), "・".join("%s %d" % (kk, sum(1 for r_ in rr if r_["key"] == kk)) for kk in PED_KEYS),
            min(r_["len_m"] for r_ in rr), max(r_["len_m"] for r_ in rr), min(r_["u"] for r_ in rr), max(r_["u"] for r_ in rr), min(r_["sz"] for r_ in rr), max(r_["sz"] for r_ in rr),
            min(r_["top"] for r_ in rr), max(r_["top"] for r_ in rr), min(r_["bot"] for r_ in rr), max(r_["bot"] for r_ in rr), PED_HIDE_Z,
            100.0 * min(r_["cover"] for r_ in rr), 100.0 * max(r_["cover"] for r_ in rr), min(r_["stems"] for r_ in rr), max(r_["stems"] for r_ in rr)))
        for r_ in rr:
            lines.append("    [S8-PED-ROW] %s %s (%.1f, %.1f) %s 長さ %.1f m・倍率 %.1f / 高さ %.1f・頂 %.2f・底 %.1f・向き %.0f°・覆う %.0f%%（%d 本）" % (
                k_, r_["what"], r_["x"], r_["y"], r_["key"], r_["len_m"], r_["u"], r_["sz"], r_["top"], r_["bot"], r_["yaw"], 100.0 * r_["cover"], r_["stems"]))
    n_left = sum(1 for rc in recc if rc.get("kind") in PED_REEF_KINDS and float(rc["z"]) < ROCK_MIN_Z) - sum(1 for r_ in rows if r_["kind"] == "s8_reef")
    lines.append("[S8-PED] 雲から直に生える群れ（根元が雲の層の下・母岩も台も無い）の残り %d %s ｜ 決まりの外 %d%s" % (
        n_left, "✅" if n_left == 0 else "🔴", len(bad), ("（" + " / ".join(bad[:6]) + "）") if bad else " ✅"))
    if bad:
        raise SystemExit("🔴 β: 結晶の根元の荒い岩が決まりの外（底が雲の上に浮く・走れる面の上へ出る）= 建てない: " + " / ".join(bad[:6]))


# ---------------------------------------------------------------- 🔴 C-4H: 近い台地の割り当て（候補を引数にした写し）と、道の橋脚
def mesa_assign(mesas, keys, seq=None):
    """近い台地の割り当て（docs/81 §4b v4 の決まり = build の s3_mesa の節と同じ式。違いは資産の候補 keys だけ）。
       mesas = 方位の順の一覧（mi・qi・x・y・ztop・rad）。戻り = 台地ごとの {key, yaw, u, z_bot, top, k（u ÷ 幅で決めた倍率）, vis（雲海の上に出る高さ ÷ 資産の高さ）}。
       seq = 台地ごとの資産を決め打ちする列（環の全体の最小化を回さない）。向き・倍率・高さの式は同じ。
       🔴 build は keys = MESA_KEYS の結果が s3_mesa の列と一致する事を毎回確かめる（一致しなければ建てない）= この写しが前の式と同じである事の証人"""
    MESA_UP = 1.12
    ratio = {}
    for k_ in keys:
        _t, e_, _c = local(k_)
        ratio[k_] = (0.5 * (e_[0] + e_[1]) / e_[2], e_)

    def need_h(m_):
        return m_["ztop"] - (MESA_Z_CLOUD - MESA_BURY)

    def short(m_, k_):
        e_ = ratio[k_][1]
        return max(0.0, need_h(m_) - e_[2] * (2.0 * m_["rad"] * MESA_UP / (0.5 * (e_[0] + e_[1]))))

    def node_cost(m_, k_):
        want = 2.0 * m_["rad"] / (m_["ztop"] - MESA_Z_CLOUD)
        sh = short(m_, k_)
        return (50.0 * sh if sh > 3.0 else sh) + abs(ratio[k_][0] - want)

    nk, nm_ = len(keys), len(mesas)
    best = (0.0, [keys.index(k_) for k_ in seq]) if seq else None
    for k0 in (() if seq else range(nk)):
        cost = [[1e18] * nk for _ in range(nm_)]
        back = [[0] * nk for _ in range(nm_)]
        cost[0][k0] = node_cost(mesas[0], keys[k0])
        for j in range(1, nm_):
            for k in range(nk):
                c_n = node_cost(mesas[j], keys[k])
                for kp in range(nk):
                    c = cost[j - 1][kp] + c_n + (10.0 if kp == k else 0.0)
                    if c < cost[j][k]:
                        cost[j][k], back[j][k] = c, kp
        for k in range(nk):
            c = cost[nm_ - 1][k] + (10.0 if k == k0 else 0.0)
            if best is None or c < best[0] - 1e-9:
                seq = [k]
                for j in range(nm_ - 1, 0, -1):
                    seq.append(back[j][seq[-1]])
                best = (c, seq[::-1])
    out = [{"key": keys[best[1][j]], "yaw": MESA_YAWS[(m_["mi"] * 2 + m_["qi"] * 3) % len(MESA_YAWS)]} for j, m_ in enumerate(mesas)]
    for j in range(nm_):
        pv = out[j - 1]
        if pv["key"] == out[j]["key"] and pv["yaw"] == out[j]["yaw"]:
            out[j]["yaw"] = MESA_YAWS[(MESA_YAWS.index(out[j]["yaw"]) + 2) % len(MESA_YAWS)]
    for j, m_ in enumerate(mesas):
        jt = next(q for q in range(nm_) if mesas[q]["mi"] == m_["mi"] and abs(mesas[q]["x"] - m_["x"]) < 1e-6 and abs(mesas[q]["y"] + m_["y"]) < 1e-6)
        if m_["y"] > 0 and out[jt]["key"] == out[j]["key"] and out[jt]["yaw"] == out[j]["yaw"]:
            out[j]["yaw"] = MESA_YAWS[(MESA_YAWS.index(out[j]["yaw"]) + 3) % len(MESA_YAWS)]
    for j, m_ in enumerate(mesas):
        e_ = ratio[out[j]["key"]][1]
        hsh = (m_["mi"] * 2654435761 + m_["qi"] * 40503 + 17) & 0xFFFFFFFF
        k_r = 0.92 + 0.16 * ((hsh >> 8) % 100) / 100.0
        u0 = 2.0 * m_["rad"] / (0.5 * (e_[0] + e_[1]))
        u = max(u0 * k_r, min(need_h(m_) / e_[2], u0 * MESA_UP))
        H_a = e_[2] * u
        z_bot = min(m_["ztop"] - H_a, MESA_Z_CLOUD - MESA_BURY)
        out[j].update({"u": u, "z_bot": z_bot, "top": z_bot + H_a, "k": u / u0, "vis": (z_bot + H_a - MESA_Z_CLOUD) / H_a})
    return out


def causeway_boxes(B):
    """設計の類 PIER の箱（置く物の文脈の外で書いた箱 = c2n_kit.Board.boxes の記録）→ (資産へ替える箱, 手続きのまま残す箱)。
       系統 fam = 箱の名前（ring_pier 中環・flank_pier 側面・outer_pier 外環）。名前 pier（Board.piers の直線の橋脚）は形で分ける:
         長さ ≥ 20m = 中央レーン（lane）/ y ≈ 0 = 門の道（gate）/ ほか = 中州の入口の橋（isle）。
       並びの番号 idx = 道に沿った順（隣どうしで資産を変える）。🔴 青と赤の鏡映の対（y → −y）は同じ番号 = 同じ資産（遮蔽の混ぜと同じ決まり）:
         環（中環・外環）= 東の軸からの角の大きさの順 / 弧・直線 = 呼び出しの順（写しどうしは同じ番号）/ 中州の入口 = 橋ごとに外環の側から。
       知らない名前の箱が類 PIER に在れば止まる（黙って替えない・黙って残さない）"""
    reps, keep = [], []
    for b in (getattr(B, "boxes", None) or []):
        if b["cls"] != "PIER" or b["ctx"] is not None:
            continue
        nm = b["base"]
        if nm in ("ring_pier", "flank_pier", "outer_pier"):
            fam = nm
        elif nm == "pier":
            fam = "lane" if b["L"] >= 20.0 else ("gate" if abs(b["y"]) < 1.0 else "isle")
        elif nm.startswith(CPIER_KEEP):
            keep.append(b)
            continue
        else:
            raise SystemExit("🔴 C-4H: 類 PIER に知らない箱 %s（資産へ替えるか手続きのまま残すかを決めていない = cc_stage2.causeway_boxes）" % b["name"])
        if fam not in CPIER_FAM:
            keep.append(b)          # CPIER_FAM から外した系統 = 手続きの箱のまま残す（外環の塔を使わない案・系統ごとの費用の切り分け）
            continue
        reps.append(dict(b, fam=fam))
    for fam in sorted({b["fam"] for b in reps}):
        grp = [b for b in reps if b["fam"] == fam]
        if fam in ("ring_pier", "outer_pier"):
            angs = sorted({round(abs(math.degrees(math.atan2(b["y"], b["x"]))), 2) for b in grp})
            for b in grp:
                b["idx"] = angs.index(round(abs(math.degrees(math.atan2(b["y"], b["x"]))), 2))
        elif fam == "isle":
            for sg in (1, -1):
                g2 = sorted([b for b in grp if (b["y"] > 0) == (sg > 0)], key=lambda b: -math.hypot(b["x"], b["y"]))
                for j, b in enumerate(g2):
                    b["idx"] = j
        else:
            calls = sorted({b["call"] for b in grp})
            for b in grp:
                b["idx"] = calls.index(b["call"])
    return reps, keep


def place_causeway(B, inst, lines, rep, walk):
    """道の橋脚の箱 → 資産（種類 s4_cpier・当たり無し）。置き方（前の物差しのまま）:
         高さ = 箱の高さへ一様の倍率（頂 = 箱の頂 = 床板の下面・底 = 箱の底 = 段丘 → 浮き・刺さりは作りで 0。置いた後の頂点で測り直す）
         道を横切る向きの長さ = 一様のまま。床の幅 − 2 × CPIER_EDGE_M を越える資産だけ、長さの倍率を入るまで下げる（下限 FF.KL_LO = 0.80・下回れば止まる）
         道に沿う向き（厚み）= 一様のまま / 中央レーン（箱 22m）= M01 と M02 を横に 2 枚並べる（docs/81 #9）
         資産 = 並びの番号の偶奇で組の 2 種を交互に。向き = M は 2 つおきに 180°・N（四角い足跡）は 90° ずつ回す"""
    reps, keep = causeway_boxes(B)
    if not reps:
        return
    i_first = len(inst)
    rows, bad = [], []

    def one(b, key, off, turn, k_len, tag):
        _t, e, _c = local(key)
        u = b["H"] / e[2]
        cs, sn = math.cos(math.radians(b["yaw"])), math.sin(math.radians(b["yaw"]))
        across_u = turn % 180.0 == 0.0                      # 資産の長手（+u）が道を横切る向き（= 箱の L の向き）か
        sx, sy = (u * k_len, u) if across_u else (u, u * k_len)
        inst.append(_inst("s4_cpier", key, "cpier_%s_%03d%s" % (b["fam"], len(rows), tag), b["x"] + off * cs, b["y"] + off * sn, b["z"], b["yaw"] + turn, sx, sy, u))
        return (e[0] * sx) if across_u else (e[1] * sy)     # 道を横切る向きの長さ m

    for b in reps:
        keys, deck_w, n_side = CPIER_FAM[b["fam"]]
        avail = deck_w - 2.0 * CPIER_EDGE_M
        idx = b["idx"]
        i0 = len(inst)
        if n_side == 1:
            key = keys[idx % 2]
            turn = (180.0 * ((idx // 2) % 2)) if keys is CPIER_M else (90.0 * (idx % 4))
            _t, e, _c = local(key)
            nat = (e[0] if turn % 180.0 == 0.0 else e[1]) * b["H"] / e[2]
            k_len = min(1.0, avail / nat)
            width = one(b, key, 0.0, turn, k_len, "")
            used = (key,)
        else:
            ka, kb = (keys[0], keys[1]) if idx % 2 == 0 else (keys[1], keys[0])
            la, lb_ = local(ka)[1][0] * b["H"] / local(ka)[1][2], local(kb)[1][0] * b["H"] / local(kb)[1][2]
            k_len = min(1.0, avail / (la + lb_))
            wa, wb = la * k_len, lb_ * k_len
            one(b, ka, -(wa + wb) / 2.0 + wa / 2.0, 0.0, k_len, "a")
            one(b, kb, +(wa + wb) / 2.0 - wb / 2.0, 0.0, k_len, "b")
            width = wa + wb
            used = (ka, kb)
        if k_len < FF.KL_LO - 1e-9:
            bad.append("%s 長さの倍率 %.2f" % (b["name"], k_len))
        # 置いた後の頂点で測り直す（_inst の寄せ・向き・倍率の検算）: 頂・底 = 箱の頂・底か / 道を横切る向きの両端が床（走れる面の格子）の上か
        zlo, zhi = 1e9, -1e9
        for i in inst[i0:]:
            lt, _e, c0 = local(i["key"])
            A = np.array(lt, np.float64)
            wz = i["z"] + (A[:, :, 2] + c0[2]) * i["sz"]
            zlo, zhi = min(zlo, float(wz.min())), max(zhi, float(wz.max()))
        cs, sn = math.cos(math.radians(b["yaw"])), math.sin(math.radians(b["yaw"]))
        ends_out = sum(0 if walk(b["x"] + sg * (width / 2.0 - 0.25) * cs, b["y"] + sg * (width / 2.0 - 0.25) * sn) else 1 for sg in (-1.0, 1.0))
        rows.append({"fam": b["fam"], "name": b["name"], "idx": idx, "keys": used, "x": b["x"], "y": b["y"], "yaw": b["yaw"], "box": (b["L"], b["T"], b["H"]), "width": width, "k_len": k_len,
                     "float": zlo - b["z"], "pierce": zhi - (b["z"] + b["H"]), "ends_out": ends_out, "n": len(inst) - i0})
    # 隣どうし（道に沿った順）で同じ資産: 環 = 角の順で一周 / ほか = 写しごとに並びの番号の順
    discs = [d["geom"] for d in B.decks if d["kind"] == "disc" and d["walk"]]

    def in_drum(r_):
        cs, sn = math.cos(math.radians(r_["yaw"])), math.sin(math.radians(r_["yaw"]))
        hl, ht = r_["width"] / 2.0, 0.5 * max(local(k_)[1][1] * r_["box"][2] / local(k_)[1][2] for k_ in r_["keys"])
        pts = [(r_["x"] + a * hl * cs - b_ * ht * sn, r_["y"] + a * hl * sn + b_ * ht * cs) for a in (-1, 1) for b_ in (-1, 1)]
        return any(all(math.hypot(px - g[0], py - g[1]) <= g[2] for px, py in pts) for g in discs)

    same, same_hidden = 0, 0
    for fam in sorted({r_["fam"] for r_ in rows}):
        grp = [r_ for r_ in rows if r_["fam"] == fam]
        chains = []
        if fam in ("ring_pier", "outer_pier"):
            g2 = sorted(grp, key=lambda r_: math.atan2(r_["y"], r_["x"]))
            chains.append(g2 + g2[:1])
        else:
            by_var = {}
            for r_ in grp:
                by_var.setdefault((r_["x"] > 0, r_["y"] > 0) if fam != "lane" else (r_["y"] > 0,), []).append(r_)
            chains += [sorted(v, key=lambda r_: r_["idx"]) for v in by_var.values()]
        for ch in chains:
            for p, q in zip(ch, ch[1:]):
                if p["keys"] == q["keys"]:
                    same += 1
                    same_hidden += 1 if (in_drum(p) and in_drum(q)) else 0
    n_by, f_by = {}, {}
    for i in inst[i_first:]:
        n_by[i["key"]] = n_by.get(i["key"], 0) + 1
    for r_ in rows:
        f = f_by.setdefault(r_["fam"], {"box": 0, "n": 0, "k": [], "w": []})
        f["box"] += 1
        f["n"] += r_["n"]
        f["k"].append(r_["k_len"])
        f["w"].append(r_["width"])
    ja = {"ring_pier": "中環", "flank_pier": "側面", "lane": "中央レーン", "outer_pier": "外環", "gate": "門の道", "isle": "中州の入口の橋"}
    fl, pc, eo = max(abs(r_["float"]) for r_ in rows), max(abs(r_["pierce"]) for r_ in rows), sum(r_["ends_out"] for r_ in rows)
    lines.append("[S4-CPIER] 道の橋脚（xgear.CCKitAsset のビット %d・当たり無し・xgear.LB に依らない）: 箱 %d → 資産 %d 個 = %s ｜ %s ｜ 隣どうし（道に沿った順）で同じ資産 %d（うち両方とも円盤の円筒の内 = 見えない %d）｜ 置いた後の頂点: 底の浮き 最大 %.3fm・頂の刺さり 最大 %.3fm・床の縁の外へ出た端 %d ｜ 手続きのまま残す箱 %d（%s）%s" % (
        KINDS["s4_cpier"][0], len(rows), len(inst) - i_first, "・".join("%s %d" % (k_.replace("CC_CAUSEWAY_PIER_", ""), n_) for k_, n_ in sorted(n_by.items())),
        " / ".join("%s 箱 %d → %d 個（横切る長さ %.1f〜%.1fm・長さの倍率 %.2f〜%.2f）" % (ja[f_], v["box"], v["n"], min(v["w"]), max(v["w"]), min(v["k"]), max(v["k"])) for f_, v in sorted(f_by.items())),
        same, same_hidden, fl, pc, eo, len(keep), "・".join(sorted({b["base"] for b in keep})) or "なし",
        "" if not (bad or fl > 0.01 or pc > 0.01 or eo) else " 🔴"))
    if bad:
        lines.append("[S4-CPIER] 🔴 長さの倍率が下限 %.2f を下回る箱 %d（%s）" % (FF.KL_LO, len(bad), " / ".join(bad[:8])))
    rep["cpier"] = [{k_: (list(v_) if isinstance(v_, tuple) else v_) for k_, v_ in r_.items()} for r_ in rows]
    rep["cpier_bad"] = len(bad) + (1 if (fl > 0.01 or pc > 0.01) else 0) + eo


# ---------------------------------------------------------------- 置いた後の検算（盤面の座標で物差しを測り直す）
def verify(res, every_waist=8):
    """置いた資産の三角形を盤面の座標へ写し、当たりの箱の触れる面からのずれ（機体の高さの帯）を測る。変換（向き・寄せ・倍率）の検算 = cc_face_fit の表とは独立に、置いた結果を読む"""
    inst = res["instances"]
    rows, worst = [], {}
    N = FF.N
    for si, sl in enumerate(res["report"]["slots"]):
        if sl["kind"] == "s2_waist" and si % every_waist and sl["key"] in (KEY_WAIST, "mix"):
            continue
        cs, sn = math.cos(math.radians(sl["yaw"])), math.sin(math.radians(sl["yaw"]))
        tris = []
        for i in inst[sl["i0"]: sl["i0"] + sl["n"]]:
            lt, _e, _c = local(i["key"])
            A = np.array(lt, np.float64)                                    # (n, 3, 3) = 箱の中心の底が原点
            c0 = local(i["key"])[2]
            ci, si_ = math.cos(math.radians(i["yaw"])), math.sin(math.radians(i["yaw"]))
            u, v, h = (A[:, :, 0] + c0[0]) * i["sx"], (A[:, :, 1] + c0[1]) * i["sy"], (A[:, :, 2] + c0[2]) * i["sz"]
            wx, wy, wz = i["x"] + u * ci + v * si_, i["y"] + u * si_ - v * ci, i["z"] + h
            # 置き場の局所（長手 t・法線 n・上）
            dx, dy = wx - sl["cx"], wy - sl["cy"]
            tris.append(np.stack([dx * cs + dy * sn, -dx * sn + dy * cs, wz - sl["z0"]], 2))
        T_ = np.concatenate(tris)
        pad = 0.8
        lo = np.array([-sl["L"] / 2, -sl["T"] / 2 - pad, 0.0])
        hi = np.array([sl["L"] / 2, sl["T"] / 2 + pad, sl["H"]])
        maps = FF.depth_maps(T_, lo, hi)
        z = (np.arange(N) + 0.5) / N * sl["H"]
        band = (z >= FF.BAND_LO) & (z <= FF.BAND_HI)
        xs = (np.arange(N) + 0.5) / N
        edge = max(0.10 / sl["L"], 0.01)
        keep = (xs >= edge) & (xs <= 1.0 - edge)
        dmin, dmax = maps[1]
        span = sl["T"] + 2 * pad
        devs = []
        for sg in sl["sides"]:
            if sg > 0:
                y = lo[1] + dmax[keep][:, band] * span                    # +法線の側のいちばん外の面
                dv = (sl["T"] / 2 - y) * 100.0
            else:
                y = lo[1] + dmin[keep][:, band] * span
                dv = (y + sl["T"] / 2) * 100.0
            devs.append(np.where(np.isfinite(dv), dv, 999.0).ravel())
        d = np.concatenate(devs)
        p5, p95 = float(np.percentile(d, 5)), float(np.percentile(d, 95))
        mean = float(np.abs(d[d < 999.0]).mean())
        ok = p5 >= -FF.TOL_CM and p95 <= FF.TOL_CM and mean <= FF.MEAN_CM
        ends = None
        if len(sl["sides"]) == 2:                                           # 遮蔽 = 端の面も
            emin, emax = maps[0]
            ys = (np.arange(N) + 0.5) / N
            kc = (ys >= (pad + 0.08 * sl["T"]) / span) & (ys <= 1.0 - (pad + 0.08 * sl["T"]) / span)
            e0 = (emin[kc][:, band]) * sl["L"] * 100.0
            e1 = (1.0 - emax[kc][:, band]) * sl["L"] * 100.0
            ev = np.concatenate([np.where(np.isfinite(e0), e0, 999.0).ravel(), np.where(np.isfinite(e1), e1, 999.0).ravel()])
            ends = (float(np.percentile(ev, 5)), float(np.percentile(ev, 95)))
            ok = ok and ends[0] >= -FF.TOL_CM and ends[1] <= FF.TOL_CM
        rows.append((sl["kind"], sl["name"], p5, p95, mean, ends, ok))
        w = worst.setdefault(sl["kind"], {"n": 0, "bad": 0, "p5": 1e9, "p95": -1e9, "mean": 0.0})
        w["n"] += 1
        w["bad"] += 0 if ok else 1
        w["p5"], w["p95"], w["mean"] = min(w["p5"], p5), max(w["p95"], p95), max(w["mean"], mean)
    out = []
    for k, w in sorted(worst.items()):
        out.append("[S2-RULER] %s: 測った %d 区画・物差しの外 %d ｜ ずれ（+ = 見えが当たりより内）p5 の最小 %+.1fcm・p95 の最大 %+.1fcm・平均の最大 %.1fcm（決まり ±%.0fcm・平均 ≤ %.0fcm）%s" % (
            k, w["n"], w["bad"], w["p5"], w["p95"], w["mean"], FF.TOL_CM, FF.MEAN_CM, "✅" if w["bad"] == 0 else "🔴"))
    return out, rows


def main():
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    import export_ue as EU
    with contextlib.redirect_stdout(io.StringIO()):
        B = EU.load_design(os.path.join(REPO, "tools", "c2n", "designer", "design_c2nc.py"))
        EU.fences(B) if not getattr(B, "fence_waist", None) and hasattr(EU, "fences") else None
    if not getattr(B, "fence_waist", None):
        js = json.load(io.open(os.path.join(REPO, "data", "cc_halo_b.build.json"), encoding="utf-8"))
        B.fence_waist = js.get("fence_waist", [])
    res = build(B, getattr(B.M.get("CRYSTAL"), "RECC", None))
    for ln in res["lines"]:
        print(ln)
    if "--verify" in sys.argv:
        out, rows = verify(res)
        for ln in out:
            print(ln)
        for r in rows:
            if not r[6]:
                print("   🔴 %s %s: p5 %+.1f / p95 %+.1f / 平均 %.1f%s" % (r[0], r[1], r[2], r[3], r[4], (" ・端 %+.1f / %+.1f" % r[5]) if r[5] else ""))


if __name__ == "__main__":
    main()
