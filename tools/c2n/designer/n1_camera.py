# -*- coding: utf-8 -*-
"""走行中のカメラ（製品）から何が見えるか — 解析的な射影（ピンホール）で画面の上下の % を出す。
カメラ: 機体の 3m 後ろ・高さ 1.45m・俯角 −8°・水平画角 88°・16:9（ブリーフの事実）。
座標 = n1_layout と同じ（m・原点 = コア・x 東・y 北・角度 = 東 0 反時計回り）。太陽 = 西（180°）・仰角 32°。
"""
import math
HF = 88.0
VF = math.degrees(2 * math.atan(math.tan(math.radians(HF / 2)) * 9 / 16))
PITCH = -8.0
CAM_BACK, CAM_H = 3.0, 1.45
SUN_AZ, SUN_EL = 180.0, 32.0

def cam(mx, my, head):
    h = math.radians(head)
    return (mx - CAM_BACK * math.cos(h), my - CAM_BACK * math.sin(h), CAM_H)

def proj(C, head, P, pitch=PITCH, hf=HF):
    vf = math.degrees(2 * math.atan(math.tan(math.radians(hf / 2)) * 9 / 16))
    h, p = math.radians(head), math.radians(pitch)
    f = (math.cos(p) * math.cos(h), math.cos(p) * math.sin(h), math.sin(p))
    r = (math.sin(h), -math.cos(h), 0.0)
    u = (-math.sin(p) * math.cos(h), -math.sin(p) * math.sin(h), math.cos(p))
    d = (P[0] - C[0], P[1] - C[1], P[2] - C[2])
    df = sum(a * b for a, b in zip(d, f))
    if df <= 0.01:
        return None
    xn = sum(a * b for a, b in zip(d, r)) / df / math.tan(math.radians(hf / 2))
    yn = sum(a * b for a, b in zip(d, u)) / df / math.tan(math.radians(vf / 2))
    return (50 + 50 * xn, 50 - 50 * yn)  # 画面の 左から % / 上から %

def elev(C, P):
    d = math.hypot(P[0] - C[0], P[1] - C[1])
    return math.degrees(math.atan2(P[2] - C[2], d)), d

def az_rel(C, head, P):
    a = math.degrees(math.atan2(P[1] - C[1], P[0] - C[0]))
    return (a - head + 540) % 360 - 180   # 左 = +

def row(name, C, head, pts):
    """pts = 物の代表点の並び。画面の上下 % の範囲・左右 % の範囲・仰角の範囲を出す"""
    sc = [proj(C, head, P) for P in pts]
    sc = [s for s in sc if s is not None]
    els = [elev(C, P)[0] for P in pts]
    ds = [elev(C, P)[1] for P in pts]
    if not sc:
        return f"   {name:30s} 画面の後ろ"
    tops = [s[1] for s in sc]; lefts = [s[0] for s in sc]
    vis = "画面内" if (min(tops) < 100 and max(tops) > 0 and min(lefts) < 100 and max(lefts) > 0) else "画面外"
    return (f"   {name:30s} 距離 {min(ds):6.0f}〜{max(ds):6.0f} m ｜ 仰角 {min(els):6.1f}〜{max(els):5.1f}° ｜ 画面の上から {min(tops):6.1f}〜{max(tops):6.1f} % ｜ "
            f"左から {min(lefts):6.1f}〜{max(lefts):6.1f} % ｜ {vis}")

def ring_pts(cx, cy, R, z, n=36, a0=0, a1=360):
    return [(cx + R * math.cos(math.radians(a)), cy + R * math.sin(math.radians(a)), z) for a in [a0 + (a1 - a0) * k / n for k in range(n + 1)]]

def visible_ring(C, head, cx, cy, R, z, n=72):
    """環の点のうち画面内に入るもの（上下 %）"""
    tops = []
    for P in ring_pts(cx, cy, R, z, n):
        s = proj(C, head, P)
        if s and 0 <= s[0] <= 100 and 0 <= s[1] <= 100:
            tops.append(s[1])
    return (min(tops), max(tops), len(tops), n + 1) if tops else None

def views():
    V = [
        ("V1 青の出撃点 → 北（コアへ）", (0.0, -184.0), 90.0),
        ("V1' 中央レーン コアから 82m（動画の構図）", (0.0, -82.0), 90.0),
        ("V2 西の側面（明るい道）南西の衛星へ", (-36.0, -131.0), 120.1),
        ("V3 東の側面（暗い道）南東の衛星 → コア", (31.0, -44.3), 125.0),
        ("V3' 南東の衛星の中（コアへ向き直った所）", (61.95, -88.47), 125.0),
    ]
    out = []
    horizon_top = 50 - 50 * math.tan(math.radians(0 - PITCH)) / math.tan(math.radians(VF / 2))
    out.append(f"垂直画角 {VF:.2f}° ｜ 上端 仰角 {PITCH + VF/2:+.1f}° ｜ 下端 {PITCH - VF/2:+.1f}° ｜ 水平線（仰角 0°）= 画面の上から {horizon_top:.1f} %（ピンホール）")
    # 画面の四隅の仰角
    for lab, xn, yn in (("上の中央", 0, 1), ("上の隅", 1, 1)):
        h, p = 0.0, math.radians(PITCH)
        f = (math.cos(p), 0, math.sin(p)); r = (0, -1, 0); u = (-math.sin(p), 0, math.cos(p))
        d = [f[i] + xn * math.tan(math.radians(HF / 2)) * r[i] + yn * math.tan(math.radians(VF / 2)) * u[i] for i in range(3)]
        el = math.degrees(math.asin(d[2] / math.sqrt(sum(x * x for x in d))))
        out.append(f"   画面の{lab}の仰角 = {el:.1f}°")
    # 加速時の画角
    for hf in (102, 108):
        vf = math.degrees(2 * math.atan(math.tan(math.radians(hf / 2)) * 9 / 16))
        out.append(f"   加速の水平画角 {hf}° → 垂直 {vf:.1f}°・上端 {PITCH + vf/2:+.1f}°（+揺れ 0.5°）")
    for name, M, head in V:
        C = cam(M[0], M[1], head)
        out.append(f"\n{name}  機体 ({M[0]:.1f}, {M[1]:.1f}) 向き {head:.1f}°（東 0・反時計回り）カメラ ({C[0]:.1f}, {C[1]:.1f}, {C[2]:.2f})")
        sa = az_rel(C, head, (C[0] + math.cos(math.radians(SUN_AZ)), C[1] + math.sin(math.radians(SUN_AZ)), 0))
        out.append(f"   太陽: 向きから {sa:+.0f}°（+ = 左）・仰角 {SUN_EL}° → 画面に入るか: "
                   f"{'入らない（仰角が上端より上）' if SUN_EL > PITCH + VF/2 else '要確認'}・水平で {'画角の外' if abs(sa) > HF/2 else '画角の中'}")
        # コア（芯の足元 0m・先端 34m・幅 r7）
        out.append(row("コア 足元〜先端 34m", C, head, [(0, 0, 0), (0, 0, 34), (-7, 0, 0), (7, 0, 0), (-3, 0, 34), (3, 0, 34)]))
        out.append(row("コアの石の群れ（先端 18m・r 12）", C, head, [(x, y, 18) for x, y in ((-12, 0), (12, 0), (0, -12), (0, 12))]))
        for R, z in ((24, 42), (38, 50)):
            vr = visible_ring(C, head, 0, 0, R, z)
            out.append(f"   光の輪 R{R}・高さ {z}m           " + (f"画面内の点 {vr[2]}/{vr[3]} ｜ 上から {vr[0]:.1f}〜{vr[1]:.1f} %" if vr else "画面内の点 0（上端より上 or 後ろ）"))
        vr = visible_ring(C, head, 0, 0, 78, 12)
        vr2 = visible_ring(C, head, 0, 0, 78, 10)
        out.append(f"   ハローの水道橋 r78・床板 10〜12m  " + (f"上面 {vr[0]:.1f}〜{vr[1]:.1f} % ({vr[2]}/{vr[3]} 点) ｜ 下面 {vr2[0]:.1f}〜{vr2[1]:.1f} %" if vr and vr2 else "画面内に無し"))
        # 相手の拠点の尖塔（赤 = 北 (0, 210)・26m）
        out.append(row("赤の拠点の尖塔 (0,210) 26m", C, head, [(0, 210, 0), (0, 210, 26)]))
        out.append(row("青の拠点の尖塔 (0,−210) 26m", C, head, [(0, -210, 0), (0, -210, 26)]))
        # サブ拠点の標（西 (−120,0)・東 (120,0)・16m）
        out.append(row("サブ拠点 W の標 (−120,0) 16m", C, head, [(-120, 0, 0), (-120, 0, 16)]))
        out.append(row("サブ拠点 E の標 (120,0) 16m", C, head, [(120, 0, 0), (120, 0, 16)]))
        # 縁の岩の尾根（r 260・高さ 4〜18m）: 向きの ±40° の範囲
        vr = visible_ring(C, head, 0, 0, 280, 18, n=180); vr0 = visible_ring(C, head, 0, 0, 280, 0, n=180)
        out.append(f"   縁の尾根 r280・頂 18m / 足 0m   " + (f"頂 {vr[0]:.1f}〜{vr[1]:.1f} % ｜ 足 {vr0[0]:.1f}〜{vr0[1]:.1f} %" if vr and vr0 else "無し"))
        # 遠景（R1 1,100m・頂 +40〜+110 / R2 2,200m・+140〜+280 / R3 5,700m・+520〜+900）: 盤面からの仰角は距離で決まる
        for nm, Rr, zlo, zhi in (("遠景 R1 1.1km", 1100, 40, 110), ("遠景 R2 2.2km", 2200, 140, 280), ("遠景 R3 5.7km", 5700, 520, 900)):
            vlo = visible_ring(C, head, 0, 0, Rr, zlo, n=360); vhi = visible_ring(C, head, 0, 0, Rr, zhi, n=360)
            out.append(f"   {nm:28s}" + (f"頂の帯 {vhi[0]:.1f}〜{vlo[1]:.1f} %（低い頂 {zlo}m = {vlo[0]:.1f}% / 高い頂 {zhi}m = {vhi[0]:.1f}%）" if vlo and vhi else "無し"))
        # 西の巨大構造（3.5km・高さ 900m）・東の惑星（仰角 15°・視直径 12°）
        Gs = (C[0] - 3500, C[1], 0); Gt = (C[0] - 3500, C[1], 900)
        out.append(row("西の巨大構造 3.5km・900m", C, head, [Gs, Gt]))
        pl = (C[0] + 6000 * math.cos(math.radians(15)), C[1], 6000 * math.sin(math.radians(15)))
        out.append(row("東の惑星（中心 仰角 15°）", C, head, [pl]))
    return out

if __name__ == "__main__":
    print("\n".join(views()))
