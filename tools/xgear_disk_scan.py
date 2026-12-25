#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""xgear_disk_scan.py — C: を 1 回だけ歩いて、「どこが大きいか」と「いつ書かれたか」を出す（読むだけ・何も消さない・動かさない）。

  py -3 -X utf8 tools/xgear_disk_scan.py scan [--since "2026-12-25 12:00"] [--out C:/xgear_tools/disk]
      出す物（--out の下・小さい）: scan_<時刻>.json = フォルダごと（深さ 5 まで・それより深い物は深さ 5 の親へ足す）の 見かけ / ディスクの上 / 数
                                    recent_<時刻>.tsv = --since より後に作られた・書かれたファイルの行（道・見かけ・ディスクの上・作られた時刻・書かれた時刻・リンクの数）
                                    unread_<時刻>.txt = 読めなかったフォルダ（0 と数えない = 名前で出す）
  数え方: 1 回の走査で全部を数える（du に引数を並べると、重なる置き場が 2 つ目から引かれる = 2026-12-25 に踏んだ）。
          見かけ = ファイルの大きさの和 / ディスクの上 = 圧縮・まばらは実際の大きさ・同じ中身を 2 本以上のリンクが指す物は 1 回だけ数える。
          ジャンクション・リンクのフォルダは入らない。
"""
from __future__ import annotations

import ctypes
import datetime
import io
import json
import os
import sys
import threading
import time
from concurrent.futures import ThreadPoolExecutor

for _s in (sys.stdout, sys.stderr):
    try:
        _s.reconfigure(encoding="utf-8", errors="replace")
    except Exception:   # noqa: BLE001
        pass

DEPTH = 5
BIG = 64 * 1024     # これ以上のファイルは os.stat でリンクの数と番号を読む（それより小さい物は見かけ = ディスクの上と数える）
_k = ctypes.windll.kernel32
_k.GetCompressedFileSizeW.restype = ctypes.c_ulong


def disk_size(p, fallback):
    hi = ctypes.c_ulong(0)
    lo = _k.GetCompressedFileSizeW(ctypes.c_wchar_p(p), ctypes.byref(hi))
    if lo == 0xFFFFFFFF and hi.value == 0:
        return fallback
    return (hi.value << 32) + lo


def key_of(path):
    parts = path.replace("\\", "/").rstrip("/").split("/")
    return "/".join(parts[:DEPTH + 1])   # C: + 深さ 5


def walk(top, since, seen, seen_lock):
    agg, recent, unread = {}, [], []
    stack = [top]
    while stack:
        d = stack.pop()
        try:
            it = list(os.scandir(d))
        except OSError as ex:
            unread.append("%s\t%s" % (d, ex.__class__.__name__))
            continue
        k = key_of(d)
        a = agg.setdefault(k, [0, 0, 0])
        for e in it:
            try:
                st = e.stat(follow_symlinks=False)
                attr = getattr(st, "st_file_attributes", 0)
                if attr & 0x400:           # 別の所へ飛ぶ印（ジャンクション・リンク）= 入らない・数えない
                    continue
                if e.is_dir(follow_symlinks=False):
                    stack.append(e.path)
                    continue
                size = st.st_size
                real, nlink = size, 1
                if size >= BIG or attr & 0xA00:     # 大きい物・圧縮（0x800）・まばら（0x200）
                    try:
                        s2 = os.stat(e.path)
                        nlink = s2.st_nlink
                        if attr & 0xA00:
                            real = disk_size(e.path, size)
                        if nlink > 1:
                            with seen_lock:
                                if s2.st_ino in seen:
                                    real = 0
                                else:
                                    seen.add(s2.st_ino)
                    except OSError:
                        pass
                a[0] += size
                a[1] += real
                a[2] += 1
                ct = getattr(st, "st_birthtime", st.st_ctime)
                if ct >= since or st.st_mtime >= since:
                    recent.append("%s\t%d\t%d\t%.0f\t%.0f\t%d" % (e.path.replace("\\", "/"), size, real, ct, st.st_mtime, nlink))
            except OSError as ex:
                unread.append("%s\t%s" % (e.path, ex.__class__.__name__))
    return agg, recent, unread


def main(argv):
    if not argv or argv[0] != "scan":
        print(__doc__)
        return 2
    out = "C:/xgear_tools/disk"
    since = time.mktime(datetime.datetime.now().replace(hour=0, minute=0, second=0, microsecond=0).timetuple())
    i = 1
    while i < len(argv):
        if argv[i] == "--out":
            out = argv[i + 1]
            i += 2
        elif argv[i] == "--since":
            since = time.mktime(datetime.datetime.strptime(argv[i + 1], "%Y-%m-%d %H:%M").timetuple())
            i += 2
        else:
            i += 1
    os.makedirs(out, exist_ok=True)
    t0 = time.time()
    import shutil
    u0 = shutil.disk_usage("C:/")
    tops, agg, recent, unread = [], {}, [], []
    root_files = [0, 0, 0]
    for e in os.scandir("C:/"):       # 仕事の単位 = C: の下の 2 段目のフォルダ（大きい木を糸に分ける）
        try:
            st = e.stat(follow_symlinks=False)
            if getattr(st, "st_file_attributes", 0) & 0x400:
                continue
            if e.is_dir(follow_symlinks=False):
                try:
                    sub = list(os.scandir(e.path))
                except OSError as ex:
                    unread.append("%s\t%s" % (e.path, ex.__class__.__name__))
                    continue
                a = agg.setdefault(key_of(e.path), [0, 0, 0])
                for s in sub:
                    try:
                        s2 = s.stat(follow_symlinks=False)
                        if getattr(s2, "st_file_attributes", 0) & 0x400:
                            continue
                        if s.is_dir(follow_symlinks=False):
                            tops.append(s.path)
                        else:
                            a[0] += s2.st_size
                            a[1] += s2.st_size
                            a[2] += 1
                            ct = getattr(s2, "st_birthtime", s2.st_ctime)
                            if ct >= since or s2.st_mtime >= since:
                                recent.append("%s\t%d\t%d\t%.0f\t%.0f\t1" % (s.path.replace("\\", "/"), s2.st_size, s2.st_size, ct, s2.st_mtime))
                    except OSError as ex:
                        unread.append("%s\t%s" % (s.path, ex.__class__.__name__))
            else:
                root_files[0] += st.st_size
                root_files[1] += st.st_size
                root_files[2] += 1
                ct = getattr(st, "st_birthtime", st.st_ctime)
                recent.append("%s\t%d\t%d\t%.0f\t%.0f\t1" % (e.path.replace("\\", "/"), st.st_size, st.st_size, ct, st.st_mtime))   # C: 直下のファイルは全部 出す（ページファイルなど）
        except OSError as ex:
            unread.append("%s\t%s" % (e.path, ex.__class__.__name__))
    agg["C:"] = root_files
    seen, lock = set(), threading.Lock()
    with ThreadPoolExecutor(max_workers=6) as ex:
        for a, r, u in ex.map(lambda p: walk(p, since, seen, lock), tops):
            for k, v in a.items():
                w = agg.setdefault(k, [0, 0, 0])
                w[0] += v[0]
                w[1] += v[1]
                w[2] += v[2]
            recent += r
            unread += u
    u1 = shutil.disk_usage("C:/")
    now = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
    tot = [sum(v[i] for v in agg.values()) for i in range(3)]
    meta = {"when": now, "sec": round(time.time() - t0, 1), "since": since, "total": u1.total, "free_before": u0.free, "free_after": u1.free,
            "sum_apparent": tot[0], "sum_disk": tot[1], "files": tot[2], "unread": len(unread)}
    json.dump({"meta": meta, "dirs": agg}, io.open(os.path.join(out, "scan_%s.json" % now), "w", encoding="utf-8"), ensure_ascii=False)
    io.open(os.path.join(out, "recent_%s.tsv" % now), "w", encoding="utf-8", errors="replace").write("\n".join(recent) + "\n")
    io.open(os.path.join(out, "unread_%s.txt" % now), "w", encoding="utf-8", errors="replace").write("\n".join(unread) + "\n")
    g = 2.0 ** 30
    print("[DISK] %s ｜ %.0f 秒 ｜ ファイル %d ｜ 見かけ %.2f GiB・ディスクの上 %.2f GiB ｜ C: 全体 %.2f・使用 %.2f・余り %.2f GiB ｜ 見えない分（使用 − ディスクの上）%.2f GiB ｜ 読めなかった %d ｜ 新しい行 %d" % (
        now, meta["sec"], tot[2], tot[0] / g, tot[1] / g, u1.total / g, (u1.total - u1.free) / g, u1.free / g, (u1.total - u1.free - tot[1]) / g, len(unread), len(recent)))
    print("[DISK] 出した物 = %s/scan_%s.json・recent_%s.tsv・unread_%s.txt" % (out, now, now, now))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
