# -*- coding: utf-8 -*-
"""tune7 段 B: 操作の試作のランの枚（0.5 秒ごと）から、場面ごとのコマの並びを作る（読むだけ）。

  py -3 -X utf8 tools/look/beta/tune7/scripts/t7_proto_strip.py <ランのフォルダ> <出力.jpg> "<名札>=<試合の秒の始め>:<終わり>[:<コマの数>]" …

  枚の時刻 = ログの「[CC-FLOW-RIG] 枚 …m_NNNNN.png」の行の時刻。試合の秒 = 台本の行「[CC-ROLE-SCRIPT] t=<世界> 試合 <秒>」から世界の時計とのずれを取る。
  各コマの下に、その時刻にいちばん近い [CC-PROTO] の行の「試合の秒・速さ・横すべり・船体の向きと進む向きの差・押しているキー」を書く。1 場面 = 1 行。
"""
import io
import os
import re
import sys

from PIL import Image, ImageDraw, ImageFont

TS = re.compile(r"^\[(\d+)\.(\d+)\.(\d+)-(\d+)\.(\d+)\.(\d+):(\d+)\]")
RS = re.compile(r"\[CC-ROLE-SCRIPT\] t=([0-9.]+) 試合 ([0-9.]+) 打つ")
RF = re.compile(r"\[CC-FLOW-RIG\] 枚 .*?(m_\d+)\.png")
RP = re.compile(r"\[CC-PROTO\] 速さ ([\-0-9.]+) m/s（前後 ([\-0-9.]+)・横 ([\-0-9.]+)）・船体の向き ([\-0-9.]+)°・進む向き ([\-0-9.]+)°（差 ([\-0-9.]+)°）・照準 ([\-0-9.]+)° ｜ W (\d) S (\d) Space (\d) Shift (\d) Ctrl (\d) ｜ 浮いている (\d)・固定 (\d)・跳ね返り (\d+) 回")


def wall(l):
    m = TS.match(l)
    if not m:
        return None
    g = [int(x) for x in m.groups()]
    return g[3] * 3600 + g[4] * 60 + g[5] + g[6] / 1000.0


def font(sz):
    for p in ("C:/Windows/Fonts/meiryo.ttc", "C:/Windows/Fonts/YuGothM.ttc", "C:/Windows/Fonts/msgothic.ttc"):
        if os.path.isfile(p):
            return ImageFont.truetype(p, sz)
    return ImageFont.load_default()


def main():
    d, out = sys.argv[1], sys.argv[2]
    specs = sys.argv[3:]
    off = None            # 試合の秒 = 壁の時刻 − off
    frames, protos = [], []
    for l in io.open(os.path.join(d, "ue.log"), encoding="utf-8", errors="replace"):
        w = wall(l)
        if w is None:
            continue
        m = RS.search(l)
        if m and off is None:
            off = w - float(m.group(2))
        m = RF.search(l)
        if m:
            frames.append((w, m.group(1)))
        m = RP.search(l)
        if m:
            protos.append((w, m.groups()))
    assert off is not None, "台本の行が無い"
    F = font(15)
    cw, ch = 400, 225
    rows = []
    for sp in specs:
        nm, rg = sp.rsplit("=", 1)
        pr = rg.split(":")
        t0, t1 = float(pr[0]), float(pr[1])
        n = int(pr[2]) if len(pr) > 2 else 6
        cand = [(w - off, f) for (w, f) in frames if t0 <= w - off <= t1 and os.path.isfile(os.path.join(d, f + ".png"))]
        if len(cand) > n:
            step = (len(cand) - 1) / float(n - 1)
            cand = [cand[int(round(i * step))] for i in range(n)]
        rows.append((nm, cand))
    ncol = max(len(c) for _, c in rows)
    lab = 24
    W, H = ncol * cw, len(rows) * (ch + lab * 2 + 6)
    img = Image.new("RGB", (W, H), (14, 14, 20))
    dr = ImageDraw.Draw(img)
    for r, (nm, cand) in enumerate(rows):
        y0 = r * (ch + lab * 2 + 6)
        dr.text((6, y0 + 2), nm, fill=(255, 255, 255), font=F)
        for c, (t, f) in enumerate(cand):
            im = Image.open(os.path.join(d, f + ".png")).convert("RGB").resize((cw, ch), Image.LANCZOS)
            img.paste(im, (c * cw, y0 + lab))
            best = min(protos, key=lambda p: abs((p[0] - off) - t)) if protos else None
            txt = "%.1f 秒" % t
            if best and abs((best[0] - off) - t) < 0.6:
                g = best[1]
                keys = "+".join(k for k, v in zip(("W", "S", "Space", "Shift", "Ctrl"), g[7:12]) if v == "1") or "無操作"
                txt += "・%s m/s・横 %s・向きの差 %s°・%s" % (g[0], g[2], g[5], keys)
            dr.text((c * cw + 4, y0 + lab + ch + 2), txt, fill=(210, 220, 235), font=F)
    img.save(out, quality=88)
    print(out, img.size)


if __name__ == "__main__":
    main()
