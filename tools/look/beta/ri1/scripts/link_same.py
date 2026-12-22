# -*- coding: utf-8 -*-
"""link_same.py — 同じ中身の写しを、ディスクの上で 1 つの実体にまとめる（NTFS のハードリンク）。絵は 1 枚も消えない = 前と同じ場所から、同じ中身が開ける。

  py -3 -X utf8 tools/look/beta/ri1/scripts/link_same.py <元の置き場（枚の札の親）> [--write]

なぜ: 撮るたびに Saved/Screenshots/XGearAuto/_archive と C:/xgear_tools/<段>/shot_<札> に同じ PNG が 2 つできる（C: の余りが 1 段で 15 GB 減る元）。
決まり:
  - 対象は この 2 つの置き場の写しどうしだけ。🔴 XGearAuto の直下の PNG は触らない（次のランが同じ名前へ上書きする = リンクすると残した絵まで変わる）
  - 名前・大きさ・sha256 が全部同じ時だけ。_archive の側を、枚の置き場の側へのリンクに替える（別の名前でリンクを作る → 中身を読み直して同じと確かめる → 入れ替える）
  - 戻し方 = リンクを普通の写しにする（コピーして同じ名前へ戻す）。--write が無ければ数えるだけ
"""
import glob
import hashlib
import os
import sys

ARC = r"C:\UE\XGear5\Saved\Screenshots\XGearAuto\_archive"


def sha(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def main():
    write = "--write" in sys.argv
    roots = [a for a in sys.argv[1:] if not a.startswith("--")]
    by = {}
    for r in roots:
        for p in glob.glob(os.path.join(r, "**", "*.png"), recursive=True):
            by.setdefault((os.path.basename(p).lower(), os.path.getsize(p)), []).append(p)
    n = same = linked = diff = 0
    freed = 0
    for q in glob.glob(os.path.join(ARC, "*", "*.png")):
        n += 1
        sz = os.path.getsize(q)
        for p in by.get((os.path.basename(q).lower(), sz), []):
            if os.path.samefile(p, q):
                same += 1
                break
            hq = sha(q)
            if hq != sha(p):
                diff += 1
                continue
            freed += sz
            if write:
                t = q + ".lnk_tmp"
                os.link(p, t)
                assert sha(t) == hq
                os.replace(t, q)
                assert os.path.samefile(p, q) and sha(q) == hq
            linked += 1
            break
    print("_archive の PNG %d 枚 ｜ もう 1 つの実体だった %d ｜ %s %d 枚 = %.2f GB ｜ 名前と大きさは同じだが中身が違う組 %d（触らない）" % (n, same, "まとめた" if write else "まとめられる", linked, freed / 1e9, diff))


main()
