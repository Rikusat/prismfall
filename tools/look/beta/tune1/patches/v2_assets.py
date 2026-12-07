# -*- coding: utf-8 -*-
# 段 2（VFX・docs/78 §5z-15・§5z-17）の素材: 絵 Cell（細胞の目）・網 DomeS（なめらかな半球）・材 Dome / Aura / ScanWall・機体の写し HullFx の種類 7〜9
#   書く先 = tools/vfx/x2_textures.py・x2_meshes.py・x2_shaders.py・tools/ue/30_build_cc_vfx2.py（content の工程 30 が読む）
import io, sys
R = "C:/Users/佐藤\u3000陸/prismfall/prismfall/"
NL = chr(10)


def load(p):
    t = io.open(R + p, encoding="utf-8", newline="").read()
    return t, (chr(13) + NL) in t


def save(p, t, crlf):
    t = t.replace(chr(13) + NL, NL)
    io.open(R + p, "w", encoding="utf-8", newline="").write(t.replace(NL, chr(13) + NL) if crlf else t)


def rep(s, a, b):
    s = s.replace(chr(13) + NL, NL)
    assert s.count(a) == 1, (a[:80], s.count(a))
    return s.replace(a, b)


# ---------------- 絵 Cell ----------------
p = "tools/vfx/x2_textures.py"
s, cr = load(p)
assert "def tex_cell" not in s
s = rep(s, "def tex_noise(N=512):", '''def voronoi_cell(u, v, n, seed):
    """繰り返す細胞: 境までの距離（0 = 境の線の上）と、細胞ごとの乱数（0〜1）"""
    rs = np.random.RandomState(seed)
    px = rs.rand(n, n).astype(np.float32); py = rs.rand(n, n).astype(np.float32); pid = rs.rand(n, n).astype(np.float32)
    x = u * n; y = v * n
    xi = np.floor(x).astype(np.int64); yi = np.floor(y).astype(np.int64)
    d1 = np.full(u.shape, 9.0, np.float32); d2 = np.full(u.shape, 9.0, np.float32); idr = np.zeros(u.shape, np.float32)
    for oy in (-1, 0, 1):
        for ox in (-1, 0, 1):
            cx = (xi + ox) % n; cy = (yi + oy) % n
            fx = (xi + ox) + px[cy, cx] - x; fy = (yi + oy) + py[cy, cx] - y
            d = np.sqrt(fx * fx + fy * fy)
            near = d < d1
            d2 = np.where(near, d1, np.minimum(d2, d))
            idr = np.where(near, pid[cy, cx], idr)
            d1 = np.minimum(d1, d)
    return d2 - d1, idr


def tex_cell(N=512):
    """段 2（防弾ドーム）: R = 細かい目の線（1 枚に 18 個）/ G = 大きい骨の線（1 枚に 5 個）/ B = 細かい目ごとの乱数 / A = 細かい目の縁の光（線から内へ薄れる）"""
    v, u = np.mgrid[0:N, 0:N].astype(np.float32) / N
    e1, id1 = voronoi_cell(u, v, 18, 21)
    e2, _ = voronoi_cell(u, v, 5, 33)
    r = np.clip(1.0 - e1 / 0.085, 0, 1) ** 1.3
    g = np.clip(1.0 - e2 / 0.045, 0, 1) ** 1.2
    a = np.clip(1.0 - e1 / 0.42, 0, 1) ** 2.0
    return np.stack([r, g, id1, a], axis=-1)


def tex_noise(N=512):''')
s = rep(s, '    "Noise": lambda: tex_noise(512),', '    "Noise": lambda: tex_noise(512),\n    "Cell": lambda: tex_cell(512),   # 段 2: 防弾ドームの細胞の目')
save(p, s, cr)

# ---------------- 網 DomeS ----------------
p = "tools/vfx/x2_meshes.py"
s, cr = load(p)
assert "def dome_smooth" not in s
s = rep(s, "def build_all():", '''# ════ なめらかな半球（半径 100・床 z = 0 〜 頂 z = 100）。UV0 = (周り 0〜1, 高さ 0 → 1)・UV1 = 立体射影（角を保つ = 目の形が歪まない・縁で半径 1）════
#   段 2（docs/78 §5z-15）: 防弾ドームの目は材が描く（メッシュの目で描かない）
def dome_smooth(nring=20, nseg=72):
    m = Mesh()
    rows = []
    for j in range(nring + 1):
        e = (math.pi / 2) * j / nring
        cz = math.sin(e); cr = math.cos(e)
        row = []
        for i in range(nseg + 1):
            a = 2 * math.pi * i / nseg
            d = (cr * math.cos(a), cr * math.sin(a), cz)
            row.append(m.vert((100.0 * d[0], 100.0 * d[1], 100.0 * d[2]), d, (i / nseg, cz), (d[0] / (1.0 + cz), d[1] / (1.0 + cz))))
        rows.append(row)
    for j in range(nring):
        for i in range(nseg):
            a, b, c, d = rows[j][i], rows[j][i + 1], rows[j + 1][i + 1], rows[j + 1][i]
            m.tri(a, b, c); m.tri(a, c, d)
    return m


def build_all():''')
s = rep(s, '    out["HexDome"] = dm\n', '    out["HexDome"] = dm\n    out["DomeS"] = dome_smooth()   # 段 2: 防弾ドーム（目は材）\n')
save(p, s, cr)

# ---------------- 30_build_cc_vfx2.py ----------------
p = "tools/ue/30_build_cc_vfx2.py"
s, cr = load(p)
assert '"Cell": (True, True)' not in s
s = rep(s, 'X2_TEX = {"Noise": (True, True), ', 'X2_TEX = {"Noise": (True, True), "Cell": (True, True), ')
s = rep(s, '"Ts": unreal.MaterialExpressionTwoSidedSign, "Cp": unreal.MaterialExpressionCameraPositionWS, "Pd": unreal.MaterialExpressionPixelDepth,',
        '"Ts": unreal.MaterialExpressionTwoSidedSign, "Cp": unreal.MaterialExpressionCameraPositionWS, "Pd": unreal.MaterialExpressionPixelDepth, "Sdp": unreal.MaterialExpressionSceneDepth,')
save(p, s, cr)

# ---------------- 材 ----------------
p = "tools/vfx/x2_shaders.py"
s, cr = load(p)
assert "DOME = (" not in s
# 機体の写し: 種類 7〜9 を足す（6 = 残像 は前のまま）
s = rep(s, '''    " } else {"
    "  float sc = 0.85 + 0.15 * sin(Wp.z * 0.22 + Tm * 38.0);"
    "  al = (0.20 + 0.80 * fres) * sc;"
    "  col = Col.rgb * (1.2 + 1.5 * fres) + float3(1.0, 1.0, 1.0) * (fres * 0.25);"
    " }"
''', '''    " } else if (m < 6.5) {"
    "  float sc = 0.85 + 0.15 * sin(Wp.z * 0.22 + Tm * 38.0);"
    "  al = (0.20 + 0.80 * fres) * sc;"
    "  col = Col.rgb * (1.2 + 1.5 * fres) + float3(1.0, 1.0, 1.0) * (fres * 0.25);"
    # 🔴 段 2（docs/78 §5z-15・§5z-17）: 7 = 突進の金の殻（機首 → 尾へ流れる筋）/ 8 = アーマーブレイクの構えの紫の炎（下 → 上へ舐める）/ 9 = 破甲の割れ目（色を付けない・白い芯）
    " } else if (m < 7.5) {"
    "  float2 c = Op.yz / 15.0; float rnd = H.h3(float3(floor(c), 5.1));"
    "  float u = frac(Op.x * 0.0042 + Tm * 3.4 + rnd * 9.0);"
    "  float st = pow(1.0 - u, 3.0) * step(0.30, rnd);"
    "  float lane = 1.0 - smoothstep(0.22, 0.48, abs(frac(c.x) - 0.5));"
    "  al = st * lane * 0.95 + rim * 0.80 + fres * 0.22;"
    "  col = lerp(Col.rgb * (1.5 + 0.8 * fres), float3(1.0, 0.97, 0.86) * 2.8, saturate(st * lane * 0.55 + rim * 0.12));"
    " } else if (m < 8.5) {"
    "  float f1 = H.vn3(float3(Op.xy * 0.018, Wp.z * 0.028 - Tm * 1.9)); float f2 = H.vn3(float3(Op.xy * 0.041 + 3.3, Wp.z * 0.060 - Tm * 3.1));"
    "  float fl = saturate(f1 * 0.65 + f2 * 0.45);"
    "  float lick = smoothstep(0.52, 0.78, fl);"
    "  float pu = 0.85 + 0.15 * sin(Tm * 4.2);"
    "  al = (rim * (0.70 + 0.30 * fl) + lick * 0.55 + fres * 0.20) * pu;"
    "  col = lerp(Col.rgb * (1.3 + 1.0 * fl), float3(1.0, 0.72, 1.0) * 2.6, saturate(lick * 0.35 + rim * 0.10));"
    " } else {"
    "  float3 p = Op * 0.0125; float3 ip = floor(p); float3 fp = frac(p); float d1 = 8.0; float d2 = 8.0;"
    "  [loop] for (int zz = -1; zz <= 1; zz++) { for (int yy = -1; yy <= 1; yy++) { for (int xx = -1; xx <= 1; xx++) {"
    "   float3 g = float3(xx, yy, zz); float d = length(g + H.h33(ip + g) - fp); if (d < d1) { d2 = d1; d1 = d; } else if (d < d2) { d2 = d; } } } }"
    "  float edge = 1.0 - smoothstep(0.0, 0.11, d2 - d1);"
    "  float rr = P3 * 320.0; float reach = 1.0 - smoothstep(rr - 60.0, rr + 10.0, length(Op));"
    "  al = (edge * 0.90 + rim * 0.10) * reach;"
    "  col = lerp(Col.rgb * 1.25, float3(1.0, 1.0, 1.0) * 2.4, edge * edge * 0.45);"
    " }"
''')
s = rep(s, 'HULLFX_WPO = "return normalize(N) * (P1 > 5.5 ? 0.5 : 5.0);"', 'HULLFX_WPO = "return normalize(N) * (P1 > 6.5 ? (P1 > 7.5 ? (P1 > 8.5 ? 5.0 : 9.0) : 6.5) : (P1 > 5.5 ? 0.5 : 5.0));"')
NEWM = '''# ════ 機体とスキルの調整・段 2（docs/78 §5z-15・§5z-17）════
# ---- 防弾ドーム（SM_X2_DomeS = なめらかな半球・UV = 周り, 高さ・UV1 = 立体射影）: 目は材が描く（細かい目 + 大きい骨・参照 vfx_ref_defender_e_dome.png）
#      P0 = 残りの HP 0〜1（減ると目が暗くなる）/ P1 = 展開 0〜1（地面の輪から上へ灯る）/ P2 = 濃さ / P3 = 中に居る（1 = 面と線を薄く）・Hit0〜3 = 被弾の輪
DOME = (
    "float h = saturate(UV.y); float2 sp = UV1;"
    " float4 c1 = Texture2DSample(Cell, CellSampler, sp * 2.9 + float2(0.13, 0.57));"
    " float4 c2 = Texture2DSample(Cell, CellSampler, sp * 0.74 + float2(0.71, 0.29));"
    " float4 nz = Texture2DSample(Noise, NoiseSampler, float2(UV.x * 3.0 + Tm * 0.02, h * 1.4 - Tm * 0.11));"
    " float fine = c1.r; float rib = c2.g; float id = c1.b; float glow = c1.a;"
    " float ndv = abs(dot(normalize(N), normalize(V))); float fres = pow(1.0 - ndv, 2.4);"
    " float front = P1 * 1.12; float shown = 1.0 - smoothstep(front - 0.04, front, h);"
    " float wave = (1.0 - smoothstep(0.0, 0.10, abs(h - front))) * step(P1, 0.999);"
    " float flow = 0.62 + 0.38 * sin((h * 3.2 - Tm * 0.45) * 6.2831853 + id * 1.7);"
    " float dead = step(P0 * 1.05, id * 0.55 + h * 0.5); float alive = 1.0 - 0.82 * dead;"
    " float pulse = pow(saturate(sin(Tm * 1.1 + id * 43.0) * 0.5 + 0.5), 9.0);"
    " float rim0 = 1.0 - smoothstep(0.0, 0.022, h); float rim1 = (1.0 - smoothstep(0.0, 0.14, h)) * 0.55; float rim2 = (1.0 - smoothstep(0.0, 0.012, abs(h - 0.075))) * 0.5;"
    " float turb = nz.r * nz.b * (1.0 - smoothstep(0.15, 0.75, h));"
    " float hr = max(max(G.ring(Wp, Hit0, Tm, 420.0, 60.0), G.ring(Wp, Hit1, Tm, 420.0, 60.0)), max(G.ring(Wp, Hit2, Tm, 420.0, 60.0), G.ring(Wp, Hit3, Tm, 420.0, 60.0)));"
    " float ins = saturate(P3);"
    " float lines = fine * (0.50 + 0.30 * flow) * alive * lerp(1.0, 0.55, ins) + rib * 0.85 * lerp(1.0, 0.60, ins);"
    " float face = (0.035 + 0.10 * pulse * alive + 0.16 * turb + 0.05 * glow * flow) * lerp(1.0, 0.35, ins);"
    " float al = (lines + face + fres * (0.30 + 0.25 * fine) * lerp(1.0, 0.30, ins) + rim0 + rim1 * (0.6 + 0.4 * nz.b) + rim2 + wave * 0.9 + hr * (0.5 + 0.5 * fine)) * shown;"
    " al = saturate(al) * saturate(P2) * Col.a;"
    " float white = saturate(rib * 0.20 + rim0 * 0.55 + wave * 0.5 + hr * 0.6 + fine * fres * 0.25);"
    " float3 col = lerp(Col.rgb * (1.25 + 0.9 * fine * flow + 0.8 * turb + 1.0 * fres), " + WHITE + " * 3.0, white);"
    " return float4(col, al);"
)
# ---- オーラの炎（SM_X2_Tube を機体の周りに置く・UV = 周り, 高さ）: 下の縁から舌の形の炎が上へ舐める
#      P0 = 周りの舌の数（絵の回数）/ P1 = 上る速さ / P2 = 濃さ / P3 = 炎の高さ 0〜1（残りの秒で縮む）
AURA = (
    "float a = UV.x; float h = UV.y;"
    " float4 n1 = Texture2DSample(Noise, NoiseSampler, float2(a * P0, h * 0.9 - Tm * P1));"
    " float4 n2 = Texture2DSample(Noise, NoiseSampler, float2(a * P0 * 2.3 + 0.37, h * 1.7 - Tm * P1 * 1.6));"
    " float tong = saturate(n1.r * 0.65 + n2.b * 0.55);"
    " float cut = tong * saturate(P3) - h;"
    " float body = smoothstep(0.0, 0.22, cut);"
    " float edge = (1.0 - smoothstep(0.0, 0.10, abs(cut - 0.03))) * step(0.0, cut + 0.07);"
    " float base = 1.0 - smoothstep(0.0, 0.10, h);"
    " float ndv = abs(dot(normalize(N), normalize(V)));"
    " float al = saturate(body * (0.20 + 0.35 * (1.0 - h)) + edge * 0.75 + base * 0.35) * saturate(P2) * Col.a * (0.45 + 0.55 * ndv);"
    " float3 col = lerp(Col.rgb * (1.3 + 1.2 * tong), " + WHITE + " * 2.8, saturate(edge * 0.30 + base * 0.10));"
    " return float4(col, al);"
)
# ---- スキャンの光の壁（SM_X2_Tube を広げる・UV = 周り, 高さ）: 透明な壁 + 上へ流れる走査線 + 縦の刻み + 物に触れた所の線（奥行きの差）
#      P0 = 走査線の本数 / P1 = 周りの刻みの数 / P2 = 濃さ / P3 = 未使用
SCANWALL = (
    "float a = UV.x; float h = UV.y;"
    " float ln = smoothstep(0.80, 0.94, frac(h * P0 - Tm * 1.2));"
    " float tick = step(0.94, frac(a * P1));"
    " float top = 1.0 - smoothstep(0.0, 0.05, 1.0 - h); float bot = 1.0 - smoothstep(0.0, 0.035, h);"
    " float fadeh = pow(1.0 - h, 1.3);"
    " float4 nz = Texture2DSample(Noise, NoiseSampler, float2(a * P1 * 0.25, h * 0.7 - Tm * 0.3));"
    " float touch = 1.0 - smoothstep(0.0, 55.0, abs(Sdp - Pd));"
    " float ndv = abs(dot(normalize(N), normalize(V)));"
    " float al = saturate(0.035 + ln * 0.20 * fadeh + tick * 0.10 * fadeh + nz.b * 0.06 * fadeh + bot * 0.85 + top * 0.30 + touch * 0.85) * saturate(P2) * Col.a * (0.35 + 0.65 * ndv);"
    " float3 col = lerp(Col.rgb * (1.4 + 0.8 * ln), " + WHITE + " * 2.8, saturate(bot * 0.35 + touch * 0.55));"
    " return float4(col, al);"
)
MATS.update({
    "Dome": dict(code=DOME, inputs=["UV", "UV1", "N", "V", "Wp", "Tm"], tex=["Cell", "Noise"], params=dict(P4), vparams=dict(COLP, **HITS), team=False, usage="mesh", nf=(120.0, 420.0)),
    "Aura": dict(code=AURA, inputs=["UV", "N", "V", "Tm"], tex=["Noise"], params=dict(P4), vparams=dict(COLP), team=False, usage="mesh", nf=(50.0, 130.0)),
    "ScanWall": dict(code=SCANWALL, inputs=["UV", "N", "V", "Tm", "Pd", "Sdp"], tex=["Noise"], params=dict(P4), vparams=dict(COLP), team=False, usage="mesh", nf=(250.0, 700.0)),
})
VER = "x2-v44"   # 段 2（docs/78 §5z-15・§5z-17）: 防弾ドーム Dome（絵 Cell・網 DomeS）・オーラの炎 Aura・スキャンの光の壁 ScanWall・機体の写しの種類 7 突進の金 / 8 構えの紫 / 9 破甲の割れ目
'''
i = s.replace(chr(13) + NL, NL).index('VER = "x2-v43"')
s = s.replace(chr(13) + NL, NL)
j = s.index(NL, i)
s = s[:i] + NEWM.rstrip(NL) + s[j:]
s = rep(s, '"Pd": "float", "Lp": "float3",', '"Pd": "float", "Sdp": "float", "Lp": "float3",')
save(p, s, cr)
print("v2 assets ok")
