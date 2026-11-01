# -*- coding: utf-8 -*-
"""v170 §1: EVO 用モデルの**絶対規則**を機械で守る（docs/73 §1）。

  Ric 裁定: 「**バルーン 1 色につき 3 機の 3D モデル配置は絶対規則**です」

  🔴 2 件でも 4 件でも ❌。件数は**フォルダの実数**から読む（べた書きしない）。
  🔴 付番は 1/2/3（EVO の段に対応する）。欠番・重複は ❌。
  🔴 フォルダ名の綴りは `_baloon`（l が 1 つ）= 既存に揃える。

使い方:
  py -3 tools/xgear_evo_registry.py            # 0 = 合格 / 1 = 違反
  py -3 tools/xgear_evo_registry.py --drop winered_baloon/infinity2.glb   # 陰性対照
"""
from __future__ import annotations

import argparse
import io
import os
import re
import sys

if sys.stdout.encoding and sys.stdout.encoding.lower() not in ("utf-8", "utf8"):
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                    "..", "assets", "ai_models", "prismfall_gears")
PER_COLOR = 3   # 🔴 Ric 裁定の絶対規則（docs/73 §1）


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--drop", default=None,
                    help="陰性対照: この相対パスを無かったことにして流す")
    a = ap.parse_args()

    root = os.path.normpath(ROOT)
    if not os.path.isdir(root):
        print(f"🔴 フォルダが無い: {root}")
        return 1
    dirs = sorted(d for d in os.listdir(root) if os.path.isdir(os.path.join(root, d)))
    # 🔴 絶対規則は**色の組**（`*_baloon`）だけに掛ける。
    #   実験用フォルダ（test1 等）を同じ規則で裁くと、**正しい物を違反と呼ぶ**
    #   （docs/56 §3-E）。ただし黙って無視せず「参考」として列挙する。
    colors = [d for d in dirs if d.endswith("_baloon")]
    others = [d for d in dirs if d not in colors]

    print("=" * 86)
    print("[EVO-REG] EVO モデルの絶対規則（docs/73 §1 / 🔴 1 色につき 3 機）")
    if a.drop:
        print(f"  🔴 **陰性対照**: `{a.drop}` を外して流している")
    print("=" * 86)
    bad = []
    for c in colors:
        files = sorted(f for f in os.listdir(os.path.join(root, c)) if f.endswith(".glb"))
        if a.drop:
            files = [f for f in files if f"{c}/{f}" != a.drop.replace("\\", "/")]
        # 付番 1/2/3 を末尾の数字から読む
        nums = sorted(int(m.group(1)) for f in files
                      if (m := re.search(r"(\d+)\.glb$", f)))
        stems = {re.sub(r"\d+\.glb$", "", f) for f in files}
        issues = []
        if len(files) != PER_COLOR:
            issues.append(f"🔴 件数 {len(files)}（{PER_COLOR} が条件）")
        if nums != list(range(1, PER_COLOR + 1)):
            issues.append(f"🔴 付番 {nums}（1..{PER_COLOR} が条件）")
        if len(stems) > 1:
            issues.append(f"⚠ 語幹が揃っていない {sorted(stems)}")
        print(f"  {c:<20} glb {len(files)} 件 / 付番 {nums} ｜ "
              + ("  ".join(issues) if issues else "✅"))
        if any(i.startswith("🔴") for i in issues):
            bad.append(c)
    for o in others:
        n = len([f for f in os.listdir(os.path.join(root, o)) if f.endswith(".glb")])
        print(f"  {o:<20} glb {n} 件 ｜ ⚪ 参考（`_baloon` でない = 色の組ではない / 規則の対象外）")
    print("-" * 86)
    print(f"  色フォルダ **{len(colors)}** / 期待 1 色あたり **{PER_COLOR} 件**"
          f"（🔴 件数はフォルダの実数から読む = べた書きしない）")
    if bad:
        print(f"  🔴 **違反 {len(bad)} 色**: {', '.join(bad)}")
        return 1
    print(f"  ✅ 全 {len(colors)} 色が絶対規則を満たす（計 {len(colors) * PER_COLOR} 件）")
    return 0


if __name__ == "__main__":
    sys.exit(main())
