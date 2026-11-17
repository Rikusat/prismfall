# -*- coding: utf-8 -*-
# 🔴 2026-11-17 の電源断（20:41）の後の確かめに使った読むだけの道具（C-4H 段 3）。時刻・パスはこの回の物 = 次に使うときに直す。手順 = HANDOFF の段 3 の現在地 / 台帳 C-317
"""cc_kit_intake.py --if-needed の per-item 判定を読むだけで再現する（書かない・conform しない）。
判定式は tools/cc_kit_intake.py:347-356 の写し。"""
import hashlib
import os
import sys

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
sys.path.insert(0, r"C:\Users\佐藤　陸\prismfall\prismfall\tools")
import cc_kit_intake as K  # noqa: E402

reg = K.registry()
skip, redo = [], []
for r in reg:
    m = K.measure(r["path"], r["group"])
    rot = 90.0 if m["ext"][2] > m["ext"][0] else 0.0
    out = os.path.join(K.OUT_SUB, r["key"] + "_ai.glb")
    if not os.path.exists(out):
        redo.append((r["key"], "出力が無い"))
        continue
    js_o, bn_o, _ = K.read_glb(out)
    _js_r, bn_r, _ = K.read_glb(r["path"])
    rec = (js_o.get("extras") or {}).get("prismfall_conform") or {}
    same_bin = hashlib.sha256(bn_o).hexdigest() == hashlib.sha256(bn_r).hexdigest()
    m_o = K.measure(out, r["group"])
    if (same_bin and abs(float(rec.get("rot_y_deg", 1e9)) - rot) < 1e-6 and abs(m_o["lo"][1]) < 1e-4
            and m_o["ext"][0] >= m_o["ext"][2] - 1e-6):
        skip.append(r["key"])
    else:
        redo.append((r["key"], "BIN が原本と違う" if not same_bin else "回転の記録・底・長手のどれかが違う"))
print(f"原本 {len(reg)} 体: SKIP {len(skip)} / 作り直す {len(redo)}")
for k, why in redo:
    print("   作り直す", k, "—", why)
print("END")
