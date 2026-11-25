#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""cc_kit_derive.py — 🔴 β F3（Ric 2026-11-26）: conform 済みの資産から「形を変えた写し」を別の鍵で作る（原本も conform 済みも 1 バイトも書かない）。

  なぜ別の道具か: cc_kit_intake の conform は「ルートの回転と平行移動だけ・メッシュは 1 頂点も触らない」（docs/13 §4）= その約束を崩さない。
    Ric の明示の指示（2026-11-26「H1 = 柱頭と台は今の形のまま、真ん中の柱の部分だけ縦に伸ばして 6 × 6 × 22 m に合わせる」）だけを、
    写し（assets/ai_processed/cc_kit/<新しい鍵>_ai.glb = 20 が取り込む・cc_slots.assets が測る）として作る。写しの元 = conform 済みの glb。
  写しの表 DERIVED（鍵 → 元の鍵・やり方）。今は 1 つ:
    CC_HALO_PILLAR_01_STR = CC_HALO_PILLAR_01 の軸の帯（高さの 18〜64% = 幅が最も細い一定の帯・f3_parts の高さの帯ごとの幅から）だけを縦に k 倍 →
      高さ ÷ 幅 = 22 / 6。帯の外（台・柱頭）は形のまま上下へずらすだけ。法線は帯の中だけ (1, 1/k, 1) を掛けて長さ 1 へ（帯の外は不変）。UV は不変
      （= 帯の中のテクスチャは縦に k 倍に伸びる = 見えの磨きは明日 Fable）。
  省略（--if-needed）: 写しの extras に「元の BIN の sha・帯・k・道具の版」を焼く → 同じなら書かない（写しを読んで確かめる・理由を印字 = docs/52 §3）。
  py -3 -X utf8 tools/cc_kit_derive.py [--if-needed]"""
from __future__ import annotations

import hashlib
import json
import math
import os
import struct
import sys

for _s in (sys.stdout, sys.stderr):
    try:
        _s.reconfigure(encoding="utf-8", errors="replace")
    except Exception:  # noqa: BLE001
        pass

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(REPO, "tools"))
import cc_kit_intake as KI  # noqa: E402

VER = "F3-1"
DERIVED = {
    "CC_HALO_PILLAR_01_STR": {"src": "CC_HALO_PILLAR_01", "group": "halo", "op": "stretch_band",
                              "band": (0.18, 0.64),          # 高さの割合（conform 後の底 0 → 頂 1）= 軸の帯（f3_parts: 50 等分の 9〜31 番 = 幅 0.61〜0.64 = 最も細い一定の帯）
                              "h_over_w": 22.0 / 6.0},       # 伸ばした後の 高さ ÷ 幅（発注 docs/81 §000 H1 = 6 × 6 × 22 m）
}


def _glb_write(path, js, bn):
    jb = json.dumps(js, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
    jb += b" " * ((4 - len(jb) % 4) % 4)
    bb = bn + b"\x00" * ((4 - len(bn) % 4) % 4)
    total = 12 + 8 + len(jb) + 8 + len(bb)
    with open(path, "wb") as fh:
        fh.write(struct.pack("<III", 0x46546C67, 2, total))
        fh.write(struct.pack("<II", len(jb), 0x4E4F534A))
        fh.write(jb)
        fh.write(struct.pack("<II", len(bb), 0x004E4942))
        fh.write(bb)


def _stretch_band(js, bn, band, h_over_w):
    """元（conform 済み）の glb の JSON・BIN → (新しい BIN, 記録)。ノードは平行移動だけ（回転 0・倍率 1）を前提に確かめる"""
    nodes = js["nodes"]
    assert len(nodes) == 1 and "mesh" in nodes[0], "🔴 ノードが 1 つ（メッシュ付き）でない = この写しの前提の外"
    nd = nodes[0]
    rot = nd.get("rotation", [0, 0, 0, 1])
    assert all(abs(a - b) < 1e-6 for a, b in zip(rot, [0, 0, 0, 1])) and "matrix" not in nd and all(abs(s - 1.0) < 1e-9 for s in nd.get("scale", [1, 1, 1])), \
        "🔴 ルートに回転か倍率がある = 局所の Y = 上 が成り立たない（この写しの前提の外）"
    ty = float(nd.get("translation", [0, 0, 0])[1])
    prims = [p for m in js["meshes"] for p in m["primitives"]]
    bn2 = bytearray(bn)
    rec = {}
    for p in prims:
        pa = js["accessors"][p["attributes"]["POSITION"]]
        na = js["accessors"][p["attributes"]["NORMAL"]] if "NORMAL" in p["attributes"] else None
        assert pa["componentType"] == 5126 and pa["type"] == "VEC3", "🔴 POSITION が float32 VEC3 でない"
        pv = js["bufferViews"][pa["bufferView"]]
        assert not pv.get("byteStride") or pv["byteStride"] == 12, "🔴 POSITION が詰めて並んでいない"
        n = pa["count"]
        po = pv.get("byteOffset", 0) + pa.get("byteOffset", 0)
        P = list(struct.unpack_from("<%df" % (3 * n), bn, po))
        ys = P[1::3]
        y0, y1 = min(ys), max(ys)
        H = (y1 - y0)
        xs, zs = P[0::3], P[2::3]
        W = max(max(xs) - min(xs), max(zs) - min(zs))
        ya, yb = y0 + band[0] * H, y0 + band[1] * H
        # 伸ばした後の高さ = H + (k − 1)(yb − ya) = h_over_w × W
        k = 1.0 + (h_over_w * W - H) / (yb - ya)
        assert k >= 1.0, "🔴 伸ばす倍率が 1 未満（元が既に細長い）"
        nb = 0
        for i in range(n):
            y = P[3 * i + 1]
            if y > yb:
                P[3 * i + 1] = y + (k - 1.0) * (yb - ya)
            elif y >= ya:
                P[3 * i + 1] = ya + k * (y - ya)
                nb += 1
        struct.pack_into("<%df" % (3 * n), bn2, po, *P)
        ys2 = P[1::3]
        pa["min"] = [min(P[0::3]), min(ys2), min(P[2::3])]
        pa["max"] = [max(P[0::3]), max(ys2), max(P[2::3])]
        nn_b = 0
        if na is not None:
            assert na["componentType"] == 5126 and na["type"] == "VEC3", "🔴 NORMAL が float32 VEC3 でない"
            nv = js["bufferViews"][na["bufferView"]]
            no = nv.get("byteOffset", 0) + na.get("byteOffset", 0)
            Nn = list(struct.unpack_from("<%df" % (3 * n), bn, no))
            Y0 = list(struct.unpack_from("<%df" % (3 * n), bn, po))   # 元の Y で帯を決める
            for i in range(n):
                y = Y0[3 * i + 1]
                if ya <= y <= yb:
                    a, b, c = Nn[3 * i], Nn[3 * i + 1] / k, Nn[3 * i + 2]
                    L = math.sqrt(a * a + b * b + c * c) or 1.0
                    Nn[3 * i], Nn[3 * i + 1], Nn[3 * i + 2] = a / L, b / L, c / L
                    nn_b += 1
            struct.pack_into("<%df" % (3 * n), bn2, no, *Nn)
        rec = {"k": k, "band_local_y": [ya, yb], "band_frac": list(band), "H_before": H, "H_after": H + (k - 1.0) * (yb - ya), "W": W,
               "verts": n, "verts_in_band": nb, "normals_in_band": nn_b, "root_ty": ty}
    # 根の平行移動 = 底を 0 に保つ（帯より下は動かしていない = 底は前のまま）
    return bytes(bn2), rec


def run(if_needed=False, quiet=False):
    rc = 0
    for key, d in DERIVED.items():
        src = os.path.join(KI.OUT_SUB, d["src"] + "_ai.glb")
        out = os.path.join(KI.OUT_SUB, key + "_ai.glb")
        if not os.path.exists(src):
            print("[CCKIT-DERIVE] 🔴 %s: 元 %s が無い（cc_kit_intake の conform を先に）" % (key, os.path.relpath(src, REPO)))
            rc = 1
            continue
        js, bn, _ = KI.read_glb(src)
        sha_src = hashlib.sha256(bn).hexdigest()
        want = {"tool": "cc_kit_derive.py", "ver": VER, "src": d["src"], "src_bin_sha": sha_src, "op": d["op"], "band": list(d["band"]), "h_over_w": d["h_over_w"]}
        if if_needed and os.path.exists(out):
            try:
                js_o, bn_o, _ = KI.read_glb(out)
                got = (js_o.get("extras") or {}).get("prismfall_derive") or {}
                m_o = KI.measure(out, d["group"])
                hw = m_o["ext"][1] / max(m_o["ext"][0], m_o["ext"][2])
                if all(got.get(k_) == v_ for k_, v_ in want.items()) and abs(hw - d["h_over_w"]) < 0.01 and abs(m_o["lo"][1]) < 1e-4:
                    print("  SKIP %s — 写しの記録（元の BIN の sha・帯・比・版）が一致・写しを読んで 高さ ÷ 幅 %.3f・底 Y 0 を確かめた" % (key, hw))
                    continue
                print("  作り直す %s — %s" % (key, "記録が違う" if not all(got.get(k_) == v_ for k_, v_ in want.items()) else "写しの寸法が違う"))
            except Exception as e:  # noqa: BLE001
                print("  作り直す %s — 写しを読めない（%r）" % (key, e))
        bn2, rec = _stretch_band(js, bn, d["band"], d["h_over_w"])
        js2 = json.loads(json.dumps(js))
        js2.setdefault("extras", {})["prismfall_derive"] = dict(want, record=rec,
                                                                note="Ric 2026-11-26 の指示 = 柱頭と台はそのまま・軸の帯だけ縦に伸ばす（UV 不変 = 帯のテクスチャは縦に伸びる）")
        # 位置の bufferView の中身は書き換えたが長さは同じ = JSON の accessor の min / max だけ直した写しを使う
        for p in [p for m in js2["meshes"] for p in m["primitives"]]:
            pa2 = js2["accessors"][p["attributes"]["POSITION"]]
            n = pa2["count"]
            pv = js2["bufferViews"][pa2["bufferView"]]
            P = struct.unpack_from("<%df" % (3 * n), bn2, pv.get("byteOffset", 0) + pa2.get("byteOffset", 0))
            pa2["min"] = [min(P[0::3]), min(P[1::3]), min(P[2::3])]
            pa2["max"] = [max(P[0::3]), max(P[1::3]), max(P[2::3])]
        _glb_write(out, js2, bn2)
        m2 = KI.measure(out, d["group"])
        hw = m2["ext"][1] / max(m2["ext"][0], m2["ext"][2])
        ok = abs(hw - d["h_over_w"]) < 0.01 and abs(m2["lo"][1]) < 1e-4 and m2["tris"] == KI.measure(src, d["group"])["tris"]
        print("  写し %s ← %s ｜ 帯 %.0f〜%.0f%% を ×%.3f（頂点 %d / %d）→ 寸法 X %.3f × Y %.3f × Z %.3f・高さ ÷ 幅 %.3f（目標 %.3f）・底 Y %.5f・tris %s %s"
              % (key, d["src"], 100 * d["band"][0], 100 * d["band"][1], rec["k"], rec["verts_in_band"], rec["verts"], m2["ext"][0], m2["ext"][1], m2["ext"][2],
                 hw, d["h_over_w"], m2["lo"][1], format(m2["tris"], ","), "✅" if ok else "🔴"))
        if not ok:
            rc = 1
    return rc


def main():
    a = sys.argv[1:]
    rc = run(if_needed="--if-needed" in a, quiet="--quiet" in a)
    print("[CCKIT-DERIVE] %s（写し %d）" % ("✅" if rc == 0 else "🔴", len(DERIVED)))
    return rc


if __name__ == "__main__":
    sys.exit(main())
