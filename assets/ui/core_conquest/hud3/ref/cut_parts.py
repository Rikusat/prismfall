import numpy as np, cv2, os, sys
from PIL import Image
SRC, OUT = sys.argv[1], sys.argv[2]
os.makedirs(OUT+'/parts', exist_ok=True); os.makedirs(OUT+'/backs', exist_ok=True)
im = np.asarray(Image.open(SRC).convert('RGB')).astype(np.float32)
B = np.array([0,2,16], np.float32)
PAD = 12
P = {  # name: list of boxes (x,y,w,h) in the sheet, merged
 'score_plate':[(26,44,754,96)],
 'coremark_blue':[(792,54,70,70)], 'coremark_red':[(869,53,72,72)], 'coremark_neutral':[(949,55,69,68)],
 'capture_bar':[(1053,63,581,60)],
 'ally_row':[(32,180,380,107)],
 'killlog_row':[(432,190,365,33),(434,244,363,35)],
 'destroyed_glyph':[(819,194,86,80)],
 'player_panel':[(933,149,371,170)],
 'bar_track':[(1322,176,313,31)], 'bar_hp':[(1322,212,313,40)], 'bar_shield':[(1322,250,313,42)],
 'currency_plate':[(37,348,422,90)], 'hsh_coin':[(483,345,97,98)],
 'item_slot':[(610,328,169,137)], 'item_slot_selected':[(792,312,201,166)],
 'item_icon_shield_plus':[(1022,340,103,109)], 'item_icon_shield':[(1174,339,104,110)], 'item_icon_clock':[(1326,343,103,103)],
 'relic_icon':[(1478,332,122,122)],
 'cart_strip':[(35,476,517,103)], 'cart_icon':[(583,492,87,69)],
 'keycap':[(703,497,103,62)], 'keycap_selected':[(826,483,129,88)],
 'gather_strip':[(967,474,673,108)],
 'respawn_ring_track':[(229,614,259,260)], 'respawn_ring_blue':[(574,594,296,298)], 'respawn_ring_red':[(937,595,299,301)],
 'respawn_socket':[(1319,681,118,115)],
}
# frames that get a dark glass backing (interior of the outline)
BACK = ['ally_row','player_panel','currency_plate','item_slot','item_slot_selected','cart_strip','keycap','keycap_selected','gather_strip','capture_bar','score_plate']
FLOOR = 5.0
info = []
for name, boxes in P.items():
    x0=min(b[0] for b in boxes)-PAD; y0=min(b[1] for b in boxes)-PAD
    x1=max(b[0]+b[2] for b in boxes)+PAD; y1=max(b[1]+b[3] for b in boxes)+PAD
    x0=max(x0,0); y0=max(y0,0); x1=min(x1,im.shape[1]); y1=min(y1,im.shape[0])
    C = im[y0:y1, x0:x1]
    diff = np.clip(C - B, 0, None)
    a = (diff / (255.0 - B)).max(-1)
    a = np.clip((a*255.0 - FLOOR)/(255.0 - FLOOR), 0, 1)
    # keep only this part: zero alpha outside the dilated union of its boxes (neighbours' glow stays out)
    keep = np.zeros(a.shape, np.uint8)
    for bx,by,bw,bh in boxes:
        keep[max(by-PAD+2-y0,0):by+bh+PAD-2-y0, max(bx-PAD+2-x0,0):bx+bw+PAD-2-x0] = 1
    a = a*keep
    F = np.where(a[...,None] > 1e-3, (C - B*(1-a[...,None]))/np.maximum(a[...,None],1e-3), 0)
    out = np.dstack([np.clip(F,0,255), a*255]).astype(np.uint8)
    Image.fromarray(out,'RGBA').save(f'{OUT}/parts/XGEAR_HUD3_{name}.png')
    info.append((name, x1-x0, y1-y0))
    if name in BACK:
        line = (a > 0.30).astype(np.uint8)
        k = 31 if name=='score_plate' else 5
        line = cv2.morphologyEx(line, cv2.MORPH_CLOSE, np.ones((k,k),np.uint8))   # seal small gaps (and the open top of the score plate)
        h_,w_ = line.shape
        ff = np.pad(line,1)*255
        mask = np.zeros((h_+4,w_+4),np.uint8)
        cv2.floodFill(ff, mask, (0,0), 128)
        region = (ff[1:-1,1:-1]!=128).astype(np.uint8)          # line + everything it encloses
        n,lab,st,_ = cv2.connectedComponentsWithStats(region,8)
        fill = np.zeros_like(region)
        for i in range(1,n):
            if st[i,4] > 1500: fill[lab==i]=1
        if fill.sum()>0:
            fill = cv2.erode(fill, np.ones((5,5),np.uint8))       # sit just inside the glowing line
            soft = cv2.GaussianBlur(fill.astype(np.float32),(0,0),1.2)
            back = np.zeros((h_,w_,4),np.uint8); back[...,0]=5; back[...,1]=6; back[...,2]=14
            back[...,3] = (np.clip(soft,0,1)*255).astype(np.uint8)   # full alpha; the game sets the opacity
            Image.fromarray(back,'RGBA').save(f'{OUT}/backs/XGEAR_HUD3_{name}_back.png')
for r in info: print('%-24s %4d x %4d' % r)
