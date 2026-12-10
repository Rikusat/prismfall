# -*- coding: utf-8 -*-
# tune6 段 1: 遮蔽（当たりの箱 = 置き場 cover の 20 基）を 1 基ずつ斜めから撮る框の一覧を作る（data/cc_halo_b.build.json を読むだけ）。
#   出力 = 框の文字列（xgear.CCFrameExtra の形 = 名前/aerial/x/y/z/yaw/pitch/fov を ~ で繋ぐ）と、名前の一覧（: 区切り）。
#   使い方: py -3 -X utf8 tools/look/beta/tune6/scripts/t6_wall_frames.py [--json <build.json>] [--list]
import argparse
import io
import json
import math
import os

ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..", "..", ".."))


def covers(path):
    d = json.load(io.open(path, encoding="utf-8"))
    return [i for i in d["instances"] if i["kind"] == "cover"]


def frames(cov):
    out = []
    for k, c in enumerate(cov):
        yaw = math.radians(c["yaw"])
        t = (math.cos(yaw), math.sin(yaw))
        n = (-t[1], t[0])
        # カメラは盤面の中心から遠い側（外から中を見る）
        if (c["x"] * n[0] + c["y"] * n[1]) < 0:
            n = (-n[0], -n[1])
        if math.hypot(c["x"], c["y"]) < 30.0:
            n = (-n[0], -n[1])      # コアの内部 = 中心の側から（外側は結晶の柱）
        px, py = c["x"] + 11.0 * n[0] + 6.0 * t[0], c["y"] + 11.0 * n[1] + 6.0 * t[1]
        pz = c["z"] + 3.4
        dx, dy, dz = c["x"] - px, c["y"] - py, (c["z"] + 0.9) - pz
        ya = math.degrees(math.atan2(dy, dx))
        pi = math.degrees(math.atan2(dz, math.hypot(dx, dy)))
        out.append(("w%02d" % k, c["name"], "w%02d/aerial/%.2f/%.2f/%.2f/%.1f/%.1f/75" % (k, px, py, pz, ya, pi)))
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--json", default=os.path.join(ROOT, "data", "cc_halo_b.build.json"))
    ap.add_argument("--list", action="store_true")
    a = ap.parse_args()
    fr = frames(covers(a.json))
    if a.list:
        for nm, cv, s in fr:
            print(nm, cv, s)
        return
    print("~".join(s for _, _, s in fr))
    print(":".join(nm for nm, _, _ in fr))


if __name__ == "__main__":
    main()
