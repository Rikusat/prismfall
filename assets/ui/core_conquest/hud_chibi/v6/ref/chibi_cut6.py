import sys, os, math, numpy as np, cv2
from PIL import Image
SRC, OUT = sys.argv[1], sys.argv[2]; os.makedirs(OUT, exist_ok=True)
src = np.asarray(Image.open(SRC).convert('RGB')).astype(np.float32)
H, W = src.shape[:2]
bg = np.median(np.concatenate([src[:30,:30].reshape(-1,3), src[:30,-30:].reshape(-1,3), src[-30:,:30].reshape(-1,3), src[-30:,-30:].reshape(-1,3)]), 0)
diff = np.abs(src-bg).max(-1)
m = (diff > 22).astype(np.uint8)
md = cv2.dilate(m, np.ones((25,25),np.uint8)); n, lab, st, cen = cv2.connectedComponentsWithStats(md, 8)
comps = sorted([i for i in range(1,n) if st[i,4] > (W*H)//400], key=lambda i: (cen[i][1] > H/2, cen[i][0]))
roles = ['jammer','defender','support','operator','assault']   # v6: the blue-violet spiky mech is the JAMMER, the magenta-silver one is the ASSAULT (Ric 2026-12-12)
CAN, DIA = 384, 256        # canvas / diamond: the diamond is centred, 64 px of room on every side for the popping parts
SCALE = 1.25               # the mech's longer side = 1.25 x the diamond width (Ric 18:47)
INSIDE = 7                 # a sector pop starts this far inside the diamond edge, to cover the frame line
BGIN = np.array([3,4,11], np.float32)
MIRROR = {'assault'}
OFFSET = {'defender':(0,-42)}
# the mech passes THROUGH the frame: the rear half is under the frame line, the front (nose / mouth) half is over it.
# FRONT = direction of the nose (unit vector, y DOWN). The split line goes through the diamond centre, across that direction.
FRONT = {'jammer':(-1,1), 'defender':(0,1), 'support':(-1,1), 'operator':(1,0.8), 'assault':(1,1)}
FEATHER = 5.0
def contrast(rgb, alpha):
    hsv = cv2.cvtColor((rgb/255.0).astype(np.float32), cv2.COLOR_RGB2HSV)
    h, s, v = hsv[...,0], np.clip(hsv[...,1]*1.22,0,1), np.clip(hsv[...,2],0,1)
    v = np.where(v < 0.5, 0.5*(2*v)**1.35, 1-0.5*(2*(1-v))**1.25)
    out = cv2.cvtColor(np.dstack([h,s,v]).astype(np.float32), cv2.COLOR_HSV2RGB)*255
    return np.where(alpha[...,None] > 0, out, rgb)
c = (CAN-1)/2.0
yy, xx = np.mgrid[0:CAN, 0:CAN].astype(np.float32)
dist = (np.abs(xx-c) + np.abs(yy-c) - DIA/2) / math.sqrt(2)
diamond = np.clip(0.5 - dist, 0, 1)
ang = np.degrees(np.arctan2(yy-c, xx-c))
for name, i in zip(roles, comps[:5]):
    comp = lab == i
    keep = cv2.dilate(comp.astype(np.uint8), np.ones((5,5),np.uint8)) > 0
    a = np.clip((diff - 10) / 28.0, 0, 1) * keep
    solid = cv2.morphologyEx(((diff > 18) & keep).astype(np.uint8), cv2.MORPH_CLOSE, np.ones((7,7),np.uint8))
    ff = np.pad(solid,1)*255; mk = np.zeros((H+4,W+4),np.uint8); cv2.floodFill(ff, mk, (0,0), 128)
    a = np.maximum(a, cv2.GaussianBlur((ff[1:-1,1:-1] != 128).astype(np.float32),(0,0),0.8)) * keep
    rgb = np.clip(np.where(a[...,None] > 1e-3, (src - bg*(1-a[...,None]))/np.maximum(a[...,None],1e-3), 0), 0, 255)
    ys, xs = np.where(comp & (m > 0)); x0,x1,y0,y1 = xs.min(),xs.max(),ys.min(),ys.max()
    s = SCALE*DIA/max(x1-x0, y1-y0); mx, my = (x0+x1)/2, (y0+y1)/2
    ox, oy = OFFSET.get(name, (0,0))
    M = np.float32([[-s,0,c+mx*s+ox],[0,s,c-my*s+oy]]) if name in MIRROR else np.float32([[s,0,c-mx*s+ox],[0,s,c-my*s+oy]])
    rgb2 = cv2.warpAffine(rgb, M, (CAN,CAN), flags=cv2.INTER_LANCZOS4, borderValue=0)
    a2 = np.clip(cv2.warpAffine(a.astype(np.float32), M, (CAN,CAN), flags=cv2.INTER_LINEAR, borderValue=0), 0, 1)
    rgb2 = contrast(np.clip(rgb2,0,255), a2)
    # base = the WHOLE mech (never cut) over a dark diamond background
    bgA = diamond[...,None]
    outA = a2 + (1-a2)*diamond
    out_rgb = np.where(outA[...,None] > 1e-4, (rgb2*a2[...,None] + BGIN*(1-a2[...,None])*bgA) / np.maximum(outA[...,None],1e-4), 0)
    base = np.dstack([out_rgb, outA*255]).astype(np.uint8)
    Image.fromarray(base,'RGBA').save(f'{OUT}/XGEAR_HUD_chibi_{name}_base.png')
    fx, fy = FRONT[name]; L = math.hypot(fx, fy); fx, fy = fx/L, fy/L
    side = ((xx-c)*fx + (yy-c)*fy)                       # >0 = the nose side
    front = a2 * np.clip(side/FEATHER + 0.5, 0, 1)
    Image.fromarray(np.dstack([rgb2, front*255]).astype(np.uint8),'RGBA').save(f'{OUT}/XGEAR_HUD_chibi_{name}_front.png')
    print(name, 'front px', int((front>0.5).sum()), 'mech px', int((a2>0.5).sum()))
