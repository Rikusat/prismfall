# -*- coding: utf-8 -*-
"""C-4H 段 7（設計の役）: 見せる枚の框の案（撮るのは実装役）を、盤面の座標で書き出す（配置ファイルの frame の行と同じ並び = 貼れる形・赤の側 R は y の鏡映）。
   ① 上から（全体図 = 既存の top / 中州の寄り = 新）② 外環からの遠景（既存の v3・osw + 新 = 南の外環から中州 2 つとコア）
   ③ 中州の近景（機体の目の高さ・台座の脇に止めた機体 = 樹へ向く / 樹に背を向ける〔カメラが台座の上 = 結晶に入るかの框〕/ 樹へ向いて上を見る）
   ④ 参照と同じ向き（樹の軸から 1.8 H・目の高さ・入口の軸から 25° ずらす = 中州の遮蔽〔入口の軸の上 13 m〕を避ける・段ごと）
   frame の行 = frame | 名前 | chase | 機体の x | y | 床 z | 向き° | 上下° | 画角° / frame | 名前 | aerial | カメラの x | y | z | 向き° | 上下° | 画角° [| 正射影の幅 m]
   py -3 -X utf8 frames7.py <board dir> <trees dir> <出力の頭>"""
import json
import math
import os
import sys

bdir, tdir, outp = sys.argv[1], sys.argv[2], sys.argv[3]
meta = json.load(open(os.path.join(bdir, "board.json"), encoding="utf-8"))
tinfo = json.load(open(os.path.join(tdir, "trees.json"), encoding="utf-8"))
iso = {i["name"].split("_", 1)[1]: i for i in meta["isles"]}
sw = iso["SW"]
cx, cy = sw["x"], sw["y"]
hd = sw["entry_heading"]                    # 入口 → 中州の向き（南西 = 北向き 88.6°）
back = (hd + 180.0) % 360.0                 # 中心から入口の側
ZP = meta["Z_PLAZA"]
P = meta["P"]
covers = []
for da in (0.0, 120.0, -120.0):
    a = math.radians(back + da)
    covers.append((cx + P["isl_cov_d"] * math.cos(a), cy + P["isl_cov_d"] * math.sin(a), (back + da + 90.0) % 360.0))
L = []
rows = []


def seg_hits_cover(x0, y0, z0, x1, y1, z1):
    """線（3D）が遮蔽の箱（6 × 2 × 1.8 m・床 ZP から）に当たるか（20 cm おきに見る）"""
    n = int(math.hypot(x1 - x0, y1 - y0) / 0.2) + 1
    for k in range(n + 1):
        t = k / n
        x, y, z = x0 + (x1 - x0) * t, y0 + (y1 - y0) * t, z0 + (z1 - z0) * t
        if z > ZP + 1.8:
            continue
        for (bx, by, yaw) in covers:
            c, s = math.cos(math.radians(yaw)), math.sin(math.radians(yaw))
            u = (x - bx) * c + (y - by) * s
            v = -(x - bx) * s + (y - by) * c
            if abs(u) <= 3.0 and abs(v) <= 1.0:
                return True
    return False


def add(name, kind, x, y, z, yaw, pitch, fov, note, ortho=None):
    rows.append((name, kind, x, y, z, yaw, pitch, fov, ortho, note))
    rows.append((name + "R", kind, x, -y, z, -yaw, pitch, fov, ortho, note + "（赤の側 = y の鏡映）"))


# ① 上から: 中州の寄り（正射影 70 m）
add("p_st_top", "aerial", cx, cy, 160.0, 90.0, -90.0, 60.0, "① 中州の寄り（上から・正射影の幅 70 m）= 樹の冠と襟と制圧の環 r 18", ortho=70.0)
# ② 外環からの遠景: 南の外環（r 212・方位 262°）の機体 → 中州 2 つとコアが入る向き
ax_, ay_ = 212.0 * math.cos(math.radians(262.0)), 212.0 * math.sin(math.radians(262.0))
b_sw = math.degrees(math.atan2(cy - ay_, cx - ax_))
b_nw = math.degrees(math.atan2(-cy - ay_, cx - ax_))
b_core = math.degrees(math.atan2(0.0 - ay_, 0.0 - ax_))
yaw_far = 0.5 * (max(b_sw, b_nw, b_core) + min(b_sw, b_nw, b_core))
L.append("[FRAMES7] ② の向き: 機体 (%.1f, %.1f) から 南西の中州 %.1f°・北西の中州 %.1f°・コア %.1f° → 向き %.1f°（幅 ±%.1f° < 画角の半分 44°）" % (
    ax_, ay_, b_sw, b_nw, b_core, yaw_far, 0.5 * (max(b_sw, b_nw, b_core) - min(b_sw, b_nw, b_core))))
add("p_st_far", "chase", ax_, ay_, 0.05, yaw_far, -8.0, 88.0, "② 南の外環（r 212・262°）→ 南西の中州（近い）・北西の中州（遠い）・コア")
# ③ 中州の近景（OPERATOR の追いカメラ = 4.80 m・注視点は床 + 1.23 m）
ux, uy = math.cos(math.radians(hd)), math.sin(math.radians(hd))
mr = 2.772 + 1.60 + 0.60
mx, my = cx - ux * mr, cy - uy * mr
add("p_st_near", "chase", mx, my, ZP, hd, -8.0, 88.0, "③ 台座の脇（台座の面 + 0.6 m）に止めた機体 → 樹（入口の側から）")
add("p_st_back", "chase", mx, my, ZP, back, -8.0, 88.0, "③ 同じ所で樹に背を向けた機体 = 🔴 カメラが台座の上（樹の束の中に入るかの框）")
add("p_st_up", "chase", mx, my, ZP, hd, 20.0, 88.0, "③ 同じ所で樹へ向いて上を見る（照準 +20° = 腕は +2° で止まりカメラだけ上を向く）")
# ④ 参照と同じ向き（段ごと）
for t in sorted(int(k) for k in tinfo["tiers"]):
    H = float(tinfo["tiers"][str(t)])
    D = 1.8 * H
    for off in (25.0, 35.0, 45.0):
        a = math.radians(back + off)
        x, y = cx + D * math.cos(a), cy + D * math.sin(a)
        z = ZP + 1.9
        if not seg_hits_cover(x, y, z, cx, cy, ZP + 1.2 + 0.3):
            break
    yaw = math.degrees(math.atan2(cy - y, cx - x)) % 360.0
    pitch = 0.0      # 参照のように水平（1.8 H・画角 88° で樹の先が框の上端の少し内 = sig_pixel.py で H 368 px ≈ 参照 371 px）
    add("p_st_ref_T%d" % t, "aerial", x, y, z, yaw, pitch, 88.0,
        "④ 参照と同じ向き（段 %d・H %.0f m）: 樹の軸から 1.8 H = %.1f m・目の高さ 1.9 m・水平・入口の軸から %.0f° ずらす（遮蔽を避ける）・台座の根元まで見通す %s" % (
            t, H, D, off, "✅" if not seg_hits_cover(x, y, z, cx, cy, ZP + 1.2 + 0.3) else "🔴 遮蔽に当たる"))
L.append("[FRAMES7] 見せる枚の框の案（撮るのは実装役）。frame の行（配置ファイルと同じ並び）・赤の側 R = y の鏡映。既存の框で使う物 = top（全体図）・v3（斜めの全体）・osw / oswR（外環の南西 → コア）・p_isle_ent / p_isle_in（入口 → 中州）")
for (name, kind, x, y, z, yaw, pitch, fov, ortho, note) in rows:
    s = "frame | %s | %s | %.2f | %.2f | %.2f | %.1f | %.1f | %.1f" % (name, kind, x, y, z, ((yaw + 180.0) % 360.0) - 180.0 if name.endswith("R") else yaw, pitch, fov)
    if ortho:
        s += " | %.1f" % ortho
    L.append(s + "    # " + note)
print("\n".join(L))
open(outp + ".txt", "w", encoding="utf-8").write("\n".join(L) + "\n")
