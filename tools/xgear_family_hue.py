# -*- coding: utf-8 -*-
"""v183 §2: **テクスチャの主色相 ≈ 登録簿の家族色** を突き合わせる（docs/73 §2.1 の一致ゲート）。

  docs/73 §2.1 裁定: 🔴 **機体はテクスチャが正。登録簿はその他。**
  両者の一致をゲートにする — 離れていれば**資産の配置ミス**（赤い機体が purple に居る等）。
  片方を片方の奴隷にせず、**食い違いを検出する**。

  🔴 主色相の定義（恣意を避ける）:
     発光マスク（gen_emissive_mask.py の出力）で**重み付けした** BaseColor の色相。
     = 「実際に光る画素の色」。全面平均だと暗い装甲に引きずられて意味を失う。

  🔴 陰性対照: 赤い機体を purple の行に向ければ ❌ が出ること（--control）。

  使い方:
    py -3 tools/xgear_family_hue.py
    py -3 tools/xgear_family_hue.py --control
"""
from __future__ import annotations

import argparse
import colorsys
import io as _io
import json
import math
import os
import struct
import sys

if sys.stdout.encoding and sys.stdout.encoding.lower() not in ("utf-8", "utf8"):
    sys.stdout = _io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PROC = os.path.join(REPO, "assets", "ai_processed")
MASKS = os.path.join(PROC, "emissive_masks")
sys.path.insert(0, os.path.join(REPO, "tools"))

# 🔴 家族色は**登録簿の色名**から引く。色名→色相は docs/73 §2 の 3 家族のみ。
#   🔴 家族名で分岐するコードにしない: ここは「名前 → 期待色相」の**表**であり、
#      4 家族目は 1 行足すだけ（コードは変えない）。
# 🔴 v191 §2: 自前の表をやめ、**単一の真実源**から引く（§5.28）。
#   旧実装はここに (色相, 許容 55.0) を持っており、
#   ① yellow が無い ② 許容 ±55 が緩すぎて purple の 27〜34° を「OK」と言う
#   の 2 つを同時に起こしていた（= 26° のずれが 4 版放置された理由）。
import os as _os
import sys as _sys
_sys.path.insert(0, _os.path.dirname(_os.path.abspath(__file__)))
from xgear_gear_keys import FAMILY_HUE_TOL as FAMILY_HUE   # (期待色相, 許容±)


def read_glb(path):
    with open(path, "rb") as fh:
        magic, _v, _t = struct.unpack("<III", fh.read(12))
        if magic != 0x46546C67:
            return None, b""
        ln, ct = struct.unpack("<II", fh.read(8))
        g = json.loads(fh.read(ln).decode("utf-8"))
        blob = b""
        head = fh.read(8)
        if len(head) == 8:
            ln2, ct2 = struct.unpack("<II", head)
            if ct2 == 0x004E4942:
                blob = fh.read(ln2)
        return g, blob


def base_color_image(g, blob):
    from PIL import Image
    idx = None
    for m in g.get("materials", []):
        bt = m.get("pbrMetallicRoughness", {}).get("baseColorTexture")
        if bt is not None:
            idx = g["textures"][bt["index"]]["source"]
            break
    if idx is None:
        return None
    img = g["images"][idx]
    bv = g["bufferViews"][img["bufferView"]]
    off = bv.get("byteOffset", 0)
    return Image.open(_io.BytesIO(blob[off:off + bv["byteLength"]])).convert("RGB")


def dominant_hue(key):
    """発光マスクで重み付けした主色相。戻り = (hue, sat, 画素数) または None。"""
    from PIL import Image
    glb = os.path.join(PROC, key + "_ai.glb")
    png = os.path.join(MASKS, key + "_emask.png")
    if not (os.path.exists(glb) and os.path.exists(png)):
        return None
    g, blob = read_glb(glb)
    if not g:
        return None
    base = base_color_image(g, blob)
    if base is None:
        return None
    msk = Image.open(png).convert("L")
    if msk.size != base.size:
        msk = msk.resize(base.size)
    # 2048^2 を全部回すと重いので 4 画素おき
    bp = base.load()
    mp = msk.load()
    W, H = base.size
    sx = sy = 0.0
    tot = 0.0
    n = 0
    for y in range(0, H, 4):
        for x in range(0, W, 4):
            w = mp[x, y] / 255.0
            if w < 0.25:
                continue
            r, gg, b = bp[x, y]
            h, l, s = colorsys.rgb_to_hls(r / 255.0, gg / 255.0, b / 255.0)
            if s < 0.12:          # 無彩色は色相を持たない（平均を汚す）
                continue
            wt = w * s            # 彩度でも重み付け（薄い色に引かれない）
            a = h * 2.0 * math.pi
            sx += wt * math.cos(a)
            sy += wt * math.sin(a)
            tot += wt
            n += 1
    if tot <= 0.0 or n == 0:
        return None
    hue = (math.degrees(math.atan2(sy, sx))) % 360.0
    mag = math.hypot(sx, sy) / tot      # 色相のまとまり（1 = 一色 / 0 = ばらばら）
    return hue, mag, n


def hue_delta(a, b):
    d = abs(a - b) % 360.0
    return min(d, 360.0 - d)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--control", action="store_true",
                    help="陰性対照: 赤い機体を purple の行に向けて ❌ が出るか")
    a = ap.parse_args()
    try:
        from PIL import Image  # noqa: F401
    except ImportError:
        print("🔴 PIL が無い")
        return 2

    import xgear_model_provenance as prov
    rows = prov.read_registry()
    print("=" * 104)
    print("[FAMILY-HUE] テクスチャの主色相 ≈ 登録簿の家族色（docs/73 §2.1 の一致ゲート）")
    print("  🔴 主色相 = **発光マスクで重み付けした** BaseColor の色相（= 実際に光る画素の色）")
    print("-" * 104)
    print("  %-18s %-17s %8s %8s %9s %9s  判定" %
          ("キー", "家族（登録簿）", "主色相", "まとまり", "期待色相", "差"))
    ng = []
    measured = 0
    for r in rows:
        key = prov.key_of(r["file"])
        fam = r["color"]
        d = dominant_hue(key)
        if d is None:
            print("  %-18s %-17s %8s %8s %9s %9s  ⚪ 未測定（マスクか glb が無い）"
                  % (key, fam, "—", "—", "—", "—"))
            continue
        hue, mag, n = d
        measured += 1
        exp = FAMILY_HUE.get(fam)
        if not exp:
            print("  %-18s %-17s %8.1f %8.2f %9s %9s  ⚪ 家族色の表に無い"
                  % (key, fam, hue, mag, "—", "—"))
            continue
        dd = hue_delta(hue, exp[0])
        ok = dd <= exp[1]
        if not ok:
            ng.append((key, fam, hue, exp[0], dd))
        print("  %-18s %-17s %8.1f %8.2f %9.1f %9.1f  %s"
              % (key, fam, hue, mag, exp[0], dd,
                 "OK" if ok else "🔴 離れている = 資産の配置ミスを疑う"))
    print("-" * 104)
    print("[FAMILY-HUE] 測れた **%d 件** / 🔴 離れている **%d 件**" % (measured, len(ng)))
    if a.control:
        # 🔴 対照: winered（赤）の個体を purple の期待色相で判定したら ❌ になること
        red = None
        for r in rows:
            if r["color"] == "winered_baloon":
                d = dominant_hue(prov.key_of(r["file"]))
                if d:
                    red = (prov.key_of(r["file"]), d[0])
                    break
        print("-" * 104)
        if not red:
            print("  🔴 対照を作れない（winered の測定が無い）= 検査が成立していない")
            return 1
        dd = hue_delta(red[1], FAMILY_HUE["purple_baloon"][0])
        bad = dd > FAMILY_HUE["purple_baloon"][1]
        print("  🔴 **陰性対照**: %s（主色相 %.1f）を purple_baloon の行に向けると 差 %.1f → %s"
              % (red[0], red[1], dd,
                 "✅ ❌ が出る = ゲートは食い違いを検出できる"
                 if bad else "🔴 ❌ が出ない = **ゲートは何も見ていない**"))
        return 0 if bad else 1
    print("  ⚪ 対照は `--control`（赤い機体を purple に向けて ❌ が出るか）")
    return 0 if not ng else 1


if __name__ == "__main__":
    sys.exit(main())
