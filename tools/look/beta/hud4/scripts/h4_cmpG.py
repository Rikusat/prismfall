# -*- coding: utf-8 -*-
"""HUD4b 段 G: 動く HUD の比べの画 = UE の枚（遅くして 1 秒ごとに撮った）と、見本の動画の同じ時刻のコマを並べる。
  UE の枚の時刻 = ue.log の「[CC-FLOW-RIG] 枚 …m_NNN.png」の時刻 −（動きの始まりの行の時刻）÷ 遅く。
  見本のコマ = ffmpeg で動画のその時刻を 1 枚取り出す（C:/xgear_tools/ffmpeg.exe）。
  使い方:
    py -3 -X utf8 h4_cmpG.py band <UE の撮影の dir> <見本の mp4> <見本の始まりの秒> <遅く> <保つ秒（UE）> <見本の保つ秒> <出力 jpg>
    py -3 -X utf8 h4_cmpG.py seq  <UE の撮影の dir> <見本の mp4> <見本の始まりの秒> <遅く> <始まりの行の型> <切り抜き x0,y0,x1,y1> <出力 jpg> [枚の番号,…]
"""
import os
import re
import subprocess
import sys
from datetime import datetime

from PIL import Image, ImageDraw, ImageFont

FF = "C:/xgear_tools/ffmpeg.exe"
TMP = "C:/xgear_tools/hud4b/mp4f/tmp"
# 🔴 撮影の遅れ: 枚は「[CC-FLOW-RIG] 枚」の行より約 0.40 秒（実時間）遅れて写る（帯の線の長さを伸び方の式で逆算 = shot_G1w の m_002）
DLY = float(os.environ.get("H4_SHOT_DLY", "0.40"))


def logt(s):
    m = re.match(r"\[(\d{4})\.(\d\d)\.(\d\d)-(\d\d)\.(\d\d)\.(\d\d):(\d{3})\]", s)
    if not m:
        return None
    y, mo, d, h, mi, se, ms = (int(x) for x in m.groups())
    return datetime(y, mo, d, h, mi, se, ms * 1000).timestamp()


def shots(d):
    out = {}
    for ln in open(os.path.join(d, "ue.log"), encoding="utf-8", errors="replace"):
        if "[CC-FLOW-RIG] 枚" in ln:
            m = re.search(r"(m_\d+)\.png", ln)
            t = logt(ln)
            if m and t:
                out[m.group(1)] = t + DLY
    return out


def first(d, pat):
    for ln in open(os.path.join(d, "ue.log"), encoding="utf-8", errors="replace"):
        if pat in ln:
            return logt(ln)
    return None


def stamps(d):
    """🔴 直し 10（計器）: 枚に刻んだ HUD の時計（xgear.CCHudStamp 1）を読む → {m_NNN: 秒}。
    左下の 26 升（8 画素・y = 高さ − 44）: 頭の 2 つ = 白と黒の見本 / 次の 24 = ミリ秒の下 24 ビット（下位から）。読めない枚は入れない"""
    import numpy as np
    out = {}
    for f in sorted(os.listdir(d)):
        m = re.match(r"(m_\d+)\.png$", f)
        if not m:
            continue
        a = np.asarray(Image.open(os.path.join(d, f)).convert("L")).astype(float)
        y = a.shape[0] - 40
        v = [a[y - 2:y + 3, 6 + 8 * i:11 + 8 * i].mean() for i in range(26)]
        if v[0] - v[1] < 80:
            continue
        thr = (v[0] + v[1]) / 2.0
        out[m.group(1)] = sum((1 << (i - 2)) for i in range(2, 26) if v[i] > thr) / 1000.0
    return out


def rt_step(d, k):
    """[CC-HUD-SEQ-RT] 段 k の HUD の時計（枚の刻みと同じ時計）"""
    for ln in open(os.path.join(d, "ue.log"), encoding="utf-8", errors="replace"):
        m = re.search(r"\[CC-HUD-SEQ-RT\] 段 %d ｜ HUD の時計 ([\d.]+) 秒" % k, ln)
        if m:
            return float(m.group(1))
    return None


def frame_times(d, pat=None, step=None):
    """(枚 → 秒, 始まりの秒)。刻みが読めて段の時計が在れば刻み（撮影の遅れに依らない）/ 無ければログの時刻 + DLY（前の作り）"""
    if step is not None:
        st, t0 = stamps(d), rt_step(d, step)
        if t0 is not None and len(st) >= 3:
            return st, t0, "刻み"
    return shots(d), first(d, pat), "ログ"


def mock_frame(mp4, t, key, fps=30.0):
    """🔴 直し 11: いちばん近いコマ（前 = ffmpeg の -ss は「その時刻以降の最初のコマ」= 最大 33 ms 後ろへずれた）"""
    os.makedirs(TMP, exist_ok=True)
    tn = round(max(0.0, t) * fps) / fps
    p = os.path.join(TMP, "%s_n%07.3f.png" % (key, tn))
    if not os.path.exists(p):
        subprocess.run([FF, "-hide_banner", "-loglevel", "error", "-y", "-ss", "%.3f" % max(0.0, tn - 0.004), "-i", mp4, "-frames:v", "1", p], check=True)
    return Image.open(p).convert("RGB")


def clean(im):
    """UE の枚の左下の時計の刻み（xgear.CCHudStamp・y = 高さ − 44〜−36・x 4〜212）を、すぐ上の帯で塗る（組の画に写さない）"""
    h = im.size[1]
    im = im.copy()
    im.paste(im.crop((0, h - 58, 230, h - 46)), (0, h - 46))
    return im


def font(sz):
    try:
        return ImageFont.truetype("C:/Windows/Fonts/meiryo.ttc", sz)
    except Exception:
        return None


def strip(rows, box, out, k=1.0):
    w = int((box[2] - box[0]) * k)
    h = int((box[3] - box[1]) * k)
    hd = 26
    o = Image.new("RGB", (w * 2 + 12, (h + hd) * len(rows) + 30), (12, 12, 16))
    d = ImageDraw.Draw(o)
    f = font(17)
    d.text((6, 4), "左 = ゲーム（UE・遅くして撮った枚）", fill=(240, 240, 120), font=f)
    d.text((w + 18, 4), "右 = 見本の動画の同じ時刻", fill=(240, 240, 120), font=f)
    for i, (lab, a, b) in enumerate(rows):
        y = 30 + i * (h + hd)
        d.text((6, y + 3), lab, fill=(235, 235, 240), font=f)
        o.paste(clean(a).crop(box).resize((w, h), Image.LANCZOS), (0, y + hd))
        o.paste(b.crop(box).resize((w, h), Image.LANCZOS), (w + 12, y + hd))
    o.save(out, quality=90)
    print("written", out, o.size, len(rows), "組")


def main():
    mode = sys.argv[1]
    if mode == "band":
        d, mp4, m0, slow, hold_ue, hold_mk, out = sys.argv[2:9]
        m0, slow, hold_ue, hold_mk = float(m0), float(slow), float(hold_ue), float(hold_mk)
        sh, t0, how = frame_times(d, "[CC-H4BAND] 出した", 1)   # 🔴 直し 10: 刻みが在れば刻み（段 1 = 帯の口を変えた段）
        print("  時刻 =", how)
        rows = []
        for name in sorted(sh):
            tau = (sh[name] - t0) / slow
            if tau < 0 or tau > 0.62 + hold_ue + 0.45:
                continue
            ex = 0.62 + hold_ue
            tm = m0 + (tau if tau < ex else 0.62 + hold_mk + (tau - ex))
            lab = "%s  帯の時刻 %.2f 秒%s ｜ 見本 %.2f 秒" % (name, tau, "（出ていく）" if tau >= ex else "", tm)
            rows.append((lab, Image.open(os.path.join(d, name + ".png")).convert("RGB"), mock_frame(mp4, tm, "band")))
        strip(rows, (470, 236, 1450, 362), out)
    elif mode == "seq":
        # 引数 9・10 = 見本の時刻の範囲（この範囲の枚だけ・省略 = 全部）/ 11 = 枚の名前（カンマ区切り）
        d, mp4, m0, slow, pat, bx, out = sys.argv[2:9]
        lo = float(sys.argv[9]) if len(sys.argv) > 9 else -1e9
        hi = float(sys.argv[10]) if len(sys.argv) > 10 else 1e9
        pick = sys.argv[11].split(",") if len(sys.argv) > 11 else None
        m0, slow = float(m0), float(slow)
        box = tuple(int(v) for v in bx.split(","))
        stp = int(os.environ["H4_STEP"]) if os.environ.get("H4_STEP") else None   # 🔴 直し 10: 刻みで読む段（勝利 = 1）/ 無い = ログの時刻
        sh, t0, how = frame_times(d, pat, stp)
        print("  時刻 =", how)
        rows = []
        for name in sorted(sh):
            if pick and name not in pick:
                continue
            tau = (sh[name] - t0) / slow
            if tau < -0.05:
                continue
            tm = m0 + tau
            if tm < lo or tm > hi:
                continue
            rows.append(("%s  動きの時刻 %.2f 秒 ｜ 見本 %.2f 秒" % (name, tau, tm), Image.open(os.path.join(d, name + ".png")).convert("RGB"), mock_frame(mp4, tm, os.path.basename(mp4)[12:20])))
        k = 1.0 if (box[2] - box[0]) <= 1000 else 0.5
        strip(rows, box, out, k)


if __name__ == "__main__":
    main()
