# -*- coding: utf-8 -*-
"""RI1 VFX の磨き込み: 技の見えを、試合の中で本物の技の道で出して撮る（CRIT_polish.md §4 の一覧・1 本 = 1 ジョブ）
  形 = 固定の刻み 60 コマ / 秒（-UseFixedTimeStep -FPS=60）・自機の追いカメラ・JPG を直接書く口 xgear.CCCap（_archive を通らない）。
  時刻 = 試合の時計の台本（xgear.CCRoleScriptFile の行）。コマの秒 = 技が出てからの秒（ログの規則の行で測り直して、並べた画の札に書く）。
使い方:
  vf_cap.py run <札> <空 day|night|dark> <場面,場面…> [--vfx N] [--team 1|2] [--at room|mid|red|blue] [--res 1920x1080] [--extra "命令, 命令"] [--hud 0|1] [--w 640]
         [--kind 0|1]（走行の型。0 = 止まった構図〔型 1 は無操作でも牛歩で寄って構図が変わる〕・走る場面 F7 O7 は 1 で撮る）
     … 台本を書いて走らせ、C:/xgear_tools/ri1vfx/cap/<札>/ へ枚・ログ・並べた画（<場面>.jpg）を置く（包み xgear_job.py から起こす）
  vf_cap.py sweep <札> <空> <場面 F1|F2|O2|H1…> --sets "KD=0.6 KC=0.8; X5Slab:KE=1.5; …" [--from 2.2] [--step 0.18] …
     … 1 回の技の中で材の数を次々に替えて 1 枚ずつ撮る（xgear.CCX5Set・開発の版だけ）。数の札は並べた画に書く
  vf_cap.py sheet <札> [--w 640] [--cols 4]        … 並べた画だけ作り直す
  vf_cap.py pick <札> <場面> <番号,番号…> <出す.jpg> [--crop x0,y0,x1,y1] [--w 960] [--cols 3]   … 選んだコマを大きく並べる
場面 = F1 F2 F3 F6 F7 / O1 O2 O4 / W1 W2 W3 W5 / H1 H2（中身は下の表）
"""
import glob
import io
import math
import os
import re
import shutil
import subprocess
import sys
import time

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
REPO = "C:/Users/佐藤　陸/prismfall/prismfall"
ROOT = "C:/xgear_tools/ri1vfx/cap/"
UELOG = "C:/UE/XGear5/Saved/Logs/XGear5.log"
AT = {"room": (0., -104., 0.), "mid": (0., -45., 90.), "red": (-57.4, -81.9, 55.), "blue": (57.4, 81.9, -125.)}
FT = "0.10/0.20/0.30/0.38/0.45/0.55/0.70/0.85/1.00/1.15/1.25/1.35/1.42/1.50/1.65/2.00/3.00/5.00/7.90/8.05/8.20/8.32/8.45/8.60"
FM = "0.45/1.00/1.42/1.65/3.00/5.00/7.90/8.20/8.40/8.60"
OT = "0.03/0.08/0.12/0.18/0.25/0.35/0.50/1.00/1.70/2.40/3.50/3.95/4.05/4.12/4.20/4.30/4.45"
FRT = [("xgear.CCRiVfxSkip 1", "xgear.CCRiVfxSkip 0"), ("xgear.CCRiVfxSkip 2", "xgear.CCRiVfxSkip 0"), ("xgear.CCRiVfxSkip 4", "xgear.CCRiVfxSkip 0"), ("xgear.CCRiVfxSkip 4096", "xgear.CCRiVfxSkip 0"),
       ("xgear.CCRiLook 30", "xgear.CCRiLook 31"), ("showflag.decals 0", "showflag.decals 1"), ("showflag.translucency 0", "showflag.translucency 1"), ("showflag.directlighting 0", "showflag.directlighting 1"),
       ("showflag.skylighting 0", "showflag.skylighting 1"), ("xgear.CCRiVfx 0", "xgear.CCRiVfx 15")]
FV = "1.00/1.30/1.40/1.44/1.50/1.60/1.80/2.10/2.60/2.70/3.00/4.00/6.00/8.20/8.60/9.30"
# 場面 = (長さ 秒, [(秒, 命令)…], [(名, 始める秒, 秒の一覧 か "枚数 何フレームごと")…])。{C} = 置き場
SC = {
    # 自分の場（足元）
    "F1": (10.4, [(0.0, "me"), (0.1, "xgear.CCVfxDo foe:46:9"), (0.1, "xgear.CCVfxDo ally:-14:9"), (1.0, "xgear.CCVfxDo skill:f:1:0.15")], [("F1", 1.0, FT)]),
    # 敵の場（16 m 先に縁の全体が入る）
    "F2": (10.4, [(0.0, "me"), (0.1, "xgear.CCVfxDo foe:17:0"), (0.1, "xgear.CCVfxDo ally:-14:9"), (1.0, "xgear.CCVfxDo foeskill:f:1:0.15")], [("F2", 1.0, FT)]),
    # ちらつきの測り（M7）= 続く 12 コマ・止まった自分の場（5.0 秒）と 止まった壁（2.4 秒）
    "FZ": (7.4, [(0.0, "me"), (0.1, "xgear.CCVfxDo foe:46:9"), (0.1, "xgear.CCVfxDo ally:-14:9"), (1.0, "xgear.CCVfxDo skill:f:1:0.15")], [("FZ", 6.0, "12 1")]),
    "WZ": (4.6, [(0.0, "me"), (0.1, "xgear.CCVfxDo foe:46:9"), (0.6, "xgear.CCVfxDo wall:14:6")], [("WZ", 3.0, "12 1")]),
    # 遠い
    "F3": (7.0, [(0.0, "me"), (0.1, "xgear.CCVfxDo foe:45:0"), (1.0, "xgear.CCVfxDo foeskill:f:1:0.15")], [("F3", 1.0, "0.45/1.42/1.65/5.00")]),
    # 場の中を走る（W → W + Space → 舵を振る）= 続くコマ
    "F7": (10.4, [(0.0, "me"), (0.1, "xgear.CCVfxDo foe:26:0"), (1.0, "xgear.CCVfxDo foeskill:f:1:0.15"), (2.2, "xgear.CCProtoKeys w"), (4.4, "xgear.CCProtoTurn 260 0.6"), (5.0, "xgear.CCProtoTurn -260 1.0"), (6.0, "xgear.CCProtoKeys w space"), (7.0, "xgear.CCProtoKeys")],
           [("F7", 2.4, "36 8")]),
    # 場の中に止まった自機（場の真ん中の 6 m 先 = 日の当たる側）。0.5 秒ごとに見えの部品か描画の種類を 1 つだけ切る = 見えの元を 1 回で名指す（組 = FRT の順）
    "FR": (9.4, [(0.0, "me"), (0.02, "xgear.CCVfxDo me:32:-104:0"), (0.1, "xgear.CCVfxDo foe:-6:0"), (1.0, "xgear.CCVfxDo foeskill:f:1:0.15")]
           + [(1.0 + 2.4 + 0.5 * i, q) for i, (a, z) in enumerate(FRT) for q in ((FRT[i - 1][1] if i else ""), a) if q],
           [("FR", 1.0, "/".join("%.2f" % (2.3 + 0.5 * i) for i in range(len(FRT) + 1)))]),
    # FO = 杭の群れがカメラと自機の間に立つ所に止まった自機（ディフェンダー = アームが長い・場の中心の 8 m 手前）。同じ瞬間の続きで「自機の所を薄くする」を 入 → 切 → 入 → 切 → 入。最後 = 崩れるかけらが画面と自機を塞がないか
    "FO": (9.8, [(0.0, "me"), (0.01, "xgear.CCRole 1"), (0.02, "xgear.CCVfxDo me:-8.0:102.9:0"), (0.1, "xgear.CCVfxDo foe:8.0:1.1"), (1.0, "xgear.CCVfxDo foeskill:f:1:0.15")]
           + [(5.0 + 0.6 * i, "xgear.CCRiVfxSkip %d" % (65536 if i % 2 == 0 else 0)) for i in range(4)] + [(9.7, "xgear.CCRole 0")],
           [("FO", 1.0, "1.20/1.45/1.60/2.00/3.90/4.50/5.10/5.70/6.30/7.90/8.02/8.08/8.14/8.20/8.26/8.32/8.40/8.50")]),
    # F8 = 敵の場の中の自機（受ける側・止まっている）/ F9 = 自分の場の中の敵（出した側から見た 150 と毎秒 40・9 m 先）
    "F8": (10.6, [(0.0, "me"), (0.1, "xgear.CCVfxDo foe:7:-4"), (1.0, "xgear.CCVfxDo foeskill:f:1:0.15")], [("F8", 1.0, FV)]),
    "F9": (10.6, [(0.0, "me"), (0.1, "xgear.CCVfxDo foe:9:1.5"), (1.0, "xgear.CCVfxDo skill:f:1:0.15")], [("F9", 1.0, FV)]),
    # オーラ: 自機
    "O1": (6.4, [(0.0, "me"), (0.1, "xgear.CCVfxDo foe:22:4"), (1.0, "xgear.CCVfxDo skill:e:0:0.15")], [("O1", 1.0, OT)]),
    # オーラ: 敵 12 m
    "O2": (6.4, [(0.0, "me"), (0.1, "xgear.CCVfxDo foe:12:1.5"), (1.0, "xgear.CCVfxDo foeskill:e:0:0.15")], [("O2", 1.0, OT)]),
    # オーラ: 遠い
    "O4": (5.0, [(0.0, "me"), (0.1, "xgear.CCVfxDo foe:40:0"), (1.0, "xgear.CCVfxDo foeskill:e:0:0.15")], [("O4", 1.0, "0.25/2.00/3.50")]),
    # オーラ: 走る・撃つ（続くコマ）
    "O7": (6.4, [(0.0, "me"), (0.1, "xgear.CCVfxDo foe:60:2"), (1.0, "xgear.CCVfxDo skill:e:0:0.15"), (1.1, "xgear.CCProtoKeys w lmb"), (3.0, "xgear.CCProtoTurn 300 1.0"), (4.0, "xgear.CCProtoTurn -300 1.0"), (5.4, "xgear.CCProtoKeys")], [("O7", 1.0, "30 9")]),
    # 壁: 立ち上がり（本物の Q → 0.42 秒進んで もう一度 Q で止める）→ 固まる
    "W1": (5.0, [(0.0, "me"), (0.1, "xgear.CCVfxDo foe:46:9"), (1.0, "xgear.CCVfxDo skill:q:1:0.1"), (1.42, "xgear.CCVfxDo key:q:0.1")],
           [("W1", 1.0, "0.04/0.08/0.14/0.22/0.34/0.46/0.52/0.58/0.64/0.70/0.76/0.82/0.90/1.00/1.20/1.60/2.60")]),
    # 壁: 9 m 先の壁の真ん中が割れる（弾で割れたのと同じ道）→ 寿命の終わり
    "W5": (8.6, [(0.0, "me"), (0.1, "xgear.CCVfxDo foe:46:9"), (0.6, "xgear.CCVfxDo wall:9:5.2"), (2.4, "xgear.CCVfxDo breakwall:2")],
           [("W5", 2.4, "0.00/0.03/0.05/0.07/0.10/0.13/0.17/0.22/0.30/0.40/0.55/0.75/1.00/1.60/3.30/3.42/3.46/3.50/3.55/3.62/3.72/3.86/4.05/4.30/4.60")]),
    # 壁: 寿命の終わりの前後を 1 コマずつ（消える瞬間の抜けを見る）
    "W6": (6.4, [(0.0, "me"), (0.1, "xgear.CCVfxDo foe:46:9"), (0.6, "xgear.CCVfxDo wall:9:3")], [("W6", 3.5, "40 1")]),
    # 壁: 続く姿（敵の壁・もう一度 Q で 16 m 先に止める）
    # W7 = 弾で割れる瞬間を 1 コマずつ（真ん中の節）/ W8 = 敵の壁を近く（約 10 m）から撃つ = 当たりの波紋
    "W7": (6.0, [(0.0, "me"), (0.1, "xgear.CCVfxDo foe:46:9"), (0.6, "xgear.CCVfxDo wall:9:30"), (3.55, "xgear.CCVfxDo breakwall:2")], [("W7", 3.5, "24 1")]),
    "W8": (6.4, [(0.0, "me"), (0.1, "xgear.CCRole 0"), (0.1, "xgear.CCVfxDo foe:14:0"), (1.0, "xgear.CCVfxDo foeskill:q:1:0.1"), (1.25, "xgear.CCVfxDo foeskill:q:1:0.1"), (3.0, "xgear.CCProtoKeys lmb"), (5.4, "xgear.CCProtoKeys")], [("W8", 2.98, "40 2")]),
    # W9 = 自分の壁を走って抜ける（味方は通れる）= 壁がカメラと自機の間に入る間に、自機と画面が塞がらないか（続くコマ）
    "W9": (6.4, [(0.0, "me"), (0.1, "xgear.CCVfxDo foe:30:3"), (0.6, "xgear.CCVfxDo wall:7:5.2"), (2.0, "xgear.CCProtoKeys w"), (3.8, "xgear.CCProtoKeys")], [("W9", 2.2, "24 4")]),
    # WA = 壁に鼻先が付くまで寄ってから、その壁が割れる（至近距離で破片が画面を塞がないか・続くコマ）
    "WA": (7.4, [(0.0, "me"), (0.1, "xgear.CCVfxDo foe:30:3"), (0.6, "xgear.CCVfxDo wall:7:5.8"), (2.0, "xgear.CCProtoKeys w"), (3.4, "xgear.CCProtoKeys"), (3.6, "xgear.CCVfxDo breakwall:2")], [("WA", 3.56, "18 2"), ("WAe", 6.3, "14 3")]),
    "W2": (9.0, [(0.0, "me"), (0.1, "xgear.CCVfxDo foe:22:2"), (0.6, "xgear.CCVfxDo wall:14:6")], [("W2", 0.6, "0.10/0.40/0.90/2.40/4.00")]),
    # 壁: 敵の壁を撃つ（続くコマ）
    "W3": (11.4, [(0.0, "me"), (0.1, "xgear.CCRole 0"), (0.1, "xgear.CCVfxDo foe:24:0"), (1.0, "xgear.CCVfxDo foeskill:q:1:0.1"), (1.38, "xgear.CCVfxDo foeskill:q:1:0.1"), (3.0, "xgear.CCProtoKeys lmb"), (9.6, "xgear.CCProtoKeys")], [("W3", 2.98, "60 5")]),
    # 🔴 網の監査（VFX の磨き込み 1 巡目）の証拠。
    # G1 = 遮蔽の裏の敵（hide:foe）× 自分の場の杭。門（xgear.CCVfxFoeLos）を 入 → 切 → 入 → 切 → 入、最後に敵を自機の後ろ 40 m へ（= 敵が居ない時の姿）。同じ止まった杭で比べる
    "G1": (10.4, [(0.0, "me"), (0.05, "xgear.CCVfxDo ally:-14:9"), (0.6, "xgear.CCVfxDo hide:foe"), (1.0, "xgear.CCVfxDo skill:f:1:0.15"), (3.9, "xgear.CCVfxFoeLos 0"), (4.7, "xgear.CCVfxFoeLos 1"), (5.5, "xgear.CCVfxFoeLos 0"), (6.3, "xgear.CCVfxFoeLos 1"), (7.1, "xgear.CCVfxDo foe:-40:0")],
           [("G1", 1.0, "2.80/3.60/4.40/5.20/6.00/6.80")]),
    # G2 = 見えている敵（杭の後ろ・17 m）= 穴は残る（杭が敵を隠さない）。最後に敵を後ろへ
    "G2": (10.4, [(0.0, "me"), (0.05, "xgear.CCVfxDo ally:-14:9"), (0.1, "xgear.CCVfxDo foe:20:3"), (1.0, "xgear.CCVfxDo skill:f:1:0.15"), (4.7, "xgear.CCVfxDo foe:-40:0")], [("G2", 1.0, "2.80/3.40/4.50/5.00")]),
    # 影分身の霜（「@131072」= 直す前の作り = 陰性対照）。J2 = 自分の場の中の味方のジャマーが Q を押す・霜が伸び切った後（味方は遅くなるがダメージは受けない = 分身が割れずに残る・本物は開けた所）
    # J4 = 霜が伸びる途中で Q（影分身の再使用 12 秒 = J2 のすぐ後ろに並べると使えない。J5 が「伸びる途中」を兼ねる）/ J3 = 場を出た敵のジャマーが、旗の切れた直後（霜が砕けている間）に Q / J5 = 場を出た敵のジャマーが Q → 右クリックの透明 0.45 秒 → 解ける
    "J2": (12.4, [(0.0, "me"), (0.05, "xgear.CCVfxDo foe:46:9"), (0.05, "xgear.CCVfxDo ally:-20:0"), (0.10, "xgear.CCVfxDo allyskill:e:4:0.05"), (1.0, "xgear.CCVfxDo skill:f:1:0.15"), (2.7, "xgear.CCVfxDo ally:9:-5"), (4.3, "xgear.CCVfxDo allyskill:q:4:0.10")], [("J2", 4.3, "0.05/0.10/0.15/0.20/0.30/0.40/0.60/0.90")]),
    "J4": (12.4, [(0.0, "me"), (0.05, "xgear.CCVfxDo foe:46:9"), (0.05, "xgear.CCVfxDo ally:-20:0"), (0.10, "xgear.CCVfxDo allyskill:e:4:0.05"), (1.0, "xgear.CCVfxDo skill:f:1:0.15"), (2.7, "xgear.CCVfxDo ally:9:-5"), (3.0, "xgear.CCVfxDo allyskill:q:4:0.10")], [("J4", 3.0, "0.05/0.10/0.15/0.20/0.30/0.40/0.60/0.90")]),
    "J3": (12.4, [(0.0, "me"), (0.02, "xgear.CCVfxDo ally:-20:6"), (0.05, "xgear.CCVfxDo foe:60:0"), (0.10, "xgear.CCVfxDo foeskill:e:4:0.05"), (1.0, "xgear.CCVfxDo skill:f:1:0.15"), (2.7, "xgear.CCVfxDo foe:10:-5"), (4.0, "xgear.CCVfxDo foe:18:-7"), (6.02, "xgear.CCVfxDo foeskill:q:4:0.10")], [("J3", 5.9, "0.10/0.15/0.20/0.25/0.30/0.40/0.50/0.70/0.90")]),
    "J5": (12.4, [(0.0, "me"), (0.02, "xgear.CCVfxDo ally:-20:6"), (0.05, "xgear.CCVfxDo foe:60:0"), (0.10, "xgear.CCVfxDo foeskill:e:4:0.05"), (1.0, "xgear.CCVfxDo skill:f:1:0.15"), (2.7, "xgear.CCVfxDo foe:10:-5"), (4.0, "xgear.CCVfxDo foe:18:-7"), (4.5, "xgear.CCVfxDo foeskill:q:4:0.10"), (4.8, "xgear.CCVfxDo foeskill:alt:4:0.45")], [("J5", 4.5, "0.15/0.25/0.50/0.70/0.76/0.82/0.88/0.95/1.05/1.20/1.35")]),
    # 回復の弾: 撃つ側（味方 16 m・少し右）
    "H1": (4.6, [(0.0, "me"), (0.1, "xgear.CCVfxDo ally:17:1.5"), (0.1, "xgear.CCVfxDo foe:46:-9"), (1.0, "xgear.CCVfxDo skill:q:2:0.45")], [("H1", 1.0, "0.20/0.42/0.50/0.55/0.62/0.70/0.80/0.90/1.00/1.10/1.18/1.25/1.30/1.36/1.42/1.50/1.60/1.75/1.95/2.20/2.45")]),
    # 回復の弾: 受ける側（味方のサポートが 16 m 先から自機へ）
    "H2": (4.6, [(0.0, "me"), (0.1, "xgear.CCVfxDo ally:17:1.5"), (0.1, "xgear.CCVfxDo foe:46:-9"), (1.0, "xgear.CCVfxDo allyskill:q:2:0.45")], [("H2", 1.0, "0.42/0.55/0.70/0.85/1.00/1.10/1.18/1.25/1.30/1.36/1.42/1.50/1.60/1.75/1.95/2.20/2.45")]),
}
# ほかの技（最後の「弱い順の一覧」のための撮り・直しはしない）: K<役 0〜4><技 Q E F A〔右クリック〕>。中身 = (押す秒, 敵 前:右, 味方 前:右, 撮る秒)
KT = "0.10/0.25/0.45/0.80/1.50/2.50"
for _k, (_h, _f, _a, _t) in {
    "K0Q": (0.1, "16:2", "-14:9", "0.05/0.12/0.20/0.30/0.45/0.80"), "K0E": (0.15, "16:2", "-14:9", KT), "K0F": (0.15, "9:4", "-6:5", "0.05/0.15/0.30/0.50/0.90/2.00"),
    "K1E": (0.15, "20:3", "4:3", KT), "K1F": (0.15, "10:4", "-14:9", KT), "K1A": (2.6, "20:3", "-14:9", KT),
    "K2Q": (0.15, "46:9", "10:3", KT), "K2A": (2.6, "46:9", "12:3", KT), "K2E": (2.6, "13:0.5", "-14:9", KT), "K2F": (0.15, "46:9", "7:4", KT),
    "K3A": (0.15, "30:4", "-14:9", "0.20/0.60/1.00/1.60/2.40/3.20"), "K3Q": (0.15, "26:6", "-14:9", KT), "K3E": (0.15, "26:3", "-14:9", "0.10/0.40/0.80/1.20/2.00/3.00"), "K3F": (0.6, "24:0", "-14:9", "0.40/0.90/1.60/2.10/2.30/2.80"),
    "K4A": (2.6, "20:3", "-14:9", KT), "K4Q": (0.15, "20:3", "-14:9", KT), "K4E": (0.15, "10:3", "-14:9", KT), "K4F": (0.15, "20:3", "-14:9", KT)}.items():
    SC[_k] = (4.6, [(0.0, "me"), (0.1, "xgear.CCVfxDo foe:" + _f), (0.1, "xgear.CCVfxDo ally:" + _a), (1.0, "xgear.CCVfxDo skill:%s:%s:%g" % ("alt" if _k[2] == "A" else _k[2].lower(), _k[1], _h))], [(_k, 1.0, _t)])
SKY = {"day": "xgear.CCSkyT 90", "night": "xgear.CCSkyT 330, xgear.CCNightT 300", "dark": "xgear.CCDarkNow 2"}
RULE = {"F": r"\[CC-RI\] t=([\d.]+) スローフィールド XGear", "O": r"\[CC-RI\] t=([\d.]+) オーバードライブ XGear\S+（", "H": r"\[CC-RI\] t=([\d.]+) 回復の弾 XGear"}


def opt(name, dv=None):
    return sys.argv[sys.argv.index(name) + 1] if name in sys.argv else dv


# 続けて撮る時に空ける間（秒）: 敵の E = オーバードライブ 4 + 過熱 1.5 + 再使用 10 / 敵・味方の Q の壁 = 立っている間
GAP = [("foeskill:e", ("foeskill:e",), 16.5), ("W5", ("foeskill:q", "skill:q:1", "wall:"), 13.0), ("W7", ("foeskill:q", "skill:q:1", "wall:"), 13.0), ("W8", ("wall:", "skill:q:1"), 13.0)]


def build(tag, scenes, at):
    d = ROOT + tag + "/"
    x, y, yaw = AT[at]
    rows, t = [], 2.0
    for s in scenes:
        s, sk = (s.split("@") + [""])[:2]                              # 「F7@8」= その場面だけ見えの部品を抜く（xgear.CCRiVfxSkip の数・「x」= 場を出さない）= 元の名指し用
        dur, cmds, caps = SC[s]
        if sk == "x":
            cmds = [c for c in cmds if "skill:" not in c[1]]
        elif sk == "h":                                                # 機体の前照灯を消す（白い照りが灯のせいかの名指し用）
            cmds = [(0.0, "xgear.CCHeadMul 0"), (0.05, "xgear.CCTeamColor 1"), (0.10, "xgear.CCTeamColor " + opt("--team", "2"))] + cmds + [(dur - 0.02, "xgear.CCHeadMul 1")]
        elif sk:
            cmds = [(0.0, "xgear.CCRiVfxSkip " + sk)] + cmds + [(dur - 0.02, "xgear.CCRiVfxSkip 0")]
        caps = [(n + ("_s" + sk if sk else ""), dt, sp) for n, dt, sp in caps]
        for key, prev, sec in GAP:
            if key == s or any(key in c[1] for c in cmds):
                last = [q[0] for q in rows if any(p in q[1] for p in prev)]
                if last:
                    t = max(t, max(last) + sec)
        for dt, c in cmds:
            k = 7.0 if c == "meW" else 0.0; a = math.radians(yaw)      # meW = 右へ 7 m
            rows.append((t + dt, "xgear.CCVfxDo me:%g:%g:%g" % (x - math.sin(a) * k, y + math.cos(a) * k, yaw) if c in ("me", "meW") else c))
        for nm, dt, spec in caps:
            n, ev = (spec.split() + ["1"])[:2]
            rows.append((t + dt - 0.001, "xgear.CCCap %s%s %s %s %s" % (d, nm, n, ev, opt("--hud", "1"))))
        t += dur
    rows.append((t, "xgear.CCCapQuit %.2f" % (t + 0.2)))
    if t > 297.0:      # 台本は終盤の始まり（300 秒）で流れなくなる = 最後の場面と終わりの命令が落ちて UE が残る（2026-12-29 の r3o_n）
        raise SystemExit("❌ 場面の合計 %.0f 秒 = 終盤の始まり（300 秒）を越える。2 回に分けて撮る" % t)
    rows.sort(key=lambda r: r[0])
    io.open(d + "script.txt", "w", encoding="utf-8", newline="\n").write("\n".join("%.3f %s" % r for r in rows) + "\n")
    return t


def sweep():
    """場面の台本はそのまま・撮りだけを「組を替えて 1 枚」の並びに替える"""
    nm = sys.argv[4]
    dur, cmds, caps = SC[nm]
    sets = [q.split() for q in opt("--sets").split(";") if q.strip()]
    f, st = float(opt("--from", "2.2")), float(opt("--step", "0.18"))
    t0 = caps[0][1]
    cm = list(cmds)
    for i, q in enumerate(sets):
        a = t0 + f + st * i
        cm.append((a - st + 0.02, "xgear.CCX5Set clear"))
        for kv in q:
            if "=" in kv:      # 「-」= 何も替えない（既定の数）
                cm.append((a - st + 0.04, "xgear.CCX5Set %s %s" % tuple(kv.split("=", 1))))
    SC[nm] = (dur, cm, [(nm, t0, "/".join("%.3f" % (f + st * i) for i in range(len(sets))))])
    if f + st * len(sets) > dur - t0:
        raise SystemExit("🔴 組が多すぎる（場面 %s は %.1f 秒まで）" % (nm, dur - t0))
    d = ROOT + sys.argv[2] + "/"
    rc = run()
    io.open(d + "sets.txt", "w", encoding="utf-8").write("\n".join(" ".join(q) for q in sets) + "\n")
    sheet(sys.argv[2])
    return rc


def run():
    tag, sky, scenes = sys.argv[2], sys.argv[3], sys.argv[4].split(",")
    d = ROOT + tag + "/"
    if os.path.isdir(d):
        raise SystemExit("🔴 札 %s は在る（前の枚を上書きしない）" % tag)
    os.makedirs(d)
    end = build(tag, scenes, opt("--at", "room"))
    ex = ["xgear.CCMatch 1", "xgear.CCPreSec 3", "xgear.CCBots 0", "xgear.CCMatchSec 400", "xgear.CCShotEvery 0", "xgear.CCShotEvent 0", "DisableAllScreenMessages", "xgear.CCMoveKind %s" % opt("--kind", "0"), "xgear.CCIdleFwd 0", "xgear.CCRi 7",
          "xgear.CCRole 0", "xgear.CCTeamColor %s" % opt("--team", "2"), SKY[sky], "xgear.CCRiVfx %s" % opt("--vfx", "15")]
    if opt("--extra"):
        ex += [c.strip() for c in opt("--extra").split(",")]
    ex.append("xgear.CCRoleScriptFile " + d + "script.txt")
    env = dict(os.environ, XGEAR_FILM="1", XGEAR_FILM_RES=opt("--res", "1920x1080"), XGEAR_FILM_ARGS="-UseFixedTimeStep -FPS=60", MSYS_NO_PATHCONV="1", XGEAR_RUN_BY="cc")
    cmd = ["py", "-3", REPO + "/tools/xgear_ready.py", "--field", "cc", "--map", "/Game/XGear/Maps/XGear_CCK_HaloB", "--skip-content", "--skip-build", "--skip-pull", "--lookdev", "--kill",
           "--lookdev-sec", str(int(90 + end * 2.5)), "--shots", "0", "--force-attack", "0", "--exec-extra", ", ".join(ex)]
    io.open(d + "exec.txt", "w", encoding="utf-8").write(" ".join(sys.argv[2:]) + "\n" + ", ".join(ex) + "\n")
    t0 = time.time()
    with open(d + "ready.txt", "w", encoding="utf-8") as fh:
        rc = subprocess.run(cmd, cwd=REPO, env=env, stdout=fh, stderr=subprocess.STDOUT).returncode
    shutil.copy2(UELOG, d + "ue.log")
    log = io.open(d + "ue.log", encoding="utf-8", errors="replace").read()
    cap = [ln.split("LogTemp: Warning: ", 1)[-1] for ln in log.splitlines() if "[CC-CAP]" in ln]
    js = glob.glob(d + "*.jpg")
    ok = rc == 0 and any("全部 済み" in c for c in cap) and not any("🔴" in c for c in cap) and "=== Critical error:" not in log
    print("[VF-CAP] %s: rc %d・%.0f 秒・枚 %d（%.0f MB）・%s" % (tag, rc, time.time() - t0, len(js), sum(os.path.getsize(p) for p in js) / 1e6, "✅" if ok else "🔴 " + " / ".join(cap[-3:])[:300]))
    sheet(tag)
    return 0 if ok else 1


def rows_of(tag, nm):
    """その場面の (枚の道, 技が出てからの秒)。技の始まり = ログの規則の行（無ければ台本の始めた秒）"""
    d = ROOT + tag + "/"
    log = io.open(d + "ue.log", encoding="utf-8", errors="replace").read()
    m = re.search(r"\[CC-CAP\] 始め %s: .*?試合 ([\d.]+) 秒" % re.escape(d + nm), log)
    t0 = float(m.group(1)) if m else 0.0
    if nm[0] in RULE:
        c = [float(v) for v in re.findall(RULE[nm[0]], log) if float(v) >= t0 - 0.30]
        if c:
            t0 = min(c)
    out = []
    for ln in io.open(d + nm + ".txt", encoding="utf-8", errors="replace"):
        p = ln.split()
        out.append(("%s%s_%04d.jpg" % (d, nm, int(p[0])), float(p[1]) - t0))
    return out


def label(tag, nm, i, a):
    f = ROOT + tag + "/sets.txt"
    if os.path.exists(f):
        L = io.open(f, encoding="utf-8").read().splitlines()
        return "%d) %s" % (i, L[i] if i < len(L) else "?")
    return "%s %s %.2f 秒" % (tag, nm, a)


def tile(items, out, cols, w, crop=None):
    from PIL import Image, ImageDraw, ImageFont
    try:
        ft = ImageFont.truetype("C:/Windows/Fonts/meiryo.ttc", max(12, w // 42))
    except OSError:
        ft = ImageFont.load_default()
    ims = []
    for p, lab in items:
        a = Image.open(p).convert("RGB")
        if crop:
            W, H = a.size
            a = a.crop((int(crop[0] * W), int(crop[1] * H), int(crop[2] * W), int(crop[3] * H)))
        h = round(a.size[1] * w / a.size[0])
        ims.append((a.resize((w, h), Image.LANCZOS), lab))
    h = ims[0][0].size[1]
    R = (len(ims) + cols - 1) // cols
    S = Image.new("RGB", (cols * w, R * h))
    dr = ImageDraw.Draw(S)
    for i, (a, lab) in enumerate(ims):
        x, y = (i % cols) * w, (i // cols) * h
        S.paste(a, (x, y))
        dr.text((x + 5, y + 3), lab, fill=(255, 255, 0), font=ft, stroke_width=2, stroke_fill=(0, 0, 0))
    S.save(out, quality=90)


def sheet(tag):
    d = ROOT + tag + "/"
    for f in sorted(glob.glob(d + "*.txt")):
        nm = os.path.basename(f)[:-4]
        if nm in ("script", "exec", "ready", "sets"):
            continue
        it = [(p, label(tag, nm, i, a)) for i, (p, a) in enumerate(rows_of(tag, nm)) if os.path.exists(p)]
        if it:
            tile(it, d + "s_" + nm + ".jpg", int(opt("--cols", "4")), int(opt("--w", "640")))
            print("  並べた画 %ss_%s.jpg（%d 枚）" % (d, nm, len(it)))


def pick():
    tag, nm, idx, out = sys.argv[2:6]
    it = rows_of(tag, nm)
    sel = [(it[int(i)][0], label(tag, nm, int(i), it[int(i)][1])) for i in idx.split(",")]
    c = opt("--crop")
    tile(sel, out, int(opt("--cols", "3")), int(opt("--w", "960")), tuple(float(v) for v in c.split(",")) if c else None)
    print(out)


if __name__ == "__main__":
    k = sys.argv[1] if len(sys.argv) > 1 else ""
    if k == "run":
        sys.exit(run())
    elif k == "sweep":
        sys.exit(sweep())
    elif k == "sheet":
        sheet(sys.argv[2])
    elif k == "pick":
        pick()
    else:
        print(__doc__)
