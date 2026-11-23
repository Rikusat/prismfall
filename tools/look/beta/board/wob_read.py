# -*- coding: utf-8 -*-
"""制圧中の結晶の色の揺れ（p253・docs/78 §5r）の枚を読む = 色の順と往復の秒を数で出す + 場面ごとのコマの一覧 + 前と後を並べた動画。
   撮り方 = tools/look/beta/board/cap.sh（框 fg2・xgear.CCRigCapShow 12345・xgear.CCRigCapDil 0.2・xgear.CCFrameABRepeat）。
   枚の時刻 = ログの壁時計 × 時間の倍率を、[CC-RIGCAP] の行（壁時計と試合の秒の両方を持つ）で試合の秒へ直す。
   py -3 -X utf8 tools/look/beta/board/wob_read.py <後の dir> [--before <前の dir>] [--out <置き場>] [--video <名前.mp4>]"""
import argparse
import colorsys
import glob
import os
import re
import subprocess
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFont

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
FONT = "C:/Windows/Fonts/meiryo.ttc"
NAMES = {1: "1 無制圧 → 青（自分の側）", 2: "2 無制圧 → 赤（相手）", 3: "3 青の物を赤が取り返す", 4: "4 赤の物を青が取り返す", 5: "5 取り返しの途中で両方が居て止まる"}
# 窓（1600 × 900 の枚・框 fg2）: 結晶の体（内側の光）/ 外周の輪（上の弧の左半分と右半分）
WIN_GEM = ((560, 250, 700, 380), (900, 250, 1040, 380))
WIN_RING = ((420, 118, 760, 146), (840, 118, 1180, 146))


def wall(s):
    m = re.match(r"\[(\d+)\.(\d+)\.(\d+)-(\d+)\.(\d+)\.(\d+):(\d+)\]", s)
    if not m:
        return None
    h, mi, se, ms = int(m.group(4)), int(m.group(5)), int(m.group(6)), int(m.group(7))
    return h * 3600 + mi * 60 + se + ms / 1000.0


def read_log(d):
    """戻り = (枚の一覧 [(試合の秒, ファイル)], 場面 [(番号, 始めの秒, 制圧を始めた秒, 済んだ秒, 止まり (始め, 終わり))], [CC-GLOWMIX] の往復の行)"""
    frames, rig, mix = [], [], []
    for ln in open(os.path.join(d, "XGear5.log"), encoding="utf-8", errors="replace"):
        w = wall(ln)
        if w is None:
            continue
        if "[CC-FRAME] 框" in ln:
            m = re.search(r"file=(\S+)", ln)
            if m:
                frames.append((w, m.group(1)))
        elif "[CC-RIGCAP]" in ln:
            m = re.search(r"t=([\d.]+) (.*)", ln)
            rig.append((w, float(m.group(1)), m.group(2).strip()))
        elif "[CC-GLOWMIX]" in ln and "1 往復" in ln:
            m = re.search(r"t=([\d.]+) 場所 (\d).*?1 往復 ([\d.]+) 秒（残り ([\d.]+) / ([\d.]+) 秒", ln)
            mix.append((float(m.group(1)), int(m.group(2)), float(m.group(3)), float(m.group(4)), float(m.group(5))))
    if not rig:
        raise SystemExit("🔴 [CC-RIGCAP] の行が無い = 場面が流れていない: " + d)
    # 壁時計 → 試合の秒（最初の流しの間の行で 1 次の式）
    first_end = next((i for i, r in enumerate(rig) if "流し終わった" in r[2]), len(rig) - 1)
    rr = rig[:first_end + 1]
    ws = np.array([r[0] for r in rr])
    ts = np.array([r[1] for r in rr])
    k, b = np.polyfit(ws, ts, 1)
    scenes = []
    cur = None
    for w, t, txt in rr:
        m = re.match(r"場面 (\d) (.*)", txt)
        if not m:
            continue
        n, what = int(m.group(1)), m.group(2)
        if what.startswith("始め"):
            cur = {"n": n, "t0": t, "cap": None, "done": None, "stall": [None, None]}
            scenes.append(cur)
        elif cur and what.startswith("制圧を始めた"):
            cur["cap"] = t
        elif cur and what.startswith("両方が居る"):
            cur["stall"][0] = t
        elif cur and what.startswith("止まりが解けた"):
            cur["stall"][1] = t
        elif cur and what.startswith("制圧が済んだ"):
            cur["done"] = t
    fr = [(k * w + b, f) for w, f in frames]
    return fr, scenes, mix, k


def crop_mean(a, box):
    x0, y0, x1, y1 = box
    return a[y0:y1, x0:x1, :3].reshape(-1, 3).astype(np.float64).mean(axis=0)


def name_of(rgb):
    r, g, b = [v / 255.0 for v in rgb]
    h, s, v = colorsys.rgb_to_hsv(r, g, b)
    hd = h * 360.0
    if s < 0.16:
        return "白"
    if 185 <= hd < 252:
        return "青"
    if 252 <= hd < 318:
        return "紫"
    if hd >= 318 or hd < 20:
        return "赤"
    return "他(%d°)" % hd


def measure(d, fr, scenes):
    """場面ごとに、枚の列を読む。戻り = {番号: [(場面の秒, 体の色 2 つの平均, 輪の左, 輪の右, ファイル)]}"""
    out = {}
    for sc in scenes:
        if sc["done"] is None:
            continue
        rows = []
        for t, f in fr:
            if sc["t0"] - 0.05 <= t <= sc["done"] + 1.4:
                p = os.path.join(d, f)
                if not os.path.exists(p):
                    continue
                a = np.asarray(Image.open(p).convert("RGB"))
                gem = (crop_mean(a, WIN_GEM[0]) + crop_mean(a, WIN_GEM[1])) * 0.5
                rows.append((t - sc["cap"], gem, crop_mean(a, WIN_RING[0]), crop_mean(a, WIN_RING[1]), p))
        out[sc["n"]] = rows
    return out


def cycles_of(rows, a_rgb, b_rgb, t_end):
    """体の色を「元の色 → 制圧している側の色」の軸に写した値（0〜1）の谷から谷 = 1 往復。戻り = [(谷の時刻, 往復の秒, 山の値)]"""
    ax = np.array(b_rgb) - np.array(a_rgb)
    den = float(ax @ ax) or 1.0
    tt = np.array([r[0] for r in rows])
    vv = np.array([float((np.array(r[1]) - a_rgb) @ ax) / den for r in rows])
    sel = (tt >= 0.0) & (tt <= t_end)
    tt, vv = tt[sel], vv[sel]
    mins = [i for i in range(1, len(vv) - 1) if vv[i] <= vv[i - 1] and vv[i] < vv[i + 1]]
    # 浅い谷（山との差が小さい）を捨てる
    keep = []
    for i in mins:
        lo = max(0, i - 6)
        hi = min(len(vv), i + 7)
        if vv[lo:hi].max() - vv[i] >= 0.12:
            if keep and tt[i] - tt[keep[-1]] < 0.2:
                if vv[i] < vv[keep[-1]]:
                    keep[-1] = i
                continue
            keep.append(i)
    out = []
    prev_t = 0.0
    prev_i = 0
    for i in keep:
        out.append((tt[i], tt[i] - prev_t, float(vv[prev_i:i + 1].max())))
        prev_t, prev_i = tt[i], i
    return out, tt, vv


def sheet(d, rows, title, path, n=24, t_end=None):
    """コマの一覧: 場面の中から等間隔に n 枚（結晶と輪の所を切り出して並べる）"""
    rows = [r for r in rows if t_end is None or r[0] <= t_end + 1.0]
    idx = np.linspace(0, len(rows) - 1, min(n, len(rows))).astype(int)
    cw, ch = 400, 190
    cols = 6
    font = ImageFont.truetype(FONT, 15)
    W = cols * cw
    H = 30 + ((len(idx) + cols - 1) // cols) * (ch + 20)
    im = Image.new("RGB", (W, H), (18, 18, 22))
    dr = ImageDraw.Draw(im)
    dr.text((8, 5), title, font=font, fill=(240, 240, 240))
    for k, i in enumerate(idx):
        r = rows[i]
        a = Image.open(r[4]).convert("RGB").crop((300, 60, 1300, 535)).resize((cw, ch), Image.LANCZOS)
        x, y = (k % cols) * cw, 30 + (k // cols) * (ch + 20)
        im.paste(a, (x, y))
        dr.text((x + 4, y + ch + 1), "%+.2f 秒 体 %s・輪 %s / %s" % (r[0], name_of(r[1]), name_of(r[2]), name_of(r[3])), font=font, fill=(220, 220, 220))
    im.save(path, quality=88)


def video(after, before, path, fps=15):
    """場面ごとに、左 = 前・右 = 後 を並べた動画（等速・試合の秒で枚を選ぶ）"""
    import imageio_ffmpeg
    tmp = os.path.join(os.path.dirname(path), "_wobvid")
    os.makedirs(tmp, exist_ok=True)
    for f in glob.glob(os.path.join(tmp, "*.jpg")):
        os.remove(f)
    font = ImageFont.truetype(FONT, 20)
    small = ImageFont.truetype(FONT, 15)
    cw, ch = 640, 304
    k = 0
    for n in sorted(after[1].keys()):
        ra = after[1][n]
        rb = before[1].get(n, []) if before else []
        t0 = min(r[0] for r in ra)
        t1 = max(r[0] for r in ra)
        ta = np.array([r[0] for r in ra])
        tb = np.array([r[0] for r in rb]) if rb else None
        steps = int((t1 - t0) * fps)
        for s in range(steps + int(fps * 0.4)):
            t = min(t0 + s / fps, t1)
            im = Image.new("RGB", (cw * 2 + 6, ch + 62), (14, 14, 18))
            dr = ImageDraw.Draw(im)
            for side, (dd, rows, tt) in enumerate(((before[0] if before else None, rb, tb), (after[0], ra, ta))):
                if not rows:
                    continue
                r = rows[int(np.abs(tt - t).argmin())]
                a = Image.open(r[4]).convert("RGB").crop((300, 60, 1300, 535)).resize((cw, ch), Image.LANCZOS)
                im.paste(a, (side * (cw + 6), 34))
            dr.text((8, 5), "場面 " + NAMES.get(n, str(n)), font=font, fill=(245, 245, 245))
            dr.text((8, ch + 38), "前（争奪の間だけ・一定の周期・輪は 2 色）", font=small, fill=(200, 200, 200))
            dr.text((cw + 14, ch + 38), "後（制圧の間・残りで速く・輪は持ち主の色だけ）  %+.1f 秒" % t, font=small, fill=(200, 200, 200))
            im.save(os.path.join(tmp, "f%05d.jpg" % k), quality=90)
            k += 1
    exe = imageio_ffmpeg.get_ffmpeg_exe()
    cmd = [exe, "-y", "-loglevel", "error", "-framerate", str(fps), "-i", os.path.join(tmp, "f%05d.jpg"), "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "27", "-preset", "slow", path]
    subprocess.check_call(cmd)
    print("動画: %s（%d コマ・%.1f 秒・%.2f MB）" % (path, k, k / fps, os.path.getsize(path) / 1e6))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("after")
    ap.add_argument("--before", default="")
    ap.add_argument("--out", default="")
    ap.add_argument("--video", default="")
    ap.add_argument("--tag", default="後")
    ap.add_argument("--only", default="", help="読む場面の番号（例 35）")
    a = ap.parse_args()
    out = a.out or a.after
    os.makedirs(out, exist_ok=True)
    res = {}
    for tag, d in [(a.tag, x) for x in a.after.split(",")] + [("前", x) for x in a.before.split(",") if x]:
        fr, scenes, mix, k = read_log(d)
        rows = measure(d, fr, scenes)
        if a.only:
            rows = {n: r for n, r in rows.items() if str(n) in a.only}
        # 🔴 dir を , で並べる = 後の dir の場面が前の dir の同じ場面を置き換える（撮り足し）。枚が場面の終わりまで届いていない場面は入れない
        full = {}
        for sc in scenes:
            n = sc["n"]
            if n in rows and rows[n] and max(r[0] for r in rows[n]) >= (sc["done"] - sc["cap"]) + 1.0:
                full[n] = rows[n]
            elif n in rows:
                print("🔴 %s 場面 %d: 枚が場面の終わりまで届いていない = 入れない（%s）" % (tag, n, d))
        res.setdefault(tag, (d, {}))[1].update(full)
        rows = full
        print("== %s: %s ｜ 枚 %d・時間の倍率（ログから）%.3f・場面 %d" % (tag, d, len(fr), k, len(scenes)))
        for sc in scenes:
            n = sc["n"]
            if n not in rows or not rows[n]:
                continue
            rr = rows[n]
            dur = sc["done"] - sc["cap"]
            pre = [r for r in rr if r[0] < -0.15]
            post = [r for r in rr if r[0] > dur + 0.4]
            mid = [r for r in rr if 0.0 <= r[0] <= dur]
            a_rgb = np.mean([r[1] for r in pre], axis=0) if pre else rr[0][1]
            b_rgb = np.mean([r[1] for r in post], axis=0) if post else rr[-1][1]
            cy, tt, vv = cycles_of(rr, a_rgb, b_rgb, dur)
            dts = np.diff([r[0] for r in mid]) if len(mid) > 2 else np.array([0.0])
            print("-- 場面 %s ｜ 制圧 %.2f 秒・枚 %d（間隔 中央 %.3f 秒）" % (NAMES.get(n, n), dur, len(mid), float(np.median(dts))))
            print("   体の色: 始め %s (%d,%d,%d) → 終わり %s (%d,%d,%d)" % ((name_of(a_rgb),) + tuple(int(v) for v in a_rgb) + (name_of(b_rgb),) + tuple(int(v) for v in b_rgb)))
            # 色の順 = 振れの小さい順に 5 段へ分けた平均の色の名前
            if len(vv) > 10:
                order = []
                for lo, hi in ((-0.2, 0.15), (0.15, 0.4), (0.4, 0.6), (0.6, 0.85), (0.85, 1.3)):
                    sel = [r[1] for r, v in zip([r for r in rr if 0.0 <= r[0] <= dur], vv) if lo <= v < hi]
                    order.append("%s×%d" % (name_of(np.mean(sel, axis=0)), len(sel)) if sel else "-")
                print("   色の順（元の色の側 → 制圧している側・振れで 5 段に分けた枚の色）: " + " → ".join(order))
                print("   元の色の側に居た枚の割合（振れ < 0.25）: %.0f%% ｜ 振れの最大: 前半 %.2f・後半 %.2f" % (100.0 * float((vv < 0.25).mean()), float(vv[: len(vv) // 2].max()), float(vv[len(vv) // 2:].max())))
            print("   往復（枚から・谷から谷）%d 回: %s" % (len(cy), " ".join("%.2f" % c[1] for c in cy)))
            lg = [m for m in mix if m[1] == 0 and sc["cap"] <= m[0] <= sc["done"] + 0.05]
            print("   往復（[CC-GLOWMIX] の行・コア）%d 回: %s" % (len(lg), " ".join("%.2f" % m[2] for m in lg)))
            # 輪 = 制圧の間の枚の色の名前の数
            cnt = {}
            for r in mid:
                for side in (2, 3):
                    nm = name_of(r[side])
                    cnt[nm] = cnt.get(nm, 0) + 1
            both = sum(1 for r in mid if name_of(r[2]) != name_of(r[3]))
            print("   外周の輪（制圧の間・左と右の窓）: %s ｜ 左と右で色の名前が違う枚 %d / %d" % ("・".join("%s %d" % kv for kv in sorted(cnt.items(), key=lambda kv: -kv[1])), both, len(mid)))
            sheet(d, rr, "%s ｜ 場面 %s" % (tag, NAMES.get(n, n)), os.path.join(out, "wob_%s_scene%d.jpg" % ("after" if tag != "前" else "before", n)), t_end=dur)
    if a.video:
        video(res[a.tag], res.get("前"), a.video)


if __name__ == "__main__":
    main()
