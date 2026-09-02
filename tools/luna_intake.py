#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""luna_intake.py — ルナ・マータの glb を Guardian の取込規約へ**正規化**する（docs/57 §5）

## 何が問題か

Guardian は `assets/ai_models/<名>/rig/<モーション>/*.glb` の構造で、
取込側は `assets/ai_processed/guardian_motions/<KEY>_rig.glb` /
`<KEY>_<モーション>.glb` という**平らな命名**を読む。
ところが今回の受領物は:

    assets/ai_models/luna_mater/rig/A_single_tall_slender…Rigged….glb   ← 素体（アニメ 0）
    assets/ai_models/luna_mater/swim/swim.glb                            ← swim（アニメ 1）

と、**モーションがディレクトリ直下**にある（docs/57 §5 が言っている差）。

## どう解くか

🔴 **パスの名前で判定しない。中身（アニメの有無）で判定する。**
  ・アニメが 0 本 → **素体** → `LUNA_01_rig.glb`
  ・アニメが 1 本以上 → **モーション** → `LUNA_01_<モーション名>.glb`
    モーション名は「ディレクトリ名」を優先（swim/swim.glb → swim）。
    ディレクトリが `rig` ならファイル名を使う（Guardian 型 `rig/<モーション>/` にも当たる）。

こうすると `rig/<モーション>/` 構造と `<モーション>/` 構造の**両方**が同じ規則で通る。
追加モーション（idle・dive 等）が届いても、**置くだけ**で載る（コード変更なし）。

🔴 **原本は無加工。** 読むだけで、書くのは複製先だけ（docs/13）。

    py -3 tools/luna_intake.py            # 正規化（差分があるときだけコピー）
    py -3 tools/luna_intake.py --check    # 何をするかだけ表示
"""
from __future__ import annotations

import argparse
import hashlib
import os
import shutil
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from glb_inspect import inspect as glb_inspect   # noqa: E402

for _s in (sys.stdout, sys.stderr):
    try:
        _s.reconfigure(encoding="utf-8", errors="replace")
    except Exception:  # noqa: BLE001
        pass

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(REPO, "assets", "ai_models", "luna_mater")
DST = os.path.join(REPO, "assets", "ai_processed", "guardian_motions")
KEY = "LUNA_01"
MAX_TRIS = 100000


def sha(path: str) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def plan():
    """(src, dst_name, kind, tris, anims) の一覧を返す。"""
    out = []
    if not os.path.isdir(SRC):
        return out
    for root, _dirs, files in os.walk(SRC):
        for f in sorted(files):
            if not f.lower().endswith(".glb"):
                continue
            p = os.path.join(root, f)
            try:
                r = glb_inspect(p)
            except Exception as e:  # noqa: BLE001
                print(f"🔴 読めない: {p}（{e}）")
                continue
            rel_dir = os.path.basename(root)
            if r["anims"]:
                # モーション。名前はディレクトリ優先（swim/swim.glb → swim）。
                #   ディレクトリが素体置き場（rig）ならファイル名を使う = Guardian 型にも当たる。
                motion = rel_dir if rel_dir.lower() != "rig" else os.path.splitext(f)[0]
                out.append((p, f"{KEY}_{motion}.glb", "モーション", r["tris"], r["anims"]))
            else:
                out.append((p, f"{KEY}_rig.glb", "素体", r["tris"], []))
    return out


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--check", action="store_true")
    a = ap.parse_args()

    items = plan()
    if not items:
        print(f"[LUNA-IN] 受領物なし（{SRC}）— 何もしない")
        return 0

    bodies = [i for i in items if i[2] == "素体"]
    if len(bodies) != 1:
        # 🔴 素体が 0 or 複数 = どれを骨格にするか決められない。黙って選ばない。
        print(f"🔴 素体（アニメ 0 本の glb）が {len(bodies)} 件。1 件でなければ取り込めない:")
        for p, _n, k, _t, _an in items:
            print(f"     {k}: {os.path.relpath(p, REPO)}")
        return 1

    over = [i for i in items if i[3] > MAX_TRIS]
    if over:
        print(f"🔴 tris 超過（上限 {MAX_TRIS:,}）— **Ric へ再出力を要請**（勝手に減量しない）:")
        for p, _n, _k, t, _an in over:
            print(f"     {t:,} tris  {os.path.relpath(p, REPO)}")
        return 1

    os.makedirs(DST, exist_ok=True)
    n_copy = 0
    for p, name, kind, tris, anims in items:
        d = os.path.join(DST, name)
        same = os.path.exists(d) and sha(p) == sha(d)
        act = "一致（複製不要）" if same else ("複製" if not a.check else "複製する予定")
        print(f"[LUNA-IN] {kind:5s} {os.path.relpath(p, REPO)}")
        print(f"          → {name}  tris {tris:,}"
              f"{' / アニメ ' + ','.join(anims) if anims else ''}  … {act}")
        if not same and not a.check:
            shutil.copy2(p, d)   # 🔴 原本は読むだけ（無加工）
            n_copy += 1
    print(f"[LUNA-IN] 完了: {len(items)} 件を規約名へ正規化"
          f"（複製 {n_copy} / 原本は無加工）→ {os.path.relpath(DST, REPO)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
