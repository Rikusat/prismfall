# -*- coding: utf-8 -*-
"""素材の回（docs/78 §5z-10・C-371）: 新しい素材（絵のコマ送り・専用のメッシュ）を使う材の式。真実源はこのファイル 1 つ。
   前の回の式（tools/vfx/x1_shaders.py）は 1 行も変えない（批評に混ぜる「前」が変わらない）= 助けの関数（PRELUDE の struct XF）だけ読んで使う。
   読む所 = tools/ue/30_build_cc_vfx2.py（UE の中で材 M_X2_<名前>_<A|F|N> を作る）。
   確かめ（UE なし）= py -3 -X utf8 tools/vfx/x2_shaders.py --check   … 式を全部 fxc（Windows の HLSL のコンパイラ）に通す = 書き間違いを content の工程（10 分）の前に見つける。

   式の入力（名前で決まる・使う物だけ inputs に書く）:
     UV / UV1 / UV2 / UV3 = メッシュの UV の組 0〜3（板の粒は UV だけ）    Rt = 粒の年齢 0〜1    Sd = 粒ごとの種 0〜1（seed="world" = 粒の位置から）
     Team = チームの色（材の表の TeamAlly / TeamFoe・N は白っぽい灰）   Lin = 1 で緩急を等速に（わざと崩した版）   Tm = 世界の時刻 秒
     Ox = 部品の前の軸（世界・長さは倍率）  N = 頂点の法線（世界）  V = カメラへの向き（世界）  Wp = 画素（頂点）の世界の位置  Ts = 表 +1 / 裏 −1  Pd = カメラからの奥行き cm  Lp = 頂点の部品の中の位置（wpo だけ）
     params = {名前: 既定}（数 1 つ・実行時に C++ が MID で動かす）  vparams = {名前: (x, y, z, w)}（4 つ組）  tex = [絵の名前…]（式の中では <名前> と <名前>Sampler）
   戻り: code = float4(発光の色, 不透明度)・wpo = float3（部品の中の向きの押し出し cm = wpo_local / 世界の向き）
"""
import os
import runpy
import subprocess
import sys
import tempfile

_X1 = runpy.run_path(os.path.join(os.path.dirname(os.path.abspath(__file__)), "x1_shaders.py"))
PRELUDE = _X1["PRELUDE"]   # struct XF（h1・h2・vn・eo・ei・eb・ng・sat）= 前の回と同じ物

# 被弾の波紋（当たった点 Hit.xyz・当たった時刻 Hit.w から、面の上を輪が走る）と、コマ送りの絵の読み方
PRELUDE2 = (
    "struct XG {"
    " float eo(float t) { float s = saturate(t); float u = 1.0 - s; return 1.0 - u * u * u; }"
    " float ei(float t) { float s = saturate(t); return s * s; }"
    # 輪: 半径 = 40 + reach × 減速・幅 wid・0.65 秒で消える
    " float ring(float3 wp, float4 h, float tm, float reach, float wid) { float age = tm - h.w; float d = length(wp - h.xyz); float R = 40.0 + reach * eo(age / 0.50);"
    "  return (1.0 - smoothstep(0.0, wid, abs(d - R))) * (1.0 - ei(age / 0.65)) * step(0.0, age) * step(age, 0.65); }"
    # 当たった点の白熱（0.22 秒）
    " float flash(float3 wp, float4 h, float tm, float rad) { float age = tm - h.w; float d = length(wp - h.xyz); return (1.0 - smoothstep(0.0, rad, d)) * (1.0 - saturate(age / 0.22)) * step(0.0, age); }"
    # 当たった点の白熱（長さ dur 秒・加速で消える）= tune3: 防弾ドーム
    " float flash2(float3 wp, float4 h, float tm, float rad, float dur) { float age = tm - h.w; float u = saturate(age / dur); float eo = 1.0 - (1.0 - u) * (1.0 - u);"
    "  float x = length(wp - h.xyz) / max(rad * (0.55 + 0.45 * eo), 1.0);"   # v53: 輪が減速しながら広がる（0.55 → 1.0 倍）。真ん中は薄く（0.30）・縁が主 = 撃っている相手を白で隠さない
    "  float body = (1.0 - smoothstep(0.70, 1.0, x)) * 0.30; float rim = 1.0 - smoothstep(0.0, 0.20, abs(x - 0.82));"
    "  return max(body, rim) * (1.0 - u * u) * step(0.0, age) * step(age, dur); }"
    # コマ送り（grid × grid・前後のコマを混ぜる）
    " float4 fb(Texture2D t, SamplerState s, float2 uv, float rt, float grid) { float n = grid * grid; float f = saturate(rt) * (n - 1.0); float f0 = floor(f); float f1 = min(f0 + 1.0, n - 1.0); float k = f - f0;"
    "  float2 c0 = float2(fmod(f0, grid), floor(f0 / grid)); float2 c1 = float2(fmod(f1, grid), floor(f1 / grid)); float2 u = saturate(uv);"
    "  return lerp(Texture2DSample(t, s, (c0 + u) / grid), Texture2DSample(t, s, (c1 + u) / grid), k); }"
    "};"
    " XG G;"
)
# 頂点の側（wpo）で使う版 = 絵を読む関数（fb）を抜いた物（頂点の側では絵の読み方が違う）
PRELUDE2_VS = PRELUDE2[:PRELUDE2.index(" float4 fb(")] + "};" + " XG G;"

WHITE = "float3(1.0, 1.0, 1.0)"

# ════ ディフェンダーの膜（六角の盾）════
HEX_SHIELD = (
    "float lw = UV.x; float rnd = UV.y; float order = UV3.y;"
    " float3 sat = F.sat(Team);"
    " float ndv = abs(dot(normalize(N), normalize(V)));"
    " float fres = pow(1.0 - ndv, 2.2);"
    # 目の線: 外周へ向かって明るい。芯は白い
    " float lnk = smoothstep(0.10, 0.60, lw);"
    " float core = smoothstep(0.58, 0.94, lw);"
    # 面: 薄い色 + 縁の反り返り + 斜めに流れる光の帯 + たまに光る目 + むら
    " float4 nz = Texture2DSample(Noise, NoiseSampler, UV1 * float2(0.55, 0.42) + float2(Tm * 0.021, -Tm * 0.034));"
    " float band = pow(saturate(1.0 - abs(frac(UV1.y * 0.5 - UV1.x * 0.22 - Tm * 0.33) - 0.5) * 2.4), 3.0);"
    " float flick = 0.78 + 0.22 * sin(Tm * 2.7 + rnd * 43.0);"
    " float pulse = pow(saturate(sin(Tm * 1.3 + rnd * 6.2831853) * 0.5 + 0.5), 7.0);"
    # 被弾（4 つまで）: 輪が走る所の線が白く燃え、当たった点の目が明るむ
    " float hr = max(max(G.ring(Wp, Hit0, Tm, 380.0, 55.0), G.ring(Wp, Hit1, Tm, 380.0, 55.0)), max(G.ring(Wp, Hit2, Tm, 380.0, 55.0), G.ring(Wp, Hit3, Tm, 380.0, 55.0)));"
    " float hf = max(max(G.flash(Wp, Hit0, Tm, 120.0), G.flash(Wp, Hit1, Tm, 120.0)), max(G.flash(Wp, Hit2, Tm, 120.0), G.flash(Wp, Hit3, Tm, 120.0)));"
    " float faceA = (0.17 + 0.26 * fres + 0.06 * nz.r + 0.14 * band + 0.14 * pulse) * OwnK;"
    " float lineA = lnk * (0.72 + 0.28 * flick) * (0.45 + 0.55 * OwnK) * LineK;"   # LineK = 技の抜けを埋める回（既定の天蓋 = 波紋だけの薄い層・既定 1 = 前のまま）
    " float3 faceC = sat * (1.25 + 1.3 * fres + 1.2 * band + 1.6 * pulse);"
    " float3 lineC = lerp(sat * GB, " + WHITE + " * GC, core * 0.85);"
    " float3 col = lerp(faceC, lineC, lnk);"
    " float al = lerp(faceA, lineA, lnk);"
    " col = lerp(col, " + WHITE + " * (GC * 1.35), saturate(hr * (0.30 + 0.70 * lnk) + hf * 0.85));"
    " al = saturate(al + hr * (0.22 + 0.65 * lnk) + hf * 0.60);"
    # 開く: 目が中心から外へ順に出る（大きさは wpo）。出た瞬間の目は白く閃く
    " float k = saturate(Open * 1.6 - order * 0.6);"
    " float born = saturate(1.0 - abs(k - 0.55) * 3.0) * step(Open, 0.999);"
    " col = lerp(col, " + WHITE + " * GC, born * 0.7);"
    " al = saturate(al + born * 0.35) * step(0.02, k);"
    " return float4(col, al);"
)
HEX_SHIELD_WPO = (
    "float3 C = float3(UV2.x, UV2.y, UV3.x); float order = UV3.y;"
    " float k = saturate(Open * 1.6 - order * 0.6);"
    " float s = F.eb(k, 1.6, 0.0);"
    " float3 nl = normalize(C);"
    " float dent = max(max(G.ring(Wp, Hit0, Tm, 380.0, 70.0), G.ring(Wp, Hit1, Tm, 380.0, 70.0)), max(G.ring(Wp, Hit2, Tm, 380.0, 70.0), G.ring(Wp, Hit3, Tm, 380.0, 70.0)));"
    " return (Lp - C) * (s - 1.0) - nl * (dent * 7.0 + (1.0 - s) * 18.0);"
)

# ════ ディフェンダーの膜・殻（SM_X2_HexShell）: 六角の目は UV から描く（平らな辺が上下）・外形に明るい縁の線・面はしっかり青い ════
HEX_SHELL = (
    "float rho = UV1.x;"
    " float2 g = float2(UV.y, UV.x) * 0.5773503;"                # 目の座標（平らな辺が上下 = 軸を入れ替える）。0.577 = 目の中心の間隔 √3 × 半径 に合わせる
    " float2 h1 = float2(1.0, 1.7320508);"
    " float2 ga = fmod(g + h1 * 50.0, h1) - h1 * 0.5;"
    " float2 gb = fmod(g + h1 * 50.5, h1) - h1 * 0.5;"
    " float pick = step(dot(ga, ga), dot(gb, gb));"
    " float2 gv = lerp(gb, ga, pick);"
    " float2 cc = g - gv;"
    " float hd = max(abs(gv.x), dot(abs(gv), float2(0.5, 0.8660254)));"   # 0 = 目の真ん中・0.5 = 目の線の上
    " float rnd = frac(sin(dot(cc, float2(127.1, 311.7))) * 43758.5453);"
    " float order = saturate(length(cc) / 4.2);"
    " float3 sat = F.sat(Team);"
    " float ndv = abs(dot(normalize(N), normalize(V)));"
    " float fres = pow(1.0 - ndv, 2.0);"
    " float lnk = smoothstep(0.415, 0.470, hd);"                # 目の線
    " float core = smoothstep(0.455, 0.492, hd);"
    " float rim = smoothstep(0.90, 0.975, rho);"                # 外形の明るい縁
    " float rimc = smoothstep(0.955, 0.995, rho);"
    " float4 nz = Texture2DSample(Noise, NoiseSampler, UV * float2(0.045, 0.060) + float2(Tm * 0.021, -Tm * 0.034));"
    " float band = pow(saturate(1.0 - abs(frac(UV.y * 0.085 - UV.x * 0.035 - Tm * 0.33) - 0.5) * 2.4), 3.0);"
    " float flick = 0.80 + 0.20 * sin(Tm * 2.7 + rnd * 43.0);"
    " float pulse = pow(saturate(sin(Tm * 1.3 + rnd * 6.2831853) * 0.5 + 0.5), 7.0);"
    " float hr = max(max(G.ring(Wp, Hit0, Tm, 380.0, 55.0), G.ring(Wp, Hit1, Tm, 380.0, 55.0)), max(G.ring(Wp, Hit2, Tm, 380.0, 55.0), G.ring(Wp, Hit3, Tm, 380.0, 55.0)));"
    # 締める回の判定の後（docs/78 §5z-13 判定 5・controls.md §5）: 盾に当たった時の光 = 材の 6 つの数（C++ の表 xgear.CCFxShieldHit が書く）。
    #   HitFace = 面の光の重み / HitLine = 目の線と縁の光の重み / HitFlash = 当たった点の白熱の重み / HitRad = 白熱の半径 cm / HitHot = 光の行き先（白 × GC × これ）/
    #   HitHole = 当たった点から この半径 cm の内は面を光らせない（盾ごしの相手を隠さない）。既定 = 1・1・1・120・1.35・0 = 素材の回と同じ数。
    " float hf = max(max(G.flash(Wp, Hit0, Tm, HitRad), G.flash(Wp, Hit1, Tm, HitRad)), max(G.flash(Wp, Hit2, Tm, HitRad), G.flash(Wp, Hit3, Tm, HitRad)));"
    " float hon = step(1.0, HitHole);"
    " float hole = min(min(lerp(1.0, smoothstep(HitHole * 0.6, HitHole + 1.0, length(Wp - Hit0.xyz)), hon * step(0.0, Tm - Hit0.w) * step(Tm - Hit0.w, 0.65)),"
    "  lerp(1.0, smoothstep(HitHole * 0.6, HitHole + 1.0, length(Wp - Hit1.xyz)), hon * step(0.0, Tm - Hit1.w) * step(Tm - Hit1.w, 0.65))),"
    "  min(lerp(1.0, smoothstep(HitHole * 0.6, HitHole + 1.0, length(Wp - Hit2.xyz)), hon * step(0.0, Tm - Hit2.w) * step(Tm - Hit2.w, 0.65)),"
    "  lerp(1.0, smoothstep(HitHole * 0.6, HitHole + 1.0, length(Wp - Hit3.xyz)), hon * step(0.0, Tm - Hit3.w) * step(Tm - Hit3.w, 0.65))));"
    " float lines = max(lnk, rim);"
    " float faceA = (0.36 + 0.22 * fres + 0.06 * nz.r + 0.12 * band + 0.14 * pulse + 0.10 * (1.0 - hd * 2.0) + 0.10 * smoothstep(0.55, 1.0, rho)) * OwnK;"
    " float lineA = lines * (0.78 + 0.22 * flick) * (0.50 + 0.50 * OwnK);"
    " float3 faceC = sat * (1.05 + 1.1 * fres + 1.0 * band + 1.5 * pulse + 0.35 * rnd);"
    " faceC = faceC * min(1.0, 1.25 / max(max(faceC.r, faceC.g), max(faceC.b, 0.001)));"
    " float3 lineC = lerp(sat * GB, " + WHITE + " * GC, saturate(max(core, rimc) * 0.85));"
    " float3 col = lerp(faceC, lineC, lines);"
    " float al = lerp(faceA, lineA, lines);"
    " float fw = (1.0 - lines) * HitFace * hole;"
    " float lw = lines * HitLine;"
    " col = lerp(col, " + WHITE + " * (GC * HitHot), saturate(fw * (hr * 0.30 + hf * HitFlash * 0.85) + lw * (hr * 1.00 + hf * HitFlash * 0.85)));"
    " al = saturate(al + fw * (hr * 0.22 + hf * HitFlash * 0.60) + lw * (hr * 0.87 + hf * HitFlash * 0.60));"
    # 開く: 目が中心から外へ順に灯る（灯った瞬間は白く閃く）。縁の線は最後に閉じる
    " float k = saturate(Open * 1.7 - order * 0.7);"
    " float born = saturate(1.0 - abs(k - 0.5) * 2.6) * step(Open, 0.999);"
    " col = lerp(col, " + WHITE + " * GC, born * 0.75);"
    " al = saturate(al + born * 0.4) * smoothstep(0.0, 0.25, k) * lerp(1.0, smoothstep(0.55, 1.0, Open), rim);"
    " return float4(col, al);"
)
HEX_SHELL_WPO = (
    "float3 nl = normalize(float3(UV2.x, UV2.y, UV3.x));"
    " float dent = max(max(G.ring(Wp, Hit0, Tm, 380.0, 70.0), G.ring(Wp, Hit1, Tm, 380.0, 70.0)), max(G.ring(Wp, Hit2, Tm, 380.0, 70.0), G.ring(Wp, Hit3, Tm, 380.0, 70.0)));"
    " float s = F.eb(saturate(Open), 1.4, 0.0);"                 # 張る = 殻が少し小さい所から行き過ぎて戻る
    " return Lp * (0.90 + 0.10 * s - 1.0) - nl * dent * 7.0;"
)

# ════ ディフェンダーの波状の壁（切り子の結晶の板）════
CRYSTAL_WALL = (
    "float d = min(UV.x, min(UV.y, UV1.x)); float rnd = UV1.y; float kind = UV3.x; float rnd2 = UV3.y; float z = UV2.y;"
    " float side = dot(normalize(Ox), normalize(V));"
    " float isf = step(0.9, kind); float isb = step(kind, 0.1);"
    " float back = saturate(isf * step(side, 0.0) + isb * step(0.0, side));"   # 向こう側の面（前の面をカメラが後ろから見ている・後ろの面を前から見ている）
    " float3 sat = F.sat(Team);"
    " float3 n = normalize(N);"
    " float ndv = abs(dot(n, normalize(V)));"
    " float fres = pow(1.0 - ndv, 2.0);"
    " float px = max(Pd * 0.0015, 1.0);"                 # 遠くでも継ぎ目が 1 画素を切らない太さ cm
    " float capk = step(abs(kind - 0.25), 0.1);"         # 節の境の面 = 継ぎ目を出さない
    " float seamk = saturate((isf + isb) * (1.0 - back) + step(abs(kind - 0.75), 0.1));"   # 継ぎ目の線 = カメラに近い側の面と峰（向こう側の面と節の境の面は面だけ = どちらから見ても線は 1 組）
    " float seam = (1.0 - smoothstep(px * 1.4, px * 3.4, d)) * seamk;"
    " float halo = (1.0 - smoothstep(px * 3.0, px * 8.5 + 6.0, d)) * seamk;"
    " float vd = min(max(UV.x, UV.y), min(max(UV.y, UV1.x), max(UV.x, UV1.x)));"
    " float star = (1.0 - smoothstep(px * 2.5, px * 8.0 + 6.0, vd)) * seamk;"
    # 面: 面ごとの明るさ・決まった向きで光る面・足元の光・上の縁・中の割れ目ときらめき
    " float3 L = normalize(float3(-0.45, 0.35, 0.82));"
    " float gl = pow(saturate(dot(n, L) * 0.5 + 0.5), 5.0);"
    " float baseGlow = pow(1.0 - saturate(z * 2.2), 2.0);"
    " float topGlow = smoothstep(0.78, 1.0, z);"
    " float rays = Texture2DSample(Noise, NoiseSampler, float2(UV2.x * 5.0, z * 0.22 + Tm * 0.03)).b * pow(1.0 - saturate(z * 1.6), 2.0);"
    " float4 nz = Texture2DSample(Noise, NoiseSampler, float2(UV2.x * 3.2, z * 1.4) + V.xy * 0.06 + float2(0.0, Tm * 0.02));"
    " float inner = nz.g * 0.55 + nz.a * 0.9;"
    " float nearK = lerp(0.10, 1.0, saturate((Pd - 250.0) / 550.0));"
    " float faceA = (0.60 + 0.16 * rnd + 0.22 * fres + 0.18 * gl + 0.30 * baseGlow + 0.30 * rays + 0.08 * inner) * lerp(1.0, 0.45, capk) * nearK;"
    " float3 faceC = sat * (0.75 + 1.1 * rnd + 1.6 * gl + 1.6 * baseGlow + 0.8 * topGlow) + " + WHITE + " * (0.7 * gl * rnd2 + 0.4 * inner * rnd + 2.2 * rays + 2.6 * baseGlow * baseGlow);"
    " faceC = faceC * min(1.0, lerp(1.0, 2.2, baseGlow * baseGlow) / max(max(faceC.r, faceC.g), max(faceC.b, 0.001)));"
    " float3 seamC = lerp(sat * GB, " + WHITE + " * GC, seam);"
    " float3 col = lerp(faceC, seamC, max(seam, halo * 0.70));"
    " col = lerp(col, " + WHITE + " * (GC * 1.25), star * 0.9);"
    " float lineK = lerp(0.35, 1.0, saturate((Pd - 300.0) / 900.0));"
    " float al = max(faceA, max(max(seam * 0.97, halo * 0.62), star) * lineK);"
    " float foot = pow(1.0 - saturate(z * 5.0), 2.0) * (1.0 - capk);"
    " al = max(al, foot * 0.62);"
    # 向こう側の面は薄く（線が二重に見えてうるさい = 下見）
    " col = col * lerp(1.0, 0.55, back);"
    " al = al * lerp(1.0, 0.18, back);"
    # 進む間（Phase 0）= 薄く・下から上へ光の帯が流れる。固まった瞬間（Flash 1 → 0）= 継ぎ目が白く閃く
    " float mv = 1.0 - saturate(Phase);"
    " float sweep = pow(saturate(1.0 - abs(frac(z * 1.5 - Tm * 1.4) - 0.5) * 2.6), 2.0);"
    " float farK = saturate((Pd - 600.0) / 900.0);"
    " float alMv = max(faceA * (0.10 + 0.22 * sweep), max(seam * 0.42, halo * 0.16)) * lerp(1.0, 0.14, smoothstep(0.12, 0.80, z));"
    " al = lerp(al, lerp(alMv, al * (0.70 + 0.20 * sweep), farK), mv);"
    " col = col + sat * (1.4 * sweep * mv);"
    " col = lerp(col, " + WHITE + " * GC, saturate(Flash * (0.25 + 0.75 * max(seam, halo))));"
    " al = saturate(al + Flash * 0.30);"
    " col = lerp(sat * (GB * 0.55), col, lerp(0.30, 1.0, saturate((Pd - 300.0) / 900.0)) * lerp(1.0, lerp(0.45, 0.90, farK), mv));"
    # 被弾
    " float hr = max(max(G.ring(Wp, Hit0, Tm, 420.0, 60.0), G.ring(Wp, Hit1, Tm, 420.0, 60.0)), max(G.ring(Wp, Hit2, Tm, 420.0, 60.0), G.ring(Wp, Hit3, Tm, 420.0, 60.0)));"
    " float hf = max(max(G.flash(Wp, Hit0, Tm, 130.0), G.flash(Wp, Hit1, Tm, 130.0)), max(G.flash(Wp, Hit2, Tm, 130.0), G.flash(Wp, Hit3, Tm, 130.0)));"
    " col = lerp(col, lerp(sat * GB * 1.8, " + WHITE + " * GC, 0.35 + 0.65 * max(seam, halo)), saturate(hr * (0.45 + 0.35 * rnd + 0.40 * max(seam, halo)) + hf * 0.8));"
    " al = saturate(al + hr * (0.26 + 0.40 * max(seam, halo)) + hf * 0.55);"
    # 生える（Grow 0 → 1）: 床から上へ・生えている境が白く光る
    " float g = Grow * 1.08;"
    " float cut = step(z, g);"
    " float front = (1.0 - smoothstep(0.0, 0.07, g - z)) * cut * step(Grow, 0.999);"
    " col = lerp(col, " + WHITE + " * GC, front);"
    " al = saturate(al + front) * cut;"
    " return float4(col, al);"
)

# ════ 結晶の欠片（メッシュの粒）: 透ける面 + 白い稜 + 向きで光る面。年齢の終わりに稜から消える ════
CRYSTAL = (
    "float d = min(UV.x, min(UV.y, UV1.x)); float rnd = UV1.y;"
    " float3 sat = SATC;"
    " float3 n = normalize(N);"
    " float ndv = abs(dot(n, normalize(V)));"
    " float fres = pow(1.0 - ndv, 2.0);"
    " float seam = 1.0 - smoothstep(0.5, 1.7, d);"
    " float3 L = normalize(float3(-0.45, 0.35, 0.82));"
    " float gl = pow(saturate(abs(dot(n, L))), 6.0);"
    " float t = saturate(Rt);"
    " float hot = 1.0 - F.eo(t / 0.50, Lin);"            # 割れた直後は白熱
    " float3 col = sat * (0.9 + 1.2 * rnd + 1.8 * gl + 1.2 * fres) + " + WHITE + " * (1.4 * gl);"
    " col = lerp(col, lerp(sat * GB, " + WHITE + " * GC, 0.55), seam);"
    " col = lerp(col, " + WHITE + " * GC, hot * 0.6);"
    " float al = saturate(0.22 + 0.34 * fres + 0.50 * gl + seam * 0.90 + hot * 0.35);"
    " al = al * (1.0 - F.ei((t - 0.62) / 0.38, Lin));"
    " return float4(col, al);"
)

# ════ 絵のコマ送りの破裂（板・カメラへ向く・粒ごとに回る）════
FB_BURST = (
    "float t = lerp(1.0 - pow(1.0 - saturate(Rt), 1.45), saturate(Rt), Lin);"
    " float a0 = Sd * 6.2831853;"
    " float2 p = UV - 0.5;"
    " p.x = p.x * lerp(1.0, -1.0, step(0.5, frac(Sd * 7.31)));"
    " float2 q = float2(p.x * cos(a0) - p.y * sin(a0), p.x * sin(a0) + p.y * cos(a0)) * ZOOM + 0.5;"
    " float inside = step(0.0, q.x) * step(q.x, 1.0) * step(0.0, q.y) * step(q.y, 1.0);"
    " float4 a = G.fb(FBTEX, FBTEXSampler, q, t, 8.0);"
    " float3 sat = SATC;"
    # 3 段: 暗い縁（明るい背景の前でも輪郭が残る）→ チームの色の面（軸へ向かって明るい・片側が暗い）→ 白熱の芯（根元だけ）
    " float3 col = lerp(sat * 0.42, sat * GB * (0.50 + 0.80 * a.g), smoothstep(0.08, 0.30, a.g));"
    " col = lerp(col, lerp(sat * GB * 1.6, " + WHITE + " * GC, 0.60), smoothstep(0.25, 0.85, a.r));"
    " col = lerp(col, lerp(sat * GB * 2.0, " + WHITE + " * GC, 0.6), saturate(a.b * 1.6));"
    # 面は透かす（r2: 1 色の不透明な切り抜きに見えた）= 縁の暗い線は濃く・面は半透明で軸と白熱の所だけ濃い
    " float rimk = 1.0 - smoothstep(0.06, 0.20, a.g);"
    " float alk = lerp(0.42 + 0.50 * a.g, 0.92, rimk);"
    " alk = max(alk, saturate(a.r * 1.5 + a.b * 2.0));"
    " return float4(col, saturate(a.a * 1.2) * alk * inside);"
)

# ════ 絵のコマ送りの塵（世界の光を受ける）════
FB_DUST = (
    "float t = lerp(1.0 - pow(1.0 - saturate(Rt), 1.6), saturate(Rt), Lin);"
    " float2 p = UV - 0.5;"
    " p.x = p.x * lerp(1.0, -1.0, step(0.5, frac(Sd * 7.31)));"
    " float2 q = p * (0.90 + 0.25 * frac(Sd * 3.7)) + 0.5;"
    " float4 a = G.fb(Dust, DustSampler, q, t, 8.0);"
    " float lit = 0.42 + 0.70 * a.g + 0.12 * (a.b - 0.5) * lerp(1.0, -1.0, step(0.5, frac(Sd * 7.31)));"
    " float3 col = DCOL * lit;"
    " return float4(col, a.a * DOP);"
)


def sub(code, **kw):
    out = code
    for k in sorted(kw, key=len, reverse=True):
        v = kw[k]
        out = out.replace(k, v if isinstance(v, str) else ("%.4f" % v))
    return out


def v3(r, g, b):
    return "float3(%.3f, %.3f, %.3f)" % (r, g, b)


TEAMSAT = "F.sat(Team)"
HITS = {"Hit0": (0.0, 0.0, 0.0, -99.0), "Hit1": (0.0, 0.0, 0.0, -99.0), "Hit2": (0.0, 0.0, 0.0, -99.0), "Hit3": (0.0, 0.0, 0.0, -99.0)}

# 材の一覧: 名前 → dict
#   code・inputs（式が読む名前）・team（True = A と F の 2 つ / False = N の 1 つ）・seed（"world" / "none"）・tex（絵）・params・vparams
#   wpo・wpo_inputs・wpo_local / lit（世界の光を受ける）/ cap（色みを保つ上限）/ nf（カメラの近くで薄れる 始まり・幅 cm）/ usage = "mesh"（部品に付ける材）| "particle"
MATS = {
    "HexShield": dict(code=sub(HEX_SHIELD, GB=3.0, GC=3.6), inputs=["UV", "UV1", "UV3", "N", "V", "Wp", "Tm", "Team"], tex=["Noise"],
                      params={"Open": 1.0, "OwnK": 1.0, "LineK": 1.0}, vparams=dict(HITS),
                      wpo=HEX_SHIELD_WPO, wpo_inputs=["UV2", "UV3", "Lp", "Wp", "Tm"], wpo_local=True, team=True, usage="mesh", nf=(60.0, 160.0)),
    "HexShell": dict(code=sub(HEX_SHELL, GB=3.0, GC=3.8), inputs=["UV", "UV1", "N", "V", "Wp", "Tm", "Team"], tex=["Noise"],
                     params={"Open": 1.0, "OwnK": 1.0, "HitFace": 1.0, "HitLine": 1.0, "HitFlash": 1.0, "HitRad": 120.0, "HitHot": 1.35, "HitHole": 0.0}, vparams=dict(HITS),
                     wpo=HEX_SHELL_WPO, wpo_inputs=["UV2", "UV3", "Lp", "Wp", "Tm"], wpo_local=True, team=True, usage="mesh", nf=(60.0, 160.0)),
    "CrystalWall": dict(code=sub(CRYSTAL_WALL, GB=2.4, GC=3.6), inputs=["UV", "UV1", "UV2", "UV3", "N", "V", "Wp", "Tm", "Team", "Ox", "Pd"], tex=["Noise"],
                        params={"Phase": 2.0, "Grow": 1.0, "Flash": 0.0}, vparams=dict(HITS), team=True, usage="mesh", nf=(80.0, 320.0)),
    "Crystal": dict(code=sub(CRYSTAL, SATC=TEAMSAT, GB=2.4, GC=3.6), inputs=["UV", "UV1", "N", "V", "Rt", "Team", "Lin"], team=True, usage="particle", cap=2.4, nf=(90.0, 260.0)),
    "CrystalN": dict(code=sub(CRYSTAL, SATC=v3(0.62, 0.66, 1.0), GB=2.2, GC=3.4), inputs=["UV", "UV1", "N", "V", "Rt", "Lin"], team=False, usage="particle", cap=2.4, nf=(90.0, 260.0)),
    "FbBurst": dict(code=sub(FB_BURST, FBTEX="Burst", SATC=TEAMSAT, GB=3.2, GC=6.0, ZOOM=1.0), inputs=["UV", "Rt", "Sd", "Team", "Lin"], tex=["Burst"], team=True, seed="world", usage="particle"),
    "FbBurstH": dict(code=sub(FB_BURST, FBTEX="BurstH", SATC=TEAMSAT, GB=3.4, GC=6.5, ZOOM=1.0), inputs=["UV", "Rt", "Sd", "Team", "Lin"], tex=["BurstH"], team=True, seed="world", usage="particle"),
    "FbDust": dict(code=sub(FB_DUST, DCOL=v3(0.80, 0.78, 0.84), DOP=0.55), inputs=["UV", "Rt", "Sd", "Lin"], tex=["Dust"], team=False, seed="world", usage="particle", lit=True),
}
# ════ 第 2 段・第 3 段: メッシュで描く効果（C++ の X2Draw が毎フレーム置く）。色 = Col（RGB = 色・A = 強さ 0〜1）・P0〜P3 = 材ごとの数 ════
# ---- 帯（SM_X2_Ribbon・カメラへ向く）: P0 = 長さ cm / P1 = 0 回復の流れ（2 本の縒り + 流れる節）・1 稲妻（絵の段が 1/24 秒ごとに替わる）/ P2 = 強さ 0〜1 / P3 = 弧の高さ cm（wpo）
BEAM = (
    "float u = UV.x; float v = (UV.y - 0.5) * 2.0;"
    " float len = max(P0, 100.0);"
    " float uu = u * len / 400.0;"
    " float ends = saturate(u / 0.04) * saturate((1.0 - u) / 0.04);"
    " float n1 = Texture2DSample(Noise, NoiseSampler, float2(uu - Tm * 1.7, v * 0.23 + 0.31)).b;"
    " float n2 = Texture2DSample(Noise, NoiseSampler, float2(uu * 1.7 - Tm * 2.9, v * 0.31 + 0.77)).b;"
    " float s1 = sin(uu * 5.2 - Tm * 6.0);"
    " float c1 = 1.0 - smoothstep(0.0, 0.17, abs(v - 0.42 * s1));"
    " float c2 = 1.0 - smoothstep(0.0, 0.17, abs(v + 0.42 * s1));"
    " float core = 1.0 - smoothstep(0.0, 0.10, abs(v));"
    " float sheath = (1.0 - smoothstep(0.25, 1.0, abs(v))) * (0.35 + 0.65 * n1);"
    " float bead = pow(saturate(1.0 - abs(frac(uu * 0.9 - Tm * 2.2) - 0.5) * 6.0), 2.0) * (1.0 - smoothstep(0.0, 0.30, abs(v)));"
    " float row = floor(frac(floor(Tm * 24.0) * 0.137 + 0.5) * 8.0);"
    " float4 arc = Texture2DSample(Arc, ArcSampler, float2(frac(uu * 0.35 + row * 0.37), (row + saturate(UV.y)) / 8.0));"
    " float heal = saturate(max(max(c1, c2) * 0.9, core * 0.55) + bead);"
    " float stun = saturate(arc.r * 1.3 + arc.b * 0.9);"
    " float solid = saturate(core * 1.1 + (1.0 - smoothstep(0.25, 0.80, abs(v))) * 0.85);"   # P1 = 2: 芯の明るい一本の帯（r2: 縁の線・稲妻の芯 / r3: 幅いっぱいに濃く = 明るい背景で淡いピンクに溶けた）
    " float m = (P1 < 1.5) ? lerp(heal, stun, saturate(P1)) : solid;"
    " float glow = (P1 < 1.5) ? lerp(sheath * 0.55, arc.g * 0.7, saturate(P1)) : sheath * 0.30;"
    " float3 col = lerp(Col.rgb * (1.4 + 1.2 * n2), " + WHITE + " * 3.6, saturate(m * (0.55 + 0.45 * P2)) * (1.0 - Sat));"   # Sat = 技の抜けを埋める回（既定の帯 = 白みを減らして明るい背景でも色で読む・0 = 前のまま）
    " float al = saturate(m + glow * (0.6 + 0.4 * n2)) * ends * Col.a;"
    " return float4(col * (0.8 + 0.5 * P2), al);"
)
BEAM_WPO = (
    "float3 ax = normalize(Ox);"
    " float3 side = normalize(cross(ax, normalize(Cp - Wp)));"
    " float u = Lp.x / 100.0;"
    " float3 off = side * (Lp.y * length(Oy)) - Oy * Lp.y;"          # 元の幅の向きを消して、カメラへ向く幅へ
    " off = off + float3(0.0, 0.0, 1.0) * (sin(u * 3.14159265) * P3);"
    " return off;"
)
# ---- 幕（SM_X2_Tube・区画の縁に立つ光の幕）: P0 = 周りの絵の回数 / P1 = 足元の破線の回る速さ / P2 = 出入りの濃さ 0〜1 / P3 = 未使用
CURTAIN = (
    "float h = UV.y; float a = UV.x;"
    " float ta = a * max(P0, 1.0) + 0.13;"
    " float tooth = abs(frac(ta) - 0.5) * 2.0;"                                        # 0 = 歯の真ん中・1 = 歯の境
    " float hrnd = frac(sin(floor(ta) * 12.9898) * 43758.5453);"
    " float ex = lerp(1.0, 2.4, saturate(P3)) * lerp(1.0, 0.25, saturate(P3 - 1.0)) * lerp(1.0, 8.0, saturate(P3 - 2.0));"
    " float toothH = lerp(0.38, 0.70, saturate(P3 - 1.0) * (1.0 - saturate(P3 - 2.0))) * (1.0 + 0.62 / 0.38 * hrnd * (1.0 - 0.6 * saturate(P3 - 1.0) * (1.0 - saturate(P3 - 2.0)))) * pow(1.0 - tooth, ex);"
    " toothH = min(toothH, 1.0) * lerp(1.0, 0.75 + 0.25 * sin(Tm * 9.0 + floor(ta) * 1.7), saturate(P3 - 2.0));"
    " float inside = step(h, toothH);"
    " float edge = (1.0 - smoothstep(0.0, 0.05 + 0.04 * (1.0 - tooth), toothH - h)) * inside;"
    " float4 nz = Texture2DSample(Noise, NoiseSampler, float2(a * P0 * 0.5, h * 0.5 - Tm * 0.25));"
    " float streak = nz.b;"
    " float base = pow(1.0 - h, 2.2);"
    " float rim = 1.0 - smoothstep(0.0, 0.05, h);"
    " float dash = step(0.5, frac(a * P0 * 2.0 + Tm * P1));"
    " float side = lerp(0.70, 1.45, step(0.5, frac(ta)));"                             # 歯の左右 = 2 つの面
    " float ndv = abs(dot(normalize(N), normalize(V)));"
    " float al = saturate(inside * (0.34 + 0.34 * base + 0.20 * streak) + edge * 0.85 + rim * (0.70 + 0.30 * dash)) * Col.a * P2 * (0.60 + 0.40 * ndv);"
    " float3 col = lerp(Col.rgb * (1.1 + 0.9 * streak + 1.3 * base) * side, " + WHITE + " * 3.2, saturate(edge * 0.55 + rim * 0.16));"
    " return float4(col, al);"
)
# ---- 床の輪（SM_X2_Ring / RingThin・UV = 周り, 内 0 → 外 1）: P0 = 周りの山形の数 / P1 = 山形の流れる速さ（+ = 外へ・− = 内へ）/ P2 = 濃さ / P3 = 山形の濃さ 0〜1
FLOOR_RING = (
    "float a = UV.x; float r = UV.y;"
    " float f = frac(r * RADK - Tm * P1 + abs(frac(a * P0) - 0.5) * ZIG);"
    " float arrow = smoothstep(AW0, AW0 + 0.08, f) * (1.0 - smoothstep(0.84, 0.94, f)) * ARK;"
    " float outer = 1.0 - smoothstep(0.0, 0.22, 1.0 - r);"
    " float outc = 1.0 - smoothstep(0.0, 0.07, 1.0 - r);"
    " float inner = (1.0 - smoothstep(0.0, 0.06, r)) * INK;"
    " float n = Texture2DSample(Noise, NoiseSampler, float2(a * P0 * 0.5, r * 0.6 + Tm * 0.07)).r;"
    " float fill = FILL * (0.35 + 0.65 * r * r);"
    " float al = saturate(fill + arrow * P3 * (0.35 + 0.45 * r) * (0.7 + 0.5 * n) + outer * OUTK + inner) * Col.a * P2;"
    " float3 col = lerp(Col.rgb * (1.7 + 0.9 * n + 1.2 * arrow * P3), " + WHITE + " * 3.2, outc * 0.16 * OUTK);"
    " return float4(col, al);"
)
# ---- 道（SM_X2_Ribbon を床に寝かせる・カメラへ向けない）: P0 = 長さ cm / P1 = 山形の流れる速さ / P2 = 濃さ / P3 = 視認性の段（tune3・0 = 前 / 1 = 縁を太く + 前と後ろの縁 + 面の底と山形を明るく = 加速パネル）
ROAD = (
    "float u = UV.x * max(P0, 100.0) / 400.0; float v = abs(UV.y - 0.5) * 2.0;"
    " float f = frac(u - Tm * P1 - v * 0.45);"
    " float band = smoothstep(0.0, 0.08, f) * (1.0 - smoothstep(0.30, 0.42, f));"
    " float vis = saturate(P3);"
    " float edge = smoothstep(0.80 - 0.12 * vis, 0.90 - 0.10 * vis, v) * (1.0 - smoothstep(0.985, 1.0, v));"
    " float n = Texture2DSample(Noise, NoiseSampler, float2(u * 0.5 - Tm * 0.6, UV.y)).b;"
    " float ends = saturate(UV.x / 0.03) * saturate((1.0 - UV.x) / 0.03);"
    " float endE = vis * saturate((1.0 - smoothstep(0.03, 0.10, UV.x)) + (1.0 - smoothstep(0.03, 0.10, 1.0 - UV.x)));"
    " float al = saturate(0.10 + 0.10 * vis + band * (0.50 + 0.30 * n) * (1.0 - v * 0.5) * (1.0 + 0.6 * vis) + edge * 0.90 + endE * 0.90 + n * 0.12) * ends * Col.a * P2;"
    " float3 col = lerp(Col.rgb * (1.3 + n) * (1.0 + 0.5 * vis), " + WHITE + " * 3.0, saturate(edge * 0.45 + endE * 0.45));"
    " return float4(col, al);"
)
# ---- 柱（SM_X2_Tube を縦に伸ばす）: P0 = 高さの絵の回数 / P1 = 上へ流れる速さ / P2 = 濃さ / P3 = 0 芯が明るい光の柱・1 縁が明るい筒・2 色を保つ柱（tune3）
COLUMN = (
    "float h = UV.y; float a = UV.x;"
    " float n = Texture2DSample(Noise, NoiseSampler, float2(h * 0.35 * max(P0, 1.0) * 0.1 - Tm * P1 * 0.22, a * 4.0)).b;"
    " float n2 = Texture2DSample(Noise, NoiseSampler, float2(h * 0.6 - Tm * P1 * 0.35, a * 7.0 + 0.37)).b;"
    " float ndv = abs(dot(normalize(N), normalize(V)));"
    " float keep = step(1.5, P3);"   # v54（tune3）: P3 = 2 = 色を保つ柱（白へ寄せない・濃さで見せる = 明るい床と霞の前でもチームの色が残る）。P3 ≤ 1 は前の式のまま
    " float body = lerp(pow(ndv, 2.2), pow(ndv, 0.8) * pow(1.0 - ndv, 0.8) * 2.0, saturate(P3) * (1.0 - keep));"
    " float fade = pow(1.0 - h, lerp(1.6, 0.9, keep)) * smoothstep(0.0, 0.02, h);"
    " float al = saturate(body * (0.25 + 0.85 * n * n2 * 2.0 + 0.35 * pow(1.0 - h, 6.0)) + keep * 0.45 * (0.4 + 0.6 * n)) * fade * Col.a * P2;"
    " float3 colw = lerp(Col.rgb * (1.3 + 1.6 * n), " + WHITE + " * 3.4, saturate(body * n * n2 * 1.4 + 0.5 * pow(1.0 - h, 8.0)));"
    " float3 col = lerp(colw, Col.rgb * (0.8 + 0.6 * n), keep);"
    " return float4(col, al);"
)
# ---- 結晶の物（ドローンなど・年齢で消えない結晶）: 色 = Col
CRYSTAL_S = (
    "float d = min(UV.x, min(UV.y, UV1.x)); float rnd = UV1.y;"
    " float3 sat = Col.rgb;"
    " float3 n = normalize(N);"
    " float ndv = abs(dot(n, normalize(V)));"
    " float fres = pow(1.0 - ndv, 2.0);"
    " float seam = 1.0 - smoothstep(0.5, 1.7, d);"
    " float3 L = normalize(float3(-0.45, 0.35, 0.82));"
    " float gl = pow(saturate(abs(dot(n, L))), 6.0);"
    " float3 col = sat * (0.9 + 1.2 * rnd + 1.8 * gl + 1.2 * fres) + " + WHITE + " * (1.4 * gl);"
    " col = lerp(col, lerp(sat * 2.4, " + WHITE + " * 3.6, 0.55), seam);"
    " float al = saturate(0.42 + 0.30 * fres + 0.45 * gl + seam * 0.70) * Col.a;"
    " return float4(col, al);"
)
# ---- 密な結晶（技の抜けを埋める回 r2: 状態の欠片・ドローン・装甲の板）: 濃い色の面 + 明るい稜 + 縁 = 白い結晶の壁・明るい床の前でも形で読める
#      （CrystalS は淡く透けて、白い背景で溶けた = 批評 1 ラウンド目「淡い半透明の箱」）
CRYSTAL_D = (
    "float d = min(UV.x, min(UV.y, UV1.x)); float rnd = UV1.y;"
    " float3 sat = Col.rgb;"
    " float3 n = normalize(N);"
    " float ndv = abs(dot(n, normalize(V)));"
    " float fres = pow(1.0 - ndv, 2.0);"
    " float seam = 1.0 - smoothstep(0.35, 1.3, d);"
    " float3 L = normalize(float3(-0.45, 0.35, 0.82));"
    " float gl = pow(saturate(abs(dot(n, L))), 8.0);"
    " float face = 0.30 + 0.70 * rnd;"
    # 🔴 r2 の下見: 0.42 の面はこの画の露出で中間の明るさ = 淡いベージュ・淡い水色に写った = 面を暗く（色は濃く）・縁と稜で光らせる
    " float3 col = sat * (0.12 + 0.24 * face + 1.3 * fres + 1.4 * gl) + " + WHITE + " * (0.35 * gl);"   # r2 の下見 2: 0.06〜0.22 は暗い影絵 = 濃い色の面へ
    " col = lerp(col, sat * 2.2 + " + WHITE + " * 0.35, seam * 0.9);"
    " float al = saturate(0.93 + 0.07 * fres) * Col.a;"
    " return float4(col, al);"
)
# ---- 弾の芯（結晶の矢じり・メッシュの粒）: 白熱した芯 + チームの色の面 + 白い稜。年齢で消えない（当たるまで飛ぶ）
BOLT = (
    "float d = min(UV.x, min(UV.y, UV1.x)); float rnd = UV1.y;"
    " float3 sat = F.sat(Team);"
    " float3 n = normalize(N);"
    " float ndv = abs(dot(n, normalize(V)));"
    " float fres = pow(1.0 - ndv, 1.6);"
    " float seam = 1.0 - smoothstep(0.22, 0.80, d);"
    " float hot = 0.0 * ndv;"                                      # カメラへ真っすぐ向いた面だけ白熱が透ける（r2: 全体が白い塊に見えた）
    " float3 col = lerp(sat * GB * (0.45 + 1.0 * rnd), " + WHITE + " * GC, saturate(hot + seam * 0.85));"
    " col = col + sat * (1.8 * fres);"
    " float al = saturate(0.86 + 0.14 * fres + seam * 0.4);"
    " return float4(col, al);"
)
# ---- 弾の尾（SM_X2_RibbonX = 十字に組んだ帯・どの向きからも見える・メッシュの粒）: 先が太く後ろへ細る・筋の雑音が後ろへ流れる
TRAIL = (
    "float u = UV.x; float v = abs(UV.y - 0.5) * 2.0;"
    " float n = Texture2DSample(Noise, NoiseSampler, float2(u * TLEN + Tm * 3.2, UV.y * 0.6 + UV1.x * 0.37)).b;"
    " float n2 = Texture2DSample(Noise, NoiseSampler, float2(u * TLEN * 2.3 + Tm * 5.1, UV.y * 0.9 + 0.5)).r;"
    " float w = pow(saturate(1.0 - u), 0.75) * (0.55 + 0.45 * n2);"
    " float body = saturate(1.0 - v / max(w, 0.001));"
    " float core = pow(body, 3.0) * saturate(1.0 - u * 1.3);"
    " float streak = body * (0.30 + 1.0 * n) * saturate(1.0 - u);"
    " float3 sat = F.sat(Team);"
    " float3 col = lerp(sat * GB * (0.55 + 0.9 * n), " + WHITE + " * GC, saturate(core * 1.5));"
    " float al = saturate(streak * 1.5 + core) * smoothstep(0.0, 0.04, u);"
    " return float4(col, al);"
)
# ---- きらめきの粒（絵 Glint = 16 種の形・粒ごとに形と向きが違う・瞬く）: 場の昇る粒・漂う粒（前の回 = 式で描いた同じ星形の札）
GLINT = (
    "float t = saturate(Rt);"
    " float idx = floor(frac(Sd * 17.31) * 16.0);"
    " float2 c = float2(fmod(idx, 4.0), floor(idx / 4.0));"
    " float a0 = Sd * 6.2831853;"
    " float2 p = UV - 0.5;"
    " float grow = (0.35 + 0.65 * F.eo(t / 0.22, Lin)) * (1.0 - 0.55 * F.ei((t - 0.55) / 0.45, Lin));"
    " float2 q = float2(p.x * cos(a0) - p.y * sin(a0), p.x * sin(a0) + p.y * cos(a0)) / max(grow, 0.05) + 0.5;"
    " float inside = step(0.02, q.x) * step(q.x, 0.98) * step(0.02, q.y) * step(q.y, 0.98);"
    " float4 a = Texture2DSample(Glint, GlintSampler, (c + saturate(q)) / 4.0);"
    " float tw = 0.62 + 0.38 * sin(Tm * 9.0 + Sd * 40.0);"
    " float life = 1.0 - F.ei((t - 0.60) / 0.40, Lin);"
    " float3 sat = SATC;"
    " float3 col = lerp(sat * GB, " + WHITE + " * GC, pow(saturate(a.r), 2.2));"
    " return float4(col, saturate(a.r * 1.5) * tw * life * inside);"
)
COLP = {"Col": (1.0, 1.0, 1.0, 1.0)}
P4 = {"P0": 1.0, "P1": 0.0, "P2": 1.0, "P3": 0.0}
MATS.update({
    "Beam": dict(code=BEAM, inputs=["UV", "Tm"], tex=["Noise", "Arc"], params=dict(P4, Sat=0.0), vparams=dict(COLP), wpo=BEAM_WPO, wpo_inputs=["Lp", "Ox", "Oy", "Cp", "Wp"], team=False, usage="mesh", nf=(60.0, 140.0)),
    "Curtain": dict(code=CURTAIN, inputs=["UV", "N", "V", "Tm"], tex=["Noise"], params=dict(P4), vparams=dict(COLP), team=False, usage="mesh", nf=(120.0, 380.0)),
    "FloorDisc": dict(code=sub(FLOOR_RING, RADK=9.0, FILL=0.03, OUTK=0.0, INK=0.0, AW0=0.70, ARK=0.34, ZIG=0.5), inputs=["UV", "Tm"], tex=["Noise"], params=dict(P4), vparams=dict(COLP), team=False, usage="mesh", nf=(60.0, 140.0)),
    "FloorRing": dict(code=sub(FLOOR_RING, RADK=2.2, FILL=0.14, OUTK=0.80, INK=0.6, AW0=0.50, ARK=0.8, ZIG=1.2), inputs=["UV", "Tm"], tex=["Noise"], params=dict(P4), vparams=dict(COLP), team=False, usage="mesh", nf=(60.0, 140.0)),
    "Road": dict(code=ROAD, inputs=["UV", "Tm"], tex=["Noise"], params=dict(P4), vparams=dict(COLP), team=False, usage="mesh", nf=(60.0, 140.0)),
    "Column": dict(code=COLUMN, inputs=["UV", "N", "V", "Tm"], tex=["Noise"], params=dict(P4), vparams=dict(COLP), team=False, usage="mesh", nf=(450.0, 1100.0)),
    "CrystalS": dict(code=CRYSTAL_S, inputs=["UV", "UV1", "N", "V"], vparams=dict(COLP), team=False, usage="mesh", nf=(60.0, 160.0)),
    "CrystalD": dict(code=CRYSTAL_D, inputs=["UV", "UV1", "N", "V"], vparams=dict(COLP), team=False, usage="mesh", nf=(40.0, 120.0)),
    # スキルの出た瞬間のコマ送り（昼の露出で白へ抜けない濃さ = 前の回の BurstS と同じ上限 1.7）
    "FbBurstS": dict(code=sub(FB_BURST, FBTEX="BurstH", SATC=TEAMSAT, GB=2.8, GC=5.0, ZOOM=1.0), inputs=["UV", "Rt", "Sd", "Team", "Lin"], tex=["BurstH"], team=True, seed="world", usage="particle", cap=1.7),
    # 弾の姿（メッシュの粒）
    "Bolt": dict(code=sub(BOLT, GB=2.6, GC=7.0), inputs=["UV", "UV1", "N", "V", "Team"], team=True, usage="particle", nf=(60.0, 140.0)),
    "Trail": dict(code=sub(TRAIL, GB=3.0, GC=8.0, TLEN=1.6), inputs=["UV", "UV1", "Tm", "Team"], tex=["Noise"], team=True, usage="particle", nf=(60.0, 140.0)),
    "Glint": dict(code=sub(GLINT, SATC=TEAMSAT, GB=2.6, GC=6.0), inputs=["UV", "Rt", "Sd", "Team", "Lin", "Tm"], tex=["Glint"], team=True, seed="world", usage="particle", cap=1.3, nf=(350.0, 450.0)),
    "GlintG": dict(code=sub(GLINT, SATC=v3(1.0, 0.74, 0.36), GB=2.6, GC=6.0), inputs=["UV", "Rt", "Sd", "Lin", "Tm"], tex=["Glint"], team=False, seed="world", usage="particle", cap=1.6, nf=(350.0, 450.0)),
    "CrystalG": dict(code=sub(CRYSTAL, SATC=v3(1.0, 0.74, 0.36), GB=2.2, GC=3.4), inputs=["UV", "UV1", "N", "V", "Rt", "Lin"], team=False, usage="particle", cap=2.0, nf=(200.0, 400.0)),
    "FbDustD": dict(code=sub(FB_DUST, DCOL=v3(0.36, 0.33, 0.42), DOP=0.60), inputs=["UV", "Rt", "Sd", "Lin"], tex=["Dust"], team=False, seed="world", usage="particle", lit=True),
})
# ════ 技の VFX の抜けを埋める回（Ric 2026-12-06・tools/look/beta/vfx_m1/gap_design.md）════
#   機体の写し（Body のメッシュ・Nanite を切る）に掛ける面の材 HullFx・壁越しの輪郭 Xray・封印の斜線の輪 Glyph・色の版の粒（docs/92 §2 の状態の色）・「＋」の粒
#   Op = 画素の部品の中の位置 cm（機体が回っても模様が船体に付いて動く）
HULLH = (
    "struct XH {"
    " float h3(float3 p) { return frac(sin(dot(p, float3(127.1, 311.7, 74.7))) * 43758.5453); }"
    " float vn3(float3 p) { float3 i = floor(p); float3 f = frac(p); f = f * f * (3.0 - 2.0 * f);"
    "  float a = lerp(lerp(h3(i), h3(i + float3(1, 0, 0)), f.x), lerp(h3(i + float3(0, 1, 0)), h3(i + float3(1, 1, 0)), f.x), f.y);"
    "  float b = lerp(lerp(h3(i + float3(0, 0, 1)), h3(i + float3(1, 0, 1)), f.x), lerp(h3(i + float3(0, 1, 1)), h3(i + float3(1, 1, 1)), f.x), f.y);"
    "  return lerp(a, b, f.z); }"
    " float3 h33(float3 p) { return frac(sin(float3(dot(p, float3(127.1, 311.7, 74.7)), dot(p, float3(269.5, 183.3, 246.1)), dot(p, float3(113.5, 271.9, 124.6)))) * 43758.5453); }"
    "};"
    " XH H;"
)
# ---- 機体の写しの面（P1 = 種類: 0 破甲のひび / 1 麻痺の稲妻 / 2 減速の垂れる筋 / 3 封印の走査 / 4 透明の乱れ / 5 免疫の膜 / 6 残像）
#      P0 = 未使用 / P2 = 強さ 0〜1 / P3 = ひびの広がり 0〜1（種類 0）・色 = Col（A = 強さの掛け）
HULLFX = HULLH + (
    # 🔴 g1 の撮影（gapA1）: 9〜16 m の機体で模様が 1 画素に満たず読めなかった（升目 15〜42 cm・線 1〜3 cm）= 遊ぶ距離の大きさへ（1 画素 ≈ 2 cm → 線 7〜10 cm・升目 40〜70 cm）
    #    + 状態の色の縁（rim = カメラに対して傾いた面）= 遠くでも「何かの状態に掛かっている」が色で読める。形（ひび・稲妻・垂れる筋・走査線）は近くで読む
    " float m = P1; float k = saturate(P2) * Col.a;"
    " float3 n = normalize(N); float ndv = abs(dot(n, normalize(V)));"
    " float fres = pow(1.0 - ndv, 2.0);"
    " float rim = smoothstep(0.30, 0.95, 1.0 - ndv);"
    " float tq = floor(Tm * 24.0);"
    " float3 col = Col.rgb; float al = 0.0;"
    " if (m < 0.5) {"
    "  float3 p = Op * 0.0145; float3 ip = floor(p); float3 fp = frac(p); float d1 = 8.0; float d2 = 8.0;"
    "  [loop] for (int zz = -1; zz <= 1; zz++) { for (int yy = -1; yy <= 1; yy++) { for (int xx = -1; xx <= 1; xx++) {"
    "   float3 g = float3(xx, yy, zz); float d = length(g + H.h33(ip + g) - fp); if (d < d1) { d2 = d1; d1 = d; } else if (d < d2) { d2 = d; } } } }"
    "  float edge = 1.0 - smoothstep(0.0, 0.16, d2 - d1);"
    "  float rr = P3 * 320.0; float reach = 1.0 - smoothstep(rr - 60.0, rr + 10.0, length(Op));"
    "  float br = 0.80 + 0.20 * sin(Tm * 5.0 + d1 * 9.0);"
    "  al = (edge * (0.85 + 0.15 * br) + rim * 0.30) * reach;"
    # 🔴 r2: 色 × 3.0 と白 × 5.0 は明るい画で白く飛んだ（批評「色むら」「白い霜」）= 色を濃く・白は芯だけ
    "  col = lerp(Col.rgb * 1.6, float3(1.0, 0.80, 0.55) * 2.6, edge * edge * 0.22) * br;"
    " } else if (m < 1.5) {"
    "  float3 p = Op * 0.0085 + float3(tq * 0.37, tq * 0.71, tq * 0.13);"
    "  float nn = H.vn3(p) * 0.62 + H.vn3(p * 2.07 + 3.1) * 0.28 + H.vn3(p * 4.3 + 7.7) * 0.10;"
    "  float ln = 1.0 - smoothstep(0.0, 0.075, abs(nn - 0.5));"
    "  float msk = smoothstep(0.30, 0.50, H.vn3(Op * 0.004 + float3(tq * 0.21, 1.3, tq * 0.17)));"
    "  al = ln * msk * 1.15 + rim * 0.50 * (0.65 + 0.35 * H.h3(float3(tq, 1.0, 2.0)));"
    "  col = lerp(Col.rgb * 1.6, float3(1.0, 0.82, 0.45) * 2.8, ln * ln * 0.30);"
    " } else if (m < 2.5) {"
    "  float2 c = Op.xy / 38.0; float2 ic = floor(c); float rnd = H.h3(float3(ic, 3.7));"
    "  float colm = 1.0 - smoothstep(0.14, 0.26, length(frac(c) - 0.5 - (float2(rnd, frac(rnd * 7.3)) - 0.5) * 0.3));"
    "  float u = frac(Wp.z * 0.009 + Tm * (0.50 + 0.5 * rnd) + rnd * 7.0);"
    "  float st = pow(1.0 - smoothstep(0.0, 0.45, u), 1.6) * step(0.30, frac(rnd * 13.1));"
    "  al = colm * st * 1.25 + rim * 0.55;"
    "  col = lerp(Col.rgb * 1.5, float3(0.70, 0.92, 1.0) * 2.4, saturate(colm * st * (1.0 - u * 1.6)) * 0.5);"
    " } else if (m < 3.5) {"
    "  float bands = smoothstep(0.78, 0.96, frac(Wp.z * 0.022 - Tm * 0.85));"
    "  float sl = smoothstep(0.84, 1.0, frac((Op.x + Op.z) * 0.020 + Tm * 0.6));"
    "  al = bands * 0.85 + sl * 0.40 + rim * 0.22;"   # r3: 縁が「白っぽい膜」で敵の赤を褪せさせた
    "  col = lerp(Col.rgb * 1.6, float3(0.85, 0.70, 1.0) * 2.4, bands * 0.25);"
    " } else if (m < 4.5) {"
    "  float sl = floor(Wp.z / 7.0); float fz = frac(Wp.z / 7.0);"   # 🔴 g1: 30 cm の塊は白い四角の板に写った = 横の細い裂け目（7 cm の帯が 1/24 秒ごとに入れ替わる）
    "  float on = step(0.78, H.h3(float3(sl, tq * 1.37, 2.1)));"
    "  float tear = on * smoothstep(0.0, 0.25, fz) * (1.0 - smoothstep(0.75, 1.0, fz));"
    "  float jit = H.h3(float3(floor(Op.x / 25.0), sl, tq));"
    "  al = tear * (0.65 + 0.35 * jit) + rim * 0.42 * (0.6 + 0.4 * H.h3(float3(tq, 7.0, 3.0)));"
    # 🔴 r2: 白い乳白の膜に見えた（批評「透明そのものに見える」）= 紫のまま・白を混ぜない
    "  col = Col.rgb * (1.5 + 0.6 * tear * jit);"
    " } else if (m < 5.5) {"
    "  float3 c = frac(Op / 45.0); float3 e3 = 1.0 - smoothstep(0.0, 0.09, min(c, 1.0 - c));"
    "  float e = max(max(e3.x, e3.y), e3.z);"
    "  al = e * 0.45 + rim * 0.62;"
    "  col = Col.rgb * (1.4 + 1.0 * fres) + float3(1.0, 1.0, 1.0) * (fres * 0.5);"
    " } else if (m < 6.5) {"
    "  float sc = 0.85 + 0.15 * sin(Wp.z * 0.22 + Tm * 38.0);"
    "  al = (0.20 + 0.80 * fres) * sc;"
    "  col = Col.rgb * (1.2 + 1.5 * fres) + float3(1.0, 1.0, 1.0) * (fres * 0.25);"
    # 🔴 段 2（docs/78 §5z-15・§5z-17）: 7 = 突進の金の殻（機首 → 尾へ流れる筋）/ 8 = アーマーブレイクの構えの紫の炎（下 → 上へ舐める）/ 9 = 破甲の割れ目（色を付けない・白い芯）
    " } else if (m < 7.5) {"
    "  float2 c = Op.yz / 15.0; float rnd = H.h3(float3(floor(c), 5.1));"
    "  float u = frac(Op.x * 0.0042 + Tm * 3.4 + rnd * 9.0);"
    "  float st = pow(1.0 - u, 3.0) * step(0.30, rnd);"
    "  float lane = 1.0 - smoothstep(0.22, 0.48, abs(frac(c.x) - 0.5));"
    "  al = st * lane * 0.95 + rim * 0.80 + fres * 0.22 + 0.34;"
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
    " return float4(col, saturate(al) * k);"
)
HULLFX_WPO = "return normalize(N) * (P1 > 6.5 ? (P1 > 7.5 ? (P1 > 8.5 ? 5.0 : 9.0) : 6.5) : (P1 > 5.5 ? 0.5 : 5.0));"   # 機体の面から外へ。🔴 g1: 写しは Nanite の代わりの粗いメッシュ = 1.6 cm では本体の細かい面の内に沈んで隠れた → 5 cm
# ---- 🔴 VFX の外しの回（docs/96 §6.22）: 見えている機体の面に描く線（P1 = 種類: 0 破甲の割れ目 / 1 麻痺の稲妻 / 2 免疫の丸い殻）
#      足りない訳 = 在る HullFx は粗い写しの面に描く = 本物の面の内に沈んで、ところどころの白い染みにしか写らなかった（昼の撮影 n3 の C03）。ここでは写しを「描く範囲」にだけ使い、線は奥行きの画から戻した本物の面の位置に描く
#      （奥行きは自分で比べる = 写しの面から 42 cm より離れた物・壁の向こうは描かない）。線の太さは画素の傾きでそろえる（面が斜めの所で太いにじみにならない）
#      P0 = 部品の倍率（cm に直す）/ P2 = 強さ 0〜1 / P3 = ひびの広がり 0〜1（種類 0）・色 = Col
HULLLINE = HULLH + (
    " float k = saturate(P2) * Col.a; float3 col = Col.rgb; float al = 0.0;"
    " float pxc = max(Pd * 0.00115, 0.05);"
    " float3 p = Sop * max(P0, 0.01);"
    " float jump = max(length(ddx(p)), length(ddy(p)));"
    " if (P1 < 1.5) {"
    "  float win = (1.0 - smoothstep(24.0, 42.0, abs(Sdp - Pd))) * (1.0 - smoothstep(pxc * 6.0, pxc * 10.0, jump));"   # 奥行きが飛ぶ所（部品の縁）は線にしない
    "  if (P1 < 0.5) {"
    "   float3 w3 = float3(H.vn3(p * 0.10), H.vn3(p * 0.10 + 17.3), H.vn3(p * 0.10 + 31.7)) - 0.5;"
    "   float3 q = (p + w3 * 8.0) / 46.0; float3 ip = floor(q); float3 fp = q - ip; float d1 = 8.0; float d2 = 8.0; float3 v1 = float3(1, 0, 0); float3 v2 = float3(0, 1, 0); float3 qx = ddx(q); float3 qy = ddy(q);"
    "   [loop] for (int zz = -1; zz <= 1; zz++) { for (int yy = -1; yy <= 1; yy++) { for (int xx = -1; xx <= 1; xx++) {"
    "    float3 g = float3(xx, yy, zz); float3 v = g + H.h33(ip + g) - fp; float d = length(v); if (d < d1) { d2 = d1; v2 = v1; d1 = d; v1 = v; } else if (d < d2) { d2 = d; v2 = v; } } } }"
    "   float f = d2 - d1; float3 g3 = v1 / max(d1, 1e-4) - v2 / max(d2, 1e-4);"   # 境の線までの距離の傾きを式で出す（画素の差で出すと、線の真ん中で向きが反転して点線になる）
    "   float e = f / max(length(float2(dot(g3, qx), dot(g3, qy))), 1e-5);"
    "   float keep = smoothstep(0.40, 0.56, H.vn3(p * 0.040 + 5.0));"
    "   float w = max(1.0, 1.05 / pxc) * (0.45 + 0.65 * keep);"
    "   float nearl = 1.0 - smoothstep(0.10, 0.22, f);"
    "   float core = (1.0 - smoothstep(w * 0.6, w * 1.5, e)) * keep * nearl; float burn = (1.0 - smoothstep(w * 1.6, w * 3.4, e)) * keep * nearl * 0.75;"
    "   float rr = P3 * 260.0; float reach = 1.0 - smoothstep(rr - 40.0, rr, length(p));"
    "   al = max(core, burn) * reach * win;"
    "   col = lerp(float3(0.02, 0.012, 0.03), Col.rgb * (6.0 + 2.6 * sin(Tm * 4.4)), saturate(core / max(max(core, burn), 1e-4)));"
    "  } else {"
    "   float tq = floor(Tm * 14.0); float3 o = float3(tq * 0.73, tq * 1.31, tq * 0.47);"
    "   float nn = H.vn3(p * 0.018 + o) * 0.70 + H.vn3(p * 0.052 + o * 1.7 + 3.1) * 0.21 + H.vn3(p * 0.13 + 7.7 + o) * 0.09;"
    "   float f = abs(nn - 0.5); float e = f / max(length(float2(ddx(nn), ddy(nn))), 1e-5);"
    "   float msk = smoothstep(0.38, 0.52, H.vn3(p * 0.015 + o * 0.9 + 11.0));"
    "   float w = max(1.2, 1.5 / pxc); float nearl = 1.0 - smoothstep(0.04, 0.11, f);"
    "   float core = (1.0 - smoothstep(w * 0.6, w * 1.6, e)) * msk * nearl; float glow = (1.0 - smoothstep(w * 1.6, w * 5.0, e)) * msk * nearl * 0.92;"
    "   al = max(core, glow) * win;"
    "   col = lerp(Col.rgb * 3.2, float3(1.0, 0.90, 0.52) * 9.0, saturate(core / max(max(core, glow), 1e-4)));"
    "  }"
    " } else if (P1 > 2.5) {"
    # 種類 3 = 道具の丸い胴（上から光が当たった、つやのある金属）。奥行きを見ない材なので、手前に物が在る所は自分で消す
    "  float3 n = normalize(N); float3 v = normalize(V); float up = saturate(n.z * 0.5 + 0.5);"
    "  float sp = pow(saturate(dot(n, normalize(v + normalize(float3(-0.35, 0.45, 0.85))))), 36.0);"
    "  float rimm = smoothstep(0.55, 0.95, 1.0 - abs(dot(n, v))) * up;"
    "  col = Col.rgb * (lerp(0.20, 2.3, up * up) + rimm * 0.9) + sp * 4.5;"
    "  al = saturate((Sdp - Pd) / 4.0 + 1.0);"
    " } else {"
    # 種類 2 = 丸い殻 = 縁の線（カメラに対して寝た所）+ ごく薄い面。床や機体に触れる所はやわらかく消える
    "  float ndv = abs(dot(normalize(N), normalize(V)));"
    "  float rim = smoothstep(0.50, 0.80, 1.0 - ndv);"
    "  al = (0.10 + 0.90 * rim) * saturate((Sdp - Pd) / 14.0);"
    "  col = Col.rgb * (1.2 + 1.0 * rim);"
    " }"
    " return float4(col, saturate(al) * k);"
)
# ---- 壁越しの輪郭（奥行きを見ない = 壁の向こうでも描く）: 縁 + 上から下へ走る走査の線。P2 = 強さ
XRAY = (
    "float3 n = normalize(N); float ndv = abs(dot(n, normalize(V)));"
    " float rim = smoothstep(0.45, 0.85, 1.0 - ndv);"   # 🔴 r2: pow の縁はぼけた桃色の染みに写った（批評）= 帯の切れた縁の線
    " float scan = smoothstep(0.90, 1.0, frac(Wp.z * 0.014 - Tm * 0.55));"
    " float k = saturate(P2) * Col.a;"
    " float al = (0.18 + 0.82 * rim + 0.30 * scan) * k;"
    " float3 col = Col.rgb * (0.9 + 1.2 * rim) + " + WHITE + " * (rim * 0.25 + scan * 0.35);"
    " return float4(col, saturate(al));"
)
# ---- 封印の斜線の輪（SM_X2_Ring・UV = 周り, 内 0 → 外 1）: P0 = 斜線の数 / P1 = 斜線の流れる速さ / P2 = 濃さ
GLYPH = (
    "float a = UV.x; float r = UV.y;"
    " float band = smoothstep(0.0, 0.12, r) * (1.0 - smoothstep(0.88, 1.0, r));"
    " float s = frac(a * max(P0, 1.0) + r * 0.45 + Tm * P1);"
    " float slash = smoothstep(0.0, 0.06, s) * (1.0 - smoothstep(0.30, 0.38, s));"
    " float edge = (1.0 - smoothstep(0.0, 0.10, r)) + (1.0 - smoothstep(0.0, 0.10, 1.0 - r));"
    " float al = saturate(band * (0.16 + 0.76 * slash) + edge * 0.85) * saturate(P2) * Col.a;"
    " float3 col = lerp(Col.rgb * (1.4 + 1.0 * slash), " + WHITE + " * 2.6, saturate(edge * 0.25));"   # r2: 白が多く淡い卵色に写った
    " return float4(col, al);"
)
# ---- 「＋」の粒（絵 Plus = 2 × 2 の切り子の十字）: 回復。粒ごとに形が違う・少しだけ傾く・瞬く
PLUS = (
    "float t = saturate(Rt);"
    " float idx = floor(frac(Sd * 17.31) * 4.0);"
    " float2 c = float2(fmod(idx, 2.0), floor(idx / 2.0));"
    " float a0 = (Sd - 0.5) * 0.35;"
    " float2 p = UV - 0.5;"
    " float grow = (0.40 + 0.60 * F.eo(t / 0.25, Lin)) * (1.0 - 0.45 * F.ei((t - 0.60) / 0.40, Lin));"
    " float2 q = float2(p.x * cos(a0) - p.y * sin(a0), p.x * sin(a0) + p.y * cos(a0)) / max(grow, 0.05) + 0.5;"
    " float inside = step(0.02, q.x) * step(q.x, 0.98) * step(0.02, q.y) * step(q.y, 0.98);"
    " float4 a = Texture2DSample(Plus, PlusSampler, (c + saturate(q)) / 2.0);"
    " float tw = 0.75 + 0.25 * sin(Tm * 7.0 + Sd * 40.0);"
    " float life = 1.0 - F.ei((t - 0.62) / 0.38, Lin);"
    " float3 col = lerp(SATC * GB, " + WHITE + " * GC, pow(saturate(a.r), 2.4));"
    " return float4(col, saturate(a.r * 1.4) * tw * life * inside);"
)
_SPARK = _X1["SPARK"]
GAPC = {"H": (0.30, 1.0, 0.45), "P": (0.72, 0.52, 1.0), "B": (0.55, 0.85, 1.0), "R": (1.0, 0.52, 0.30),
        "I": (0.42, 0.84, 1.0), "L": (0.60, 1.0, 0.18)}   # RI1 段 1（X3）: 氷の白い水色（スローフィールド）・黄緑（回復の弾 #B2FF48 = HP の緑 H と別）。前の 4 つ =   # 回復 緑・封印 紫・減速 水色・破甲 橙赤（docs/92 §2）
MATS.update({
    "HullFx": dict(code=HULLFX, inputs=["Wp", "N", "V", "Tm", "Op"], params=dict(P4), vparams=dict(COLP), wpo=HULLFX_WPO, wpo_inputs=["N"], team=False, usage="mesh", nf=(40.0, 90.0), onesided=True),
    "HullLine": dict(code=HULLLINE, inputs=["N", "V", "Tm", "Pd", "Sdp", "Sop"], params=dict(P4), vparams=dict(COLP), team=False, usage="mesh", nf=(40.0, 90.0), onesided=True, nodepth=True),   # 🔴 外しの回
    "Xray": dict(code=XRAY, inputs=["Wp", "N", "V", "Tm"], params=dict(P4), vparams=dict(COLP), team=False, usage="mesh", nf=(40.0, 90.0), onesided=True, nodepth=True),
    "Glyph": dict(code=GLYPH, inputs=["UV", "Tm"], params=dict(P4), vparams=dict(COLP), team=False, usage="mesh", nf=(60.0, 140.0)),
    "PlusH": dict(code=sub(PLUS, SATC=v3(*GAPC["H"]), GB=2.6, GC=5.5), inputs=["UV", "Rt", "Sd", "Lin", "Tm"], tex=["Plus"], team=False, seed="world", usage="particle", cap=1.6, nf=(200.0, 300.0)),
})
for _k, _c in GAPC.items():
    MATS["Spark" + _k] = dict(code=sub(_SPARK.replace("F.sat(Team)", v3(*_c)), GB=4.0, GC=12.0), inputs=["UV", "Rt", "Lin"], team=False, seed="none", usage="particle")
    MATS["Glint" + _k] = dict(code=sub(GLINT, SATC=v3(*_c), GB=2.6, GC=6.0), inputs=["UV", "Rt", "Sd", "Lin", "Tm"], tex=["Glint"], team=False, seed="world", usage="particle", cap=1.6, nf=(350.0, 450.0))
    MATS["Crystal" + _k] = dict(code=sub(CRYSTAL, SATC=v3(*_c), GB=2.2, GC=3.4), inputs=["UV", "UV1", "N", "V", "Rt", "Lin"], team=False, usage="particle", cap=2.0, nf=(200.0, 400.0))
# ════ 機体とスキルの調整・段 2（docs/78 §5z-15・§5z-17）════
# ---- 防弾ドーム（SM_X2_DomeS = なめらかな半球・UV = 周り, 高さ・UV1 = 立体射影）: 目は材が描く（細かい目 + 大きい骨・参照 vfx_ref_defender_e_dome.png）
#      P0 = 残りの HP 0〜1（減ると目が暗くなる）/ P1 = 展開 0〜1（地面の輪から上へ灯る）/ P2 = 濃さ / P3 = 中に居る（1 = 面と線を薄く）・Hit0〜3 = 被弾の輪
DOME = (
    "float h = saturate(UV.y); float2 sp = UV1;"
    # 🔴 tune3（docs/78 §5z-20）: 柄 3 種（向き 0°・60°・120° / 間隔 × 1.0・0.78・1.30 / 太さ = 指数 1.0・0.7・1.6）を、2.3 秒ごとに最後の 0.5 秒で溶かして替える。
    #    消える柄は少し滑って細くなり、現れる柄は細い所から太くなる（透明度だけにしない）。Q0 = 口（0 = 前の 1 種だけ）・Q1 = 区画の年齢 秒
    #    v50: Q3 = 稲妻の筋の太さ・Q4 = 稲妻の濃さ・Q5 = 切り替えで細くする量・Q6 = 稲妻の出る面のしきい（C++ が配る = 材を建て直さずに合わせられる）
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
    " float thA = Q5 * w; float thB = Q5 * (1.0 - w);"
    " float fineA = pow(saturate((c1.r - thA) / max(1.0 - thA, 0.05)), e0); float fineB = pow(saturate((c1b.r - thB) / max(1.0 - thB, 0.05)), e1);"
    " float ribA = saturate((c2.g - thA) / max(1.0 - thA, 0.05)); float ribB = saturate((c2b.g - thB) / max(1.0 - thB, 0.05));"
    " float fine = lerp(fineA, fineB, w); float rib = lerp(ribA, ribB, w); float id = lerp(c1.b, c1b.b, step(0.5, w)); float glow = lerp(c1.a, c1b.a, w);"
    # 稲妻（副の層）: 雑音の等高線 = 枝分かれする細い筋を、面の一部（周りの約 3 割）にだけ、1.9 秒に 1 回・0.3 秒だけ走らせる（ちらつく）。Q2 ≥ 0 = 稲妻の時刻を止める（確かめ用）
    " float bt = lerp(Q1, Q2, step(0.0, Q2)); float cyc = floor(bt / 1.9); float tl = bt - cyc * 1.9; float rnd = frac(sin(cyc * 12.9898 + 4.1) * 43758.5453);"
    " float gate = on3 * (1.0 - smoothstep(0.10, 0.32, tl)) * (0.55 + 0.45 * step(0.5, frac(tl * 11.0)));"
    " float2 lu = float2(UV.x * 8.0 + rnd * 3.7, h * 1.3 + rnd * 5.3);"   # v52: 周りは高さの約 6 倍 長い = 周りの回数を上げて、筋が横に伸びないように（v51 は横に裂けた白い斑に見えた）
    " float ln1 = Texture2DSample(Noise, NoiseSampler, lu).r; float ln2 = Texture2DSample(Noise, NoiseSampler, lu * 1.9 + float2(0.31, 0.17)).r;"
    " float lv = abs(ln1 - ln2);"   # v51: 2 つの雑音が等しくなる線（絵の値の分布に依らずに必ず線が出る。v50 の「値 0.62 の等高線」は出なかった）
    " float fil = saturate((1.0 - smoothstep(0.0, Q3, lv)) + 0.30 * (1.0 - smoothstep(0.0, Q3 * 4.0, lv)));"
    " float reg = 1.0 - smoothstep(Q6, Q6 + 0.06, abs(frac(UV.x - rnd + 0.5) - 0.5));"   # 周りのうち rnd を真ん中に ± Q6（0.14 = 約 3 割）
    " float bolt = fil * reg * gate * smoothstep(0.03, 0.10, h) * (1.0 - smoothstep(0.86, 0.97, h));"
    # 当たった所の白い光（右クリックのバリアと同じ要領・0.15 秒・半径 1.4 m）
    " float hfl = on3 * max(max(G.flash2(Wp, Hit0, Tm, 120.0, 0.13), G.flash2(Wp, Hit1, Tm, 120.0, 0.13)), max(G.flash2(Wp, Hit2, Tm, 120.0, 0.13), G.flash2(Wp, Hit3, Tm, 120.0, 0.13)));"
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
    " float lines = fine * (0.72 + 0.28 * flow) * alive * lerp(1.0, 0.55, ins) + rib * 1.0 * lerp(1.0, 0.60, ins);"
    " float face = (0.012 + 0.07 * pulse * alive + 0.07 * turb + 0.03 * glow * flow) * lerp(1.0, 0.35, ins);"
    " float al = (lines + face + fres * (0.16 + 0.30 * fine) * lerp(1.0, 0.30, ins) + rim0 + rim1 * (0.6 + 0.4 * nz.b) + rim2 + wave * 0.9 + hr * (0.5 + 0.5 * fine) + bolt * Q4 * lerp(1.0, 0.45, ins) + hfl * 0.9) * shown;"
    " al = saturate(al) * saturate(P2) * Col.a;"
    " float white = saturate(rib * 0.20 + rim0 * 0.55 + wave * 0.5 + hr * 0.6 + fine * fres * 0.25 + bolt * Q4 + hfl);"
    " float3 col = lerp(Col.rgb * (1.0 + 0.7 * fine * flow + 0.5 * turb + 0.6 * fres), " + WHITE + " * 3.0, white * 0.8);"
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
    " float ln = smoothstep(0.66, 0.86, frac(h * P0 - Tm * 1.2));"
    " float tick = step(0.94, frac(a * P1));"
    " float top = 1.0 - smoothstep(0.0, 0.05, 1.0 - h); float bot = 1.0 - smoothstep(0.0, 0.035, h);"
    " float fadeh = pow(1.0 - h, 1.3);"
    " float4 nz = Texture2DSample(Noise, NoiseSampler, float2(a * P1 * 0.25, h * 0.7 - Tm * 0.3));"
    " float touch = 1.0 - smoothstep(0.0, 55.0, abs(Sdp - Pd));"
    " float ndv = abs(dot(normalize(N), normalize(V)));"
    " float al = saturate(0.36 * (0.45 + 0.55 * fadeh) + ln * 0.70 * fadeh + tick * 0.30 * fadeh + nz.b * 0.18 * fadeh + bot * 0.95 + top * 0.75 + touch * 0.90) * saturate(P2) * Col.a * (0.55 + 0.45 * ndv);"
    " float3 col = lerp(Col.rgb * (0.85 + 0.5 * nz.b), " + WHITE + " * 2.8, saturate(ln * 0.70 + tick * 0.4 + top * 0.6 + bot * 0.45 + touch * 0.60));"
    " return float4(col, al);"
)
MATS.update({
    "Dome": dict(code=DOME, inputs=["UV", "UV1", "N", "V", "Wp", "Tm"], tex=["Cell", "Noise"], params=dict(P4, Q0=0.0, Q1=0.0, Q2=-1.0, Q3=0.03, Q4=2.2, Q5=0.35, Q6=0.14), vparams=dict(COLP, **HITS), team=False, usage="mesh", nf=(120.0, 420.0)),
    "Aura": dict(code=AURA, inputs=["UV", "N", "V", "Tm"], tex=["Noise"], params=dict(P4), vparams=dict(COLP), team=False, usage="mesh", nf=(50.0, 130.0)),
    "ScanWall": dict(code=SCANWALL, inputs=["UV", "N", "V", "Tm", "Pd", "Sdp"], tex=["Noise"], params=dict(P4), vparams=dict(COLP), team=False, usage="mesh", nf=(250.0, 700.0)),
})
# ════ RI1 段 1（X3 = docs/96 §6.5〜§6.7・設計 tools/look/beta/ri1/DESIGN_ri1.md §8.4・§8.5）════
#   数と時刻 = ディレクターの見本のスクリプト（defender_ult_mock_v1.py・support_q_heal_mock_v1.py）。参照画（ref_private）からは docs/96 §6.7 の「取る物」だけ = 形の柄と色の組は自前。
ICE_G = "(TT < 0.25 ? 0.0 : (TT < 0.55 ? 0.42 * F.eo((TT - 0.25) / 0.30, 0.0) : 0.42 + 0.58 * F.eo((TT - 0.55) / 0.75, 0.0)))"   # 凍結の広がり g(t): 溜め 0.25 秒 → 1 波 42% → 2 波 100%（1.30 秒）
ICE_LUMP = "(1.0 + 0.07 * sin(3.0 * TH + 1.0) + 0.05 * sin(5.0 * TH + 2.0) + 0.03 * sin(9.0 * TH + 0.4))"                            # 凸凹の縁（3・5・9 の波）= 網 ice_lump と同じ式
ICE_D = "float3(0.117, 0.392, 0.716)"   # 氷の暗い所 #60A8DC（線形の値）
ICE_L = "float3(0.939, 0.973, 1.0)"     # 氷の明るい所 #F8FCFF（線形の値）
ICE_GLOW = "float3(0.305, 0.807, 1.0)"  # 根元の光 #96E8FF（線形の値）
# ---- 氷の床の板（SM_X2_IceDisc・UV = 面の上の位置 半径 1 = 区画の半径）: 不揃いな多角形の板（升目 0.95 m のボロノイ）が中心から外へ現れる
#      P0 = 出してからの秒 / P1 = 終わり始めてからの秒（負 = まだ）/ P2 = 濃さ / P3 = 種（区画ごと）/ Rm = 区画の半径 m / Col = 色の掛け / Rim = 範囲の縁の線の色（自チームの色・A = 濃さ）
#      取る物（docs/96 §6.7 の 2 枚目）: 下の床が透ける・板ごとに明るさと深さを大きく変える・いちばん明るい継ぎ目・板の中に細く揺らぐ光の線・縁は凸凹で縁の近くは薄い
ICE_PLATE = (
    "float2 p = UV * Rm; float dd0 = length(p); float th0 = atan2(p.y, p.x);"
    " float rf = Rm * " + ICE_LUMP.replace("TH", "th0") + ";"
    " float g = " + ICE_G.replace("TT", "P0") + ";"
    " float2 q = p / 0.95 + P3 * 17.3; float2 iq = floor(q); float2 fq = frac(q);"
    " float d1 = 9.0; float d2 = 9.0; float2 r1 = float2(0.0, 0.0); float2 id1 = float2(0.0, 0.0);"
    " [loop] for (int yy = -1; yy <= 1; yy++) { for (int xx = -1; xx <= 1; xx++) {"
    "  float2 gg = float2(xx, yy); float2 o = float2(F.h2(iq + gg), F.h2(iq + gg + float2(37.2, 11.7)));"
    "  float2 rr = gg + 0.12 + 0.76 * o - fq; float dq = dot(rr, rr);"
    "  if (dq < d1) { d2 = d1; d1 = dq; r1 = rr; id1 = iq + gg; } else if (dq < d2) { d2 = dq; } } }"
    " float e = sqrt(d2) - sqrt(d1);"
    " float h = F.h2(id1 + 3.7); float hb = F.h2(id1 + 9.1);"
    " float2 cc = (q + r1 - P3 * 17.3) * 0.95; float cd = length(cc); float cth = atan2(cc.y, cc.x);"
    " float crf = Rm * " + ICE_LUMP.replace("TH", "cth") + ";"
    " float fr = cd / crf; float inside = step(fr, 1.0);"
    " float tb = P0 - 0.12 - 0.045 * h;"
    " float gb = " + ICE_G.replace("TT", "tb") + ";"
    " float k = F.eo(saturate((g - fr) / max(g - gb, 0.004)), 0.0) * step(fr, g);"
    " float ek = saturate((P1 - (0.42 * (1.0 - fr) + 0.05 * h)) / 0.32) * step(0.0, P1);"
    " float sc = (0.22 + 0.78 * k) * (1.0 - 0.32 * F.eo(ek, 0.0));"
    " float alm = k * (1.0 - ek) * (1.0 - ek) * inside;"
    " float inset = (1.0 - sc) * 0.42;"
    " float fwe = min(fwidth(e), 0.25);"                                                                # 画素 1 つぶんの幅（浅い角度で細い線が点線にならないように、縁と継ぎ目をこの幅だけ広げる）
    " float body = smoothstep(inset - fwe * 0.5, inset + 0.035 + fwe, e);"
    " float seam = body * (1.0 - smoothstep(0.02 + fwe * 0.5, 0.085 + fwe * 1.5, e - inset));"
    " float bevel = body * (1.0 - smoothstep(0.0, 0.025, abs(e - inset - 0.15)));"
    " float bright = exp(-max(g * crf - cd, 0.0) / 0.9) * saturate((1.60 - P0) / 0.25) * step(P1, 0.0);"
    " float shim = 0.07 * sin(2.2 * Tm + cc.x * 0.7 + cc.y * 0.4 + h * 6.28);"
    " float va = lerp(0.72, 0.95, h); float dk = lerp(0.52, 1.18, hb);"
    " float2 w = p * 1.15 + float2(sin(p.y * 0.9 + Tm * 0.55), cos(p.x * 0.8 - Tm * 0.45)) * 0.35;"
    " float ca = (1.0 - smoothstep(0.0, 0.075, abs(sin(w.x * 2.1 + sin(w.y * 1.7 + h * 6.28))))) * body;"
    " float thin = 1.0 - 0.55 * smoothstep(0.80, 1.0, dd0 / rf);"
    " float lv = floor(hb * 3.0) * 0.5;"                                                                  # 板ごとの明るさ 3 段（暗い水色・中・白）
    " float3 col = lerp(" + ICE_D + " * dk, " + ICE_L + ", saturate(0.10 + 0.55 * lv + 0.50 * bright)) * Col.rgb * CK;"
    " float al = saturate((va * (1.0 + 0.5 * bright) + shim) * thin + bright * 0.30) * body;"
    " float run = pow(saturate(sin(Tm * 1.8 - dd0 * 0.8 + h * 2.0)), 3.0);"                                # 継ぎ目を外へ走る光
    " col = lerp(col, " + WHITE + " * WK, saturate(seam * (0.55 + 0.40 * run) + bevel * 0.18 + ca * 0.22));"
    " al = saturate(al + seam * 0.72 * thin + bevel * 0.10 + ca * 0.10) * alm;"
    " col = col + " + WHITE + " * (bright * 0.8 * body);"
    " float rk = Rim.a * F.eo((P0 - 1.15) / 0.25, 0.0) * (1.0 - saturate(P1 / 0.15) * step(0.0, P1));"
    " float rl = (1.0 - smoothstep(0.16, 0.30, abs(dd0 - rf))) * rk;"                                  # 硬い線（幅 約 0.3 m）
    " float rg = (1.0 - smoothstep(0.0, 0.85, abs(dd0 - rf))) * rk * 0.55 * step(dd0, rf + 0.85);"     # 線のまわりの薄い光
    " float rc = (1.0 - smoothstep(0.02, 0.07, abs(dd0 - rf))) * rk;"                                   # 線の芯（幅 約 0.1 m）= 白を混ぜる（床が自チームの色でも線が読める）
    " col = lerp(col, lerp(Rim.rgb * RK, " + WHITE + " * WK, rc * 0.65), saturate(rl + rg)); al = max(al, max(rl * 0.96, rg));"
    " float fw0 = min(fwidth(dd0), 0.5); float live = step(P1, 0.0);"
    " float fl = (1.0 - smoothstep(0.03 + fw0 * 0.5, 0.12 + fw0 * 1.5, abs(dd0 - g * rf))) * step(0.25, P0) * saturate((1.55 - P0) / 0.25) * live;"   # 広がる先に走る白い線
    " float xc = saturate(P0 / 0.25); float rcg = 0.4 + 6.0 * (1.0 - xc * xc * xc);"
    " float cl = (1.0 - smoothstep(0.03 + fw0 * 0.5, 0.10 + fw0 * 1.5, abs(dd0 - rcg))) * step(P0, 0.25) * (0.75 + 0.25 * xc) * live * step(0.0, Rim.a - 0.5);"   # 溜めの輪（6 m → 0.4 m・加速）
    " col = lerp(col, " + ICE_L + " * 1.7, fl * step(0.0, Rim.a - 0.5)); col = lerp(col, " + ICE_GLOW + " * 2.2, cl);"
    " al = max(al, max(fl * 0.95 * step(0.0, Rim.a - 0.5), cl * 0.9));"
    " float2 sq = p / 0.60 + P3 * 5.1; float2 si = floor(sq); float sh = F.h2(si + 1.3);"
    " float2 sd = frac(sq) - 0.5 - (float2(F.h2(si + 7.7), F.h2(si + 2.9)) - 0.5) * 0.55;"
    " float tw = pow(saturate(sin(Tm * (1.4 + 2.2 * sh) + sh * 40.0)), 14.0);"
    " float star = max((1.0 - smoothstep(0.0, 0.045, min(abs(sd.x), abs(sd.y)))) * (1.0 - smoothstep(0.06, 0.36, length(sd))), 1.0 - smoothstep(0.03, 0.10, length(sd)));"
    " float spk = star * tw * step(0.55, sh) * step(dd0, g * rf * 0.97) * saturate((P0 - 0.9) / 0.4) * live * step(0.0, Rim.a - 0.5);"   # 板の上で瞬く光（地の層）
    " col = lerp(col, " + WHITE + " * WK, spk); al = max(al, spk * 0.95);"
    " return float4(col, al * Col.a * P2);"
)
# ---- 氷の杭（SM_X2_IceSpikes・1 つの網に 58 本）: UV = (高さの割合, 杭ごとの乱数)・UV1 = 矢 xy cm・UV2 = (矢 z cm, 突き出す時刻 秒)・UV3 = (中心からの割合, 面ごとの乱数)
#      P0 = 出してからの秒 / P1 = 終わり始めてからの秒（負 = まだ）/ P2 = 濃さ / P3 = 未使用。当たりは無い（見えだけ）
ICE_SPIKE = (
    "float hf = UV.x; float rs = UV.y; float te = 0.34 + (UV2.y - 0.42) * 0.85; float fr = UV3.x; float fnd = UV3.y;"
    " float3 n = normalize(N); float ndv = abs(dot(n, normalize(V)));"
    " float fres = pow(1.0 - ndv, 2.2);"
    " float eb = min(Vc.r, min(Vc.g, Vc.b)); float edge = 1.0 - smoothstep(0.0, fwidth(eb) * 1.5 + 0.010, eb);"
    " float lb = saturate(dot(n, normalize(float3(-0.55, -0.37, 0.75))));"
    " float3 shd = lerp(" + ICE_D + " * 0.85, " + ICE_L + ", pow(lb, 1.6));"
    " float3 col = lerp(" + ICE_GLOW + " * 1.35, shd, smoothstep(0.0, 0.34, hf));"
    " col = lerp(" + WHITE + " * 1.25, col, smoothstep(0.0, 0.10, hf));"
    " col = lerp(col, " + WHITE + ", smoothstep(0.52, 1.0, hf) * 0.80);"
    " col = col * (0.62 + 0.55 * fnd) + " + WHITE + " * (fres * 0.75);"
    " float age = P0 - te;"
    " float tip = sin(saturate((age - 0.12) / 0.10) * 3.14159265) * smoothstep(0.55, 1.0, hf) * step(P1, 0.0);"
    " col = col + " + WHITE + " * (tip * 2.2);"
    " float ek = saturate((P1 - (0.05 + 0.35 * (1.0 - fr) + 0.04 * rs)) / 0.30) * step(0.0, P1);"
    " col = lerp(col, " + WHITE + " * 1.25, edge * 0.85);"
    " float al = max(0.76 + 0.18 * fres, edge * 0.96) * (1.0 - ek * ek * ek) * step(0.0, age);"
    " return float4(col * Col.rgb * SK, saturate(al) * Col.a * P2);"
)
ICE_SPIKE_WPO = (
    "float3 w = float3(UV1.x, UV1.y, UV2.x); float te = 0.34 + (UV2.y - 0.42) * 0.85; float fr = UV3.x; float rs = UV.y;"
    " float k = F.eo((P0 - te) / 0.14, 0.0);"
    " float ek = saturate((P1 - (0.05 + 0.35 * (1.0 - fr) + 0.04 * rs)) / 0.30) * step(0.0, P1);"
    " k = k * (1.0 - 0.7 * ek * ek * ek);"
    " return -w * (1.0 - k);"
)
# ---- クラゲの傘（SM_X2_JellyCap・三角の面で割った半球・頂 = +Z）: UV・UV1.x = 3 辺までの距離 cm / UV1.y = 面ごとの乱数 / UV2 = 開いた形への差 xy cm / UV3 = (差 z cm, 高さの割合)
#      P0 = 開き（0 縮む〜1 開く）/ P1 = 層（0 外の殻 = 縁が暗く面は薄い 〜 1 芯 = 明るく太い）/ P2 = 濃さ / P3 = ほどけ（0〜1 = 薄れる）/ Col = 色（黄緑）
#      取る物（docs/96 §6.7 の 1 枚目）: 暗い殻と明るい中身・入れ子の光る輪郭（中心ほど明るく太い）・主の色と違う細い差し色の線（白に近い淡い色）。段々の花形の紋・中心の点の輪は使わない
JELLY = (
    "float de = min(UV.x, min(UV.y, UV1.x)); float rnd = UV1.y; float hv = UV3.y;"
    " float3 n = normalize(N); float ndv = abs(dot(n, normalize(V)));"
    " float ew = lerp(1.6, 3.4, P1);"
    " float edge = 1.0 - smoothstep(ew * 0.35, ew, de);"
    " float fl = 0.5 + 0.5 * sin(Tm * 9.0 + rnd * 40.0);"
    " float face = 0.16 + 0.14 * rnd + 0.06 * fl;"
    " float scan = smoothstep(0.84, 1.0, frac(hv * 5.0 - Tm * 0.7)) * 0.22 * (1.0 - P1);"
    " float accent = step(0.86, rnd) * (1.0 - smoothstep(0.0, 1.1, abs(de - 5.0))) * (1.0 - P1);"
    " float3 lime = Col.rgb; float3 dk = lime * 0.55;"
    " float3 cEdge = lerp(dk, lime * 2.3 + " + WHITE + " * 0.6, P1);"
    " float3 cFace = lerp(lime * 1.25, lime * 2.9 + " + WHITE + " * 1.3, P1);"
    " float sil = pow(1.0 - ndv, 2.2) * (1.0 - P1);"                                                       # 輪郭（視線に沿う面）= 外の殻だけ暗い黄緑で縁取る
    " float3 col = lerp(cFace, cEdge, edge) + float3(0.96, 1.0, 0.86) * (scan * 1.2 + accent * 1.6);"
    " col = lerp(col, lime * 0.30, sil * 0.70);"
    " float al = lerp(face + 0.14 + scan, lerp(0.84, 0.96, P1), edge);"
    " al = saturate(al + accent * 0.6 + sil * 0.62) * (1.0 - saturate(P3));"
    " return float4(col * JK, al * Col.a * P2);"
)
JELLY_WPO = (
    "float3 dl = float3(UV2.x, UV2.y, UV3.x);"
    " return dl * saturate(P0);"
)
# ---- リボンが組めるかの試し（Niagara のリボンの描き手・UV = 帯の長さ 0〜1, 幅 0〜1）: 幅の真ん中が明るい黄緑の帯。材にリボンの使い道の旗が要る（usage = "ribbon"）
RIBBON3 = (
    "float w = 1.0 - abs(UV.y * 2.0 - 1.0);"
    " float tail = smoothstep(0.0, 0.25, UV.x) * (1.0 - smoothstep(0.75, 1.0, UV.x));"
    " return float4(float3(0.445, 1.0, 0.065) * (1.2 + 1.6 * w), saturate(w * 1.4) * (0.35 + 0.65 * tail));"
)
# ---- 塗りの帯（SM_X2_Ribbon・カメラへ向く）: 暗い縁つきの色の帯 = 明るい背景でも赤い床でも同じ色に読める（光の重ねの帯 Beam は沈んだ = 批評 r1）
#      P0 = 長さ cm（未使用）/ P1 = 1 で両端を細く薄く / P2 = 芯の明るさ / P3 = 0（押し出しの弧 cm）
THREAD = (
    "float v = abs((UV.y - 0.5) * 2.0);"
    " float core = 1.0 - smoothstep(0.30, 0.62, v);"
    " float body = 1.0 - smoothstep(0.80, 1.0, v);"
    " float ends = lerp(1.0, saturate(UV.x / 0.08) * saturate((1.0 - UV.x) / 0.30), saturate(P1));"
    " float3 col = lerp(Col.rgb * 0.22, Col.rgb * max(P2, 0.1), core);"
    " return float4(col, body * ends * Col.a);"
)
MATS.update({
    "ThreadFlat": dict(code=THREAD, inputs=["UV"], params=dict(P4), vparams=dict(COLP), team=False, usage="mesh", nf=(60.0, 140.0)),   # 押し出し無し = 輪の網（UV.y = 内 0 → 外 1）に塗る
    "Thread": dict(code=THREAD, inputs=["UV"], params=dict(P4), vparams=dict(COLP), wpo=BEAM_WPO, wpo_inputs=["Lp", "Ox", "Oy", "Cp", "Wp"], team=False, usage="mesh", nf=(60.0, 140.0)),
    "Ribbon3": dict(code=RIBBON3, inputs=["UV"], team=False, usage="ribbon"),
    "IcePlate": dict(code=sub(ICE_PLATE, CK=1.25, WK=2.1, RK=2.6), inputs=["UV", "Tm"], params=dict(P4, Rm=14.0), vparams=dict(COLP, Rim=(1.0, 0.29, 0.42, 1.0)), team=False, usage="mesh", nf=(60.0, 140.0)),
    "IceSpike": dict(code=sub(ICE_SPIKE, SK=1.30), inputs=["UV", "UV2", "UV3", "N", "V", "Vc"], params=dict(P4), vparams=dict(COLP), wpo=ICE_SPIKE_WPO, wpo_inputs=["UV", "UV1", "UV2", "UV3"], wpo_local=True,
                     team=False, usage="mesh", onesided=True, nf=(250.0, 450.0)),
    "Jelly": dict(code=sub(JELLY, JK=1.0), inputs=["UV", "UV1", "UV3", "N", "V", "Tm"], params=dict(P4), vparams=dict(COLP), wpo=JELLY_WPO, wpo_inputs=["UV2", "UV3"], wpo_local=True, team=False, usage="mesh", nf=(40.0, 90.0)),
})
# ════ RI1 段 1b（docs/96 §6.10 = Ric の確認部屋の判定）════
# ---- 氷の杭 v2（SM_X2_IceSpikes2・コアの結晶の作りを半透明の式へ移した物 = tools/look/beta/ri1/RESEARCH_core_crystal.md）
#      UV = 根元の中心からの矢 x・y cm / UV1 = (矢 z cm, 突き出す時刻 秒) / UV2 = 軸の向き x・y / UV3 = (高さの段 0 根元〜1 肩〜2 先, 片の中心の高さ cm)
#      頂点の色 = (杭ごとの乱数, 根元の半径 cm ÷ 64〔取り込みでガンマが掛かる = 2.2 乗で戻す〕, 片ごとの乱数, 面の幅の座標)
#      P0 = 出してからの秒 / P1 = 終わり始めてからの秒（負 = まだ）/ P2 = 濃さ / P3 = 網の向き rad（屈折した向きを網の中の向きへ戻す）/ Col = 自チームの色（内の光と面の色味）
_SPK2_HEAD = (
    "float3 w = float3(UV.x, UV.y, UV1.x); float te = UV1.y; float3 a = float3(UV2.x, UV2.y, sqrt(max(1.0 - dot(UV2, UV2), 0.01)));"
    " float he = UV3.x; float hs = UV3.y; float rs = Vc.r; float sr = Vc.b;"
    " float fr = saturate((te - 0.34) / 0.70);"
    " float tb = 0.30 * (1.0 - fr) + 0.10 * sr; float x = saturate((P1 - tb) / 0.50) * step(0.0, P1);"   # 砕ける進み 0〜1（外の杭から・片ごとにずらす）
)
ICE_SPIKE2 = (
    _SPK2_HEAD +
    " float tw = saturate(he - 1.0); float hn = saturate(he * 0.5);"
    " float r0 = pow(saturate(Vc.g), 2.2) * 64.0; float u = Vc.a;"
    " float3 n = normalize(N); float3 v = normalize(V); float ndv = abs(dot(n, v)); float fres = pow(1.0 - ndv, 2.5);"
    " float du = min(u, 1.0 - u); float de = lerp(du, (du - 0.5 * tw) / max(1.0 - tw, 0.08), step(1.0, he));"
    " float edge = 1.0 - smoothstep(0.0, fwidth(de) * 2.0 + 0.055, de);"                                # 稜線（面取りの照り・第 2 ラウンド = 太く）
    " float shl = 1.0 - smoothstep(0.0, fwidth(he) * 1.5 + 0.03, abs(he - 1.0));"                        # 肩の線
    " float3 sun = normalize(float3(-0.55, -0.37, 0.50));"
    " float3 rl = reflect(-v, n); float3 rr = refract(-v, n, 0.66); rr = lerp(-v, rr, step(0.001, dot(rr, rr)));"
    # 結晶に映る環境（コアの結晶と同じ考え = 暗い天頂・明るい地平・暗い下・光の窓）を、表の反射と 1 回屈折した向きで拾う = 面ごとの明暗
    " float er = lerp(0.30, 1.0, smoothstep(-0.25, 0.20, rl.z)) * lerp(1.0, 0.32, smoothstep(0.30, 0.95, rl.z)) + pow(saturate(dot(rl, sun)), 6.0) * 1.1;"
    " float ei = lerp(0.30, 1.0, smoothstep(-0.25, 0.20, rr.z)) * lerp(1.0, 0.32, smoothstep(0.30, 0.95, rr.z)) + pow(saturate(dot(rr, normalize(float3(0.6, 0.5, 0.25)))), 8.0) * 0.8;"
    " float fh = F.h2(floor(n.xy * 23.0 + 0.5) + rs * 91.0);"
    # 芯の光 = 屈折した道と杭の軸の距離（見る向きで動く = 中に芯が在る見え）
    " float cy = cos(P3); float sy = sin(P3); float3 rloc = float3(rr.x * cy + rr.y * sy, rr.y * cy - rr.x * sy, rr.z);"
    " float3 cn = cross(rloc, a); float cd = abs(dot(w, cn)) / max(length(cn), 0.05);"
    " float core = exp(-pow(cd / max(r0 * 0.24, 1.6), 2.0)) * (0.30 + 0.70 * smoothstep(0.0, 0.22, hn)) * (1.0 - 0.55 * smoothstep(0.72, 1.0, hn));"
    " float3 team = Col.rgb; float3 ice = " + ICE_L + ";"
    " float3 body = team * lerp(0.14, 0.90, smoothstep(0.30, 1.05, ei)) * (0.45 + 0.95 * fh);"
    " body = lerp(body, ice * 1.6, saturate(pow(saturate(er - 0.55), 1.5) * 0.9 * (0.20 + 0.80 * fres)));"
    " float3 col = body + team * (2.6 * core) + " + WHITE + " * (core * core * 0.45);"
    " float root = 1.0 - smoothstep(0.0, 0.085, hn); col = lerp(col, " + WHITE + " * 1.8, root * 0.72);"      # 根元の乳白
    " float stri = smoothstep(0.90, 1.0, sin(he * (r0 * 0.5 + 16.0) + rs * 30.0)) * step(he, 1.0) * 0.16; col = col + " + WHITE + " * stri;"   # 柱の面の横筋
    " float spk = pow(saturate(dot(rl, sun)), 40.0) * (0.5 + 0.5 * sin(Tm * 5.0 + fh * 40.0)); col = col + " + WHITE + " * (spk * 2.4);"       # きらめき
    " float age = P0 - te;"
    " float tipf = sin(saturate((age - 0.12) / 0.10) * 3.14159265) * smoothstep(1.2, 2.0, he) * step(P1, 0.0); col = col + " + WHITE + " * (tipf * 2.0);"
    " col = lerp(col, " + WHITE + " * 2.0, saturate(edge * 0.9 + shl * 0.45));"
    " float nearb = saturate((Sdp - Pd - 40.0) / 500.0);"                                              # すぐ後ろに物が在る = 0 / 5 m より奥 = 1
    " float al = max(lerp(0.80, 0.96, saturate(fres + core * 0.6 + root * 0.6)) * lerp(0.36, 1.0, nearb), edge * 0.92) * (1.0 - smoothstep(0.55, 1.0, x)) * step(0.0, age);"
    " return float4(col * SK, saturate(al) * Col.a * P2);"
)
ICE_SPIKE2_WPO = (
    _SPK2_HEAD +
    " float k = F.eo((P0 - te) / 0.14, 0.0);"
    " float3 off = -a * (dot(w, a) * (1.0 - k));"                                                       # 突き出し = 軸に沿って伸びる（根元の六角は床に残る）
    " float3 B = Lp - w; float2 o2 = B.xy / max(length(B.xy), 1.0); float3 outd = float3(o2.x, o2.y, 0.0);"
    " float3 prel = w - a * hs;"
    " float3 axr = normalize(float3(sin(sr * 37.0), cos(sr * 53.0), 0.35 * sin(sr * 91.0)));"
    " float th = x * (2.5 + 4.0 * rs);"
    " float3 rot = prel * cos(th) + cross(axr, prel) * sin(th) + axr * (dot(axr, prel) * (1.0 - cos(th)));"
    " float3 T = outd * (x * (60.0 + 130.0 * sr)) + float3(0.0, 0.0, 1.0) * (x * (120.0 + 0.5 * hs) - x * x * (230.0 + 0.5 * hs + 80.0 * sr));"   # 片が外へ飛んで落ちる
    " off = off + ((rot * (1.0 - 0.40 * x) - prel) + T) * step(0.0001, x);"
    " return off;"
)
# ---- クラゲの傘 v2（ホロの馴染み・SM_X2_JellyCap）: P0 = 開き（押し出し）/ P1 = 層（0 外の殻・0.5・1 芯）・2 = にじみ（柔らかい光の塊）・3 = 床の光（円盤）/ P2 = 濃さ / P3 = ほどけ
JELLY2 = (
    "float de = min(UV.x, min(UV.y, UV1.x)); float hv = UV3.y;"
    " float3 n = normalize(N); float ndv = abs(dot(n, normalize(V)));"
    " float fr = pow(1.0 - ndv, 1.6);"                                                                  # 縁ほど明るい
    " float inner = saturate(P1);"
    " float ew = lerp(1.2, 2.6, inner); float edge = 1.0 - smoothstep(ew * 0.3, ew, de);"               # 面の線（薄く）
    " float scan = smoothstep(0.90, 1.0, frac(hv * 6.0 - Tm * 0.6)) * 0.10;"                           # 走査線（薄く）
    " float3 lime = Col.rgb;"
    " float3 col = lime * lerp(1.05, 1.5, inner) + " + WHITE + " * (0.30 * fr * fr + 0.25 * inner * inner);"
    " float al = lerp(0.10, 0.22, inner) + fr * lerp(0.95, 0.60, inner) + edge * lerp(0.26, 0.26, inner) + scan;"
    " float df = saturate((Sdp - Pd) / 45.0);"                                                          # 物（機体・床）との交わりを柔らかく
    " float halo = step(1.5, P1) * step(P1, 2.5); float flo = step(2.5, P1);"
    " al = lerp(al * df, pow(ndv, 2.2) * 0.13 * df, halo); col = lerp(col, lime * 1.5, halo);"          # にじみ = 輪郭へ向けて消える光の塊
    " al = lerp(al, pow(saturate(hv), 1.5) * 0.85, flo); col = lerp(col, lime * 0.95, flo);"            # 床の光 = 中心が濃い円盤
    " return float4(col, saturate(al) * (1.0 - saturate(P3)) * Col.a * P2);"
)
# ---- 柔らかい光の帯（暗い縁なし）: クラゲの糸（網 Ribbon・カメラへ向く）と当たりの輪（網 RingMid）。P1 = 1 で両端を細く薄く / P2 = 芯の明るさ
HOLO_THREAD = (
    "float v = abs((UV.y - 0.5) * 2.0);"
    " float core = 1.0 - smoothstep(0.0, 0.55, v); float glow = 1.0 - smoothstep(0.15, 1.0, v);"
    " float ends = lerp(1.0, saturate(UV.x / 0.06) * saturate((1.0 - UV.x) / 0.45), saturate(P1));"
    " float3 col = Col.rgb * (0.85 + 0.45 * core * max(P2, 0.1)) + " + WHITE + " * (core * core * 0.10);"
    " return float4(col, saturate(core * 0.98 + glow * 0.22) * ends * Col.a);"
)
MATS.update({
    "IceSpike2": dict(code=sub(ICE_SPIKE2, SK=0.85), inputs=["UV", "UV1", "UV2", "UV3", "N", "V", "Vc", "Tm", "Pd", "Sdp"], params=dict(P4), vparams=dict(COLP), wpo=ICE_SPIKE2_WPO,
                      wpo_inputs=["UV", "UV1", "UV2", "UV3", "Vc", "Lp"], wpo_local=True, team=False, usage="mesh", onesided=True, nf=(250.0, 450.0)),
    "Jelly2": dict(code=JELLY2, inputs=["UV", "UV1", "UV3", "N", "V", "Tm", "Pd", "Sdp"], params=dict(P4), vparams=dict(COLP), wpo=JELLY_WPO, wpo_inputs=["UV2", "UV3"], wpo_local=True,
                   team=False, usage="mesh", nf=(40.0, 90.0)),
    "HoloThread": dict(code=HOLO_THREAD, inputs=["UV"], params=dict(P4), vparams=dict(COLP), wpo=BEAM_WPO, wpo_inputs=["Lp", "Ox", "Oy", "Cp", "Wp"], team=False, usage="mesh", nf=(60.0, 140.0)),
    "HoloFlat": dict(code=HOLO_THREAD, inputs=["UV"], params=dict(P4), vparams=dict(COLP), team=False, usage="mesh", nf=(60.0, 140.0)),
    "MistI": dict(code=sub(FB_DUST, DCOL=v3(0.86, 0.97, 1.0), DOP=0.26), inputs=["UV", "Rt", "Sd", "Lin"], tex=["Dust"], team=False, seed="world", usage="particle"),   # 氷の色のもや（光を受けない = 夜も沈まない）
})
# ════ RI1 段 1c（docs/96 §6.11 = Ric の実走の判定）════
def _rep(code, pairs):
    """前の式の字を置き換えた写しを作る（置き換える字は式の中に 1 回だけ在ること）"""
    for a, b in pairs:
        assert code.count(a) == 1, (a[:50], code.count(a))
        code = code.replace(a, b)
    return code


# ---- 杭 v3（網 SM_X2_IceSpikes3）: UV1.y = 飛び出す時刻 te（1.15 秒から）。予告 tp = 0.30 + 0.62 × 縁までの割合（凍る輪が通った直後）
KSPIKE_BURST = 1.15   # 🔴 飛び出しの始まりの秒（C++ の KSpikeBurst と同じ数。段 2 の「突き出しの瞬間の 150」はこの時刻に掛ける）
_SPK3_HEAD = _rep(_SPK2_HEAD, [
    ("float fr = saturate((te - 0.34) / 0.70);", "float fr = saturate((te - %.2f) / 0.30); float tp = 0.30 + 0.62 * fr;" % KSPIKE_BURST),
])
ICE_SPIKE3 = _SPK3_HEAD + _rep(ICE_SPIKE2[len(_SPK2_HEAD):], [
    ("fwidth(de) * 2.0 + 0.055", "fwidth(de) * 1.1 + 0.012"),                                           # 白い稜線を細く（Ric「白い筋が大きすぎます」）
    ("fwidth(he) * 1.5 + 0.03", "fwidth(he) * 1.0 + 0.010"),                                            # 肩の線も細く
    ("float root = 1.0 - smoothstep(0.0, 0.085, hn); col = lerp(col, " + WHITE + " * 1.8, root * 0.72);",
     "float root = 1.0 - smoothstep(0.0, 0.045, hn); col = lerp(col, " + WHITE + " * 1.5, root * 0.50);"),  # 根元の白い帯を小さく
    (" float age = P0 - te;", " float age = P0 - tp; float bage = P0 - te;"),
    ("sin(saturate((age - 0.12) / 0.10) * 3.14159265)", "sin(saturate((bage - 0.18) / 0.14) * 3.14159265)"),   # 伸び切った瞬間の先の光
    (" col = lerp(col, " + WHITE + " * 2.0, saturate(edge * 0.9 + shl * 0.45));",
     " float ant = step(0.0, age) * step(bage, 0.0); col = col + (team * 0.9 + " + WHITE + " * (0.5 * smoothstep(1.3, 2.0, he))) * (ant * (0.7 + 0.3 * sin(Tm * 24.0 + rs * 9.0)));"   # 予告の間 = 出た先が自チームの色 + 白で脈打つ
     " col = lerp(col, " + WHITE + " * 1.5, saturate(edge * 0.55 + shl * 0.22));"),
    ("edge * 0.92)", "max(edge * 0.75, ant * 0.95))"),
    ("step(he, 1.0) * 0.16;", "step(he, 1.0) * 0.05;"),                                                 # 胴の横筋を弱める（批評 r1 = 成形品に見えた）
    ("pow(saturate(er - 0.55), 1.5) * 0.9", "pow(saturate(er - 0.55), 1.5) * 0.5"),                     # 白い照りを弱める（青の杭が白っぽい水色に見えた）
    (" * (core * core * 0.45);", " * (core * core * 0.25);"),
    ("(tipf * 2.0)", "(tipf * 3.2)"),
])
ICE_SPIKE3_WPO = _SPK3_HEAD + _rep(ICE_SPIKE2_WPO[len(_SPK2_HEAD):], [
    (" float k = F.eo((P0 - te) / 0.14, 0.0);",
     " float pk = 0.28 * F.eo((P0 - tp) / 0.10, 0.0);"                                                  # 予告 = 背の 28 % まで出て止まる
     " float bk = F.eo((P0 - te) / 0.26, 0.0);"                                                         # 飛び出し = 0.26 秒（速く出て減速・行き過ぎ無し）
     " float hold = step(tp, P0) * (1.0 - step(te, P0));"
     " float k = lerp(pk * (1.0 + 0.10 * sin(P0 * 41.0 + rs * 20.0) * hold), 1.0, bk);"                  # 止まっている間は細かく震える
     " float kr = lerp(0.55, 1.0, F.eo((P0 - te) / 0.34, 0.0));"),                                       # 太さは遅れて追う（細い槍が突き出てから太る）
    (" float3 off = -a * (dot(w, a) * (1.0 - k));",
     " float ya = dot(w, a); float3 wpp = w - a * ya; float3 off = -a * (ya * (1.0 - k)) - wpp * (1.0 - kr);"),
])
# ---- 回復の弾 v3（多面の殻の入れ子・網 JellyCap / JellyCapB / PolyCore）: P0 = 開き（1 開 … 0.1 縮）/ P1 = 層（0 外の殻・1 内の殻・3 床の光・4 芯・5 カメラを向く光の円 = 床との境をぼかす〔段 1d〕）/ P2 = 濃さ / P3 = ほどけ
JELLY3 = (
    "float de = min(UV.x, min(UV.y, UV1.x)); float hv = UV3.y; float rnd = UV1.y;"
    " float dl = min(min(lerp(9999.0, UV.x, step(0.5, Vc.r)), lerp(9999.0, UV.y, step(0.5, Vc.g))), lerp(9999.0, UV1.x, step(0.5, Vc.b)));"   # 緯線（入れ子の多角形の輪郭）までの距離
    " float3 n = normalize(N); float ndv = abs(dot(n, normalize(V)));"
    " float fr = pow(1.0 - ndv, 2.0);"                                                                   # 縁ほど明るい
    " float inner = step(0.5, P1) * step(P1, 1.5); float halo = step(1.5, P1) * step(P1, 2.5); float flo = step(2.5, P1) * step(P1, 3.5); float corek = step(3.5, P1) * step(P1, 4.5); float bil = step(4.5, P1);"
    " float fl = saturate(1.0 - P0);"                                                                    # 縮み
    " float w = max(fwidth(de), 0.02);"
    " float ring = 1.0 - smoothstep(w * 0.5 + 0.3, w * 1.5 + 1.0, dl);"                                  # 緯線 = 細く強い線
    " float ringg = 1.0 - smoothstep(0.0, w * 7.0 + 6.0, dl);"                                           # 線のにじみ
    " float mer = (1.0 - smoothstep(w * 0.4, w * 1.4, de)) * 0.30;"                                      # 経線と斜めの辺 = 薄く
    " float rim = (1.0 - smoothstep(0.0, 0.07, hv)) * (1.0 - corek);"                                    # 口の縁の帯
    " float shim = 0.5 + 0.5 * sin(rnd * 40.0 + Tm * 2.6);"                                              # 面ごとの明滅
    " float scan = smoothstep(0.92, 1.0, frac(hv * 7.0 - Tm * 0.7)) * 0.06;"                            # 走査線（薄く）
    " float3 lime = Col.rgb;"
    " float hot = 0.35 + 0.65 * fl;"                                                                     # 縮む時に輪郭と縁が強く光る
    " float3 col = lime * (0.32 + 0.55 * rnd + 0.18 * shim + 0.30 * inner)"
    " + lime * ((1.5 * ring + 0.55 * ringg + 1.4 * rim) * (0.55 + 0.95 * hot))"
    " + " + WHITE + " * ((0.60 * ring + 0.70 * rim) * hot * hot + 0.18 * fr * fr);"
    " float face = (lerp(0.16, 0.22, inner) + 0.24 * rnd) * (0.75 + 0.25 * shim);"                 # 面は薄い・面ごとに濃さが違う（多面）= 後ろの層が透ける
    " float al = face + fr * lerp(0.50, 0.40, inner) + ring * (0.70 + 0.25 * hot) + ringg * 0.14 + mer + rim * (0.55 + 0.40 * hot) + scan;"
    " col = lerp(col, lime * 0.9 + " + WHITE + " * (1.5 + 0.9 * fl), corek);"                         # 芯 = 強い光
    " al = lerp(al, 0.85 + 0.15 * fl, corek);"
    " float df = saturate((Sdp - Pd) / 45.0);"
    " al = lerp(al, pow(ndv, 2.0) * 0.22, halo); col = lerp(col, lime * 2.0, halo);"                     # にじみ = 輪郭へ向けて消える光の塊（明るく）
    " al = lerp(al * df, pow(saturate(hv), 1.5) * 0.46 * lerp(1.0, saturate((Sdp - Pd) / 130.0), bil), flo + bil); col = lerp(col, lime * 2.4, flo + bil);"         # 床の光 = 中心が濃い円盤（明るく薄く = 赤い床の上でも黄緑に寄る）
    " return float4(col, saturate(al) * (1.0 - saturate(P3)) * Col.a * P2);"
)
# ---- ディフェンダーの壁（Q）の白い筋を細く小さく: 継ぎ目の線 = 約 1.5 画素・にじみと頂点の星を小さく薄く。面の描き方は変えない
CRYSTAL_WALL2 = _rep(CRYSTAL_WALL, [
    ("smoothstep(px * 1.4, px * 3.4, d)", "smoothstep(px * 0.6, px * 1.6, d)"),
    ("smoothstep(px * 3.0, px * 8.5 + 6.0, d)", "smoothstep(px * 1.2, px * 3.2 + 1.5, d)"),
    ("smoothstep(px * 2.5, px * 8.0 + 6.0, vd)", "smoothstep(px * 1.0, px * 3.0 + 1.5, vd)"),
    ("max(seam, halo * 0.70));", "max(seam, halo * 0.40));"),
    ("star * 0.9);", "star * 0.45);"),
    ("max(max(seam * 0.97, halo * 0.62), star) * lineK", "max(max(seam * 0.95, halo * 0.34), star * 0.60) * lineK"),
])
MATS.update({
    "IceSpike3": dict(MATS["IceSpike2"], code=sub(ICE_SPIKE3, SK=0.85), wpo=ICE_SPIKE3_WPO),
    "Jelly3": dict(MATS["Jelly2"], code=JELLY3, inputs=["UV", "UV1", "UV3", "N", "V", "Vc", "Tm", "Pd", "Sdp"]),
    "CrystalWall2": dict(MATS["CrystalWall"], code=sub(CRYSTAL_WALL2, GB=2.4, GC=3.6)),
})
# ════ RI1 段 1d（docs/96 §6.13 = Ric の 2026-12-21 02:17 の判定）════
# ---- 氷の床 v2 = シャーベット（網 SM_X2_IceDisc・絵 IceCell〔小さな割れ目の透けた面〕・IceGrit〔砕けた粒の山〕・IceNet〔下の層のひび・霜〕）。大きな板（0.95 m の目）はやめる
#      下から上へ: ① 下の層（22 cm 下に見えるひびの網目 = 見る向きでずれる・自チームの色の深い膜）② 小さな割れ目の透けた面（8〜55 cm・面ごとに傾き = 片側が明るい・境目が細く光る）③ 砕けた粒の白い寄り（杭のまわりと所々 = 頂点の色 R の地図）④ 濡れた照り・霜・きらめき
#      面は 1 枚ごとに現れ・縁は面の形でぎざぎざ・終わりは 1 枚ごとに消える。色 = 自チームの色（Rim の rgb）と氷の白だけ
#      P0 = 出してからの秒 / P1 = 終わり始めてからの秒（負 = まだ）/ P2 = 濃さ / P3 = 種 / Rm = 区画の半径 m / Col = 色の掛け / Rim = 範囲の縁の線の色（自チームの色・A = 濃さ）
ICE_SHERBET = (
    "float2 p = UV * Rm; float dd0 = length(p); float th0 = atan2(p.y, p.x);"
    " float rf = Rm * " + ICE_LUMP.replace("TH", "th0") + ";"
    " float g = " + ICE_G.replace("TT", "P0") + ";"
    " float2 ax = normalize(Ox.xy); float2 ay = float2(-ax.y, ax.x); float3 v = normalize(V); float3 vl = float3(dot(v.xy, ax), dot(v.xy, ay), max(v.z, 0.05));"
    " float2 so = float2(P3 * 3.71, P3 * 5.33);"
    " float2 pn = p - vl.xy / max(vl.z, 0.28) * 0.22;"
    " float4 nt = Texture2DSampleBias(IceNet, IceNetSampler, pn / 5.0 + so, View.MaterialTextureMipBias);"
    " float4 nd = Texture2DSampleBias(IceNet, IceNetSampler, p / 11.0 + so * 0.7, View.MaterialTextureMipBias);"
    " float4 a = Texture2DSampleBias(IceCell, IceCellSampler, p / TA + so, View.MaterialTextureMipBias);"
    " float4 b = Texture2DSampleBias(IceGrit, IceGritSampler, float2(p.x * 0.7986 - p.y * 0.6018, p.x * 0.6018 + p.y * 0.7986) / TB + so.yx, View.MaterialTextureMipBias);"
    " float ra = a.b; float rb = saturate((b.a - 0.12) / 0.88);"
    " float fr = dd0 / rf + (nd.b - 0.5) * 0.11;"                                                        # 縁 = ゆるい舌 + 面の形
    " float clr = smoothstep(0.22, 0.72, nd.b * 0.75 + nt.a * 0.25);"                                     # 0 = 深い透けた膜の所 / 1 = 霜の所（3〜5 m のむら）
    " float dn = saturate(pow(saturate(Vc.r), 2.2) * 1.25 + smoothstep(0.58, 0.84, nd.b) * 0.95 + smoothstep(0.84, 0.99, fr) * smoothstep(0.35, 0.65, nt.a) * 0.70);"                           # 砕けた粒の寄り（杭のまわり = 網の頂点の色 R）
    " float ga = g * 1.06;"
    " float ka = smoothstep(0.0, 0.035, ga - fr - (ra - 0.5) * 0.10); float kb = smoothstep(0.0, 0.030, ga - fr - (rb - 0.5) * 0.14);"
    " float hot = exp(-max(ga - fr, 0.0) * 13.0) * saturate((1.55 - P0) / 0.30) * step(P1, 0.0);"
    " float ea = saturate((P1 - (0.30 * (1.0 - fr) + 0.20 * ra)) / 0.20) * step(0.0, P1); float eb = saturate((P1 - (0.26 * (1.0 - fr) + 0.22 * rb)) / 0.16) * step(0.0, P1);"
    " float ca = ka * (1.0 - ea) * step(fr + (ra - 0.5) * 0.10, 1.0);"
    " float cb = saturate(b.a * 9.0) * saturate((dn * 1.25 - rb * 0.9) * 5.0) * kb * (1.0 - eb) * step(fr + (rb - 0.5) * 0.13, 1.0);"
    " float3 tm = Rim.rgb; float3 ice = " + ICE_L + "; float3 pale = lerp(tm, ice, 0.46);"
    " float3 Lw = normalize(float3(-0.55, -0.37, 0.62)); float3 L = float3(dot(Lw.xy, ax), dot(Lw.xy, ay), Lw.z); float3 hv = normalize(L + vl);"
    # ① 下の層
    " float net = saturate(nt.r * 0.95 + nt.g * 0.30);"
    " float3 low = tm * lerp(0.30, 0.78, nt.b) + (tm * 1.1 + ice * 0.5) * (net * 0.50);"
    # ② 小さな割れ目の透けた面: 傾きの向き = 乱数（絵と同じ式）→ 日に向いた面は明るい坂・背いた面は自チームの色の深い坂
    " float an = ra * 6.2831853; float3 na = normalize(float3(cos(an) * -0.34, sin(an) * -0.34, 1.0));"
    " float sunk = saturate(dot(na.xy, normalize(L.xy)) * 1.45 + 0.5);"
    " float rmp = a.r * a.r * (3.0 - 2.0 * a.r);"
    " float3 face = lerp(tm * lerp(0.42, 1.10, rmp) + ice * (0.10 * rmp), lerp(pale, ice, 0.15 + 0.60 * frac(ra * 7.3)) * lerp(0.60, 2.2, rmp), sunk * sunk);"
    " float rfz = 1.0 - saturate(dot(na, vl)); float wet = rfz * rfz * rfz * (0.35 + 0.65 * sunk);"
    " float spa = pow(saturate(dot(na, hv)), 60.0);"
    " float3 cA = lerp(low, face, lerp(0.46, 0.86, saturate(sunk * 0.7 + 0.4 * frac(ra * 3.7)))) + pale * (wet * 0.75) + ice * (spa * 1.8);"
    " float fwa = saturate(length(fwidth(p)) / TA * 30.0);"
    " cA = lerp(cA, lerp(pale, ice, 0.25 + 0.65 * a.g) * 3.0, saturate(a.g * lerp(0.88, 0.42, fwa))); cA = cA + (tm * 0.55 + ice * 0.12) * a.a;"
    " cA = cA * lerp(0.50, 1.04, clr) + tm * (0.14 * (1.0 - clr));"
    " float alA = ca * saturate(0.66 + 0.18 * sunk + 0.35 * a.g + 0.25 * a.a + 0.25 * wet + 0.10 * nt.r);"
    # ③ 砕けた粒の白い寄り
    " float3 nb = normalize(float3((b.rg * 2.0 - 1.0) * 1.35, 1.0)); float lb = smoothstep(0.35, 0.98, dot(nb, L)); float egB = saturate((b.b - 0.58) * 3.2); float sb = pow(saturate(dot(nb, hv)), 30.0);"
    " float3 cB = lerp(tm * (0.55 + 0.75 * rb) + ice * 0.10, lerp(pale, ice, 0.4 + 0.6 * rb) * 2.6, saturate(lb * 1.05)) * (0.60 + 0.65 * b.b); cB = lerp(cB, ice * 3.4, egB * 0.50) + ice * (3.2 * sb);"
    " float alB = cb * saturate(0.80 + 0.2 * lb);"
    " float3 col = lerp(cA, cB, alB); float al = alA + alB * (1.0 - alA);"
    " col = col * Col.rgb * CK;"
    # ④ きらめき + 凍る先の白
    " float tw = pow(saturate(sin(Tm * (1.2 + 2.4 * ra) + ra * 97.0)), 24.0) * step(0.70, frac(ra * 13.7)) * ca * a.r;"
    " float tw2 = pow(saturate(sin(Tm * (1.6 + 2.0 * rb) + rb * 61.0)), 22.0) * step(0.72, frac(rb * 17.3)) * cb * b.b;"
    " float spk = saturate(tw * 0.55 + tw2) * step(P1, 0.0) * step(0.5, Rim.a);"
    " col = col + " + WHITE + " * (spk * 2.6 + hot * (0.55 + 1.1 * max(ca * 0.6, cb)));"
    " al = saturate(al + hot * 0.35 * ca);"
    # 🔴 範囲の縁の線（チームの色の輪）は無い（Ric 2026-12-21 05:10「円の縁どりは不要」= 自チームも敵チームも・代わりの線も足さない）。範囲の端 = シャーベットの面と粒の端そのもの
    # 凍る波の先（端へ着く前に消える = 端に輪を残さない）・溜めの輪
    " float fw0 = min(fwidth(dd0), 0.5); float live = step(P1, 0.0);"
    " float fl = (1.0 - smoothstep(0.03 + fw0 * 0.5, 0.12 + fw0 * 1.5, abs(dd0 - g * rf))) * step(0.25, P0) * (1.0 - smoothstep(0.62, 0.88, g)) * live;"
    " float xc = saturate(P0 / 0.25); float rcg = 0.4 + 6.0 * (1.0 - xc * xc * xc);"
    " float cl = (1.0 - smoothstep(0.03 + fw0 * 0.5, 0.10 + fw0 * 1.5, abs(dd0 - rcg))) * step(P0, 0.25) * (0.75 + 0.25 * xc) * live * step(0.0, Rim.a - 0.5);"
    " col = lerp(col, " + ICE_L + " * 1.7, fl * 0.7 * step(0.0, Rim.a - 0.5)); col = lerp(col, " + ICE_GLOW + " * 2.2, cl);"
    " al = max(al, max(fl * 0.70 * step(0.0, Rim.a - 0.5), cl * 0.9));"
    " return float4(col, al * Col.a * P2);"
)
# ---- 氷のかけら（網 SM_X2_IceGrains・不透明・光を受けない = 自分で面ごとの明暗を描く）: 凍る波が通った所から 1 個ずつ現れ、杭が飛び出す瞬間に跳ね、終わりは外から 1 個ずつ縮んで消える
#      UV = 根元の中心 cm / UV1 = (かけらの乱数, 面の乱数) / UV2 = (高さの割合, 浮く高さ cm) / UV3 = (根元の z cm, 大きさ cm) / Vc.rgb = 重心の座標
#      P0 = 出してからの秒 / P1 = 終わり始めてからの秒（負 = まだ）/ P2・P3 = 未使用 / Col = 自チームの色
_GRAIN_HEAD = (
    "float rs = UV1.x; float flo = UV2.y; float fr = length(UV) / (1400.0 * " + ICE_LUMP.replace("TH", "atan2(UV.y, UV.x)") + ");"
    " float y0 = saturate(fr / 0.42); float y1 = saturate((fr - 0.42) / 0.58);"
    " float te = (fr < 0.42 ? 0.25 + 0.30 * (1.0 - pow(1.0 - y0, 0.3333)) : 0.55 + 0.75 * (1.0 - pow(max(1.0 - y1, 0.001), 0.3333))) + 0.10 * rs;"      # 凍る波 g(t) が通る秒（逆の式）
    " float ek = saturate((P1 - (0.30 * (1.0 - fr) + 0.22 * rs)) / 0.20) * step(0.0, P1);"
)
ICE_GRAIN = (
    _GRAIN_HEAD +
    " float rf = UV1.y; float hf = saturate(UV2.x); float isf = step(1.0, flo);"
    " float3 n = normalize(N); float3 v = normalize(V); float ndv = saturate(dot(n, v)); float fres = pow(1.0 - ndv, 3.0);"
    " float3 sun = normalize(float3(-0.55, -0.37, 0.62)); float lb = dot(n, sun);"
    " float3 rl = reflect(-v, n); float sp = pow(saturate(dot(rl, sun)), 14.0);"
    " float er = lerp(0.35, 1.0, smoothstep(-0.30, 0.15, rl.z)) * lerp(1.0, 0.45, smoothstep(0.35, 0.95, rl.z));"      # 映り込み = 暗い下・明るい地平・暗い天頂
    " float3 tm = Col.rgb; float3 ice = " + ICE_L + "; float clear = step(0.55, rs);"                          # 2 個に 1 個弱 = 透き通って自チームの色が濃い
    " float lit = smoothstep(-0.10, 0.80, lb);"
    " float3 col = tm * lerp(0.70, 1.25, saturate(0.65 * hf + 0.5 * rf)) + ice * (0.10 + 0.16 * rf);"                                     # 影の側 = 中を光が通った自チームの色（灰色にしない）
    " col = lerp(col, lerp(tm, ice, lerp(0.80, 0.35, clear)) * 2.5, lit * lerp(0.95, 0.70, clear));"          # 光の当たる側 = 氷の白
    " col = col * (0.70 + 0.42 * er) + ice * (0.55 * fres * er);"
    " float eb = min(Vc.r, min(Vc.g, Vc.b)); float edge = 1.0 - smoothstep(0.0, fwidth(eb) * 1.2 + 0.015, eb);"
    " col = lerp(col, ice * 3.2, edge * 0.50);"
    " col = col * lerp(0.82, 1.0, smoothstep(0.0, 0.30, hf + isf));"                                           # 根元は暗い（床に埋まっている）
    " float tw = pow(saturate(sin(Tm * (1.3 + 2.1 * rs) + rs * 53.0 + rf * 9.0)), 20.0) * step(0.55, rf);"
    " col = col + " + WHITE + " * (sp * 1.5 + tw * 1.3 * smoothstep(0.3, 1.0, hf));"
    " float hot = saturate(1.0 - (P0 - te) / 0.35) * step(P1, 0.0); col = lerp(col, " + WHITE + " * 1.9, hot * 0.75);"
    " return float4(col * SK, 1.0);"
)
ICE_GRAIN_WPO = (
    _GRAIN_HEAD +
    " float isf = step(1.0, flo); float k = F.eo((P0 - te) / lerp(0.16, 0.30, isf), 0.0) * (1.0 - ek * ek);"
    " float3 w = Lp - float3(UV.x, UV.y, UV3.x);"
    " float hop = sin(saturate((P0 - 1.15 - 0.30 * fr - 0.02) / (0.24 + 0.10 * rs)) * 3.14159265) * (3.0 + 13.0 * rs * rs) * step(P1, 0.0);"      # 杭が飛び出す瞬間に跳ねる
    " float up = (flo * F.eo((P0 - te) / 0.75, 0.0) + (5.0 + 5.0 * rs) * sin(Tm * (0.7 + 0.6 * rs) + rs * 40.0)) * (1.0 - ek * ek) * isf;"
    " return w * (k - 1.0) + float3(0.0, 0.0, up + hop * (1.0 - isf) * k);"
)
# ---- 氷の杭 v4 = 段 1c の杭（IceSpike3）の白い筋を、壁の細い筋（Ric が合格にした太さ = 半幅 距離 × 0.0015・下限 1 cm）と同じ決まりの cm にそろえる。面の幅の 4.5 % を上限にする（小さい杭が線で埋まらない）。ほかは同じ
ICE_SPIKE4 = _rep(ICE_SPIKE3, [
    (" float edge = 1.0 - smoothstep(0.0, fwidth(de) * 1.1 + 0.012, de);",
     " float fw_ = max(r0 * 0.86 * (1.0 - tw), 1.0); float pxw = min(max(Pd * 0.0015, 1.0), max(fw_ * 0.045, Pd * 0.00045)); float edge = 1.0 - smoothstep(pxw * 0.6, pxw * 1.6, de * fw_);"),
    (" float shl = 1.0 - smoothstep(0.0, fwidth(he) * 1.0 + 0.010, abs(he - 1.0));",
     " float shl = 1.0 - smoothstep(0.9, 2.4, abs(he - 1.0) / max(fwidth(he), 0.00001));"),
])
MATS.update({
    "IceGrain": dict(code=sub(ICE_GRAIN, SK=1.10), inputs=["UV", "UV1", "UV2", "N", "V", "Vc", "Tm"], params=dict(P4), vparams=dict(COLP), wpo=ICE_GRAIN_WPO, wpo_inputs=["UV", "UV1", "UV2", "UV3", "Lp", "Tm"], wpo_local=True,
                     team=False, usage="mesh", onesided=True, opaque=True),
    "IceSpike4": dict(MATS["IceSpike2"], code=sub(ICE_SPIKE4, SK=0.85), wpo=ICE_SPIKE3_WPO),
    "IceSherbet": dict(MATS["IcePlate"], code=sub(ICE_SHERBET, CK=1.10, TA=5.0, TB=4.0), inputs=["UV", "Tm", "V", "Ox", "Vc"], tex=["IceCell", "IceGrit", "IceNet"]),
})
# ---- ディフェンダーの壁（Q）の新しい形の材（網 SM_X2_WallN_0〜4・xgear.CC5t のビット 128）: 三角に割った多面の結晶。存在感は線の太さでなく、面ごとの明暗・見る向きで変わる照り・中の光・足元の光で出す（線 = Ric が合格にした細い方と同じ太さ）
#      EdgeL / EdgeR = 節の左 / 右の端（0 = 隣の節が在る・1 = 隣が割れた・無い・0.35 = 壁の端）
CRYSTAL_WALL3 = (
    "float d = min(UV.x, min(UV.y, UV1.x)); float rnd = UV1.y; float kind = UV3.x; float rnd2 = UV3.y; float z = UV2.y; float zc = z * 500.0; float hf = pow(saturate(Vc.g), 2.2);"
    " float isf = step(0.9, kind); float isb = step(kind, 0.1); float isr = step(abs(kind - 0.75), 0.1); float isc = step(abs(kind - 0.25), 0.1); float isg = step(abs(kind - 0.5), 0.1);"
    " float3 v = normalize(V); float3 ox = normalize(Ox); float3 ay = float3(-ox.y, ox.x, 0.0); float side = dot(ox, v);"
    " float back = saturate(isf * step(side, 0.0) + isb * step(0.0, side));"
    " float3 sat = F.sat(Team); float3 n = normalize(N); float3 tn = Team / max(max(Team.r, Team.g), max(Team.b, 0.001)); float3 lite = lerp(sat, tn, 0.42);"
    " float px = max(Pd * 0.0015, 1.0);"
    # 節の境（1 枚 = 280 cm）: 隣が在る間は弱い線・割れたら強い線と割れ口の光
    " float yb = frac((UV2.x + 1.0) * 2.5) * 280.0; float eL = yb; float eR = 280.0 - yb; float eB = min(eL, eR); float Ek = lerp(EdgeR, EdgeL, step(eL, eR));"
    " float isB = 1.0 - smoothstep(px * 1.4, px * 2.6, eB);"
    " float seamk = saturate((isf + isb) * (1.0 - back) + isr * 0.30 + isc * 0.8) * lerp(1.0, max(0.42, step(0.5, Ek)), isB);"
    " float seam = (1.0 - smoothstep(px * 0.6, px * 1.6, d)) * seamk;"
    " float halo = exp(-max(d - px, 0.0) / (px * 1.6 + 3.5)) * seamk;"
    " float vd = min(max(UV.x, UV.y), min(max(UV.y, UV1.x), max(UV.x, UV1.x)));"
    " float star = exp(-vd / (px * 2.2 + 3.0)) * seamk;"
    # 面の明暗: 決まった日の向き（世界）と、見る向きに付いて回る灯の半々 = 動くと面が入れ替わりに光る
    " float3 Lw = normalize(float3(-0.42, 0.38, 0.82)); float3 Lc = normalize(v * 0.55 + float3(0.0, 0.0, 0.85) + ay * 0.60);"
    " float key = dot(n, Lw) * 0.40 + dot(n, Lc) * 0.75;"
    " float f0 = saturate(key * 1.15 - 0.12); float lev = f0 * f0 * (3.0 - 2.0 * f0) * (0.78 + 0.44 * rnd);"
    " float3 r = reflect(-v, n); float g1 = pow(saturate(dot(r, Lc)), 22.0); float g2 = pow(saturate(dot(r, normalize(float3(0.60, -0.62, 0.45)))), 7.0); float fr = pow(1.0 - saturate(abs(dot(n, v))), 3.0);"
    # 中の光: 面ごとにずれて屈む（多面の結晶の中に見える筋）
    " float2 qi = float2(UV2.x * 7.0, z * 5.0) - float2(dot(v, ay), v.z) / max(abs(side), 0.35) * 0.55;"
    " float4 ni = Texture2DSample(IceNet, IceNetSampler, qi * (0.16 + 0.10 * rnd2) + float2(rnd, rnd2) * 3.7);"      # 中のひびと霜（面ごとに違う所）
    " float wisp = saturate(ni.b * 1.5 - 0.45); float vein = ni.r * (0.35 + 0.65 * ni.a);"
    " float3 col = lerp(sat * 0.40, sat * 0.98, smoothstep(0.0, 0.55, lev));"                           # 影の面 = 深い色 → 中くらい
    " col = lerp(col, lite * 1.22, smoothstep(0.50, 1.05, lev));"                                        # 光の当たる面
    " col = col * lerp(1.18, 0.78, smoothstep(0.0, 46.0, d)) * (0.80 + 0.42 * wisp);"                    # 面の中のむら: 角の近くが明るく・真ん中が深い + 屈んで見える筋
    " col = col + lite * (0.16 * wisp * wisp + 0.55 * vein) + " + WHITE + " * (1.3 * g1 * rnd2) + lite * (0.30 * g2);"
    " col = col + lite * (0.38 * exp(-d / 13.0) * (1.0 - back) * (0.4 + 0.6 * lev));"                    # 角に集まる光（チームの色）
    # 頂のそば = 白く透ける面（上から光が入る）
    " float pale = smoothstep(0.50, 0.96, hf) * smoothstep(0.10, 0.60, lev * 0.7 + 0.45 * rnd2); pale = saturate(pale + isr * 0.75);"
    " col = lerp(col, lerp(tn, " + WHITE + ", 0.20) * (0.70 + 0.90 * saturate(lev)), pale * 0.74);"
    # 足元の光: 白い帯と、面を上る炎のような舌
    " float nt = Texture2DSample(Noise, NoiseSampler, float2(zc / 1500.0 - Tm * 0.035, UV2.x * 1.9 + rnd * 0.10)).b;"
    " float tong = pow(saturate(1.0 - zc / (70.0 + 330.0 * nt * nt + 40.0 * rnd)), 1.6); float ct = 1.0 - smoothstep(3.0, 14.0, zc);"
    " col = lerp(col, lerp(lite, " + WHITE + ", 0.10 + 0.62 * tong) * 2.7, saturate(tong * 1.35)); col = lerp(col, " + WHITE + " * 3.2, ct);"
    " float nearK = lerp(0.10, 1.0, saturate((Pd - 250.0) / 550.0));"
    " float faceA = saturate(lerp(0.88, 0.95, saturate(lev)) + 0.06 * fr) * lerp(1.0, 0.82, pale); faceA = max(faceA, tong * 0.95) * nearK;"
    # 割れ口: 隣の節が無い端に光の縁
    " float fx = exp(-eB / 26.0) * saturate(Ek * 1.4 - 0.4) * (0.55 + 0.45 * vein) * (1.0 - back);"
    " col = col + lite * (1.1 * fx);"
    " float capOn = lerp(1.0, saturate(lerp(EdgeL, EdgeR, step(0.5, Vc.b)) * 8.0), isc); "
    " float3 seamC = lerp(sat * GB, " + WHITE + " * GC, saturate(seam * (0.72 + 0.28 * star)));"
    " col = lerp(col, seamC, max(seam * 0.92, halo * 0.34)); col = lerp(col, " + WHITE + " * GC, star * 0.45);"
    " float lineK = lerp(0.35, 1.0, saturate((Pd - 300.0) / 900.0));"
    " float al = max(faceA, max(max(seam * 0.95, halo * 0.30), star * 0.55) * lineK);"
    " col = col * lerp(1.0, 0.50, back); al = al * lerp(1.0, 0.14, back);"
    # 進む間（Phase 0）= 薄く・下から上へ光の帯が流れる。固まった瞬間（Flash 1 → 0）= 継ぎ目が白く閃く
    " float mv = 1.0 - saturate(Phase);"
    " float sweep = pow(saturate(1.0 - abs(frac(z * 1.5 - Tm * 1.4) - 0.5) * 2.6), 2.0);"
    " float farK = saturate((Pd - 600.0) / 900.0);"
    " float alMv = max(faceA * (0.10 + 0.22 * sweep), max(seam * 0.42, halo * 0.10)) * lerp(1.0, 0.14, smoothstep(0.12, 0.80, z));"
    " al = lerp(al, lerp(alMv, al * (0.66 + 0.20 * sweep), farK), mv);"
    " col = col + sat * (1.4 * sweep * mv);"
    " col = lerp(col, " + WHITE + " * GC, saturate(Flash * (0.25 + 0.75 * max(seam, halo))));"
    " al = saturate(al + Flash * 0.30);"
    " col = lerp(sat * (GB * 0.55), col, lerp(0.30, 1.0, saturate((Pd - 300.0) / 900.0)) * lerp(1.0, lerp(0.45, 0.90, farK), mv));"
    # 被弾
    " float hr = max(max(G.ring(Wp, Hit0, Tm, 420.0, 60.0), G.ring(Wp, Hit1, Tm, 420.0, 60.0)), max(G.ring(Wp, Hit2, Tm, 420.0, 60.0), G.ring(Wp, Hit3, Tm, 420.0, 60.0)));"
    " float hh = max(max(G.flash(Wp, Hit0, Tm, 130.0), G.flash(Wp, Hit1, Tm, 130.0)), max(G.flash(Wp, Hit2, Tm, 130.0), G.flash(Wp, Hit3, Tm, 130.0)));"
    " col = lerp(col, lerp(sat * GB * 1.8, " + WHITE + " * GC, 0.35 + 0.65 * max(seam, halo)), saturate(hr * (0.40 + 0.35 * rnd + 0.40 * max(seam, halo)) + hh * 0.8));"
    " al = saturate(al + hr * (0.20 + 0.40 * max(seam, halo)) + hh * 0.55) * capOn;"
    # 床の光の帯: 壁の足元に沿う 3 本の線 + 床へにじむ光 + 映り込みの筋（UV.x = 壁からの距離 cm・UV.y = 壁に沿う位置 cm）
    " float u = UV.x; float pf = max(px, 1.2); float st = Texture2DSample(Noise, NoiseSampler, float2(0.31 + u / 1800.0, UV.y / 620.0)).b;"
    " float bl = max(max((1.0 - smoothstep(pf * 1.3, pf * 2.6, abs(u - 4.0))), (1.0 - smoothstep(pf * 0.6, pf * 1.6, abs(u - 17.0))) * 0.75), (1.0 - smoothstep(pf * 0.5, pf * 1.5, abs(u - 33.0))) * 0.45);"
    " float bd = pow(saturate(1.0 - u / 150.0), 1.6); float ba = saturate(bl * 0.95 + bd * (0.34 + 0.85 * st * st));"
    " float3 bc = lerp(lerp(sat * 1.5, lerp(lite, " + WHITE + ", 0.25 * bd) * 2.2, bd * bd), " + WHITE + " * 3.0, bl);"
    " col = lerp(col, bc, isg); al = lerp(al, ba * lerp(0.35, 1.0, saturate(Phase)), isg);"
    # 生える（Grow 0 → 1）: 床から上へ・生えている境が白く光る
    " float g = Grow * 1.08;"
    " float cut = step(z, g);"
    " float front = (1.0 - smoothstep(0.0, 0.07, g - z)) * cut * step(Grow, 0.999);"
    " col = lerp(col, " + WHITE + " * GC, front);"
    " al = saturate(al + front) * cut;"
    " return float4(col, al);"
)
MATS.update({
    "CrystalWall3": dict(MATS["CrystalWall"], code=sub(CRYSTAL_WALL3, GB=2.4, GC=3.6), inputs=["UV", "UV1", "UV2", "UV3", "N", "V", "Wp", "Tm", "Team", "Ox", "Pd", "Vc"], tex=["Noise", "IceNet"], params={"Phase": 2.0, "Grow": 1.0, "Flash": 0.0, "EdgeL": 0.0, "EdgeR": 0.0}),
})
# ════ RI1 段 2b（docs/96 §6.15・§6.4・§6.2 の 4）: オーバードライブの金のオーラ ════
# ---- 帯と火の粉（網 SM_X2_OdBands・部品は機体の位置と向き・倍率 1）。形は押し出しが決める:
#      帯 1 本 = 尾 tl から先 hd までの窓が、機体の縁を回る道の上を走る（尾が先に追い付いて尖った先から消える）。回るたびに道が変わる（同じ形を繰り返さない）
#      P0 = 押してからの秒 / P1 = 終わりの進み 0〜1（散って消える）/ P2 = 濃さ / P3 = 自機の画面 1（低く・薄く = 照準を隠さない）
#      Ex = 船体の半分の大きさ cm（x 前後・y 左右・z 上下）と、遠くで太らせる倍率（w）
_OD_HEAD = (
    "float id = round(UV1.x * 9.0) / 9.0; float rnd = round(UV1.y * 255.0) / 255.0; float per = lerp(0.70, 1.00, rnd);"
    " float grp = step(0.5, frac(id * 4.5)); float dl = lerp(0.10 * rnd, 0.30 + 0.25 * rnd, grp);"
    " float cc = (P0 - dl) / per; float cy = floor(cc); float ph = frac(cc); float alive = step(0.0, cc); float fst = 1.0 - step(0.5, cy);"
    " float q1 = F.h1(id * 57.0 + cy * 3.1 + 0.7); float q2 = F.h1(id * 91.0 + cy * 5.7 + 2.9); float q3 = F.h1(id * 23.0 + cy * 7.3 + 5.1);"
    " float hd = F.eo(ph / lerp(0.62, 0.42, fst), 0.0); float tl = pow(saturate((ph - 0.26) / 0.74), 1.5);"
)
_OD_PATH = (
    "struct XO {"
    " float3 path(float u, float id, float q1, float q2, float q3, float t, float P1, float own, float4 Ex) {"
    "  float th = id * 6.2831853 + q1 * 1.3 + t * 1.15 + (2.1 + 1.0 * q2) * u;"
    "  float up = step(0.40, q3);"                                                          # 6 割 = 上へ巻き上がる帯・4 割 = 腰の高さを回る帯
    "  float pop = 0.30 * saturate(1.0 - t / 0.55) * saturate(t / 0.10); float r = 1.02 + pop + 0.05 * sin(u * 7.0 - t * 8.0 + q2 * 6.28) + lerp(0.55, 0.34, up) * pow(u, 2.6) + 0.55 * P1;"
    "  float z = lerp(-0.70, 0.10, q2) + lerp(0.30, lerp(2.0, 0.85, own), up) * pow(u, 1.3) + 0.16 * sin(u * 6.0 - t * 7.0 + q1 * 6.28) + 0.5 * P1 * u;"
    "  return float3(cos(th) * r * Ex.x, sin(th) * r * Ex.y, z * Ex.z); }"
    "};"
    " XO O;"
)
OD_AURA_WPO = (
    _OD_PATH + _OD_HEAD +
    " float own = saturate(P3); float lay = UV2.y; float3 np;"
    " if (UV2.x < 0.5) {"
    "  float s = UV.x; float u = lerp(tl, hd, s); float v = UV.y;"
    "  float3 a = O.path(u, id, q1, q2, q3, P0, P1, own, Ex); float3 b = O.path(u + 0.012, id, q1, q2, q3, P0, P1, own, Ex);"
    "  float3 tg = normalize(b - a); float3 rad = normalize(float3(a.x, a.y, 0.0)); float3 zz = float3(0.0, 0.0, 1.0);"
    "  float tilt = lerp(0.10, 1.05, u) + 0.35 * sin(u * 5.0 - P0 * 5.0 + q3 * 6.28);"        # 帯のねじれ: 尾は立って、先へ行くほど外へ寝る
    "  float3 wd = zz * cos(tilt) + rad * sin(tilt); wd = normalize(wd - tg * dot(wd, tg)); float3 nn = rad * cos(tilt) - zz * sin(tilt); nn = normalize(nn - tg * dot(nn, tg));"
    "  float w = 150.0 * (0.72 + 0.56 * q2) * pow(saturate(s), 0.75) * pow(saturate(1.0 - s), 0.95) * Ex.w * lerp(1.0, 0.72, own) * (1.0 + 0.4 * P1);"
    "  w = w * alive * saturate((hd - tl) * 5.0); float vv = v * 2.0 - 1.0;"
    "  np = a + wd * ((v - 0.40) * w) + nn * ((lay * 0.10 + 0.26 * (1.0 - vv * vv)) * w);"     # 断面 = 弓なり（どこから見ても線にならない）+ 3 枚の殻
    " } else {"
    "  float r1 = UV1.y; float r2 = UV2.y; float r3 = UV3.x; float r4 = UV3.y;"
    "  float pe = lerp(0.42, 0.78, r3); float ce = P0 / pe - r4; float ne = floor(ce); float x = frac(ce); float on = step(0.0, ce);"
    "  float g1 = F.h1(r1 * 71.0 + ne * 1.7); float g2 = F.h1(r2 * 37.0 + ne * 2.3);"
    "  float th = g1 * 6.2831853 + P0 * 0.8; float3 d0 = float3(cos(th) * Ex.x, sin(th) * Ex.y, 0.0); float3 rd = normalize(d0);"
    "  float3 vel = rd * (150.0 + 210.0 * g2) + cross(float3(0.0, 0.0, 1.0), rd) * (260.0 + 160.0 * r3) + float3(0.0, 0.0, lerp(210.0, 90.0, own) * (0.4 + r2));"
    "  float te = x * pe; float dg = 1.0 - 0.45 * x;"
    "  float3 a = d0 * 0.95 + float3(0.0, 0.0, (g2 - 0.5) * Ex.z) + vel * (te * dg) - float3(0.0, 0.0, 260.0 * te * te);"
    "  float3 dv = normalize(vel * (1.0 - 0.9 * x) - float3(0.0, 0.0, 520.0 * te));"
    "  float3 cl = float3(dot(Ox, Cp - Wp), dot(Oy, Cp - Wp), dot(cross(Ox, Oy), Cp - Wp)) + Lp - a; float3 sd = normalize(cross(dv, normalize(cl)));"
    "  float sz = (0.6 + 0.8 * r1) * Ex.w * (1.0 - x) * saturate(x * 12.0) * on * lerp(1.0, 0.7, own);"
    "  np = a + dv * ((UV.x - 0.5) * 16.0 * sz) + sd * ((UV.y - 0.5) * 4.2 * sz);"
    " }"
    " return np - Lp;"
)
OD_AURA = (
    _OD_HEAD +
    " float s = UV.x; float v = UV.y; float lay = UV2.y; float own = saturate(P3);"
    " float3 deep = Col.rgb * float3(0.95, 0.30, 0.05); float3 gold = Col.rgb * float3(1.55, 1.12, 0.50); float3 hotc = float3(1.0, 0.86, 0.48) * 2.8;"
    " if (UV2.x > 0.5) {"
    "  float c0 = (1.0 - smoothstep(0.15, 1.0, abs(v * 2.0 - 1.0))) * smoothstep(0.0, 0.25, s) * (1.0 - smoothstep(0.70, 1.0, s));"
    "  return float4(lerp(gold * 1.2, hotc, c0 * 0.35), saturate(c0 * 1.5) * (1.0 - P1) * P2 * Col.a);"
    " }"
    " float u = lerp(tl, hd, s);"
    # 帯に沿って長く流れるむら（炎の舌）。太い流れ 1 + 細い筋 1
    " float4 n1 = Texture2DSample(Noise, NoiseSampler, float2(u * 0.42 - P0 * 0.62 + q1, v * 0.13 + q2 + lay * 0.04));"
    " float4 n2 = Texture2DSample(Noise, NoiseSampler, float2(u * 0.90 - P0 * 1.25 + q2, v * 0.34 + q3 - lay * 0.06));"
    " float n = saturate(n1.r * 0.70 + n2.b * 0.45);"
    " float outer = smoothstep(0.0, 0.045, v);"                                                 # 外の縁 = くっきり
    " float cut = 0.16 + 0.95 * n; float inner = 1.0 - smoothstep(cut - 0.12, cut + 0.04, v);"    # 内の縁 = 炎のむらで食われる
    " float body = outer * inner;"
    " float edge = body * smoothstep(cut - 0.34, cut - 0.02, v);"                                # 食われた縁 = 深い橙
    " float line_ = outer * (1.0 - smoothstep(0.05, 0.16 + 0.10 * n, v));"                       # 外の縁のすぐ内 = 白熱の筋
    " float core = body * smoothstep(0.42, 0.80, n2.b * 0.6 + n1.g * 0.55) * (1.0 - edge);"
    " float ends = smoothstep(0.0, 0.10, s);"
    " float hot = saturate(line_ * (0.50 + 0.60 * s) + core * 0.55 + smoothstep(0.70, 0.98, s) * 0.45 * body);"
    " float3 col = lerp(gold, deep, saturate(edge * 0.95 + 0.30 * saturate(lay)));"
    " col = lerp(col, hotc, hot * 0.70);"
    " float al = saturate(body * (0.62 + 0.30 * n) + line_ * 0.6) * ends * lerp(0.55, 0.92, 1.0 - abs(lay));"
    " float dis = 1.0 - smoothstep(0.0, 0.35, P1 * 1.35 - n * 0.75);"                              # 終わり = むらの薄い所から散る
    " return float4(col, saturate(al * dis * alive * P2 * Col.a * lerp(1.0, 0.80, own)));"
)
# ---- 床に落ちる金の光（網 SM_X2_Disc・UV = 周り, 内 0 → 外 1）: 機体の下から外へ流れる光の筋 + 柔らかい光だまり。明るい光を薄く重ねる（床を汚さない）。P0 = 秒 / P1 = 終わりの進み / P2 = 濃さ / P3 = 未使用
OD_POOL = (
    "float r = lerp(0.10, 1.0, UV.y); float a = UV.x;"
    " float4 n1 = Texture2DSample(Noise, NoiseSampler, float2(r * 0.42 - P0 * 0.80, a * 3.0 + r * 0.55 - P0 * 0.10));"
    " float4 n2 = Texture2DSample(Noise, NoiseSampler, float2(r * 0.70 - P0 * 1.35, a * 5.0 + r * 0.80 - P0 * 0.16));"
    " float n = n1.b * 0.62 + n2.b * 0.62;"
    " float fall = pow(saturate(1.0 - r), 2.0);"
    " float ray = smoothstep(0.42, 0.86, n) * pow(saturate(1.0 - r), 1.25);"
    " float3 col = lerp(Col.rgb * float3(1.2, 0.95, 0.5), float3(1.0, 0.86, 0.48), ray * 0.4) * 3.6;"
    " return float4(col, saturate(fall * 0.26 + ray * 0.22) * (1.0 - P1) * P2 * Col.a);"
)
ODEX = dict(COLP, Ex=(134.0, 85.0, 36.0, 1.0))
MATS.update({
    "OdAura": dict(code=OD_AURA, inputs=["UV", "UV1", "UV2"], tex=["Noise"], params=dict(P4), vparams=dict(ODEX), wpo=OD_AURA_WPO, wpo_inputs=["UV", "UV1", "UV2", "UV3", "Lp", "Wp", "Cp", "Ox", "Oy"], wpo_local=True,
                   team=False, usage="mesh", nf=(60.0, 160.0)),
    "OdPool": dict(code=OD_POOL, inputs=["UV"], tex=["Noise"], params=dict(P4), vparams=dict(COLP), team=False, usage="mesh", nf=(60.0, 140.0)),
})
# ════ VFX の外しの回・直し 1 回目（批評役 r1 = 「読めない」の番号）: 仮の見えの材 4 つを足す。在る材（Thread・ThreadFlat・Dome・Aura = 合格した見えも使う）は変えない ════
# ---- 先の太い筋（SM_X2_Ribbon・カメラへ向く）: 先（UV.x = 1）が太く明るく丸い・尾へ細く消える = 止まった画でも進む向きが読める（Thread は端から端まで同じ太さ = 棒に見えた）
#      P0 = 縁の明るさ（0.22 = 濃い縁 = 明るい床の前で形が読める / 0.9 = 光の筋）/ P1 = 先の丸みの割合（幅の半分 ÷ 長さ）/ P2 = 芯の明るさ / P3 = 0（押し出しの弧 cm）
PL_LINE = (
    "float u = saturate(UV.x); float hf = clamp(P1, 0.02, 0.45); float hd = 1.0 - hf; float s = saturate((u - hd) / hf);"
    " float wd = lerp(0.12, 1.0, pow(saturate(u / hd), 0.85)) * sqrt(saturate(1.0 - s * s));"
    " float v = abs((UV.y - 0.5) * 2.0) / max(wd, 0.02);"
    " float core = 1.0 - smoothstep(0.30, 0.62, v); float body = 1.0 - smoothstep(0.80, 1.0, v);"
    " float3 col = lerp(Col.rgb * max(P0, 0.05), Col.rgb * max(P2, 0.1), core);"
    " return float4(col, body * saturate(u / 0.5) * Col.a);"
)
# ---- 弧に切れる帯（輪・筒・床に寝かせた帯。UV.x = 周り〔長さ〕・UV.y = 幅）
#      P0 = 弧の数（0 = 切れ目なし）/ P1 = 型: 0 = 端のやわらかい弧・1.x = 先が太く尾が細る弧（x = 先の丸みの割合）・2.x = ちらつく途切れ（x = 刻みの種）/ P2 = 芯の明るさ / P3 = 弧の埋まり 0〜1
PL_BELT = (
    "float on = step(0.5, P0); float nn = max(floor(P0 + 0.001), 1.0); float ty = floor(P1 + 0.0001); float fr = frac(P1 + 0.0001);"
    " float cm = on * step(0.5, ty) * step(ty, 1.5); float gl = on * step(1.5, ty);"
    " float seg = frac(UV.x * nn); float idx = floor(UV.x * nn);"
    " float h1 = frac(sin(idx * 12.9898 + fr * 371.719) * 43758.5453);"
    " float fl = lerp(1.0, clamp(P3, 0.02, 1.0) * lerp(1.0, 0.45 + 0.55 * h1, gl), on);"
    " float u = seg / fl; float ina = lerp(1.0, step(u, 1.0), on);"
    " float hf = clamp(fr, 0.02, 0.45); float hd = 1.0 - hf; float s = saturate((u - hd) / hf);"
    " float wd = lerp(1.0, lerp(0.14, 1.0, pow(saturate(u / hd), 0.85)) * sqrt(saturate(1.0 - s * s)), cm);"
    " float v = abs((UV.y - 0.5) * 2.0) / max(wd, 0.02);"
    " float core = 1.0 - smoothstep(0.30, 0.62, v); float body = 1.0 - smoothstep(0.80, 1.0, v);"
    " float ea = lerp(lerp(1.0, saturate(u / 0.06) * saturate((1.0 - u) / 0.06), on), saturate(u / 0.55), cm);"
    " float vis = lerp(1.0, step(0.14, h1), gl);"
    " float3 col = lerp(Col.rgb * 0.22, Col.rgb * max(P2, 0.1), core);"
    " return float4(col, body * ina * ea * vis * Col.a);"
)
# ---- 天蓋が縁から消える（DOME の写し）: P2 = 切り上がりの高さ 0〜1（下から消えていき、切れ目に濃い線 1 本）。Dome は地面から上へ灯る向きしか持たない
PL_DOME = _rep(DOME, [
    (" al = saturate(al) * saturate(P2) * Col.a;",
     " float ct = saturate(P2); float eg = (1.0 - smoothstep(0.0, 0.030 * (1.0 - 0.6 * ct), abs(h - ct))) * (1.0 - smoothstep(0.90, 1.0, ct)); float gone = smoothstep(ct - 0.004, ct + 0.004, h);"
     " al = max(saturate(al * 1.6) * gone, eg) * Col.a;"),
    (" return float4(col, al);", " col = lerp(col, Col.rgb * 2.6, eg); return float4(col, al);"),
])
# ---- 低く重い霧（筒 Tube = 機体のまわり / 円盤 Disc = 床の輪）: むらのある雲。Aura は白い縁の炎の舌・HoloFlat は一様な輪 = どちらも霧に見えない
#      P0 = 周りの絵の回数（整数）/ P1 = 流れる速さ / P2 = 濃さ / P3 = 筒: 高さの割合 0〜1・円盤: −（内の縁の半径の割合）
PL_MIST = (
    "float fl = step(P3, -0.001); float ri = clamp(-P3, 0.0, 0.9); float rv = ((0.10 + 0.90 * UV.y) - ri) / (1.0 - ri);"
    " float4 n1 = Texture2DSample(Noise, NoiseSampler, float2(UV.x * P0 + Tm * P1, UV.y * 0.35 - Tm * P1 * 0.5));"
    " float4 n2 = Texture2DSample(Noise, NoiseSampler, float2(UV.x * P0 * 2.0 - Tm * P1 * 1.4 + 0.37, UV.y * 0.60 + 0.21));"
    " float n = saturate((n1.r * 0.60 + n2.r * 0.55 - 0.18) * 1.35);"
    " float h = lerp(UV.y, abs(rv - 0.45) * 1.2 + step(rv, 0.0) * 9.0, fl);"
    " float top = lerp(saturate(P3), 1.0, fl) * (0.22 + 0.95 * n);"
    " float body = 1.0 - smoothstep(top * 0.10, max(top, 0.02), h);"
    " float ndv = abs(dot(normalize(N), normalize(V)));"
    " float soft = lerp(saturate((Sdp - Pd) / 35.0) * smoothstep(0.05, 0.60, ndv), 1.0, fl);"   # 筒の見かけの両端は溶かす（縦の切れ目が見えた = 撮影 s1 の C09）
    " float3 col = Col.rgb * (0.55 + 1.35 * n * n);"
    " return float4(col, saturate(body * (0.45 + 0.75 * n)) * soft * saturate(P2) * Col.a);"
)
# ---- 加速パネルの面の流れ（SM_X2_Ribbon・床に寝かせる・押し出し無し）: 前へふくらむ丸い波の先 + 後ろに残る細い筋。1 枚で板の全部を描く（前 = 帯 3 本）
#      Road（山形の柄）は「とがった形」・横の帯は止まった画で向きが読めない・縦の筋は寝た角度で短い塊に見えた（撮影 s1 の D06）= 3 度目の形
#      P0 = 波の数 / P1 = 位相（1 = 波 1 つ進む）/ P2 = 濃さ / P3 = 筋の本数
PL_FLOW = (
    "float x = UV.y * 2.0 - 1.0; float s = frac(UV.x * P0 - P1 - 0.90 * (1.0 - x * x) + 4.0);"
    " float ln = floor(UV.y * P3); float h1 = frac(sin(ln * 12.9898) * 43758.5453); float e = abs(frac(UV.y * P3) - 0.5) * 2.0;"
    " float tail = pow(s, 1.1 + 3.8 * h1) * (1.0 - smoothstep(0.45, 0.95, e));"
    " float fr = smoothstep(0.78, 0.92, s) * (1.0 - smoothstep(0.985, 1.0, s));"
    " float ed = saturate(UV.x / 0.10) * saturate((1.0 - UV.x) / 0.05) * saturate((1.0 - abs(x)) / 0.05);"
    " float3 col = Col.rgb * (0.55 + 0.90 * max(fr, tail * tail));"   # 明るい線は明るい床に溶ける = 濃いチームの色で（撮影 s2 の D05）
    " return float4(col, saturate(max(tail * 0.88, fr)) * ed * saturate(P2) * Col.a);"
)
MATS.update({
    "PlLine": dict(code=PL_LINE, inputs=["UV"], params=dict(P4), vparams=dict(COLP), wpo=BEAM_WPO, wpo_inputs=["Lp", "Ox", "Oy", "Cp", "Wp"], team=False, usage="mesh", nf=(60.0, 140.0)),
    "PlBelt": dict(code=PL_BELT, inputs=["UV"], params=dict(P4), vparams=dict(COLP), team=False, usage="mesh", nf=(60.0, 140.0)),
    "PlDome": dict(MATS["Dome"], code=PL_DOME),
    "PlFlow": dict(code=PL_FLOW, inputs=["UV"], params=dict(P4), vparams=dict(COLP), team=False, usage="mesh", nf=(60.0, 140.0)),
    "PlMist": dict(code=PL_MIST, inputs=["UV", "N", "V", "Tm", "Pd", "Sdp"], tex=["Noise"], params=dict(P4), vparams=dict(COLP), team=False, usage="mesh", nf=(50.0, 130.0)),
})
VER = "x2-v62"   # v61 = 外しの回・直し 1 回目の材 5 つ（PlLine・PlBelt・PlDome・PlMist・PlFlow）｜ 段 2（docs/78 §5z-15・§5z-17）: 防弾ドーム Dome（絵 Cell・網 DomeS）・オーラの炎 Aura・スキャンの光の壁 ScanWall・機体の写しの種類 7 突進の金 / 8 構えの紫 / 9 破甲の割れ目 ｜ v49（tune3・docs/78 §5z-20）: 防弾ドームの柄 3 種の溶かし切り替え・稲妻・当たった所の白い光（Q0〜Q2）・道の式の視認性の段（P3）

# 式の入力の型（確かめ用）
_TYPES = {"UV": "float2", "UV1": "float2", "UV2": "float2", "UV3": "float2", "Rt": "float", "Sd": "float", "Team": "float3", "Lin": "float", "Tm": "float",
          "N": "float3", "V": "float3", "Wp": "float3", "Ts": "float", "Ox": "float3", "Oy": "float3", "Cp": "float3", "Pd": "float", "Sdp": "float", "Lp": "float3", "Vc": "float4", "Pc": "float4", "Op": "float3", "Sop": "float3"}


def check():
    """式を全部 fxc に通す。落ちた物の名前と行を出す"""
    fxc = r"C:\Program Files (x86)\Windows Kits\10\bin\10.0.26100.0\x64\fxc.exe"
    if not os.path.exists(fxc):
        print("🔴 fxc が無い:", fxc); return 2
    bad = 0
    for key, d in MATS.items():
        for part, code, ins in (("code", d["code"], d["inputs"]), ("wpo", d.get("wpo"), d.get("wpo_inputs"))):
            if not code:
                continue
            args = ["%s %s" % (_TYPES[i], i) for i in ins]
            args += ["float %s" % p for p in d.get("params", {})] + ["float4 %s" % p for p in d.get("vparams", {})]
            decl = "".join("Texture2D %s; SamplerState %sSampler;\n" % (t, t) for t in d.get("tex", []))
            ret = "float4" if part == "code" else "float3"
            src = ("#define Texture2DSample(T, S, UV) T.SampleLevel(S, UV, 0)\n#define Texture2DSampleBias(T, S, UV, B) T.SampleLevel(S, UV, 0)\n" + decl + PRELUDE + "\n" + (PRELUDE2 if part == "code" else PRELUDE2_VS) + "\n"
                   + "%s fn(%s)\n{\n%s\n}\n" % (ret, ", ".join(args), code.replace(";", ";\n"))
                   + "float4 main(float4 p : SV_Position) : SV_Target { return float4(fn(%s)%s); }\n" % (", ".join("0" for _ in args), "" if part == "code" else ", 1"))
            with tempfile.NamedTemporaryFile("w", suffix=".hlsl", delete=False, encoding="ascii") as fh:
                fh.write(src); path = fh.name
            r = subprocess.run([fxc, "/nologo", "/T", "ps_5_0", "/E", "main", "/Fo", os.devnull, path], capture_output=True, text=True, encoding="cp932", errors="replace")
            ok = r.returncode == 0
            if not ok:
                bad += 1
                print("🔴 %s.%s\n%s" % (key, part, ((r.stdout or "") + (r.stderr or "")).replace(path, "<式>")[:1200]))
            else:
                print("✅ %s.%s" % (key, part))
            os.unlink(path)
    print("落ちた %d" % bad)
    return 1 if bad else 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    if "--check" in sys.argv:
        sys.exit(check())
