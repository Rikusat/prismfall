# -*- coding: utf-8 -*-
"""別案 N2「クレーター」: N1 と同じ平面形。コア広場（r≤50）を z = −6m に沈め、8 本の口を坂にする。"""
import math
from n1_camera import proj
DEPTH = 6.0
print("-- 坂（口ごと）: 広場の縁 r=50（z −6）→ 辻の広場の内側の縁（z 0）")
for nm, r1 in (("中央レーン（中継の広場 r 108−16 = 92）", 92.0), ("斜めの口（衛星の広場 92）", 92.0), ("東西の口（サブ拠点の広場 108−18 = 90）", 90.0)):
    L = r1 - 50.0
    th = math.degrees(math.atan(DEPTH / L))
    print(f"   {nm:36s} 長さ {L:.0f}m・勾配 {th:.2f}°（tan {DEPTH/L:.3f}）・3D の長さ +{100*(1/math.cos(math.radians(th))-1):.2f}%（{L*(1/math.cos(math.radians(th))-1):.2f}m）")
print("-- 箱の角が坂に当たらない浮きの高さ（いまの移動の作り = 真下 1 本で読む・箱は傾かない）")
for th in (4.0, 4.8, 6.71, 8.13, 8.53):
    t = math.tan(math.radians(th))
    for fps in (60, 30):
        adv = 12.5 / fps
        need_s = (1.6 + adv) * t; need_d = (math.hypot(1.6, 1.0) + adv) * t
        print(f"   勾配 {th:5.2f}°・{fps}fps（1 フレーム {adv:.2f}m）: 真っすぐ {need_s:.3f}m / 斜め最悪 {need_d:.3f}m の浮きが要る（いま 0.15m）")
print("-- 浮き 0.15m のままの上限（ブリーフの値の確かめ）:",
      f"真っすぐ {math.degrees(math.atan(0.15/1.8)):.2f}° / 斜め {math.degrees(math.atan(0.15/(math.hypot(1.6,1.0)+0.2))):.2f}°")
print("-- 浮き 0.8m（docs/80 §8 の L-4 の下限）の上限:",
      f"真っすぐ {math.degrees(math.atan(0.8/1.8)):.1f}° / 斜め {math.degrees(math.atan(0.8/(math.hypot(1.6,1.0)+0.2))):.1f}°")

def view(name, M, head, zfloor):
    h = math.radians(head)
    C = (M[0] - 3 * math.cos(h), M[1] - 3 * math.sin(h), zfloor + 1.45)
    print(f"\n{name}  機体 ({M[0]}, {M[1]}, z {zfloor})・向き {head}°・カメラの高さ {C[2]:.2f}")
    def sp(pts):
        s = [proj(C, head, P) for P in pts]; s = [x for x in s if x]
        return (min(a[1] for a in s), max(a[1] for a in s), min(a[0] for a in s), max(a[0] for a in s)) if s else None
    rows = [
        ("闘技場の床（r≤50・z −6）手前の縁〜奥の縁", [(0, -50, -DEPTH), (0, 50, -DEPTH), (-30, 0, -DEPTH), (30, 0, -DEPTH)]),
        ("制圧エリアの縁 r=20（z −6）", [(20*math.cos(math.radians(a)), 20*math.sin(math.radians(a)), -DEPTH) for a in range(0, 360, 10)]),
        ("コアの芯 0〜30m（闘技場の床から）", [(0, 0, -DEPTH), (0, 0, -DEPTH + 30)]),
        ("縁（中環 r 101・z 0）の奥側", [(101*math.cos(math.radians(a)), 101*math.sin(math.radians(a)), 0) for a in range(60, 121, 5)]),
        ("ハローの水道橋 10〜12m（盤面の高さ基準）奥側", [(78*math.cos(math.radians(a)), 78*math.sin(math.radians(a)), z) for a in range(62, 118, 4) for z in (10, 12)]),
    ]
    for nm, pts in rows:
        s = sp(pts)
        print(f"   {nm:40s} " + (f"上から {s[0]:6.1f}〜{s[1]:6.1f} % ｜ 左から {s[2]:6.1f}〜{s[3]:6.1f} %" if s else "画面外"))
    hz = 50 - 50 * math.tan(math.radians(8)) / math.tan(math.radians(28.51))
    print(f"   水平線 上から {hz:.1f} %")
view("N2-a 縁（中継の広場の内側の縁）から闘技場を見下ろす", (0.0, -92.0), 90.0, 0.0)
view("N2-b 闘技場の中（コアから 35m）", (0.0, -35.0), 90.0, -DEPTH)
