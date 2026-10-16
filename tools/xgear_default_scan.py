#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""xgear_default_scan.py — 🔴 docs/56 §3-X の遡及走査（v117）。

**「取れなかった値」を既定値で埋めている箇所**を機械列挙し、
その既定値が**検査の期待に合致してしまう**ものを洗い出す。

由来 = v116 §3-X。原寸を `FMath::Max(1.f, GetSurfaceWidth())` で読んでいたため、
取れない瞬間に 0 → 1 に化けて **比 1.000（正方形）**になり、
その比で描けば「原寸の比 == 描画の比」が**構造的に必ず成立**した。
→ `S-3 画像が潰れていない` は **誤差 0.0000 で合格し続けていた**。

🔴 本ツールは**候補を出すだけ**で、合否は出さない。
   「取得が失敗したとき、検査は何を見るか」は人が判定する（結果は docs/56 に残す）。
   ただし**候補数は毎回同じ基準で出る**ので、見落としの有無は追える。

使い方:
  py -3 tools/xgear_default_scan.py            # 候補を一覧
  py -3 tools/xgear_default_scan.py --baseline # 既知として記録した件数と突合
"""
import io
import os
import re
import sys

sys.stdout.reconfigure(encoding="utf-8", errors="replace")

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CPP = os.path.join(REPO, "tools", "ue", "cpp_src", "XGear")

# ── 探す形 ────────────────────────────────────────────────────
#   ① 取得値を既定で埋める    Max(<定数>, <取得>) / Min(<定数>, <取得>)
#   ② 妥当性で分岐して既定へ  (<検査> > <小さい数>) ? <計算> : <定数>
#   ③ 無効なら既定            X.IsValid() ? X->… : <定数>
PATS = [
    ("① Max/Min で埋める",
     re.compile(r"FMath::(?:Max|Min)\(\s*([0-9][0-9.e+-]*f?)\s*,\s*([^)]*(?:Get|Num|Size|Count|Bounds|Width|Height)[^)]*)\)")),
    ("② 妥当性分岐 → 既定",
     re.compile(r"\(\s*\w+\s*[><]=?\s*[0-9][0-9.e-]*f?\s*\)\s*\?\s*\(?[^:;]+:\s*([0-9][0-9.e+-]*f?)\s*;")),
    ("③ IsValid/ポインタ → 既定",
     re.compile(r"(?:IsValid\(\)|\w+)\s*\?\s*[^:;]+:\s*([0-9][0-9.e+-]*f?)\s*[;,)]")),
]

# 既定が「比・寸法・個数」のように**検査が直接読む量**なら危険度が高い
RISKY_CTX = re.compile(r"Ratio|Span|Extent|Bounds|Width|Height|Size|Scale|AR\b|比|寸|長軸|差し渡し")
# 直後の数行に判定（帯・閾値）が出てくるか
VERDICT = re.compile(r"(?:>=|<=|>|<)\s*[0-9]|bBall|bGeom|bOk|✅|🔴")


def scan():
    rows = []
    for fn in sorted(os.listdir(CPP)):
        if not fn.endswith((".cpp", ".h")):
            continue
        p = os.path.join(CPP, fn)
        lines = io.open(p, encoding="utf-8", errors="replace").read().splitlines()
        for i, ln in enumerate(lines):
            s = ln.strip()
            if s.startswith("//") or s.startswith("*"):
                continue
            for name, rx in PATS:
                m = rx.search(ln)
                if not m:
                    continue
                look = "\n".join(lines[i:i + 4])
                # 分母になっているだけ（/ Max(1, N)）は除く = 0 除算の保護であって §3-X ではない
                if re.search(r"/\s*FMath::(?:Max|Min)\(", ln):
                    continue
                rows.append({
                    "file": fn, "line": i + 1, "kind": name,
                    "code": s[:120],
                    "risky": bool(RISKY_CTX.search(look)),
                    "verdict_near": bool(VERDICT.search(look)),
                })
                break
    return rows


rows = scan()
hot = [r for r in rows if r["risky"] and r["verdict_near"]]

print("=" * 100)
print("[DEFSCAN] docs/56 §3-X 遡及走査 — 「取れなかった値を既定で埋める」箇所")
print("=" * 100)
by = {}
for r in rows:
    by.setdefault(r["kind"], []).append(r)
for k in sorted(by):
    print("  %-28s **%d 件**" % (k, len(by[k])))
print("-" * 100)
print("  🔴 **要判定（寸法・比を扱い、かつ近くに閾値判定がある）= %d 件**" % len(hot))
for r in hot:
    print("     %s:%d  %s" % (r["file"], r["line"], r["code"]))
print("-" * 100)
print("  **分母 = 走査した候補 %d 件**（うち要判定 %d 件）" % (len(rows), len(hot)))
print("  ⚪ 合否は出さない。『取得が失敗したとき、検査は何を見るか』は人が判定する。")
print("=" * 100)
