# -*- coding: utf-8 -*-
"""技の VFX の抜けを埋める回: 批評の材料（目隠し）を作る。撮影（run_s1.py --set gapA|gapB・同じランの中の 版 gap0 / gap1 / gapneg）→ 場面ごとの「コマの並び」の頁
   → 批評役ごとの置き場へ、組の名前（P・Q・R）だけで写す。答えの鍵はリポジトリの外（C:/xgear_tools/vfx_s1_keys/<round>_key.json）。
   py -3 -X utf8 tools/look/beta/vfx_m1/gap_crit.py --round gr1_A --group A --src C:/xgear_tools/vfx_m1/gcA1,C:/… --assign "c1=gap1,gap0,gapneg;c2=gapneg,gap1,gap0"
   出力: C:/xgear_tools/vfx_m1/crit/<round>/<批評役>/<P|Q|R>/p<n>.jpg・CRITERIA.md（版の名前・組の意味・線は入れない）"""
import argparse
import glob
import json
import os
import re
import runpy
import shutil
import sys

from PIL import Image, ImageDraw, ImageFont

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
HERE = os.path.dirname(os.path.abspath(__file__))
RS = runpy.run_path(os.path.join(HERE, "..", "vfx_s1", "run_s1.py"), run_name="not_main")
# 組 = ロール（gap_design.md の G1〜G36 を場面へ）。説明は版に依らない文（誰が何をした場面か）だけ
GROUPS = {
    "A": [("g07", "場面 1: 自分（手前・突撃）が装甲を割る技を使い、相手（赤）に連射を当てる（相手の装甲が割れた状態・自分の砲の構え）"),
          ("g16", "場面 2: 相手（赤・突撃）が自分（手前）へ突進してぶつかる"),
          ("g14", "場面 3: 相手（赤・突撃）が周りへの衝撃を使い、近くの味方（右の青）が当たって押し出される"),
          ("g18", "場面 4: 自分（突撃）が周りへの衝撃を使う。その後 6 秒、自分のチームが拠点を取る速さが 2 倍になる"),
          ("g19", "場面 5: 自分（突撃）が照準を絞る（主観の画へ寄る）")],
    "D": [("g08", "場面 1: 自分（手前・守り）が足止めの区画を出し、中の相手（赤）が遅くなる"),
          ("g15", "場面 2: 相手（赤・守り）が結晶の天蓋を出し、自分がその天蓋へ連射を当てる"),
          ("g20", "場面 3: 自分（守り）の重い砲の弾が床に当たる（爆風）"),
          ("g21", "場面 4: 自分（守り）の進む結晶の壁が、前の相手（赤）を押していく"),
          ("g22", "場面 5: 自分（守り）の進む結晶の壁の、外側の節が割れて落ちる")],
    "S": [("g01", "場面 1: 自分（手前・支援）が味方（右の青）へ回復のビームを当て続ける"),
          ("g23", "場面 2: 自分の回復のビームが切れる"),
          ("g10", "場面 3: 相手（赤・支援）が麻痺のビームを自分（手前）に当て続け、自分が麻痺する"),
          ("g11", "場面 4: 自分（支援）が麻痺のビームを相手（赤）に当て続け、相手が麻痺する"),
          ("g24", "場面 5: 相手の麻痺が切れ、麻痺のビームも切れる（切れた後しばらく麻痺しない）"),
          ("g25", "場面 6: 麻痺が切れた後の相手（しばらく麻痺しない間）"),
          ("g27", "場面 7: 自分（支援）が回復の区画を出す（区画の中の自分と味方）"),
          ("g02", "場面 8: 自分（支援）が速く走れる道を前へ敷く（敷いた直後・効き始める前）"),
          ("g03", "場面 9: 道が効いている間（道の上に味方の青と相手の赤が居る）"),
          ("g29", "場面 10: 道が終わる")],
    "O": [("g04", "場面 1: 自分（手前・偵察）が索敵の波を出し、相手（赤）が見つかる"),
          ("g33", "場面 2: 結晶の壁の向こうの相手（赤）を、索敵の波で見つける"),
          ("g32", "場面 3: 索敵の波を出すが、近くに相手が居ない"),
          ("g05", "場面 4: 自分（偵察）が追尾のドローンを出し、ドローンが相手（赤）へ飛んで張り付く"),
          ("g06", "場面 5: ドローンが相手に張り付いている間"),
          ("g35", "場面 6: ドローンが張り付いた相手が倒れ、ドローンが消える"),
          ("g30", "場面 7: 相手（赤・偵察）が飛び上がって飛んでいる"),
          ("g12", "場面 8: 自分（偵察）の着地の予定の場所（味方の画面だけに出る印）"),
          ("g31", "場面 9: 自分（偵察）が飛んでいる間に力が切れ、降りる場所を指す間")],
    "J": [("g13", "場面 1: 自分（手前・攪乱）が妨害の波を出し、相手（赤）が技を封じられる"),
          ("g36", "場面 2: 自分（攪乱）が透明になり、相手の弾に当たって透明が解け、しばらく透明になれない")],
}


ZOOM = {'g07': (0.05, 0.25, 0.45, 0.6), 'g16': (0.05, 0.2, 0.85, 0.9), 'g14': (0.3, 0.25, 0.75, 0.6), 'g18': (0.15, 0.45, 0.85, 0.95), 'g19': (0.15, 0.1, 0.85, 0.9), 'g08': (0.1, 0.25, 0.5, 0.6), 'g15': (0.0, 0.05, 0.6, 0.65), 'g20': (0.15, 0.3, 0.75, 0.75), 'g21': (0.1, 0.2, 0.75, 0.75), 'g22': (0.0, 0.1, 1.0, 0.8), 'g01': (0.3, 0.15, 0.85, 0.65), 'g23': (0.3, 0.15, 0.85, 0.65), 'g10': (0.1, 0.2, 0.8, 0.95), 'g11': (0.35, 0.25, 0.65, 0.55), 'g24': (0.35, 0.25, 0.65, 0.55), 'g25': (0.35, 0.25, 0.65, 0.55), 'g27': (0.15, 0.3, 0.9, 0.95), 'g02': (0.1, 0.3, 0.9, 0.95), 'g03': (0.1, 0.25, 0.9, 0.95), 'g29': (0.1, 0.25, 0.9, 0.95), 'g04': (0.0, 0.2, 1.0, 0.65), 'g33': (0.1, 0.2, 0.6, 0.6), 'g32': (0.0, 0.2, 1.0, 0.65), 'g05': (0.3, 0.15, 0.7, 0.6), 'g06': (0.35, 0.2, 0.65, 0.55), 'g35': (0.35, 0.2, 0.65, 0.55), 'g30': (0.0, 0.0, 0.6, 0.7), 'g12': (0.2, 0.3, 0.8, 0.8), 'g31': (0.0, 0.2, 1.0, 1.0), 'g13': (0.1, 0.2, 0.5, 0.6), 'g36': (0.15, 0.45, 0.85, 1.0)}   # 主な所の拡大の箱（画の割合）= 機体に掛かった状態の模様を批評役が読める大きさに



_BT = {}


def burst_ms(p):
    """枚の撮った時刻（場面の頭 = 状態の命令からの ms）を、撮影のログの [CC-BURST] の行から読む（無ければ None）
       技の抜けを埋める回 r2: 計算（t0 + i × (gap + 1) / 30）は実際の間隔（gap + 2 コマ）と 1 コマずつずれていた"""
    d = os.path.dirname(p)
    if d not in _BT:
        t = {}
        lg = os.path.join(d, "XGear5.log")
        if os.path.exists(lg):
            for ln in open(lg, encoding="utf-8", errors="replace"):
                m = re.search(r"\[CC-BURST\] ra_B(\d+) k=(\d+) .*?(\d+\.\d+) 秒", ln)
                if m:
                    t[(int(m.group(1)), int(m.group(2)))] = float(m.group(3))
        _BT[d] = t
    m = re.search(r"_ra_B(\d+)(?:_k(\d+))?\.png$", os.path.basename(p))
    if not m:
        return None
    v = _BT[d].get((int(m.group(1)), int(m.group(2) or 0)))
    return None if v is None else int(round(v * 1000))

def font(px):
    for f in (r"C:\Windows\Fonts\meiryo.ttc", r"C:\Windows\Fonts\YuGothM.ttc", r"C:\Windows\Fonts\msgothic.ttc"):
        if os.path.exists(f):
            return ImageFont.truetype(f, px)
    return ImageFont.load_default()


def scene_def():
    out = {}
    for nm, lst in RS["SETS"].items():
        if nm.startswith("gap"):
            for sc in lst:
                out[sc[0]] = sc
    return out


def frames_for(srcs, look, sc):
    for d in srcs:
        st = open(os.path.join(d, "states.txt"), encoding="utf-8").read().split(",")
        k = next((i for i, s in enumerate(st) if s == "%s:%s" % (look, sc)), None)
        if k is None:
            continue
        fs = glob.glob(os.path.join(d, "frame_*_ra_B%d.png" % k)) + glob.glob(os.path.join(d, "frame_*_ra_B%d_k*.png" % k))
        fs.sort(key=lambda p: int(p.rsplit("_k", 1)[1].split(".")[0]) if "_k" in os.path.basename(p) else 0)
        return fs
    return []


def page(fs, cap, sd, w, cols, crop, fnt, fnt2, fps=30.0, zoom=None):
    t0 = sd[2] if sd else 0.0
    gap = sd[5] if sd and len(sd) > 5 else 0
    ims = []
    x0, y0, x1, y1 = crop
    for i, p in enumerate(fs[:8]):
        im = Image.open(p).convert("RGB")
        W, H = im.size
        im = im.crop((int(W * x0), int(H * y0), int(W * x1), int(H * y1)))
        im = im.resize((w, int(w * im.height / im.width)), Image.LANCZOS)
        d = ImageDraw.Draw(im)
        d.rectangle((0, 0, 86, 22), fill=(0, 0, 0))
        bm = burst_ms(p)
        d.text((4, 1), "%d ms" % (bm if bm is not None else int(round((t0 + i * (gap + 1) / fps) * 1000))), fill=(255, 255, 255), font=fnt2)
        ims.append(im)
    if not ims:
        return None
    zs = []
    if zoom:
        zx0, zy0, zx1, zy1 = zoom
        for i, p in list(enumerate(fs[:8]))[1::2][:cols] or list(enumerate(fs[:1])):
            im = Image.open(p).convert("RGB")
            W, H = im.size
            im = im.crop((int(W * zx0), int(H * zy0), int(W * zx1), int(H * zy1)))
            im = im.resize((w, int(w * im.height / im.width)), Image.LANCZOS)
            d = ImageDraw.Draw(im)
            d.rectangle((0, 0, 86, 22), fill=(0, 0, 0))
            bm = burst_ms(p)
            d.text((4, 1), "%d ms" % (bm if bm is not None else int(round((t0 + i * (gap + 1) / fps) * 1000))), fill=(255, 255, 255), font=fnt2)
            zs.append(im)
    ch = ims[0].height
    rows = (len(ims) + cols - 1) // cols
    zh = max((z.height for z in zs), default=0)
    out = Image.new("RGB", (cols * w, 34 + rows * ch + ((30 + zh) if zs else 0)), (12, 12, 14))
    dr = ImageDraw.Draw(out)
    dr.text((8, 5), cap + "（左上から右へ・各コマの左上 = 場面の頭からの ms）", fill=(240, 240, 240), font=fnt)
    for i, im in enumerate(ims):
        out.paste(im, ((i % cols) * w, 34 + (i // cols) * ch))
    if zs:
        y = 34 + rows * ch
        dr.text((8, y + 5), "拡大（同じコマの主な所）", fill=(240, 220, 120), font=fnt)
        for i, z in enumerate(zs):
            out.paste(z, (i * w, y + 30))
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--round", required=True)
    ap.add_argument("--group", required=True)
    ap.add_argument("--src", required=True)
    ap.add_argument("--assign", required=True)
    ap.add_argument("--w", type=int, default=430)
    ap.add_argument("--cols", type=int, default=4)
    ap.add_argument("--crop", default="0.0,0.04,1.0,0.96")
    ap.add_argument("--root", default="C:/xgear_tools/vfx_m1/crit")
    ap.add_argument("--key", default="C:/xgear_tools/vfx_s1_keys")
    ap.add_argument("--criteria", default=os.path.join(HERE, "CRITERIA_gap.md"))
    a = ap.parse_args()
    srcs = [s for s in a.src.split(",") if s]
    sdef = scene_def()
    fnt, fnt2 = font(17), font(15)
    crop = [float(v) for v in a.crop.split(",")]
    looks = sorted({v for item in a.assign.split(";") for v in item.split("=")[1].split(",")})
    pages = {}
    for lk in looks:
        pages[lk] = []
        for sc, cap in GROUPS[a.group]:
            fs = frames_for(srcs, lk, sc)
            if not fs:
                print("🔴 枚が無い:", lk, sc); return 1
            pages[lk].append(page(fs, cap, sdef.get(sc), a.w, a.cols, crop, fnt, fnt2, zoom=ZOOM.get(sc)))
    rdir = os.path.join(a.root, a.round)
    if os.path.isdir(rdir):
        shutil.rmtree(rdir)
    key = {"round": a.round, "group": a.group, "critics": {}, "scenes": [sc for sc, _ in GROUPS[a.group]]}
    for item in a.assign.split(";"):
        c, vs = item.split("=")
        key["critics"][c] = {}
        for lab, lk in zip("PQRS", vs.split(",")):
            od = os.path.join(rdir, c, lab)
            os.makedirs(od, exist_ok=True)
            for pi, im in enumerate(pages[lk]):
                im.save(os.path.join(od, "p%d.jpg" % (pi + 1)), quality=88)
            key["critics"][c][lab] = lk
        shutil.copy(a.criteria, os.path.join(rdir, c, "CRITERIA.md"))
    os.makedirs(a.key, exist_ok=True)
    json.dump(key, open(os.path.join(a.key, "%s_key.json" % a.round), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print("ok", rdir, "頁", len(GROUPS[a.group]), "版", looks)


if __name__ == "__main__":
    sys.exit(main())
