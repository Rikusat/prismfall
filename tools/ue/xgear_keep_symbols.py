#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""xgear_keep_symbols.py — 配る版のデバッグの記号（.pdb）と記号の一覧の字（Manifest_DebugFiles_*.txt）を、配る置き場に置かず、手元の控えへ（RI1 段 1）。

Ric 2026-12-19（docs/78 §5z-61・docs/100 §12.1）: .pdb は配る物から外して手元に残す（落ちた時の読み解き用・版ごとに控える）。
  配ると中の作りが読みやすくなる。記号の一覧の字（名前だけ）も配る意味が無い = 一緒に外す。
控えの置き場 = C:\\xgear_tools\\symbols\\<版>_<梱包の番号>_<コミットの頭 8 字>\\（消さない置き場 = tools/ue/pkg_guard.py）。

使い方:
  置き場から移す : py -3 -X utf8 tools/ue/xgear_keep_symbols.py --from-stage <置き場の Windows> --stamp <控えの名前>
       置き場の下の全部の階の *.pdb と Manifest_DebugFiles*.txt を控えへ移す（同じドライブの名前の付け替え・sha256 を前後で比べる・同じ名前が在れば止まる）。
  建てた所から写す: py -3 -X utf8 tools/ue/xgear_keep_symbols.py --from-build --stamp <控えの名前>
       梱包の時に -nodebuginfo で置き場へ入れなかった .pdb を、建てた所（C:\\UE\\XGear5\\Binaries\\Win64）から控えへ写す（次のビルドで上書きされる前に）。
  どちらも README.txt に、ファイルごとの sha256 と対の exe の sha256 を足す。最後の守り = 梱包の中身のゲート (a) の行 G（tools/net/xgear_pkg_check.py）。
"""
import argparse
import datetime
import hashlib
import os
import shutil
import sys

for _s in (sys.stdout, sys.stderr):
    try:
        _s.reconfigure(encoding="utf-8", errors="replace")
    except Exception:   # noqa: BLE001
        pass

SYM = r"C:\xgear_tools\symbols"
BUILD_BIN = r"C:\UE\XGear5\Binaries\Win64"
EXE = "XGear5-Win64-Shipping.exe"


def sha(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        while True:
            b = f.read(8 << 20)
            if not b:
                break
            h.update(b)
    return h.hexdigest()


def is_debug_file(name):
    n = name.lower()
    return n.endswith(".pdb") or (n.startswith("manifest_debugfiles") and n.endswith(".txt"))


def readme(dst_dir, lines):
    p = os.path.join(dst_dir, "README.txt")
    new = not os.path.exists(p)
    with open(p, "a", encoding="utf-8", newline="\n") as f:
        if new:
            f.write("X-GEAR の配る版のデバッグの記号（.pdb）と記号の一覧の字の控え。配らない（Ric 2026-12-19・docs/78 §5z-61）。消さない。\n")
        for ln in lines:
            f.write(ln + "\n")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--from-stage", default="")
    ap.add_argument("--from-build", action="store_true")
    ap.add_argument("--stamp", required=True)
    a = ap.parse_args()
    if not a.stamp.replace("_", "").replace("-", "").isalnum():
        print("[SYM] 🔴 控えの名前は英数字と _ - だけ: %s" % a.stamp)
        return 2
    dst_dir = os.path.join(SYM, a.stamp)
    when = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    bad = 0
    if a.from_stage:
        stage = os.path.abspath(a.from_stage)
        found = sorted(os.path.join(r, f) for r, _d, fs in os.walk(stage) for f in fs if is_debug_file(f))
        print("[SYM] 置き場 %s の下の *.pdb と記号の一覧の字 = %d 個" % (stage, len(found)))
        exes = [os.path.join(r, f) for r, _d, fs in os.walk(stage) for f in fs if f == EXE]
        he = sha(exes[0]) if exes else ""
        lines = ["", "[%s] 置き場から移した: %s" % (when, stage)] + (["対の exe = %s ｜ sha256 = %s （%d バイト）" % (exes[0], he, os.path.getsize(exes[0]))] if exes else [])
        for src in found:
            dst = os.path.join(dst_dir, os.path.basename(src))
            if os.path.exists(dst):
                print("[SYM] 🔴 行き先に同じ名前が在る = 止まる（上書きしない）: %s" % dst)
                return 1
            st = os.stat(src)
            h0 = sha(src)
            os.makedirs(dst_dir, exist_ok=True)
            os.rename(src, dst)   # 同じドライブ = 名前の付け替え（写して消すのではない）
            h1 = sha(dst)
            ok = h0 == h1 and os.path.getsize(dst) == st.st_size and not os.path.exists(src)
            bad += 0 if ok else 1
            print("[SYM] %s %s → %s ｜ %d バイト ｜ sha256 %s" % ("✅" if ok else "🔴", src[len(stage) + 1:], dst, st.st_size, h1))
            lines.append("%s  sha256 = %s （%d バイト）元 = %s" % (os.path.basename(src), h1, st.st_size, src))
        if found:
            readme(dst_dir, lines)
        left = [os.path.join(r, f) for r, _d, fs in os.walk(stage) for f in fs if is_debug_file(f)]
        print("[SYM] %s 置き場に残った *.pdb と記号の一覧の字 = %d 個" % ("✅" if not left else "🔴", len(left)))
        bad += len(left)
    if a.from_build:
        pdb, exe = os.path.join(BUILD_BIN, EXE[:-4] + ".pdb"), os.path.join(BUILD_BIN, EXE)
        if not os.path.exists(pdb):
            print("[SYM] 🔴 建てた所に .pdb が無い: %s" % pdb)
            return 1
        dst = os.path.join(dst_dir, os.path.basename(pdb))
        if os.path.exists(dst):
            print("[SYM] 🔴 行き先に同じ名前が在る = 止まる（上書きしない）: %s" % dst)
            return 1
        os.makedirs(dst_dir, exist_ok=True)
        h0 = sha(pdb)
        shutil.copy2(pdb, dst)
        h1 = sha(dst)
        ok = h0 == h1
        bad += 0 if ok else 1
        he = sha(exe) if os.path.exists(exe) else ""
        print("[SYM] %s 建てた所の .pdb を写した → %s ｜ %d バイト ｜ sha256 %s ｜ 対の exe の sha256 %s" % ("✅" if ok else "🔴", dst, os.path.getsize(dst), h1, he))
        readme(dst_dir, ["", "[%s] 建てた所から写した: %s" % (when, pdb), "対の exe = %s ｜ sha256 = %s" % (exe, he),
                         "%s  sha256 = %s （%d バイト）" % (os.path.basename(pdb), h1, os.path.getsize(dst))])
    if not a.from_stage and not a.from_build:
        print("[SYM] --from-stage か --from-build を指す")
        return 2
    return 0 if bad == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
