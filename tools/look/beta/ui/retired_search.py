# -*- coding: utf-8 -*-
"""retired_search.py — 撤廃した UI の部品（Ric 2026-11-24）の名前が、読む所に残っていないか（docs/94・Ric の確かめ 2d「消した名前の検索が 0 件」）。UE なし・数秒。

  py -3 -X utf8 tools/look/beta/ui/retired_search.py [--neg]

撤廃 = 古い枠（U51 の前の絵 U51_frame_skill.png・U52〜U55・U71）と紋章（U11〜U15）+ 決着の帯の前の絵（U72_misc_victory.png・U73_misc_defeat.png）+ 枠の付属の光の点（T_CC_Glint）。
  🔴 2026-11-25: U72・U73 の ID は生き返った（ガラス版 = frame/new_frame/U72_glass_victory.png・U73_glass_defeat.png・docs/94 §2.8 の追記 2）= 探すのは前の絵の名前だけ（U51 と同じ扱い）。
  U51 の ID は残る（案 C の絵 U51_frame_skill_new.png）= 探すのは前の絵の名前だけ。
読む所（0 件であるべき）= C++（リポジトリと UE の Source）・UE の取り込みと道具・台帳・_game/・UE の Content（名前と、ほかの資産の中の参照）・UE の設定（Cook）。
記録（数だけ出す・直さない）= docs/（Ric が後で直す）・報告・STATE・HANDOFF・RUNBOOK・前の版のパッチと批評の記録。
--neg = 陰性対照: 撤廃した名前を 1 つ書いた写しを作って、読む所の検索が名指しするか。
"""
import os
import re
import sys
import tempfile

ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..", ".."))
UE = r"C:\UE\XGear5"
PAT = re.compile(r"(?<![A-Za-z0-9])U(1[1-5]|5[2-5]|71)(?![0-9])|U51_frame_skill\.png|U7[23]_misc_|T_CC_Glint|\bGlint\b")
PAT_BIN = re.compile(rb"T_CC_U(1[1-5]|5[2-5]|71)|T_CC_Glint")
TEXT_EXT = (".cpp", ".h", ".py", ".json", ".txt", ".ini", ".sh", ".cs", ".md")

READERS = [
    ("C++（リポジトリ）", os.path.join(ROOT, "tools", "ue", "cpp_src")),
    ("UE の取り込み（tools/ue/*.py）", os.path.join(ROOT, "tools", "ue")),
    ("UI の道具（tools/ui）", os.path.join(ROOT, "tools", "ui")),
    ("ready と content の受領", os.path.join(ROOT, "tools", "xgear_ready.py")),
    ("content の省略の判定", os.path.join(ROOT, "tools", "xgear_cache.py")),
    ("台帳（data/binary_ledger.json）", os.path.join(ROOT, "data", "binary_ledger.json")),
    ("台帳（data/asset_manifest.json）", os.path.join(ROOT, "data", "asset_manifest.json")),
    ("ゲーム用の写し（_game/）", os.path.join(ROOT, "assets", "ui", "core_conquest", "_game")),
    ("置き場の説明（README）", os.path.join(ROOT, "assets", "ui", "core_conquest", "README.md")),
    ("UE の Source", os.path.join(UE, "Source", "XGear5")),
    ("UE の設定（Config）", os.path.join(UE, "Config")),
]
RECORDS = [
    ("docs/（Ric が後で直す）", os.path.join(ROOT, "docs")),
    ("HANDOFF・RUNBOOK・報告（リポジトリの頭）", ROOT),
    ("記録（tools/look の報告・STATE・パッチ・批評）", os.path.join(ROOT, "tools", "look")),
]


def files_of(p, recursive=True):
    if os.path.isfile(p):
        yield p
        return
    if not os.path.isdir(p):
        return
    for d, dirs, fs in os.walk(p):
        if not recursive and d != p:
            continue
        dirs[:] = [x for x in dirs if x not in (".git", "Intermediate", "Binaries", "Saved", "DerivedDataCache")]
        for f in fs:
            yield os.path.join(d, f)


def scan_text(p, recursive=True, skip=None):
    hits = []
    for f in files_of(p, recursive):
        if skip and skip(f):
            continue
        name_hit = PAT.search(os.path.basename(f))
        if name_hit:
            hits.append((f, 0, "（ファイル名）" + os.path.basename(f)))
        if not f.lower().endswith(TEXT_EXT):
            continue
        try:
            with open(f, encoding="utf-8", errors="replace") as fh:
                for i, line in enumerate(fh, 1):
                    if PAT.search(line):
                        hits.append((f, i, line.strip()[:120]))
        except OSError:
            pass
    return hits


def scan_content():
    """UE の Content: 名前に撤廃した名前を持つ資産 + ほかの資産（.uasset / .umap）の中の参照"""
    names, refs = [], []
    for f in files_of(os.path.join(UE, "Content")):
        if not f.lower().endswith((".uasset", ".umap")):
            continue
        if PAT_BIN.search(os.path.basename(f).encode("utf-8", "replace")):
            names.append(f)
            continue
        try:
            with open(f, "rb") as fh:
                if PAT_BIN.search(fh.read()):
                    refs.append(f)
        except OSError:
            pass
    return names, refs


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    me = os.path.abspath(__file__)
    skip_me = lambda f: os.path.abspath(f) == me   # この道具自身の説明の行は数えない
    if "--neg" in sys.argv:
        tmp = tempfile.mkdtemp(prefix="retired_neg_")
        with open(os.path.join(tmp, "x.cpp"), "w", encoding="utf-8") as fh:
            fh.write('static const TCHAR* E = TEXT("U12");\n')
        with open(os.path.join(tmp, "ok.cpp"), "w", encoding="utf-8") as fh:
            fh.write('static const TCHAR* E = TEXT("U51"); // U51_frame_skill_new.png U112 U1100\n')
        h = scan_text(tmp)
        ok = len(h) == 1 and h[0][0].endswith("x.cpp")
        print("[RETIRED-SEARCH] 陰性対照 %s（撤廃の名前を書いた写し = %d 件・残る名前 U51 / 新しい絵の名前 / 長い番号は数えない）" % ("✅ 名指しした" if ok else "🔴 見逃した", len(h)))
        return 0 if ok else 1
    total = 0
    print("[RETIRED-SEARCH] 読む所（0 件であるべき）")
    for name, p in READERS:
        rec = not name.startswith("UE の取り込み")
        h = scan_text(p, recursive=rec, skip=skip_me)
        total += len(h)
        print("  %s %s ｜ %d 件%s" % ("✅" if not h else "🔴", name, len(h), "" if os.path.exists(p) else "（置き場が無い）"))
        for f, i, l in h[:8]:
            print("      %s:%d %s" % (os.path.relpath(f, ROOT) if f.startswith(ROOT) else f, i, l))
    names, refs = scan_content()
    total += len(names) + len(refs)
    print("  %s UE の Content: 名前 %d 件・ほかの資産の中の参照 %d 件" % ("✅" if not (names or refs) else "🔴", len(names), len(refs)))
    for f in (names + refs)[:8]:
        print("      %s" % f)
    print("[RETIRED-SEARCH] 記録（数だけ・読む所ではない）")
    for name, p in RECORDS:
        rec = name.startswith("記録") or name.startswith("docs")
        h = scan_text(p, recursive=rec, skip=skip_me)
        nf = len({f for f, _, _ in h})
        print("  %s ｜ %d 行（%d ファイル）" % (name, len(h), nf))
    print("[RETIRED-SEARCH] %s 読む所の合計 %d 件" % ("✅" if total == 0 else "🔴", total))
    return 0 if total == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
