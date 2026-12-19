# -*- coding: utf-8 -*-
"""RI1（Ric 2026-12-19 docs/78 §5z-61）: 配る置き場の .pdb を手元の控えへ移す（消さない・同じドライブの中の名前の付け替え = 実体は動かない）。
  前と後で sha256 を比べる。控えの横に exe と pdb の sha256 を書く（落ちた時に、どの exe の記号かを突き合わせる）。
  使い方: py -3 -X utf8 move_pdb.py           （もう移してあれば何もしない）"""
import hashlib
import os
import sys

DIST = r"C:\xgear_tools\dist1\stage_dist\Windows"
BIN = os.path.join(DIST, "XGear5", "Binaries", "Win64")
STAMP = "dist1_d4_3300841d"          # 梱包の番号 d4・コードのコミット 3300841d（REPORT_dist1.md §6）
DST_DIR = os.path.join(r"C:\xgear_tools\symbols", STAMP)


def sha(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        while True:
            b = f.read(8 << 20)
            if not b:
                break
            h.update(b)
    return h.hexdigest()


def main():
    pdbs = [os.path.join(r, f) for r, _d, fs in os.walk(DIST) for f in fs if f.lower().endswith(".pdb")]
    print("[PDB] 配る置き場の *.pdb = %d 個" % len(pdbs))
    if not pdbs:
        print("[PDB] 移す物が無い（もう移してある）")
        return 0
    if len(pdbs) != 1:
        print("[PDB] 🔴 1 個でない = 止まる: %s" % pdbs)
        return 1
    src = pdbs[0]
    exe = os.path.join(BIN, "XGear5-Win64-Shipping.exe")
    dst = os.path.join(DST_DIR, os.path.basename(src))
    if os.path.exists(dst):
        print("[PDB] 🔴 行き先に同じ名前が在る = 止まる（上書きしない）: %s" % dst)
        return 1
    st = os.stat(src)
    h0 = sha(src)
    he = sha(exe)
    print("[PDB] 前: %s ｜ %d バイト ｜ 固いリンクの数 %d ｜ sha256 %s" % (src, st.st_size, st.st_nlink, h0))
    os.makedirs(DST_DIR, exist_ok=True)
    os.rename(src, dst)                 # 同じドライブ = 名前の付け替え（写して消すのではない）
    st1 = os.stat(dst)
    h1 = sha(dst)
    ok = (h0 == h1) and (st.st_size == st1.st_size) and not os.path.exists(src)
    print("[PDB] 後: %s ｜ %d バイト ｜ 固いリンクの数 %d ｜ sha256 %s" % (dst, st1.st_size, st1.st_nlink, h1))
    with open(os.path.join(DST_DIR, "README.txt"), "w", encoding="utf-8", newline="\n") as f:
        f.write("X-GEAR の配る版のデバッグの記号（.pdb）の控え。配らない（Ric 2026-12-19・docs/78 §5z-61）。消さない。\n")
        f.write("版 = DIST1・梱包の番号 d4・コードのコミット 3300841d。落ちた時の読み解き用。\n")
        f.write("元の置き場 = %s\n" % src)
        f.write("対の exe = %s\n" % exe)
        f.write("exe  sha256 = %s （%d バイト）\n" % (he, os.path.getsize(exe)))
        f.write("pdb  sha256 = %s （%d バイト）\n" % (h1, st1.st_size))
    print("[PDB] %s sha256 と大きさが前と同じ・元の道に無い ｜ 対の exe の sha256 %s" % ("✅" if ok else "🔴", he))
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
