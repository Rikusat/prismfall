# -*- coding: utf-8 -*-
"""P1 VFX（docs/78 §5z-8・§5z-9）: 新しい効果の材の式（HLSL の小さい部分集合）。真実源はこのファイル 1 つ。
   読む所 = ① tools/ue/30_build_cc_vfx2.py（UE の中で材を作る）② tools/vfx/x1_preview.py（UE なしで形と動きを下見する）。

   式の決まり（下見の道具が Python に写すため）:
     - 1 つの文に宣言は 1 つ（float a = …;）。型は float / float2 / float3 / float4 だけ。
     - 三項演算子・for・if は使わない（lerp・step・smoothstep で書く）。
     - 助けの関数は F.xxx（下の PRELUDE の struct XF = 下見の道具の class XF と同じ中身）。
     - 入力: UV（0〜1）・Rt（粒の年齢 0〜1）・Sd（粒ごとの種 0〜1）・Team（チームの色）・Lin（1 = 緩急を等速にする = わざと崩した版）・Tm（世界の時刻 秒）。
     - 戻り: float4(発光の色, 不透明度)。
   動きの決まり（xgear-vfx-motion-rules）: 現れる = 減速（F.eo）/ 消える = 加速（F.ei）/ 光 = 行き過ぎ 3〜5%（F.eb）/ 石と結晶 = 行き過ぎ 0。
   大事な変化を透明度だけで見せない = 形（半径・長さ・幅）が年齢で動く。
"""

PRELUDE = (
    "struct XF {"
    " float h1(float n) { return frac(sin(n * 127.1) * 43758.5453); }"
    " float h2(float2 p) { return frac(sin(dot(p, float2(127.1, 311.7))) * 43758.5453); }"
    " float vn(float2 p) { float2 i = floor(p); float2 f = frac(p); f = f * f * (3.0 - 2.0 * f);"
    "  float a = h2(i); float b = h2(i + float2(1.0, 0.0)); float c = h2(i + float2(0.0, 1.0)); float d = h2(i + float2(1.0, 1.0));"
    "  return lerp(lerp(a, b, f.x), lerp(c, d, f.x), f.y); }"
    " float eo(float t, float lin) { float s = saturate(t); float u = 1.0 - s; return lerp(1.0 - u * u * u, s, lin); }"
    " float ei(float t, float lin) { float s = saturate(t); return lerp(s * s, s, lin); }"
    " float eb(float t, float k, float lin) { float s = saturate(t); float u = s - 1.0; return lerp(1.0 + (k + 1.0) * u * u * u + k * u * u, s, lin); }"
    " float ng(float2 p, float n, float rot) { float a = atan2(p.y, p.x) + rot; float seg = 6.2831853 / n; float b = fmod(a + 100.0 * seg, seg) - seg * 0.5; return length(p) * cos(b); }"
    " float3 sat(float3 t) { float3 t3 = t * t * t; return t3 / max(max(t3.x, t3.y), max(t3.z, 0.001)); }"
    "};"
    " XF F;"
)

# ---- 主の閃光: 切り子の芯（多角形）+ 長さの不ぞろいな光条。カメラへ向く板・粒ごとに回る ----
#   NGON 芯の角の数 / SPK 光条の本数 / CORE 芯の半径 / SPW 光条の幅 / GB 帯の明るさ / GC 芯の明るさ
BURST = (
    "float t = saturate(Rt);"
    " float2 p = (UV - 0.5) * 2.0;"
    " float r = length(p);"
    " float rot = Sd * 6.2831853;"
    " float a = atan2(p.y, p.x) + rot;"
    " float grow = 0.45 + 0.55 * F.eb(t / 0.16, 1.1, Lin);"
    " float life = 1.0 - F.ei((t - 0.22) / 0.78, Lin);"
    " float fk = a / 6.2831853 * SPK;"
    " float k = floor(fk + 0.5);"
    " float hk = F.h1(k + Sd * 31.0);"
    " float hw = F.h1(k * 1.7 + Sd * 13.0);"
    " float la = abs(fk - k) * 6.2831853 / SPK;"
    " float len = (0.34 + 0.64 * hk) * grow * (0.12 + 0.88 * life);"
    " float tip = saturate(1.0 - r / max(len, 0.001));"
    " float w = min(SPW * (0.60 + 0.80 * hw) * tip / max(r, 0.02), 3.14159 / SPK);"
    " float blade = saturate(1.0 - la / max(w, 0.0001));"
    " float inb = step(r, len) * step(la, w) * smoothstep(HOL * 0.55, HOL + 0.0001, r);"
    " float edge = inb * smoothstep(0.50, 0.92, 1.0 - blade);"
    " float body = inb * (BOP + (1.0 - BOP) * pow(tip, 1.3));"
    " float flashK = 1.0 - F.eo((t - 0.04) / 0.34, Lin);"
    " float coreR = CORE * (0.55 + 0.45 * F.eo(t / 0.05, Lin)) * (0.24 + 0.76 * flashK) * (0.25 + 0.75 * life);"
    " float pc = F.ng(p, NGON, rot);"
    " float core = 1.0 - smoothstep(coreR * 0.80, coreR, pc);"
    " float cin = saturate(1.0 - pc / max(coreR, 0.001));"
    " float m = max(body, core);"
    " float3 sat = F.sat(Team);"
    " float shade = 0.50 + 0.80 * F.h1(k * 3.3 + Sd * 7.0);"
    " float3 col = sat * GB * shade * (0.45 + 0.85 * tip);"
    " col = lerp(col, sat * GB * 1.7, core);"
    " float hot = saturate(core * smoothstep(0.30, 0.70, cin) + pow(tip, 6.0) * inb * 0.7) * (0.35 + 0.65 * life);"
    " col = lerp(col, float3(1.0, 1.0, 1.0) * GC, hot);"
    " col = lerp(col, lerp(sat * GB * 2.0, float3(1.0, 1.0, 1.0) * GC * 0.55, 0.5), edge * 0.85 * (0.3 + 0.7 * life));"
    " float ridge = pow(blade, 3.0) * inb * (0.25 + 0.75 * tip) * (0.3 + 0.7 * life);"
    " col = lerp(col, lerp(sat * GB * 2.4, float3(1.0, 1.0, 1.0) * GC, 0.55), saturate(ridge * 0.75));"
    " float al = saturate(max(body * 1.2, core) + edge * 0.45);"
    " float halo = (1.0 - smoothstep(coreR * 0.8, coreR * 2.6 + 0.06, r)) * DK * (0.25 + 0.75 * life);"
    " col = lerp(sat * 0.05 + float3(0.01, 0.0, 0.02), col, saturate(al * 4.0));"
    " al = max(al, halo);"
    " return float4(col, al);"
)

# ---- 衝撃の輪: 多角形の輪が減速して広がり、細くなりながら欠けていく（結晶の割れ）。面に沿う板かカメラへ向く板 ----
RING = (
    "float t = saturate(Rt);"
    " float2 p = (UV - 0.5) * 2.0;"
    " float rot = Sd * 6.2831853;"
    " float a = atan2(p.y, p.x) + rot;"
    " float fa = a / 6.2831853 * NGON + 100.0;"
    " float fi = floor(fa);"
    " float fh = F.h1(fi + Sd * 3.0);"
    " float fh2 = F.h1(fi * 1.7 + Sd * 11.0);"
    " float pc = F.ng(p, NGON, rot);"
    " float R = (0.12 + 0.66 * F.eo(t / 0.36, Lin) + 0.08 * t) * (0.84 + 0.16 * fh);"
    " float die = 0.50 + 0.48 * fh2;"
    " float alive = saturate((die - t) / 0.16);"
    " float th = THICK * (0.40 + 1.00 * fh2) * (1.0 - 0.55 * F.ei(t, Lin)) * alive;"
    " float dd = pc - R;"
    " float rim = 1.0 - smoothstep(th * 0.10, th * 0.40 + 0.0005, abs(dd));"
    " float trail = step(dd, 0.0) * saturate(1.0 + dd / (th * 3.6 + 0.0005));"
    " trail = trail * trail * alive;"
    " float gw = 0.03 + 0.16 * F.ei(t, Lin);"
    " float gapm = smoothstep(gw * 0.5, gw, 0.5 - abs(frac(fa) - 0.5));"
    " float fade = 1.0 - F.ei((t - 0.30) / 0.70, Lin);"
    " float body = trail * (0.30 + 0.70 * fh) * (0.30 + 0.70 * fade);"
    " float m = max(rim * step(0.001, th), body) * gapm;"
    " float hot = saturate(rim * (0.40 + 0.60 * fade)) * gapm;"
    " float3 sat = F.sat(Team);"
    " float3 col = lerp(sat * GB * (0.50 + 0.80 * fh), lerp(sat * GB * 2.2, float3(1.0, 1.0, 1.0) * GC, 0.45), hot);"
    " float al = saturate(max(rim * step(0.001, th), body * 1.4)) * gapm;"
    " return float4(col, al);"
)

# ---- 撃破の溜め: 光の刃が外から中心へ加速して吸い込まれ、中心が白熱する（溜め → 動きの「溜め」）。カメラへ向く板 ----
CHARGE = (
    "float t = saturate(Rt);"
    " float2 p = (UV - 0.5) * 2.0;"
    " float r = length(p);"
    " float rot = Sd * 6.2831853;"
    " float a = atan2(p.y, p.x) + rot;"
    " float fk = a / 6.2831853 * SPK;"
    " float k = floor(fk + 0.5);"
    " float hk = F.h1(k + Sd * 31.0);"
    " float la = abs(fk - k) * 6.2831853 / SPK;"
    " float pull = F.ei(t, Lin);"
    " float r0 = lerp(0.92, 0.08, pull) * (0.80 + 0.20 * hk);"
    " float len = 0.62 * (0.55 + 0.45 * hk) * (1.0 - 0.45 * pull);"
    " float seg = step(r0, r) * step(r, r0 + len);"
    " float tip = saturate((r - r0) / max(len, 0.001));"
    " float w = SPW * (1.0 - tip) / max(r, 0.05);"
    " float blade = saturate(1.0 - la / max(w, 0.0001)) * seg;"
    " float core = (1.0 - smoothstep(0.0, 0.07 + 0.11 * pull, F.ng(p, 6.0, rot))) * pull * pull;"
    " float3 sat = F.sat(Team);"
    " float3 col = lerp(sat * GB, float3(1.0, 1.0, 1.0) * GC, saturate(core + blade * (1.0 - tip) * 0.6));"
    " float al = saturate(blade * 1.6 + core);"
    " return float4(col, al);"
)

# ---- 面に貼る光の跡: 当たった所から走る割れ目が白熱して、中心へ引きながら冷める。COLD = 冷めた色・HOTC = 熱い色（面の素材の色 = チームの色ではない）----
MARK = (
    "float t = saturate(Rt);"
    " float2 p = (UV - 0.5) * 2.0;"
    " float r = length(p);"
    " float rot = Sd * 6.2831853;"
    " float a = atan2(p.y, p.x) + rot;"
    " float fk = a / 6.2831853 * SPK;"
    " float k = floor(fk + 0.5);"
    " float hk = F.h1(k + Sd * 17.0);"
    " float wob = (F.vn(float2(r * 9.0, k * 3.1 + Sd * 7.0)) - 0.5) * 0.30;"
    " float la = abs(fk - k + wob);"
    " float reach = F.eo(t / 0.10, Lin) * (1.0 - 0.75 * F.ei((t - 0.20) / 0.80, Lin));"
    " float len = (0.30 + 0.68 * hk) * reach;"
    " float w = 0.11 * saturate(1.0 - r / max(len, 0.001)) + 0.016;"
    " float crk = saturate(1.0 - la / w) * step(r, len);"
    " float pit = 1.0 - smoothstep(0.0, 0.18 * reach + 0.02, r);"
    " float m = max(crk, pit);"
    " float heat = (1.0 - F.ei(t / 0.85, Lin)) * saturate(1.0 - r / max(len * 1.1, 0.001) * 0.7);"
    " float inside = smoothstep(0.45, 0.85, m);"
    " float3 col = lerp(COLD, HOTC, saturate(inside * heat * heat * 1.4));"
    " float al = saturate(m * 1.8) * saturate(heat * 3.0 + 0.10) * saturate((1.0 - t) * 6.0);"
    " return float4(col, al);"
)

# ---- 火花の筋: 速度に沿う板。y = 長さ（0 = 頭・1 = 尾）。白熱 → チームの色 → 暗い色へ冷め、尾が頭へ引いて短くなる ----
SPARK = (
    "float t = saturate(Rt);"
    " float y = saturate(UV.y);"
    " float v = abs(UV.x - 0.5) * 2.0;"
    " float keep = 1.0 - 0.70 * F.ei(t, Lin);"
    " float yy = y / max(keep, 0.001);"
    " float taper = saturate(1.0 - yy);"
    " float head = smoothstep(0.0, 0.10, y);"
    " float wd = max(pow(taper, 0.7) * head * (1.0 - 0.5 * t), 0.001);"
    " float body = saturate(1.0 - v / wd) * step(yy, 1.0);"
    " float core = pow(body, 3.0) * pow(taper, 1.5);"
    " float temp = F.eo(t / 0.55, Lin);"
    " float3 sat = F.sat(Team);"
    " float3 hotc = lerp(float3(1.0, 1.0, 1.0) * GC, sat * GB * 1.6, temp);"
    " float3 col = lerp(sat * GB * (1.0 - 0.6 * temp), hotc, saturate(core * 1.5));"
    " float al = saturate(body * 1.8);"
    " return float4(col, al);"
)

# ---- 砲口の光の舌: 速度に沿う板（y = 0 が砲口・1 が先）。行き過ぎて伸び、砲口へ引きながら細る ----
TONGUE = (
    "float t = saturate(Rt);"
    " float y = saturate(1.0 - UV.y);"
    " float v = abs(UV.x - 0.5) * 2.0;"
    " float ext = F.eb(t / 0.28, 1.4, Lin) * (1.0 - 0.80 * F.ei((t - 0.30) / 0.70, Lin));"
    " float yy = y / max(ext, 0.001);"
    " float prof = pow(saturate(yy), 0.45) * pow(saturate(1.0 - yy), 0.8) * 1.9;"
    " float wd = max(prof * (1.0 - 0.45 * t), 0.001);"
    " float body = saturate(1.0 - v / wd) * step(yy, 1.0);"
    " float core = pow(body, 2.4) * saturate(1.0 - yy * 1.25) * (1.0 - 0.6 * t);"
    " float rib = 0.5 + 0.5 * step(0.5, frac(yy * RIBS - t * 2.0));"
    " float3 sat = F.sat(Team);"
    " float3 col = lerp(sat * GB * rib, float3(1.0, 1.0, 1.0) * GC, saturate(core * 1.6));"
    " col = lerp(sat * 0.30 + float3(0.03, 0.0, 0.06), col, smoothstep(0.10, 0.45, body));"
    " float al = saturate(body * 1.9);"
    " return float4(col, al);"
)

# ---- 石の塵: むらのある塊が減速して膨らみ、内側から食われて消える（煙 = 長さ × 2・行き過ぎ 0）。光らない（世界の光を受ける材で使う）----
DUST = (
    "float t = saturate(Rt);"
    " float2 p = (UV - 0.5) * 2.0;"
    " float cs = cos(Sd * 6.2831853);"
    " float sn = sin(Sd * 6.2831853);"
    " float2 q = float2(p.x * cs - p.y * sn, p.x * sn + p.y * cs);"
    " float r = length(q * float2(1.0, 1.35));"
    " float Rg = 0.25 + 0.70 * F.eo(t / 0.60, Lin);"
    " float n1 = F.vn(q * 2.6 + Sd * 13.0);"
    " float n2 = F.vn(q * 6.5 - Sd * 7.0 + float2(0.0, t * 0.8));"
    " float dens = saturate(1.0 - r / Rg) * 0.9 + (n1 * 0.6 + n2 * 0.4 - 0.5) * 0.8;"
    " float th = lerp(0.10, 0.95, F.ei((t - 0.10) / 0.90, Lin));"
    " float m = smoothstep(th, th + 0.22, dens);"
    " float shade = 0.55 + 0.45 * saturate(0.5 - q.y * 0.6 + (n2 - 0.5));"
    " float3 col = DCOL * shade;"
    " return float4(col, m * DOP);"
)

# ---- 守りの面の波紋（ディフェンダーの壁・天蓋・バリア）: 六角の格子が、当たった点から広がる輪の所だけ光る ----
RIPPLE = (
    "float t = saturate(Rt);"
    " float2 p = (UV - 0.5) * 2.0;"
    " float2 g = p * CELLS;"
    " float2 h1 = float2(1.0, 1.7320508);"
    " float2 ga = fmod(g + h1 * 50.0, h1) - h1 * 0.5;"
    " float2 gb = fmod(g + h1 * 50.5, h1) - h1 * 0.5;"
    " float pick = step(dot(ga, ga), dot(gb, gb));"
    " float2 gv = lerp(gb, ga, pick);"
    " float2 cc = (g - gv) / CELLS;"
    " float hd = max(abs(gv.x), dot(abs(gv), float2(0.5, 0.8660254)));"
    " float shr = 0.50 - 0.34 * F.ei((t - 0.35) / 0.65, Lin);"
    " float edge = smoothstep(shr - 0.11, shr, hd) * step(hd, shr + 0.02);"
    " float R = 0.04 + 0.90 * F.eo(t / 0.90, Lin);"
    " float dc = length(cc);"
    " float wave = 1.0 - smoothstep(0.0, 0.20, abs(dc - R));"
    " float trail = (1.0 - smoothstep(0.0, R, dc)) * (1.0 - F.ei(t / 0.6, Lin)) * 0.35;"
    " float fadeo = 1.0 - smoothstep(0.80, 0.98, length(p));"
    " float life = 1.0 - F.ei((t - 0.45) / 0.55, Lin);"
    " float cell = (wave + trail) * life * fadeo;"
    " float m = cell * (0.22 * step(hd, shr) + 0.78 * edge);"
    " float3 sat = F.sat(Team);"
    " float3 col = lerp(sat * GB, float3(1.0, 1.0, 1.0) * GC, saturate(wave * edge * life) * 0.55);"
    " float al = saturate(m * 2.4);"
    " return float4(col, al);"
)

# ---- 弾の姿 5 つ（速度に沿う板・y = 0 が頭・1 が尾）----
TR_PULSE = (   # 短い槍: 菱形の明るい頭 + 細る尾 + 頭の両脇の短い刃
    "float y = saturate(UV.y);"
    " float v = abs(UV.x - 0.5) * 2.0;"
    " float headw = saturate(y / 0.10) * saturate(1.0 - (y - 0.10) / 0.20);"
    " float tailw = 0.42 * pow(saturate(1.0 - y), 1.6) * step(0.10, y);"
    " float wd = max(max(headw, tailw), 0.001);"
    " float body = saturate(1.0 - v / wd);"
    " float fin = saturate(1.0 - abs(v - 0.62 - y * 0.6) / 0.10) * saturate(1.0 - abs(y - 0.20) / 0.14);"
    " float core = pow(body, 4.0) * saturate(1.0 - y * 3.2);"
    " float3 sat = F.sat(Team);"
    " float3 col = lerp(sat * GB, float3(1.0, 1.0, 1.0) * GC, saturate(core * 1.3));"
    " col = lerp(sat * 0.28, col, smoothstep(0.10, 0.40, max(body, fin * 0.8)));"
    " return float4(col, saturate(max(body, fin * 0.7) * 1.8));"
)
TR_HEAVY = (   # 太い弾体: 六角の頭 + 熱い芯 + 尾に流れる山形の帯（屈折の尾）
    "float y = saturate(UV.y);"
    " float v = abs(UV.x - 0.5) * 2.0;"
    " float headw = saturate(y / 0.07) * (1.0 - smoothstep(0.16, 0.30, y) * 0.45);"
    " float wd = max(headw * pow(saturate(1.0 - y), 0.55), 0.001);"
    " float body = saturate(1.0 - v / wd);"
    " float chev = step(0.55, frac((y + v * 0.22) * 7.0 - Tm * 9.0)) * step(0.22, y);"
    " float core = pow(body, 5.0) * saturate(1.0 - y * 3.0);"
    " float3 sat = F.sat(Team);"
    " float3 col = lerp(sat * GB * (0.55 + 0.45 * chev), float3(1.0, 1.0, 1.0) * GC, saturate(core * 1.2));"
    " col = lerp(sat * 0.26, col, smoothstep(0.08, 0.34, body));"
    " return float4(col, saturate(body * 2.0) * (1.0 - 0.35 * (1.0 - chev) * step(0.5, y)));"
)
TR_NEEDLE = (   # 髪の毛ほどの線: 頭の光の粒 + 等間隔の小さい光の節
    "float y = saturate(UV.y);"
    " float v = abs(UV.x - 0.5) * 2.0;"
    " float bead = saturate(1.0 - abs(frac(y * 6.0) - 0.5) / 0.10) * step(0.08, y);"
    " float wd = max(0.20 * pow(saturate(1.0 - y), 0.5) + 0.75 * saturate(1.0 - y / 0.05) + 0.22 * bead * (1.0 - y), 0.001);"
    " float body = saturate(1.0 - v / wd);"
    " float core = pow(body, 2.0) * saturate(1.0 - y * 1.3 + bead * 0.5);"
    " float3 sat = F.sat(Team);"
    " float3 col = lerp(sat * GB, float3(1.0, 1.0, 1.0) * GC, saturate(core * 1.6));"
    " return float4(col, saturate(body * 2.2) * saturate(1.0 - y * 0.7));"
)
TR_DART = (   # 矢じり: 三角の頭 + 2 枚の羽 + 細い尾
    "float y = saturate(UV.y);"
    " float v = abs(UV.x - 0.5) * 2.0;"
    " float headw = saturate(y / 0.22) * step(y, 0.22);"
    " float shaft = 0.16 * step(0.20, y) * pow(saturate(1.0 - y), 0.8);"
    " float wingw = saturate((y - 0.30) / 0.16) * step(y, 0.46) * 0.75;"
    " float wd = max(max(headw, shaft), max(wingw, 0.001));"
    " float body = saturate(1.0 - v / wd);"
    " float core = pow(body, 2.0) * saturate(1.0 - y * 2.0);"
    " float3 sat = F.sat(Team);"
    " float3 col = lerp(sat * GB, float3(1.0, 1.0, 1.0) * GC, saturate(core * 1.5));"
    " col = lerp(sat * 0.28, col, smoothstep(0.10, 0.40, body));"
    " return float4(col, saturate(body * 2.0));"
)
TR_ARC = (   # 折れ線の短い火花（稲妻の形）
    "float y = saturate(UV.y);"
    " float zz = (F.vn(float2(y * 9.0, floor(Tm * 40.0) * 1.7)) - 0.5) * 0.9 * saturate(y * 4.0) * saturate((1.0 - y) * 3.0);"
    " float v = abs(UV.x - 0.5 - zz * 0.5) * 2.0;"
    " float wd = max(0.34 * pow(saturate(1.0 - y), 0.6) * saturate(y / 0.06 + 0.3), 0.001);"
    " float body = saturate(1.0 - v / wd);"
    " float core = pow(body, 2.0);"
    " float3 sat = F.sat(Team);"
    " float3 col = lerp(sat * GB, float3(1.0, 1.0, 1.0) * GC, saturate(core * 1.3) * saturate(1.0 - y * 0.8));"
    " return float4(col, saturate(body * 2.2));"
)

TR_HEAD = (   # 弾の頭（カメラへ向く板・弾と一緒に飛ぶ）: 縦に長い結晶の菱形 + 細い芯。後ろから見ても形が読める（r4: 長い尾の絵が後ろから潰れて丸い房に見えた）
    "float2 p = (UV - 0.5) * 2.0;"
    " float d = abs(p.x) * HW + abs(p.y) * 1.02;"
    " float body = 1.0 - smoothstep(0.78, 0.84, d);"
    " float rim = body * smoothstep(0.50, 0.78, d);"
    " float core = 1.0 - smoothstep(0.0, 0.42, abs(p.x) * HW * 1.6 + abs(p.y) * 1.25);"
    " float fct = 0.75 + 0.25 * step(0.0, p.x * p.y);"
    " float3 sat = F.sat(Team);"
    " float3 col = lerp(sat * GB * fct, float3(1.0, 1.0, 1.0) * GC, saturate(core * 1.3));"
    " col = lerp(col, sat * 0.22 + float3(0.01, 0.0, 0.03), rim * 0.85);"
    " return float4(col, saturate(body * (0.80 + 0.20 * core)));"
)

# ════ 🔴 VFX の外しの回（Rb 2026-12-28・docs/96 §6.22）: 菱形・三角・とがった薄い板の代わり = 丸い光の粒と、先の丸い弾 ════
#   足りない訳: 在る粒の絵は 星・筋・輪・塵・菱形・三角 だけで、丸い粒が 1 つも無い / 在る弾の先は 菱形・六角・三角 だけ。
DOT = (   # 丸い光の粒: 白い芯 + チームの色の面 + 濃い縁（明るい床と白い結晶の前でも縁で読める）。出る = 減速して膨らむ / 消える = 加速して縮む
    "float t = saturate(Rt);"
    " float2 p = (UV - 0.5) * 2.0;"
    " float r = length(p);"
    " float R = max(0.88 * (0.40 + 0.60 * F.eo(t / 0.14, Lin)) * (1.0 - F.ei((t - 0.30) / 0.70, Lin)), 0.002);"
    " float q = r / R;"
    " float body = 1.0 - smoothstep(0.74, 1.0, q);"
    " float rim = body * smoothstep(0.60, 0.88, q);"
    " float core = 1.0 - smoothstep(0.0, 0.55, q);"
    " float3 sat = F.sat(Team);"
    " float3 col = lerp(sat * GB, lerp(sat, float3(1.0, 1.0, 1.0), 0.50) * GC, saturate(core * core * 0.90));"   # 芯は白でなく、色の明るい側（白い芯は、白い床の前で「穴のある輪」に見えた = 昼の撮影 n3 の B06）
    " col = lerp(col, sat * 0.30 + float3(0.01, 0.0, 0.03), rim * 0.55);"
    " return float4(col, saturate(body * (0.84 + 0.16 * core)));"
)
TR_HEAD_R = (   # 弾の先（カメラへ向く板・弾と一緒に飛ぶ）: 先の丸い光の粒 = 白い芯・色の面・濃い縁。年齢で動かない（弾の見える大きさを飛ぶ間 変えない）
    "float2 p = (UV - 0.5) * 2.0;"
    " float d = length(p);"
    " float body = 1.0 - smoothstep(0.90, 0.98, d);"
    " float rim = body * smoothstep(0.60, 0.90, d);"
    " float core = 1.0 - smoothstep(0.0, 0.40, d);"
    " float3 sat = F.sat(Team);"
    " float3 col = lerp(sat * GB, float3(1.0, 1.0, 1.0) * GC, saturate(core * 1.3));"
    " col = lerp(col, sat * 0.22 + float3(0.01, 0.0, 0.03), rim * 0.85);"
    " return float4(col, saturate(body * (0.80 + 0.20 * core)));"
)
TR_ROUND = (   # 弾の尾（速度に沿う板・y = 0 が先・1 が尾）: 先が半円の帯が、尾へ向かって細る。両脇の刃・羽・山形・三角の頭は無し。CAP = 先の半円の長さ（板の長さに対する比）・WB = 先の幅・PW = 細り方・BD = 流れる帯の濃さ（重い弾だけ）
    "float y = saturate(UV.y);"
    " float v = abs(UV.x - 0.5) * 2.0;"
    " float c = saturate(y / CAP);"
    " float cap = sqrt(saturate(c * (2.0 - c)));"
    " float wd = max(WB * cap * pow(saturate(1.0 - y), PW), 0.001);"
    " float body = saturate(1.0 - v / wd);"
    " float band = 1.0 - BD * step(0.50, frac(y * 7.0 - Tm * 9.0)) * step(0.22, y);"
    " float core = pow(body, CP) * saturate(1.0 - y * CL);"
    " float3 sat = F.sat(Team);"
    " float3 col = lerp(sat * GB * band, float3(1.0, 1.0, 1.0) * GC, saturate(core * 1.3));"
    " col = lerp(sat * 0.28, col, smoothstep(0.10, 0.40, body));"
    " return float4(col, saturate(body * AK));"
)
TR_NEEDLE_R = (   # 髪の毛ほどの線 + 等間隔の丸い光の節。先の三角の開き（前の版の頭）は無し = 先は TrHeadR の丸い粒だけ
    "float y = saturate(UV.y);"
    " float v = abs(UV.x - 0.5) * 2.0;"
    " float bd = saturate(1.0 - abs(frac(y * 6.0) - 0.5) / 0.10) * step(0.08, y);"
    " float bead = sqrt(saturate(bd * (2.0 - bd)));"
    " float wd = max(0.23 * pow(saturate(1.0 - y), 0.5) + 0.15 * bead * (1.0 - y), 0.001);"
    " float body = saturate(1.0 - v / wd);"
    " float core = pow(body, 2.0) * saturate(1.0 - y * 1.3 + bead * 0.5);"
    " float3 sat = F.sat(Team);"
    " float3 col = lerp(sat * GB, float3(1.0, 1.0, 1.0) * GC, saturate(core * 1.6));"
    " return float4(col, saturate(body * 2.2) * saturate(1.0 - y * 0.7));"
)


def sub(code, **kw):
    """式の中の大文字の名前（NGON・GB…）を数に置き換える。float3 は 'float3(r, g, b)' の文字列で渡す"""
    out = code
    for k in sorted(kw, key=len, reverse=True):
        v = kw[k]
        out = out.replace(k, v if isinstance(v, str) else ("%.4f" % v))
    return out


def v3(r, g, b):
    return "float3(%.3f, %.3f, %.3f)" % (r, g, b)


# ════ 🔴 VFX の外しの回（Rb 2026-12-28・docs/96 §6.22）の仮の見えの絵。足りない訳 = 在る閃光（BURST）は先のとがった星・光の舌（TONGUE）は花びら・火花（SPARK）は三角のくさび・
#      輪（RING）は角のある板の並び・溜め（CHARGE）は内を向く三角 = どれも「とがった結晶・三角の板」に見える（昼の撮影 n2 = 技の当たり・撃破・砲口）。丸い物と両端の丸い線だけの絵が 1 つも無い ════
PL_FLASH = (   # 丸い閃光: 白く熱い芯 + 色の光がやわらかく外へ溶ける（縁の線も、抜けた穴も持たない = 前の形は 2 コマ目から「的」や「目玉」に見えた・昼の撮影 n6・n7）。出る = 減速して膨らむ / 芯が先に消え、色の光が後から消える
    "float t = saturate(Rt);"
    " float2 p = (UV - 0.5) * 2.0;"
    " float r = length(p);"
    " float R = 0.97 * (0.48 + 0.52 * F.eo(t / 0.28, Lin));"
    " float q = saturate(r / R);"
    " float body = 1.0 - pow(0.0672, pow(1.0 - q, 1.35) * (1.0 - F.ei((t - 0.12) / 0.88, Lin)));"   # 外へなだらかに溶ける（端も芯も、固い丸の縁を持たない）
    " float core = pow(saturate(1.0 - q / 0.34), 1.6) * (1.0 - F.eo((t - 0.02) / 0.40, Lin));"
    " float3 sat = F.sat(Team);"
    " float3 col = lerp(sat * GB * (0.10 + 0.90 * pow(saturate(1.0 - q), 1.3)), float3(1.0, 1.0, 1.0) * GC, saturate(core * 1.7));"   # 外ほど暗い（批評 r1: 夜の撃破の光は、明るさが振り切れて「青い半球の守り」に見えた）
    " return float4(col, saturate(max(body, core * 1.5)));"
)
PL_CHARGE = (   # 溜め: 細い輪 1 本が中心へ加速して締まる + 着く頃に芯が灯る
    "float t = saturate(Rt);"
    " float2 p = (UV - 0.5) * 2.0;"
    " float r = length(p);"
    " float e = F.ei(t, Lin);"
    " float R = lerp(0.92, 0.10, e);"
    " float th = lerp(0.045, 0.10, e);"
    " float ring = 1.0 - smoothstep(th * 0.40, th, abs(r - R));"
    " float wake = step(R, r) * saturate(1.0 - (r - R) / 0.30);"
    " float core = (1.0 - smoothstep(0.0, 0.24, r)) * e;"
    " float3 sat = F.sat(Team);"
    " float3 col = lerp(sat * GB, float3(1.0, 1.0, 1.0) * GC, saturate(core * 1.2 + ring * 0.25 * e));"
    " return float4(col, saturate(max(max(ring * 0.95, wake * wake * 0.35), core)));"
)
PL_STREAK = (   # 短い光の筋（舌の代わり・根元 = UV.y 1）: 幅のそろった線・両端は丸い。先が減速して伸び、尾が後から加速して追いつく = 縮んで消える
    "float t = saturate(Rt);"
    " float y = saturate(1.0 - UV.y);"
    " float v = abs(UV.x - 0.5) * 2.0;"
    " float hd = max(0.98 * F.eo(t / 0.34, Lin), 0.04);"
    " float tl = 0.94 * hd * F.ei((t - 0.18) / 0.82, Lin);"
    " float s = saturate((y - tl) / max(hd - tl, 0.01));"
    " float inb = step(tl, y) * step(y, hd);"
    " float e0 = saturate(s / 0.10);"
    " float e1 = saturate((1.0 - s) / 0.10);"
    " float cap = lerp(sqrt(saturate(e0 * (2.0 - e0))) * sqrt(saturate(e1 * (2.0 - e1))), 1.0, RF);"
    " float wd = max(WB * cap * (1.0 - 0.45 * t), 0.001);"
    " float body = saturate(1.0 - v / wd) * inb;"
    " float core = pow(body, 3.4) * (1.0 - 0.60 * t) * (0.35 + 0.65 * s) * (1.0 - 0.70 * RF);"
    " float3 sat = F.sat(Team);"
    " float3 col = lerp(sat * GB, float3(1.0, 1.0, 1.0) * GC, saturate(core * 1.10));"
    " col = lerp(sat * 0.24 + float3(0.01, 0.0, 0.03), col, smoothstep(0.06, 0.30, body));"
    " return float4(col, saturate(body * 3.0) * (0.55 + 0.45 * s) * lerp(1.0, smoothstep(0.12, 0.52, y) * (1.0 - 0.90 * smoothstep(0.45, 1.0, s)), RF));"   # RF 1 は先も溶ける（批評 r1: 柱の根もとの「とげ」）/ RF 1 = 根元の半分を消す（扇に開く筋 = 1 点に集まって「とがった結晶の束」に見えない）
)
PL_SPARK = (   # 飛ぶ火花（くさびの代わり・先 = UV.y 0）: 細い光の筋。両端も両脇もやわらかく溶ける = 固い輪郭を持たない（批評 r1: 幅のそろった短い線は「短い板・とげ」に見えた）。熱い白が長く残り、暗い色の棒にならずに薄れて消える
    "float t = saturate(Rt);"
    " float y = saturate(UV.y);"
    " float v = abs(UV.x - 0.5) * 2.0;"
    " float keep = 1.0 - 0.50 * F.ei(t, Lin);"
    " float yy = y / max(keep, 0.001);"
    " float en = smoothstep(0.0, 0.40, yy) * (1.0 - smoothstep(0.40, 1.0, yy));"
    " float body = saturate(1.0 - v / (0.40 * keep));"   # 短くなる時は細くもなる = 終わりに太い短い棒にならない
    " float core = pow(body, 2.0) * en;"
    " float temp = F.eo(t / 0.32, Lin);"
    " float3 sat = F.sat(Team);"
    " float3 hotc = lerp(float3(1.0, 1.0, 1.0) * GC, sat * GB * 1.8, temp);"
    " float3 col = lerp(sat * GB, hotc, saturate(core * 1.6));"
    " float al = saturate(body * 2.2) * en * (1.0 - F.ei((t - 0.60) / 0.40, Lin));"
    " return float4(col, al);"
)
PL_RING = (   # 丸い輪: 切れ目の無い細い線 1 本が減速して広がり、細くなって消える（後ろに薄い余り）
    "float t = saturate(Rt);"
    " float2 p = (UV - 0.5) * 2.0;"
    " float r = length(p);"
    " float R = 0.10 + 0.80 * F.eo(t / 0.55, Lin) + 0.05 * t;"
    " float th = THICK * (1.0 - 0.65 * F.ei(t, Lin));"
    " float ring = 1.0 - smoothstep(th * 0.40, th, abs(r - R));"
    " float wk = step(r, R) * saturate(1.0 + (r - R) / (THICK * 4.0));"
    " float fade = 1.0 - F.ei((t - 0.30) / 0.70, Lin);"
    " float3 sat = F.sat(Team);"
    " float core = (1.0 - smoothstep(0.0, th * 0.42, abs(r - R))) * fade;"
    " float3 col = lerp(sat * GB, float3(1.0, 1.0, 1.0) * GC, core * 0.35);"
    " col = lerp(sat * 0.24 + float3(0.01, 0.0, 0.03), col, smoothstep(0.02, 0.40, max(ring, wk * wk * 0.6)));"
    " return float4(col, saturate(max(ring * 0.95, wk * wk * 0.34)) * fade);"
)

# 材の一覧: 名前 → 式・使い道（sprite / mesh）・チームの色を読むか（team = A / F の 2 つ作る・False = 中立 N の 1 つ）・seed（world = 粒の位置から / none = 0.37 固定）
#   lit = 世界の光を受ける半透明（塵）。それ以外は光を受けない半透明（発光）。
MATS = {
    # 主の閃光（当たり）: 軽い・重い・機体（鋭い 4 本）
    "BurstL":   dict(code=sub(BURST, NGON=6.0, SPK=7.0, CORE=0.22, SPW=0.10, GB=5.5, GC=14.0, DK=0.50, HOL=0.0, BOP=0.50), team=True, seed="world"),
    "BurstH":   dict(code=sub(BURST, NGON=7.0, SPK=11.0, CORE=0.24, SPW=0.085, GB=6.0, GC=15.0, DK=0.45, HOL=0.0, BOP=0.50), team=True, seed="world"),
    "BurstHull": dict(code=sub(BURST, NGON=4.0, SPK=4.0, CORE=0.15, SPW=0.12, GB=6.0, GC=15.0, DK=0.60, HOL=0.0, BOP=0.50), team=True, seed="world"),
    "BurstMz":  dict(code=sub(BURST, NGON=4.0, SPK=5.0, CORE=0.15, SPW=0.085, GB=5.0, GC=12.0, DK=0.30, HOL=0.0, BOP=0.50), team=True, seed="none"),   # 砲口の十字（動く機体に付く = 種なし）
    # 衝撃の輪
    "RingH":    dict(code=sub(RING, NGON=9.0, THICK=0.085, GB=5.5, GC=12.0), team=True, seed="world"),
    "RingK":    dict(code=sub(RING, NGON=11.0, THICK=0.13, GB=6.5, GC=14.0), team=True, seed="world"),
    "BurstK":   dict(code=sub(BURST, NGON=6.0, SPK=12.0, CORE=0.13, SPW=0.085, GB=6.0, GC=15.0, DK=0.35, HOL=0.0, BOP=0.50), team=True, seed="world"),   # 撃破
    "BurstC":   dict(code=sub(BURST.replace("F.sat(Team)", "float3(0.62, 0.66, 1.0)"), NGON=3.0, SPK=3.0, CORE=0.26, SPW=0.15, GB=4.5, GC=13.0, DK=0.35, HOL=0.0, BOP=0.50), team=False, seed="world"),   # 結晶の欠けた面の光（薄い菫）
    "Charge":   dict(code=sub(CHARGE, SPK=14.0, SPW=0.085, GB=6.0, GC=15.0), team=True, seed="world"),   # 撃破の溜め
    # 第 2 段（スキル）: 濃い色の版 = チームの色が白へ抜けない明るさ・刃は不透明に近い（明るい床と白い結晶の前で読める）
    "BurstS":   dict(code=sub(BURST, NGON=6.0, SPK=9.0, CORE=0.11, SPW=0.10, GB=2.8, GC=9.0, DK=0.20, HOL=0.0, BOP=0.92), team=True, seed="world", cap=1.7),
    "TongueS":  dict(code=sub(TONGUE, RIBS=2.0, GB=2.8, GC=8.0), team=True, seed="none", cap=1.7, nf=(350.0, 450.0)),   # 縦に立つ結晶の刃（速度に沿う板 = どの向きからも見える）
    # 第 3 段（場）: チームの色の濃い版（上限 1.3 = 夕方・桃色の結晶の前でも赤が赤に残る。第 2 段の材〔上限 1.7〕は変えない）
    "TongueF":  dict(code=sub(TONGUE, RIBS=2.0, GB=2.6, GC=6.0), team=True, seed="none", cap=1.3, nf=(350.0, 450.0)),
    "BurstF":   dict(code=sub(BURST, NGON=6.0, SPK=9.0, CORE=0.11, SPW=0.10, GB=2.6, GC=7.0, DK=0.20, HOL=0.0, BOP=0.92), team=True, seed="world", cap=1.3, acap=3000.0),
    "RingF":    dict(code=sub(RING, NGON=14.0, THICK=0.07, GB=2.8, GC=7.0), team=True, seed="world", cap=1.3, nf=(500.0, 700.0)),
    # 第 3 段（場）: 中立の琥珀（場の光に青と赤を使わない = docs/96 §1-4）
    "TongueG":  dict(code=sub(TONGUE.replace("F.sat(Team)", "float3(1.0, 0.74, 0.36)"), RIBS=2.0, GB=2.6, GC=7.0), team=False, seed="none", cap=1.6, nf=(350.0, 450.0)),
    "RingG":    dict(code=sub(RING.replace("F.sat(Team)", "float3(1.0, 0.74, 0.36)"), NGON=14.0, THICK=0.055, GB=2.8, GC=8.0), team=False, seed="world", cap=1.6, nf=(500.0, 700.0)),
    "BurstG":   dict(code=sub(BURST.replace("F.sat(Team)", "float3(1.0, 0.74, 0.36)"), NGON=4.0, SPK=4.0, CORE=0.20, SPW=0.12, GB=2.6, GC=7.0, DK=0.30, HOL=0.0, BOP=0.80), team=False, seed="world", cap=1.6, acap=2000.0),
    "RingT":    dict(code=sub(RING, NGON=14.0, THICK=0.055, GB=3.0, GC=9.0), team=True, seed="world", cap=1.7, nf=(500.0, 700.0)),   # 細い輪（区画・衝撃の範囲の端）= 内側を塗らない
    "RingS":    dict(code=sub(RING, NGON=12.0, THICK=0.20, GB=2.8, GC=8.0), team=True, seed="world", cap=1.7, nf=(300.0, 500.0)),
    # 面の光の跡（素材の色）
    "MarkStone": dict(code=sub(MARK, SPK=7.0, COLD=v3(0.10, 0.06, 0.05), HOTC=v3(9.0, 7.5, 5.2)), team=False, seed="world"),
    "MarkTeam":  dict(code=sub(MARK.replace("COLD", "(F.sat(Team) * 0.16 + float3(0.02, 0.0, 0.04))").replace("HOTC", "lerp(F.sat(Team) * 7.0, float3(9.0, 9.0, 9.0), 0.45)"), SPK=11.0), team=True, seed="world"),   # 撃破の跡（倒れたチームの色）
    "MarkCrys":  dict(code=sub(MARK, SPK=9.0, COLD=v3(0.10, 0.08, 0.30), HOTC=v3(8.0, 8.4, 11.0)), team=False, seed="world"),
    # 火花
    "Spark":    dict(code=sub(SPARK, GB=5.0, GC=13.0), team=True, seed="none"),
    "SparkC":   dict(code=sub(SPARK.replace("F.sat(Team)", "float3(0.66, 0.72, 1.0)"), GB=4.0, GC=12.0), team=False, seed="none"),   # 結晶の火花（白 → 薄い菫）
    "SparkW":   dict(code=sub(SPARK.replace("F.sat(Team)", "float3(1.0, 0.86, 0.62)"), GB=4.0, GC=12.0), team=False, seed="none"),   # 金属の火花（機体・石）= 白熱 → 琥珀
    # 砲口の舌
    "Tongue":   dict(code=sub(TONGUE, RIBS=3.0, GB=5.0, GC=12.0), team=True, seed="none"),
    # 塵（世界の光を受ける）
    "DustStone": dict(code=sub(DUST, DCOL=v3(0.80, 0.78, 0.84), DOP=0.34), team=False, seed="world", lit=True),
    "DustHeavy": dict(code=sub(DUST, DCOL=v3(0.30, 0.27, 0.34), DOP=0.62), team=False, seed="world", lit=True),   # 第 3 段: 橋が倒れ切った時の濃い塵（薄い石の色は石の橋に溶けた）
    "DustDark":  dict(code=sub(DUST, DCOL=v3(0.42, 0.38, 0.52), DOP=0.30), team=False, seed="world", lit=True),
    # 守りの面の波紋
    "Ripple":   dict(code=sub(RIPPLE, CELLS=5.0, GB=5.0, GC=6.0), team=True, seed="world"),
    # 弾の姿
    "TrPulse":  dict(code=sub(TR_PULSE, GB=2.6, GC=7.5), team=True, seed="none"),
    "TrHeavy":  dict(code=sub(TR_HEAVY, GB=3.2, GC=7.0), team=True, seed="none"),
    "TrNeedle": dict(code=sub(TR_NEEDLE, GB=2.6, GC=7.0), team=True, seed="none"),
    "TrDart":   dict(code=sub(TR_DART, GB=2.6, GC=7.0), team=True, seed="none"),
    "TrArc":    dict(code=sub(TR_ARC, GB=3.0, GC=8.0), team=True, seed="none"),
    "TrHead":   dict(code=sub(TR_HEAD, HW=1.9, GB=4.0, GC=10.0), team=True, seed="none"),    # 弾の頭（細い菱形）
    "TrHeadW":  dict(code=sub(TR_HEAD, HW=1.25, GB=4.5, GC=11.0), team=True, seed="none"),   # 重い弾の頭（太い菱形）
    # 🔴 VFX の外しの回（仮の見え = xgear.CCFxPlain 1）: 丸い粒と、先の丸い弾
    "Dot":      dict(code=sub(DOT, GB=4.2, GC=11.0), team=True, seed="none"),                 # 丸い光の粒（チームの色）
    "DotC":     dict(code=sub(DOT.replace("F.sat(Team)", "float3(0.62, 0.66, 1.0)"), GB=4.2, GC=12.0), team=False, seed="none"),   # 丸い光の粒（薄い菫 = 三角の羽の閃光 BurstC の代わり）
    "TrHeadR":  dict(code=sub(TR_HEAD_R, GB=4.0, GC=10.0), team=True, seed="none"),
    "TrHeadWR": dict(code=sub(TR_HEAD_R, GB=4.5, GC=11.0), team=True, seed="none"),
    "TrPulseR": dict(code=sub(TR_ROUND, CAP=0.017, WB=0.62, PW=1.70, BD=0.0, CP=4.0, CL=3.2, GB=2.6, GC=7.5, AK=1.8), team=True, seed="none"),
    "TrHeavyR": dict(code=sub(TR_ROUND, CAP=0.031, WB=0.90, PW=1.20, BD=0.55, CP=5.0, CL=3.6, GB=3.0, GC=7.0, AK=2.0), team=True, seed="none"),
    "TrNeedleR": dict(code=sub(TR_NEEDLE_R, GB=2.6, GC=7.0), team=True, seed="none"),
    "TrDartR":  dict(code=sub(TR_ROUND, CAP=0.025, WB=0.50, PW=1.27, BD=0.0, CP=2.0, CL=2.0, GB=2.6, GC=7.0, AK=2.0), team=True, seed="none"),
    # 外しの回 C の直し（丸い閃光・溜めの輪・両端の丸い線・丸い輪）。S = 面と長く残る物（明るさの天井つき・カメラの近くで薄れる）
    "PlFlash":  dict(code=sub(PL_FLASH, GB=4.6, GC=12.0), team=True, seed="none", acap=900.0),   # acap = 9 m より近い物は小さく描く（自機に弾が当たった時、照準のそばに画面の 1 割の丸が出た）
    "PlFlashS": dict(code=sub(PL_FLASH, GB=2.8, GC=8.0), team=True, seed="none", cap=1.7, acap=900.0),
    "PlFlashK": dict(code=sub(PL_FLASH, GB=4.6, GC=12.0), team=True, seed="none", df=300.0),   # 大きい閃光（撃破・天蓋が割れる）。df = 後ろの面まで 3 m より近い所で溶ける（床との境の水平の切れ目を消す）
    "PlCharge": dict(code=sub(PL_CHARGE, GB=4.6, GC=11.0), team=True, seed="none"),
    "PlStreakM": dict(code=sub(PL_STREAK, WB=0.34, GB=4.4, GC=11.0, RF=0.0), team=True, seed="none"),
    "PlStreak": dict(code=sub(PL_STREAK, WB=0.30, GB=2.8, GC=7.0, RF=0.0), team=True, seed="none", cap=1.7, nf=(350.0, 450.0)),
    "PlStreakR": dict(code=sub(PL_STREAK, WB=0.30, GB=2.8, GC=7.0, RF=1.0), team=True, seed="none", cap=1.7, nf=(450.0, 600.0)),
    "PlStreakGR": dict(code=sub(PL_STREAK.replace("F.sat(Team)", "float3(1.0, 0.74, 0.36)"), WB=0.30, GB=2.6, GC=7.0, RF=1.0), team=False, seed="none", cap=1.6, nf=(450.0, 600.0)),
    "PlStreakG": dict(code=sub(PL_STREAK.replace("F.sat(Team)", "float3(1.0, 0.74, 0.36)"), WB=0.30, GB=2.6, GC=7.0, RF=0.0), team=False, seed="none", cap=1.6, nf=(450.0, 600.0)),
    "PlSpark":  dict(code=sub(PL_SPARK, GB=5.0, GC=13.0), team=True, seed="none", nf=(250.0, 450.0)),   # 近く（2.5〜7 m）では薄く = 自機のそばを飛ぶ火花が、長い棒に見えた
    "PlSparkC": dict(code=sub(PL_SPARK.replace("F.sat(Team)", "float3(0.62, 0.66, 1.0)"), GB=4.0, GC=12.0), team=False, seed="none", nf=(250.0, 450.0)),
    "PlSparkW": dict(code=sub(PL_SPARK.replace("F.sat(Team)", "float3(1.0, 0.86, 0.62)"), GB=4.0, GC=12.0), team=False, seed="none", nf=(250.0, 450.0)),
    "PlRing":   dict(code=sub(PL_RING, THICK=0.055, GB=3.0, GC=9.0), team=True, seed="none", cap=1.7, nf=(500.0, 700.0)),
    "PlRingG":  dict(code=sub(PL_RING.replace("F.sat(Team)", "float3(1.0, 0.74, 0.36)"), THICK=0.050, GB=2.8, GC=8.0), team=False, seed="none", cap=1.6, nf=(500.0, 700.0)),
    "PlDotF":   dict(code=sub(DOT, GB=2.8, GC=7.0), team=True, seed="none", cap=1.4, nf=(350.0, 450.0)),       # 場の昇る粒（チームの色）
    "PlDotG":   dict(code=sub(DOT.replace("F.sat(Team)", "float3(1.0, 0.74, 0.36)"), GB=2.6, GC=7.0), team=False, seed="none", cap=1.6, nf=(350.0, 450.0)),   # 場の昇る粒（琥珀）
    "PlDotH":   dict(code=sub(DOT.replace("F.sat(Team)", "float3(0.10, 1.0, 0.32)"), GB=3.0, GC=7.0), team=False, seed="none", cap=1.7, nf=(300.0, 450.0)),    # 回復フィールドの昇る粒（回復の緑）
}
VER = "x1-v31"
