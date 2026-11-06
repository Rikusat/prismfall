# -*- coding: utf-8 -*-
"""走行の框の見積もり（最終の要素）。ピンホールの射影（n1_camera.proj）。"""
import math
from n1_camera import proj, cam, elev, az_rel, visible_ring, VF, PITCH, HF
import n1_model as m

SUN_AZ, SUN_EL = 180.0, 32.0
def th_pt(r, th):
    t = math.radians(th); return (r*math.cos(t), r*math.sin(t))

def span(C, head, pts):
    sc = [proj(C, head, P) for P in pts]
    sc = [s for s in sc if s is not None]
    if not sc: return None
    return (min(s[1] for s in sc), max(s[1] for s in sc), min(s[0] for s in sc), max(s[0] for s in sc))

def cyl(cx, cy, r, z0, z1, n=12):
    return [(cx + r*math.cos(2*math.pi*k/n), cy + r*math.sin(2*math.pi*k/n), z) for k in range(n) for z in (z0, z1)]

def fmt(nm, sp, note=""):
    if sp is None: return f"   {nm:34s} 画面の後ろ"
    t0, t1, l0, l1 = sp
    inside = (t0 < 100 and t1 > 0 and l0 < 100 and l1 > 0)
    tt0, tt1, ll0, ll1 = max(0, t0), min(100, t1), max(0, l0), min(100, l1)
    s = f"   {nm:34s} 上から {t0:6.1f}〜{t1:6.1f} %（画面内 {tt0:5.1f}〜{tt1:5.1f}）｜ 左から {l0:6.1f}〜{l1:6.1f} %" if inside else f"   {nm:34s} 画面外（上 {t0:.0f}〜{t1:.0f} / 左 {l0:.0f}〜{l1:.0f}）"
    return s + (f" ｜ {note}" if note else "")

def halo_gaps():
    out = []
    for th, w in m.SPOKES:
        half = math.degrees((w/2 + 3)/78)
        out.append((th, half))
    return out

def views():
    V = [("V1 青の出撃点 → 北", (0.0, -184.0), 90.0),
         ("V1r 赤の出撃点 → 南（V1 の鏡映）", (0.0, 184.0), 270.0),
         ("V1' 中央レーン・コアから 82m", (0.0, -82.0), 90.0),
         ("V2 西の側面の道（明るい道）中ほど", (-42.6, -138.2), 119.9),
         ("V3 東の側面の道（暗い道）中ほど", (42.6, -138.2), 60.1),
         ("V4 広場の西の口 → 西（太陽の方位を向く最悪）", (-40.0, 0.0), 180.0)]
    out = []
    for name, M, head in V:
        C = cam(M[0], M[1], head)
        sa = az_rel(C, head, (C[0] + math.cos(math.radians(SUN_AZ)), C[1] + math.sin(math.radians(SUN_AZ)), 0))
        out.append(f"\n{name}  機体 ({M[0]:.1f}, {M[1]:.1f})・向き {head:.1f}°・カメラ ({C[0]:.1f}, {C[1]:.1f}, 1.45)")
        lit = "順光（見える面に日が当たる）" if abs(sa) > 110 else ("横の光（見える面の半分が日向）" if abs(sa) > 70 else "半逆光（見える面の多くが日陰・空が明るい）")
        out.append(f"   太陽: 向きから {sa:+.0f}°（+ = 左）・仰角 {SUN_EL}° → 画面に入らない（上端 +{PITCH+VF/2:.1f}°・加速 108° で +29.7°）｜ {lit}")
        out.append(fmt("コアの芯 r7・0〜30m", span(C, head, cyl(0, 0, 7, 0, 30))))
        out.append(fmt("コアの冠 r12・14〜24m", span(C, head, cyl(0, 0, 12, 14, 24, 24))))
        for R, z in ((22, 36), (34, 44)):
            vr = visible_ring(C, head, 0, 0, R, z)
            out.append(f"   光の輪 R{R}・{z}m                    " + (f"画面内の点 {vr[2]}/{vr[3]} ｜ 上から {vr[0]:.1f}〜{vr[1]:.1f} %" if vr else "画面内に無し"))
        # ハローの水道橋の弧（隙間あり）
        tops, lefts, cnt = [], [], 0
        gaps = halo_gaps()
        for a10 in range(0, 3600, 5):
            a = a10/10
            if any(abs(((a - th + 180) % 360) - 180) <= half for th, half in gaps):
                continue
            for z in (10, 12):
                s = proj(C, head, (78*math.cos(math.radians(a)), 78*math.sin(math.radians(a)), z))
                if s and 0 <= s[0] <= 100 and 0 <= s[1] <= 100:
                    tops.append(s[1]); lefts.append(s[0]); cnt += 1
        out.append(f"   ハローの水道橋（8 弧・10〜12m）      " + (f"上から {min(tops):.1f}〜{max(tops):.1f} % ｜ 左から {min(lefts):.1f}〜{max(lefts):.1f} %（点 {cnt}）" if tops else "画面内に無し"))
        # 口の柱（22m）: 向いている口に近い 2 本
        best = []
        for th, half in gaps:
            for sgn in (-1, 1):
                p = th_pt(78, th + sgn*(half + 1.2))
                sp = span(C, head, cyl(p[0], p[1], 2, 0, 22, 8))
                if sp and sp[0] < 100 and sp[1] > 0 and sp[2] < 100 and sp[3] > 0:
                    best.append((math.hypot(p[0]-C[0], p[1]-C[1]), th, sgn, sp))
        best.sort()
        for d, th, sgn, sp in best[:2]:
            out.append(fmt(f"口の柱（{th}° の口・{'右' if sgn>0 else '左'}）距離 {d:.0f}m", sp))
        out.append(fmt("赤の尖塔 (0,210) 26m", span(C, head, cyl(0, 210, 4, 0, 26))))
        out.append(fmt("青の尖塔 (0,−210) 26m", span(C, head, cyl(0, -210, 4, 0, 26))))
        out.append(fmt("サブ拠点 W の標 (−128,0) 16m", span(C, head, cyl(-128, 0, 1.5, 0, 16))))
        out.append(fmt("サブ拠点 E の標 (128,0) 16m", span(C, head, cyl(128, 0, 1.5, 0, 16))))
        # 側面の道の近くの陰の結晶（9m）と胸壁（1.8m）
        if "側面" in name:
            sx = -1 if M[0] < 0 else 1
            nearest = []
            for t in m.SHADE_T:
                a = m.FA0 + (m.FA1 - m.FA0)*t
                p = (m.FC[0] + (m.FR - 11.5)*math.cos(math.radians(a)), m.FC[1] + (m.FR - 11.5)*math.sin(math.radians(a)))
                if sx > 0: p = (-p[0], p[1])
                sp = span(C, head, cyl(p[0], p[1], 3, 0, 9, 8))
                nearest.append((math.hypot(p[0]-C[0], p[1]-C[1]), t, sp))
            nearest.sort()
            for d, t, sp in nearest[:2]:
                out.append(fmt(f"陰の結晶（t {t:.2f}・9m）距離 {d:.0f}m", sp))
            # 胸壁: 道の内側の縁、カメラからの距離
            dpar = abs(math.hypot(C[0] - (m.FC[0] if sx < 0 else -m.FC[0]), C[1] - m.FC[1]) - (m.FR - 8.5))
            out.append(f"   胸壁 1.8m（内側の縁）                距離 {dpar:.1f}m → その向きで仰角 {math.degrees(math.atan2(0.35, dpar)):.1f}° まで塞ぐ（機体の高さ 1.0m は隠れる・遠景は見える）")
        vr = visible_ring(C, head, 0, 0, 285, 18, n=360); vr0 = visible_ring(C, head, 0, 0, 285, 0, n=360)
        out.append(f"   縁の岩の尾根 r240〜330・頂 18m       " + (f"頂 {vr[0]:.1f}〜{vr[1]:.1f} % ｜ 足 {vr0[0]:.1f}〜{vr0[1]:.1f} %" if vr and vr0 else "無し"))
        for nm, Rr, zlo, zhi in (("遠景 R1 0.9〜1.3km・頂 40〜110m", 1100, 40, 110), ("遠景 R2 1.9〜2.6km・頂 140〜280m", 2200, 140, 280), ("遠景 R3 5〜6.5km・頂 520〜900m", 5700, 520, 900)):
            vlo = visible_ring(C, head, 0, 0, Rr, zlo, n=720); vhi = visible_ring(C, head, 0, 0, Rr, zhi, n=720)
            out.append(f"   {nm:34s}" + (f"頂の帯 {vhi[0]:.1f}〜{vlo[1]:.1f} %" if vlo and vhi else "無し"))
        out.append(fmt("西の巨大構造 3.5km・高さ 900m・幅 1.5km", span(C, head, [(C[0]-3500, C[1]+dy, z) for dy in (-750, 0, 750) for z in (0, 900)])))
        out.append(fmt("東の惑星（仰角 15°・視直径 12°）", span(C, head, [(C[0] + 6000*math.cos(math.radians(15))*math.cos(math.radians(a)), C[1] + 6000*math.cos(math.radians(15))*math.sin(math.radians(a)), 6000*math.sin(math.radians(e))) for a in (-6, 0, 6) for e in (9, 15, 21)])))
        hz = 50 - 50*math.tan(math.radians(-PITCH))/math.tan(math.radians(VF/2))
        out.append(f"   水平線 = 上から {hz:.1f} % ｜ 空 = 0〜（遠景の頂の帯の上）")
    return out

if __name__ == "__main__":
    print("\n".join(views()))
