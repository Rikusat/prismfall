# -*- coding: utf-8 -*-
# tune3 段 2（docs/78 §5z-20）: 材の式（tools/vfx/x2_shaders.py）= 防弾ドームの柄 3 種の溶かし切り替え・面を這う稲妻・当たった所の白い光 / 加速パネルの面の視認性
#   どれも新しい欄が 0 の時は前の式と同じ値（Q0 = 0・P3 = 0）。content の工程 30 で材を建て直す
import io, sys
P = "C:/Users/佐藤　陸/prismfall/prismfall/tools/vfx/x2_shaders.py"
s = io.open(P, encoding="utf-8", newline="").read()
crlf = "\r\n" in s
s = s.replace("\r\n", "\n")
def rep(a, b):
    global s
    if s.count(a) != 1:
        print("NG", a[:60], s.count(a)); sys.exit(2)
    s = s.replace(a, b)

# 当たった点の白熱（長さを渡せる版・消えるのは加速）
rep('    # コマ送り（grid × grid・前後のコマを混ぜる）\n',
    '    # 当たった点の白熱（長さ dur 秒・加速で消える）= tune3: 防弾ドーム\n'
    '    " float flash2(float3 wp, float4 h, float tm, float rad, float dur) { float age = tm - h.w; float d = length(wp - h.xyz); return (1.0 - smoothstep(0.0, rad, d)) * (1.0 - ei(age / dur)) * step(0.0, age) * step(age, dur); }"\n'
    '    # コマ送り（grid × grid・前後のコマを混ぜる）\n')

# ---- 防弾ドーム
rep('''    "float h = saturate(UV.y); float2 sp = UV1;"
    " float4 c1 = Texture2DSample(Cell, CellSampler, sp * 1.05 + float2(0.13, 0.57));"
    " float4 c2 = Texture2DSample(Cell, CellSampler, sp * 0.74 + float2(0.71, 0.29));"
    " float4 nz = Texture2DSample(Noise, NoiseSampler, float2(UV.x * 3.0 + Tm * 0.02, h * 1.4 - Tm * 0.11));"
    " float fine = c1.r; float rib = c2.g; float id = c1.b; float glow = c1.a;"
''', '''    "float h = saturate(UV.y); float2 sp = UV1;"
    # 🔴 tune3（docs/78 §5z-20）: 柄 3 種（向き 0°・60°・120° / 間隔 × 1.0・0.78・1.30 / 太さ = 指数 1.0・0.7・1.6）を、2.3 秒ごとに最後の 0.5 秒で溶かして替える。
    #    消える柄は少し滑って細くなり、現れる柄は細い所から太くなる（透明度だけにしない）。Q0 = 口（0 = 前の 1 種だけ）・Q1 = 区画の年齢 秒
    " float on3 = step(0.5, Q0); float ph = on3 * Q1 / 2.3; float fr = frac(ph); float k0 = fmod(floor(ph), 3.0); float k1 = fmod(k0 + 1.0, 3.0);"
    " float w = on3 * smoothstep(1.0 - 0.5 / 2.3, 1.0, fr);"
    " float m0a = step(0.5, k0) * step(k0, 1.5); float m0b = step(1.5, k0); float m1a = step(0.5, k1) * step(k1, 1.5); float m1b = step(1.5, k1);"
    " float a0 = k0 * 1.0471976; float s0 = 1.0 - 0.22 * m0a + 0.30 * m0b; float e0 = 1.0 - 0.30 * m0a + 0.60 * m0b;"
    " float a1 = k1 * 1.0471976; float s1 = 1.0 - 0.22 * m1a + 0.30 * m1b; float e1 = 1.0 - 0.30 * m1a + 0.60 * m1b;"
    " float2 d0 = float2(cos(a0), sin(a0)); float2 d1 = float2(cos(a1), sin(a1));"
    " float2 spA = float2(sp.x * d0.x - sp.y * d0.y, sp.x * d0.y + sp.y * d0.x) * s0 + d0 * (0.035 * w);"
    " float2 spB = float2(sp.x * d1.x - sp.y * d1.y, sp.x * d1.y + sp.y * d1.x) * s1 - d1 * (0.035 * (1.0 - w));"
    " float4 c1 = Texture2DSample(Cell, CellSampler, spA * 1.05 + float2(0.13, 0.57));"
    " float4 c2 = Texture2DSample(Cell, CellSampler, spA * 0.74 + float2(0.71, 0.29));"
    " float4 c1b = Texture2DSample(Cell, CellSampler, spB * 1.05 + float2(0.13, 0.57));"
    " float4 c2b = Texture2DSample(Cell, CellSampler, spB * 0.74 + float2(0.71, 0.29));"
    " float4 nz = Texture2DSample(Noise, NoiseSampler, float2(UV.x * 3.0 + Tm * 0.02, h * 1.4 - Tm * 0.11));"
    " float thA = 0.55 * w; float thB = 0.55 * (1.0 - w);"
    " float fineA = pow(saturate((c1.r - thA) / max(1.0 - thA, 0.05)), e0); float fineB = pow(saturate((c1b.r - thB) / max(1.0 - thB, 0.05)), e1);"
    " float ribA = saturate((c2.g - thA) / max(1.0 - thA, 0.05)); float ribB = saturate((c2b.g - thB) / max(1.0 - thB, 0.05));"
    " float fine = lerp(fineA, fineB, w); float rib = lerp(ribA, ribB, w); float id = lerp(c1.b, c1b.b, step(0.5, w)); float glow = lerp(c1.a, c1b.a, w);"
    # 稲妻（副の層）: 雑音の等高線 = 枝分かれする細い筋を、面の一部（周りの約 3 割）にだけ、1.9 秒に 1 回・0.3 秒だけ走らせる（ちらつく）。Q2 ≥ 0 = 稲妻の時刻を止める（確かめ用）
    " float bt = lerp(Q1, Q2, step(0.0, Q2)); float cyc = floor(bt / 1.9); float tl = bt - cyc * 1.9; float rnd = frac(sin(cyc * 12.9898 + 4.1) * 43758.5453);"
    " float gate = on3 * (1.0 - smoothstep(0.10, 0.32, tl)) * (0.55 + 0.45 * step(0.5, frac(tl * 11.0)));"
    " float2 lu = float2(UV.x * 2.0 + rnd * 3.7, h * 1.6 + rnd * 5.3);"
    " float ln1 = Texture2DSample(Noise, NoiseSampler, lu).r; float ln2 = Texture2DSample(Noise, NoiseSampler, lu * 2.7 + float2(0.31, 0.17)).b;"
    " float fil = 1.0 - smoothstep(0.0, 0.028, abs(ln1 + ln2 * 0.35 - 0.62));"
    " float reg = 1.0 - smoothstep(0.10, 0.17, abs(frac(UV.x - rnd) - 0.5));"
    " float bolt = fil * reg * gate * smoothstep(0.03, 0.10, h) * (1.0 - smoothstep(0.86, 0.97, h));"
    # 当たった所の白い光（右クリックのバリアと同じ要領・0.15 秒・半径 1.4 m）
    " float hfl = on3 * max(max(G.flash2(Wp, Hit0, Tm, 140.0, 0.15), G.flash2(Wp, Hit1, Tm, 140.0, 0.15)), max(G.flash2(Wp, Hit2, Tm, 140.0, 0.15), G.flash2(Wp, Hit3, Tm, 140.0, 0.15)));"
''')
rep('''+ rim0 + rim1 * (0.6 + 0.4 * nz.b) + rim2 + wave * 0.9 + hr * (0.5 + 0.5 * fine)) * shown;"''',
    '''+ rim0 + rim1 * (0.6 + 0.4 * nz.b) + rim2 + wave * 0.9 + hr * (0.5 + 0.5 * fine) + bolt * 0.85 * lerp(1.0, 0.45, ins) + hfl * 0.9) * shown;"''')
rep('''    " float white = saturate(rib * 0.20 + rim0 * 0.55 + wave * 0.5 + hr * 0.6 + fine * fres * 0.25);"''',
    '''    " float white = saturate(rib * 0.20 + rim0 * 0.55 + wave * 0.5 + hr * 0.6 + fine * fres * 0.25 + bolt * 0.9 + hfl);"''')
rep('''    "Dome": dict(code=DOME, inputs=["UV", "UV1", "N", "V", "Wp", "Tm"], tex=["Cell", "Noise"], params=dict(P4), vparams=dict(COLP, **HITS), team=False, usage="mesh", nf=(120.0, 420.0)),''',
    '''    "Dome": dict(code=DOME, inputs=["UV", "UV1", "N", "V", "Wp", "Tm"], tex=["Cell", "Noise"], params=dict(P4, Q0=0.0, Q1=0.0, Q2=-1.0), vparams=dict(COLP, **HITS), team=False, usage="mesh", nf=(120.0, 420.0)),''')

# ---- 加速パネルの面（道の式）: P3 = 視認性の段（0 = 前 / 1 = 縁を太く・前と後ろの縁・面の底を明るく）
rep('''# ---- 道（SM_X2_Ribbon を床に寝かせる・カメラへ向けない）: P0 = 長さ cm / P1 = 山形の流れる速さ / P2 = 濃さ / P3 = 未使用''',
    '''# ---- 道（SM_X2_Ribbon を床に寝かせる・カメラへ向けない）: P0 = 長さ cm / P1 = 山形の流れる速さ / P2 = 濃さ / P3 = 視認性の段（tune3・0 = 前 / 1 = 縁を太く + 前と後ろの縁 + 面の底と山形を明るく = 加速パネル）''')
rep('''    " float edge = smoothstep(0.80, 0.90, v) * (1.0 - smoothstep(0.985, 1.0, v));"
    " float n = Texture2DSample(Noise, NoiseSampler, float2(u * 0.5 - Tm * 0.6, UV.y)).b;"
    " float ends = saturate(UV.x / 0.03) * saturate((1.0 - UV.x) / 0.03);"
    " float al = saturate(0.10 + band * (0.50 + 0.30 * n) * (1.0 - v * 0.5) + edge * 0.90 + n * 0.12) * ends * Col.a * P2;"
    " float3 col = lerp(Col.rgb * (1.3 + n), " + WHITE + " * 3.0, edge * 0.45);"''',
    '''    " float vis = saturate(P3);"
    " float edge = smoothstep(0.80 - 0.12 * vis, 0.90 - 0.10 * vis, v) * (1.0 - smoothstep(0.985, 1.0, v));"
    " float n = Texture2DSample(Noise, NoiseSampler, float2(u * 0.5 - Tm * 0.6, UV.y)).b;"
    " float ends = saturate(UV.x / 0.03) * saturate((1.0 - UV.x) / 0.03);"
    " float endE = vis * saturate((1.0 - smoothstep(0.03, 0.10, UV.x)) + (1.0 - smoothstep(0.03, 0.10, 1.0 - UV.x)));"
    " float al = saturate(0.10 + 0.10 * vis + band * (0.50 + 0.30 * n) * (1.0 - v * 0.5) * (1.0 + 0.6 * vis) + edge * 0.90 + endE * 0.90 + n * 0.12) * ends * Col.a * P2;"
    " float3 col = lerp(Col.rgb * (1.3 + n) * (1.0 + 0.5 * vis), " + WHITE + " * 3.0, saturate(edge * 0.45 + endE * 0.45));"''')
rep('VER = "x2-v48"', 'VER = "x2-v49"')
rep('・機体の写しの種類 7 突進の金 / 8 構えの紫 / 9 破甲の割れ目', '・機体の写しの種類 7 突進の金 / 8 構えの紫 / 9 破甲の割れ目 ｜ v49（tune3・docs/78 §5z-20）: 防弾ドームの柄 3 種の溶かし切り替え・稲妻・当たった所の白い光（Q0〜Q2）・道の式の視認性の段（P3）')
io.open(P, "w", encoding="utf-8", newline="").write(s.replace("\n", "\r\n") if crlf else s)
print("shader OK")
