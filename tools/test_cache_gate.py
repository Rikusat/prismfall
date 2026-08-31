#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""test_cache_gate.py — v53 §3b: 「変更を加えた → 該当工程が**必ず**走る」の機械証明。

🔴 なぜ要るか（docs/52 §3b）:
   このプロジェクトはキャッシュで 2 度焼かれている（不具合34 = mtime スキップで計測器が消えた /
   不具合52 = skip-if-exists で材の改訂が永久に無効化）。**三度目を掘らない**唯一の方法は、
   「省略してよい」と判定する装置そのものに**陰性対照**を通し続けることである。

   検査の 4 条件（docs/13 §12）に沿う:
     ① 陰性対照 : 変更を与えたら**必ず**「走る」判定になること（= 検査に検出力がある証明）
     ② 偽陽性なし: 何も変えていない状態では「省略可」になること（= 常に走るだけの安全策ではない）
     ③ 上限・下限: 全 content スクリプト + motion_conform を**取りこぼさず**回すこと
     ④ 感度     : **同じサイズで中身だけ違う**入力を与えても検知すること
                   （= mtime でもサイズでもなく、**内容**を見ている証明）

やること（各工程について）:
   A. 素の状態 → 省略可であること（受領書が有効）
   B. 入力を足す（宣言 glob に一致する新ファイル）→ 走る判定
   C. 入力の**中身だけ**を変える（サイズ同一）→ 走る判定  ← mtime/サイズ判定なら見逃す
   D. 成果物を 1 つ退避（リネーム）→ 走る判定（件数の不一致）
   E. 成果物の**中身だけ**を変える（サイズ同一）→ 走る判定
   F. 依存: 上流が走った回は下流も走る判定
   G. 後片付け後に A へ戻ること（世界を壊していない証明）

  py -3 tools/test_cache_gate.py
"""
from __future__ import annotations

import glob
import io
import os
import shutil
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import xgear_cache as C   # noqa: E402

for _s in (sys.stdout, sys.stderr):
    try:
        _s.reconfigure(encoding="utf-8", errors="replace")
    except Exception:  # noqa: BLE001
        pass

SCRIPTS = ["02_import_ai_assets.py", "10_build_f2.py", "11_reimport_gears.py",
           "12_import_guardian_motions.py", "13_build_king_gate_mat.py",
           "14_import_ui_thumbs.py"]
MSRC = r"C:\UE\XGear5\Saved\motion_conform"

fails: list[str] = []
notes: list[str] = []


def root_for(s):
    return MSRC if s == "motion_conform" else C.CONTENT


def skips(s, ran=()):
    ok, why = C.explain(s, staged_dir=MSRC, ran_this_session=ran, root=root_for(s))
    return ok, why


def expect(cond, msg):
    if not cond:
        fails.append(msg)
    return cond


def flip_byte(path):
    """中身を 1 バイトだけ変える（**サイズは変えない**）。戻り = 復元用 (offset, orig)。"""
    with open(path, "r+b") as f:
        f.seek(0)
        b = f.read(1)
        f.seek(0)
        f.write(bytes([b[0] ^ 0xFF]))
    return b


def unflip(path, orig):
    with open(path, "r+b") as f:
        f.seek(0)
        f.write(orig)


def probe_input_path(s):
    """宣言 glob に**実際に一致する**新規ファイル名を作る（無ければ None）。

    🔴 初版は `__cache_probe__.glb` を置いていたが、宣言が `GM_*_ai.glb` のように
       接頭辞つきだと**一致しない** → 「足しても走らない」という偽の失敗を出した。
       ワイルドカードを埋めて**必ず一致する名前**を合成する（= 新しい資産が増えた状況の再現）。
       固定ファイル名しか宣言していない工程は「B 適用外」と明示する（黙って飛ばさない）。
    """
    for pat in C.INPUTS.get(s, []):
        if "*" not in pat:
            continue
        name = os.path.basename(pat).replace("**", "x").replace("*", "ZZcacheprobeZZ")
        d = os.path.dirname(os.path.join(C.REPO, pat.replace("/", os.sep)))
        if os.path.isdir(d):
            return os.path.join(d, name)
    return None


def real_input_path(s):
    for pat in C.INPUTS.get(s, []):
        hits = sorted(glob.glob(os.path.join(C.REPO, pat.replace("/", os.sep)), recursive=True))
        hits = [h for h in hits if os.path.isfile(h)]
        if hits:
            return min(hits, key=os.path.getsize)   # 最小のものを触る（復元の риск を最小に）
    return None


def run_for(s):
    print(f"\n=== {s} ===")
    # ---- A. 素の状態 = 省略可 ---------------------------------------------------------
    ok, why = skips(s)
    if not ok:
        notes.append(f"{s}: 受領書が無効なので検査を飛ばした（理由: {why}）"
                     " — 先に `ready` を 1 回通してから再実行すること")
        print(f"  ⏭ SKIP（受領書なし/無効）: {why}")
        return
    print(f"  A 素の状態: ✅ 省略可 — {why}")

    # ---- B. 入力を**足す** ------------------------------------------------------------
    pp = probe_input_path(s)
    if pp:
        try:
            io.open(pp, "wb").write(b"probeAAAA")
            ok2, why2 = skips(s)
            expect(not ok2, f"{s}: 入力を足したのに省略可のまま（B）")
            print(f"  B 入力を足す:   {'✅ 走る' if not ok2 else '🔴 省略'} — {why2}")
        finally:
            if os.path.exists(pp):
                os.remove(pp)
        ok3, _ = skips(s)
        expect(ok3, f"{s}: 入力を戻したのに省略可へ復帰しない（B 復元）")
    else:
        print("  B 入力を足す:   ─ 適用外（宣言が固定ファイル名のみ = 増える余地がない）")

    # ---- C. 入力の**中身だけ**変える（サイズ同一 = mtime/サイズ判定なら見逃す）--------
    rp = real_input_path(s)
    if rp:
        orig = flip_byte(rp)
        try:
            ok4, why4 = skips(s)
            expect(not ok4, f"{s}: 入力の中身を変えたのに省略可のまま（C = 内容ハッシュが効いていない）")
            print(f"  C 中身だけ変更: {'✅ 走る' if not ok4 else '🔴 省略'} — {why4}"
                  f"  [{os.path.basename(rp)} / サイズ不変]")
        finally:
            unflip(rp, orig)
        ok5, _ = skips(s)
        expect(ok5, f"{s}: 入力を復元したのに省略可へ復帰しない（C 復元）")

    # ---- D. 成果物を 1 つ退避（件数の不一致）-------------------------------------------
    arts = C.artifact_scan(s, root_for(s)) or []
    if arts:
        a = min(arts, key=os.path.getsize)
        tmp = a + ".cacheprobe"
        shutil.move(a, tmp)
        try:
            ok6, why6 = skips(s)
            expect(not ok6, f"{s}: 成果物が消えたのに省略可のまま（D）")
            print(f"  D 成果物を退避: {'✅ 走る' if not ok6 else '🔴 省略'} — {why6}")
        finally:
            shutil.move(tmp, a)
        ok7, _ = skips(s)
        expect(ok7, f"{s}: 成果物を戻したのに省略可へ復帰しない（D 復元）")

        # ---- E. 成果物の**中身だけ**変える -------------------------------------------
        orig = flip_byte(a)
        try:
            ok8, why8 = skips(s)
            expect(not ok8, f"{s}: 成果物の中身が変わったのに省略可のまま"
                            "（E = 成果物を**実読**していない）")
            print(f"  E 成果物を改変: {'✅ 走る' if not ok8 else '🔴 省略'} — {why8}")
        finally:
            unflip(a, orig)
        ok9, _ = skips(s)
        expect(ok9, f"{s}: 成果物を復元したのに省略可へ復帰しない（E 復元 = 世界を壊した）")
        print("  G 後片付け:     ✅ 省略可へ復帰（世界を壊していない）")


def main():
    print("v53 §3b 省略ゲートの陰性対照（「変更 → 必ず走る」の機械証明）")
    for s in ["motion_conform"] + SCRIPTS:
        run_for(s)

    # ---- F. 依存の伝播 ----------------------------------------------------------------
    print("\n=== 依存の伝播（上流が走った回は下流も走る）===")
    for down, ups in C.DEPENDS_ON.items():
        base_ok, _ = skips(down)
        if not base_ok:
            print(f"  ⏭ {down}: 受領書が無効なので検査を飛ばした")
            continue
        for up in ups:
            ok, why = skips(down, ran=(up,))
            expect(not ok, f"{down}: 上流 {up} が走ったのに省略可のまま（F）")
            print(f"  {down} ← {up}: {'✅ 走る' if not ok else '🔴 省略'} — {why}")

    print()
    for n in notes:
        print("  ⚠ " + n)
    # 🔴 初版はここで「飛ばした」を注意書きにしただけで **ALL PASS を印字していた**
    #    （= 何も検査していないのに合格 = 本作が最も嫌う silent pass を、
    #      silent skip を検出するための検査自身がやっていた）。実測で自分が踏んだので構造で塞ぐ。
    #    受領書が無い工程が 1 つでもあれば**合格を出さない**。
    if notes:
        print("\n🔴 FAIL: 受領書が無い工程があるため**合格を出さない**"
              "（検査していない = 通ったのではない）。先に `ready` を 1 回通すこと")
        return 1
    if fails:
        print("\n🔴 FAIL:")
        for f in fails:
            print("  - " + f)
        return 1
    print("✅ 省略ゲート ALL PASS — 変更（入力の追加 / 中身だけの変更 / 成果物の欠落・改変 /"
          " 上流の実行）は**すべて**「走る」判定になる")
    return 0


if __name__ == "__main__":
    sys.exit(main())
