# -*- coding: utf-8 -*-
"""RI1 段 1c（2 回目・最初の画を見ての直し）: tools/vfx/x2_shaders.py
  Jelly3 = 「太い線の籠の玉」に見えた → 面は薄く透かして面ごとに濃さを変える（多面）・緯線（入れ子の多角形の輪郭 = 頂点の色の印）だけを強く光らせる・経線は薄く・にじみ（P1 = 2）と床の光（P1 = 3）を明るく
  IceSpike3 = 予告が小さく薄くて読めなかった → 背の 20 % まで出す・太さ 0.55・出た所を自チームの色 + 白で光らせて濃く
  2 回当てると落ちる。"""
import io

P = "C:/Users/佐藤　陸/prismfall/prismfall/tools/vfx/x2_shaders.py"
raw = io.open(P, encoding="utf-8", newline="").read()
nl = "\r\n" if "\r\n" in raw else "\n"
s = raw.replace("\r\n", "\n")
assert "float dl = min(min(lerp(" not in s
i = s.index("JELLY3 = (")
j = s.index("# ---- ディフェンダーの壁（Q）の白い筋を細く小さく")
new = r'''JELLY3 = (
    "float de = min(UV.x, min(UV.y, UV1.x)); float hv = UV3.y; float rnd = UV1.y;"
    " float dl = min(min(lerp(9999.0, UV.x, step(0.5, Vc.r)), lerp(9999.0, UV.y, step(0.5, Vc.g))), lerp(9999.0, UV1.x, step(0.5, Vc.b)));"   # 緯線（入れ子の多角形の輪郭）までの距離
    " float3 n = normalize(N); float ndv = abs(dot(n, normalize(V)));"
    " float fr = pow(1.0 - ndv, 2.0);"                                                                   # 縁ほど明るい
    " float inner = step(0.5, P1) * step(P1, 1.5); float halo = step(1.5, P1) * step(P1, 2.5); float flo = step(2.5, P1) * step(P1, 3.5); float corek = step(3.5, P1);"
    " float fl = saturate(1.0 - P0);"                                                                    # 縮み
    " float w = max(fwidth(de), 0.02);"
    " float ring = 1.0 - smoothstep(w * 0.6 + 0.4, w * 1.8 + 1.4, dl);"                                  # 緯線 = 細く強い線
    " float ringg = 1.0 - smoothstep(0.0, w * 7.0 + 6.0, dl);"                                           # 線のにじみ
    " float mer = (1.0 - smoothstep(w * 0.4, w * 1.4, de)) * 0.30;"                                      # 経線と斜めの辺 = 薄く
    " float rim = (1.0 - smoothstep(0.0, 0.07, hv)) * (1.0 - corek);"                                    # 口の縁の帯
    " float shim = 0.5 + 0.5 * sin(rnd * 40.0 + Tm * 2.6);"                                              # 面ごとの明滅
    " float scan = smoothstep(0.92, 1.0, frac(hv * 7.0 - Tm * 0.7)) * 0.06;"                            # 走査線（薄く）
    " float3 lime = Col.rgb;"
    " float hot = 0.35 + 0.65 * fl;"                                                                     # 縮む時に輪郭と縁が強く光る
    " float3 col = lime * (0.50 + 0.65 * rnd + 0.25 * shim + 0.35 * inner)"
    " + lime * ((1.5 * ring + 0.55 * ringg + 1.4 * rim) * (0.55 + 0.95 * hot))"
    " + " + WHITE + " * ((0.60 * ring + 0.70 * rim) * hot * hot + 0.18 * fr * fr);"
    " float face = (lerp(0.07, 0.12, inner) + 0.15 * rnd * rnd) * (0.75 + 0.25 * shim);"                 # 面は薄い・面ごとに濃さが違う（多面）= 後ろの層が透ける
    " float al = face + fr * lerp(0.50, 0.40, inner) + ring * (0.70 + 0.25 * hot) + ringg * 0.20 + mer + rim * (0.55 + 0.40 * hot) + scan;"
    " col = lerp(col, lime * 1.25 + " + WHITE + " * (0.75 + 0.55 * fl), corek);"                         # 芯 = 強い光
    " al = lerp(al, 0.55 + 0.35 * ring + 0.25 * fl, corek);"
    " float df = saturate((Sdp - Pd) / 45.0);"
    " al = lerp(al, pow(ndv, 2.0) * 0.22, halo); col = lerp(col, lime * 2.0, halo);"                     # にじみ = 輪郭へ向けて消える光の塊（明るく）
    " al = lerp(al * df, pow(saturate(hv), 1.5) * 0.46, flo); col = lerp(col, lime * 2.4, flo);"         # 床の光 = 中心が濃い円盤（明るく薄く = 赤い床の上でも黄緑に寄る）
    " return float4(col, saturate(al) * (1.0 - saturate(P3)) * Col.a * P2);"
)
'''
s = s[:i] + new + s[j:]
pairs = [
    ('    "Jelly3": dict(MATS["Jelly2"], code=JELLY3),', '    "Jelly3": dict(MATS["Jelly2"], code=JELLY3, inputs=["UV", "UV1", "UV3", "N", "V", "Vc", "Tm", "Pd", "Sdp"]),'),
    ('     " float ant = step(0.0, age) * step(bage, 0.0); col = col + team * (1.6 * ant * (0.7 + 0.3 * sin(Tm * 24.0 + rs * 9.0)));"   # 予告の間 = 出た先が自チームの色で脈打つ',
     '     " float ant = step(0.0, age) * step(bage, 0.0); col = col + (team * 3.2 + " + WHITE + " * 0.9) * (ant * (0.65 + 0.35 * sin(Tm * 24.0 + rs * 9.0)));"   # 予告の間 = 出た先が自チームの色 + 白で脈打つ'),
    ('    ("edge * 0.92)", "edge * 0.75)"),', '    ("edge * 0.92)", "max(edge * 0.75, ant * 0.92))"),'),
    ('     " float pk = 0.11 * F.eo((P0 - tp) / 0.10, 0.0);"                                                  # 予告 = 背の 11 % まで出て止まる',
     '     " float pk = 0.20 * F.eo((P0 - tp) / 0.10, 0.0);"                                                  # 予告 = 背の 20 % まで出て止まる'),
    ('     " float kr = lerp(0.40, 1.0, F.eo((P0 - te) / 0.34, 0.0));"),', '     " float kr = lerp(0.55, 1.0, F.eo((P0 - te) / 0.34, 0.0));"),'),
]
for a, b in pairs:
    assert s.count(a) == 1, (a[:60], s.count(a))
    s = s.replace(a, b)
io.open(P, "w", encoding="utf-8", newline="").write(s.replace("\n", nl))
print("ok")
