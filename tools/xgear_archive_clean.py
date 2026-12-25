#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""xgear_archive_clean.py — UE の撮りの写し（Saved/Screenshots/XGearAuto/_archive）を、段の終わりに片付ける道具。

守りの線（Rb 2026-12-25 15:5x・docs/78 §5z-73）:
  「この _archive のフォルダだけは、これからは聞かずに CC が段の終わりに消してよい（名指しされていない写しだけ・
    消した数と大きさを毎回 報告に書く）。ほかの物を消す・圧縮する・まとめる・上書きする時は、今までどおり必ず先に聞く。」
  = この道具が触るのは下の ARCH の直下の「時刻の名前（YYYYMMDD_HHMMSS）のフォルダ」だけ。道は固定（引数で変えられない）。

使い方（2 回の呼び出しに分ける = 一覧を書いてから、別の呼び出しで消す）:
  py -3 -X utf8 tools/xgear_archive_clean.py list            残す物（名指しの元つき）と消す物（数・大きさ）を書き出す。何も消さない
  py -3 -X utf8 tools/xgear_archive_clean.py delete <一覧>    list が書いた一覧のとおりに消す（今の中身が一覧と違えば消さない）
  py -3 -X utf8 tools/xgear_archive_clean.py --selftest       作り物の置き場で確かめる（本物には触らない）

消さない時（rc 3）= どれか 1 つでも当たれば:
  ① UE・ゲームのプロセスが居る（書いている最中に消さない）
  ② 守る置き場（tools/ue/pkg_guard.PROTECTED）と重なる
  ③ 消す物の中に、画とログでない物・別の所へ飛ぶ印（ジャンクション・リンクのフォルダ）・守る物に見える名前が在る
  ④ delete の時: 今の「消す物」が一覧と違う（一覧の後に増えた・減った・名指しが増えた）
残す物 = リポジトリの文書・台本・報告・RUNBOOK（追跡している物 + 未追跡の物）に、フォルダの名前がそのまま出てくる物。当たった行を「元」として出す。
大きさ = 見かけ（ファイルの大きさの和）と、実際に空く見込み（ディスクの上の大きさ・リンクが 2 本以上の物は 0 と数える）を分けて出す。
         空いた量は、消す前と後の C: の余りの差で書く（足し算の数は見込み）。
"""
from __future__ import annotations

import ctypes
import datetime
import io
import os
import re
import shutil
import subprocess
import sys

for _s in (sys.stdout, sys.stderr):
    try:
        _s.reconfigure(encoding="utf-8", errors="replace")
    except Exception:   # noqa: BLE001
        pass

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(HERE)
ARCH = "C:/UE/XGear5/Saved/Screenshots/XGearAuto/_archive"   # 🔴 固定。引数で変えない
OUT = "C:/xgear_tools/arch_clean"
STAMP = re.compile(r"^\d{8}_\d{6}$")
BADNAME = re.compile(r"baseline|基準|控え|keep", re.I)
OKEXT = {".png", ".log"}
SELF = "tools/xgear_archive_clean.py"


def disk_size(p):
    """ディスクの上の大きさ（圧縮・まばらなファイルは見かけより小さい）"""
    hi = ctypes.c_ulong(0)
    k = ctypes.windll.kernel32
    k.GetCompressedFileSizeW.restype = ctypes.c_ulong
    lo = k.GetCompressedFileSizeW(ctypes.c_wchar_p(os.path.abspath(p)), ctypes.byref(hi))
    if lo == 0xFFFFFFFF and ctypes.get_last_error():
        return os.path.getsize(p)
    return (hi.value << 32) + lo


def named(names, repo):
    """名前 → 名指している行の一覧（リポジトリの追跡している物 + 未追跡の物）"""
    hit = {}
    for i in range(0, len(names), 60):   # 1 回の命令が長くなりすぎないよう分ける
        part = names[i:i + 60]
        r = subprocess.run(["git", "-C", repo, "grep", "-n", "-I", "--untracked", "-E", "|".join(part)],
                           capture_output=True, text=True, encoding="utf-8", errors="replace")
        for ln in r.stdout.splitlines():
            if ln.startswith(SELF + ":"):
                continue
            for n in part:
                if n in ln:
                    hit.setdefault(n, []).append(ln[:200])
    return hit


def scan(arch, repo, check_ue=True):
    bad, keep, drop, other = [], [], [], []
    if not os.path.isdir(arch):
        return ["置き場が無い: " + arch], keep, drop, other
    names = sorted(os.listdir(arch))
    stamps = [n for n in names if STAMP.match(n) and os.path.isdir(os.path.join(arch, n)) and not os.path.islink(os.path.join(arch, n))]
    other = [n for n in names if n not in stamps]
    hit = named(stamps, repo) if stamps else {}
    for n in stamps:
        d0 = os.path.join(arch, n)
        k = app = real = linked = 0
        for root, dirs, files in os.walk(d0):
            for d in dirs:
                p = os.path.join(root, d)
                if os.path.islink(p) or (hasattr(os.path, "isjunction") and os.path.isjunction(p)):
                    bad.append("別の所へ飛ぶ印: " + p)
                if BADNAME.search(d):
                    bad.append("守る物に見える名前: " + p)
            for f in files:
                p = os.path.join(root, f)
                st = os.stat(p)
                k += 1
                app += st.st_size
                if st.st_nlink > 1:
                    linked += st.st_size   # ほかの所からも指されている = 消しても空かない
                else:
                    real += disk_size(p)
                if n not in hit:
                    if os.path.splitext(f)[1].lower() not in OKEXT:
                        bad.append("画とログでない物: " + p)
                    if BADNAME.search(f):
                        bad.append("守る物に見える名前: " + p)
        row = (n, k, app, real, linked)
        (keep if n in hit else drop).append(row)
    a = os.path.normcase(os.path.abspath(arch))
    try:
        sys.path.insert(0, os.path.join(HERE, "ue"))
        import pkg_guard   # noqa: E402
        for q, _w in pkg_guard.PROTECTED:
            p = os.path.normcase(os.path.abspath(q))
            if p.startswith(a) or a.startswith(p):
                bad.append("守る置き場と重なる: " + p)
    except ImportError:
        bad.append("守る置き場の表（pkg_guard）を読めない")
    if check_ue:
        ps = subprocess.run(["tasklist", "/FO", "CSV", "/NH"], capture_output=True, text=True, encoding="cp932", errors="replace").stdout
        live = [x.split(",")[0] for x in ps.splitlines() if re.search(r"UnrealEditor|XGear5", x)]
        if live:
            bad.append("UE・ゲームのプロセスが居る: %d 個" % len(live))
    return bad, [(r, hit[r[0]]) for r in keep], drop, other


def gib(b):
    return b / 2.0 ** 30


def show(bad, keep, drop, other):
    print("[ARCH] 置き場 = %s" % ARCH)
    print("[ARCH] 残す（名指しされている）= %d フォルダ・見かけ %.2f GiB" % (len(keep), gib(sum(r[0][2] for r in keep))))
    for r, src in keep:
        print("   残す %s（%d 個・%.0f MB）｜ 元 = %s%s" % (r[0], r[1], r[2] / 2.0 ** 20, src[0], "（ほか %d 行）" % (len(src) - 1) if len(src) > 1 else ""))
    print("[ARCH] 消す（名指しが無い）= %d フォルダ・ファイル %d ｜ 見かけ %.2f GiB ｜ 空く見込み %.2f GiB（リンクが 2 本以上で空かない分 %.2f GiB）｜ %s 〜 %s" % (
        len(drop), sum(r[1] for r in drop), gib(sum(r[2] for r in drop)), gib(sum(r[3] for r in drop)), gib(sum(r[4] for r in drop)),
        drop[0][0] if drop else "-", drop[-1][0] if drop else "-"))
    by = {}
    for r in drop:
        by.setdefault(r[0][:8], [0, 0])
        by[r[0][:8]][0] += 1
        by[r[0][:8]][1] += r[2]
    print("   日付ごと: " + " ・ ".join("%s = %d 個 %.2f GiB" % (k, v[0], gib(v[1])) for k, v in sorted(by.items())))
    print("[ARCH] 時刻の名前でない物（触らない）= %d 個 %s" % (len(other), "・".join(other[:6])))
    if bad:
        print("[ARCH] 🔴 当たった = 消さない（%d 件）" % len(bad))
        for b in bad[:20]:
            print("   " + b)


def write_list(path, keep, drop):
    with io.open(path, "w", encoding="utf-8") as fo:
        fo.write("扱い\tフォルダ\tファイルの数\t見かけのバイト\t空く見込みのバイト\tリンクが 2 本以上のバイト\t名指しの元\n")
        for r, src in keep:
            fo.write("残す\t%s\t%d\t%d\t%d\t%d\t%s\n" % (r[0], r[1], r[2], r[3], r[4], " ｜ ".join(src[:3])))
        for r in drop:
            fo.write("消す\t%s\t%d\t%d\t%d\t%d\t\n" % r)


def read_list(path):
    keep, drop = [], []
    for ln in io.open(path, encoding="utf-8").read().splitlines()[1:]:
        c = ln.split("\t")
        (keep if c[0] == "残す" else drop).append((c[1], int(c[2]), int(c[3])))
    return keep, drop


def main(argv, arch=ARCH, repo=REPO, out=OUT, check_ue=True):
    mode = argv[0] if argv else "list"
    bad, keep, drop, other = scan(arch, repo, check_ue)
    show(bad, keep, drop, other)
    free0 = shutil.disk_usage(arch[:3]).free if os.path.isdir(arch) else 0
    print("[ARCH] C: の余り（今）= %.2f GiB" % gib(free0))
    if bad:
        return 3
    os.makedirs(out, exist_ok=True)
    now = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
    if mode == "list":
        path = os.path.join(out, "list_%s.tsv" % now).replace("\\", "/")
        write_list(path, keep, drop)
        print("[ARCH] ✅ 一覧を書いた（何も消していない）= %s" % path)
        print("[ARCH] 消す時 = py -3 -X utf8 tools/xgear_archive_clean.py delete %s" % path)
        return 0
    if mode == "delete":
        if len(argv) < 2 or not os.path.isfile(argv[1]):
            print("[ARCH] 🔴 一覧が無い = 先に list")
            return 2
        k0, d0 = read_list(argv[1])
        now_keep = [(r[0][0], r[0][1], r[0][2]) for r in keep]
        now_drop = [(r[0], r[1], r[2]) for r in drop]
        if now_keep != k0 or now_drop != d0:
            print("[ARCH] 🔴 今の中身が一覧と違う = 消さない（一覧: 残す %d・消す %d ｜ 今: 残す %d・消す %d）= list からやり直す" % (len(k0), len(d0), len(now_keep), len(now_drop)))
            return 3
        done = 0
        for r in drop:
            p = os.path.join(arch, r[0])
            if not STAMP.match(r[0]) or os.path.normcase(os.path.abspath(os.path.dirname(p))) != os.path.normcase(os.path.abspath(arch)):
                print("[ARCH] 🔴 道が置き場の直下でない = 止まる: " + p)
                return 3
            shutil.rmtree(p)
            done += 1
        left = sorted(os.listdir(arch))
        want = sorted([r[0][0] for r in keep] + other)
        free1 = shutil.disk_usage(arch[:3]).free
        rec = os.path.join(out, "removed_%s.txt" % now).replace("\\", "/")
        line = "[ARCH] 消した %d フォルダ・ファイル %d・見かけ %.2f GiB ｜ 残り %d 個（残すはずの物と同じ = %s）｜ C: の余り %.2f → %.2f GiB（+%.2f GiB）｜ 一覧 = %s" % (
            done, sum(r[1] for r in drop), gib(sum(r[2] for r in drop)), len(left), left == want, gib(free0), gib(free1), gib(free1 - free0), argv[1])
        io.open(rec, "w", encoding="utf-8").write(line + "\n")
        print(line)
        print("[ARCH] 記録 = %s" % rec)
        return 0 if left == want else 4
    print(__doc__)
    return 2


def selftest():
    """作り物の置き場で: 名指しの無い物だけが消える・名指しの物は残る・画でない物が在れば消さない・一覧と違えば消さない・リンクは空く見込みに数えない"""
    import tempfile
    tmp = tempfile.mkdtemp(prefix="xgear_arch_selftest_")
    arch, repo, out = os.path.join(tmp, "_archive"), os.path.join(tmp, "repo"), os.path.join(tmp, "out")
    os.makedirs(arch)
    os.makedirs(repo)
    subprocess.run(["git", "-C", repo, "init", "-q"], capture_output=True)
    io.open(os.path.join(repo, "REPORT.md"), "w", encoding="utf-8").write("枚 = _archive/20200101_000002/ を見た\n")
    for n in ("20200101_000001", "20200101_000002", "20200101_000003", "not_a_stamp"):
        os.makedirs(os.path.join(arch, n))
        open(os.path.join(arch, n, "a.png"), "wb").write(b"x" * 4096)
    os.link(os.path.join(arch, "20200101_000003", "a.png"), os.path.join(tmp, "twin.png"))   # リンクが 2 本
    ok = 0
    rows = []

    def row(name, want, got):
        nonlocal ok
        ok += 1 if want == got else 0
        rows.append("  %s %s（見込み %r・出た %r）" % ("✅" if want == got else "❌", name, want, got))

    quiet = io.StringIO()
    so = sys.stdout
    try:
        sys.stdout = quiet
        bad, keep, drop, other = scan(arch, repo, check_ue=False)
        row("名指しの物は残す側", ["20200101_000002"], [r[0][0] for r in keep])
        row("名指しの無い物は消す側", ["20200101_000001", "20200101_000003"], [r[0] for r in drop])
        row("時刻の名前でない物は触らない", ["not_a_stamp"], other)
        row("リンクが 2 本の物は空く見込みに数えない", (0, 4096), (drop[1][3], drop[1][4]))
        row("list は消さない", (0, 4), (main(["list"], arch, repo, out, False), len(os.listdir(arch))))
        lst = sorted(x for x in os.listdir(out) if x.startswith("list_"))[-1]
        os.makedirs(os.path.join(arch, "20200101_000004"))
        open(os.path.join(arch, "20200101_000004", "a.png"), "wb").write(b"y")
        row("陰性対照: 一覧の後に増えたら消さない", (3, 5), (main(["delete", os.path.join(out, lst)], arch, repo, out, False), len(os.listdir(arch))))
        shutil.rmtree(os.path.join(arch, "20200101_000004"))
        open(os.path.join(arch, "20200101_000001", "note.txt"), "w").write("x")
        row("陰性対照: 画とログでない物が在れば消さない", (3, 4), (main(["delete", os.path.join(out, lst)], arch, repo, out, False), len(os.listdir(arch))))
        os.remove(os.path.join(arch, "20200101_000001", "note.txt"))
        rc = main(["delete", os.path.join(out, lst)], arch, repo, out, False)
        row("delete = 名指しの無い 2 つだけ消える", (0, ["20200101_000002", "not_a_stamp"]), (rc, sorted(os.listdir(arch))))
        row("リンクの相手は残る", True, os.path.exists(os.path.join(tmp, "twin.png")))
    finally:
        sys.stdout = so
    print("\n".join(rows))
    print("[ARCH] 確かめ %d / %d %s（作り物の置き場 = %s）" % (ok, len(rows), "✅" if ok == len(rows) else "❌", tmp))
    return 0 if ok == len(rows) else 1


if __name__ == "__main__":
    a = sys.argv[1:]
    sys.exit(selftest() if a[:1] == ["--selftest"] else main(a))
