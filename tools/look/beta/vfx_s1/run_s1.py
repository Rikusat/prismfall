# -*- coding: utf-8 -*-
"""P1 VFX 第 1 段: 枚を撮る（1 本 = 1 ジョブ・同じランの中で版を切り替える = 前と後は同じ瞬間）。
   框のリグ（xgear.CCRig 8）の状態の命令から、製品の道（xgear.CCVfxDo = 撃つ・倒す）を起こし、起こしてから決めた秒の後に撮る。
   状態の前に「待つだけ」の状態を挟む（前の状態の余韻を次の枚に混ぜない）。

   py -3 -X utf8 tools/look/beta/vfx_s1/run_s1.py <出力 dir> --looks old,new[,neg] --set <場面の組> [--frames ra] [--sky <秒>] [--dist 18] [--extra "cvar 値|…"]
   場面の組（--set）: probe / hit / muzzle / kill / hurt / all … 下の SETS。場面 = (名前, 命令, 起こしてから撮るまでの秒)
   出力: frame_*.png・states.txt（B<k> = 版:場面）・XGear5.log・done.txt"""
import argparse
import glob
import os
import shutil
import subprocess
import sys

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..", ".."))
SHOTS = r"C:\UE\XGear5\Saved\Screenshots\XGearAuto"
FR = "ra/chase/-57.36/-81.92/0.07/55/-8/88~rb/chase/-215/0/0.07/90/-8/88~rc/chase/-15.5/-165.3/0.05/113.8/-8/88"
BASE = "xgear.CCFxLook 2|xgear.CCFxP1 7|xgear.CCFxShard 1|xgear.CCFxExpAuto 1|xgear.CCTeamRim 1|xgear.CCTeamRimK 1.2"
# 版の命令は短く（起動の引数の長さの上限 = 状態が 100 を越えると 3 万字に届く）。共通の口（BASE）は A の命令に書く = B の各状態の前に流れる
LOOKS = {
    "old": "xgear.CCFxSet 0|xgear.CCFxNeg 0|xgear.CCFxOver 0|xgear.CCFeel 63",
    "new": "xgear.CCFxSet 1|xgear.CCFxNeg 0|xgear.CCFxOver 0|xgear.CCFeel 63",
    "neg": "xgear.CCFxSet 1|xgear.CCFxNeg 1|xgear.CCFxOver 0|xgear.CCFeel 0",
    "over": "xgear.CCFxSet 1|xgear.CCFxNeg 0|xgear.CCFxOver 1|xgear.CCFeel 63",
    "nofeel": "xgear.CCFxSet 1|xgear.CCFxNeg 0|xgear.CCFxOver 0|xgear.CCFeel 0",
    "ol0": "xgear.CCFxSet 1|xgear.CCFxNeg 0|xgear.CCFxOver 0|xgear.CCFeel 63|xgear.CCOutline 0",
    "ol1": "xgear.CCFxSet 1|xgear.CCFxNeg 0|xgear.CCFxOver 0|xgear.CCFeel 63|xgear.CCOutline 1",
    "ol2": "xgear.CCFxSet 1|xgear.CCFxNeg 0|xgear.CCFxOver 0|xgear.CCFeel 63|xgear.CCOutline 2",
    "s2": "xgear.CCFxSet 2|xgear.CCFxNeg 0|xgear.CCFxOver 0|xgear.CCFeel 63",
    "s2neg": "xgear.CCFxSet 2|xgear.CCFxNeg 1|xgear.CCFxOver 0|xgear.CCFeel 0",
    "s3": "xgear.CCFxSet 3|xgear.CCFxNeg 0|xgear.CCFxOver 0|xgear.CCFeel 63",        # 第 3 段（場）
    "s3old": "xgear.CCFxSet 2|xgear.CCFxNeg 0|xgear.CCFxOver 0|xgear.CCFeel 63",     # 第 3 段の「前」= 第 2 段まで（場の効果なし）
    "s3neg": "xgear.CCFxSet 3|xgear.CCFxNeg 1|xgear.CCFxOver 0|xgear.CCFeel 0",
    # 締め（ゲーム全体の敵役の 1 番）: コアを染める灯（L-B の灯・状態の色で床と壁を染める）の強さを振る。LBParam は残る = どの版にも値を書く
    "s3d0": "xgear.CCFxSet 3|xgear.CCFxNeg 0|xgear.CCFxOver 0|xgear.CCFeel 63|xgear.LBParam CoreLightK=2.5",
    "s3d1": "xgear.CCFxSet 3|xgear.CCFxNeg 0|xgear.CCFxOver 0|xgear.CCFeel 63|xgear.LBParam CoreLightK=1.0",
    "s3d2": "xgear.CCFxSet 3|xgear.CCFxNeg 0|xgear.CCFxOver 0|xgear.CCFeel 63|xgear.LBParam CoreLightK=0.4",
    # 締め（F2）: 夜のコアを染める灯の倍率（xgear.CCFxDyeNightK・1 = 前）。口は残る = どの版にも値を書く
    "s3n0": "xgear.CCFxSet 3|xgear.CCFxNeg 0|xgear.CCFxOver 0|xgear.CCFeel 63|xgear.CCFxDyeNightK 1",
    "s3n1": "xgear.CCFxSet 3|xgear.CCFxNeg 0|xgear.CCFxOver 0|xgear.CCFeel 63|xgear.CCFxDyeNightK 0.16",
    "s3nneg": "xgear.CCFxSet 3|xgear.CCFxNeg 1|xgear.CCFxOver 0|xgear.CCFeel 0|xgear.CCFxDyeNightK 1",
    "nolight": "xgear.CCFxSet 1|xgear.CCFxNeg 0|xgear.CCFxOver 0|xgear.CCFeel 47",
    # 素材の回（docs/78 §5z-10）: 4 = 戦いの芯の作り直し / 5 = + スキルと奥の手 / 6 = + 場。「前」= s3（前の回の全部）
    "m4": "xgear.CCFxSet 4|xgear.CCFxNeg 0|xgear.CCFxOver 0|xgear.CCFeel 63",
    "m5": "xgear.CCFxSet 5|xgear.CCFxNeg 0|xgear.CCFxOver 0|xgear.CCFeel 63",
    "m6": "xgear.CCFxSet 6|xgear.CCFxNeg 0|xgear.CCFxOver 0|xgear.CCFeel 63",
    "m4neg": "xgear.CCFxSet 4|xgear.CCFxNeg 1|xgear.CCFxOver 0|xgear.CCFeel 0",
    "m5neg": "xgear.CCFxSet 5|xgear.CCFxNeg 1|xgear.CCFxOver 0|xgear.CCFeel 0",
    "m6neg": "xgear.CCFxSet 6|xgear.CCFxNeg 1|xgear.CCFxOver 0|xgear.CCFeel 0",
}
D = "xgear.CCVfxDo "


def seq(name, cmd, ts):
    return [("%s%03d" % (name, int(round(t * 1000))), cmd, t) for t in ts]


# Ric 2026-12-05: 盾の外形の口（0 = 前の版の外形の板 / 1 = 丸い殻）。リグの口は残る = 素材の回の版には必ず書く
for _k in [k for k in LOOKS if k[:2] in ("m4", "m5", "m6")]:
    LOOKS[_k] += "|xgear.CCFxShieldForm 0"
LOOKS["m5r"] = LOOKS["m5"].replace("xgear.CCFxShieldForm 0", "xgear.CCFxShieldForm 1")
# 盾と壁のメッシュの口（xgear.CCFxDefMesh）: 素材の回の版（m4〜m6）= 1 / 前の回までの版 = 0（前の版は前の盾と壁で撮る）。既定の版そのもの = "def3"
for _k in list(LOOKS):
    LOOKS[_k] += "|xgear.CCFxDefMesh %d" % (1 if _k[:2] in ("m4", "m5", "m6") else 0)
LOOKS["def3"] = LOOKS["s3"].replace("xgear.CCFxDefMesh 0", "xgear.CCFxDefMesh 1")
# 締める回の口（のけぞりの倍率・計器・揺れ）: リグの口は残る = どの版にも既定を書く（場面の命令が後から上書きする）
for _k in list(LOOKS):
    LOOKS[_k] += "|xgear.CCFxShieldHit %s|xgear.CCFeelPoseK %s|xgear.CCFeelLog 0|xgear.CCFeelRigFire 0|xgear.CCFxDefMiss 0|xgear.CCFeelShake 1" % ("1" if _k in ("def3", "m4", "m5", "m6", "m5r", "m4neg", "m5neg", "m6neg") else "0", "1.5" if _k in ("def3", "m4", "m5", "m6", "m5r", "m4neg", "m5neg", "m6neg") else "1.0")   # 前の版の見え = 前の倍率・今の見え = 今の既定
# 締める回: 盾と壁の新しい資産が無い事にした見え（陰性対照）= 前の見え（s3）と同じ作りに戻るか
LOOKS["def3x"] = LOOKS["def3"].replace("xgear.CCFxDefMiss 0", "xgear.CCFxDefMiss 1")
# C-369 の画素の確かめ: 波紋の口（xgear.CCFxRipple）。リグの口は残る = どの版にも 1 を書く。rp*a / rp*c = 入（2 回 = 雑音の床）・rp*b = 切
for _k in list(LOOKS):
    LOOKS[_k] += "|xgear.CCFxRipple 1"
for _n, _b in (("rp4", "m4"), ("rp3", "s3")):
    LOOKS[_n + "a"] = LOOKS[_b]; LOOKS[_n + "c"] = LOOKS[_b]; LOOKS[_n + "b"] = LOOKS[_b].replace("xgear.CCFxRipple 1", "xgear.CCFxRipple 0")
# 技の抜けを埋める回（Ric 2026-12-06）: 口 xgear.CCFxGap（既定 1）。リグの口は残る = どの版にも書く。前の回までの版（s3・m4〜m6 ほか）= 0 = 前の見えのまま
for _k in list(LOOKS):
    LOOKS[_k] += "|xgear.CCFxGap %d" % (1 if _k == "def3" else 0)
LOOKS["gap1"] = LOOKS["def3"]                                                   # 後 = 今の既定
LOOKS["gap0"] = LOOKS["def3"].replace("xgear.CCFxGap 1", "xgear.CCFxGap 0")    # 前 = 一覧の時の見え（同じ既定で口だけ 0）
LOOKS["gapneg"] = LOOKS["def3"].replace("xgear.CCFxNeg 0", "xgear.CCFxNeg 1").replace("xgear.CCFeel 63", "xgear.CCFeel 0")   # 崩した版（批評の陰性対照）

SETS = {
    # 技術の下見: 面に沿う板 2 通り・カメラへ向く板と塵・速度に沿う板（年齢 0.3 / 1.2 秒 = 0.25）
    "probe2": [("pq", D + "probe:Quad", 0.30), ("p2", D + "probe:Q2", 0.30), ("p3", D + "probe:Q3", 0.30), ("p4", D + "probe:Q4", 0.30), ("pi", D + "probe:QuadI", 0.30), ("pc", D + "probe:Card", 0.30), ("pd", D + "probe:Dir", 0.30)],
    "probe": [("pq", D + "probe:Quad", 0.30), ("pf", D + "probe:Face", 0.30), ("pc", D + "probe:Card", 0.30), ("pd", D + "probe:Dir", 0.30),
              ("pq2", D + "probe:Quad", 0.80), ("pc2", D + "probe:Card", 0.80), ("pd2", D + "probe:Dir", 0.80)],
    # 着弾: 機体（軽い・重い）・床（石）= 18 m の飛ぶ時間 パルス砲 0.106 秒・重砲 0.164 秒・ニードル 0.095 秒
    "hit": seq("hp", D + "shot:0:foe", [0.12, 0.15, 0.19, 0.26]) + seq("hh", D + "shot:1:foe", [0.18, 0.21, 0.26, 0.36, 0.60])
           + seq("fp", D + "shot:0:floor:12", [0.09, 0.13, 0.20, 0.40]) + seq("fh", D + "shot:1:floor:12", [0.13, 0.17, 0.25, 0.45, 0.90]),
    "hit5": [(n, D + "shot:%d:foe" % w, t) for w, n, t in ((0, "w0", 0.14), (1, "w1", 0.20), (2, "w2", 0.13), (3, "w3", 0.25), (4, "w4", 0.12))]
            + [(n, D + "shot:%d:floor:12" % w, t) for w, n, t in ((0, "g0", 0.11), (1, "g1", 0.16), (2, "g2", 0.10), (3, "g3", 0.18), (4, "g4", 0.09))],
    # 発射の光と弾の姿: 自機が撃った直後（弾は 0.03 秒で 3〜6 m 先）
    "muzzle": [(n, D + "shot:%d:foe" % w, t) for w, n in ((0, "m0"), (1, "m1"), (2, "m2"), (3, "m3"), (4, "m4")) for t in (0.03,)]
              + seq("mh", D + "shot:1:foe", [0.02, 0.06, 0.10, 0.16]) + seq("mf", D + "foeshot:1:me", [0.03, 0.08])
              + [("vo", D + "volley", 0.06), ("vf", D + "volleyfoe", 0.06)],
    # 撃破: 溜め → 砕ける → 余韻
    "kill": seq("kf", D + "killfoe", [0.03, 0.08, 0.15, 0.30, 0.50, 0.80, 1.20, 2.00]) + seq("ka", D + "killally", [0.08, 0.30, 0.80]),
    # 自分が撃たれる（揺れ・のけぞり）
    "hurt": seq("fm", D + "foeshot:1:me", [0.18, 0.22, 0.28, 0.40]) + seq("fq", D + "foeshot:0:me", [0.13, 0.17, 0.24]),
}
# 本物の弾（規則の道 = ダメージ・知らせ・止まり・揺れ・数字が全部通る）。fire:<役>:<的>・foefire:<役>:<的>
SETS["real"] = seq("rh", D + "fire:1:foe", [0.12, 0.15, 0.19, 0.26, 0.40]) + seq("rp", D + "fire:0:foe:0.5", [0.12, 0.25, 0.40, 0.70]) \
               + seq("rm", D + "foefire:1:me", [0.10, 0.13, 0.17, 0.24, 0.40]) + seq("rq", D + "foefire:0:me:0.5", [0.15, 0.30, 0.55])
# 守りの面: 結晶の壁（自機の前 9 m）に撃つ・真ん中の節を割る / 敵のディフェンダーのバリアに撃つ
SETS["shield"] = seq("sw", D + "wall:9:3|" + D + "shot:0:fwd", [0.10, 0.14, 0.22]) + seq("sh", D + "wall:9:3|" + D + "shot:1:fwd", [0.14, 0.18, 0.28]) \
                 + [(n, c, t, D + "wall:9:6") for n, c, t in seq("sb", D + "breakwall", [0.05, 0.12, 0.25, 0.50, 0.90])] \
                 + seq("sr", D + "foeskill:alt:1:2.5|" + D + "shot:0:foe", [0.40, 0.44, 0.52])
# 守りの面は壁を「待つだけ」の状態で先に立てる（同じ状態で立てて撃つと、パルス砲は壁が固まる前に通り抜けた = c10）
SETS["shield"] = [(n, c, t, D + "wall:9:6") for n, c, t in seq("sw", D + "shot:0:fwd", [0.08, 0.12, 0.20]) + seq("sh", D + "shot:1:fwd", [0.10, 0.14, 0.24]) + seq("sb", D + "breakwall", [0.05, 0.12, 0.25, 0.50, 0.90])] \
                 + seq("sr", D + "foeskill:alt:1:2.5|" + D + "shot:0:foe", [0.40, 0.44, 0.52])
# コマ送り（同じ 1 回の出来事を連写する）: (名前, 命令, 最初の 1 枚までの秒, 待つ状態の命令, 枚数, 1 枚ごとに余分に待つフレーム)。--fixed 120 と一緒に使う
SETS["strip"] = [("zh", D + "fire:1:foe", 0.04, "", 14, 0), ("zp", D + "fire:0:foe:0.45", 0.04, "", 16, 0), ("zf", D + "shot:1:floor:12", 0.04, "", 14, 0),
                 ("zk", D + "killfoe", 0.02, "", 18, 5), ("zm", D + "shot:1:foe", 0.0, "", 8, 0), ("zu", D + "foefire:1:me", 0.04, "", 14, 0),
                 ("zw", D + "shot:1:fwd", 0.04, D + "wall:9:6", 12, 0), ("zb", D + "breakwall", 0.02, D + "wall:9:6", 14, 2)]
# 批評の材料（docs/93 §3・controls.md）: 同じ場面のコマ送りを版ごとに 1 本のランで。7 つ目 = 空の時刻（90 昼 / 300 夜 / 0 朝）
#   zm 発射の光と弾 / zx 撃ち合い（5 つの武器が両方から）/ zh 重砲 → 機体 / zp パルス砲の連射 → 機体 / zf 重砲 → 石の床 / zw 重砲 → 守りの壁 / zk 撃破 / zb 壁の節が割れる / zu 自分が重砲で撃たれる
SETS["crit"] = [("zm", D + "shot:1:foe", 0.0, "", 5, 1, "90"), ("zx", D + "volley|" + D + "volleyfoe|" + D + "shot:1:foe|" + D + "foeshot:0:me", 0.03, "", 10, 1, "90"),
                ("zh", D + "fire:1:foe", 0.06, "", 10, 1, "90"), ("zp", D + "fire:0:foe:0.40", 0.05, "", 10, 1, "90"), ("zf", D + "shot:1:floor:12", 0.06, "", 9, 1, "90"),
                ("zw", D + "shot:1:fwd", 0.05, D + "wall:9:6", 8, 1, "90"), ("zk", D + "killfoe", 0.02, "", 14, 7, "90"), ("zb", D + "breakwall", 0.02, D + "wall:9:6", 9, 2, "90"),
                ("zu", D + "foefire:1:me", 0.06, "", 9, 1, "90"),
                ("nh", D + "fire:1:foe", 0.06, "", 10, 1, "300"), ("nk", D + "killfoe", 0.02, "", 14, 7, "300"),
                ("mk", D + "killfoe", 0.02, "", 14, 7, "0"), ("mp", D + "fire:0:foe:0.40", 0.05, "", 10, 1, "0")]
# ラウンド 2 からの組（r1 の穴を塞いだ）: 8 つ目 = 敵までの距離 m（無ければ --dist）。壁の場面は最後（壁が後の場面を隠した = r1 の昼の撃破）・壁の寿命 12 秒（撃破の後の待ち 6.5 秒で消えた = r1 の割れ）。
#   --hud 1 で撮る（数字と撃たれた向きの印が写る）。ch / cu = 近い 7 m（のけぞり・沈みが見える距離）。
SETS["crit2"] = [("zm", D + "shot:1:foe", 0.02, "", 7, 2, "90", 12), ("zx", D + "volley|" + D + "volleyfoe|" + D + "shot:1:foe|" + D + "foeshot:0:me", 0.03, "", 10, 2, "90", 12),
                 ("zh", D + "fire:1:foe", 0.06, "", 12, 2, "90", 12), ("zp", D + "fire:0:foe:0.40", 0.05, "", 12, 2, "90", 12), ("zf", D + "shot:1:floor:12", 0.06, "", 12, 2, "90", 12),
                 ("ch", D + "fire:1:foe", 0.03, "", 12, 1, "90", 7), ("cu", D + "foefire:1:me", 0.03, "", 12, 1, "90", 7),
                 ("zk", D + "killfoe", 0.02, "", 14, 7, "90", 12), ("zu", D + "foefire:1:me", 0.06, "", 10, 2, "90", 12),
                 ("nh", D + "fire:1:foe", 0.06, "", 12, 2, "300", 12), ("nk", D + "killfoe", 0.02, "", 14, 7, "300", 12),
                 ("mk", D + "killfoe", 0.02, "", 14, 7, "0", 12), ("mp", D + "fire:0:foe:0.40", 0.05, "", 12, 2, "0", 12),
                 ("zw", D + "shot:1:fwd", 0.05, D + "wall:9:12", 10, 2, "90", 12), ("zb", D + "breakwall", 0.02, D + "wall:9:12", 12, 3, "90", 12)]
# 動かない場面（輪郭の 3 つの形を同じ瞬間で比べる・重さの A-B-A）: 何も起こさずに 1 枚
SETS["still"] = [("st", "xgear.CCFxNeg 0", 0.50)]
SETS["pmz"] = [("pm", D + "probe:=Sk_Impact", 0.03, "", 8, 4), ("po", D + "probe:=Sk_Ray_Strike", 0.03, "", 8, 4), ("pw", D + "probe:=Sk_Wall", 0.03, "", 8, 8), ("pk", D + "probe:=Sk_Anchor", 0.03, "", 8, 4)]
# 第 2 段（スキルと奥の手）: (名前, 命令, 最初の 1 枚までの秒, 待つ状態の命令, 枚数, 余分に待つフレーム, 空の時刻, 距離 m)。
#   名前の 1 字目 = ロール（a アサルト / d ディフェンダー / s サポート / o オペレーター / j ジャマー）・2 字目 = 鍵（q / e / f / a = 右クリック）・x = 自分の視点。
#   foeskill = 敵のダミーが使う（相手の視点で読めるか）/ skill = 自機が使う。
SETS["sk"] = [("aq", D + "foeskill:q:0", 0.03, "", 12, 4, "90", 16), ("af", D + "foeskill:f:0", 0.03, "", 14, 4, "90", 12), ("ax", D + "skill:f:0", 0.03, "", 14, 4, "90", 12),
              ("ae", D + "foeskill:e:0|" + D + "foefire:0:me:0.5", 0.10, "", 12, 4, "90", 9),
              ("dq", D + "foeskill:q:1", 0.03, "", 16, 8, "90", 16), ("dx", D + "skill:q:1", 0.03, "", 16, 8, "90", 12), ("de", D + "skill:e:1", 0.03, "", 24, 12, "90", 12),
              ("df", D + "foeskill:f:1", 0.03, "", 24, 12, "90", 12), ("da", D + "foeskill:alt:1:1.5", 0.03, "", 10, 3, "90", 9),
              ("sq", D + "skill:q:2:1.0", 0.03, "", 10, 4, "90", 12), ("se", D + "foeskill:e:2:1.4", 0.30, "", 14, 8, "90", 9), ("sf", D + "skill:f:2", 0.03, "", 24, 12, "90", 12),
              ("sa", D + "skill:alt:2", 0.03, "", 12, 5, "90", 12),
              ("oq", D + "skill:q:3", 0.03, "", 12, 6, "90", 12), ("oe", D + "foeskill:e:3", 0.03, "", 14, 10, "90", 12), ("of", D + "foeskill:f:3", 0.60, "", 18, 8, "90", 12),
              ("oa", D + "foeskill:alt:3:2.0", 0.03, "", 14, 10, "90", 12),
              ("jq", D + "foeskill:q:4", 0.03, "", 10, 4, "90", 9), ("je", D + "foeskill:e:4", 0.03, "", 12, 5, "90", 12), ("jf", D + "foeskill:f:4", 0.03, "", 12, 6, "90", 9),
              ("ja", D + "foeskill:alt:4:1.2", 0.03, "", 14, 10, "90", 9)]
# 第 3 段（場）: 自機を拠点・橋・出撃点の前へ置いて（待つ状態の me:）、本物の規則の道（制圧のリグ・復帰・橋）か、確かめの口（得点・リード・決着）で起こす
CORE = "xgear.CCRigCapShow 0|" + D + "me:-7.5:-62:90:-1.4"
SETS["fd"] = [("ca", "xgear.CCCoreNeutSec 1|xgear.CCCoreCapSec 2.5|xgear.CCRigCapShow 1", 0.50, CORE, 30, 14, "90", 12),
              ("cb", "xgear.CCCoreNeutSec 1|xgear.CCCoreCapSec 2.5|xgear.CCRigCapShow 2", 0.50, CORE, 30, 14, "90", 12),
              ("cr", "xgear.CCCoreNeutSec 1.5|xgear.CCCoreCapSec 2.5|xgear.CCRigCapShow 3", 0.50, CORE, 36, 16, "90", 12),
              ("sc", "xgear.CCFxFieldTest 4", 0.03, CORE, 12, 8, "90", 12), ("ld", "xgear.CCFxFieldTest 5", 0.03, CORE, 12, 6, "90", 12),
              ("ea", "xgear.CCFxFieldTest 6", 0.03, CORE, 18, 9, "90", 12), ("eb", "xgear.CCFxFieldTest 7", 0.03, CORE, 18, 9, "180", 12),
              ("su", "xgear.CCFxFieldTest 11", 0.03, "xgear.CCRigCapShow 0|" + D + "me:-126.42:-122.94:88.6", 16, 8, "90", 12),
              ("rs", "xgear.CCRespawnSec 1.5|" + D + "killally", 1.00, "xgear.CCRigCapShow 0|" + D + "me:6:-174:225", 16, 6, "90", 12),
              ("br", "xgear.CCBridgeSec 3|xgear.CCRigBridge 1", 0.30, "xgear.CCRigCapShow 0|xgear.CCRigBridge 2|" + D + "me:169.56:-118.73:145", 34, 14, "90", 12),
              ("mo", "xgear.CCRigCapShow 0", 0.50, CORE, 8, 30, "300", 12)]
SETS["fdp"] = [("ps", D + "probe:=Fd_Score", 0.03, "", 8, 8, "90", 30), ("pl", D + "probe:=Fd_Lead", 0.03, "", 10, 8, "90", 30), ("pb", D + "probe:=Fd_Bridge_Land", 0.03, "", 10, 12, "90", 30)]   # 場の効果を自機の前の床で単独に出す（大きさの確かめ）
# 締め: 夜・コアの広場の中（中心から 36 m）で、相手がコアを取った後の床と壁の色（染める灯の強さを振る確かめ）
SETS["dy"] = [("dn", "xgear.CCCoreNeutSec 0.5|xgear.CCCoreCapSec 1.0|xgear.CCRigCapShow 2", 3.0, "xgear.CCRigCapShow 0|" + D + "me:-7.5:-36:90:-1.4", 3, 30, "300", 12),
              ("dm", "xgear.CCCoreNeutSec 0.5|xgear.CCCoreCapSec 1.0|xgear.CCRigCapShow 2", 3.0, "xgear.CCRigCapShow 0|" + D + "me:-7.5:-36:270:-1.4", 3, 30, "300", 12)]
# 締め（F2 の比べ）: 夜・コアの広場の中（中心から 34 m・コアへ向く）の撃ち合い。持ち主は「置くだけの場面」（y0 = 相手 / w0 = 味方）で先に決め、後の場面はそのまま
#   🔴 1 本目の置き方（-7.5:-36）は外側の結晶の板のすぐ横 = カメラが板に押されて画が崩れた → 板から離した
PC = D + "me:6:-34:90:-1.4|" + D + "foe:9:-3|" + D + "ally:9:4"
FIGHT = D + "volley|" + D + "volleyfoe|" + D + "shot:1:foe|" + D + "foeshot:0:me"
SETS["dy2"] = [("y0", "xgear.CCCoreNeutSec 0.5|xgear.CCCoreCapSec 1.0|xgear.CCRigCapShow 2", 4.5, "xgear.CCRigCapShow 0|" + PC, 2, 30, "300", 12),
               ("yx", FIGHT, 0.03, PC, 10, 2, "300", 12), ("yk", D + "killfoe", 0.03, PC, 10, 4, "300", 12),
               ("yh", D + "foeshot:1:me|" + D + "shot:0:foe", 0.10, PC, 8, 3, "300", 12), ("ys", D + "foeskill:f:0", 0.03, PC, 14, 4, "300", 12),
               ("w0", "xgear.CCCoreNeutSec 0.5|xgear.CCCoreCapSec 1.0|xgear.CCRigCapShow 1", 4.5, "xgear.CCRigCapShow 0|" + PC, 2, 30, "300", 12),
               ("wx", FIGHT, 0.03, PC, 10, 2, "300", 12), ("wk", D + "killfoe", 0.03, PC, 10, 4, "300", 12)]
# 素材の回: ディフェンダーの 2 つ（膜 = 右クリック・壁 = Q）と被弾の波紋。待つ状態で先に張る / 立てる（pre）→ 場面で撃つ
#   da 相手が膜を張る / dh 相手の膜へ重い 1 発 / dr 相手の膜へ連射 / do 自分が膜を張る / dp 自分の膜に重い 1 発を受ける
#   dq 相手が壁を出す / dx 自分が壁を出す / zw 壁へ重い 1 発 / zb 壁の節が割れる / nw 夜の壁へ重い 1 発 / na 夜・相手が膜を張る / mw 朝の壁へ重い 1 発
SETS["def"] = [("da", D + "foeskill:alt:1:3.0", 0.03, "", 12, 3, "90", 9), ("dh", D + "foeskill:alt:1:3.0|" + D + "fire:1:foe:1.3", 0.30, "", 12, 9, "90", 9),   # 張るのと撃つのを同じ状態で（待つ状態で張った膜は、場面の状態に入ると解けた = 1 巡目）
               ("dr", D + "foeskill:alt:1:3.0|" + D + "fire:0:foe:0.9", 0.30, "", 12, 5, "90", 9),
               ("do", D + "skill:alt:1:2.5", 0.03, "", 12, 3, "90", 12), ("dp", D + "skill:alt:1:3.0|" + D + "foefire:1:me:1.3", 0.30, "", 12, 9, "90", 12),
               ("dq", D + "foeskill:q:1", 0.03, "", 16, 8, "90", 16), ("dx", D + "skill:q:1", 0.03, "", 16, 8, "90", 12),
               ("zw", D + "shot:1:fwd", 0.05, D + "wall:9:12", 10, 2, "90", 12), ("zb", D + "breakwall", 0.02, D + "wall:9:12", 12, 3, "90", 12),
               ("nw", D + "shot:1:fwd", 0.05, D + "wall:9:12", 10, 2, "300", 12), ("na", D + "foeskill:alt:1:3.0", 0.03, "", 10, 3, "300", 9),
               ("mw", D + "shot:1:fwd", 0.05, D + "wall:9:12", 10, 2, "0", 12)]
# 素材の回・ディフェンダーの「形が同じか」の束: 動かない枚（壁 = 自機の前 24 m に立てた壁・膜 = 自分が張った膜を後ろから / 相手が張った膜を前から）。夜も
SETS["shape"] = [("ws", "xgear.CCFxOver 0", 1.2, D + "wall:24:14", 2, 30, "90", 12), ("wn", "xgear.CCFxOver 0", 1.2, D + "wall:24:14", 2, 30, "300", 12),
                 ("ss", D + "skill:alt:1:3.0", 1.2, "", 2, 30, "90", 12), ("sn", D + "skill:alt:1:3.0", 1.2, "", 2, 30, "300", 12),
                 ("sf", D + "foeskill:alt:1:3.0", 1.2, "", 2, 30, "90", 7), ("sg", D + "foeskill:alt:1:3.0", 1.2, "", 2, 30, "300", 7)]
# 素材の回・最初の確かめ: ディフェンダーの 2 つ + 戦いの芯の主な場面（重砲 → 機体 / 連射 → 機体 / 重砲 → 床 / 撃破 / 近く）
SETS["rip"] = [sc for sc in SETS["crit2"] if sc[0] in ("zw",)] + [sc for sc in SETS["def"] if sc[0] in ("dh",)]
# 素材の回の締め: 今の既定（xgear.CCFxSet 3 + xgear.CCFxDefMesh 1 = 見え "def3"）で、盾・壁・壁への着弾・壁の割れ・盾への着弾・相手の進む壁
SETS["defchk"] = [sc for sc in SETS["shape"] if sc[0] in ("ws", "sf", "ss")] + [sc for sc in SETS["crit2"] if sc[0] in ("zw", "zb")] + [sc for sc in SETS["def"] if sc[0] in ("dh",)] + [sc for sc in SETS["sk"] if sc[0] in ("dq", "dx")]
# VFX を締める回: のけぞりと沈みの倍率 3 通り（今 1.0 / 中 1.5 / 強 2.0）× 12 m の重い 1 発・7 m の重い 1 発・7 m で自機が重い 1 発を受ける
SETS["flinch"] = []
for _i, _k in enumerate(("1.0", "1.5", "2.0")):
    _p = "xgear.CCFeelPoseK %s|xgear.CCFeelLog 1|" % _k
    SETS["flinch"] += [("f%dh" % _i, _p + D + "fire:1:foe", 0.06, "", 14, 1, "90", 12), ("f%dc" % _i, _p + D + "fire:1:foe", 0.03, "", 14, 1, "90", 7), ("f%du" % _i, _p + D + "foefire:1:me", 0.03, "", 14, 1, "90", 7)]
# 合図のフレーム（C-360）: 1 発ずつ離した重い 1 発 6 回 + 連射 1 回 + 撃破 2 回（手元の機体が撃つ = 当たりの知らせが手元に届く道）
SETS["sync"] = [("y%d" % _i, "xgear.CCFeelLog 1|" + D + "fire:1:foe", 0.06, "", 4, 6, "90", 12) for _i in range(6)] + [("yp", "xgear.CCFeelLog 1|" + D + "fire:0:foe:0.60", 0.05, "", 4, 6, "90", 12)] + [("yk%d" % _i, "xgear.CCFeelLog 1|" + D + "fire:1:foe", 0.06, D + "foehp:100", 4, 6, "90", 12) for _i in range(4)]
# 被弾の波紋（C-369）: 壁 1 枚を 60 秒残したまま、場面の命令で波紋の口を 入 → 切 → 入 → 切。盾は場面ごとに張り直す
SETS["rip2"] = [("w%d" % _i, "xgear.CCFxRipple %d|" % _r + D + "shot:1:fwd", 0.05, (D + "wall:9:60") if _i == 0 else "", 12, 2, "90", 12) for _i, _r in enumerate((1, 0, 1, 0))] \
             + [("h%d" % _i, "xgear.CCFxRipple %d|" % _r + D + "foeskill:alt:1:3.0|xgear.CCFeelLog 1|" + D + "fire:1:foe:1.6", 0.25, "", 30, 3, "90", 9) for _i, _r in enumerate((1, 0, 1, 0))]   # 🔴 1 発目は盾が張られる瞬間（白い出）に重なる（rs2）= 2 発目まで撮る（0.25〜1.25 秒）
# 連射を受け続ける自機ののけぞり（酔いやすさの欄の数）: 倍率 1.0 と 2.0 で、相手が連射を 1.2 秒 当て続ける
SETS["flr"] = [("r%d" % _i, "xgear.CCFeelPoseK %s|xgear.CCFeelLog 1|" % _k + D + "foefire:0:me:1.2", 0.05, "", 14, 8, "90", 7) for _i, _k in enumerate(("1.0", "2.0"))]
# 🔴 壁（60 秒残る）が間に在ると、盾と合図の場面の弾が壁で止まる（rs1 = 盾の場面が全部 壁の後ろ）= 壁と盾は別のランで撮る
SETS["rip2w"] = [sc for sc in SETS["rip2"] if sc[0].startswith("w")]
SETS["rip2h"] = [sc for sc in SETS["rip2"] if sc[0].startswith("h")]
# 締める回の判定の後（docs/78 §5z-13 判定 5）: 盾に当たった時の光 = 今（口 0）・A（1）・B（2）と、波紋を切った対照（破裂 重い = 口 0・軽い = 口 2）を 2 周（同じラン）。
#   場面の名前 = s<周><波紋><口>。2 発目（場面の頭から約 0.75 秒）を撮る = 0.55 秒から 16 コマ・4 刻みおき（1 コマ = 33 ms）
SETS["shh"] = [("s%d%d%d" % (_j, _r, _m), "xgear.CCFxRipple %d|xgear.CCFxShieldHit %d|" % (_r, _m) + D + "foeskill:alt:1:3.0|xgear.CCFeelLog 1|" + D + "fire:1:foe:1.6", 0.55, "", 16, 3, "90", 9)
               for _j in range(2) for (_r, _m) in ((0, 0), (1, 0), (1, 1), (1, 2), (0, 2))]
# 3 回目（controls.md §5-5）: 候補を 1 周で比べる = 切・重い破裂（口 0）/ 今（0）/ 口 1〜5 / 切・軽い破裂（口 1）
SETS["shx"] = [("x%d%d" % (_r, _m), "xgear.CCFxRipple %d|xgear.CCFxShieldHit %d|" % (_r, _m) + D + "foeskill:alt:1:3.0|xgear.CCFeelLog 1|" + D + "fire:1:foe:1.6", 0.55, "", 16, 3, "90", 9)
               for (_r, _m) in ((0, 0), (1, 0), (1, 1), (1, 2), (1, 3), (1, 4), (1, 5), (0, 1))]
# 揺れと撃つ向き（基準 M8）: 自機は実の入力の道で撃ち続ける（xgear.CCFeelRigFire 1。🔴 --force-attack は PRISMFALL の口 = CC では撃たない）・相手が重い 1 発を当ててくる。揺れの口 1 → 0 → 1
SETS["shake"] = [("k%d" % _i, "xgear.CCFeelShake %s|xgear.CCFeelLog 1|xgear.CCFeelRigFire 1|" % _v + D + "foefire:1:me", 0.03, "", 8, 9, "90", 9) for _i, _v in enumerate(("1", "0", "1", "0", "1", "0"))]   # 1 場面 = 約 0.7 秒（揺れは 0.4 秒で終わる）
# 技の VFX の抜けを埋める回（Ric 2026-12-06・tools/look/beta/vfx_m1/gap_design.md の G1〜G36）: 前 = 見え "gap0"（xgear.CCFxGap 0）/ 後 = "gap1"（1）を同じランで。
#   場面の名前 = g<番号>（その場面で主に見る件）。--fixed 30 で撮る（1 コマ = 33 ms・刻みおき = gap + 1 コマ）。after:<秒>:<命令> = 撮るリグの遅らせた命令
_RD = D + "foe:12:0|" + D + "ally:7:1"   # 道の上に相手（12 m）と味方（7 m）
SETS["gapA"] = [("g07", D + "skill:e:0|" + D + "fire:0:foe:1.4", 0.50, "", 6, 5, "90", 9),            # G7 破甲（相手）+ G17 自分の窓
                ("g16", D + "foeskill:q:0", 0.03, "", 8, 1, "90", 16),                                 # G16 相手の突進 + G14 自機への技の当たり
                ("g14", D + "foeskill:f:0", 0.05, D + "ally:12:-4", 8, 2, "90", 16),   # r2: 味方を相手の左前へ（衝撃の 14 m の内・画角の内 = 前は写らなかった・右 5 m は石の柱の陰）                                 # G14 味方への衝撃（第三者の画面）+ G18 相手の側の制圧 × 2
                ("g18", D + "skill:f:0", 0.30, "", 4, 14, "90", 12),                                   # G18 自分の側の制圧 × 2
                ("g19", D + "skill:alt:0:1.0", 0.03, "", 6, 1, "90", 12),                              # G19 スコープ（構えた瞬間）
                ("g08", D + "skill:f:1", 0.50, "", 4, 8, "90", 9),                                     # G8 アンカーの中の相手（減速）
                ("g15", D + "foeskill:e:1|" + D + "fire:0:foe:1.0", 0.45, "", 6, 2, "90", 16),         # G15 相手の天蓋の波紋
                ("g20", D + "fire:1:floor", 0.10, "", 6, 2, "90", 12),                                 # G20 重砲の爆風の範囲
                ("g21", D + "skill:q:1", 0.35, "", 6, 3, "90", 9),                                     # G21 進む壁が相手を押す
                ("g22", D + "skill:q:1|" + D + "after:0.55:breakwall:0|" + D + "after:0.65:breakwall:4", 0.55, "", 8, 2, "90", 14),   # G22 進む間に外の節が落ちる
                ("g13", D + "skill:e:4", 0.35, "", 5, 8, "90", 9),                                     # G13 封印の間（相手）
                ("g36", D + "skill:alt:4:2.0|" + D + "foefire:0:me:0.5", 0.45, "", 6, 5, "90", 9)]     # G36 透明になれない 3 秒（自分）
SETS["gapB"] = [("g01", D + "skill:q:2:1.6", 0.40, "", 5, 8, "90", 12),                                # G1 リペアの帯 + G9 相手の「＋」
                ("g23", D + "skill:q:2:1.0", 0.98, "", 5, 1, "90", 12),                                # G23 リペアが切れる
                ("g10", D + "foeskill:e:2:2.6", 0.15, "", 8, 8, "90", 9),                              # G10 スタンの帯（溜め → 麻痺）+ G11 自機の麻痺
                ("g11", D + "skill:e:2:2.8:foe", 0.85, D + "foe:9:0", 5, 8, "90", 9),   # 🔴 相手を正面に（スタンの円錐 12°）                                 # G11 相手の麻痺
                ("g24", D + "skill:e:2:2.8:foe", 2.25, D + "foe:9:0", 8, 2, "90", 9),                                 # G24 麻痺が切れる + G25 免疫の出 + G26 スタンが切れる
                ("g25", D + "skill:e:2:2.8:foe", 3.60, D + "foe:9:0", 2, 30, "90", 9),                                # G25 免疫の間
                ("g27", D + "skill:f:2", 0.40, "", 4, 11, "90", 9),                                    # G27 回復の区画の中の味方
                ("g02", D + "skill:alt:2", 0.02, _RD, 6, 1, "90", 12),                                 # G2 道が効き始める前
                ("g03", D + "skill:alt:2", 0.60, _RD, 5, 8, "90", 12),                                 # G3 道が効いている間 + G28 道の上の機体
                ("g29", D + "skill:alt:2", 6.10, _RD, 6, 2, "90", 12),                                 # 🔴 終わり = 効き始め 0.25 + 6 秒                                 # G29 道が終わる
                ("g04", D + "skill:q:3", 0.03, "", 8, 2, "90", 12),                                    # G4 スキャンの輪 + 印の点 + G33 輪郭
                ("g33", D + "skill:q:3", 0.30, D + "wall:7:4", 4, 8, "90", 12),   # r2: 5 m の壁は画面の上半分を覆った                       # G33 壁越しの輪郭（🔴 hide:foe はこの場所で遮る物が無い = 結晶の壁の向こう）
                ("g32", D + "skill:q:3", 0.10, D + "foe:150:0", 6, 4, "90", 12),                       # G32 スキャンで敵が 0（自分）
                ("g05", D + "skill:e:3:0.3:foe", 0.05, D + "foe:12:0", 8, 2, "90", 12),                        # G5 ドローンが飛ぶ + G34 見つける + G6 張り付く（🔴 相手を正面に = ドローンの円錐 15°）
                ("g06", D + "skill:e:3:0.3:foe", 1.00, D + "foe:12:0", 4, 5, "90", 12),                        # G6 張り付いている間
                ("g35", D + "skill:e:3:0.3:foe|" + D + "after:1.6:killfoe", 1.55, D + "foe:12:0", 5, 2, "90", 12),   # G35 ドローンが消える（相手が倒れた）
                ("g30", D + "foeskill:alt:3:2.4", 0.05, "", 6, 5, "90", 24),   # r2: 14 m では 600 ms で画角の上へ出た = 24 m・飛び立ちから                           # G30 相手が飛んでいる間
                ("g12", D + "landplan:10", 0.05, "", 6, 5, "90", 12),   # r3: 14 m の床は 76 cm 低い段の下（低いカメラから縁に隠れた・診断の行）= 10 m                                  # G12 着地の予定（味方の器・🔴 10 m は自機の陰に入った = 20 m）
                ("g31", D + "skill:alt:3:0.25", 8.55, D + "wall:3:15", 6, 5, "90", 12),   # r2: 待つ状態の長さで猶予の時刻がずれた（下見 g2q1 = 撮る時は着地の後）= 場面の頭で飛ぶ（リグが EN を満たす = 8.33 秒で切れる）   # G31 着地を指す 5 秒（自分）: 🔴 開けた床では EN が切れるとすぐ降下 = 3 m 先に結晶の壁（高さ 5 m）= 降りてよい床でない（縁と段差 = 3 m の内に高さの差 0.6 m）。飛行の EN が自然に切れるまで飛ぶ（12 /s・離陸 = 待つ状態の頭 → 場面の頭から約 5.7 秒）= 運動の欄を書かない（網の道具 N-1）
                ]   # r2: g31b（置き直し）を外した = 次の場面で相手と味方が 230 m 先に残った
SETS["m1a"] = [sc for sc in SETS["def"] if sc[0] in ("da", "dh", "do", "dq", "dx", "zw", "zb")] + [sc for sc in SETS["crit2"] if sc[0] in ("zh", "zp", "zf", "zk", "ch")]
# 素材の回・第 2 段と第 3 段の最初の確かめ（m2a = ディフェンダー + スキル / m3a = 場）
SETS["m2a"] = [sc for sc in SETS["def"] if sc[0] in ("da", "dh", "do", "dq", "dx")] + [sc for sc in SETS["sk"] if sc[0] in ("af", "de", "df", "sq", "se", "sf", "sa", "oe", "of")]
SETS["m3a"] = [sc for sc in SETS["fd"] if sc[0] in ("ca", "cr", "sc", "ld", "ea", "rs", "br", "mo")]
SETS["first"] = SETS["probe"] + SETS["hit5"] + SETS["kill"][:6] + SETS["muzzle"][:5]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("out")
    ap.add_argument("--looks", default="old,new")
    ap.add_argument("--set", default="first")
    ap.add_argument("--only", default="")
    ap.add_argument("--frames", default="ra")
    ap.add_argument("--ready", default="--skip-content --skip-build")
    ap.add_argument("--sec", type=int, default=0)
    ap.add_argument("--dist", default="18")
    ap.add_argument("--sky", default="90")          # 空の時刻を止める秒（0 朝・90 昼・180 夕焼け・300 夜）
    ap.add_argument("--extra", default="")          # どの版にも足す命令（"|" 区切り）
    ap.add_argument("--hud", default="0")
    ap.add_argument("--prime", type=int, default=1)
    ap.add_argument("--force-attack", default="0")   # 1 = 自機が撃ち続ける（実の入力の道）
    ap.add_argument("--ue-args", default="")        # UE の起動の引数に足す（設定のファイルを渡す -XGearSettingsFile=... など。--fixed と一緒に使う）
    ap.add_argument("--fixed", type=int, default=0)   # 固定の刻み（コマ/秒）= コマ送りの連写で使う（1 フレーム = 1 / N 秒）
    a = ap.parse_args()
    scenes = []
    for s in a.set.split(","):
        scenes += SETS[s]
    if a.only:
        scenes = [sc for sc in scenes if any(sc[0].startswith(q) for q in a.only.split(","))]
    A = BASE + "|xgear.CCRole 0|xgear.CCVfxRigDistM %s" % a.dist   # 🔴 place は「待つだけ」の状態に書く（場面の状態で置き直すと、機体が 1 m 落ちている間に撃って外れた = c1 の 1 本目）
    B, states = [], ["A:x"]
    n_shots = 2 + (2 if a.prime else 0)
    if a.prime:   # 最初に 1 回 倒して起こす（c4・c5: ランの頭では敵の船体に弾が当たらず素通りした・倒して起こした後は当たった = c1〜c3）
        B.append("xgear.CCVfxDo place|xgear.CCFrameABSettleOnce 2.0"); states.append("x:wait_prime0")
        B.append("xgear.CCVfxDo killfoe|xgear.CCVfxDo killally|xgear.CCFrameABSettleOnce 0.5"); states.append("x:wait_prime1")
    prev_kill = True
    for lk in a.looks.split(","):
        lc = LOOKS[lk] + ("|" + a.extra if a.extra else "")
        for sc in scenes:
            name, cmd, t = sc[0], sc[1], sc[2]
            pre = ("|" + sc[3]) if len(sc) > 3 and sc[3] else ""   # 待つだけの状態で流す命令（壁を先に立てる など）
            nb, gap = (sc[4], sc[5]) if len(sc) > 5 else (1, 0)
            sky = "|xgear.CCSkyT %s" % sc[6] if len(sc) > 6 else ""   # その場面の空の時刻（待つ状態と場面の両方に書く = 口は残る）
            if len(sc) > 7:
                sky += "|xgear.CCVfxRigDistM %s" % sc[7]   # その場面の敵までの距離（place の前に効く = 待つ状態に書く）
            n_shots += nb + 1
            wait = 6.5 if prev_kill else 2.6
            B.append("%s%s|xgear.CCVfxDo place%s|xgear.CCFrameABSettleOnce %.1f" % (lc, sky, pre, wait)); states.append("%s:wait_%s" % (lk, name))
            prev_kill = "kill" in cmd or "foehp" in pre   # foehp = 次の本物の 1 発で倒れる
            B.append("%s%s|%s|xgear.CCFrameABSettleOnce %.2f%s" % (lc, sky, cmd, t, ("|xgear.CCFrameBurst %d|xgear.CCFrameBurstGap %d" % (nb, gap)) if nb > 1 else "")); states.append("%s:%s" % (lk, name))
    os.makedirs(a.out, exist_ok=True)
    if os.path.exists(os.path.join(a.out, "done.txt")):
        os.remove(os.path.join(a.out, "done.txt"))
    open(os.path.join(a.out, "states.txt"), "w", encoding="utf-8").write(",".join(states))
    for f in glob.glob(os.path.join(SHOTS, "frame_*.png")):
        os.remove(f)
    nfr = len(a.frames.split(":"))
    nk = sum(1 for sc in scenes if "kill" in sc[1]) * len(a.looks.split(","))
    sec = a.sec or int(70 + nfr * (len(B) * 2.6 + nk * 4.5 + 10 + n_shots * 0.25))
    extra = ("xgear.CCMatch 1, xgear.CCPreSec 1, xgear.CCMatchSec 900, xgear.CCEndgameSec 800, xgear.CCBots 0, xgear.CCHud %s, xgear.CCFrameUi %s, xgear.CCSkyT %s, xgear.CCFrameABSettle 1.0, "
             "xgear.CCFrameExtra %s, xgear.CCFrameOnly %s, xgear.CCFrameABCmdA %s, xgear.CCFrameABCmdB %s, xgear.CCRig 8" % (a.hud, a.hud, a.sky, FR, a.frames, A, "||".join(B)))
    env = dict(os.environ, MSYS_NO_PATHCONV="1", XGEAR_RUN_BY="cc")
    if a.fixed > 0:
        env.update(XGEAR_FILM="1", XGEAR_FILM_RES="1600x900", XGEAR_FILM_ARGS=("-UseFixedTimeStep -FPS=%d" % a.fixed) + ((" " + a.ue_args) if a.ue_args else ""))
        sec = int(sec * 2.5)   # 固定の刻みは実時間より遅く進む
    print("引数の長さ", len(extra))
    # 🔴 UE 5.7 の命令行の上限 = 16,384 字（Engine/Source/Runtime/Core/Public/Misc/CommandLine.h の MaxCommandLineSize）。越えると UE はログも書かずに 1 秒で抜ける
    #    （2026-12-06 技の抜けを埋める回の gapA1 = 18,239 字で枚 0。前の検査の 28,000 は Windows の上限で、UE の上限ではなかった）。ほかの引数の分を残して 15,500 字まで
    assert len(extra) < 15500, "起動の引数が長すぎる（UE の命令行の上限 16,384 字・--only で場面を分ける）: %d" % len(extra)
    cmd = ["py", "-3", os.path.join(REPO, "tools", "xgear_ready.py"), "--field", "cc", "--map", "/Game/XGear/Maps/XGear_CCK_HaloB"] + a.ready.split() + \
          ["--lookdev", "--kill", "--skip-pull", "--lookdev-sec", str(sec), "--shots", "1", "--force-attack", a.force_attack, "--exec-extra", extra]
    with open(os.path.join(a.out, "ready.txt"), "wb") as fh:
        rc = subprocess.call(cmd, stdout=fh, stderr=subprocess.STDOUT, env=env, cwd=REPO)
    n = 0
    for f in glob.glob(os.path.join(SHOTS, "frame_*.png")):
        shutil.copy(f, a.out); n += 1
    shutil.copy(r"C:\UE\XGear5\Saved\Logs\XGear5.log", os.path.join(a.out, "XGear5.log"))
    want = nfr * n_shots
    open(os.path.join(a.out, "done.txt"), "w", encoding="utf-8").write("rc=%d 枚 %d / %d（状態 %d × 框 %d）秒の枠 %d" % (rc, n, want, len(B), nfr, sec))
    print(open(os.path.join(a.out, "done.txt"), encoding="utf-8").read())
    return 0 if n == want else 1


if __name__ == "__main__":
    sys.exit(main())
