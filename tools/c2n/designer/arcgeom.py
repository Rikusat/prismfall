# -*- coding: utf-8 -*-
import math
def arc_through(p1, p2, s, outward):
    """p1→p2 の弦を、outward の側（単位ベクトル）へ s だけ膨らませた円弧。中心・半径・角度（東 0 反時計回り）を返す"""
    dx, dy = p2[0]-p1[0], p2[1]-p1[1]
    c = math.hypot(dx, dy)
    R = (c*c/4 + s*s) / (2*s)
    mx, my = (p1[0]+p2[0])/2, (p1[1]+p2[1])/2
    ox, oy = outward
    C = (mx - (R - s)*ox, my - (R - s)*oy)
    a1 = math.degrees(math.atan2(p1[1]-C[1], p1[0]-C[0])) % 360
    a2 = math.degrees(math.atan2(p2[1]-C[1], p2[0]-C[0])) % 360
    lo, hi = sorted((a1, a2))
    if hi - lo > 180: lo, hi = hi, lo + 360
    L = R * math.radians(hi - lo)
    return C, R, lo, hi, c, L
if __name__ == "__main__":
    p1 = (-9.4, -180.0)
    t = math.radians(235); p2 = (108*math.cos(t), 108*math.sin(t))
    d = (p2[0]-p1[0], p2[1]-p1[1]); n = math.hypot(*d); d = (d[0]/n, d[1]/n)
    out = (-d[1], d[0]) if (-d[1]) < 0 else (d[1], -d[0])   # 西向きの法線
    for s in (0.01, 6, 8, 10):
        C, R, lo, hi, c, L = arc_through(p1, p2, s, out)
        print(f"s={s:5.2f}  中心 ({C[0]:.2f},{C[1]:.2f})  R {R:.2f}  角 {lo:.2f}→{hi:.2f}  弦 {c:.2f}  弧 {L:.2f}  外法線 ({out[0]:.3f},{out[1]:.3f})")
