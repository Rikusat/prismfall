"""ingest_pe_active.py — 活性 PE（docs/51 §2b）の**汎用受け入れ経路**

Ric の置き場所（個体ごとにフォルダ・ガーディアンリグと同構造）:
    assets/ai_models/pe_active/<個体フォルダ>/rig/<モーション>/*.glb
    assets/ai_models/pe_active/<個体フォルダ>/rig/*_rig.glb      （素体。無ければ最初のモーションが兼ねる）

本ツールがやること（1 コマンド）:
    ① 個体フォルダを**全列挙**（新しい個体が増えても改修不要 = 順次投下に備える）
    ② KEY = PE_ACT_<フォルダ名の大文字・非英数は _> へ正規化
    ③ assets/ai_processed/pe_active_motions/<KEY>_<motion>.glb へコピー（素体は <KEY>_rig.glb）
    ④ conform_motion_inplace を呼んで **in-place 化**（移動はゲームが持つ / アニメは持たない）
    ⑤ data/active_pe.txt に無い KEY を報告（= 「1 行足すだけ」の残作業を機械が言う）

以後は 12_import_guardian_motions.py と同じ二段取り込みが UE 側で走る（段1 SK/SKEL・段2 Anim）。

使い方:
    py -3 tools/ingest_pe_active.py            # 正規化コピー + in-place 化
    py -3 tools/ingest_pe_active.py --check    # 差分の確認のみ（コピーしない）
"""

import argparse
import io
import os
import re
import shutil
import subprocess
import sys

sys.stdout.reconfigure(encoding="utf-8", errors="replace")

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC_ROOT = os.path.join(REPO, "assets", "ai_models", "pe_active")
DST_DIR = os.path.join(REPO, "assets", "ai_processed", "pe_active_motions")
REGISTRY = os.path.join(REPO, "data", "active_pe.txt")


def key_of(folder: str) -> str:
    return "PE_ACT_" + re.sub(r"[^A-Za-z0-9]+", "_", folder).upper().strip("_")


def registry_keys() -> set[str]:
    keys = set()
    if not os.path.exists(REGISTRY):
        return keys
    for line in io.open(REGISTRY, encoding="utf-8"):
        s = line.strip()
        if not s or s.startswith("#"):
            continue
        keys.add(s.split("|")[0].strip())
    return keys


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--check", action="store_true", help="コピーせず差分だけ報告")
    a = ap.parse_args()

    if not os.path.isdir(SRC_ROOT):
        print(f"🔴 {SRC_ROOT} が無い（Ric の配置先）")
        return 1
    os.makedirs(DST_DIR, exist_ok=True)

    folders = sorted(d for d in os.listdir(SRC_ROOT)
                     if os.path.isdir(os.path.join(SRC_ROOT, d)))
    if not folders:
        print("🔴 個体フォルダが 1 つも無い")
        return 1

    reg = registry_keys()
    n_copy = 0
    missing_reg = []
    for folder in folders:
        key = key_of(folder)
        rig_dir = os.path.join(SRC_ROOT, folder, "rig")
        if not os.path.isdir(rig_dir):
            print(f"⚠ {folder}: rig/ が無い → スキップ")
            continue
        # モーション = rig/<モーション>/*.glb / 素体 = rig/*_rig.glb（無ければ後で代用）
        motions: dict[str, str] = {}
        base = None
        for entry in sorted(os.listdir(rig_dir)):
            full = os.path.join(rig_dir, entry)
            if os.path.isdir(full):
                globs = sorted(f for f in os.listdir(full) if f.lower().endswith(".glb"))
                if globs:
                    motions[entry.lower()] = os.path.join(full, globs[0])
            elif entry.lower().endswith(".glb"):
                base = full
        if not motions and not base:
            print(f"⚠ {folder}: glb が無い → スキップ")
            continue
        if base is None:
            # 素体が無い個体は最初のモーション glb を素体として兼用（メッシュは同一）
            base = motions[sorted(motions)[0]]
        print(f"=== {folder} → {key}（モーション {len(motions)} 本 / 素体 {os.path.basename(base)}）")
        plan = [("rig", base)] + [(m, p) for m, p in sorted(motions.items())]
        for mid, src in plan:
            dst = os.path.join(DST_DIR, f"{key}_{mid}.glb")
            same = (os.path.exists(dst)
                    and os.path.getsize(dst) == os.path.getsize(src))
            mark = "=" if same else "→"
            print(f"   {mark} {key}_{mid}.glb")
            if not a.check and not same:
                shutil.copy2(src, dst)
                n_copy += 1
        if key not in reg:
            missing_reg.append(key)

    if not a.check and n_copy:
        # v51 と同じ in-place 化（Hip の焼き込み前進を剥がす = 移動はゲームが持つ）
        print("\n---- in-place 化（conform_motion_inplace）----")
        r = subprocess.run([sys.executable, os.path.join(REPO, "tools", "conform_motion_inplace.py"),
                            "--dir", DST_DIR, "--apply"],
                           cwd=REPO)
        if r.returncode != 0:
            print("🔴 in-place 化に失敗（上のログを見ること）")
            return 1

    if missing_reg:
        print("\n🔴 registry 未登録（data/active_pe.txt に**1 行**足せば登場する）:")
        for k in missing_reg:
            print(f"   {k} | <表示名> | M | 2.5 | 2.2 | 3.0 | 1")
        return 2
    print(f"\n✅ 受け入れ完了（コピー {n_copy} 件 / registry 登録済み {len(folders)} 個体）")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
