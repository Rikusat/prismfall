#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""rig_intake.py — スケルタル受領物の**内容判定**正規化（v57 §5 の汎用化 / v58.1）

## 原則（luna_intake で確立 → 全個体へ一般化）

🔴 **パスの名前で判定しない。中身で判定する。**
  - アニメ 0 本の glb        → **素体** → `<KEY>_rig.glb`
  - アニメ 1 本以上の glb    → **モーション** → `<KEY>_<モーション名>.glb`
    モーション名の導出順: ① アニメ名の末尾（`preset:quadruped:walk` → walk）
                          ② 親ディレクトリ名（`rig`/個体名なら不採用）
                          ③ ファイル名から `_re` 等の接尾辞を落とした末尾語
  - 素体が 1 つも無ければ、**最初のモーション glb を素体として兼用**
    （12 の段1 は import_animations=False で読むので、アニメ入りでも素体になれる）

これで `rig/<モーション>/`（Guardian 型）も `<モーション>/` 直下（Luna 型）も
`rig/` 直下 + `_re` 接尾辞（Hellhound 再出力型）も**同じ規則**で通る。

🔴 原本は無加工（読むだけ）。複製先だけを書く。assets/quarantine/ は走査しない。
🔴 conform_here=True の宛先（pe_active_motions = 12 が repo 直読み）は、
   複製後に conform_motion_inplace --apply で**複製側だけ** in-place 化する。

    py -3 tools/rig_intake.py            # 全エントリ正規化
    py -3 tools/rig_intake.py --check    # 何をするかだけ表示
"""
from __future__ import annotations

import argparse
import hashlib
import os
import re
import shutil
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from glb_inspect import inspect as glb_inspect   # noqa: E402

for _s in (sys.stdout, sys.stderr):
    try:
        _s.reconfigure(encoding="utf-8", errors="replace")
    except Exception:  # noqa: BLE001
        pass

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MAX_TRIS = 100000

# (src_dir, KEY, dst_dir, conform_here)
ENTRIES = [
    (os.path.join(REPO, "assets", "ai_models", "luna_mater"),
     "LUNA_01",
     os.path.join(REPO, "assets", "ai_processed", "guardian_motions"),
     False),   # guardian_motions は ready が Saved へ conform 複製する（従来どおり）
    (os.path.join(REPO, "assets", "ai_models", "pe_active", "Hell_Hound"),
     "PE_ACT_HELLHOUND",   # 🔴 正典名 HELLHOUND（Ric 指定）。フォルダ名から導出しない
     os.path.join(REPO, "assets", "ai_processed", "pe_active_motions"),
     True),    # 12 が repo 直読みするので、複製側をここで in-place 化する
    # 🔴 v62 §5（Ric 配置・四足第2/3体）: prism_deer は 16,410 tris で受理。
    #    small_Spider は **1,897,400 tris** = 上限超過で [F] 再出力要請中（取込対象外）。
    (os.path.join(REPO, "assets", "ai_models", "pe_active", "prism_deer"),
     "PE_ACT_PRISM_DEER",   # 正典名 PRISM_DEER（フォルダ名から）
     os.path.join(REPO, "assets", "ai_processed", "pe_active_motions"),
     True),
    # 🔴 v63（docs/60 §1.4 / Ric 配置）: 執行報酬の召喚体フォックスハウンド。
    #   PE ではなく**召喚体**なので Luna と同じステージング（guardian_motions）へ置く
    #   = conform が掛かる経路に乗る。素体 24,476 tris / 骨 24 / アニメ = quadruped:walk。
    (os.path.join(REPO, "assets", "ai_models", "killstreak", "foxhound"),
     "FOX_01",
     os.path.join(REPO, "assets", "ai_processed", "guardian_motions"),
     False),
    # 🔴 v63a（Ric 配置）: 不死鳥。**骨のみ**（アニメ 0 本）= 手続き制御で動かす。
    #   本版は取込と骨の手続き制御の成立まで（役割は docs/62 起案まで実装しない）。
    (os.path.join(REPO, "assets", "ai_models", "killstreak", "phenix"),
     "PHX_01",
     os.path.join(REPO, "assets", "ai_processed", "guardian_motions"),
     False),
]


def sha(path: str) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def motion_name(anims: list, parent: str, fname: str, key_dir: str) -> str:
    # ① アニメ名の末尾（preset:quadruped:walk → walk）
    for a in anims:
        m = re.split(r"[:/]", a)[-1].strip().lower()
        if m and re.fullmatch(r"[a-z0-9_]+", m):
            return m
    # ② 親ディレクトリ名（構造フォルダ名は不採用）
    p = parent.lower()
    if p not in ("rig", key_dir.lower()):
        return p
    # ③ ファイル名の末尾語（_re 等の版接尾辞は落とす）
    stem = os.path.splitext(fname)[0].lower()
    stem = re.sub(r"_(re|v\d+|final|fix)$", "", stem)
    return stem.split("_")[-1]


def plan(src: str, key: str):
    out = []
    if not os.path.isdir(src):
        return out
    for root, dirs, files in os.walk(src):
        dirs[:] = [d for d in dirs if d.lower() != "quarantine"]
        for f in sorted(files):
            if not f.lower().endswith(".glb"):
                continue
            p = os.path.join(root, f)
            try:
                r = glb_inspect(p)
            except Exception as e:  # noqa: BLE001
                print(f"🔴 読めない: {p}（{e}）")
                continue
            if r["tris"] > MAX_TRIS:
                print(f"🔴 tris 超過 {r['tris']:,} > {MAX_TRIS:,}: {os.path.relpath(p, REPO)}"
                      f" — 取り込まない（Ric へ再出力要請 / 勝手に減量しない）")
                continue
            if r["anims"]:
                m = motion_name(r["anims"], os.path.basename(root), f, os.path.basename(src))
                out.append((p, f"{key}_{m}.glb", "モーション", r))
            else:
                out.append((p, f"{key}_rig.glb", "素体", r))
    # 🔴 v63: **素体は「アニメが無いこと」ではなく「骨があること」で選ぶ。**
    #   実際に踏んだ事故: foxhound.glb は**アニメ 0 本 かつ 骨 0 本**だったため
    #   「素体」に分類され、UE が **StaticMesh** として取り込んだ
    #   （SK_FOX_01 も A_FOX_01_walk も生成されず、C++ 側は黙ってプロキシへ落ちた）。
    #   12 の段1 は import_animations=False で読むので、**アニメ入りでも素体になれる**。
    #   → 骨 0 の素体しか無いときは、骨のあるモーション glb を素体に**差し替える**。
    base = [(i, r) for i, (_p, _n, k, r) in enumerate(out) if k.startswith("素体")]
    boned = [(i, r) for i, (_p, _n, k, r) in enumerate(out)
             if k == "モーション" and r["bones"] > 0]
    if base and boned and all(r["bones"] == 0 for _i, r in base):
        bi = base[0][0]
        mp, _mn, _mk, mr = out[boned[0][0]]
        print(f"⚠ {key}: 素体 glb が**骨 0 本** → UE が StaticMesh として取り込んでしまう。"
              f" 骨 {mr['bones']} 本のモーション glb を素体に差し替える"
              f"（{os.path.basename(mp)} → {key}_rig.glb）")
        out[bi] = (mp, f"{key}_rig.glb", "素体（骨ありへ差し替え）", mr)
    # 素体が無ければ最初のモーションが兼ねる（12 の段1 は import_animations=False で読む）
    if out and not any(k.startswith("素体") for _p, _n, k, _r in out):
        p0, _n0, _k0, r0 = out[0]
        out.append((p0, f"{key}_rig.glb", "素体（モーション兼用）", r0))
    return out


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--check", action="store_true")
    a = ap.parse_args()
    rc = 0
    for src, key, dst, conform_here in ENTRIES:
        items = plan(src, key)
        if not items:
            continue
        os.makedirs(dst, exist_ok=True)
        copied = []
        for p, name, kind, r in items:
            d = os.path.join(dst, name)
            same = os.path.exists(d) and sha(p) == sha(d)
            act = "一致" if same else ("複製予定" if a.check else "複製")
            print(f"[RIG-IN] {key} {kind:12s} {os.path.basename(p)} → {name}"
                  f"  tris {r['tris']:,} / bone {r['bones']} / ch {r['channels']}  … {act}")
            if not same and not a.check:
                shutil.copy2(p, d)
                copied.append(d)
        if conform_here and copied and not a.check:
            # 🔴 複製側だけを in-place 化（原本無加工）。素体（_rig.glb）はアンカーとして必要
            r2 = subprocess.run(
                [sys.executable, os.path.join(REPO, "tools", "conform_motion_inplace.py"),
                 "--files", *[c for c in copied if not c.endswith("_rig.glb")],
                 "--apply", "--no-backup"],
                capture_output=True, text=True, encoding="utf-8", errors="replace")
            tail = [l for l in (r2.stdout or "").splitlines() if l.strip()][-1:]
            print(f"[RIG-IN] {key} conform: rc={r2.returncode} {tail}")
            if r2.returncode != 0:
                rc = 1
    return rc


if __name__ == "__main__":
    sys.exit(main())
