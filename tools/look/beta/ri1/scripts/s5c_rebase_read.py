#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""s5c_rebase_read.py — RI1 段 5c C: 基準の取り直しの空回し（s5c_rebase.sh）の読み取り。🔴 読むだけ・登録しない。

  det <札> <字> <基準の名>   同じ種 1 本: 今の基準と、10 秒ごとの行・結果の行が どこから違うか・勝ち / 得点 / 撃破 / 撃った弾
  sum <札>                    det の結果を 1 つの表に（s5c_reb_<札>.json を読む）
  store <札>                  昼の組を 2 通り（<札>day = 今の場面の命令 / <札>day2 = store だけ本物のストアの画面を開く口）で撮った枚どうしの差 = store だけが違い、後の場面に残りが無い事
  hud <札>                    HUD の画素の 20 場面: 登録済みの基準と、どの場面のどの四角が違うか（塊を 24 画素ふくらませて 1 つにまとめる）+ 違う所を並べた画
"""
import io
import json
import os
import re
import sys

for _s in (sys.stdout, sys.stderr):
    try:
        _s.reconfigure(encoding="utf-8", errors="replace")
    except Exception:  # noqa: BLE001
        pass

REPO = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "..", "..", ".."))
BATCH, OUT = "C:/xgear_tools/s5/batch", "D:/xgear_tools/ri1s5c"
RE_L = re.compile(r"(\[CC-DIGEST\].*|\[CC-MATCH\] 結果.*)")
RE_T = re.compile(r"t=([\d.]+)")
RE_R = re.compile(r"winner=(-?\d+) scoreA=([\d.]+) scoreB=([\d.]+) t=([\d.]+).*?killsA=(\d+) killsB=(\d+) shots=(\d+)")


def log_of(name):
    for r, _d, fs in os.walk(os.path.join(BATCH, name)):
        if "server.log" in fs:
            return os.path.join(r, "server.log")
    return None


def lines(p):
    out = []
    for ln in io.open(p, encoding="utf-8", errors="replace"):
        m = RE_L.search(ln)
        if m:
            out.append(m.group(1).rstrip())
    return out


def result(ls):
    for ln in ls:
        m = RE_R.search(ln)
        if m:
            return {"win": int(m.group(1)), "a": float(m.group(2)), "b": float(m.group(3)), "t": float(m.group(4)), "ka": int(m.group(5)), "kb": int(m.group(6)), "shots": int(m.group(7))}
    return None


def ri_of(p):
    """そのランの規則の口の証人（ストアの行の数・口の字）"""
    n = 0
    cmd = ""
    for ln in io.open(p, encoding="utf-8", errors="replace"):
        if "[CC-RDM" in ln:
            n += 1
        if not cmd and "Command Line" in ln:
            m = re.search(r"xgear\.CCRi (\d+)", ln)
            cmd = m.group(1) if m else "指定なし"
    return n, cmd


def det(tag, k, ref):
    a, b = log_of(ref), log_of("%sn_%s" % (tag, k))
    if not b:
        print("🔴 ランが無い: %sn_%s" % (tag, k))
        return 1
    A, B = lines(a) if a else [], lines(b)
    n = min(len(A), len(B))
    first = next((i for i in range(n) if A[i] != B[i]), -1)
    same = sum(1 for i in range(n) if A[i] == B[i])
    ra, rb = result(A), result(B)
    t = RE_T.search(B[first]).group(1) if first >= 0 and RE_T.search(B[first]) else "-"
    rdm, cmd = ri_of(b)
    rec = {"k": k, "ref": ref, "na": len(A), "nb": len(B), "same": same, "first": first + 1, "first_t": t, "ref_res": ra, "new_res": rb, "rdm": rdm, "cmd": cmd}
    p = os.path.join(OUT, "s5c_reb_%s.json" % tag)
    J = json.load(io.open(p, encoding="utf-8")) if os.path.exists(p) else {}
    J[k] = rec
    json.dump(J, io.open(p, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print("字 %s: 行 %d（基準 %s = %d）・同じ行 %d・最初の違い %s 行目（t=%s 秒）｜ 前 %s ｜ 今 %s ｜ 証人: 起動の引数の口 = %s・ストアの行 %d" % (k, len(B), ref, len(A), same, first + 1 if first >= 0 else "無し", t, ra, rb, cmd, rdm))
    return 0


def summ(tag):
    J = json.load(io.open(os.path.join(OUT, "s5c_reb_%s.json" % tag), encoding="utf-8"))
    print("| 字 | 今の基準 | 同じ行 / 全部 | 最初に違う秒 | 前: 勝ち・得点・撃破・弾 | 今: 勝ち・得点・撃破・弾 |\n|---|---|---|---|---|---|")
    f = lambda r: "無し" if not r else "%s・%.1f 対 %.1f・%d + %d・%d" % ({0: "A", 1: "B"}.get(r["win"], "引き分け"), r["a"], r["b"], r["ka"], r["kb"], r["shots"])  # noqa: E731
    for k in "gjlmnopqk":
        if k in J:
            r = J[k]
            print("| %s | %s | %d / %d | %s | %s | %s |" % (k, r["ref"], r["same"], r["nb"], r["first_t"], f(r["ref_res"]), f(r["new_res"])))
    return 0


def hud(tag):
    sys.path.insert(0, os.path.join(REPO, "tools"))
    import numpy as np
    from PIL import Image, ImageDraw
    from scipy import ndimage
    import xgear_cc_hudfreeze as H
    meta = json.load(io.open(H.META_REPO, encoding="utf-8"))
    bad, tiles = 0, []
    for g in ("day", "night", "resp"):
        d = os.path.join(os.environ.get("S5C_SRC", OUT), "shot_%s%s" % (tag, g))   # S5C_SRC = ほかの回の枚を読む時（出力はこの回の置き場）
        for n, _kv in H.GROUPS[g][1]:
            key = "%s/%s" % (g, n)
            m = meta["scenes"].get(key)
            p = H.shot(d, n)
            if not m or not p:
                print("%-18s 🔴 %s" % (key, "登録が無い" if not m else "枚が無い（%s）" % d))
                bad += 1
                continue
            base = H.load(os.path.join(H.BASE_DIR, m["file"]))
            cur = H.load(p)
            mask = np.asarray(Image.open(os.path.join(H.BASE_DIR, m["mask"])).convert("L")) > 127 if m.get("mask") else None
            ch = H.changed(base, cur)
            if mask is not None:
                ch &= ~mask
            r = H.compare(base, cur, mask)
            lab, k = ndimage.label(ndimage.binary_dilation(ch, iterations=24))
            boxes = []
            for i, sl in enumerate(ndimage.find_objects(lab), 1):
                c = int((ch & (lab == i)).sum())
                if c >= 16:
                    ys, xs = np.nonzero(ch & (lab == i))
                    boxes.append((c, int(xs.min()), int(ys.min()), int(xs.max()), int(ys.max())))
            boxes.sort(reverse=True)
            print("%-18s 塊の和 %7d 画素・塊 %4d ｜ 所: %s" % (key, r["sum"], r["n"], " / ".join("(%d,%d)〜(%d,%d) %d" % (b[1], b[2], b[3], b[4], b[0]) for b in boxes[:7]) or "無し"))
            if r["sum"] > 0:
                bad += 1
            im = Image.fromarray(cur.astype("uint8"))
            dr = ImageDraw.Draw(im)
            for b in boxes[:12]:
                dr.rectangle([b[1] - 6, b[2] - 6, b[3] + 6, b[4] + 6], outline=(255, 0, 255), width=4)
            dr.rectangle([0, 0, 520, 46], fill=(0, 0, 0))
            dr.text((8, 8), key, fill=(255, 255, 0), font_size=30)
            tiles.append(im.resize((640, 360), Image.LANCZOS))
    if tiles:
        C = 4
        sheet = Image.new("RGB", (640 * C, 360 * ((len(tiles) + C - 1) // C)))
        for i, t in enumerate(tiles):
            sheet.paste(t, (640 * (i % C), 360 * (i // C)))
        o = os.path.join(OUT, "reb_%s_hud.jpg" % tag)
        sheet.save(o, quality=86)
        print("画 = %s" % o)
    print("変わった場面（枚が無い物も）= %d / 20" % bad)
    return 0


def store(tag):
    """store の場面の命令を替えた組（day2）と、替える前の組（day）の差。store だけが違うはず（後の場面にストアの画面が残っていない事）"""
    sys.path.insert(0, os.path.join(REPO, "tools"))
    import numpy as np
    from PIL import Image
    import xgear_cc_hudfreeze as H
    meta = json.load(io.open(H.META_REPO, encoding="utf-8"))
    ok = True
    for n, _kv in H.GROUPS["day"][1]:
        m = meta["scenes"].get("day/%s" % n)
        a, b = H.shot(os.path.join(OUT, "shot_%sday" % tag), n), H.shot(os.path.join(OUT, "shot_%sday2" % tag), n)
        if not a or not b:
            print("%-12s 🔴 枚が無い（%s・%s）" % (n, bool(a), bool(b)))
            ok = False
            continue
        mask = np.asarray(Image.open(os.path.join(H.BASE_DIR, m["mask"])).convert("L")) > 127 if m and m.get("mask") else None
        r = H.compare(H.load(a), H.load(b), mask)
        want = r["sum"] > 100000 if n == "store" else r["sum"] == 0
        ok = ok and want
        print("%s %-12s 塊の和 %7d 画素・塊 %3d（%s）" % ("✅" if want else "❌", n, r["sum"], r["n"], "ストアの画面が開いた = 違うはず" if n == "store" else "0 のはず"))
    print("[REB-STORE] %s" % ("✅ store だけが違う・後の場面に残り無し" if ok else "❌"))
    return 0 if ok else 1


if __name__ == "__main__":
    a = sys.argv[1:]
    if not a:
        print(__doc__)
        sys.exit(2)
    sys.exit(det(a[1], a[2], a[3]) if a[0] == "det" else (summ(a[1]) if a[0] == "sum" else store(a[1]) if a[0] == "store" else hud(a[1])))
