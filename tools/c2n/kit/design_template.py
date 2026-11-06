# -*- coding: utf-8 -*-
"""雛形（設計ではない = 道具の通し試験の盤面）。build() が Board を返す。
   使い方: py -3 -X utf8 run.py <この設計ファイル> <出力フォルダ> [--res 960x540 --samples 16]
   座標 m・原点 = コア・x 東・y 北・z 上。青 = 南（6 時）・赤 = 北（0 時）・太陽 = 西（9 時）。
   形の対称 = sym="x"/"y"/"xy"。陣営の写し = B.team_mirror = "y"。走行の框は d1〜d3（赤の対応する框 d1R〜d3R は自動）。"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import c2n_kit as K  # noqa: E402


def build():
    B = K.Board("template", "雛形（設計ではない）")
    B.team_mirror = "y"
    B.facts = "青の拠点 = 南（手前・6 時）・赤の拠点 = 北（奥・0 時）・太陽 = 西（9 時）"
    B.deck_disc("plateau", 0, 0, 160, z=0, depth=70, mat="FLOOR")
    B.deck_ring("ring1", 0, 0, 92, 104, 0, 360, z=0.05, depth=0.5, mat="ROAD")
    B.deck_line("spoke_s", 0, -150, 0, -50, 16, z0=0.05, depth=0.5, mat="ROAD", sym="y")
    B.deck_line("spoke_w", -150, 0, -50, 0, 12, z0=0.05, depth=0.5, mat="ROAD", sym="x")
    B.deck_disc("plaza", 0, 0, 44, z=0.1, depth=0.5, mat="PLAZA")
    B.deck_disc("baseA", 0, -150, 22, z=0.2, depth=0.6, mat="BASE_A")
    B.deck_disc("baseB", 0, 150, 22, z=0.2, depth=0.6, mat="BASE_B")
    B.deck_line("bridge_w", -120, -60, -120, 60, 10, z0=10, thick=1.5, mat="BRIDGE", sym="x")
    B.piers(-120, -60, -120, 60, 9, -40, 20, 3, sym="x")
    B.deck_line("ramp_sw", -100, -100, -120, -60, 10, z0=0.05, z1=10, thick=1.0, mat="BRIDGE", sym="xy")
    B.core_spire(0, 0, 0.1, 70, 16, 8, seed=3)
    B.box("cover1", -12, -80, 10, 3, 3.2, 0, 0.05, "COVER", sym="xy")
    B.crystal_cluster("cl1", -60, -120, 0, 7, 5, 12, 5, seed=5, sym="xy")
    B.glow_arc(0, 0, 92, 0, 360, 0.05, mat="GLOW_V")
    B.rim_ring(160, 70, (0, 20), (-10, 6), (10, 24), (8, 16), -70, seed=9, sym="xy")
    B.rim_crystals(160, 18, (4, 14), (7, 13), (6, 9), seed=11, z=0.0, sym="xy")
    B.far_ring("R1", 900, 1300, -120, 30, 90, 720, 14, 31, "RIDGE1")
    B.far_ring("R3", 5000, 6500, -200, 160, 320, 360, 8, 33, "RIDGE3")
    B.cloud(-45)
    B.waterfall(-123, -100, 0, -45, 8, 50, sym="xy")
    B.light("baseA", 0, -150, 9, (0.2, 0.45, 1.0), 400000, mirror=True, rgb_b=(1.0, 0.2, 0.3))
    B.site("core", "core", 0, 0, label="コア")
    B.site("baseA", "base", 0, -150, "A", label="拠点 青", mirror=True, label_b="拠点 赤")
    B.spawn("A", 0, -150, 90)
    B.route("center", [(0, -150, 0.2), (0, -50, 0.05), (0, -20, 0.1)], kind="main")
    B.route("west", [(0, -150, 0.2), (-100, -100, 0.05), (-120, -60, 10), (-120, 0, 10), (-20, 0, 0.1)], kind="flank")
    B.plaza = (0, 0, 44)
    B.look = {"sun_az": 180.0, "sun_el": 18.0, "sun_strength": 3.5, "sun_color": [1.0, 0.88, 0.74], "fog_density": 0.00022, "fog_start": 80.0,
              "fog_color": [0.60, 0.56, 0.84], "fog_max": 0.85, "sky_zenith": [0.12, 0.13, 0.40], "sky_horizon_sun": [0.98, 0.80, 0.64],
              "sky_horizon_anti": [0.46, 0.43, 0.70], "sun_glow": [1.0, 0.80, 0.55], "sky_strength": 0.9, "exposure": -0.3}
    B.raster()
    v3 = K.fit_oblique(180.0)
    B.free_cam("v3", v3["loc"], v3["pitch"], v3["yaw"], v3["hfov"], kind="v3")
    B.free_cam("top", (0, 0, 800), -90.0, 90.0, 60.0, kind="aerial", ortho=420.0)
    B.drive_cam("d1", 0, -140, 90.0, label="青の出撃点 → 北")
    B.drive_cam("d2", -96, -40, 90.0, label="西のレーン → 北", side="W")
    B.drive_cam("d3", 96, -40, 90.0, label="東のレーン → 北", side="E")
    B.labels = [("コア", (0, 0, 70)), ("拠点 青", (0, -150, 5)), ("拠点 赤", (0, 150, 5)), ("西の橋", (-120, 0, 12))]
    return B
