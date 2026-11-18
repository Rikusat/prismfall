# -*- coding: utf-8 -*-
"""C-4H 段 7（設計の役）: 樹の段ごとの見え方を、設計の盤面の写し（board_snap.py）+ 樹（tree_try.py）から自前で描く（Blender・UE を使わない）。
   画家の方法（三角形を遠い順に塗る）+ 太陽（西・仰角 32°）の Lambert。質感は製品の見えではない = 形・大きさ・配置を読む絵。
   🔴 出力は scratch だけ（追跡ファイルに画素を入れない）。
   py -3 -X utf8 views7.py <board dir> <trees dir> <出力 dir> [<框の名前,…>]"""
import json
import math
import os
import sys

import numpy as np
from PIL import Image, ImageDraw

bdir, tdir, odir = sys.argv[1], sys.argv[2], sys.argv[3]
only = set(sys.argv[4].split(",")) if len(sys.argv) > 4 and sys.argv[4] else None
os.makedirs(odir, exist_ok=True)
BZ = np.load(os.path.join(bdir, "board.npz"))
TZ = np.load(os.path.join(tdir, "trees.npz"))
meta = json.load(open(os.path.join(bdir, "board.json"), encoding="utf-8"))
tinfo = json.load(open(os.path.join(tdir, "trees.json"), encoding="utf-8"))
SKIP = {"CLOUD", "RIDGE1", "RIDGE2", "RIDGE3", "WATER", "PX_GROUND_WATER", "PH_RELIC", "PXA_MIST_MIST", "PX_RIM_ROCK_ROCK"}
COL = {"CRYSTAL": (150, 110, 215), "PXD_PYLON_CRYSTAL": (150, 110, 215), "PXD_RIM_GATE_CRYSTAL": (150, 110, 215), "CORE": (215, 220, 235),
       "PLAZA": (120, 115, 135), "ROAD": (105, 100, 120), "ARENA": (95, 95, 115), "BASE_A": (60, 90, 170), "BASE_B": (170, 60, 90),
       "GLOW_W": (240, 240, 250), "GLOW_A": (90, 150, 255), "GLOW_B": (255, 90, 120), "MARK": (235, 235, 245), "MARK2": (235, 235, 245), "ZONE": (225, 225, 240),
       "PIER": (95, 92, 108), "CLIFF": (70, 66, 82), "PX_GROUND_CLIFF": (70, 66, 82), "PX_GROUND_GRASS": (78, 74, 92), "KERB": (130, 126, 145),
       "PH_SOLID": (150, 140, 160), "PH_STONE": (150, 140, 160)}
TREE_COL = (175, 215, 250)
COLLAR_COL = (255, 245, 170)
SUN = np.array([-math.cos(math.radians(32.0)), 0.0, math.sin(math.radians(32.0))])     # 面 → 太陽（太陽は西 = −x）


def scene(tier):
    """段 tier の盤面（0 = 樹なし = 前の見え: 前の光の環 ISL_*_MARK が在る）。戻り = [(P (n,3), I (m,3), 色, 名前)]"""
    out = []
    for k in BZ.files:
        if not k.startswith("I_"):
            continue
        c = k[2:]
        if c in SKIP or c.startswith("PX_HALO") and False:
            continue
        if tier > 0 and c in ("ISL_SW_MARK", "ISL_NW_MARK"):
            continue          # CCK_SUBTREE_0 = 樹を出す間は前の光の環を隠す
        if c.startswith(("ISL_",)) and c.endswith("_ZONE"):
            col = (225, 225, 240)
        elif c.startswith("ISL_"):
            col = COLLAR_COL
        elif c.startswith("BR_"):
            col = (140, 132, 150) if c.endswith("LEAF") else (70, 75, 90)
        else:
            col = COL.get(c, (110, 106, 125))
        out.append((BZ["P_" + c].astype(np.float64), BZ["I_" + c], col, c))
    if tier > 0:
        for isle in ("SW", "NW"):
            for c, col in (("SUBTREE_%s_T%d" % (isle, tier), TREE_COL), ("ISL_%s_MARK_T%d" % (isle, tier), COLLAR_COL)):
                if "I_" + c in TZ.files:
                    out.append((TZ["P_" + c].astype(np.float64), TZ["I_" + c], col, c))
    return out


def cam_basis(yaw_deg, pitch_deg):
    y, p = math.radians(yaw_deg), math.radians(pitch_deg)
    f = np.array([math.cos(p) * math.cos(y), math.cos(p) * math.sin(y), math.sin(p)])
    r = np.array([math.sin(y), -math.cos(y), 0.0])
    u = np.cross(r, f)
    return f, r, u


def render(objs, cam, W=1600, Hh=900, bg=(28, 26, 44), sky=True):
    """cam = {"pos", "yaw", "pitch", "fov"}（透視）か {"ortho_top": (cx, cy, half)}（上から）。戻り = PIL の画"""
    img = Image.new("RGB", (W, Hh), bg)
    d = ImageDraw.Draw(img)
    if sky and "pos" in cam:
        # 地平の上 = 明るい空（形の読みのため・製品の空ではない）
        f, r, u = cam_basis(cam["yaw"], cam["pitch"])
        fx = (W / 2) / math.tan(math.radians(cam["fov"] / 2))
        yh = Hh / 2 - fx * math.tan(math.radians(-cam["pitch"])) * -1
        yh = Hh / 2 + fx * math.tan(math.radians(cam["pitch"]))
        d.rectangle([0, 0, W, max(0, min(Hh, yh))], fill=(70, 66, 110))
    tris = []
    for P, I, col, name in objs:
        A, B, C = P[I[:, 0]], P[I[:, 1]], P[I[:, 2]]
        n = np.cross(B - A, C - A)
        ln = np.linalg.norm(n, axis=1)
        ok = ln > 1e-12
        n[ok] /= ln[ok, None]
        sh = 0.40 + 0.60 * np.clip(n @ SUN, 0.0, 1.0)
        if "ortho_top" in cam:
            cx, cy, half = cam["ortho_top"]
            sc = (min(W, Hh) / 2) / half

            def to2(Q):
                return np.stack([W / 2 + (Q[:, 0] - cx) * sc, Hh / 2 - (Q[:, 1] - cy) * sc], 1)
            a2, b2, c2 = to2(A), to2(B), to2(C)
            depth = -(A[:, 2] + B[:, 2] + C[:, 2]) / 3.0
            vis = ok
        else:
            f, r, u = cam_basis(cam["yaw"], cam["pitch"])
            pos = np.asarray(cam["pos"], np.float64)
            fx = (W / 2) / math.tan(math.radians(cam["fov"] / 2))

            def to2(Q):
                v = Q - pos[None, :]
                z = v @ f
                return np.stack([W / 2 + fx * (v @ r) / np.maximum(z, 1e-3), Hh / 2 - fx * (v @ u) / np.maximum(z, 1e-3)], 1), z
            (a2, za), (b2, zb), (c2, zc) = to2(A), to2(B), to2(C)
            vis = ok & (za > 0.3) & (zb > 0.3) & (zc > 0.3)
            depth = (za + zb + zc) / 3.0
        for k in np.flatnonzero(vis):
            xs = (a2[k, 0], b2[k, 0], c2[k, 0])
            ys = (a2[k, 1], b2[k, 1], c2[k, 1])
            if max(xs) < -50 or min(xs) > W + 50 or max(ys) < -50 or min(ys) > Hh + 50:
                continue
            s = float(sh[k])
            glow = name.startswith(("ISL_", "GLOW", "MARK", "ZONE"))
            cc = col if glow else tuple(int(min(255, v * s)) for v in col)
            tris.append((float(depth[k]), (a2[k, 0], a2[k, 1], b2[k, 0], b2[k, 1], c2[k, 0], c2[k, 1]), cc))
    tris.sort(key=lambda t: -t[0])
    for _dep, poly, cc in tris:
        d.polygon(poly, fill=cc)
    return img


def label(img, text):
    d = ImageDraw.Draw(img)
    d.rectangle([0, 0, img.width, 22], fill=(0, 0, 0))
    d.text((6, 4), text, fill=(255, 255, 0))
    return img


FRAMES = {}


def frames():
    iso = {i["name"].split("_", 1)[1]: i for i in meta["isles"]}
    sw = iso["SW"]
    zt = meta["peds"][0]["z1"]
    out = {}
    # ① 上から見た全体図（盤面の全部）と中州の寄り
    out["top_all"] = {"ortho_top": (0.0, 0.0, 240.0)}
    out["top_isle"] = {"ortho_top": (sw["x"], sw["y"], 34.0)}
    # ② 外環からの遠景: 東の外環（r 214・方位 0°）から西を見る = コアの向こうに中州 2 つ / 南西の外環（入口の根元）から中州 SW を見る
    # 東の外環（方位 20°・r 214 の機体）の追いカメラ（−8° = 4.75 m 後ろ・+0.67 m）→ コアの向こうに中州 2 つ / 南西の外環（既存の框 osw = r 215・225° → コア）
    def chase(mx, my, yaw, pitch=-8.0, zf=0.05):
        a = math.radians(min(pitch, 2.0))
        return {"pos": (mx - 4.80 * math.cos(a) * math.cos(math.radians(yaw)), my - 4.80 * math.cos(a) * math.sin(math.radians(yaw)), zf + 1.23 - 4.80 * math.sin(a)),
                "yaw": yaw, "pitch": pitch, "fov": 88.0}
    out["far_east"] = chase(214.0 * math.cos(math.radians(20.0)), 214.0 * math.sin(math.radians(20.0)), 191.5)
    out["far_osw"] = chase(-152.03, -152.03, 45.0)
    out["v3"] = {"pos": (-180.0, -390.0, 150.0), "yaw": 65.2, "pitch": -15.0, "fov": 75.0}
    # ③ 中州の近景: 台座の脇（台座の縁 + 2.0 m・入口の側）に止めた機体（OPERATOR）の追いカメラ = 樹へ向いた / 樹に背を向けた
    hd = math.radians(sw["entry_heading"])
    ux, uy = math.cos(hd), math.sin(hd)
    mr = 2.772 + 1.60 + 0.60
    mx, my = sw["x"] - ux * mr, sw["y"] - uy * mr          # 機体の中心（台座の面 + OPERATOR の半幅 1.60 + 0.6 m）= frames7.py の ③
    piv = 0.069 + 0.15 + 0.63 + 0.45
    for nm, yaw_deg, pit in (("near_face", sw["entry_heading"], -8.0), ("near_face_up", sw["entry_heading"], 20.0), ("near_back", sw["entry_heading"] + 180.0, -8.0)):
        y_, p_ = math.radians(yaw_deg), math.radians(min(pit, 2.0))
        cx = mx - 4.80 * math.cos(p_) * math.cos(y_)
        cy = my - 4.80 * math.cos(p_) * math.sin(y_)
        cz = piv - 4.80 * math.sin(p_)
        out[nm] = {"pos": (cx, cy, cz), "yaw": yaw_deg, "pitch": pit, "fov": 88.0}
    # ④ 参照と同じ向き: 入口の軸の上・樹の軸から 1.8 H（段ごと）・目の高さ 1.9 m・水平（下の main で段ごとに置く）
    out["ref_like"] = None
    return out


def main():
    FR = frames()
    iso = {i["name"].split("_", 1)[1]: i for i in meta["isles"]}
    sw = iso["SW"]
    hd = math.radians(sw["entry_heading"])
    for tier in (0, 1, 2, 3):
        objs = scene(tier)
        for nm, cam in FR.items():
            if only and nm not in only:
                continue
            if nm == "ref_like":
                if tier == 0:
                    continue
                Hm = float(tinfo["tiers"][str(tier)])
                D = 1.8 * Hm
                a4 = math.radians(sw["entry_heading"] + 180.0 + 25.0)      # 框 ④ = 入口の軸から 25° ずらす（frames7.py と同じ）
                px_, py_ = sw["x"] + D * math.cos(a4), sw["y"] + D * math.sin(a4)
                cam = {"pos": (px_, py_, 0.069 + 1.9), "yaw": math.degrees(math.atan2(sw["y"] - py_, sw["x"] - px_)),
                       "pitch": 0.0, "fov": 88.0}      # 参照のように水平（frames7.py の ④）
            img = render(objs, cam)
            label(img, "C-4H 7 design sketch | frame %s | tier %s | %s" % (nm, "T%d" % tier if tier else "none (relic ring)", json.dumps({k: (round(v, 1) if isinstance(v, float) else v) for k, v in cam.items()})[:150]))
            p = os.path.join(odir, "%s_T%d.png" % (nm, tier))
            img.save(p)
            print("[VIEWS7] %s" % p)


if __name__ == "__main__":
    main()
