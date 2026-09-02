#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""glb_inspect.py — 🔴 **取り込む前に** glb の中身を数える（docs/57 §5 / docs/13）

## なぜ要るか

UE の Interchange は**重すぎるメッシュでプロセスごと落ちる**
（前例: Hell_Hound の 144 万 tris）。落ちてから調べると、
「壊れたのは資産か・パイプラインか・タイミングか」の切り分けに何時間もかかる
（v55.1 の script 12 で実際にそうなった）。

→ **UE を起動する前に**、glb を直接読んで tris・ボーン・アニメを数える。
  規格を超えていたら**取り込まずに止め、Ric へ再出力を要請する**。
  🔴 **勝手に減量しない**（原本無加工の原則 / docs/13）。

glb は「12 byte ヘッダ + チャンク列」で、最初の JSON チャンクに
accessors/meshes/skins/animations が全部書いてある。バイナリを解く必要は無い。

    py -3 tools/glb_inspect.py assets/ai_models/luna_mater/swim/swim.glb
    py -3 tools/glb_inspect.py --max-tris 100000 <glb> ...
"""
from __future__ import annotations

import argparse
import json
import os
import struct
import sys

for _s in (sys.stdout, sys.stderr):
    try:
        _s.reconfigure(encoding="utf-8", errors="replace")
    except Exception:  # noqa: BLE001
        pass


def read_gltf_json(path: str) -> dict:
    with open(path, "rb") as f:
        magic, ver, _total = struct.unpack("<4sII", f.read(12))
        if magic != b"glTF":
            raise ValueError(f"glTF ではない: {path}")
        if ver != 2:
            raise ValueError(f"glTF v{ver} は未対応: {path}")
        while True:
            head = f.read(8)
            if len(head) < 8:
                raise ValueError("JSON チャンクが見つからない")
            clen, ctype = struct.unpack("<II", head)
            data = f.read(clen)
            if ctype == 0x4E4F534A:      # 'JSON'
                return json.loads(data.decode("utf-8"))


def count_tris(g: dict) -> int:
    """三角形数。indices があればその count/3、無ければ POSITION の count/3。"""
    acc = g.get("accessors", [])
    total = 0
    for m in g.get("meshes", []):
        for p in m.get("primitives", []):
            mode = p.get("mode", 4)      # 4 = TRIANGLES
            if mode != 4:
                continue
            if "indices" in p:
                n = acc[p["indices"]].get("count", 0)
            else:
                n = acc[p.get("attributes", {}).get("POSITION", 0)].get("count", 0)
            total += n // 3
    return total


def inspect(path: str) -> dict:
    g = read_gltf_json(path)
    anims = g.get("animations", [])
    skins = g.get("skins", [])
    return {
        "path": path,
        "size_mb": os.path.getsize(path) / (1024 * 1024),
        "tris": count_tris(g),
        "meshes": len(g.get("meshes", [])),
        "nodes": len(g.get("nodes", [])),
        "skins": len(skins),
        "bones": max((len(s.get("joints", [])) for s in skins), default=0),
        "anims": [a.get("name", "(無名)") for a in anims],
        "channels": sum(len(a.get("channels", [])) for a in anims),
        "images": len(g.get("images", [])),
    }


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("paths", nargs="+")
    # 既定 = docs/13 のスケルタル規格帯。超えたら**取り込まずに止める**
    ap.add_argument("--max-tris", type=int, default=100000)
    a = ap.parse_args()

    bad = []
    for p in a.paths:
        if not os.path.exists(p):
            print(f"🔴 {p}: 存在しない")
            bad.append(p)
            continue
        try:
            r = inspect(p)
        except Exception as e:  # noqa: BLE001
            print(f"🔴 {p}: 読めない（{e}）")
            bad.append(p)
            continue
        over = r["tris"] > a.max_tris
        print(f"{'🔴' if over else '✅'} {os.path.basename(p)}")
        print(f"     tris {r['tris']:,} / 上限 {a.max_tris:,}{'  ← 超過' if over else ''}")
        print(f"     {r['size_mb']:.2f} MB / mesh {r['meshes']} / node {r['nodes']} / "
              f"skin {r['skins']} / bone {r['bones']} / 画像 {r['images']}")
        print(f"     アニメ {len(r['anims'])} 本 {r['anims']} / チャンネル {r['channels']}")
        if over:
            bad.append(p)

    if bad:
        print()
        print("🔴 取り込まない。**Ric へ再出力を要請すること**（勝手に減量しない = 原本無加工）。")
        return 1
    print("\n✅ 取り込んでよい")
    return 0


if __name__ == "__main__":
    sys.exit(main())
