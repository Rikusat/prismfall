#!/usr/bin/env python3
# -*- coding: utf-8 -*-
r"""xgear_pkg_shot.py — 🔴 PKG1（Ric 2026-12-17 決定・2026-12-18 依頼）: **梱包の中身のゲート (b)** = 製品の版の画を、開発の版の画と比べる。

場面は 2 種類:
  1 起動の画（startup）= 引数なしで起こした最初の画面（CC のタイトル）。OS の側から窓を撮る（C:\xgear_tools\pkg1\scripts\oscap.ps1 = PrintWindow）
      = 計器の口が無い exe（BP185 で失敗した stage）でも撮れる。比べる所 = タイトルの板の字とボタン（1600 × 900 の四角 100, 130 〜 500, 600）。
      🔴 開発の版にだけ在る 4 つ目のボタン「確認部屋（開発の版）」は四角の外。板はガラス（後ろの世界がぼけて透ける）= 変わった画素の割合で見る（色の差 > 24）。
      許容 = max(3 %, 床 × 2 + 1 %)。床 = 開発の版を 2 回撮った差（--ref-floor）。
  2 計器の場面 = 製品の版を計器の引数（-XGearProbe= と -XGearExec=）で起こして、撮るリグ（撮る口 17）で撮った枚。
      HUD の画素の基準（tools/xgear_cc_hudfreeze.py = Ric が合格した 20 場面）は --hud で、そのまま hudfreeze の --check に渡す。
      基準に無い場面（機体 5 ロール・リザルトなど）は --set で、開発の版の同じ撮り方の枚（--ref-register = 1 本目・覆い 2 本・床 1 本）と比べる（hudfreeze と同じ数え方）。

使い方:
  # 起動の画
  py -3 -X utf8 tools/net/xgear_pkg_shot.py startup --ref-register <開発の版の枚> --ref-floor <開発の版の 2 枚目>
  py -3 -X utf8 tools/net/xgear_pkg_shot.py startup --shot <製品の版の枚> [--gate]
  # 基準に無い場面の組（開発の版 4 本で登録 → 製品の版の 1 本を検査）
  py -3 -X utf8 tools/net/xgear_pkg_shot.py set --name <組> --ref-register <1> --mask <2> <3> --floor <4>
  py -3 -X utf8 tools/net/xgear_pkg_shot.py set --name <組> --check <製品の版の dir> [--gate]
  # 🔴 HUD4l（Ric 2026-12-19・docs/78 §5z-59）: 覆いと床（= 許容）は前のまま、基準の枚だけを替える（撮り方を替えた時の登録し直し）。
  #    前の枚の控え（--prev-backup = 置き場の今の枚と 1 バイトも違わない写し）が無ければ断る。前の基準との差（覆いの外）を場面ごとに出す
  py -3 -X utf8 tools/net/xgear_pkg_shot.py set --name <組> --ref-register <開発の版の dir> --keep-mask --prev-backup <控えの dir> --note "<なぜ>"
基準の置き場 = C:\UE\XGear5\Saved\Screenshots\XGearPkgBaseline（画は git に入れない）・数と一覧 = data/cc_pkg_shot.json
"""
import argparse
import datetime
import glob
import io
import json
import os
import shutil
import sys

import numpy as np
from PIL import Image
from scipy import ndimage

for _s in (sys.stdout, sys.stderr):
    try:
        _s.reconfigure(encoding="utf-8", errors="replace")
    except Exception:  # noqa: BLE001
        pass

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.join(REPO, "tools"))
import xgear_cc_hudfreeze as hf  # noqa: E402

BASE = r"C:\UE\XGear5\Saved\Screenshots\XGearPkgBaseline"
META = os.path.join(BASE, "cc_pkg_shot.json")
META_REPO = os.path.join(REPO, "data", "cc_pkg_shot.json")
START_SIZE = (1600, 900)
START_RECT = (100, 130, 500, 600)   # x0, y0, x1, y1（タイトルの題字・副題・ボタン 3 つ。4 つ目〔開発の版だけ〕は外）


def meta_load():
    return json.load(io.open(META, encoding="utf-8")) if os.path.exists(META) else {"startup": {}, "sets": {}}


def meta_save(m):
    os.makedirs(BASE, exist_ok=True)
    for p in (META, META_REPO):
        io.open(p, "w", encoding="utf-8", newline="\n").write(json.dumps(m, ensure_ascii=False, indent=1) + "\n")


def start_frac(a, b):
    """起動の画: 四角の中の変わった画素の割合 %（大きさが違えば −1）"""
    if a.shape != b.shape or (a.shape[1], a.shape[0]) != START_SIZE:
        return -1.0
    x0, y0, x1, y1 = START_RECT
    return 100.0 * float(hf.changed(a[y0:y1, x0:x1], b[y0:y1, x0:x1]).mean())


def cmd_startup(a):
    m = meta_load()
    if a.ref_register:
        if not a.ref_floor:
            print("🔴 --ref-register は --ref-floor（開発の版の 2 枚目）と一緒に（床を測らずに登録しない）")
            return 2
        A, B = hf.load(a.ref_register), hf.load(a.ref_floor)
        fl = start_frac(A, B)
        if fl < 0:
            print("🔴 枚の大きさが %d × %d でない（%s / %s）" % (START_SIZE + (A.shape, B.shape)))
            return 1
        os.makedirs(BASE, exist_ok=True)
        shutil.copyfile(a.ref_register, os.path.join(BASE, "startup_dev.png"))
        m["startup"] = {"file": "startup_dev.png", "rect": list(START_RECT), "size": list(START_SIZE), "floor_pct": round(fl, 3), "registered": datetime.datetime.now().isoformat(timespec="seconds"), "git": hf.git_head()}
        meta_save(m)
        print("[PKG-SHOT] 登録 起動の画（開発の版）｜ 四角 %s ｜ 床（開発の版 2 枚の差）= %.2f %%" % (list(START_RECT), fl))
        return 0
    if not m.get("startup"):
        print("🔴 起動の画の基準が無い（--ref-register の前）")
        return 2
    ref = hf.load(os.path.join(BASE, m["startup"]["file"]))
    lim = max(3.0, m["startup"]["floor_pct"] * 2 + 1.0)
    ok_all, n = True, 0
    for p in a.shot:
        cur = hf.load(p)
        fr = start_frac(ref, cur)
        good = 0 <= fr <= lim
        ok_all &= good
        n += 1
        print("  %s 起動の画 %s = 四角の中の変わった画素 %s（許容 %.1f %%・床 %.2f %%）" % ("✅" if good else "❌", p, ("%.1f %%" % fr) if fr >= 0 else "大きさが違う %s" % (cur.shape,), lim, m["startup"]["floor_pct"]))
    print("[PKG-SHOT] 起動の画 %s（%d 枚）" % ("✅ 開発の版と合う" if ok_all and n else ("❌ 合わない" if n else "🔴 何も測っていない"), n))
    return (0 if ok_all and n else 1) if a.gate else 0


def shots_in(d):
    """撮る口 17 の枚（<名前>_s_1_start.png）の名前の一覧。待ちの項目（sl_w*・w<k>_*）は除く"""
    out = []
    for p in sorted(glob.glob(os.path.join(d, "*_s_1_start.png"))):
        n = os.path.basename(p)[:-len("_s_1_start.png")]
        if n.startswith("sl_w") or (n[:1] == "w" and n[1:2].isdigit() and "_" in n):
            continue
        out.append(n)
    return out


def same_bytes(p, q):
    if not (os.path.exists(p) and os.path.exists(q)) or os.path.getsize(p) != os.path.getsize(q):
        return False
    with open(p, "rb") as f1, open(q, "rb") as f2:
        return f1.read() == f2.read()


def cmd_set_keep_mask(a, m):
    """🔴 HUD4l: 覆い・床（= 許容）は前のまま、基準の枚だけを --ref-register の枚に替える。前の枚の控えを確かめてから書く"""
    st = m.get("sets", {}).get(a.name)
    if not st:
        print("🔴 組 %s の基準が無い（覆いを前のままにする登録は、在る組だけ）" % a.name)
        return 2
    if not a.prev_backup:
        print("🔴 --prev-backup <控えの dir> が要る（前の枚を控えてから替える）")
        return 2
    names = shots_in(a.ref_register)
    if sorted(names) != sorted(st["scenes"]):
        print("🔴 場面が合わない: 枚 %s ｜ 基準 %s" % (sorted(names), sorted(st["scenes"])))
        return 1
    for n, s in st["scenes"].items():
        for f in (s["file"], s["mask"]):
            if not same_bytes(os.path.join(BASE, f), os.path.join(a.prev_backup, f)):
                print("🔴 控えが無いか、置き場の今の枚と違う: %s（控え %s）= 書かない" % (f, a.prev_backup))
                return 1
    now = datetime.datetime.now().isoformat(timespec="seconds")
    for n in sorted(names):
        s = st["scenes"][n]
        M = np.asarray(Image.open(os.path.join(BASE, s["mask"])).convert("L")) > 127
        prev = hf.load(os.path.join(BASE, s["file"]))
        new = hf.load(hf.shot(a.ref_register, n))
        r = hf.compare(prev, new, M)
        shutil.copyfile(hf.shot(a.ref_register, n), os.path.join(BASE, s["file"]))
        s["reregistered"] = {"at": now, "git": hf.git_head(), "src": hf.shot(a.ref_register, n), "prev_diff": r, "note": a.note}
        print("登録し直し %s/%s（覆い %.2f %% と床 %d / %d は前のまま）｜ 前の基準との差（覆いの外）= 塊の和 %d・最大 %d・数 %d" % (a.name, n, s["mask_pct"], s["floor"]["sum"], s["floor"]["max"], r["sum"], r["max"], r["n"]))
    st["prev"] = {"registered": st.get("registered"), "git": st.get("git"), "note": st.get("note", "")}
    st["registered"], st["git"], st["note"] = now, hf.git_head(), a.note
    meta_save(m)
    print("[PKG-SHOT] ✅ 登録し直し 組 %s = %d 場面（覆いと床 = 許容は前のまま・前の枚の控え = %s）" % (a.name, len(names), a.prev_backup))
    return 0


def cmd_set(a):
    m = meta_load()
    if a.ref_register and a.keep_mask:
        return cmd_set_keep_mask(a, m)
    if a.ref_register:
        if not a.mask or not a.floor:
            print("🔴 登録は 4 本（--ref-register <1> --mask <2> <3> --floor <4>）")
            return 2
        names = shots_in(a.ref_register)
        if not names:
            print("🔴 枚が無い: %s" % a.ref_register)
            return 1
        os.makedirs(BASE, exist_ok=True)
        raw = {}
        for n in names:
            ps = [hf.shot(d, n) for d in [a.ref_register] + a.mask + [a.floor]]
            if not all(ps):
                print("🔴 %s の枚が足りない（%s）" % (n, ps))
                return 1
            ims = [hf.load(p) for p in ps[:-1]]
            R = np.zeros(ims[0].shape[:2], bool)
            for i in range(len(ims)):
                for j in range(i + 1, len(ims)):
                    R |= hf.changed(ims[i], ims[j])
            raw[n] = R
        U = np.zeros_like(next(iter(raw.values())))
        for R in raw.values():
            U |= R   # 世界の見える場面 = 組の和（hudfreeze と同じ決まり）
        sc = {}
        for n in names:
            M = ndimage.binary_dilation(U, iterations=hf.MASK_GROW)
            A = hf.load(hf.shot(a.ref_register, n))
            f = hf.compare(A, hf.load(hf.shot(a.floor, n)), M)
            shutil.copyfile(hf.shot(a.ref_register, n), os.path.join(BASE, "%s_%s.png" % (a.name, n)))
            Image.fromarray((M * 255).astype(np.uint8)).save(os.path.join(BASE, "mask_%s_%s.png" % (a.name, n)))
            sc[n] = {"file": "%s_%s.png" % (a.name, n), "mask": "mask_%s_%s.png" % (a.name, n), "mask_pct": round(100.0 * M.mean(), 3), "floor": f}
            print("登録 %s/%s ｜ 覆い（組の和 + %d 画素）= %.2f %% ｜ 床（1・4 本目・覆いの外）= 塊の和 %d・最大 %d" % (a.name, n, hf.MASK_GROW, 100.0 * M.mean(), f["sum"], f["max"]))
        m.setdefault("sets", {})[a.name] = {"scenes": sc, "registered": datetime.datetime.now().isoformat(timespec="seconds"), "git": hf.git_head(), "note": a.note}
        meta_save(m)
        print("[PKG-SHOT] ✅ 登録 組 %s = %d 場面（開発の版の同じ撮り方 4 本）" % (a.name, len(sc)))
        return 0
    st = m.get("sets", {}).get(a.name)
    if not st:
        print("🔴 組 %s の基準が無い" % a.name)
        return 2
    ok, n_meas = True, 0
    for n, s in st["scenes"].items():
        p = hf.shot(a.check, n)
        n_meas += 1
        if not p:
            print("  ❌ %s/%s = 枚が無い" % (a.name, n))
            ok = False
            continue
        cur = hf.load(p)
        if a.tamper and n == next(iter(st["scenes"])):
            cur = hf.tamper(cur)
        M = np.asarray(Image.open(os.path.join(BASE, s["mask"])).convert("L")) > 127
        r = hf.compare(hf.load(os.path.join(BASE, s["file"])), cur, M)
        fl = s["floor"]
        lim_sum, lim_max = max(64, fl["sum"] * 2 + 32), max(32, fl["max"] * 2 + 16)
        good = 0 <= r["sum"] <= lim_sum and r["max"] <= lim_max
        ok &= good
        print("  %s %s/%s = 塊の和 %d（許容 %d）・最大 %d（許容 %d）・数 %d ｜ 覆い %.2f %% ｜ 床 %d / %d" % ("✅" if good else "❌", a.name, n, r["sum"], lim_sum, r["max"], lim_max, r["n"], s["mask_pct"], fl["sum"], fl["max"]))
    print("[PKG-SHOT] 組 %s（基準 = 開発の版 %s）%s ｜ 測った %d 場面%s" % (a.name, st["registered"], "✅ 開発の版と合う" if ok and n_meas else "❌ 合わない", n_meas, "・🔴 陰性対照（1 場面に箱を描いた事にする）" if a.tamper else ""))
    return (0 if ok and n_meas else 1) if a.gate else 0


def main():
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd")
    s1 = sub.add_parser("startup")
    s1.add_argument("--ref-register")
    s1.add_argument("--ref-floor")
    s1.add_argument("--shot", nargs="*", default=[])
    s1.add_argument("--gate", action="store_true")
    s2 = sub.add_parser("set")
    s2.add_argument("--name", required=True)
    s2.add_argument("--ref-register")
    s2.add_argument("--mask", nargs="*")
    s2.add_argument("--floor")
    s2.add_argument("--check")
    s2.add_argument("--tamper", action="store_true")
    s2.add_argument("--note", default="")
    s2.add_argument("--gate", action="store_true")
    s2.add_argument("--keep-mask", action="store_true", help="HUD4l: 覆いと床（= 許容）は前のまま、基準の枚だけを --ref-register の枚に替える")
    s2.add_argument("--prev-backup", default="", help="HUD4l: 前の枚の控えの dir（置き場の今の枚と 1 バイトも違わない写しが要る）")
    a = ap.parse_args()
    if a.cmd == "startup":
        return cmd_startup(a)
    if a.cmd == "set":
        return cmd_set(a)
    ap.print_help()
    return 2


if __name__ == "__main__":
    sys.exit(main())
