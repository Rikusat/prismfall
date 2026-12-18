# -*- coding: utf-8 -*-
"""HUD4j（Ric 2026-12-18・docs/78 §5z-56）: UE の撮影の控え _archive の 12-01〜12-17 の分だけを消す。
  消す物 = _archive の直下の、名前が 202612DD_HHMMSS（DD = 01〜17）のフォルダだけ。一覧を先にファイルへ書き、その一覧から消す。
  使い方: py -3 -X utf8 arch_clean.py list <一覧のファイル>   / py -3 -X utf8 arch_clean.py delete <一覧のファイル>"""
import os
import re
import shutil
import sys

ROOT = r"C:\UE\XGear5\Saved\Screenshots\XGearAuto\_archive"
RX = re.compile(r"^202612(0[1-9]|1[0-7])_\d{6}$")


def size(p):
    t = 0
    for r, _d, fs in os.walk(p):
        for f in fs:
            t += os.path.getsize(os.path.join(r, f))
    return t


def main():
    mode, lst = sys.argv[1], sys.argv[2]
    if mode == "list":
        names = sorted(n for n in os.listdir(ROOT) if os.path.isdir(os.path.join(ROOT, n)) and RX.match(n))
        keep = sorted(n for n in os.listdir(ROOT) if n not in names)
        tot = sum(size(os.path.join(ROOT, n)) for n in names)
        open(lst, "w", encoding="utf-8").write("\n".join(names) + "\n")
        print("[ARCH] 消す = %d 個（%s 〜 %s）・%.2f GB ｜ 残す = %d 個（%s 〜 %s）→ %s" % (len(names), names[0], names[-1], tot / 2 ** 30, len(keep), keep[0] if keep else "-", keep[-1] if keep else "-", lst))
        return 0
    names = [n.strip() for n in open(lst, encoding="utf-8") if n.strip()]
    n_ok = 0
    for n in names:
        if not RX.match(n):
            print("🔴 一覧に型の外の名前 = 止める:", n)
            return 2
        p = os.path.join(ROOT, n)
        if os.path.isdir(p):
            shutil.rmtree(p)
            n_ok += 1
    left = sorted(os.listdir(ROOT))
    print("[ARCH] 消した %d 個 ｜ 残り %d 個（%s 〜 %s）" % (n_ok, len(left), left[0] if left else "-", left[-1] if left else "-"))
    return 0


if __name__ == "__main__":
    sys.exit(main())
