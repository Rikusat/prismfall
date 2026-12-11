import sys, numpy as np, cv2
from PIL import Image, ImageDraw
# usage: chibi_cut.py <sheet> <outdir> <scale> [cx,cy for 5 roles in sheet px]
SRC, OUT, SCALE = sys.argv[1], sys.argv[2], float(sys.argv[3])
import os; os.makedirs(OUT, exist_ok=True)
src = Image.open(SRC).convert('RGB'); a = np.asarray(src).astype(np.int16)
H, W = a.shape[:2]
bg = np.median(np.concatenate([a[:30,:30].reshape(-1,3), a[:30,-30:].reshape(-1,3), a[-30:,:30].reshape(-1,3), a[-30:,-30:].reshape(-1,3)]), 0)
m = (np.abs(a-bg).max(-1) > 22).astype(np.uint8)
k = max(9, W//60)
md = cv2.dilate(m, np.ones((k,k), np.uint8)); n, lab, st, cen = cv2.connectedComponentsWithStats(md, 8)
comps = [i for i in range(1,n) if st[i,4] > (W*H)//400]
comps.sort(key=lambda i: (cen[i][1] > H/2, cen[i][0]))   # top row left->right, then bottom row
names = ['assault','defender','support','operator','jammer']
assert len(comps) >= 5, len(comps)
S = 256
for name, i in zip(names, comps[:5]):
    keep = cv2.dilate((lab==i).astype(np.uint8), np.ones((5,5),np.uint8)) > 0
    iso = np.where(keep[...,None], a, bg.astype(np.int16)).astype(np.uint8)
    ys, xs = np.where((lab==i) & (m>0)); x0,x1,y0,y1 = xs.min(),xs.max(),ys.min(),ys.max()
    w, h = x1-x0, y1-y0; mx, my = (x0+x1)/2, (y0+y1)/2
    s = SCALE*S/max(w,h)                    # scale: the mech's longer side = SCALE x the icon side (wings may be cut by the diamond)
    side = S/s
    big = Image.fromarray(iso)
    pad = int(side)
    canvas = Image.new('RGB', (W+2*pad, H+2*pad), tuple(int(v) for v in bg)); canvas.paste(big, (pad,pad))
    crop = canvas.crop((int(mx-side/2+pad), int(my-side/2+pad), int(mx+side/2+pad), int(my+side/2+pad))).resize((S,S), Image.LANCZOS).convert('RGBA')
    mk = Image.new('L', (S*4,S*4), 0); ImageDraw.Draw(mk).polygon([(S*2,0),(S*4,S*2),(S*2,S*4),(0,S*2)], fill=255)
    crop.putalpha(mk.resize((S,S), Image.LANCZOS))
    crop.save(f'{OUT}/XGEAR_HUD_chibi_{name}.png')
    print(name, 'box', w, h, 'scale', round(s,3))
