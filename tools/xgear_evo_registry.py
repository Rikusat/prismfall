# -*- coding: utf-8 -*-
"""v170 §1: EVO 用モデルの**絶対規則**を機械で守る（docs/73 §1）。

  Ric 裁定: 「**バルーン 1 色につき 3 機の 3D モデル配置は絶対規則**です」

  🔴 v172 で判定の拠り所を**登録簿**へ移した（Ric 裁定の復帰）。
     絶対規則は「**登録簿に 3 件（段 1/2/3）**」で見る。
     フォルダには候補が混ざってよく、**採用の切替は登録簿の 1 行**。
     v171 は「フォルダに 3 件」で書いてしまい、候補が増えた瞬間に
     **正しい状態を違反と呼んだ**（docs/56 §5.40 と同型）。
  🔴 再出力待ちは `#pending <色>` で**宣言**する（黙って落とさない）。

使い方:
  py -3 tools/xgear_evo_registry.py            # 0 = 合格 / 1 = 違反
  py -3 tools/xgear_evo_registry.py --drop "paleblue_baloon|2"   # 陰性対照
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


REG = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "data", "evo_models.txt")


def read_registry(drop=None):
    """🔴 v172: 絶対規則は**登録簿の 3 件**で見る（フォルダの実数ではない）。

    フォルダには候補が混ざってよく、採用の切替は登録簿の 1 行。
    v171 は「フォルダに 3 件」で書いてしまい、候補が増えた瞬間に
    **正しい状態を違反と呼んだ**（docs/56 §5.40 と同型）。
    """
    rows, pend = {}, set()
    path = os.path.normpath(REG)
    if not os.path.exists(path):
        return None, path
    for ln in io.open(path, encoding="utf-8", errors="replace").read().splitlines():
        ln = ln.strip()
        if ln.startswith("#pending "):
            pend.add(ln.split(None, 1)[1].strip())   # 宣言済みの保留
            continue
        if not ln or ln.startswith("#"):
            continue
        f = [x.strip() for x in ln.split("|")]
        if len(f) < 3:
            continue
        color, stage, fname = f[0], f[1], f[2]
        if drop and f"{color}|{stage}" == drop:
            continue
        rows.setdefault(color, []).append((int(stage), fname))
    return (rows, pend), path


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--drop", default=None,
                    help="陰性対照: この相対パスを無かったことにして流す")
    a = ap.parse_args()

    root = os.path.normpath(ROOT)
    if not os.path.isdir(root):
        print(f"🔴 フォルダが無い: {root}")
        return 1
    (reg, pend), regpath = read_registry(a.drop)
    if reg is None:
        print(f"🔴 登録簿が無い: {regpath}")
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
    print(f"  登録簿: {os.path.basename(regpath)}（🔴 採用はここの行で決まる / フォルダは候補置き場）")
    for c in sorted(set(list(reg.keys()) + colors)):
        entries = sorted(reg.get(c, []))
        cand = sorted(f for f in os.listdir(os.path.join(root, c))
                      if f.endswith(".glb")) if c in colors else []
        stages = [s for s, _ in entries]
        issues = []
        if len(entries) != PER_COLOR:
            issues.append(f"🔴 登録 {len(entries)} 件（{PER_COLOR} が条件）")
        if stages != list(range(1, PER_COLOR + 1)):
            issues.append(f"🔴 段 {stages}（1..{PER_COLOR} が条件）")
        for _s, fn in entries:
            if c in colors and fn not in cand:
                issues.append(f"🔴 登録のファイルが無い: {fn}")
        # ══════ 🔴 v190 §3: **フォルダの実数も読む**（docs/73 §4）══════
        #   登録簿だけを見ていると、**置かれているのに登録されていない色**が
        #   「登録 0 件」としてしか現れない。それ自体は ❌ になるが、
        #   docs/73 §4 は「各色フォルダに glb が 3 件・付番 1/2/3」とも言っている。
        #   両方を見れば、「登録を忘れた」と「資産がまだ 3 件ない」を**区別できる**。
        #   🔴 件数はべた書きせず、フォルダの実数から数える（増加耐性）。
        if c in colors:
            nums = set()
            for fn in cand:
                m = re.search(r"(\d+)(?:-\d+)?\.glb$", fn)
                if m:
                    nums.add(int(m.group(1)))
            want = set(range(1, PER_COLOR + 1))
            if not want.issubset(nums):
                issues.append(f"🔴 フォルダの付番 {sorted(nums)}"
                              f"（{sorted(want)} が揃っていること / 実数 {len(cand)} 件）")
        mark = "⚪ 保留" if c in pend else ("  ".join(issues) if issues else "✅")
        print(f"  {c:<20} 登録 {len(entries)} 件 段 {stages} / 候補 {len(cand)} 件 ｜ {mark}")
        for s, fn in entries:
            print(f"       段{s} = {fn}")
        if c in pend:
            print("       ⚪ **宣言済みの保留**（再出力待ち / 黙って落としていない）")
        elif any(i.startswith("🔴") for i in issues):
            bad.append(c)
    for o in others:
        n = len([f for f in os.listdir(os.path.join(root, o)) if f.endswith(".glb")])
        print(f"  {o:<20} glb {n} 件 ｜ ⚪ 参考（`_baloon` でない = 色の組ではない / 規則の対象外）")
    print("-" * 86)
    print(f"  🔴 判定は**登録簿の行**で行う（段 1..{PER_COLOR}）。"
          f"フォルダは候補置き場なので件数は問わない。")
    adopted = [c for c in reg if c not in pend and len(reg[c]) == PER_COLOR]
    print(f"  採用 **{len(adopted)} 色**（{', '.join(adopted) if adopted else '—'}）"
          f" / 保留 {len(pend)} 色 / 候補フォルダ {len(colors)}")
    if bad:
        print(f"  🔴 **違反 {len(bad)} 色**: {', '.join(bad)}")
        return 1
    print(f"  ✅ 採用した色はすべて段 1..{PER_COLOR} が揃っている（保留は宣言済み）")
    return 0


if __name__ == "__main__":
    sys.exit(main())
