import math, os, sys, colorsys
import cairocffi as cairo
import numpy as np
from PIL import Image, ImageFilter
OUT = sys.argv[1]; os.makedirs(OUT, exist_ok=True)
S = 256; C = S/2
def hsv(h,s,v): return colorsys.hsv_to_rgb(h/360,s,v)
TEAM = {  # same colour rule as the v4 icons (score-plate red-black / blue-black)
  'blue': dict(body=hsv(213,0.96,0.95), core=hsv(207,0.42,1.0)),
  'red':  dict(body=hsv(351,0.96,0.95), core=hsv(348,0.42,1.0)),
}
def P(r,deg): a=math.radians(deg); return (C+r*math.cos(a), C+r*math.sin(a))   # deg: 0=right, 90=down
def line(r0,r1,deg,w): return ('line',P(r0,deg),P(r1,deg),w)
def seg(p0,p1,w): return ('line',(C+p0[0],C+p0[1]),(C+p1[0],C+p1[1]),w)
def arc(r,d0,d1,w): return ('arc',r,math.radians(d0),math.radians(d1),w)
def tri(pts): return ('poly',[(C+x,C+y) for x,y in pts])
def dot(r): return ('dot',r)
def rot(pts,deg):
    a=math.radians(deg); ca,sa=math.cos(a),math.sin(a)
    return [(x*ca-y*sa, x*sa+y*ca) for x,y in pts]

R = {}
# assault (rifle, precise): long ticks with an open centre, small dot, thin diagonal arcs
R['assault'] = [line(28,64,d,6) for d in (0,90,180,270)] + [dot(4)] + [arc(84,d-20,d+20,4) for d in (45,135,225,315)]
# defender (shotgun, spread): heavy diagonal arcs that show the spread, short inner ticks, dot
R['defender'] = [arc(94,d-28,d+28,9) for d in (45,135,225,315)] + [line(30,46,d,5) for d in (0,90,180,270)] + [dot(4)]
# support (beam): broken plus with an open centre, thin ring arcs, outer spikes
R['support'] = [line(20,40,d,8) for d in (0,90,180,270)] + [arc(68,d-30,d+30,4) for d in (45,135,225,315)] + [line(78,106,d,5) for d in (0,90,180,270)]
# jammer: four inward triangles and the radial lines from their bases only (Ric 2026-12-10), no dot
R['jammer'] = []
for d in (0,90,180,270):
    R['jammer'].append(tri(rot([(34,0),(56,-13),(56,13)],d)))
    R['jammer'].append(line(62,104,d,4))
# operator (scan / long range): side brackets, top marker, ranging ladder BELOW the centre only, bottom scale, dot, side ticks
op = [arc(90,-38,38,5), arc(90,142,218,5), tri([(0,-92),(-10,-110),(10,-110)]), dot(4),
      line(30,48,0,4), line(30,48,180,4), seg((0,30),(0,96),4)]
for i,y in enumerate((46,60,74,88)):
    hw = 10 if i%2==0 else 6
    op.append(seg((-hw,y),(hw,y),3))
op.append(arc(114,62,118,3))
for d in (66,78,90,102,114):
    op.append(line(114,121 if d==90 else 118,d,3))
R['operator'] = op

def render(shapes, rgba, extra, fill_alpha=None):
    surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, S, S); ctx = cairo.Context(surf)
    ctx.set_line_cap(cairo.LINE_CAP_ROUND); ctx.set_line_join(cairo.LINE_JOIN_ROUND)
    ctx.set_source_rgba(*rgba)
    for sh in shapes:
        k = sh[0]
        if k=='line':
            _,p0,p1,w = sh; ctx.set_line_width(max(w+extra,0.6)); ctx.move_to(*p0); ctx.line_to(*p1); ctx.stroke()
        elif k=='arc':
            _,r,a0,a1,w = sh; ctx.new_sub_path(); ctx.set_line_width(max(w+extra,0.6)); ctx.arc(C,C,r,a0,a1); ctx.stroke()
        elif k in ('poly','dot'):
            if k=='poly':
                pts = sh[1]; ctx.move_to(*pts[0]); [ctx.line_to(*p) for p in pts[1:]]; ctx.close_path()
            else:
                ctx.new_sub_path(); ctx.arc(C,C,sh[1],0,2*math.pi)
            if extra>=0:
                ctx.fill_preserve(); ctx.set_line_width(max(extra,0.01)) ; ctx.stroke() if extra>0 else ctx.new_path()
            else:
                # core pass on filled shapes: inset by drawing a smaller copy
                ctx.new_path()
                if k=='poly':
                    cx = sum(p[0] for p in pts)/len(pts); cy = sum(p[1] for p in pts)/len(pts)
                    q = [(cx+(x-cx)*0.55, cy+(y-cy)*0.55) for x,y in pts]
                    ctx.move_to(*q[0]); [ctx.line_to(*p) for p in q[1:]]; ctx.close_path(); ctx.fill()
                else:
                    ctx.arc(C,C,max(sh[1]*0.55,1),0,2*math.pi); ctx.fill()
    buf = np.frombuffer(surf.get_data(), np.uint8).reshape(S,S,4).astype(float)/255  # BGRA premultiplied
    return np.dstack([buf[...,2],buf[...,1],buf[...,0],buf[...,3]])

def over(dst, src):  # premultiplied over
    a = src[...,3:4]; return src + dst*(1-a)

for team,col in TEAM.items():
    for role,shapes in R.items():
        acc = np.zeros((S,S,4))
        g = render(shapes, (*col['body'],1.0), 12)                       # glow: blurred, faint
        gi = Image.fromarray((g*255).astype(np.uint8),'RGBA').filter(ImageFilter.GaussianBlur(7))
        g = np.asarray(gi).astype(float)/255*0.55
        acc = over(acc, g)
        acc = over(acc, render(shapes, (0.02,0.02,0.06,0.78), 7))         # dark edge: readable on bright floors
        acc = over(acc, render(shapes, (*col['body'],1.0), 0))            # body: deep team colour
        acc = over(acc, render(shapes, (*col['core'],0.95), -3.6))        # thin bright core
        a = acc[...,3:4]; rgb = np.where(a>1e-4, acc[...,:3]/np.maximum(a,1e-4), 0)
        out = np.dstack([rgb, a[...,0]])
        Image.fromarray((np.clip(out,0,1)*255+0.5).astype(np.uint8),'RGBA').save(os.path.join(OUT,f'XGEAR_HUD_crosshair_{team}_{role}.png'))
print('done')
