# -*- coding: utf-8 -*-
"""RI1 の後の VFX の磨き込み（x5・docs/96 §6.16・Rb 2026-12-23）の材の表。30_build_cc_vfx2.py が X2S["MATS"] に足して建てる（資産の名前 = M_X2_<鍵>_<組>）。
   下見（tools/vfx/x2_look.py）と UE で同じ式を使う: 場面の光の 4 つの名前 SunD（太陽へ向かう向き）・SunC（白い面が太陽を向いた時の明るさ × 尺）・SkyC（空の光 × 尺）・GLU（自分で光る量の尺）は、
   UE = 頭（UE_L）が描画の値から取る（昼・夜・終盤の暗闇・稲光に勝手に沿う = C++ も材の表も要らない）/ 下見 = 頭（PV_L）と 4 つ組の口。
   P0 = 出てからの秒 / P1 = 終わりの秒（場 = 消えてからの秒・終わっていない = −1）/ P2 = 濃さ / P3 = 材ごと。"""
import re

VER = "x5-v40"

KS = 1.0     # 太陽の尺: 描画の値 DirectionalLightColor = 大気を通った色 ÷ π（SceneRendering.cpp 1358 行）= 白い面の明るさそのもの。前の 0.317 は π の 2 度割り（2026-12-23 に下見との画素の比 0.55 で見つけた）
KA = 1.0     # 空の尺: 白い材の枚（cal1）の空の分 (0.61, 0.43, 0.34) と合う
GL = 1.68    # 自分で光る量: 下見の 1.0 = UE の 1.68（昼の露出 0.595 の逆数）× ExpK
UE_L = """
struct XL5 { float3 sky(float3 n) { float4 q = float4(n, 1.0); float3 a = float3(dot(View.SkyIrradianceEnvironmentMap[0], q), dot(View.SkyIrradianceEnvironmentMap[1], q), dot(View.SkyIrradianceEnvironmentMap[2], q)); return max(a, 0.0) * View.SkyLightColor.rgb; } };
XL5 XL; float3 x5s = ResolvedView.DirectionalLightDirection.xyz; x5s = dot(x5s, x5s) < 0.25 ? float3(0.0, 0.0, 1.0) : normalize(x5s);
float4 SunD = float4(x5s, 0.0); float4 SunC = float4(ResolvedView.DirectionalLightColor.rgb * (%.4f * KL), 0.0); float4 SkyC = float4(XL.sky(float3(0.0, 0.0, 1.0)) * (%.4f * KL), 0.0); float GLU = %.4f * Exk;
""" % (KS, KA, GL)
PV_L = "float GLU = SunC.a > 0.001 ? SunC.a : 1.0; SunC.rgb *= KL; SkyC.rgb *= KL;\n"
# 光の色の中和: cmp5 = 日の色を打ち消す倍率（光を受ける材の基の色に KC だけ掛ける）/ glow5 = 場面の明るさに沿う「自分の光」の量（夜に昼の明るさで光らない・下限あり）
NEU = """float3 lw5 = float3(0.2126, 0.7152, 0.0722); float sl5 = max(dot(SunC.rgb, lw5), 1e-5); float kl5 = max(dot(SkyC.rgb, lw5), 1e-5); float3 cmp5 = min(sl5 / max(SunC.rgb, sl5 * 0.35), 2.0); float dn5 = smoothstep(1.9, 2.9, sl5 / kl5) * smoothstep(0.16, 0.26, kl5 / max(GLU, 1e-4)); float dk5 = 1.0 - smoothstep(0.03, 0.10, kl5 / max(GLU, 1e-4));
float glow5 = dot(SkyC.rgb * 0.80 + SunC.rgb * 0.24, float3(0.3333, 0.3333, 0.3333)) * 0.72 + 0.20 * GLU;
"""
NEUR = NEU + """SunC.rgb = lerp(SunC.rgb, float3(sl5, sl5, sl5), KN); SkyC.rgb = lerp(SkyC.rgb, kl5 * float3(0.74, 1.02, 1.36), KN * 0.8);
"""
LIT = """struct FLt {
 float3 lit(float3 base, float3 n, float3 v, float ao, float sh, float ro, float f0, float3 SunD, float3 SunC, float3 SkyC)
 {
   float ndl = saturate(dot(n, SunD)); float3 h = normalize(v + SunD); float ndh = saturate(dot(n, h)); float ndv = saturate(dot(n, v)) + 0.001; float vdh = saturate(dot(v, h));
   float a = ro * ro; float a2 = a * a; float q = ndh * ndh * (a2 - 1.0) + 1.0; float D = a2 / (3.14159 * q * q); float k = a * 0.5; float G = 1.0 / ((ndl * (1.0 - k) + k) * (ndv * (1.0 - k) + k) * 4.0);
   float F = f0 + (1.0 - f0) * pow(1.0 - vdh, 5.0);
   float3 c = base * SunC * (ndl * sh) + SunC * (min(D * G * F, 12.0) * ndl * sh * 3.14159 * 0.35);
   float up = 0.5 + 0.5 * n.z; float3 amb = SkyC * lerp(0.74, 1.0, up);
   c += base * amb * ao;
   float3 r = reflect(-v, n); float fr = f0 + (1.0 - f0) * pow(1.0 - ndv, 5.0); float3 env = SkyC * lerp(0.25, 1.7, smoothstep(-0.2, 0.35, r.z)) * lerp(1.0, 0.65, smoothstep(0.35, 1.0, r.z));
   c += env * fr * ao * lerp(1.0, 0.35, ro);
   return c;
 }
};
FLt LT;"""
ICEC = """struct FIc {
 // しみた色: 深さ k（0 = 霜の白・1 = 底）→ 自チームの色へ、薄い層を光が通る減り方で寄せる
 float3 tint(float3 tm) { float3 t = tm / max(max(tm.r, tm.g), max(tm.b, 0.001)); float rd = saturate((t.r - t.b) * 1.25); return float3(t.r, t.g * lerp(1.0, 0.75, rd), lerp(t.b, 0.34, rd)); }
 float3 dye(float3 tm, float k) { float3 t = tint(tm); float rd = saturate((t.r - t.b) * 1.5); k *= lerp(1.0, 0.90, rd); float3 ab = (1.0 - t) * 3.6 + 0.10; return float3(0.86, 0.93, 0.98) * lerp(float3(1.0, 1.0, 1.0), t, 0.15 + 0.13 * rd) * exp(-ab * k * k * 1.6) * (1.0 - 0.40 * k); }
};
FIc IC;"""
T5 = """struct XT5 {
 float eo(float t) { float s = saturate(t); float u = 1.0 - s; return 1.0 - u * u * u; }
 float ei(float t) { float s = saturate(t); return s * s; }
 // 凍結の広がり: 中心からの割合 rr（0〜1）の所が凍る時刻（広がりの式 0.25 秒まで 0 → 0.55 秒 42 % → 1.30 秒 100 % の逆）
 float on(float rr) { float s = saturate(rr); return s < 0.42 ? 0.25 + 0.30 * (1.0 - pow(max(1.0 - s / 0.42, 0.0), 0.33333)) : 0.55 + 0.75 * (1.0 - pow(max(1.0 - (s - 0.42) / 0.58, 0.0), 0.33333)); }
 // 終わり: 外から内へ（場が消えてからの秒）
 float off(float rr) { return 0.42 * (1.0 - saturate(rr)); }
};
XT5 X5;"""
WLH = """struct FWl {
 float jg(float z, float k) { float t[12] = { 3.0, 8.6, 1.2, 6.4, 9.6, 2.2, 7.4, 0.8, 5.2, 9.0, 1.8, 6.8 }; float u = max(z, 0.0) / 44.0; float i = floor(u); int a = (int)fmod(i + k + 0.5, 12.0); int b = (int)fmod(i + k + 1.5, 12.0); return lerp(t[a], t[b], u - i); }
 float lb(float3 d, float3 q, float g) { float x = acos(clamp(dot(d, q), -1.0, 1.0)) * 57.29578 / g; return exp(-x * x); }
 float3 env(float3 d, float3 sun, float3 SunC, float3 SkyC, float3 gnd)
 { float z = d.z; float2 dx = d.xy / max(length(d.xy), 0.02); float2 sx = sun.xy / max(length(sun.xy), 0.02); float az = 0.5 + 0.5 * dot(dx, sx); float az2 = 0.5 + 0.5 * sin(atan2(d.y, d.x + (abs(d.x) < 1e-4 ? 2e-4 : 0.0)) * 3.0 + 0.9);
  float3 hor = (SkyC * 1.5 + SunC * 0.30 * az * az) * lerp(0.35, 1.25, saturate(az * 0.55 + az2 * 0.55));
  float3 c = lerp(gnd * 0.30, SkyC * 0.22, smoothstep(-0.35, 0.30, z)) + hor * exp(-pow((z - 0.07) / 0.20, 2.0)) + SkyC * 0.50 * exp(-pow((z - 0.52) / 0.16, 2.0)) * az2;
  return c + SunC * (8.0 * lb(d, sun, 4.0) + 1.5 * lb(d, sun, 19.0)); }
};
FWl WL;"""
FSPH = """struct FSp {
 float h3(float3 p) { return frac(sin(dot(p, float3(127.1, 311.7, 74.7))) * 43758.5453); }
 float vn3(float3 p) { float3 i = floor(p); float3 f = frac(p); f = f * f * (3.0 - 2.0 * f);
  return lerp(lerp(lerp(h3(i), h3(i + float3(1, 0, 0)), f.x), lerp(h3(i + float3(0, 1, 0)), h3(i + float3(1, 1, 0)), f.x), f.y), lerp(lerp(h3(i + float3(0, 0, 1)), h3(i + float3(1, 0, 1)), f.x), lerp(h3(i + float3(0, 1, 1)), h3(i + float3(1, 1, 1)), f.x), f.y), f.z); }
 float lb(float3 d, float3 q, float g) { float x = acos(clamp(dot(d, q), -1.0, 1.0)) * 57.29578 / g; return exp(-x * x); }
 float3 env(float3 d, float3 sun, float3 SunC, float3 SkyC, float3 gnd)
 {
  float z = d.z; float2 dx = d.xy / max(length(d.xy), 0.02); float2 sx = sun.xy / max(length(sun.xy), 0.02); float az = 0.5 + 0.5 * dot(dx, sx); float az2 = 0.5 + 0.5 * sin(atan2(d.y, d.x) * 3.0 + 0.9);
  float3 hor = (SkyC * 1.7 + SunC * 0.34 * az * az) * lerp(0.35, 1.25, saturate(az * 0.55 + az2 * 0.55));                     // 地平の明るい帯: 向きで明るさが大きく違う = 面ごとの明暗
  float3 c = lerp(gnd * 0.30, SkyC * 0.16, smoothstep(-0.35, 0.30, z)) + hor * exp(-pow((z - 0.07) / 0.20, 2.0)) + gnd * 0.55 * exp(-pow((z + 0.30) / 0.22, 2.0)) + SkyC * 0.45 * exp(-pow((z - 0.52) / 0.16, 2.0)) * az2;
  c += SunC * (22.0 * lb(d, sun, 3.2) + 1.8 * lb(d, sun, 17.0));
  float3 m = float3(d.x, abs(d.y), d.z);                                            // 光の窓 = 面ごとの明暗を作る（コアの結晶と同じ考え）
  c += (SkyC + SunC * 0.25) * (2.6 * lb(m, float3(0.8548, 0.3520, 0.3821), 11.0) + 2.0 * lb(m, float3(0.1466, 0.5374, 0.8305), 10.0) + 2.2 * lb(m, float3(-0.4659, 0.8282, 0.3106), 9.0));
  return c;
 }
};
FSp SP;"""
DECL = """float3 base = 0.0; float3 n = float3(0.0, 0.0, 1.0); float ro = 0.5; float ao = 1.0; float3 em = 0.0; float mask = 1.0; float glint = 0.0; float3 gdir = float3(0.0, 0.0, 1.0); float kcw = 1.0; float fro5 = 0.0;"""
FILM_WPO = """float4 fm5 = FMAP5(Lp.xy); return float3(0.0, 0.0, fm5.r);"""
FILM = """float2 pc = UV * 1400.0; float2 um = pc / 2880.0 + 0.5; float3 v = normalize(float3(dot(V, Ox), dot(V, Oy), V.z)); float3 tm = Team3.rgb; float3 t0 = IC.tint(tm);
float4 ma = Texture2DSample(X5MacA, X5MacASampler, um); float4 mb = Texture2DSample(X5MacB, X5MacBSampler, um); float bd = (ma.a - 0.5) * 80.0; float fw = max(fwidth(bd), 0.4);
// 粒
float2 g1u = float2(pc.x * 0.891 - pc.y * 0.454, pc.x * 0.454 + pc.y * 0.891) / 232.0; float2 g2u = float2(pc.x * 0.259 + pc.y * 0.966, pc.y * 0.259 - pc.x * 0.966) / 171.0 + 0.37;
float2 v1 = float2(v.x * 0.891 - v.y * 0.454, v.x * 0.454 + v.y * 0.891) / max(v.z, 0.12); float pk = 4.0 * smoothstep(1500.0, 500.0, Pd); float2 dst = v1 * (pk / 232.0); float2 gx1 = ddx(g1u); float2 gy1 = ddy(g1u); float lod5 = max(log2(max(length(gx1), length(gy1)) * 1024.0) - 0.6, 0.0); int ns5 = (int)lerp(6.0, 14.0, saturate(pk / 4.0));
float hp5 = 1.0; float hs5 = 0.0; float2 u5 = g1u + dst * 0.0; float st5 = 1.0 / ns5; float lastd = 0.0; float lasth = 1.0;
[loop] for (int i5 = 0; i5 < ns5; i5++) { float lay = 1.0 - (i5 + 1.0) * st5; float hh5 = Texture2DSampleLevel(X5SlA, X5SlASampler, g1u - dst * (1.0 - lay), lod5).r * 1.55; if (hh5 >= lay) { float a5 = hh5 - lay; float b5 = (lay + st5) - lasth; float f5 = saturate(a5 / max(a5 + b5, 1e-4)); hp5 = lay + st5 * f5; hs5 = 1.0; break; } lasth = hh5; hp5 = lay; }
g1u -= dst * (1.0 - hp5);
float4 sA = Texture2DSampleGrad(X5SlA, X5SlASampler, g1u, gx1, gy1); float4 sB = Texture2DSampleGrad(X5SlB, X5SlBSampler, g1u, gx1, gy1); float4 sC = Texture2DSample(X5SlA, X5SlASampler, g2u); float4 sD = Texture2DSample(X5SlB, X5SlBSampler, g2u);
float big = smoothstep(-0.02, 0.04, sC.r * 0.62 - sA.r); float gh = max(sA.r, sC.r * 0.62); float2 na = sA.gb * 2.0 - 1.0; float2 nc = sC.gb * 2.0 - 1.0; float2 gn = lerp(float2(na.x * 0.891 + na.y * 0.454, na.y * 0.891 - na.x * 0.454), float2(nc.x * 0.259 - nc.y * 0.966, nc.x * 0.966 + nc.y * 0.259), big);
float gid = lerp(sA.a, sC.a, big); float gao = lerp(sB.r, sD.r, big); float ged = lerp(sB.g, sD.g, big); float gfc = lerp(sB.b, sD.b, big);
// 濡れた膜の下 = 静かな深い色。割れ目 2 段（表・9 cm 下 = 視差）・中心 4.5 m = 放射の割れ目
float2 pv = v.xy / max(v.z, 0.20) * 0.62; float2 ut = float2(pc.x * 0.9239 - pc.y * 0.3827, pc.x * 0.3827 + pc.y * 0.9239) / 640.0; float2 pr = float2(pv.x * 0.9239 - pv.y * 0.3827, pv.x * 0.3827 + pv.y * 0.9239) / 640.0;
float2 uc = pc / 900.0 + 0.5; float cm = smoothstep(0.50, 0.40, length(uc - 0.5)); float4 k0 = Texture2DSample(X5Crk, X5CrkSampler, ut); float4 k1 = Texture2DSample(X5Crk, X5CrkSampler, ut * 1.35 + 0.31 - pr * 12.0);
float4 c0 = Texture2DSample(X5Ctr, X5CtrSampler, uc); k0 = lerp(k0, c0, cm); float4 nz = Texture2DSample(Noise, NoiseSampler, pc / 760.0); float4 nz2 = Texture2DSample(Noise, NoiseSampler, pc.yx / 170.0 + 0.37);
float edge5 = smoothstep(70.0, 6.0, bd); float arm = saturate(mb.a * 0.94 + 0.09 + 0.52 * (nz.b - 0.5) + 0.26 * (nz2.r - 0.5) + 0.7 * edge5); float wet5 = 1.0 - smoothstep(0.22, 0.80, arm); arm = saturate(0.76 + 0.24 * arm + 0.22 * (nz.b - 0.5) + 0.12 * (nz2.r - 0.5)); float pw5 = smoothstep(0.44, 0.66, wet5 * 0.80 + 0.55 * (nz.r - 0.5) + 0.18 * (nz2.r - 0.5)) * (1.0 - edge5); float lv = lerp(lerp(0.80, 0.02, smoothstep(0.22, 0.86, arm)), 0.60, pw5); float gv = smoothstep(lv - 0.02, lv + 0.05, gh); float dep = saturate((lv - gh) * 1.7); float wr5 = pw5 * smoothstep(0.30, 0.0, gh - lv) * gv;
float ck = k0.r * (1.0 - gv); float sh_ = saturate(k0.g * 0.50 + k1.g * 0.55 + k1.r * 0.25); float frost = saturate(gv * (0.30 + 0.85 * gid) * (0.62 + 0.38 * gh));
float kf = lerp(0.50, 0.90, sqrt(dep)) + 0.08 * (nz.r - 0.5); kf = lerp(kf, 0.36, sh_ * 0.40 * (1.0 - gv)); float rd6 = saturate((t0.r - t0.b) * 1.5); kf = lerp(kf, saturate((kf - 0.50) * 0.85 + 0.46), rd6); kf = saturate(lerp(kf, lerp(0.06, 0.16, rd6), saturate(ck * lerp(0.90, 0.55, rd6))));                                            // 膜: 浅い所ほど明るい
float kg = lerp(0.86, 0.07, saturate(0.06 + 0.62 * gid * gid + 0.55 * saturate(gh * 2.2) + 0.40 * ged - 0.34 * (1.0 - gao))); kg = saturate(lerp(kg - 0.05, kg * 0.62 + 0.34, wet5) + 0.22 * wr5);                                                              // 粒: 澄んだ物（濃い）〜 霜の白
float sh5 = 1.0 - smoothstep(0.02, 0.42, lv - gh); kf = lerp(kf, saturate(kg * 0.62 + lerp(0.26, 0.20, rd6)), 0.80 * sh5 * (0.4 + 0.6 * gao)); float kd = lerp(kf, kg, gv); fro5 = saturate(1.0 - kd * 1.6); base = IC.dye(tm, saturate(kd * KD * 1.12)); base *= lerp(1.0, 0.93 + 0.14 * gfc, gv); base = lerp(base, base * float3(0.90, 1.0, lerp(1.20, 0.86, dn5)) + float3(0.0, 0.020, lerp(0.070, 0.022, dn5)), rd6 * (1.0 - gv)); float rd5 = saturate((t0.r - t0.b) * 1.5); base *= lerp(float3(1.0, 1.0, 1.0), float3(1.0, 1.01, 0.92), rd5);
float2 mn = ma.gb * 2.0 - 1.0; float2 dn = float2(nz2.r - 0.5, nz2.b - 0.5); float men = gv * (1.0 - gv) * 4.0; n = normalize(float3(mn * 1.1 + dn * 0.07 * (1.0 - gv) + gn * (0.95 * gv * (1.0 - 0.35 * wr5) + 0.10 * men) + (k0.g - k0.r) * 0.04 * (1.0 - gv), 1.0));
ao = lerp(1.0, saturate(0.16 + 0.84 * pow(gao, 1.8)), gv) * lerp(0.55, 1.0, mb.g); ro = lerp(0.045, lerp(lerp(0.26, 0.56, gid), lerp(0.08, 0.20, gid), max(wet5, wr5)), gv); ro = lerp(ro, 0.42, saturate(0.8 * ck));
float ndv = saturate(dot(n, v)); float wetF = pow(1.0 - ndv, 4.0); float3 sk5 = kl5 * lerp(float3(0.84, 0.88, 1.26), float3(0.98, 0.90, 1.02), rd5); em = sk5 * (lerp(0.42, 0.24, rd5) * wetF * (1.0 - gv) + 0.30 * men * wetF) + lerp(float3(0.34, 0.56, 1.0), float3(0.66, 0.46, 1.0), rd5) * ((1.0 - dn5) * GLU * 0.16 * smoothstep(0.30, 0.62, nz.g * 0.6 + nz2.b * 0.4) * (wetF * (1.0 - gv) + 0.5 * men * wetF));                                                             // 濡れた面の空の映り
em += t0 * lerp(t0, float3(1.0, 1.0, 1.0), 0.08) * (glow5 * KE * KU * lerp(0.50 + 0.30 * (1.0 - dep), 0.20 + 0.42 * (1.0 - gid) * (0.4 + 0.6 * ged), gv) * lerp(0.60 + 0.9 * k1.g + 0.5 * k1.r, 1.0, gv)) + (t0 * 0.6 + 0.4) * (glow5 * KE * KU * 0.55 * ck);
glint = gv * step(0.62, gfc) * (0.35 + 0.65 * gid); gdir = normalize(float3(gn * 0.95 + (float2(gfc, gid) - 0.5) * 0.25, 0.62));
float lip = smoothstep(9.0, 1.5, bd) * step(0.0, bd); base = lerp(base, IC.dye(tm, 0.10), lip * 0.45); ro = lerp(ro, 0.45, lip); mask = smoothstep(-fw * 0.6, fw * 0.6, bd); { float4 fm5 = FMAP5(pc); mask *= step(0.5 + 0.34 * (nz2.r - 0.5), fm5.g); }
// 凍る時刻 = 中心からの割合 + 板ごとのずれ（境が板の形に割れる）。霜が降りる → 透き通る
float rr = length(pc) / 1400.0; float pid = lerp(k0.a, mb.b, 0.5); float ang = atan2(pc.y, pc.x + (abs(pc.x) < 1e-3 ? 2e-3 : 0.0)); float sec = floor(ang * 5.4113 + F.vn(pc * 0.006) * 1.6); float sa = (sec + 0.5) / 5.4113; float2 sd = float2(cos(sa), sin(sa)); float2 lp5 = float2(dot(pc, sd), dot(pc, float2(-sd.y, sd.x)));
float ne = F.vn(float2(lp5.x * 0.0085 + sec * 7.31, lp5.y * 0.165)); float ne2 = F.vn(float2(lp5.x * 0.017 + sec * 3.7, lp5.y * 0.47 + 5.0)); float ndl5 = saturate(1.0 - abs(ne * 2.0 - 1.0)); float nd6 = saturate(1.0 - abs(ne2 * 2.0 - 1.0)); float nd5 = pow(ndl5, 3.2) * 0.62 + pow(nd6, 2.6) * 0.38;
float ton = X5.on(saturate(rr + (pid - 0.5) * 0.045)) + (0.50 - nd5) * 0.120; float ga = P0 - ton; float tip = saturate(ga / 0.075); mask *= step(F.h2(floor(pc * 0.62)) * 0.55 + 0.45 * (1.0 - nd5), tip * 1.02 - 0.01) * step(0.0, ga);
float grit = saturate(nz2.r * 0.55 + nz2.b * 0.35 + 0.55 * (nd5 - 0.38)); float frn = exp(-max(ga, 0.0) / 0.030); float frs = exp(-max(ga, 0.0) / 0.26); float frt = 1.0 - frs * 1.25; float fro = smoothstep(frt, frt + 0.30, grit) * step(0.02, frs);
base = lerp(base, IC.dye(tm, 0.08 + 0.30 * (1.0 - grit)), fro * 0.90); ro = lerp(ro, 0.62, fro); em *= 1.0 - 0.7 * fro; em += (t0 * 0.35 + 0.65) * glow5 * (frn * 1.10 * (0.35 + 0.65 * grit) + frs * 0.20 * saturate(ck + 0.4 * sh_));
// 終わり = 外から内へ: 板ごとに ひびが光り、欠けて抜ける
float go = P1 - X5.off(rr) - pid * 0.12; float eon = step(0.0, P1); float er = eon * saturate((go + 0.10) / 0.20); float hg5 = F.h2(floor(pc * 0.62) + 5.0); float hold = saturate((1.0 - saturate(k0.r * 1.6 + k0.g * 0.80)) * 0.26 + k0.a * 0.34 + hg5 * 0.36 + 0.02); mask *= 1.0 - eon * step(hold, er * 1.06 - 0.01) * step(0.001, er);
float pre = eon * smoothstep(-0.20, -0.02, go); float lipe = eon * step(0.001, er) * smoothstep(0.16, 0.0, hold - er * 1.06); em += (t0 * 0.6 + 0.4) * glow5 * (pre * 1.9 * saturate(ck + 0.5 * k1.r) + lipe * 0.6); base = lerp(base, IC.dye(tm, 0.12), saturate(lipe * 0.75 + pre * (0.20 + 0.55 * grit))); ro = lerp(ro, 0.6, pre * 0.6);"""
SLAB = """float3 nf = normalize(N); float3 v = normalize(V); float3 tm = Team3.rgb; float3 t0 = IC.tint(tm); float rnd = UV1.x; float an = UV1.y * 6.2831853; float u = saturate(UV2.x); float de = UV2.y; float fk = UV3.x; float fr = Vc.r; float th = Vc.g; float px = max(Pd * 0.0011, 0.05);
float top = step(fk, 0.5); float side = step(1.5, fk); float bev = saturate(1.0 - top - side); float2 ax = float2(cos(an), sin(an)); float2 ay = float2(-ax.y, ax.x); float2 q = Lp.xy - UV; float2 p = float2(dot(q, ax), dot(q, ay));      // 板の中の場所 cm（x = 先の向き）
float3 vc = float3(dot(v, Ox), dot(v, Oy), max(v.z, 0.22)); float2 pr = float2(dot(vc.xy, ax), dot(vc.xy, ay)) / vc.z * 0.62;                                                                                                   // 中の物の視差（1 cm の深さごとのずれ）
float2 ro2 = float2(rnd * 7.31, frac(rnd * 13.7) * 3.1);
float st = Texture2DSample(Noise, NoiseSampler, float2(p.x / 1150.0, p.y / 520.0) + ro2).b; float st2 = Texture2DSample(Noise, NoiseSampler, float2(p.x / 520.0, p.y / 120.0) + ro2.yx).r; float2 fc = Texture2DSample(X5Fct, X5FctSampler, p / 230.0 + ro2).rg - 0.5;   // 筆の筋（長い向き）・刻んだ面
float4 k1 = Texture2DSample(X5Crk, X5CrkSampler, (p - pr * 2.5) / 430.0 + ro2); float4 k2 = Texture2DSample(X5Crk, X5CrkSampler, (p - pr * 8.0) / 330.0 + ro2.yx + 0.37);                                                          // 中の割れ目 2 段
float sheet = saturate(k1.g * 0.60 + k1.r * 0.70) * lerp(0.35, 1.0, fr); float sheet2 = saturate(k2.g * 0.70 + k2.r * 0.25);
float Lc = max(UV3.y, 20.0); float ew = Lc * (0.020 + 0.115 * saturate(st * 1.5 - 0.25)); float clr = smoothstep(0.62, 0.22, rnd); float4 inn = Texture2DSample(X5Fct, X5FctSampler, (p - pr * 6.0 * top + float2(0.0, Lp.z * 1.7) * side) / 150.0 + ro2.yx * 1.7); float inb = smoothstep(0.10, 0.95, inn.a); float ef = exp(-de / ew) * top * smoothstep(-0.10, 0.45, u + 0.9 * (st2 - 0.5)); float fst = saturate(0.24 - 0.26 * clr + 0.26 * (u - 0.35) + 0.62 * (st - 0.5) + 0.30 * (st2 - 0.5) + 0.16 * ef + 0.20 * (fr - 0.5) + 0.34 * pow(1.0 - saturate(dot(nf, v)), 2.0));                                                                                                                    // 霜（先ほど多い・筋に沿う）
float ins = 1.0 - smoothstep(0.12, 0.75, fst); float kd = 0.60 - 0.52 * fst + 0.08 * (fr - 0.5) - 0.18 * sheet2; kd = lerp(kd, lerp(0.70, 0.06, inb), 0.62 * ins); kd = saturate(kd - 0.16 * inn.b * ins); kd = lerp(kd, 0.06, saturate(sheet * 0.95)); kd = lerp(kd, lerp(0.10, 0.44, fr) - 0.24 * (st2 - 0.5) - 0.30 * sheet, bev); kd = lerp(kd, 0.56 - 0.30 * th - 0.34 * sheet + 0.44 * (st2 - 0.5) + 0.16 * (fr - 0.5) - 0.30 * inb, side); kd = saturate(kd); fro5 = saturate(1.0 - kd * 1.6);
float rr = length(UV) / 1400.0; float a5 = P0 - X5.on(rr) - 0.07; float newb = exp(-max(a5, 0.0) / 0.34); kd *= lerp(1.0, 0.52, newb * (0.6 + 0.4 * st));
base = IC.dye(tm, saturate(kd * KD)); float ln = top * (1.0 - smoothstep(px * 0.6 + 0.15, px * 1.6 + 0.5, de)) * smoothstep(0.46, 0.66, st2 + 0.12 * u); base = lerp(base, float3(0.90, 0.96, 1.0), ln * 0.45);
n = normalize(nf + (Ox * (ax.x * fc.x + ay.x * fc.y) + Oy * (ax.y * fc.x + ay.y * fc.y)) * (0.26 * top + 0.12 * bev));
ao = lerp(1.0, lerp(0.55, 1.0, smoothstep(0.0, 0.32, u)), top) * lerp(0.42 + 0.58 * th, 1.0, top); ro = lerp(0.13, 0.55, saturate(fst + 0.5 * sheet)); ro = lerp(ro, 0.42, bev);
em = t0 * lerp(t0, float3(1.0, 1.0, 1.0), 0.12) * (glow5 * KE) * (top * (0.16 + 0.30 * sheet2) * (1.0 - 0.75 * fst) + side * KU * (0.52 - 0.30 * th + 0.40 * sheet + 0.50 * inb * inb) + bev * (0.22 + 0.34 * (1.0 - dn5)) + top * ins * (0.45 * inb * inb * inb + 0.28 * inn.b)) + (t0 * 0.45 + 0.55) * (glow5 * KE * 0.32 * ln);
em += (t0 * 0.60 + 0.40) * glow5 * exp(-max(a5, 0.0) / 0.07) * step(0.0, a5) * (0.35 + 0.9 * st) + t0 * lerp(t0, float3(1.0, 1.0, 1.0), 0.25) * (glow5 * newb * step(0.0, a5) * (0.30 + 0.60 * inb * inb + 0.35 * side));
float go = P1 - X5.off(rr) - 0.10 * rnd; float eon = step(0.0, P1); em += (t0 * 0.55 + 0.45) * (glow5 * eon * smoothstep(-0.24, -0.02, go) * (2.2 * k1.r + 0.8 * k1.g + 0.7 * ln + 0.10));
glint = step(0.55, F.h2(floor(p * 0.42) + rnd)) * top * fst; gdir = normalize(float3(F.h2(floor(p * 0.42) + rnd) - 0.5, F.h2(floor(p * 0.42) + 7.0 + rnd) - 0.5, 0.75));"""
SLAB_WPO = """float4 fm5 = FMAP5(UV); float rnd = round(UV1.x * 1000.0) / 1000.0; float an = UV1.y * 6.2831853; float rr = length(UV) / 1400.0; float u = saturate(UV2.x); float3 dir = float3(cos(an), sin(an), 0.0); float nr = step(0.004, Vc.a); float te = 1.2 + 0.4 * Vc.a;
float a = P0 - X5.on(rr) - 0.06 - 0.06 * rnd; if (fm5.g < 0.5 || a <= 0.0 || (P1 > 0.0 && P1 - X5.off(rr) - 0.10 * rnd > 0.24)) return float3(UV - Lp.xy, -90.0);
float s = 1.0 - X5.eo(a / 0.22); float s2 = nr * (1.0 - X5.eo((P0 - te) / 0.15)); float d = P1 - X5.off(rr) - 0.10 * rnd; float ge = P1 < 0.0 ? 0.0 : X5.ei(d / 0.20);
return -dir * (38.0 * s + 14.0 * s2) - float3(0.0, 0.0, (22.0 + 26.0 * u) * s + (5.0 + 15.0 * u) * s2 + (26.0 + 22.0 * (1.0 - u)) * ge) + float3(0.0, 0.0, fm5.r);"""
CHUNK = """float3 nf = normalize(N); float3 nl = Vc.rgb * 2.0 - 1.0; float3 ns = normalize(normalize(Ox) * nl.x + normalize(Oy) * nl.y + float3(0.0, 0.0, 1.0) * nl.z + 1e-4); float3 v = normalize(V); float3 tm = Team3.rgb;
float de = UV2.x; float size = UV2.y; float rnd = UV1.y; float fr = UV3.x; float px = max(Pd * 0.0011, 0.05);
float bev = (1.0 - smoothstep(0.0, max(size * 0.060, px * 1.2), de)) * step(8.0, size); n = normalize(lerp(nf, ns, max(0.20, bev * 0.85)));
float3 rel = Lp; float g1 = F.vn(rel.xy * 0.11 + rel.z * 0.07 + rnd * 31.0); float g2 = F.vn(rel.xy * 0.45 + rel.z * 0.30 + rnd * 17.0);
float hz = saturate(Lp.z / 18.0); float up = saturate(nf.z);
// 4 個に 1 個 = 霜の白・ほかは しみた色（下ほど濃い）
float a5 = P0 - X5.on(length(UV) / 1400.0) - 0.11; float newb = exp(-max(a5, 0.0) / 0.42); float ty = frac(rnd * 7.93 + 0.13); float clr = smoothstep(0.50, 0.30, ty); float wht = smoothstep(0.86, 0.95, ty); float3 vl = normalize(float3(dot(v, normalize(Ox)), dot(v, normalize(Oy)), v.z)); float3 rt = normalize(cross(float3(0.0, 0.0, 1.0), vl) + float3(1e-4, 0.0, 0.0)); float3 uv5 = cross(vl, rt); float3 rc = Lp - float3(UV, UV1.x); float isz = max(size, 4.0) * 5.2;
float4 inn = Texture2DSampleLevel(X5Fct, X5FctSampler, (float2(dot(rc, rt), dot(rc, uv5)) + float2(dot(nl, rt), dot(nl, uv5)) * size * 0.55) / isz + float2(rnd * 7.31, rnd * 3.77), log2(max(Pd * 1.02 / isz, 1.0)));
float frost = saturate(0.04 + 0.20 * hz + 0.24 * up * up + 0.40 * (g1 - 0.5) + 0.22 * (g2 - 0.5) + 0.46 * wht - 0.20 * clr); float ins = 1.0 - smoothstep(0.10, 0.70, frost); float inb = smoothstep(0.10, 0.95, inn.a);
float ndv5 = saturate(dot(n, v)); float kd = saturate(0.54 - 0.46 * frost + 0.07 * (fr - 0.5) + 0.16 * (ndv5 * ndv5 - 0.5)); kd = lerp(kd, lerp(0.70, 0.05, inb), 0.62 * ins); kd = saturate(kd - 0.12 * inn.b * ins); kd = lerp(kd, kd * 0.74 + 0.10, newb); fro5 = saturate(1.0 - kd * 1.6);
base = IC.dye(tm, saturate(kd * KD)) * (0.93 + 0.07 * fr); ao = saturate(0.20 + 0.95 * saturate(Lp.z / 7.0)); ro = lerp(0.14, 0.60, frost);
base = lerp(base, float3(0.86, 0.93, 0.98), bev * (0.10 + 0.16 * clr) * ao * smoothstep(0.35, 0.65, g2));
float3 t0 = IC.tint(tm); float thin = pow(1.0 - saturate(dot(n, v)), 2.0);
em = t0 * lerp(t0, float3(1.0, 1.0, 1.0), 0.12) * (glow5 * KE * (0.12 + 0.26 * clr + (0.26 + 0.40 * clr) * thin) * (1.0 - 0.55 * frost)) * lerp(0.45, 1.0, ao) + (t0 * 0.55 + 0.45) * (glow5 * KE * ins * (0.60 * inb * inb * inb + 0.12 * inn.b)) * lerp(0.35, 1.0, ao) + t0 * lerp(t0, float3(1.0, 1.0, 1.0), 0.30) * (glow5 * newb * step(0.0, a5) * (0.16 + 0.90 * thin + 0.95 * inb * inb)); em += (t0 * 0.45 + 0.55) * (glow5 * KE * bev * (0.06 + 0.40 * (1.0 - dn5)) * lerp(0.4, 1.0, ao)); mask = 1.0; glint = step(0.5, F.h2(floor(rel.xy * 0.45) + rnd)) * frost; gdir = normalize(float3(F.h2(floor(rel.xy * 0.45) + rnd) - 0.5, F.h2(floor(rel.xy * 0.45) + 7.0 + rnd) - 0.5, 0.75));"""
CHUNK_WPO = """float3 c = float3(UV.x, UV.y, UV1.x); float4 fm5 = FMAP5(c.xy); if (fm5.g < 0.5) return float3(c.xy, -60.0) - Lp; float rnd = round(UV1.y * 1000.0) / 1000.0; float kind = floor(UV3.y + 0.0005); float an = frac(UV3.y + 0.0005) / 0.95 * 6.2831853; float rr = length(c.xy) / 1400.0; float te = 1.2 + 0.4 * Vc.a;
float a = P0 - X5.on(rr) - 0.075 - 0.05 * rnd; float gs = X5.eo(a / 0.15); float v0 = lerp(30.0, 110.0, rnd * rnd); float g = 1600.0; float hop = a > 0.0 ? max(v0 * a - 0.5 * g * a * a, 0.0) : 0.0;
float3 sh = 0.0; if (kind > 1.5 && kind < 2.5) { float b = P0 - te - 0.02 * rnd; float v1 = lerp(130.0, 330.0, frac(rnd * 7.31)); float u = saturate(b / 0.34); sh = -float3(cos(an), sin(an), 0.0) * (lerp(8.0, 26.0, frac(rnd * 3.7)) * (1.0 - X5.eo(u))); hop += b > 0.0 ? max(v1 * b - 0.5 * g * b * b, 0.0) : 0.0; }
float d = P1 - X5.off(rr) - 0.10 * rnd; float ge = P1 < 0.0 ? 1.0 : 1.0 - X5.ei(d / 0.17); hop += P1 < 0.0 ? 0.0 : max(110.0 * d - 0.5 * g * d * d, 0.0) * step(0.0, d);
float k = gs * saturate(ge); return (c - Lp) * (1.0 - k) + sh + float3(0.0, 0.0, hop - (1.0 - k) * 4.0 + fm5.r);"""
# 場で遅い機体の霜（船体の形の網 X5Rime_0〜4）: 種類 4 = 船体の面に広がる霜の膜 / 5 = 房の氷 / 6 = はがれて流れる欠片。P0 遅くなってからの秒・P1 解けてからの秒（−1）・P2 噛む光 0〜1・P3 氷の大きさの倍率（遠いほど大）・Sc 船体の倍率・Vel 船体の向きで見た速さ m/s
RIME_WPO = """float kd = floor(UV3.y + 0.0005); float3 nl = normalize(Vc.rgb * 2.0 - 1.0 + 1e-4); float iq = 1.0 / max(Sc, 0.1); float3 np = Lp;
if (kd < 4.5) { float a = P0 - UV1.y; np = Lp + nl * (iq * 0.5 * X5.eo(a / 0.60) * saturate(1.15 - UV2.x)); }
else { float3 c = float3(UV.x, UV.y, UV1.x); float rnd = round(UV1.y * 1000.0) / 1000.0; float d = P1 - 0.14 * rnd;
 if (kd < 5.5) { float ts = frac(UV3.y + 0.0005) * 0.5; float a = P0 - ts - 0.07 - 0.12 * rnd; float k = X5.eo(a / 0.17) * P3; float3 q = (Lp - c) * k;
  if (P1 >= 0.0 && d > 0.0) { float an = d * (5.0 + 9.0 * rnd); float s5 = sin(an); float c5 = cos(an); q = float3(q.x * c5 - q.z * s5, q.y, q.x * s5 + q.z * c5) * (1.0 - X5.ei(d / 0.44)); float2 o = c.xy / max(length(c.xy), 1.0); q += float3(o * (90.0 + 90.0 * rnd) * d, (70.0 + 80.0 * rnd) * d - 520.0 * d * d) * iq; }
  np = c + q; }
 else { float lf = 1.0 / (1.5 + 0.8 * rnd); float ph = frac(max(P0 - 0.3, 0.0) / lf + rnd * 7.13); float ag = ph * lf; float wv = 6.2831853 * (rnd * 3.7 + ph * 0.7); float sz = sin(3.14159 * ph) * step(0.3, P0) * (P1 < 0.0 ? 1.0 : saturate(1.0 - P1 / 0.25)) * P3;
  np = c + (Lp - c) * sz + (float3(cos(wv), sin(wv), 0.0) * 9.0 * ph + float3(0.0, 0.0, 26.0 * ph - 46.0 * ph * ph) - Vel.xyz * (100.0 * 0.40 * ag)) * iq; } }
return np - Lp;"""
FRST = """float3 v = normalize(V); float3 tm = Team3.rgb; float3 white = float3(0.90, 0.96, 1.0); float3 blu = float3(0.42, 0.70, 1.0); float3 sun = normalize(SunD.xyz); float3 nl = normalize(Vc.rgb * 2.0 - 1.0 + 1e-4); float3 q5 = float3(UV, UV1.x); float3 w5 = pow(abs(nl), 5.0); w5 /= max(w5.x + w5.y + w5.z, 1e-4); float3 sg = float3(nl.x < 0.0 ? 0.31 : 0.0, nl.y < 0.0 ? 0.47 : 0.0, 0.0); float nk5 = 0.68 * smoothstep(0.30, 0.62, 0.20 * GLU / max(glow5, 1e-4));
float4 a1 = Texture2DSample(X5Frs, X5FrsSampler, q5.xy / 170.0); float4 a2 = Texture2DSample(X5Frs, X5FrsSampler, q5.yz / 170.0 + 0.37 + sg.x); float4 a3 = Texture2DSample(X5Frs, X5FrsSampler, q5.xz / 170.0 + 0.71 + sg.y); float4 f5 = a1 * w5.z + a2 * w5.x + a3 * w5.y; float h = saturate(f5.r * 1.15); float2 g1 = a1.ba - 0.5; float2 g2 = a2.ba - 0.5; float2 g3 = a3.ba - 0.5; float3 gl = float3(g1.y, g1.x, 0.0) * w5.z + float3(0.0, g2.y, g2.x) * w5.x + float3(g3.y, 0.0, g3.x) * w5.y;
float3 np = normalize(nl - gl * 2.4); float3 n = normalize(normalize(Ox) * np.x + normalize(Oy) * np.y + float3(0.0, 0.0, 1.0) * np.z + 1e-4); float3 ns = normalize(normalize(Ox) * nl.x + normalize(Oy) * nl.y + float3(0.0, 0.0, 1.0) * nl.z + 1e-4);
float ag = P0 - UV1.y; float g5 = 1.0 - pow(1.0 - saturate(ag / 0.62), 3.0); float m5 = P1 < 0.0 ? 0.0 : pow(saturate(P1 / 0.46), 2.0); float cov = ((0.94 - 0.92 * UV2.x) + 0.50 * UV3.x * saturate(1.30 - UV2.x) + 0.10 * (UV2.y - 0.45)) * g5 - m5 * 1.55; float d5 = cov - f5.g; float a5 = smoothstep(0.0, 0.10, d5) * step(0.001, g5); float th = smoothstep(0.04, 0.62, d5);
float ndl = saturate(dot(n, sun)); float cosv = saturate(dot(ns, v)); float Fr = pow(1.0 - cosv, 4.0); float3 amb = SkyC.rgb * 0.80 + SunC.rgb * 0.22; float up = 0.5 + 0.5 * n.z;
float3 snow = lerp(blu, white, saturate(0.36 + 0.64 * h + 0.30 * (up - 0.6))) * (amb * (0.24 + 0.70 * h) * (0.68 + 0.36 * up) + SunC.rgb * (ndl * 0.36 * (0.30 + 0.70 * h))); float3 glaze = lerp(blu, white, 0.18) * (amb * 0.52 + SunC.rgb * (ndl * 0.22)); float3 acc = lerp(glaze, snow, saturate(th * 0.8 + h * 0.45));
acc += lerp(blu, white, 0.35 + 0.5 * h) * (glow5 * nk5 * (0.34 + 1.75 * h * h)); acc += (SkyC.rgb + glow5 * nk5) * (Fr * 0.55);
float2 q2 = w5.z > max(w5.x, w5.y) ? q5.xy : (w5.x > w5.y ? q5.yz : q5.xz); float2 c5 = floor(q2 * 1.7); float3 rv = float3(F.h2(c5), F.h2(c5 + 7.3), F.h2(c5 + 13.9)) - 0.5; float gs = pow(saturate(dot(reflect(-v, normalize(ns + rv * 1.15)), sun)), 90.0) * step(0.62, F.h2(c5 + 3.1)) * th; acc += (white * min(dot(SunC.rgb, 0.3333) * 3.2, 2.6) + white * (glow5 * nk5 * 2.0)) * gs;
float fr5 = exp(-abs(d5) / 0.045) * saturate(1.0 - ag / 0.75) * step(0.001, g5) * (P1 < 0.0 ? 1.0 : 0.0); acc += (blu * 0.5 + 0.5) * min(glow5 * 1.6, GLU) * (fr5 * 0.9 + P2 * (0.18 + 0.85 * h));
float al = saturate(a5 * lerp(0.16, 0.92, smoothstep(0.22, 0.72, h + 0.25 * th)) + fr5 * 0.35); al *= 1.0 - 0.35 * smoothstep(0.85, 1.25, UV2.x); return float4(acc * lerp(float3(1.0, 1.0, 1.0), float3(0.80, 0.95, 1.24), nk5 / 0.68), al);"""
RIME = """float3 v = normalize(V); float3 white = float3(0.92, 0.97, 1.0); float3 blu = float3(0.36, 0.66, 1.0); float3 sun = normalize(SunD.xyz); float kd = floor(UV3.y + 0.0005); float rnd = round(UV1.y * 1000.0) / 1000.0; float size = max(UV2.y, 1.0); float de = UV2.x; float fr = UV3.x; float px = max(Pd * 0.00075, 0.03); float nk5 = 0.68 * smoothstep(0.30, 0.62, 0.20 * GLU / max(glow5, 1e-4));
float3 n = normalize(cross(ddx(Wp), ddy(Wp))); n = dot(n, v) < 0.0 ? -n : n; float ndl = saturate(dot(n, sun)); float cosv = saturate(dot(n, v)); float Fr = 0.05 + 0.95 * pow(1.0 - cosv, 5.0); float3 amb = SkyC.rgb * 0.80 + SunC.rgb * 0.22; float3 rel = (Lp - float3(UV, UV1.x)) * Sc; float al5 = kd < 5.5 ? saturate(length(rel) / size) : 0.6;
float s5 = saturate(0.36 + 0.42 * dot(n, normalize(sun * 0.8 + float3(0.0, 0.0, 0.6))) + 0.50 * (fr - 0.5) + 0.22 * (al5 - 0.4)); float3 cD = blu * lerp(blu, white, 0.10) * (amb * 0.52); float3 cM = lerp(blu, white, 0.30) * (amb * 0.80 + SunC.rgb * (ndl * 0.24)); float3 cL = white * (amb * 0.92 + SunC.rgb * (ndl * 0.46)); float3 acc = s5 < 0.5 ? lerp(cD, cM, smoothstep(0.04, 0.50, s5)) : lerp(cM, cL, smoothstep(0.50, 0.96, s5));
acc += lerp(blu, white, 0.25 + 0.5 * s5) * (glow5 * nk5 * (0.40 + 2.2 * s5 * s5)); float fz = smoothstep(0.42, 0.04, al5); acc = lerp(acc, white * (amb * 0.86 + SunC.rgb * (ndl * 0.40) + glow5 * nk5 * 1.05), fz * 0.50);
float ln = 1.0 - smoothstep(max(px * 0.4, size * 0.010), max(px * 1.3, size * 0.030), de); acc += white * (amb * 0.75 + SunC.rgb * 0.24 + glow5 * nk5 * 0.8) * (ln * (0.25 + 0.45 * rnd)); float gt = pow(saturate(dot(reflect(-v, n), sun)), 36.0); acc += white * SunC.rgb * min(gt * 2.6, 1.2) + SkyC.rgb * (Fr * 0.9);
acc += (blu * 0.45 + 0.55) * min(glow5, GLU) * (P2 * (0.35 + 1.0 * al5)); return float4(acc * lerp(float3(1.0, 1.0, 1.0), float3(0.80, 0.95, 1.24), nk5 / 0.68), 1.0);"""
SPIKE = """int si = (int)floor(UV.x); float4 S0 = SPS[si]; float4 A0 = SPA[si];
float3 ax = float3(A0.xy, sqrt(max(1.0 - dot(A0.xy, A0.xy), 0.01))); float r = S0.z; float L = S0.w; float te = A0.z; float rs = A0.w; float seed = rs * 91.0;
float3 p = Lp - float3(S0.xy, 0.0); float cy = cos(P3); float sy = sin(P3); float3 dw = -normalize(V); float3 d = float3(dw.x * cy + dw.y * sy, dw.y * cy - dw.x * sy, dw.z);
float3 sunw = normalize(SunD.xyz); float3 tm = Team3.rgb; float3 white = float3(0.86, 0.95, 1.0);
float3 gnd = (white * 0.45 + IC.dye(tm, 0.7) * 0.55) * (SkyC.rgb * 0.75 + SunC.rgb * 0.30);
float d1 = 1e9; float d2 = 1e9; int j1 = 0; int j2 = 0; float4 PQ[14];
{ [loop] for (int i = 0; i < 14; i++) { float4 q = SPP[si * 14 + i]; PQ[i] = q; float e = abs(q.w - dot(q.xyz, p)); if (e < d1) { d2 = d1; j2 = j1; d1 = e; j1 = i; } else if (e < d2) { d2 = e; j2 = i; } } }
float3 n0 = PQ[j1].xyz; float dh = saturate(dot(p, ax) / L);
float px = Pd * 0.00075; float bw = clamp(r * 0.035, px * 1.2, r * 0.12); float wb = saturate(1.0 - d2 / bw); float3 n = normalize(n0 + PQ[j2].xyz * (wb * 0.75));
// 面の細かい起伏（鏡のように平らにしない）
float g1 = SP.vn3(p * 0.045 + seed) - 0.5; float g2 = SP.vn3(p * 0.045 + seed + 31.7) - 0.5; float3 t1 = normalize(cross(n0, float3(0.31, 0.17, 0.93))); float3 t2 = cross(n0, t1); n = normalize(n + (t1 * g1 + t2 * g2) * 0.13);
{ float ha = dot(p, ax); float st = SP.vn3(float3(ha * 0.55, seed, j1 * 3.7)) + 0.5 * SP.vn3(float3(ha * 1.7, seed + 9.0, j1 * 1.9)) - 0.75; n = normalize(n + ax * (st * 0.050 * saturate(1.6 - Pd / 900.0) * smoothstep(0.38, 0.70, SP.vn3(p * 0.018 + seed * 1.3)))); }
float cosv = saturate(-dot(d, n)); float F0 = 0.05; float Fr = F0 + (1.0 - F0) * pow(1.0 - cosv, 5.0); float Frs = 0.10 + 0.90 * pow(1.0 - cosv, 4.0);
float3 rl = d + 2.0 * cosv * n; float3 rw = float3(rl.x * cy - rl.y * sy, rl.x * sy + rl.y * cy, rl.z);
float3 col = SP.env(rw, sunw, SunC.rgb, SkyC.rgb, gnd) * Frs * KR;
float3 T = refract(d, n, 1.0 / 1.42); float3 thr = (1.0 - Fr).xxx; float3 acc = 0.0; float3 Pc = p - 0.05 * n0;
float3 t0 = IC.tint(tm); float3 ab = (1.0 - t0) * (1.9 * KA5) + 0.06; float3 amb = SkyC.rgb * 0.75 + SunC.rgb * 0.22; float alive = 1.0; float nk5 = 0.68 * smoothstep(0.30, 0.62, 0.20 * GLU / max(glow5, 1e-4)); float fs5 = 1.0; float fb5 = 0.0;
[loop] for (int b = 0; b < 3; b++)
{
 if (alive > 0.5)
 {
  float tt = 1e9; int jj = 0;
  [loop] for (int k = 0; k < 14; k++) { float dn = dot(T, PQ[k].xyz); if (dn > 1e-5) { float q = (PQ[k].w - dot(Pc, PQ[k].xyz)) / dn; if (q < tt) { tt = q; jj = k; } } }
  tt = clamp(tt, 0.0, 900.0); float tn = tt / r; float3 Pm = Pc + T * (tt * 0.5); float zm = saturate(dot(Pm, ax) / L);
  acc += thr * (t0 * lerp(t0, float3(1.0, 1.0, 1.0), 0.22)) * amb * (KG * (0.45 + 0.75 * zm) * (1.0 - exp(-0.62 * tn)));                                         // 体の中で散った光
  // 根元の乳白（上の境は雲で乱れる）+ 中を走る薄い膜（細いひだ）
  float cl = SP.vn3(Pm / r * 1.6 + seed); float rd = SP.vn3(Pm / r * 3.1 + float3(cl * 2.2, seed, cl * 1.7)); rd = pow(saturate(1.0 - abs(rd * 2.0 - 1.0)), 7.0);
  float milk = saturate(0.50 - zm * 4.6 + (cl - 0.5) * 1.1) * 1.05 + rd * 0.16 * saturate(1.0 - zm * 1.4);
  float am = 1.0 - exp(-milk * tn * 0.8); acc += thr * lerp(white, IC.dye(tm, 0.52), 0.66) * amb * (am * 0.80); thr *= 1.0 - am;
  // 割れ目の面 2 枚（中で光る膜）
  if (b < 2) { for (int c = 0; c < 2; c++) {
    float3 vn = normalize(float3(sin(seed * 1.7 + c * 2.6), cos(seed * 0.9 + c * 1.9), 0.55 * sin(seed + c * 3.0))); float dn2 = dot(T, vn); float tv = (dot(ax * (L * (0.26 + 0.27 * c + 0.1 * rs)), vn) - dot(Pc, vn)) / (abs(dn2) > 1e-4 ? dn2 : 1e-4);
    if (tv > 0.0 && tv < tt) { float3 q = Pc + T * tv; float3 cu = normalize(cross(vn, ax) + ax * (0.35 - 0.7 * c)); float3 cw = cross(vn, cu); float3 q0 = q - ax * (L * (0.30 + 0.30 * c)); float fu = dot(q0, cu) / r + 0.42; float fw_ = dot(q0, cw) / r; fu -= 0.22 * sin(fw_ * 1.7 + seed * 3.0) + 0.05 * sin(fw_ * 7.0 + seed);
      float mk = smoothstep(0.0, 0.035, fu) * exp(-max(fu, 0.0) * 2.3) * (0.30 + 0.70 * SP.vn3(float3(fw_ * 11.0, fu * 1.1, seed + c * 7.0))) * smoothstep(1.7, 0.9, abs(fw_)); float3 rv = T - 2.0 * dn2 * vn; float3 rvw = float3(rv.x * cy - rv.y * sy, rv.x * sy + rv.y * cy, rv.z);
      acc += thr * (SP.env(rvw, sunw, SunC.rgb, SkyC.rgb, gnd) * 0.30 + amb * 0.25) * mk; thr *= 1.0 - 0.45 * mk; } } }
  thr *= exp(-ab * tn);
  float3 nr = PQ[jj].xyz; float ci = saturate(dot(T, nr)); float s2 = 1.42 * 1.42 * (1.0 - ci * ci); float Fi = 1.0;
  if (s2 < 1.0) { float ct = sqrt(1.0 - s2); float q1 = (1.42 * ci - ct) / (1.42 * ci + ct); float q2 = (ci - 1.42 * ct) / (ci + 1.42 * ct); Fi = 0.5 * (q1 * q1 + q2 * q2);
    float3 o = normalize(1.42 * T + (ct - 1.42 * ci) * nr); float3 ow = float3(o.x * cy - o.y * sy, o.x * sy + o.y * cy, o.z); acc += thr * (1.0 - Fi) * SP.env(ow, sunw, SunC.rgb, SkyC.rgb, gnd); }
  Pc = Pc + T * tt - nr * 0.05; thr *= Fi; T = normalize(T - 2.0 * ci * nr); if (max(thr.r, max(thr.g, thr.b)) < 0.02) { alive = 0.0; }
 }
}
acc += thr * t0 * amb * (0.10 + 0.40 * KG);
// 芯の光 = 屈折した道が杭の軸のそばを通るほど明るい（見る向きで動く）
{ float3 T0 = refract(d, n, 1.0 / 1.42); float3 cn = cross(T0, ax); float cd = abs(dot(p, cn)) / max(length(cn), 0.05); float cr = exp(-pow(cd / (r * 0.26), 2.0)) * (0.35 + 0.65 * smoothstep(0.0, 0.25, dh)) * (1.0 - 0.6 * smoothstep(0.7, 1.0, dh)); acc += (t0 * 0.9 + 0.10) * cr * (0.10 + 0.10 * SkyC.b) * smoothstep(0.75, 0.10, dh); acc += (lerp(t0, float3(1.0, 0.20, 0.32), 0.62 * saturate((t0.r - t0.b) * 1.5)) * 0.94 + 0.06) * (glow5 * nk5) * (0.34 + 0.95 * smoothstep(0.95, 0.05, dh) + 1.60 * cr * smoothstep(1.0, 0.15, dh)); }
{ float3 nf3 = float3(n0.x * cy - n0.y * sy, n0.x * sy + n0.y * cy, n0.z); float fj = frac(sin(j1 * 12.9 + seed) * 437.6); float fs = 0.34 + 1.00 * saturate(dot(nf3, sunw) * 0.70 + 0.22) + 0.42 * smoothstep(0.10, 0.85, nf3.z) + 0.34 * (fj - 0.5); fs *= 0.80 + 0.40 * saturate(dot(p, t1) / r * 0.7 + 0.5); { float3 T1 = refract(d, n0, 1.0 / 1.42); float3 pi5 = p + T1 * (r * 0.95); float sc5 = max(r * 4.4, 100.0); float4 ff = Texture2DSampleLevel(X5Fct, X5FctSampler, float2(dot(pi5, t1) * 1.25, dot(pi5, ax) * 0.62) / sc5 + float2(seed * 0.37, seed * 0.23 + j1 * 0.31), max(log2(max(Pd * 0.70 / sc5, 0.35)), 0.0) + 0.1); fs += lerp(0.62, 0.50, nk5 / 0.68) * (ff.a - 0.5) * KT; fb5 = ff.b * ff.b; acc += (t0 * 0.7 + 0.3) * (amb + glow5 * nk5) * (0.30 * fb5 * KT); } fs5 = clamp(fs, 0.16, 1.34); acc *= lerp(1.0, clamp(fs, lerp(0.16, 0.42, nk5 / 0.68), 1.34), KF); acc *= lerp(float3(1.0, 1.0, 1.0), t0 * 0.45 + float3(0.30, 0.22, 0.55), saturate(0.78 - fs) * 1.1); acc = max(lerp(dot(acc, float3(0.30, 0.50, 0.20)).xxx, acc, 1.22), 0.0); float dk = smoothstep(0.85, 0.05, dh + 0.10 * (fj - 0.5)); acc *= lerp(float3(1.0, 1.0, 1.0), lerp(t0, float3(0.6, 0.6, 0.6), 0.35), dk * lerp(0.62, 0.36, nk5 / 0.68)); acc = lerp(acc, dot(acc, float3(0.30, 0.45, 0.25)) * (t0 * 0.45 + 0.75), smoothstep(0.55, 1.05, dh) * 0.40 * (1.0 - 0.8 * nk5 / 0.68 * saturate((t0.r - t0.b) * 1.5))); }
{ float rk5 = saturate((t0.r - t0.b) * 1.5) * nk5 / 0.68; float i5 = acc.r / max(glow5, 1e-4); float3 rp5 = i5 < 1.0 ? lerp(float3(0.62, 0.012, 0.085), float3(1.0, 0.060, 0.215), smoothstep(0.10, 1.0, i5)) : lerp(float3(1.0, 0.060, 0.215), float3(1.06, 0.36, 0.56), smoothstep(1.0, 2.7, i5)); acc = lerp(acc, rp5 * acc.r, 0.88 * rk5); }   // 夜の赤 = 明るさで色が変わる紅（宝石の見え方）
col += acc;
// 面ごとの太陽の当たり（霜の付いた表面の薄い拡散）
float3 nw = float3(n.x * cy - n.y * sy, n.x * sy + n.y * cy, n.z); float ndl = saturate(dot(nw, sunw)); float eg = d2 / max(r, 1.0); float3 pa = float3(dot(p, t1) * 0.26, dot(p, t2) * 0.26, dot(p, ax) * 0.012); float nA = SP.vn3(pa + seed); float nB = SP.vn3(pa * float3(2.6, 2.6, 1.6) + seed * 1.7); float nC = SP.vn3(float3(dot(p, t1), dot(p, t2), dot(p, ax)) * 0.035 + seed * 2.3);
float hx = dot(p, ax) / (lerp(5.0, 14.0, saturate((L - 60.0) / 200.0)) + 0.18 * L * (0.15 + 0.85 * nC)); float stk = nA * 0.62 + nB * 0.38; float frE = exp(-eg * 15.0) * (0.45 + 0.55 * nA); float frB = saturate((1.0 - hx) * 1.25 - 0.95 * stk * smoothstep(0.0, 0.55, hx)); frB = frB * frB * (3.0 - 2.0 * frB);
float fz = saturate(frE * 0.32 + frB * 0.66 + 0.03);
col = lerp(col, lerp(white, t0 * 0.75 + 0.25, nk5 * 0.70) * (SunC.rgb * ndl * 0.85 + SkyC.rgb * (0.55 + 0.35 * nw.z) + glow5 * nk5 * 0.75), fz * 0.62);
// 稜線 = 面取りの向きが光を拾う所だけ細く光る（一様な白い線にしない）
float lw = clamp(r * 0.009, Pd * 0.00042, Pd * 0.00080); float edge = 1.0 - smoothstep(lw * 0.35, lw * 1.25, d2);
float3 be = normalize(n0 + PQ[j2].xyz); float3 bw_ = float3(be.x * cy - be.y * sy, be.x * sy + be.y * cy, be.z); float3 hv = normalize(normalize(V) + sunw); float cat = pow(saturate(dot(bw_, hv)), 6.0) * 1.5 + 0.60 * saturate(bw_.z) * smoothstep(0.42, 0.78, SP.vn3(p * 0.03 + seed * 3.0)) + 0.05 + 0.10 * dh;
col += (t0 * 0.25 + 0.75) * (SkyC.rgb * 0.95 + SunC.rgb * 0.55 + glow5 * nk5 * 1.1) * (edge * cat * 0.85);
{ float lt = P0 - te; float hd5 = lt / 0.17; float dt5 = hd5 - dh; float on5 = step(0.0, lt); float bd5 = exp(-pow(dt5 / 0.055, 2.0)) * on5 * exp(-lt * 1.5); float tl5 = step(0.0, dt5) * exp(-max(dt5, 0.0) * 3.2) * on5 * exp(-lt * 3.4); float tr = step(0.0, -lt) * smoothstep(0.35, 0.0, dh) * 0.35; float gb5 = min(glow5 * 2.6, GLU * 1.1);          // 飛び出し = 細い光の帯が根元から先へ駆け上がり、後ろは面ごとの調子で冷めていく
 col += (t0 * 0.35 + 0.65) * gb5 * (bd5 * (0.45 + 0.75 * fs5 + 1.2 * edge)) + (t0 * 0.85 + 0.15) * gb5 * (tl5 * (0.10 + 0.95 * fs5 * fs5 + 1.1 * fb5)) + (t0 * 0.55 + 0.45) * gb5 * (tr * 0.30); }
float al = lerp(0.84, 0.985, saturate(Fr * 2.0 + fz + edge + 0.6 * (1.0 - dh)));
// 後ろに機体が居る所だけ薄くする（H0〜H3 = 機体の場所と半径。画素より奥に在る物だけ・縁の線は残す）
float hol = 0.0; { float4 HH[4]; HH[0] = H0; HH[1] = H1; HH[2] = H2; HH[3] = H3; float3 vh = normalize(V); [loop] for (int h = 0; h < 4; h++) { float3 dq = HH[h].xyz - Wp; float zq = -dot(dq, vh); float3 pq = dq + vh * zq; pq.z *= 1.45; hol = max(hol, step(20.0, zq) * step(1.0, HH[h].w) * smoothstep(HH[h].w * 1.35, HH[h].w * 0.80, length(pq))); } }
al *= lerp(1.0, 0.22 + 0.45 * saturate(edge * cat + 0.5 * Fr), hol);
return float4(col, al);"""
SPIKE_WPO = """float2 b5 = SPS[(int)floor(UV.x + 0.0005)].xy; float4 fm5 = FMAP5(b5); float rb = (frac(UV.x) - 0.01) / 0.98; float3 ax = float3(UV1.x, UV1.y, sqrt(max(1.0 - dot(UV1, UV1), 0.01))); float L = UV2.x; float te = UV2.y; float rs = UV3.y; float tp = X5.on(rb) + 0.05;
float tip = 0.26 * X5.eo((P0 - tp) / 0.16); float wait_ = step(tp, P0) * step(P0, te); tip += wait_ * (0.010 * sin(P0 * 78.0 + rs * 40.0) + 0.012 * sin(P0 * 51.0 + rs * 23.0)) * saturate((P0 - tp) / 0.2);
float u = saturate((P0 - te) / 0.24); float bu = 1.0 - pow(1.0 - u, 4.0); float k = P0 < tp ? 0.0 : lerp(tip, 1.0, bu);
if (P1 >= 0.0 && P1 >= X5.off(rb) + 0.05 * rs) { return float3(b5, -60.0) - Lp; }   // 割れた瞬間 = 塊の網 X5Shd に替わる

if (fm5.g < 0.5 || k < 0.002) return float3(b5, -60.0) - Lp; return -ax * (L * (1.0 - k) * 1.05 + 4.0 * (1.0 - k)) + float3(0.0, 0.0, fm5.r);"""
WALL = """float kq5 = UV3.x; float cy5 = floor(kq5 * 0.5 + 0.1); float kind = kq5 - cy5 * 2.0; cy5 -= 150.0; float isf = step(0.9, kind); float isb = step(kind, 0.1); float isr = step(abs(kind - 0.75), 0.1); float isc = step(abs(kind - 0.30), 0.09); float isj = step(abs(kind - 0.35), 0.04); float isg = step(abs(kind - 0.5), 0.1);
float3 v = normalize(V); float3 ox = normalize(Ox); float3 ay = float3(-ox.y, ox.x, 0.0); float side = dot(ox, v); float nd = round(Vc.a * 4.0); float wy = Lp.y + (nd - 2.0) * 280.0; float z = Lp.z; float hf = Vc.g; float rnd = UV1.y; float rn2 = Vc.r; float px = max(Pd * 0.00075, 0.05);
float3 tm = Team3.rgb; float3 t0 = tm / max(max(tm.r, tm.g), max(tm.b, 0.001)); float3 white = float3(0.93, 0.97, 1.0); float3 sun = normalize(SunD.xyz); float3 gnd = (SkyC.rgb * 0.55 + SunC.rgb * 0.22) * lerp(white, t0, 0.35);
float3 amb = SkyC.rgb * 0.80 + SunC.rgb * 0.24; float lum = dot(amb, 0.3333); float glowK = lum * 0.72 + 0.20 * GLU;                       // 自分で光る量 = 場面の明るさに沿う（夜に昼の明るさで光らない・下限あり）
float nkW = 0.68 * smoothstep(0.30, 0.62, 0.20 * GLU / max(glowK, 1e-4)); float3 tS = t0 * lerp(t0, float3(1.0, 1.0, 1.0), 0.10);   // 暗い所ほど効く、チームの色の自分の光
float hz = hf * hf;
// ── 床: 壁の足元の明るい線 + 床へ落ちる光 + 磨かれた床に映る壁（面の明暗が縦に流れて映る・遠いほどぼける）
if (isg > 0.5) {
 float u = UV.x; float al = UV.y; float2 od = UV2.xy; float3 dO = ox * od.x + ay * od.y; float vz = max(v.z, 0.02); float vh = dot(v, dO); float hR = u * vz / max(abs(vh), 0.06); float flat5 = step(0.9, abs(od.x));
 float aR = al - flat5 * dot(v, ay) / max(abs(vh), 0.10) * u; float rs = Texture2DSampleLevel(Noise, NoiseSampler, float2(aR / 300.0, u / 2600.0), 1.0).b; float lr = 0.2 + hR * 0.007 + u * 0.0035; float4 rf = Texture2DSampleLevel(X5WlR, X5WlRSampler, float2((aR + 720.0) / 1440.0, 1.0 - hR / 520.0), lr);
 float refl = step(0.0, vh) * rf.b * smoothstep(558.0, 200.0, u) * (0.20 + 0.80 * pow(1.0 - saturate(v.z), 3.0)) * (0.72 + 0.28 * rs) * exp(-u / 520.0) * KM; float tone = rf.r; float yl5 = (nd - 2.5) * 280.0; float gL5 = step(0.9, EdgeL) * flat5; float gR5 = step(0.9, EdgeR) * flat5; float gb6 = lerp(1.0, smoothstep(0.0, 75.0, al - yl5), gL5) * lerp(1.0, smoothstep(0.0, 75.0, yl5 + 280.0 - al), gR5); refl *= lerp(1.0, smoothstep(-8.0, 30.0, aR - yl5), gL5) * lerp(1.0, smoothstep(-8.0, 30.0, yl5 + 280.0 - aR), gR5) * gb6;
 float core = 1.0 - smoothstep(max(px * 1.2, 1.6), max(px * 2.6, 4.2), abs(u - 3.0)); float pool = pow(saturate(1.0 - u / 230.0), 2.4);
 float3 cr = lerp(t0 * t0 * 0.50 + t0 * 0.05, lerp(t0, white, 0.10) * 0.92, smoothstep(0.05, 0.85, tone)) * amb * (1.0 - 0.3 * nkW) + tS * glowK * nkW * (0.25 + 1.9 * tone * tone) + lerp(t0, white, 0.60) * (0.62 * GLU + lum * 1.25) * (rf.g * 0.70); float3 cl = lerp(t0 * 1.5, lerp(t0, white, 0.40) * 2.4, saturate(core + pool * pool * 0.30)) * glowK * 1.25; float aL = saturate(core * 0.9 + pool * 0.30 * gb6); float aF = saturate(refl);
 float aT = aL + aF * (1.0 - aL); return float4((cl * aL + cr * aF * (1.0 - aL)) / max(aT, 1e-3), aT * lerp(0.30, 1.0, saturate(Phase)) * saturate(Grow * 2.0)); }
float vis = isf * step(0.0, side) + isb * step(side, 0.0) + isr + isc * step(0.0, dot(v, ay * (Vc.b < 0.5 ? -1.0 : 1.0))); if (vis < 0.5) return float4(0.0, 0.0, 0.0, 0.0);
float sg = isb > 0.5 ? -1.0 : 1.0; float3 n0 = normalize(N); if (dot(n0, v) < 0.0) n0 = normalize(n0 - v * (dot(n0, v) * 1.05));
float3 e3 = float3(UV.x, UV.y, UV1.x); float3 w3 = float3(UV2.x, UV2.y, UV3.y); float d = min(e3.x, min(e3.y, e3.z)); float wd = d == e3.x ? w3.x : (d == e3.y ? w3.y : w3.z);
float2 nz = Texture2DSampleLevel(X5Fct, X5FctSampler, float2(wy, z) / 210.0 + rnd * 7.0, 1.0).rg - 0.5; float3 n = normalize(n0 + ay * (nz.x * 0.10) + float3(0.0, 0.0, nz.y * 0.10));
float cosv = saturate(dot(n, v)); float Fr = (0.05 + 0.95 * pow(1.0 - cosv, 5.0)) * lerp(1.0, 0.30, isc);
// ── 面の調子 = 深い色 / チームの色 / 明るい色 の 3 段。鍵の光 = 太陽 + 空 + 横（見る側の面だけで差が出る）。面の中はゆるい傾き 1 本
float3 kl = normalize(ox * (sg * 0.35 * (1.0 - isc)) + ay * 0.62 + float3(0.0, 0.0, 0.70)); float grd = (e3.x - e3.y) / max(e3.x + e3.y + e3.z, 1.0) * (rnd > 0.5 ? 1.0 : -1.0); float ndl = saturate(dot(n0, sun));
float s5 = saturate(0.24 + 0.40 * dot(n0, kl) + 0.28 * dot(n0, sun) + 0.44 * (rn2 - 0.5) + 0.20 * grd);
// ── 中: 屈折した視線を壁の厚みへ通す。手前 38 cm と奥 1.1 m の刻んだ面（くっきりした明暗 = 視点で動く）
float3 T = refract(-v, n, 1.0 / 1.42); float3 nx = isc > 0.5 ? ay * (Vc.b < 0.5 ? -1.0 : 1.0) : (isr > 0.5 ? n0 : ox * sg); float tc = max(abs(dot(T, nx)), 0.22); float thk = 112.0 * lerp(1.0, 0.45, hz * hz); float2 p2 = float2(wy, z); float2 t2 = float2(dot(T, ay), T.z) / tc;
float2 q1 = p2 + t2 * 38.0; float2 q3 = p2 + t2 * thk; float lodk = log2(max(Pd / 620.0, 0.35));
float4 bn = Texture2DSampleLevel(X5Fct, X5FctSampler, q1.yx / 430.0 + float2(rnd * 1.7, rn2 * 1.3) * 0.25, max(lodk + 0.1, 0.0)); float4 bf = Texture2DSampleLevel(X5Fct, X5FctSampler, q3 / 560.0 + 0.23, max(lodk + 0.1, 0.0));
float in5 = smoothstep(3.0, 54.0, d); float bv5 = exp(-pow((d - 7.0) / 4.5, 2.0)); s5 = saturate(s5 + (0.34 * (bf.a - 0.5) + 0.20 * (bn.a - 0.5)) * (1.0 - 0.5 * hz)); s5 = saturate(s5 * lerp(0.98, 0.56, in5) + 0.01);
float3 cD = t0 * t0 * amb * 0.42 + t0 * amb * 0.05; float3 cM = t0 * lerp(t0, float3(1.0, 1.0, 1.0), 0.05) * (amb * 0.80 + SunC.rgb * (ndl * 0.16)); float3 cL = lerp(t0, white, lerp(0.10, 0.0, in5)) * (amb * 0.78 + SunC.rgb * (ndl * 0.30));
float3 acc = s5 < 0.5 ? lerp(cD, cM, smoothstep(0.04, 0.50, s5)) : lerp(cM, cL, smoothstep(0.50, 1.0, s5)); acc *= lerp(1.0, lerp(0.56, 0.94, saturate(s5 * 1.4)), 1.0 - nkW / 0.68); acc = acc * (1.0 - 0.30 * nkW) + tS * glowK * nkW * (0.25 + 1.9 * s5 * s5 + 0.9 * bf.a * bf.a);
acc += lerp(t0, white, 0.30) * amb * (0.14 * bf.b * bf.b * (1.0 - 0.6 * hz) + 0.05 * bn.b * bn.b); acc += lerp(t0, white, 0.35) * amb * (0.30 * bv5 * (0.25 + 0.75 * rn2)); { float ga5 = rnd * 6.2831853; float2 gd5 = float2(cos(ga5), sin(ga5)); float gw5 = 150.0; float gx5 = frac(dot(p2, gd5) / gw5 + rn2 * 7.0 + dot(v, ay) * 1.7 + v.z * 1.3); float ge5 = max(px / gw5 * 1.5, 0.008); float gb5 = smoothstep(0.30, 0.30 + ge5, gx5) * (1.0 - smoothstep(0.47, 0.47 + ge5 * 2.0, gx5)) + 0.7 * smoothstep(0.53, 0.53 + ge5, gx5) * (1.0 - smoothstep(0.575, 0.575 + ge5, gx5)); float gk5 = smoothstep(0.50, 0.72, frac(rn2 * 5.3 + rnd * 2.1)) * (1.0 - isc) * (1.0 - 0.6 * hz) * smoothstep(1.0, 9.0, d); acc += lerp(t0, white, 0.62) * (amb * 0.34 + SunC.rgb * 0.10 + glowK * 0.25 * nkW) * (gb5 * gk5 * lerp(1.0, 0.45, in5)); }                                                                        // 奥の稜線
{ float bl = saturate(-dot(v, sun)); bl = bl * bl; acc += t0 * SunC.rgb * (bl * 0.42 * (0.25 + 0.75 * bf.a)); }                                                              // 逆光 = 中を通った日の色
float4 k1 = Texture2DSampleLevel(X5Crk, X5CrkSampler, q1.yx / 720.0 + float2(rnd * 3.1, rn2 * 2.3), max(lodk + 0.6, 0.0)); float f1 = saturate(k1.g * 0.75 + k1.r * 0.6); acc = lerp(acc, lerp(t0, white, 0.45) * amb * 1.30, f1 * f1 * 0.30);
// 足元から立つ光（炎のような舌）= チームの色・白いのは床ぎわだけ
float wob = Texture2DSampleLevel(Noise, NoiseSampler, float2(z / 620.0 - Tm * 0.10, q1.x / 900.0), 1.0).r - 0.5; float nt = Texture2DSampleLevel(Noise, NoiseSampler, float2((q1.x + wob * 190.0) / 1350.0 + Tm * 0.013, z / 2600.0 - Tm * 0.05), 1.0).r;
float hfl = 34.0 + 190.0 * smoothstep(0.35, 0.85, nt); float tong = pow(saturate(1.0 - z / hfl), 1.5); float3 gl = lerp(t0 * 1.7, lerp(t0, white, 0.30) * 1.6, saturate(tong * tong * 0.9)) * glowK; acc += gl * (tong * 0.55) + white * glowK * (1.2 * exp(-max(z, 0.0) / 5.0));
float3 col = acc * (1.0 - Fr) + WL.env(reflect(-v, n), sun, SunC.rgb, SkyC.rgb, gnd) * Fr * 1.5;
// 頂のそば = 薄くて空が透ける
float pale = saturate(smoothstep(0.58, 1.0, hf) * (0.45 + 0.55 * rn2) + isr * 0.8) * (1.0 - isc); col = lerp(col, lerp(t0, white, 0.25) * (amb * 1.0 + SunC.rgb * ndl * 0.25), pale * 0.22);
// ── 稜線 = 細い芯。3 割の辺だけ強く、ほかは淡い色の線・辺の中ほどは薄れ、頂点に小さな星
float lw = max(1.0, px * 0.80); float ln = 1.0 - smoothstep(lw * 0.45, lw * 1.35, d); float3 h = normalize(v + sun); float cat = pow(saturate(dot(normalize(n0 + float3(0.0, 0.0, 0.35)), h)), 6.0); float vd = min(max(e3.x, e3.y), min(max(e3.y, e3.z), max(e3.x, e3.z))); float mid = lerp(0.50, 1.0, exp(-vd / 45.0));
float ek = saturate((0.14 + 0.86 * smoothstep(0.42, 0.80, wd)) * mid + 0.7 * cat) * lerp(1.0, 0.70, saturate(Pd / 4200.0)); float star = exp(-vd / (px * 1.6 + 6.0)) * (0.35 + 0.65 * step(0.45, wd));
float3 lc = lerp(t0, white, 0.42 + 0.40 * ek) * (0.62 * GLU + lum * 1.25); col = lerp(col, lc, saturate(ln * (0.22 + 0.78 * ek))); col += t0 * glowK * (0.55 * ek * exp(-d / (px * 1.5 + 7.0))) + lc * (0.70 * star * saturate(ln + 0.40 * exp(-d / (px + 4.0)))) + lerp(t0, white, 0.30) * glowK * (0.60 * exp(-vd / 17.0) * step(0.42, wd));
// 割れ口（隣が割れて無くなった側）= 前と後ろの面を折れ線で切り、縁は割れた瞬間だけ熱く、あとは細い照り
float yb = Lp.y + 140.0; float eL = yb; float eR = 280.0 - yb; float isL = step(eL, eR); float eB = min(eL, eR); float Ek = lerp(EdgeR, EdgeL, isL); float fx = step(0.9, Ek) * (1.0 - isc); float jk5 = (nd + 1.0 - isL) * 5.0 + (sg < 0.0 ? 3.0 : 0.0); float cj5 = eB - WL.jg(z, jk5); float hot5 = exp(-max(Tm - lerp(EdgeT.y, EdgeT.x, isL), 0.0) / 0.42);
float fc5 = fx * exp(-max(cj5, 0.0) / (px * 1.3 + 1.6)); col = lerp(col, lc, saturate(fc5 * 0.95)); col += lerp(t0, white, 0.45) * glowK * (fx * exp(-max(cj5, 0.0) / 15.0) * (0.22 + 2.6 * hot5) + fx * 0.8 * hot5 * exp(-max(cj5, 0.0) / 60.0)); col += lerp(t0, white, 0.50) * glowK * isj * (0.10 * bf.a + 1.5 * hot5); { float4 kj5 = Texture2DSampleLevel(X5Crk, X5CrkSampler, float2(wy, z) / 300.0 + 0.41, max(lodk - 0.5, 0.0)); float nj5 = fx * smoothstep(105.0, 8.0, cj5 + (kj5.a - 0.5) * 70.0); col *= lerp(1.0, 0.72 + 0.62 * kj5.a, nj5 * 0.8); col = lerp(col, lerp(t0, white, 0.62) * (0.50 * GLU + lum * 1.15), saturate(nj5 * (kj5.r * 1.1 + kj5.g * 0.10)) * 0.85); }
float jcut = 1.0 - fx * step(cj5, 0.0);
float capOn = lerp(1.0, saturate(lerp(EdgeL, EdgeR, step(0.5, Vc.b)) * 8.0 - 3.0), isc);
float al = saturate(0.90 - 0.10 * s5 + 0.10 * Fr - 0.34 * pale); al = lerp(al, 0.985, saturate(tong * 0.6 + ln * ek)); al *= lerp(0.12, 1.0, saturate((Pd - 250.0) / 550.0));
// 進む間 = 薄い光の下書き（稜線と、下から上へ流れる光）→ 止まると、面が下から 1 枚ずつ結晶になる（Phase 1 → 2）→ 固まった瞬間に稜線と奥の稜線だけが閃く
float zc = isr > 0.5 ? hf * z / 500.0 : (isc > 0.5 ? z / 500.0 : Vc.b); float tf = saturate(zc * 0.72 + rnd * 0.28); float fl = saturate((saturate(Phase - 1.0) * 1.30 - tf) / 0.30); float mv = 1.0 - fl; float pop = fl * (1.0 - fl) * 4.0; float sw = exp(-pow((frac(z / 330.0 - Tm * 1.5) - 0.5) * 5.0, 2.0));
float cr5 = pow(smoothstep(0.90, 1.0, hf), 2.0) * lerp(0.62, 0.10, isr); float fa5 = s5 * s5; float lnM = saturate(ln * (0.30 + 0.70 * ek)); float3 dc = lerp(lerp(t0, tS, 0.35 + 0.65 * nkW), white, 0.02 + 0.10 * fa5) * glowK * (0.40 + 1.30 * fa5 + 1.05 * sw * (0.4 + 0.6 * s5)) * (1.0 + 1.6 * nkW) + lerp(t0, white, 0.55) * glowK * (1.5 * cr5 + 1.1 * lnM * (1.0 + 0.8 * nkW)) + gl * tong * 0.9; float da2 = saturate(0.06 + (0.30 * fa5 + 0.18 * sw * (0.4 + 0.6 * s5)) * lerp(1.0, 0.80, nkW) + 0.55 * cr5 + 0.42 * lnM + tong * 0.55); float ds = smoothstep(0.0, 0.55, fl); col = lerp(dc, col, ds); al = lerp(da2, al, ds); col += lerp(t0, white, 0.40) * glowK * (pop * (0.45 + 0.9 * exp(-d / 14.0) + 0.3 * f1 + 0.9 * bf.a * bf.a)); al = saturate(al + pop * 0.10);
col += lerp(t0, white, 0.62) * glowK * (Flash * (0.12 + 0.70 * bf.a * bf.a * bf.a + 2.2 * saturate(ln * (0.25 + 0.75 * ek) + tong * 0.3 + bf.b * 0.10 + f1 * 0.12)));
{ float4 HQ[4]; HQ[0] = Hit0; HQ[1] = Hit1; HQ[2] = Hit2; HQ[3] = Hit3; float2 fp5 = isf + isb > 0.5 ? float2(cy5, Vc.b * 500.0) : Lp.yz; float3 wf5 = Wp + ay * (fp5.x - Lp.y) + float3(0.0, 0.0, fp5.y - Lp.z); float hf6 = 0.0; float hd6 = 0.0; float hl6 = 0.0; float hk6 = 0.0; float hc6 = 0.0;
 [unroll] for (int i = 0; i < 4; i++) { float t5 = Tm - HQ[i].w; if (t5 >= 0.0 && t5 < 0.75 && HQ[i].w > 0.0) {
  float ds5 = length(Wp - HQ[i].xyz); float df5 = max(length(wf5 - HQ[i].xyz) - 34.0, 0.0); float ta5 = 0.46 * (1.0 - pow(saturate(1.0 - df5 / 430.0), 0.45)); float te5 = t5 - ta5; float fo5 = exp(-df5 / 190.0) * step(df5, 425.0) * (0.50 + 0.50 * rnd);
  hf6 = max(hf6, fo5 * smoothstep(-0.012, 0.004, te5) * exp(-max(te5, 0.0) / 0.075)); hd6 = max(hd6, fo5 * smoothstep(0.04, 0.12, te5) * exp(-max(te5 - 0.10, 0.0) / 0.17));
  float k5 = 1.0 - pow(1.0 - saturate(t5 / 0.46), 2.222); hl6 = max(hl6, exp(-pow((ds5 - 430.0 * k5) / lerp(26.0, 62.0, k5), 2.0)) * exp(-ds5 / 260.0) * (1.0 - t5 / 0.75)); hk6 = max(hk6, smoothstep(min(t5 * 3200.0, 118.0), min(t5 * 3200.0, 118.0) * 0.35, ds5) * exp(-t5 / 0.30)); hc6 = max(hc6, exp(-ds5 / 24.0) * exp(-t5 / 0.07)); } }
 float4 k6 = Texture2DSampleLevel(X5Crk, X5CrkSampler, p2 / 330.0 + 0.17, max(lodk - 0.4, 0.0)); float ln6 = 1.0 - smoothstep(lw * 1.2, lw * 3.4, d);
 col *= lerp(float3(1.0, 1.0, 1.0), t0 * 0.50 + 0.06, saturate(0.95 * hd6)); al = lerp(al, max(al, 0.95), saturate(hd6 * 1.4)); float3 wh5 = lerp(t0, white, 0.70) * glowK;
 col = lerp(col, wh5 * (0.95 + 1.5 * bf.a * bf.a + 0.8 * bn.a * bn.a), saturate(hf6 * 1.10)); col += wh5 * (2.6 * hl6 * (ln6 + 0.7 * ln) + 1.9 * hk6 * saturate(k6.r * 1.2 + k6.g * 0.25) + 5.0 * hc6); al = saturate(al + 0.5 * hf6 + 0.6 * hl6 * ln6 + 0.5 * hk6 * k6.r + hc6); }
// 立ち上がり（出した瞬間から 0.14 秒）: 輪郭は最初のコマから出し（当たりと同じ形）、体は床の真ん中から端と頂へ、面 1 枚ずつ灯る
if (Grow < 0.999) { float tr5 = saturate(zc * 0.62 + abs(wy) / 700.0 * 0.26 + rnd * 0.12); float on5 = smoothstep(tr5 * 0.74, tr5 * 0.74 + 0.26, Grow); float po5 = on5 * (1.0 - on5) * 4.0; float ol5 = saturate(cr5 * 0.9 + ln * (0.15 + 0.55 * step(0.42, wd))); float3 oc5 = lerp(t0, white, 0.55) * glowK * 1.8; col = lerp(oc5, col, on5) + lerp(t0, white, 0.30) * glowK * (po5 * (0.35 + 1.5 * fa5 + 1.2 * exp(-d / 9.0))); al = lerp(ol5 * 0.70, al, on5); al = saturate(al + 0.26 * po5 * (0.4 + 0.9 * fa5)); }
return float4(col, al * capOn * jcut);"""
BRK_WPO = """float kd = round(UV.y); float T = P0; float gen = P1; float id = round(UV1.x); float r0 = UV1.y; float r1 = F.h1(id * 3.17 + 0.7); float r2 = F.h1(id * 5.31 + 2.1); float r3 = F.h1(id * 7.77 + 4.4); float3 c = float3(UV3.x, UV2.x, UV2.y); float R = UV3.y; float sx = c.x >= 0.0 ? 1.0 : -1.0;
float2 di = c.yz - float2(0.0, 140.0); float dq = length(di); float2 e = di / max(dq, 1.0); float nr = exp(-dq / 105.0);      // 当たった点に近いほど 1
if (kd > 2.5) {      // 光の粉・閃き = カメラへ向く四角
 float3 camL = float3(dot(Ox, Cp - Wp), dot(Oy, Cp - Wp), dot(cross(Ox, Oy), Cp - Wp)) + Lp; float dly = gen * (0.10 + 0.34 * r0); float t = max(T - dly, 0.0); float x = saturate(t / 0.80); float ex = 1.0 - pow(1.0 - x, 3.0);
 float3 p = c + float3(P2 * lerp(90.0, 330.0, r1) * ex, e * (lerp(30.0, 120.0, r2) * ex)) + float3(0.0, 0.0, -30.0 * x + gen * (40.0 - c.z * 0.55) * ex); float sz = R * lerp(0.35, 1.55, ex) * step(0.0001, T - dly);
 if (kd > 3.5) { sz = R * lerp(0.55, 1.15, saturate(T / 0.12)) * step(T, 0.14) * (1.0 - gen); p = c; }
 float3 f = normalize(camL - p); float3 rt = normalize(cross(float3(0.0, 0.0, 1.0), f)); float3 u = cross(f, rt); if (kd > 3.5) p += f * 75.0; return p + (rt * (Vc.r * 2.0 - 1.0) + u * (Vc.g * 2.0 - 1.0)) * sz - Lp; }
float3 a = normalize(Vc.rgb * 2.0 - 1.0 + 1e-3); float3 q = Lp - c;
if (kd > 1.5) {      // 細かい欠片 = 割れ目から噴き出す
 float dl2 = lerp(0.03 + dq / 5200.0 + 0.03 * r3, 0.05 + 0.50 * r3 + 0.10 * saturate(c.z / 500.0), gen); float t = max(T - dl2, 0.0); float lf = lerp(0.34, 0.78, r2); float x = saturate(t / lf); float k = 2.7; float ex = (1.0 - exp(-k * t)) / k;
 float3 v = float3(P2 * lerp(260.0, 1350.0, r1 * r1) + sx * 120.0 * r3, e * lerp(150.0, 760.0, r2 * r2)) + float3(0.0, 0.0, lerp(-60.0, 520.0, r3)); v = lerp(v, float3((r1 - 0.5) * 260.0, (r2 - 0.5) * 300.0, 120.0 * r3), gen);
 float3 p = c + v * ex; p.z -= 560.0 * t * t; p.z = max(p.z, 4.0); float ang = t * lerp(8.0, 26.0, r1); float cs = cos(ang); float sn = sin(ang); q = q * cs + cross(a, q) * sn + a * (dot(a, q) * (1.0 - cs)); return p + q * (step(0.0001, t) * (1.0 - x * x)) - Lp; }
float small = saturate((34.0 - R) / 24.0); float dl = lerp(0.034 + dq / 3600.0 + 0.028 * r1, 0.30 * r1 + 0.16 * saturate(c.z / 500.0), gen); float t = max(T - dl, 0.0);      // 割れ目が走ってから、近い順に外れる
float3 v0 = float3(P2 * lerp(210.0, 1050.0, nr) * lerp(0.55, 1.25, r1) + sx * 80.0 * r2, e * (lerp(80.0, 430.0, nr) * lerp(0.35, 1.2, r2))) + float3(0.0, 0.0, lerp(20.0, 250.0, r3) * (0.35 + 0.65 * nr)); v0.xy *= lerp(1.0, 1.35, small); v0 = lerp(v0, float3(sx * 70.0 * r1 + (r3 - 0.5) * 60.0, (r2 - 0.5) * 90.0, 20.0 * r2), gen);
float g = 1500.0; float zr = max(R * lerp(0.30, 0.45, r3), 6.0); float z0 = c.z; float disc = v0.z * v0.z + 2.0 * g * max(z0 - zr, 0.0); float tl = (v0.z + sqrt(max(disc, 0.0))) / g; float vi = g * tl - v0.z; float vb = vi * lerp(0.10, 0.30, small * r1); float tb = 2.0 * vb / g;
float kx = lerp(0.7, 2.2, small); float te1 = t < tl ? t : tl + 0.55 * (1.0 - exp(-2.6 * (t - tl))) / 2.6; float ex = (1.0 - exp(-kx * te1)) / kx; float u5 = t - tl; float3 p = float3(c.x + v0.x * ex, c.y + v0.y * ex, t < tl ? c.z + v0.z * t - 0.5 * g * t * t : zr + (u5 < tb ? vb * u5 - 0.5 * g * u5 * u5 : 0.0));
float ta = t < tl ? t : tl + 0.35 * (1.0 - exp(-4.0 * (t - tl))); float ang = ta * lerp(1.0, 6.5, r3) * lerp(0.75, 1.8, small) * (r1 > 0.5 ? 1.0 : -1.0) * lerp(1.0, 0.45, gen);
float fl5 = saturate(t / 0.06); q *= lerp(float3(1.0, 1.0, 1.0), float3(0.15, 0.90, 0.90), fl5 * fl5 * (3.0 - 2.0 * fl5)); float cs = cos(ang); float sn = sin(ang); q = q * cs + cross(a, q) * sn + a * (dot(a, q) * (1.0 - cs));
float te = lerp(0.46, 0.90, r2) + 0.14 * (1.0 - small) + 0.10 * gen; float sk = 1.0 - pow(saturate((T - te) / 0.30), 2.0); q *= max(sk, 0.0); p.z -= 26.0 * (1.0 - sk);
return p + q - Lp;"""
BRK = """float kd = round(UV.y); float3 v = normalize(V); float3 tm = Team3.rgb; float3 t0 = tm / max(max(tm.r, tm.g), max(tm.b, 0.001)); float3 white = float3(0.93, 0.97, 1.0); float3 sun = normalize(SunD.xyz); float rn = Vc.a; float r0 = UV1.y; float px = max(Pd * 0.00075, 0.05);
float3 amb = SkyC.rgb * 0.80 + SunC.rgb * 0.24; float lum = dot(amb, 0.3333); float glowK = lum * 0.72 + 0.20 * GLU; float nkW = 0.68 * smoothstep(0.30, 0.62, 0.20 * GLU / max(glowK, 1e-4)); float3 tS = t0 * lerp(t0, float3(1.0, 1.0, 1.0), 0.10); float3 gnd = (SkyC.rgb * 0.55 + SunC.rgb * 0.22) * lerp(white, t0, 0.35);
if (kd > 2.5) {
 float2 q = Vc.rg * 2.0 - 1.0; float r = length(q); float a = atan2(q.y, q.x + (abs(q.x) < 1e-4 ? 2e-4 : 0.0));
 if (kd > 3.5) { float x = saturate(P0 / 0.13); float core = pow(saturate(1.0 - r / 0.40), 2.4); float ry = pow(saturate(0.5 + 0.5 * sin(a * 5.0 + r0 * 40.0)), 9.0) + 0.6 * pow(saturate(0.5 + 0.5 * sin(a * 8.0 + r0 * 90.0)), 13.0); float g = core * 1.3 + ry * pow(saturate(1.0 - r), 1.6); return float4(lerp(lerp(t0, white, 0.45) * 2.6, white * 7.0, saturate(core * 1.4)) * (0.4 + 0.6 * glowK), saturate(g) * pow(1.0 - x, 1.5) * (1.0 - P1)); }
 float dly = P1 * (0.10 + 0.34 * r0); float t = P0 - dly; float n1 = Texture2DSampleLevel(Noise, NoiseSampler, q * 0.21 + r0 * 7.3 + P0 * 0.05, 1.0).r; float n2 = Texture2DSampleLevel(Noise, NoiseSampler, q * 0.55 - r0 * 3.1, 1.0).r; float x = saturate(t / 0.80);
 float m = smoothstep(1.0, 0.10, r + (n1 - 0.5) * 1.1) * saturate(0.35 + 1.1 * n2 - x * 0.75) * pow(1.0 - x, 1.2) * smoothstep(0.0, 0.05, t) * smoothstep(1.0, 0.62, max(abs(q.x), abs(q.y))); return float4(lerp(t0, white, 0.66) * amb * 1.20, saturate(m * 0.40) * saturate((Pd - 250.0) / 500.0)); }
float3 n = normalize(cross(ddx(Wp), ddy(Wp))); n = dot(n, v) < 0.0 ? -n : n; float d = UV.x; float frac_ = step(0.5, kd); float dq = length(UV2 - float2(0.0, 140.0)); float r1 = F.h1(round(UV1.x) * 3.17 + 0.7); float dl = lerp(0.034 + dq / 3600.0 + 0.028 * r1, 0.30 * r1 + 0.16 * saturate(UV2.y / 500.0), P1); float det = saturate((P0 - dl) / 0.06);          // 外れたか（式は押し出しと同じ）
float3 n1w = normalize(N); if (dot(n1w, v) < 0.0) n1w = normalize(n1w - v * (dot(n1w, v) * 1.05)); float3 nq = normalize(lerp(n1w, n, kd > 1.5 ? 1.0 : max(det, frac_)));      // 外れるまでは壁と同じ面の向き（平らな面のままだと、太陽をまっすぐ映して白く跳ぶ）
float cosv = saturate(dot(nq, v)); float Fr = 0.05 + 0.95 * pow(1.0 - cosv, 5.0); float3 rl = reflect(-v, nq); float hf5 = saturate((UV1.x - round(UV1.x)) / 0.45); float ho5 = (1.0 - det) * (1.0 - frac_); float pl5 = smoothstep(0.58, 1.0, hf5) * (0.45 + 0.55 * rn);
float2 lo5 = (Lp.yz - UV2) / 40.0; float3 ta5 = normalize(cross(nq, float3(0.12, 0.05, 0.99))); float3 tb5 = cross(nq, ta5); float3 ng5 = normalize(nq + ta5 * (lo5.x * 0.55 + lo5.y * 0.22) + tb5 * (lo5.y * 0.16)); float3 rg5 = reflect(-v, ng5); float glt = pow(saturate(dot(rg5, sun)), 46.0) * 2.6 + pow(saturate(dot(rg5, normalize(float3(0.25, 0.35, 0.90)))), 26.0) * 0.55;                                   // 回るたびに面が閃く
if (kd > 1.5) { float3 cs2 = lerp(t0, white, rn > 0.55 ? 0.72 : 0.22) * (amb * (0.75 + 0.55 * saturate(dot(n, sun))) + glowK * 0.45) + white * glowK * glt * 0.8; return float4(cs2, 0.94); }
float3 T = refract(-v, nq, 1.0 / 1.42); float3 oxT = normalize(Ox); float2 t2 = float2(dot(T, float3(-oxT.y, oxT.x, 0.0)), T.z) / max(abs(dot(T, oxT)), 0.22); float2 u3 = Lp.yz + t2 * lerp(lerp(112.0, 30.0, det), 12.0, frac_) + float2(560.0, 0.0); float4 bf = Texture2DSampleLevel(X5Fct, X5FctSampler, u3 / 560.0 + 0.23 + rn * 0.4 * det, 0.6); float4 bn5 = Texture2DSampleLevel(X5Fct, X5FctSampler, (Lp.yz + t2 * 38.0 + float2(560.0, 0.0)).yx / 430.0 + rn * 0.3, 0.6);
float3 ns = nq; float ndl = saturate(dot(ns, sun)); float3 ox = normalize(Ox); float3 kl = normalize(ox * (dot(ox, v) >= 0.0 ? 0.35 : -0.35) + float3(-ox.y, ox.x, 0.0) * 0.62 + float3(0.0, 0.0, 0.70)); float s5 = saturate(0.24 + 0.40 * dot(ns, kl) + 0.28 * dot(ns, sun) + 0.44 * (rn - 0.5) + lerp(0.34, 0.40, det) * (bf.a - 0.5) + 0.20 * (bn5.a - 0.5) * ho5 + 0.12 * frac_ + 0.06 * det); { float ie5 = smoothstep(2.0, 30.0, d); s5 = saturate(s5 * lerp(1.0, lerp(0.60, 0.70, det), ie5) + 0.10 * det * (1.0 - ie5)); }
float3 cD = t0 * t0 * amb * lerp(0.44, 0.62, det) + t0 * amb * lerp(0.05, 0.12, det); float3 cM = t0 * lerp(t0, float3(1.0, 1.0, 1.0), 0.05) * (amb * 0.82 + SunC.rgb * (ndl * 0.18)); float3 cL = lerp(t0, white, lerp(0.14, 0.20, det)) * (amb * 0.82 + SunC.rgb * (ndl * 0.28));
glt *= smoothstep(0.20, 0.80, bf.a) * 1.3 * lerp(1.0, smoothstep(0.52, 0.66, r1) * 1.5 + 0.12, det); glt = min(glt, 1.2); float3 acc = s5 < 0.5 ? lerp(cD, cM, smoothstep(0.04, 0.50, s5)) : lerp(cM, cL, smoothstep(0.50, 1.0, s5)); acc = acc * (1.0 - 0.30 * nkW) + tS * glowK * nkW * (0.25 + 1.9 * s5 * s5 + 0.9 * bf.a * bf.a); acc += lerp(t0, white, 0.30) * amb * (lerp(0.14 * (1.0 - 0.6 * hf5 * hf5), 0.36, det) * bf.b * bf.b + 0.05 * bn5.b * bn5.b * ho5); { float bl = saturate(-dot(v, sun)); acc += t0 * SunC.rgb * (bl * bl * 0.55); }
float4 k1 = Texture2DSampleLevel(X5Crk, X5CrkSampler, (Lp.zy + 200.0) / 460.0 + rn * 3.0, 1.0); acc = lerp(acc, lerp(t0, white, 0.50) * amb * 1.25, saturate(k1.g * 0.6 + k1.r * 0.7) * 0.34 * frac_);
float vs5 = kd < 0.5 ? lerp(step(0.0, dot(normalize(N), ox) * dot(ox, v)), 1.0, det) : 1.0; float tg5 = pow(saturate(1.0 - Lp.z / 120.0), 1.5) * (1.0 - det) * (1.0 - frac_); acc *= lerp(1.0, lerp(0.62, 0.94, saturate(s5 * 1.4)), (1.0 - nkW / 0.68) * ho5); acc += lerp(t0 * 1.7, lerp(t0, white, 0.30) * 1.6, saturate(tg5 * tg5 * 0.9)) * glowK * (tg5 * 0.55) + white * glowK * (1.2 * exp(-max(Lp.z, 0.0) / 5.0) * (1.0 - det) * (1.0 - frac_));
float3 col = acc * (1.0 - Fr) + WL.env(rl, sun, SunC.rgb, SkyC.rgb, gnd) * (Fr * lerp(1.5, 1.8, det) + 0.040 * det) + white * glowK * glt * det; col = lerp(col, lerp(t0, white, 0.45) * (amb + SunC.rgb * ndl * 0.25), pl5 * 0.30 * ho5);
// 割れ目 = 当たった点から走る光（先端が外へ進み、通った所は冷める）。外れた後は縁の細い照りだけ
float fr0 = P0 * 6200.0 - dq - 20.0; float on = smoothstep(0.0, 40.0, fr0); float hot = on * exp(-max(fr0, 0.0) / 620.0) * (1.0 - P1 * 0.45); float nr5 = exp(-dq / 120.0); float wk5 = lerp(0.45 + 0.55 * r0, 1.35, nr5); float lw = max(0.6, px * 0.70) * wk5; float ln = (1.0 - smoothstep(lw * 0.5, lw * 1.5, d)) * lerp(0.62 + 0.38 * r0, 1.0, max(nr5, det));
float3 lc = lerp(t0, white, 0.38 + 0.50 * hot) * (0.62 * GLU + lum * 1.20); float cat = pow(saturate(dot(n, normalize(v + sun))), 4.0); float le = lerp(on * (0.35 + 0.65 * hot), 0.42 + 0.50 * cat + 0.3 * hot, det); col = lerp(col, lc, ln * saturate(le) * (1.0 - frac_ * 0.6));
col += lerp(t0, white, 0.45) * glowK * (exp(-d / lerp(0.9, 2.8, nr5)) * (1.0 - frac_) * (lerp(0.9, 2.4, nr5) * hot + 0.50 * det * (0.35 + 0.65 * r1)) + frac_ * 0.30 * hot);
return float4(col, saturate(lerp((0.90 - 0.10 * s5 + 0.10 * Fr - 0.34 * pl5) * lerp(0.12, 1.0, saturate((Pd - 250.0) / 550.0)), lerp(0.80, 0.30 + 0.30 * (1.0 - s5), smoothstep(0.0, 11.0, d)) + 0.10 * frac_ + 0.30 * Fr, det) + ln * 0.45 * saturate(le) + 0.5 * saturate(glt) * det + 0.25 * hot * lerp(exp(-d / 6.0), 1.0, det)) * lerp(1.0, saturate(det * 3.0), frac_) * vs5 * max(smoothstep(0.0, 0.055, P0), ln * saturate(le) * (1.0 - frac_)));"""
SHADOW = """float sh = 1.0; float cont = 1.0; float3 sun = normalize(SunD.xyz);
{ float2 sd = sun.xy / max(length(sun.xy), 0.05); float tn = sun.z / max(length(sun.xy), 0.05); float3 q0 = Wp;
  [loop] for (int i = 0; i < NSH; i++) { float4 s = SHS[i]; float3 a3 = float3(SHA[i].xy, sqrt(max(1.0 - dot(SHA[i].xy, SHA[i].xy), 0.01)));
    // 太陽への線と、杭の軸の線分の近さ
    float3 w0 = q0 - float3(s.xy, 0.0); float b_ = dot(sun, a3); float d_ = dot(sun, w0); float e_ = dot(a3, w0); float den = max(1.0 - b_ * b_, 0.02); float tc = clamp((e_ - b_ * d_) / den, 0.0, s.w); float sc = max(b_ * tc - d_, 0.0);
    float dd = length(w0 + sun * sc - a3 * tc); float rr = s.z * (1.0 - 0.55 * saturate((tc / s.w - 0.55) / 0.45)); float pen = 1.5 + sc * 0.030; sh *= 1.0 - 0.80 * (1.0 - smoothstep(rr - pen, rr + pen, dd)) * step(1.0, sc);
    float gd = length(w0.xy) / max(s.z, 1.0); cont *= 1.0 - 0.45 * exp(-max(gd - 1.0, 0.0) * 1.7); } }"""
JX = """struct JX {
 float eo(float x) { x = saturate(x); return 1.0 - pow(1.0 - x, 3.0); }
 float eio(float x) { x = saturate(x); return x < 0.5 ? 4.0 * x * x * x : 1.0 - pow(-2.0 * x + 2.0, 3.0) * 0.5; }
 float con(float beat) { float f = frac(max(beat, 0.0)); return f < 0.3 ? eo(f / 0.3) : 1.0 - eio((f - 0.3) / 0.7); }        // 縮み 0〜1（見本 v1 と同じ拍）
 // 傘の形: s = 0 頂 〜 1 縁 〜 1.33 裾の先
 float3 bell(float s, float a, float c) { float sm = min(s, 1.0); float Rr = 1.08 - 0.34 * c; float H = 0.80 + 0.42 * c; float r = Rr * sin(sm * 1.50) / 0.9975 * (1.0 - 0.10 * c * smoothstep(0.7, 1.0, sm)); float x = H * cos(sm * 1.50);
  float o = max(s - 1.0, 0.0); x -= o * 1.15; r *= 1.0 - o * lerp(-0.35, 0.95, c); return float3(x, r * cos(a), r * sin(a)) * 100.0; }
};
JX J;"""
JELLY_WPO = """float kind = round(UV2.x); float T0 = P0; float beat = T0 / 0.6; float3 np = Lp; float3 camL = float3(dot(Ox, Cp - Wp), dot(Oy, Cp - Wp), dot(cross(Ox, Oy), Cp - Wp)) + Lp;
if (kind < 0.5) {
 float sh = round(UV3.y); float s = UV.x; float a = UV.y * 6.2831853; float dl = sh < 1.5 ? 0.0 : (sh < 2.5 ? 0.16 : 0.30); float c = J.con(beat - dl - 0.10 * s); float k = sh < 0.5 ? 1.0 : (sh < 1.5 ? 0.945 : (sh < 2.5 ? 0.64 : 0.38)); float x0 = sh < 0.5 ? 0.0 : (sh < 1.5 ? 1.0 : (sh < 2.5 ? 12.0 : 22.0));
 float tw = sh < 1.5 ? 0.0 : (sh < 2.5 ? -T0 * 0.9 : T0 * 1.5); np = J.bell(s, a + tw + 0.10 * c * s, c) * k; np.x += x0; np.yz *= 1.0 + 0.035 * sin(a * 3.0 + T0 * 4.0) * s;
 float lf = smoothstep(0.35, 1.0, s); float wv5 = sin(a * 5.0 - T0 * 7.0 + sh * 2.1); np.yz *= 1.0 + lf * (0.075 * wv5 + 0.040 * sin(a * 8.0 + T0 * 5.0 + sh * 1.3)); np.x += lf * 10.0 * sin(a * 5.0 - T0 * 7.0 + sh * 2.1 + 1.3);
 float un = saturate(P1 * 1.25 - 0.25 * (1.0 - s) - 0.10 * UV3.x); np *= 1.0 + 0.80 * J.eo(un);
} else if (kind < 3.5) { float c = J.con(beat - 0.36); float a = T0 * 1.7; float2 q = float2(Lp.y * cos(a) - Lp.z * sin(a), Lp.y * sin(a) + Lp.z * cos(a)); float b = T0 * 1.1; float2 r = float2(Lp.x * cos(b) - q.x * sin(b), Lp.x * sin(b) + q.x * cos(b)); np = float3(r.x, r.y, q.y) * 0.155 * (1.0 + 0.30 * c) * (1.0 + 1.5 * J.eo(P1)); np.x += 46.0 + 14.0 * c; }
else if (kind < 4.5) {
 float u = UV.x; float id = round(UV1.x); float r1 = UV1.y; float a = (id + 0.35 * r1) / 7.0 * 6.2831853 + 0.10; float c = J.con(beat - 0.10 - 0.42 * u); float L = lerp(250.0, 380.0, F.h1(id * 7.3 + 1.0));
 float3 p[2]; [unroll] for (int i = 0; i < 2; i++) { float w = u + 0.02 * i; float c2 = J.con(beat - 0.10 - 0.42 * w); float rr = lerp(78.0, 24.0 + 30.0 * r1, pow(w, 0.75)) * (1.10 - 0.42 * c2); float ph = T0 * 4.6 - w * 4.6 + id * 2.1; float am = 3.0 + 17.0 * w * w; float a2 = a + w * 0.9;
  p[i] = float3(-L * w * (0.85 + 0.15 * c2) - 2.0, cos(a2) * rr + sin(ph) * am, sin(a2) * rr + cos(ph * 0.83 + 1.0) * am - 46.0 * w * w); p[i] += Lag.xyz * (w * w); }
 float3 tg = normalize(p[1] - p[0]); float3 sd = normalize(cross(tg, normalize(camL - p[0]))); float w = lerp(3.7, 0.7, pow(u, 0.7)) * lerp(0.75, 1.25, r1); np = p[0] + sd * ((UV.y * 2.0 - 1.0) * w * 2.4); np *= P3;
} else if (kind < 5.5) {
 float id = round(UV1.x); float r1 = UV1.y; float r2 = UV2.y; float r3 = UV3.x; float r4 = UV3.y; float per = lerp(0.55, 1.10, r2); float cc = T0 / per - r3; float cy = floor(cc); float x = frac(cc); float on = step(0.0, cc); float g1 = F.h1(r1 * 71.0 + cy * 1.7); float g2 = F.h1(r4 * 37.0 + cy * 2.3);
 float a = g1 * 6.2831853; float rad = lerp(70.0, 108.0, g2) * (1.0 + 0.35 * x); float3 c0 = float3(6.0 - lerp(150.0, 330.0, g2) * x, cos(a + x * 1.2) * rad, sin(a + x * 1.2) * rad - 30.0 * x * x);
 float ra = r1 * 20.0 + T0 * lerp(-5.0, 5.0, r4); float3 e1 = normalize(float3(sin(ra), cos(ra * 0.7), sin(ra * 1.3 + 1.0))); float3 e2 = normalize(cross(e1, float3(cos(ra * 0.9), 0.3, sin(ra)))); float z = lerp(5.0, 12.5, r2 * r2) * sin(saturate(x * 1.02) * 3.14159) * on * smoothstep(240.0, 760.0, length(camL - c0)); float i = round(UV.x);
 np = c0 + (i < 0.5 ? e1 * z * 1.5 : (i < 1.5 ? (-e1 * 0.6 + e2 * 0.55) * z : (-e1 * 0.5 - e2 * 0.62) * z)); np *= P3;
} else if (kind < 6.5) { float3 c0 = float3(48.0, 0.0, 0.0); float3 f = normalize(camL - c0); float3 r = normalize(cross(float3(0.0, 0.0, 1.0), f)); float3 u = cross(f, r); np = c0 + (r * UV.x + u * UV.y) * 215.0 * (1.0 + 0.5 * P1); }
else {
 float u = UV.x; float v5 = UV.y * 2.0 - 1.0; float id = round(UV1.x); float r1 = UV1.y; float r2 = UV2.y; float r3 = UV3.x; float L = lerp(165.0, 250.0, r2); float a = (id + 0.25 * r1) * 1.5708 + 0.6;
 float3 p[2]; [unroll] for (int i = 0; i < 2; i++) { float w = u + 0.02 * i; float c2 = J.con(beat - 0.06 - 0.34 * w); float a2 = a + w * 0.9 + 0.25 * w * sin(T0 * 2.3 + id * 1.9); float rr = (10.0 + 58.0 * pow(w, 0.85)) * (1.12 - 0.40 * c2); float sw = 9.0 * w * sin(T0 * 4.6 - w * 3.2 + id * 2.3);
  p[i] = float3(44.0 - 0.72 * L * pow(w, 1.25) * (0.84 + 0.18 * c2), cos(a2) * rr - sin(a2) * sw, sin(a2) * rr + cos(a2) * sw - 30.0 * w * w) + Lag.xyz * (0.8 * w * w); }
 float3 tg = normalize(p[1] - p[0]); float a3 = a + u * 0.9; float3 td = float3(0.0, -sin(a3), cos(a3)); float3 wd = normalize(td - tg * dot(td, tg)); float3 nn = cross(tg, wd); float tw = 0.55 * sin(u * 3.0 + id * 1.7 + T0 * 1.8); wd = wd * cos(tw) + nn * sin(tw); nn = cross(tg, wd);
 float W = (6.0 + 27.0 * sin(3.14159 * pow(saturate(u * 0.93 + 0.05), 0.75))) * (0.80 + 0.35 * J.con(beat - 0.06 - 0.34 * u)); float fr = (sin(u * 24.0 - T0 * 7.0 + id * 2.0) * 0.20 * v5 * abs(v5) + 0.16 * v5 * v5) * W;
 np = (p[0] + wd * (v5 * W) + nn * fr) * (1.0 - 0.5 * P1);
}
return np * lerp(0.05, 1.0, P3) - Lp;"""
JELLY = """float kind = round(UV2.x); float T0 = P0; float beat = T0 / 0.6; float3 v = normalize(V); float c0 = J.con(beat); float3 lime = Col.rgb * float3(0.92, 1.18, 0.35); float3 dark = float3(0.026, 0.235, 0.014); float3 pale = float3(0.80, 1.0, 0.42); float fade = 1.0 - P1;
float far5 = smoothstep(420.0, 1050.0, Pd);
if (kind > 6.5) { float u = UV.x; float ev = abs(UV.y * 2.0 - 1.0); float3 na = normalize(cross(ddx(Wp), ddy(Wp))); float fa = pow(1.0 - abs(dot(na, v)), 1.8); float4 nq = Texture2DSample(Noise, NoiseSampler, float2(u * 0.55 + T0 * 0.55 + UV1.y, UV.y * 0.30 + UV1.x * 0.27)); float str = smoothstep(0.34, 0.72, nq.b); float evw = max(fwidth(ev), 0.02); float rm = pow(smoothstep(0.35, 1.0, ev), 2.2); float ln5 = smoothstep(1.0 - max(0.10, evw * 1.8), 1.0 - evw * 0.5, ev); float pl = pow(saturate(0.5 + 0.5 * sin(u * 8.0 - T0 * 10.47 + 0.6)), 4.0); float en = smoothstep(0.02, 0.20, u) * (1.0 - smoothstep(0.80, 1.0, u)); float3 deep = float3(0.004, 0.150, 0.040);
 float b5 = saturate(0.12 + 0.62 * rm + 0.34 * str * (0.4 + pl) + 0.20 * fa); return float4(lerp(b5 < 0.45 ? lerp(deep, float3(0.075, 0.66, 0.030), b5 / 0.45) : lerp(float3(0.075, 0.66, 0.030), lime * 1.7, saturate((b5 - 0.45) / 0.45)), pale * 4.6, saturate(ln5 * 0.55 + pl * rm * 0.45)), saturate(0.16 + 0.50 * b5 + 0.35 * ln5) * en * P2 * fade * saturate((Pd - 180.0) / 260.0) * lerp(1.0, 0.22, far5)); }
if (kind > 5.5) { float r = length(UV); float g = pow(saturate(1.0 - r), 2.6); float k = pow(saturate(1.0 - r / 0.30), 2.2); float a = atan2(UV.y, UV.x); float st = pow(saturate(1.0 - abs(UV.y) / (0.012 + 0.05 * saturate(1.0 - abs(UV.x) * 1.6))), 2.0) * pow(saturate(1.0 - abs(UV.x) * 1.35), 2.5);
 float ry = pow(saturate(0.5 + 0.5 * sin(a * 7.0 + T0 * 1.1)), 6.0) * pow(saturate(1.0 - r * 1.25), 2.0) * 0.35; return float4(lerp(lime * 2.0, float3(0.80, 1.0, 0.42) * 7.0, saturate(k * 0.8 + st)), saturate(g * (0.16 + 0.14 * c0) + k * 0.26 + st * 0.40 + ry * 0.24) * P2 * fade * saturate((Pd - 260.0) / 700.0) * saturate((Sdp - Pd) / 110.0)); }
if (kind > 4.5) { float e = 0.75 + 0.25 * sin(T0 * 14.0 + UV1.y * 40.0); return float4(lerp(lime * 1.5, pale * 4.0, e * UV3.x * UV3.x), 0.82 * P2 * fade); }
if (kind > 3.5) { float e = abs(UV.y * 2.0 - 1.0); float cr = 1.0 - smoothstep(0.12, 0.42, e); float gl = pow(1.0 - e, 2.4); float u = UV.x; float pl = pow(saturate(0.5 + 0.5 * sin(u * 16.0 - T0 * 10.47 + UV1.x * 1.3)), 8.0) * (1.0 - u); float en = smoothstep(0.0, 0.03, u) * pow(1.0 - u, 0.65) * lerp(0.40 + 0.60 * smoothstep(0.10, 0.34, u), smoothstep(0.12, 0.40, u), far5);
 return float4(lerp(lime * lerp(1.7, 1.0, u), pale * 5.2, saturate(pl * cr * 1.1 + 0.10 * cr)), saturate(cr * (0.80 + 0.20 * pl) + gl * (0.16 + 0.5 * pl)) * en * P2 * fade * lerp(1.0, UV1.x < 2.5 ? 0.95 : 0.12, far5)); }
float3 n = normalize(cross(ddx(Wp), ddy(Wp))); n = dot(n, v) < 0.0 ? -n : n; float ndv = saturate(dot(n, v)); float fr = pow(1.0 - ndv, 3.0); float3 e3 = float3(UV1.x, UV1.y, UV2.y); float px = max(Pd * 0.0009, 0.04);
if (kind > 2.5) { float e = min(e3.x, min(e3.y, e3.z)) * 0.155; float ln = 1.0 - smoothstep(0.35, 0.35 + px * 1.5, e); float f = 0.55 + 0.45 * UV3.x; float3 kc = normalize(float3(-0.45, -0.35, 0.82)); float df = saturate(dot(n, kc) * 0.6 + 0.4); float fq5 = saturate(df * (0.40 + 0.85 * UV3.x)); float3 cc = fq5 < 0.45 ? lerp(lime * 1.1, pale * 2.0, fq5 / 0.45) : lerp(pale * 2.0, float3(0.92, 1.0, 0.62) * 5.0, (fq5 - 0.45) / 0.55); cc = lerp(cc, float3(0.95, 1.0, 0.70) * 6.0, saturate(ln * 0.55 + pow(saturate(dot(reflect(-v, n), kc)), 14.0))); return float4(cc * (0.9 + 0.35 * c0), 0.97 * P2 * fade * saturate((Pd - 260.0) / 420.0)); }
// ── 傘の面 = ガラス: 面ごとの明暗（上からの光 + 芯の光）・面取りの暗い縁 → 細い明るい骨・薄い所は透ける
float sh = round(UV3.y); float rn = UV3.x; float s = UV.x; float3 up = float3(0.0, 0.0, 1.0); float3 kl = normalize(float3(-0.45, -0.35, 0.82));
float dif = saturate(dot(n, kl) * 0.5 + 0.5); float3 rv = reflect(-v, n); float sp = pow(saturate(dot(rv, kl)), 26.0); float sky = smoothstep(0.05, 0.75, rv.z); float hz = exp(-pow((rv.z - 0.08) / 0.16, 2.0));
float core = exp(-s * 1.7) * (0.65 + 0.55 * c0); float wave = exp(-pow((s - (1.15 - 1.35 * saturate(frac(max(beat, 0.0)) / 0.42))) / 0.16, 2.0)) * step(0.01, beat);           // 縮む時に縁から頂へ走る光
float tone = lerp(0.06, 0.92, rn * rn) * lerp(0.30, 1.15, dif); float em = saturate(tone * 0.52 + core * 0.46 + wave * 0.58 - 0.08);
float uf5 = 1.0 - 0.90 * smoothstep(0.0, 0.34, P1); float4 nf5 = Texture2DSample(Noise, NoiseSampler, float2(e3.x, e3.y) * 0.0065 + float2(rn * 7.1, rn * 3.7 + sh * 0.31)); float w0 = sh < 0.5 ? 0.55 : (sh < 1.5 ? 0.20 : 0.42); float3 lw = float3(Vc.r, Vc.g, Vc.b); float3 ls = 1.0 - smoothstep(w0.xxx, w0 + px * 1.5, e3); float3 lk = lerp(0.22, 1.0, lw) * (sh > 0.5 && sh < 1.5 ? 0.30 : 1.0); float rib = max(ls.x * lk.x, max(ls.y * lk.y, ls.z * lk.z)); float emin = min(e3.x, min(e3.y, e3.z));
float bk = sh > 0.5 && sh < 1.5 ? 1.0 : 0.0; float fr2 = pow(1.0 - ndv, 1.7); float op5 = smoothstep(0.02, 0.14, P1) * far5; float rq5 = abs(s - 1.0) / max(fwidth(s) * (1.0 + 2.2 * op5), 0.0004); float ring5 = 1.0 - smoothstep(0.9, 2.1, rq5); float rgl5 = exp(-rq5 / 7.0) * step(s, 1.12); float rqi = abs(frac(s * 4.0 + 0.5) - 0.5) / max(fwidth(s * 4.0), 0.0005); float ri5 = (1.0 - smoothstep(0.6, 1.6, rqi)) * step(0.12, s) * step(s, 0.92) * 0.10;
float run5 = pow(saturate(0.5 + 0.34 * sin(UV.y * 18.8496 - T0 * 8.5 + sh * 1.9) + 0.22 * sin(UV.y * 31.4159 + T0 * 5.3 + sh)), 2.2); rib = max(rib * (0.26 + 0.34 * fr2 + 0.44 * wave) * lerp(1.0, sh > 0.5 ? 0.06 : 0.50, far5), max(ring5 * lerp(lerp(0.42, 1.0, run5), 1.0, op5) * (1.0 - 0.72 * bk) * lerp(1.0, sh > 0.5 ? 0.22 : 1.0, far5), ri5 * (1.0 - 0.8 * far5))); rib *= lerp(0.55, 1.0, saturate(wave + 0.35 * rn + core * 0.4 + ring5));
float3 deep = float3(0.004, 0.150, 0.040); float fc5 = lerp(0.26, 1.34, rn * rn * (3.0 - 2.0 * rn)) * lerp(0.62, 1.18, dif) * lerp(0.62, 1.30, saturate(e3.x * 0.016 + 0.55 * nf5.b)) * lerp(1.0, 0.72 + 0.62 * nf5.r, 0.8); float rg5 = pow(smoothstep(0.22, 1.0, s), 1.7) * (1.0 - 0.75 * smoothstep(1.02, 1.32, s)); float b5 = saturate(rg5 * fc5 * 0.80 + 0.60 * wave * fc5 + 0.30 * fr2 * fc5 + 0.08 * core);
float3 mid5 = float3(0.075, 0.66, 0.030); float3 col = b5 < 0.40 ? lerp(deep, mid5, smoothstep(0.0, 0.40, b5)) : (b5 < 0.72 ? lerp(mid5, lime * 1.25, smoothstep(0.40, 0.72, b5)) : lerp(lime * 1.25, lerp(lime * 2.0, pale * 3.0, 0.5), smoothstep(0.72, 1.0, b5))); col += lime * (hz * 0.22 * rn) + pale * sp * (1.4 * rn);
float bev5 = exp(-emin / (2.2 + px * 2.0)) * (0.35 + 0.65 * rn) * (0.4 + 0.6 * rg5); col = lerp(col, lime * 2.1, bev5 * 0.45); col += lime * (rgl5 * 0.80); col = lerp(col, lerp(lime * 2.4, pale * 6.2, saturate(core * 0.25 + wave * 0.65 + ring5 * (0.10 + 0.85 * run5) + fr2 * 0.20)), rib);
float al = 0.17 + 0.16 * saturate(1.0 - fc5) * rg5 + 0.46 * b5 + 0.12 * fr2 + sp * 0.18 + rgl5 * 0.18 + bev5 * 0.16; al = lerp(al, max(al, 0.44), far5 * step(sh, 0.5) * step(s, 1.05)); float nr5 = lerp(0.22, 1.0, saturate((Pd - 280.0) / 620.0)); al = lerp(al * uf5 * nr5, lerp(0.80, 0.97, nr5), rib); al *= sh < 0.5 ? 1.0 : (sh < 1.5 ? 0.40 : (sh < 2.5 ? 0.98 : 1.12)) * lerp(1.0, 0.55, far5); al *= smoothstep(1.34, 1.0, s) * 0.60 + 0.40;
float un = saturate(P1 * 1.25 - 0.25 * (1.0 - s) - 0.10 * rn); al *= 1.0 - smoothstep(lerp(0.35, 0.62, ring5 * op5), 1.0, un);
return float4(col, saturate(al) * P2);"""
HIT_WPO = """float kd = round(UV2.x); float T = P0; float3 ex = Ex.xyz; float3 c = float3(0.0, 0.0, ex.z * 1.15); float3 np = Lp; float3 camL = float3(dot(Ox, Cp - Wp), dot(Oy, Cp - Wp), dot(cross(Ox, Oy), Cp - Wp)) + Lp;
float vi = UV.x > 0.5 ? 0.0 : (UV.y > 0.5 ? 1.0 : 2.0);
if (kd < 0.5) {   // 殻の面: 当たった所（上）から外へほどけ、渦を巻いて機体へ吸い込まれる
 float r1 = UV1.y; float r2 = UV2.y; float r3 = UV3.x; float r4 = UV3.y; float t = saturate((T - 0.08 * r2) / lerp(0.50, 0.76, r3)); float a = r1 * 6.2831853 + t * t * 5.6 + T * 1.2; float el = lerp(-0.25, 1.25, r4);
 float o = J.eo(saturate(t / 0.30)); float in_ = J.eio(saturate((t - 0.24) / 0.76)); float R = lerp(55.0, ex.x * lerp(1.15, 1.85, r3), o) * (1.0 - in_ * 0.93); float zz = lerp(c.z + 40.0 * cos(el), c.z + lerp(-20.0, 150.0, r4), o); zz = lerp(zz, c.z, in_);
 float3 p = float3(cos(a) * R, sin(a) * R * 0.92, zz); float z = lerp(4.0, 16.0, r2 * r2 * r2) * lerp(1.0, 1.9, saturate(Ex.w - 1.0)) * smoothstep(170.0, 520.0, length(camL - p)) * smoothstep(0.0, 0.06, T) * (1.0 - pow(saturate((t - 0.62) / 0.38), 2.0)); float ra = r2 * 20.0 + T * lerp(-7.0, 7.0, r1); float3 e1 = normalize(float3(-sin(a) + 0.4 * sin(ra), cos(a), 0.6 * cos(ra))); float3 e2 = normalize(cross(e1, float3(cos(ra), 0.3, sin(ra))));
 np = p + (vi < 0.5 ? e1 * z * 1.55 : (vi < 1.5 ? (-e1 * 0.55 + e2 * 0.62) * z : (-e1 * 0.45 - e2 * 0.55) * z));
} else if (kd < 1.5) {   // 光の輪と、輪の後ろに垂れる幕: 床から頂の上まで通り抜ける
 float ci = round(UV1.x); float t = saturate((T - 0.05 - 0.20 * ci) / 0.62); float a = UV.x * 6.2831853; float2 rr = float2(ex.x * 1.14, ex.y * 1.26) * lerp(1.0, 1.10, ci) * lerp(1.14, 0.94, t); float zt = lerp(-4.0, ex.z * 2.0 + 78.0, J.eio(t)); float h = lerp(24.0, 82.0, sin(t * 3.14159)); float fz = zt - h * (1.0 - UV.y);
 rr *= 1.0 + 0.030 * sin(a * 5.0 + T * 7.0 + ci * 2.0); np = float3(cos(a) * rr.x, sin(a) * rr.y, max(fz, 3.0) + 12.0 * cos(a - 0.6 + ci * 2.4) + 4.5 * sin(a * 4.0 - T * 9.0 + ci));
} else if (kd < 2.5) {   // 昇る粒
 float r1 = UV1.y; float r2 = UV2.y; float r3 = UV3.x; float r4 = UV3.y; float t = (T - 0.08 - 0.52 * r2) / lerp(0.45, 0.75, r3); float on = step(0.0, t) * step(t, 1.0); t = saturate(t); float a = r1 * 6.2831853 + t * 1.6; float R = lerp(0.55, 1.35, r4); float3 p = float3(cos(a) * ex.x * R, sin(a) * ex.y * R * 1.15, lerp(6.0, ex.z * 2.0 + lerp(60.0, 190.0, r3), J.eo(t)));
 float z = lerp(2.2, 7.5, r2 * r2 * r2) * sin(saturate(t * 1.02) * 3.14159) * on * smoothstep(170.0, 420.0, length(camL - p)); float ra = r1 * 30.0 + T * 5.0; float3 e1 = float3(sin(ra) * 0.5, cos(ra) * 0.5, 0.86); float3 e2 = normalize(cross(e1, float3(cos(ra), sin(ra), 0.2))); np = p + (vi < 0.5 ? e1 * z * 1.7 : (vi < 1.5 ? (-e1 * 0.6 + e2 * 0.6) * z : (-e1 * 0.6 - e2 * 0.6) * z));
} else if (kd > 3.5) {   // 糸 7 本: 当たった所から機体に巻き付いて溶ける（頭が先に走り、尾が追う）
 float r1 = UV1.y; float r2 = UV2.y; float r3 = UV3.x; float r4 = UV3.y; float hd = J.eo(saturate((T - 0.05 * r2) / lerp(0.34, 0.50, r3))); float tl = J.eio(saturate((T - 0.12 - 0.06 * r2) / lerp(0.50, 0.70, r3)));
 float u = lerp(tl, hd, UV.x); float u2 = u + 0.012; float sgn = 1.0;
 float a0 = r1 * 6.2831853; float w0 = lerp(3.6, 5.6, r4) * (r2 > 0.5 ? 1.0 : -1.0); float zA = r2 > 0.5 ? c.z + lerp(24.0, 74.0, r4) : 6.0; float zB = r2 > 0.5 ? lerp(0.20, 0.9, r3) * ex.z : c.z + lerp(20.0, 84.0, r3);
 float a = a0 + sgn * w0 * u; float b = a0 + sgn * w0 * u2; float Ra = lerp(0.80, 1.0, J.eo(saturate(u / 0.35))) * lerp(1.46, 0.90, saturate((u - 0.30) / 0.70)); float Rb = lerp(0.80, 1.0, J.eo(saturate(u2 / 0.35))) * lerp(1.46, 0.90, saturate((u2 - 0.30) / 0.70));
 float za = lerp(zA, zB, smoothstep(0.0, 1.0, u)); float zb = lerp(zA, zB, smoothstep(0.0, 1.0, u2));
 float3 p = float3(cos(a) * ex.x * Ra, sin(a) * ex.y * Ra * 1.12, za); float3 q = float3(cos(b) * ex.x * Rb, sin(b) * ex.y * Rb * 1.12, zb); float3 tg = normalize(q - p); float3 cv5 = cross(tg, normalize(camL - p)); float cl5 = max(length(cv5), 1e-3); float3 sd = cv5 / cl5; float wd = smoothstep(0.06, 0.42, cl5) * (round(UV1.x) < 1.5 ? 34.0 : lerp(7.0, 13.0, r4)) * Ex.w * pow(saturate(UV.x), 0.8) * pow(saturate(1.0 - UV.x), 0.35) * step(0.002, hd - tl);
 np = p + sd * ((UV.y * 2.0 - 1.0) * wd);
}
return np - Lp;"""
HIT = """float kd = round(UV2.x); float T = P0; float3 v = normalize(V); float3 lime = Col.rgb * float3(0.92, 1.18, 0.35); float3 pale = float3(0.78, 1.0, 0.34); float3 dark = float3(0.045, 0.30, 0.010);
if (kd < 0.5) { float3 n = normalize(cross(ddx(Wp), ddy(Wp))); n = dot(n, v) < 0.0 ? -n : n; float3 kl = normalize(float3(-0.45, -0.35, 0.82)); float df = saturate(dot(n, kl) * 0.5 + 0.5); float sp = pow(saturate(dot(reflect(-v, n), kl)), 10.0); float2 q = UV; float b2 = 1.0 - q.x - q.y; float e = min(q.x, min(q.y, b2)); float fw = max(fwidth(e), 0.001); float ed = (1.0 - smoothstep(0.03, 0.03 + fw * 1.6, e)) * smoothstep(0.16, 0.05, fw); float gr = saturate(q.x * 1.3); float t = saturate((T - 0.08 * UV2.y) / lerp(0.50, 0.76, UV3.x));
 float dq = df * df; float3 c = lerp(float3(0.010, 0.22, 0.040), lime * 1.7, saturate(dq * 1.05 + 0.35 * gr - 0.12)) + pale * (sp * 8.0); c = lerp(c, pale * 4.6, ed * 0.75); c = lerp(c, pale * 5.0, smoothstep(0.35, 0.95, t) * 0.70); return float4(c, saturate(0.20 + 0.32 * gr * dq + 0.18 * dq + 0.62 * ed + 0.9 * sp + 0.40 * smoothstep(0.35, 0.95, t)) * P2); }
if (kd < 1.5) { float ci = round(UV1.x); float t = saturate((T - 0.05 - 0.20 * ci) / 0.62); float h = UV.y; float an = UV.x * 6.2831853; float3 on = normalize(float3(cos(an) / Ex.x, sin(an) / Ex.y, 0.0)); float3 vl = float3(dot(v, Ox), dot(v, Oy), 0.0); float fc = abs(dot(on, normalize(vl + float3(1e-4, 0.0, 0.0)))); float rim = pow(1.0 - fc, 2.0);
 float n0 = Texture2DSample(Noise, NoiseSampler, float2(h * 0.10 - T * 0.25, UV.x * 3.0)).b; float n1 = Texture2DSample(Noise, NoiseSampler, float2(UV.x * 1.0 + 0.2 * ci, T * 0.35)).r; float en = smoothstep(0.0, 0.10, t) * (1.0 - smoothstep(0.62, 0.98, t)); float run5 = pow(saturate(0.5 + 0.5 * sin(an * 2.0 - T * 12.0 + ci * 2.2)), 2.6); float hv = 0.30 + 0.95 * run5 + 0.30 * smoothstep(0.30, 0.75, n1); float tw5 = 0.026 * sin(an * 7.0 + T * 10.0 + ci * 1.7); n0 = lerp(n0, Texture2DSample(Noise, NoiseSampler, float2(h * 0.06 - T * 0.30, UV.x * 8.0 + 0.3 * ci)).b, 0.6);
 float hw = max(fwidth(h) * 0.9 * Ex.w, 0.011); float core = max(exp(-pow((h - 0.93 - tw5) / hw, 2.0)), 0.85 * exp(-pow((h - 0.93 + tw5) / hw, 2.0))); float gl = exp(-pow((h - 0.93) / 0.075, 2.0)); float body = smoothstep(0.95, 0.86, h) * pow(saturate(h / 0.93), 2.6);
 float al = (core * 0.95 * saturate(hv) + gl * 0.30 * hv + body * (0.02 + 0.85 * n0 * n0) * (0.35 + 0.65 * rim) * (0.18 + 0.95 * run5)) * en; return float4(lerp(lime * 1.9, pale * 6.4, saturate(core * (0.25 + 0.75 * run5) + gl * 0.30 * run5 + body * n0 * n0 * 0.35)), saturate(al) * P2); }
if (kd < 2.5) { float2 q = UV; float e = min(q.x, min(q.y, 1.0 - q.x - q.y)); float fw = max(fwidth(e), 0.001); float ed = 1.0 - smoothstep(0.04, 0.04 + fw * 1.6, e); float tw5 = 0.5 + 0.5 * sin(T * 21.0 + UV1.y * 40.0); return float4(lerp(lime * 1.7, pale * 6.4, saturate(UV3.y * 0.35 + 0.35 * q.x + 0.5 * ed + 0.45 * tw5 * tw5)), saturate(0.42 + 0.50 * ed + 0.35 * tw5) * P2); }
if (kd > 3.5) { float e = abs(UV.y * 2.0 - 1.0); float big = step(round(UV1.x), 1.5); float n3 = Texture2DSample(Noise, NoiseSampler, float2(UV.x * 0.45 - T * 0.9 + UV1.y, UV.y * 0.35 + UV2.y)).b; float cr = (1.0 - smoothstep(0.10, 0.36, e)) * lerp(1.0, 0.35 + 0.95 * smoothstep(0.35, 0.70, n3), big); float gl = pow(1.0 - e, 2.2) * lerp(1.0, 0.45 + 1.2 * n3 * n3, big); float hdg = smoothstep(0.55, 1.0, UV.x); float fd = smoothstep(0.0, 0.04, T) * (1.0 - smoothstep(0.50, 0.78, T)); return float4(lerp(lime * 1.8, pale * 5.8, saturate(cr * (0.45 + 0.55 * hdg))), saturate(cr * 0.92 + gl * 0.40) * smoothstep(0.0, 0.30, UV.x) * fd * P2); }
float2 q = UV; float r = length(q); float a = atan2(q.y, q.x); float en = smoothstep(0.0, 0.08, T) * pow(saturate(1.0 - T / 1.15), 1.4); float g = pow(saturate(1.0 - r), 2.2); float wv = exp(-pow((r - 0.90 * J.eo(T / 0.55)) / 0.07, 2.0)) * saturate(1.0 - T / 0.60); float sw = Texture2DSample(Noise, NoiseSampler, float2(a / 6.2831853 * 2.0 + r * 0.5 - T * 0.25, r * 0.9 + T * 0.1)).r;
return float4(lerp(lime * 1.6, pale * 3.4, saturate(g * g + wv * 0.5)) * 3.2, saturate(g * (0.35 + 0.65 * sw) * en * 0.95 + wv * sw * sw * 0.22) * P2 / 3.2);"""
HGLOW = """float3 camL = float3(dot(Ox, Cp - Wp), dot(Oy, Cp - Wp), dot(cross(Ox, Oy), Cp - Wp)) + Lp; float3 dv = Lp - camL; float L0 = length(dv); dv /= max(L0, 0.001); float tS = Sdp / max(Pd, 0.001) * L0;
float3 sg = float3(Ex.x * 1.12, Ex.y * 1.28, Ex.z * 2.3); float3 o = camL / sg; float3 k = dv / sg; float A = dot(k, k); float B = dot(o, k); float C = dot(o, o); float tm_ = -B / A; float mn = C - B * B / A; float sq = sqrt(A); float e1 = tanh(1.25 * sq * (min(tS, L0 + 900.0) - tm_)); float e0 = tanh(1.25 * sq * (0.0 - tm_)); float I = exp(-mn * 1.85) * saturate((e1 - e0) * 0.5);
float3 pm = o + k * min(tm_, tS); float a = atan2(pm.y, pm.x + 1e-4) / 6.2831853; float rr = length(pm.xy); float4 n1 = Texture2DSampleLevel(Noise, NoiseSampler, float2(pm.z * 0.24 - P0 * 0.90, a * 4.0 + pm.z * 0.05 + P0 * 0.25), 1.0); float w = saturate(0.42 + 0.80 * smoothstep(0.28, 0.80, n1.b));
float en = smoothstep(0.0, 0.05, P0) * (1.15 * exp(-pow(max(P0 - 0.05, 0.0) / 0.13, 1.5)) + 0.95 * smoothstep(0.02, 0.22, P0) * pow(saturate(1.0 - P0 / 1.05), 0.9)); float fw5 = saturate(Ex.w - 1.0); float fl5 = smoothstep(0.0, 0.03, P0) * exp(-pow(max(P0 - 0.03, 0.0) / 0.085, 1.6)) * fw5; float g = I * w * en * lerp(0.70, 1.7, fw5) + pow(I, 0.70) * smoothstep(2.7, 0.9, mn) * fl5 * 0.70; float3 lime = Col.rgb * float3(0.92, 1.18, 0.35); return float4(lerp(lime * 1.7, float3(0.80, 1.0, 0.40) * 4.2, saturate(g * 1.5 - 0.15)) * 2.6, saturate(g * 1.05) * P2 / 2.6);"""
OD_HEAD = """float kind = round(UV2.x); float id = round(UV1.x) / (kind < 0.5 ? 11.0 : (kind < 1.5 ? 84.0 : (kind < 2.5 ? 9.0 : 20.0))); float4 rq = round(float4(UV1.y, UV2.y, UV3.x, UV3.y) * 1000.0) / 1000.0; float r1 = rq.x; float r2 = rq.y; float r3 = rq.z; float r4 = rq.w;   // 補間した番号のまま乱数へ入れると砂の粒になる = 丸める
 float own = saturate(P3); float T0 = P0 + 0.20 * (1.0 - exp(-max(P0, 0.0) / 0.060));      // 出だしだけ早回し（0.05 秒で 0.16・0.12 秒で 0.29）
float per = kind < 0.5 ? lerp(0.62, 0.98, r1) : lerp(0.50, 0.80, r1);
float dl = kind < 0.5 ? 0.09 + 0.42 * frac(id * 3.618 + 0.05) : 0.06 + 0.50 * r2;
float cc = (T0 - dl) / per; float cy = floor(cc); float ph = frac(cc); float alive = step(0.0, cc);
float q1 = F.h1(id * 57.0 + cy * 3.17 + 0.7); float q2 = F.h1(id * 91.0 + cy * 5.71 + 2.9); float q3 = F.h1(id * 23.0 + cy * 7.33 + 5.1); float q4 = F.h1(id * 37.0 + cy * 1.93 + 8.3);
float hd = 1.0 - pow(1.0 - saturate(ph / 0.52), 2.4); float tl = pow(saturate((ph - 0.24) / 0.76), 1.7);"""
OD_PATH = """struct XP {
 // 帯の道: 腰から巻き上がり、先は外へ跳ねる。Vel = 機体の動き → 先ほど後ろへ置いて行かれる
 float3 at(float u, float id, float q1, float q2, float q3, float q4, float t, float thin, float own, float P1, float4 Ex, float3 Vel) {
  float th = id * 6.2831853 + q1 * 2.2 - t * 1.7 - (2.5 + 1.5 * q2) * u; float cs = cos(th); float sn = sin(th);
  float fl = pow(u, 3.2); float r = lerp(1.06, 1.20, q3) + 0.05 * sin(u * 8.0 + t * 9.0 + q2 * 6.28) + fl * lerp(0.50, 1.05, q4) * lerp(1.0, 0.72 - 0.40 * smoothstep(0.35, 0.95, cs), own) + thin * 0.10 + 0.55 * P1 * (0.4 + u);
  float ups = lerp(1.9, 1.15, own) * (1.0 - 0.72 * own * smoothstep(0.35, 0.95, cs)); float z = lerp(-0.85, lerp(0.35, 0.10, own), q3) + (0.35 * (1.0 - 0.5 * own) + ups * q4) * pow(u, 1.25) + 0.42 * (q1 - 0.5) * sin(th + q2 * 6.28) * 2.0 + 0.10 * sin(u * 7.0 - t * 8.0 + q1 * 6.28) + 0.8 * P1 * u;
  float3 p = float3(cs * r * Ex.x, sn * r * Ex.y, z * Ex.z); float lag = (0.10 + 0.90 * u * u) * 0.055; p -= Vel * 100.0 * lag * saturate(1.0 - 0.012 * length(Vel)); return p; }
};
XP O;"""
OD_RAMP = """struct XR {
 // 温度 0〜1 → 深い橙 → 金 → 白熱（光の量は HDR）
 float3 heat(float h, float3 c) { float3 a = c * float3(1.75, 0.52, 0.03); float3 b = c * float3(3.5, 2.05, 0.30); float3 w = float3(12.0, 8.9, 3.2); return h < 0.55 ? lerp(a, b, smoothstep(0.0, 0.55, h)) : lerp(b, w, pow(saturate((h - 0.55) / 0.45), 1.6)); }
};
XR R;"""
OD_WPO = """float3 np = Lp; float3 up3 = float3(0.0, 0.0, 1.0); float3 camL = float3(dot(Ox, Cp - Wp), dot(Oy, Cp - Wp), dot(cross(Ox, Oy), Cp - Wp)) + Lp;
if (kind < 0.5 || (kind > 1.5 && kind < 2.5)) {
 float thin = step(1.5, kind); float s = UV.x; float u = lerp(tl, hd, s); float v = UV.y;
 float3 a = O.at(u, id, q1, q2, q3, q4, T0, thin, own, P1, Ex, Vel.xyz); float3 b = O.at(u + 0.010, id, q1, q2, q3, q4, T0, thin, own, P1, Ex, Vel.xyz); float3 tg = normalize(b - a);
 float ln = saturate((hd - tl) * 4.0);
 if (thin > 0.5) { float3 cv5 = cross(tg, normalize(camL - a)); float cl5 = max(length(cv5), 1e-3); float3 sd = cv5 / cl5; float w = smoothstep(0.03, 0.25, cl5) * max(lerp(1.6, 3.6, r3) * Ex.w, 0.00095 * length(camL - a)) * pow(saturate(s), 0.5) * pow(saturate(1.0 - s), 0.35) * alive * ln * (1.0 - 0.6 * P1); np = a + sd * ((v * 2.0 - 1.0) * w * 3.0); }
 else {
  float3 rad = normalize(float3(a.x / Ex.x, a.y / Ex.y, 0.0)); float tw = lerp(0.25, 1.25, u) + 0.55 * sin(u * 4.2 + q3 * 6.28 - T0 * 3.0);
  float3 wd = up3 * cos(tw) + rad * sin(tw); wd = normalize(wd - tg * dot(wd, tg)); float3 nn = cross(tg, wd);
  float w = lerp(lerp(44.0, 96.0, q2), lerp(120.0, 175.0, q2), step(id, 0.36)) * Ex.w * lerp(1.0, 0.80, own) * pow(saturate(s), 0.62) * pow(saturate(1.0 - s), 0.78) * 2.0 * alive * ln * (1.0 + 0.25 * P1);
  float vv = v; np = a - wd * ((vv - 0.16) * w) + nn * (0.30 * w * vv * vv * (q4 > 0.5 ? 1.0 : -1.0)) - tg * (w * 0.55 * vv * vv);          // 幅の外の縁 = 刃（v = 0.16 が道の線・0 はにじみ）・内の縁は後ろへ流れる
 }
} else if (kind > 2.5) {
 // 炎の舌: 船体の縁から外へ・上へ伸びる尖った先（押した瞬間に全部・続く間は 1 枚ずつ）
 float s = UV.x; float v = UV.y * 2.0 - 1.0; float bt = saturate((T0 - 0.05 - 0.05 * r1) / 0.13); float bo = saturate((T0 - 0.20 - 0.06 * r2) / 0.26); float burst = step(T0, 0.52); 
 float pl = lerp(0.55, 0.95, r2); float cl = (T0 - 0.55) / pl + r3; float nl = floor(cl); float xl = frac(cl); float g = F.h1(id * 71.0 + nl * 2.3); float th = (id + (F.h1(id * 13.0 + nl * 4.1) - 0.5) * 0.10 * (1.0 - burst)) * 6.2831853 - T0 * 0.5 * (1.0 - burst);
 float2 cd = normalize(camL.xy); float3 dr0 = normalize(float3(cos(th) * Ex.x, sin(th) * Ex.y, 0.0)); float back = 1.0 - max(own, 0.88) * smoothstep(-0.10 + 0.25 * (1.0 - own), 0.45 + 0.25 * (1.0 - own), dot(dr0.xy, cd)); float fwd = 1.0 - 0.42 * own * smoothstep(0.55, 0.95, -dot(dr0.xy, cd));
 float len = lerp(lerp(30.0, 125.0, g) * smoothstep(0.0, 0.28, xl) * step(0.38, g), lerp(70.0, 230.0, r3 * r3) * (1.0 - pow(1.0 - bt, 3.0)), burst) * Ex.w * lerp(1.0, 0.80, own) * back * fwd; float bs = lerp(pow(smoothstep(0.30, 1.0, xl), 1.4), bo * bo, burst); float ss = lerp(bs, 1.0, s);
 float3 dr = normalize(float3(cos(th) * Ex.x, sin(th) * Ex.y, 0.0)); float3 a0 = float3(cos(th) * Ex.x * lerp(0.92, 1.10, r1), sin(th) * Ex.y * lerp(0.92, 1.10, r1), lerp(-0.70, 0.20, r4) * Ex.z);
 float3 sw = cross(dr, up3); float3 dv = normalize(dr * lerp(0.35, 0.80, r1) + up3 * lerp(0.05, 0.60, r4) * lerp(1.0, 0.7, own) + sw * 1.0); float3 bend = dr * lerp(0.30, 0.62, r2) + up3 * lerp(0.05, 0.34, r3) - sw * 0.22; float3 a = a0 + dv * (len * ss) + bend * (len * ss * ss) - Vel.xyz * (100.0 * 0.045 * ss * ss);
 float3 tg = normalize(dv + bend * 2.0 * ss); float3 sd = normalize(cross(tg, normalize(camL - a))); float w = (4.0 * Ex.w + len * lerp(0.085, 0.15, r2)) * pow(saturate(s), 0.75) * pow(saturate(1.0 - s), 1.10) * 2.5 * step(0.02, T0) * step(1.0, len) * (1.0 - P1); np = a + sd * (v * w) + sd * (sin(ss * 5.0 - T0 * 16.0 + r1 * 6.28) * 0.018 * len * ss);
} else {
 float pe = lerp(0.36, 0.82, r3); float ce = (T0 - 0.08) / pe - r4 * step(0.6, T0); float ne = floor(ce); float x = frac(ce); float on = step(0.0, ce); float g1 = F.h1(r1 * 71.0 + ne * 1.7); float g2 = F.h1(r2 * 37.0 + ne * 2.3); float g3 = F.h1(r4 * 53.0 + ne * 3.1);
 float th = g1 * 6.2831853 - T0 * 0.8; float3 d0 = float3(cos(th) * Ex.x, sin(th) * Ex.y, 0.0); float3 rd = normalize(d0); float bst = 1.0 + 1.6 * saturate(1.0 - T0 / 0.6);
 float3 vel = (rd * (120.0 + 230.0 * g2 * g2) - cross(up3, rd) * (190.0 + 210.0 * g3)) * bst + up3 * lerp(230.0, 130.0, own) * (0.25 + g3); vel -= Vel.xyz * 70.0;
 float te = x * pe; float dg = 1.0 - 0.42 * x; float3 a = d0 * lerp(0.80, 1.08, g3) + up3 * ((g2 - 0.6) * Ex.z) + vel * (te * dg) + up3 * (40.0 * te - 150.0 * te * te) + float3(sin(T0 * 9.0 + g1 * 20.0), cos(T0 * 8.0 + g2 * 20.0), 0.0) * (6.0 * x);
 float3 dv = normalize(vel * (1.0 - 0.84 * x) + up3 * (40.0 - 300.0 * te)); float3 sd = normalize(cross(dv, normalize(camL - a))); float big = step(0.86, g3); float sz = lerp(0.45, 1.0, r1) * (1.0 + 0.7 * big) * Ex.w * pow(1.0 - x, 0.7) * saturate(x * 14.0) * on * (1.0 + 0.5 * P1) * saturate(length(camL - a) / 420.0);
 np = a + dv * ((UV.x - 0.75) * lerp(11.0, 30.0, saturate(length(vel) * (1.0 - x) / 500.0)) * sz) + sd * ((UV.y - 0.5) * 2.6 * sz);
}
return np - Lp;"""
OD = """float s = UV.x; float v = UV.y; float dis = P1;
if (kind > 0.5 && kind < 1.5) { float2 e = float2(s, v * 2.0 - 1.0); float tp = pow(smoothstep(0.0, 0.62, s), 0.8) * sqrt(saturate(1.0 - pow(saturate((s - 0.62) / 0.38), 2.0))); float c = saturate(1.0 - abs(e.y) / max(tp, 0.02)); float cr = pow(c, 2.2); float tw = 0.75 + 0.25 * sin(T0 * 40.0 + r1 * 50.0); return float4(R.heat(0.30 + 0.70 * cr, Col.rgb) * (0.9 + 0.9 * cr) * tw, saturate(c * 1.8) * P2 * Col.a * (1.0 - P1 * P1)); }
float u = lerp(tl, hd, s);
if (kind > 1.5 && kind < 2.5) { float e = abs(v * 2.0 - 1.0); float cr = 1.0 - smoothstep(0.10, 0.34, e); float gl = pow(1.0 - e, 2.6); float ed = smoothstep(0.0, 0.35, s) * (1.0 - smoothstep(0.92, 1.0, s)); return float4(R.heat(0.35 + 0.65 * cr, Col.rgb), saturate(cr * 0.62 + gl * 0.24) * ed * alive * P2 * Col.a * (1.0 - P1)); }
if (kind > 2.5) {
 float e = abs(v * 2.0 - 1.0); float lf5 = T0 < 0.52 ? smoothstep(0.24, 0.50, T0) : smoothstep(0.30, 0.95, frac((T0 - 0.55) / lerp(0.55, 0.95, r2) + r3)); float4 n1 = Texture2DSample(Noise, NoiseSampler, float2(s * 0.30 - T0 * 1.5 + r1, v * 0.40 + r2)); float4 n4 = Texture2DSample(Noise, NoiseSampler, float2(s * 0.55 - T0 * 2.3 + r3, v * 0.95 + r1)); float nn = saturate(n1.b * 0.50 + n4.b * 0.38 + n1.r * 0.20 - 0.02); float eo5 = UV.y * 2.0 - 1.0; float cut = 1.0 - e; float b = smoothstep(0.0, 0.30, cut - (0.22 + 0.80 * s + 0.75 * lf5) * (1.0 - nn) * 1.10); float rim5 = smoothstep(0.42, 0.0, abs(eo5 - 0.45)) * smoothstep(0.0, 0.18, cut); float cr = saturate(rim5 * (0.55 + 0.6 * nn)); float str = smoothstep(0.50, 0.80, n1.b);
 return float4(R.heat(0.16 + 0.66 * cr * (0.45 + 0.55 * s) + 0.26 * str * cut, Col.rgb), saturate(b * (0.34 + 0.60 * cr + 0.36 * str)) * smoothstep(0.0, 0.45, s) * P2 * Col.a * (1.0 - P1)); }
// 帯 = 光の刃: v 0.16 = 刃先（いちばん明るい）・外はにじみ・内は流れの筋にほどける
float d = (v - 0.16) / 0.84; float lv = 2.0 + clamp(log2(max(Pd, 1.0) / 300.0), 0.0, 4.0); float4 n1 = Texture2DSampleLevel(Noise, NoiseSampler, float2(u * 0.34 + T0 * 0.55 + q1, v * 0.30 + q2), lv); float4 n2 = Texture2DSampleLevel(Noise, NoiseSampler, float2(u * 0.70 + T0 * 1.15 + q3, v * 0.75 + q4), lv); float4 n3 = Texture2DSampleLevel(Noise, NoiseSampler, float2(u * 1.3 + T0 * 1.9 + q2, v * 1.6 + q1), lv);
float st = saturate(n1.b * 0.56 + n2.b * 0.42 + n3.b * 0.12 - 0.04); float cloud = n1.r;
float halo = pow(saturate(1.0 - abs(d) / 0.19), 2.4) * step(d, 0.0) * 0.50;                                                      // 外のにじみ
float fall = saturate(d); float th = lerp(0.02, 0.98, pow(fall, 0.72)) + 0.30 * (1.0 - smoothstep(0.0, 0.42, s)) - 0.18 * (cloud - 0.5); float body = smoothstep(th - 0.10, th + 0.30, st + 0.12) * step(0.0, d);
float wide = step(id, 0.36); float rimw = lerp(0.030, 0.070, st) * lerp(1.0, 0.45, wide); float rim_ = smoothstep(-0.012, 0.004, d) * (1.0 - smoothstep(rimw * 0.5, rimw * 1.7, d));
float sk = smoothstep(0.34, 0.78, st); float fil = smoothstep(0.60, 0.84, st) * body * (1.0 - smoothstep(0.45, 1.0, fall));                                             // 身の中を走る明るい筋
float h = saturate(rim_ * (0.62 + 0.38 * s) + fil * 0.46 + 0.40 * pow(1.0 - fall, 2.6) * (0.35 + 0.65 * sk) + 0.34 * sk * (1.0 - 0.7 * fall) + 0.16 * smoothstep(0.72, 1.0, s) * body);
float al = saturate(rim_ * 0.98 + body * (0.30 + 0.38 * pow(1.0 - fall, 1.5) + 0.52 * sk * (1.0 - 0.45 * fall)) + fil * 0.42 + halo); float ends = smoothstep(0.0, 0.16, s) * (1.0 - smoothstep(0.985, 1.0, s));
float eat = 1.0 - smoothstep(0.0, 0.30, P1 * 1.30 - st * 0.55 - 0.25 * (1.0 - fall));
return float4(R.heat(h, Col.rgb), saturate(al * ends * alive * eat * P2 * Col.a * lerp(1.0, 0.92, own)));"""
OD_GLOW = """float3 camL = float3(dot(Ox, Cp - Wp), dot(Oy, Cp - Wp), dot(cross(Ox, Oy), Cp - Wp)) + Lp; float3 dv = Lp - camL; float L0 = length(dv); dv /= max(L0, 0.001); float tS = Sdp / max(Pd, 0.001) * L0;
float fr6 = smoothstep(1300.0, 4000.0, Pd); float3 sg = float3(Ex.x * 1.22, Ex.y * 1.42, Ex.z * lerp(1.95, 1.60, saturate(P3))) * (1.0 + 0.18 * fr6); float3 c0 = camL + Vel.xyz * 2.6 - float3(0.0, 0.0, Ex.z * 0.10); float3 o = c0 / sg; float3 k = dv / sg; float A = dot(k, k); float B = dot(o, k); float C = dot(o, o); float tm_ = -B / A; float mn = C - B * B / A;
float sq = sqrt(A); float e1 = tanh(1.25 * sq * (min(tS, L0 + 900.0) - tm_)); float e0 = tanh(1.25 * sq * (0.0 - tm_)); float I = exp(-mn * 1.55) * saturate((e1 - e0) * 0.5);
float3 pm = o + k * min(tm_, tS); float a = atan2(pm.y, pm.x) / 6.2831853; float rr = length(pm.xy); float3 pn = o + k * min(max(tm_ - 0.75 / sq, 0.0), tS); float a2 = atan2(pn.y, pn.x) / 6.2831853;
float4 n1 = Texture2DSampleLevel(Noise, NoiseSampler, float2(a * 2.0 + rr * 0.32 + P0 * 0.42, rr * 1.25 + pm.z * 0.62 - P0 * 0.45), 1.2); float4 n2 = Texture2DSampleLevel(Noise, NoiseSampler, float2(a2 * 3.0 + pn.z * 0.30 + P0 * 0.66, length(pn.xy) * 0.80 + pn.z * 1.00 - P0 * 0.70 + 0.37), 1.2);
float w = saturate(lerp(0.12, 0.34, saturate(P0 / 0.7)) + 1.05 * smoothstep(0.34, 0.80, n1.b * 0.64 + n2.b * 0.46)); float fl = 1.0 + 1.3 * exp(-max(P0 - 0.05, 0.0) * 15.0); float pl = 1.0 + 0.10 * sin(P0 * 24.0); float in_ = smoothstep(0.0, 0.07, P0);
I *= lerp(0.30, 1.0, saturate((tS - tm_) * sq * 1.1 + 0.55)); float g = I * w * in_ * (1.0 - P1); float3 col = lerp(Col.rgb * float3(2.0, 1.24, 0.26), Col.rgb * float3(3.4, 2.7, 0.90), saturate(g * 1.4)) * fl * pl;
float ga5 = saturate(g * lerp(0.95, 0.60, saturate(P3)) * (1.0 + 0.55 * fr6)) * P2 * Col.a * 0.62; return float4(col * 14.0, ga5 / 14.0);"""
OD_POOL = """float2 p = (UV - 0.5) * 2.0; float r = length(p); float a = atan2(p.y, p.x) / 6.2831853; float t = P0 + 0.09 * (1.0 - exp(-max(P0, 0.0) / 0.05)); float in_ = smoothstep(0.03, 0.16, t);
float lr = log2(r + 0.05); float4 n1 = Texture2DSampleLevel(Noise, NoiseSampler, float2(a + lr * 0.22 + t * 0.62, lr * 0.62 - a - t * 0.10), 1.0); float4 n2 = Texture2DSampleLevel(Noise, NoiseSampler, float2(a * 2.0 + lr * 0.30 + t * 1.05, lr * 1.15 - a - t * 0.22 + 0.4), 1.0);
float st = n1.b * 0.60 + n2.b * 0.55; float fall = pow(saturate(1.0 - r), 1.7); float ray = smoothstep(0.50, 0.92, st + 0.20 * (1.0 - r)) * smoothstep(1.0, 0.45, r) * smoothstep(0.10, 0.34, r);
float x = saturate((t - 0.07) / 0.42); float R0 = lerp(0.25, 0.97, 1.0 - pow(1.0 - x, 2.6)); float rw = lerp(0.085, 0.012, x); float q = (r - R0) / rw; float ring = (q > 0.0 ? exp(-q * q * 5.0) : exp(-q * q * 0.30)) * pow(1.0 - x, 1.2) * step(0.07, t) * (0.55 + 0.75 * n2.b);
float h = saturate(ring * 0.75 + ray * 0.34); float al = saturate(fall * 0.10 * in_ + ray * 0.48 * in_ + ring * 0.85) * smoothstep(1.0, 0.93, r);
return float4(lerp(Col.rgb * float3(2.3, 1.36, 0.22), Col.rgb * float3(4.6, 3.5, 1.0), h) * 4.0, al * (1.0 - P1) * P2 * Col.a / 11.0);"""

# ════ 場の冷気と粉（副と地の層）: UV2.x = 0 床を這う冷気 / 1 凍る波の先の粉 / 2 杭の根元の粉 / 3 漂う氷の粒 / 4 溜め / 5 凍る瞬間の閃き ════
VAP_H = """float kd = round(UV2.x); float r1 = UV2.y; float r2 = UV3.x; float r3 = UV3.y; float rl = length(UV1); float rr = rl / 1400.0; float2 od = UV1 / max(rl, 1.0); float age = 0.0; float al5 = 0.0; float gone = P1 > 0.0 ? saturate(1.0 - P1 / 0.50) : 1.0;
if (kd < 0.5) { float cc = (P0 - X5.on(rr) - 0.30 - 2.6 * r2) / lerp(3.2, 5.0, r1); age = frac(cc); al5 = step(0.0, cc) * pow(max(sin(3.14159 * age), 0.0), 1.2) * gone; }
else if (kd < 1.5) { float a = P0 - X5.on(rr) + 0.03; age = saturate(a / lerp(0.30, 0.52, r1)); al5 = step(0.0, a) * smoothstep(0.0, 0.08, age) * pow(1.0 - age, 1.1); }
else if (kd < 2.5) { float a = P1 > 0.0 ? P1 - X5.off(rr) - 0.02 - 0.05 * r2 : P0 - (1.2 + 0.4 * Vc.a) - 0.03 * r2; age = saturate(a / lerp(0.34, 0.62, r1)); al5 = step(0.0, a) * smoothstep(0.0, 0.05, age) * pow(1.0 - age, 1.1); }
else if (kd < 3.5) { float cc = (P0 - X5.on(rr) - 0.30 - 3.0 * r2) / lerp(2.6, 4.6, r1); age = frac(cc); al5 = step(0.0, cc) * max(sin(3.14159 * age), 0.0) * gone; }
else if (kd < 4.5) { float a = (P0 - 0.09 * r1) / (0.25 - 0.09 * r1); age = saturate(a); al5 = step(0.0, a) * step(a, 1.0) * smoothstep(0.0, 0.25, age); }
else if (kd > 5.5) { float a = P1 > 0.0 ? P1 - X5.off(rr) - 0.02 - 0.05 * r2 : P0 - (1.2 + 0.4 * Vc.a) - 0.03 * r2; age = saturate(a / lerp(0.45, 0.95, r1)); al5 = step(0.0, a) * step(age, 0.999); }
else { float a = P0 - 0.20; age = saturate(a / 0.26); al5 = step(0.0, a) * smoothstep(0.0, 0.14, age) * pow(1.0 - age, 2.0); }
"""
VAP_WPO = """float3 camL = float3(dot(Ox, Cp - Wp), dot(Oy, Cp - Wp), dot(cross(Ox, Oy), Cp - Wp)) + Lp; float4 fm5 = FMAP5(UV1); if (fm5.g < 0.5) { return float3(UV1, -80.0) - Lp; } float3 Lq = Lp - float3(0.0, 0.0, fm5.r); camL.z -= fm5.r; float2 tq = float2(-od.y, od.x); float3 p = float3(UV1, 0.0); float w = 0.0; float h = 0.0; float o = X5.eo(age);
if (kd > 3.5 && kd < 4.5) { float R0 = lerp(240.0, 640.0, r3); float hd = R0 * (1.0 - age * age) + 14.0; float Ls = 40.0 + 200.0 * age * (1.0 - 0.6 * age); float zz = lerp(5.0, 60.0, r2 * r2) * (1.0 - age) + 6.0; float3 q = float3(od * (hd + (UV.x * 0.5 + 0.5) * Ls), zz); float sw = 0.35 * age; q.xy = float2(q.x * cos(sw) - q.y * sin(sw), q.x * sin(sw) + q.y * cos(sw)); float3 cd = camL - q; float ln = length(cd); float3 ax = float3(od.x * cos(sw) - od.y * sin(sw), od.x * sin(sw) + od.y * cos(sw), 0.0); float3 sd = normalize(cross(ax, cd / max(ln, 1.0)) + float3(0.0, 0.0, 1e-3)); return al5 > 0.0 ? q + sd * (UV.y * max(1.9, ln * 0.0017)) - Lq : float3(UV1, -80.0) - Lq; }
if (kd > 5.5) {   // 氷のかけら: 根元から放物線で飛び、床で消える
 float a = max(P1 > 0.0 ? P1 - X5.off(rr) - 0.02 - 0.05 * r2 : P0 - (1.2 + 0.4 * Vc.a) - 0.03 * r2, 0.0); float an = r3 * 6.2831853; float v5 = lerp(80.0, 340.0, frac(r3 * 7.0)); float vz = lerp(240.0, 600.0, frac(r2 * 11.0)); float3 c5 = float3(UV1 + float2(cos(an), sin(an)) * (v5 * a), 10.0 + vz * a - 490.0 * a * a);
 if (al5 <= 0.0 || c5.z < 2.0) { return float3(UV1, -80.0) - Lq; } float sz = lerp(2.6, 12.0, pow(frac(r2 * 13.0), 2.2)) * smoothstep(0.0, 0.05, a) * (1.0 - smoothstep(0.86, 1.0, age)); float ra = r2 * 40.0 + a * lerp(-15.0, 15.0, r1);
 float3 e1 = normalize(float3(sin(ra), cos(ra * 0.83), sin(ra * 1.31 + 1.0))); float3 e2 = normalize(cross(e1, float3(cos(ra * 0.9), 0.3, sin(ra)))); float3 e4 = cross(e1, e2); return c5 + e1 * (UV.x * sz * 1.5) + e2 * (UV.y * sz * 0.75) + e4 * (UV.x * UV.y * sz * 0.5) - Lq; }
if (kd > 0.5 && kd < 2.5) {   // しぶき: 根元から向きへ伸びる板。先ほど広く・少し落ちる
 if (al5 <= 0.0) { return float3(UV1, -80.0) - Lq; } float an = r3 * 6.2831853; float3 dr = kd < 1.5 ? normalize(float3(od + tq * ((r3 - 0.5) * 1.1), lerp(0.10, 0.42, r2 * r2))) : normalize(float3(cos(an), sin(an), lerp(0.28, 1.15, r2)));
 float L = (kd < 1.5 ? lerp(130.0, 270.0, r1) : lerp(110.0, 290.0, r1 * r1)) * (0.24 + 0.95 * o); float W = L * lerp(0.13, 0.30, frac(r3 * 7.0)); float s5 = UV.y * 0.5 + 0.5; float3 b5 = p + float3(kd < 1.5 ? -od * 24.0 : float2(0.0, 0.0), 4.0); float3 q = b5 + dr * (s5 * L + 0.30 * L * age); q.z -= 42.0 * age * age * s5; q.z = max(q.z, 3.0); float3 sd = normalize(cross(dr, camL - b5) + float3(1e-3, 0.0, 0.0)); return q + sd * (UV.x * W * (0.30 + 0.70 * s5)) - Lq; }
if (kd < 0.5) { p.xy += od * (170.0 * (age - 0.35)) + tq * (130.0 * (r3 - 0.5) * age); w = lerp(105.0, 200.0, r3) * lerp(0.80, 1.30, age); h = lerp(24.0, 48.0, r2) * lerp(0.80, 1.25, age); p.z = h * 0.66 + 3.0 + (P1 > 0.0 ? 40.0 * P1 : 0.0); }
else if (kd < 3.5) { p.xy += float2(sin(P0 * 0.7 + r1 * 40.0), cos(P0 * 0.5 + r2 * 40.0)) * 16.0 + od * (30.0 * age); p.z = lerp(12.0, 190.0, r3 * r3) + 46.0 * age; float ds = length(camL - p); w = max(lerp(0.45, 1.25, r2 * r2), ds * 0.00095) * smoothstep(120.0, 260.0, ds); h = w; }
else { p.z = 26.0; w = 230.0 * (0.55 + 0.45 * o); h = w; }
if (al5 <= 0.0) { return float3(UV1, -80.0) - Lq; }
float3 f = camL - p; float3 rt; float3 up; if (kd < 2.5) { rt = normalize(float3(-f.y, f.x, 1e-4)); up = float3(0.0, 0.0, 1.0); } else { f = normalize(f); rt = normalize(cross(float3(0.0, 0.0, 1.0), f) + float3(1e-5, 0.0, 0.0)); up = cross(f, rt); }
return p + rt * (UV.x * w) + up * (UV.y * h) - Lq;"""
VAP = """float3 tm = Team3.rgb; float3 t0 = IC.tint(tm); float3 white = float3(0.88, 0.95, 1.0); float3 lit = SkyC.rgb * 0.95 + SunC.rgb * 0.34; if (al5 <= 0.0) return float4(0.0, 0.0, 0.0, 0.0);
if (kd > 5.5) { float3 v5 = normalize(V); float3 n5 = normalize(cross(ddx(Wp), ddy(Wp))); n5 = dot(n5, v5) < 0.0 ? -n5 : n5; float3 su5 = normalize(SunD.xyz); float df5 = saturate(dot(n5, su5)); float gl5 = pow(saturate(dot(reflect(-v5, n5), su5)), 18.0); float e5 = max(abs(UV.x), abs(UV.y)); float rm5 = smoothstep(1.0 - max(fwidth(e5) * 1.6, 0.05), 1.0, e5);
 return float4(lerp(IC.dye(tm, 0.10 + 0.45 * r2), white, 0.25 * df5) * (SkyC.rgb * 1.0 + SunC.rgb * (0.12 + 0.55 * df5)) + (t0 * 0.35 + 0.65) * glow5 * (0.10 + 0.35 * rm5 + 1.6 * gl5), saturate(0.80 + 0.2 * rm5) * P2); }
if (kd > 4.5) { float q = length(UV); float g = pow(saturate(1.0 - q), 2.6); float a = atan2(UV.y, UV.x + 1e-4); float ry = pow(saturate(0.5 + 0.5 * sin(a * 9.0 + 1.3) * sin(a * 4.0)), 3.0) * pow(saturate(1.0 - q * 1.1), 1.5); return float4((t0 * 0.35 + 0.65) * (GLU * 2.4), saturate(g * 0.62 + ry * 0.35) * al5 * P2); }
if (kd > 3.5) { float e = 1.0 - abs(UV.y); float u = UV.x * 0.5 + 0.5; return float4((t0 * 0.40 + 0.60) * (GLU * 2.4), saturate(pow(e, 1.3) * 1.3) * smoothstep(0.0, 0.10, u) * pow(1.0 - u, 0.9) * al5 * 0.90 * P2); }
if (kd > 2.5) { float q = length(UV); float tw = pow(abs(sin(P0 * lerp(1.6, 3.6, r1) + r2 * 40.0)), 9.0); return float4((t0 * 0.25 + 0.75) * (GLU * (0.55 + 3.2 * tw) + dot(lit, 0.3333) * 0.4), saturate((1.0 - q) * 1.9) * al5 * (0.16 + 0.84 * tw) * P2); }
float nk5 = 0.68 * smoothstep(0.30, 0.62, 0.20 * GLU / max(glow5, 1e-4)); float soft = saturate((Sdp - Pd) / (kd < 0.5 ? 42.0 : 22.0));          // nk5 = 場面が暗いほど 1（夜の粉は場の光を受けて自分で淡く光る）
if (kd > 0.5) { float s5 = UV.y * 0.5 + 0.5; float x5 = UV.x; float4 a1 = Texture2DSample(Noise, NoiseSampler, float2(s5 * 0.34 - age * 0.42 + r1 * 7.1, x5 * 0.17 + r2 * 3.3)); float4 a2 = Texture2DSample(Noise, NoiseSampler, float2(s5 * 0.62 - age * 0.70 + r2 * 5.7, x5 * 0.30 + r1 * 2.9)); float4 a3 = Texture2DSample(Noise, NoiseSampler, float2(s5 * 1.9 - age * 1.3 + r1 * 3.1, x5 * 0.85 + r2 * 9.0)); float d5 = a1.b * 0.44 + a2.r * 0.28 + a1.r * 0.16 + a3.r * 0.22 - 0.05; float ax5 = saturate(1.0 - x5 * x5);
 float th = 0.20 + 0.34 * s5 + 0.24 * age - 0.16 * ax5; float den = smoothstep(th, th + 0.44, d5) * smoothstep(0.0, 0.05, s5) * pow(saturate(1.0 - s5), 0.75) * smoothstep(0.0, 0.70, ax5); float core = saturate(den * (1.25 - s5)); float3 c = lerp(white, t0, 0.12 + 0.22 * s5) * (lit * lerp(0.80, 1.20, core) + glow5 * (0.20 + 1.25 * nk5) * lerp(0.7, 1.3, core)); return float4(c * (kd > 1.5 ? 1.12 : 1.0), saturate(den * al5 * soft * (kd > 1.5 ? 1.05 : 0.90)) * P2); }
float2 q = UV; float sg = r3 > 0.5 ? 1.0 : -1.0; float4 n1 = Texture2DSample(Noise, NoiseSampler, float2(q.x * 0.24 * sg + r1 * 7.1 + P0 * 0.030, q.y * 0.10 + r2 * 3.3 - P0 * 0.035)); float4 n2 = Texture2DSample(Noise, NoiseSampler, float2(q.x * 0.58 + r2 * 5.7 - P0 * 0.045, q.y * 0.25 * sg + r1 * 2.9 - P0 * 0.07));
float d5 = n1.r * 0.55 + n2.r * 0.45; float ev = saturate(1.0 - dot(q, q)); float up5 = saturate(0.5 + 0.5 * q.y); float th = lerp(0.74, 0.30, pow(ev, 0.8)) + 0.16 * up5; float den = smoothstep(th, th + 0.42, d5) * smoothstep(0.0, 0.70, ev) * pow(1.0 - up5, 0.65) * 1.35; float top = saturate(0.55 + 0.45 * q.y + 0.6 * (d5 - 0.5));
float3 c = lerp(white, t0, 0.30) * (lit * lerp(0.62, 1.16, top) + glow5 * (0.12 + 1.05 * nk5) * top); return float4(c, saturate(den * al5 * soft * 0.34) * P2);"""
# ════ 杭が割れて落ちる塊: UV0 = (縁までの距離 cm, 杭の番号 × 4 + 種類 0 外の面・1 割れ口・2 細かい欠片) / UV1 = 中心 xy / UV2 = (中心 z, 乱数) / UV3 = (杭の乱数, 半径) / 色 = 回る軸 + 面の乱数。P1 = 場が消えてからの秒 ════
SHD_H = """float si5 = floor(UV.y * 0.25 + 0.0005); float kd = round(UV.y - si5 * 4.0); float4 S0 = SPS[(int)si5]; float tb5 = 0.42 * (1.0 - saturate(length(S0.xy) / 1400.0)) + 0.05 * UV3.x; float a5 = P1 - tb5; float r0 = round(UV2.y * 997.0) / 997.0; float r1 = frac(sin(r0 * 127.1 + si5 * 3.71) * 43758.5); float r2 = frac(sin(r0 * 269.5 + si5 * 1.93) * 23421.6); float r3 = frac(sin(r0 * 419.2 + si5 * 7.17) * 14375.9); float hh = saturate(UV2.x / max(S0.w, 1.0)); float dl5 = kd > 1.5 ? 0.02 + 0.09 * (1.0 - hh) : 0.085 * (1.0 - hh) + 0.030 * r1;
"""
SHD_WPO = """float4 fm5 = FMAP5(S0.xy); if (P1 < 0.0 || a5 < 0.0 || fm5.g < 0.5) { return float3(S0.xy, -80.0) - Lp; } float3 c = float3(UV1, UV2.x); float R = max(UV3.y, 0.5); float sm5 = saturate((46.0 - R) / 40.0);
float t = max(a5 - dl5, 0.0); float2 e = normalize(UV1 - S0.xy + (float2(r1, r2) - 0.5) * 44.0 + 1e-3); float3 v0 = float3(e * (lerp(40.0, 210.0, r2) * (0.55 + 0.75 * hh) * lerp(1.0, 1.7, sm5)), lerp(-20.0, 150.0, r3) * lerp(0.6, 1.5, sm5)); if (kd > 1.5) { v0 = float3(e * lerp(90.0, 420.0, r2), lerp(60.0, 380.0, r3)); }
float g = 1650.0; float zr = max(R * 0.36, 1.6); float disc = v0.z * v0.z + 2.0 * g * max(c.z - zr, 0.0); float tl = (v0.z + sqrt(max(disc, 0.0))) / g; float vb = max(g * tl - v0.z, 0.0) * lerp(0.10, 0.26, r1); float tb2 = 2.0 * vb / g; float u5 = max(t - tl, 0.0); float te1 = t < tl ? t : tl + 0.20 * (1.0 - exp(-5.0 * u5));
float3 p = float3(c.xy + v0.xy * te1, t < tl ? c.z + v0.z * t - 0.5 * g * t * t : min(zr, c.z) + (u5 < tb2 ? vb * u5 - 0.5 * g * u5 * u5 : 0.0)); float3 a = normalize(Vc.rgb * 2.0 - 1.0 + 1e-3); float ang = te1 * lerp(1.2, 6.5, r3) * lerp(0.8, 2.2, sm5) * (r1 > 0.5 ? 1.0 : -1.0); float3 q = Lp - c; float cs = cos(ang); float sn = sin(ang); q = q * cs + cross(a, q) * sn + a * (dot(a, q) * (1.0 - cs));
float lf = lerp(0.36, 0.54, r2) - (kd > 1.5 ? 0.08 : 0.0); float x = saturate((a5 - lf) / 0.20); float sk = 1.0 - x * x; if (kd > 1.5) { sk *= step(1e-4, t); } return float3(p.xy, p.z + fm5.r) + q * sk - Lp;"""
SHD = """float3 v = normalize(V); float3 tm = Team3.rgb; float3 t0 = IC.tint(tm); float3 white = float3(0.88, 0.95, 1.0); float3 sun = normalize(SunD.xyz); float px = max(Pd * 0.00075, 0.05); float rn = Vc.a; float cut = step(0.5, kd); float d = UV.x; float nk5 = 0.68 * smoothstep(0.30, 0.62, 0.20 * GLU / max(glow5, 1e-4));
float3 n = normalize(cross(ddx(Wp), ddy(Wp))); n = dot(n, v) < 0.0 ? -n : n; float ndl = saturate(dot(n, sun)); float cosv = saturate(dot(n, v)); float Fr = 0.05 + 0.95 * pow(1.0 - cosv, 5.0); float3 amb = SkyC.rgb * 0.80 + SunC.rgb * 0.22;
float3 q5 = Lp - float3(UV1, UV2.x); float3 na = abs(normalize(N)) + float3(0.011, 0.0, 0.023); float2 u5 = na.z > max(na.x, na.y) ? q5.xy : (na.x > na.y ? q5.yz : q5.xz); float isz = max(UV3.y * 2.6, 40.0); float4 ff = Texture2DSampleLevel(X5Fct, X5FctSampler, u5 / isz + float2(r0 * 7.3, r1 * 3.7), max(log2(max(Pd * 0.70 / isz, 0.35)), 0.0));
float s5 = saturate(0.30 + 0.44 * dot(n, normalize(sun * 0.8 + float3(0.0, 0.0, 0.6))) + 0.44 * (rn - 0.5) + 0.62 * (ff.a - 0.5) + 0.10 * cut); s5 = saturate(s5 * lerp(1.0, 0.74, smoothstep(2.0, max(UV3.y * 0.5, 6.0), d)));
float dy5 = 1.0 - nk5 / 0.68; float rd5 = saturate((t0.r - t0.b) * 1.5); float3 t2 = lerp(t0, white, 0.10 + lerp(0.04, 0.08, rd5) * dy5); float3 cD = t0 * lerp(t0, float3(1.0, 1.0, 1.0), 0.10 + 0.10 * dy5) * amb * lerp(0.42, lerp(0.50, 0.52, rd5), dy5) * lerp(float3(1.10, 0.92, 1.0), float3(1.0, 1.0, 1.0), rd5); float3 cM = t2 * lerp(t0, float3(1.0, 1.0, 1.0), 0.16 + lerp(0.22, 0.26, rd5) * dy5) * lerp(float3(1.16, 0.94, 1.0), float3(1.0, 1.0, 1.0), rd5) * (amb * 0.86 + SunC.rgb * (ndl * 0.18)); float3 cL = lerp(t0, white, lerp(0.40, 0.50, rd5)) * (amb * 0.86 + SunC.rgb * (ndl * 0.36)); float3 acc = s5 < 0.5 ? lerp(cD, cM, smoothstep(0.02, 0.50, s5)) : lerp(cM, cL, smoothstep(0.50, 1.0, s5));
acc += t0 * lerp(t0, float3(1.0, 1.0, 1.0), 0.10) * (glow5 * nk5 * (0.30 + 1.9 * s5 * s5 + 0.8 * ff.b * ff.b)); { float rk5 = saturate((t0.r - t0.b) * 1.5) * nk5 / 0.68; float i5 = acc.r / max(glow5, 1e-4); float3 rp5 = i5 < 1.0 ? lerp(float3(0.62, 0.012, 0.085), float3(1.0, 0.060, 0.215), smoothstep(0.10, 1.0, i5)) : lerp(float3(1.0, 0.060, 0.215), float3(1.06, 0.36, 0.56), smoothstep(1.0, 2.7, i5)); acc = lerp(acc, rp5 * acc.r, 0.80 * rk5); }
acc = lerp(acc, lerp(t0, white, lerp(0.52, 0.54, rd5)) * (amb * (0.62 + 0.40 * ff.a) + SunC.rgb * (ndl * 0.40) + glow5 * nk5 * 0.55), (0.34 + 0.30 * ff.b) * cut); acc += lerp(t0, white, 0.45) * (amb + glow5 * nk5) * (0.30 * ff.b * ff.b);
float ln = 1.0 - smoothstep(max(px * 0.5, 0.35), max(px * 1.5, 1.1), d); float cat = 0.40 + 0.60 * pow(saturate(dot(n, normalize(v + sun))), 3.0); acc += lerp(t0, white, 0.72) * (amb * 0.85 + SunC.rgb * 0.30 + glow5 * nk5 * 0.9) * (ln * cat * (0.45 + 0.75 * r1));
float glt = pow(saturate(dot(reflect(-v, normalize(n + float3(ff.r - 0.5, ff.g - 0.5, 0.0) * 0.55)), sun)), 40.0); acc += white * SunC.rgb * min(glt * 2.4, 1.1) + (SkyC.rgb * 1.15) * (Fr * 0.9);
float fl5 = exp(-max(a5, 0.0) / 0.055); float cr5 = 1.0 - smoothstep(0.0, max(px * 3.0, 3.4), d); acc += (t0 * 0.45 + 0.55) * min(glow5 * 2.2, GLU * 1.1) * (fl5 * (0.10 + 0.30 * s5 + 1.5 * cr5 * (0.35 + 0.65 * cut)));
return float4(acc, 1.0);"""
# ════ 弾の飛んだ跡: A0〜A7 = いま → 0.5 秒前の場所（撃った所からの差 cm・w = その場所に居たのは何秒前か）。P0 = 撃ってからの秒・P1 = 当たってからの秒 ════
XW = """struct XW { float4 at(float4 A[8], float u) { float x = saturate(u) * 6.9999; int i = (int)floor(x); float f = x - i; float4 a = A[max(i - 1, 0)]; float4 b = A[i]; float4 c = A[min(i + 1, 7)]; float4 d = A[min(i + 2, 7)]; return 0.5 * (2.0 * b + (c - a) * f + (2.0 * a - 5.0 * b + 4.0 * c - d) * f * f + (3.0 * b - a - 3.0 * c + d) * f * f * f); }
 float end(float4 A[8], float T) { float e = 1.0; [unroll] for (int k = 0; k < 7; k++) { if (T >= A[k].w && T < A[k + 1].w) { e = (k + (T - A[k].w) / max(A[k + 1].w - A[k].w, 1e-4)) / 7.0; } } return T <= 0.0 ? 0.0 : e; } };
XW W5; float4 AA[8]; AA[0] = A0; AA[1] = A1; AA[2] = A2; AA[3] = A3; AA[4] = A4; AA[5] = A5; AA[6] = A6; AA[7] = A7;
"""
WAKE_WPO = """float kd = round(UV2.x); float id = round(UV1.x); float r1 = UV1.y; float r2 = UV2.y; float r3 = UV3.x; float r4 = UV3.y; float3 camL = float3(dot(Ox, Cp - Wp), dot(Oy, Cp - Wp), dot(cross(Ox, Oy), Cp - Wp)) + Lp; float3 hid = float3(0.0, 0.0, -60.0) - Lp;
if (kd < 1.5) {
 float ux = min(UV.x, W5.end(AA, P0)); float3 q[2]; [unroll] for (int i = 0; i < 2; i++) { float u = ux + 0.02 * i; float4 c = W5.at(AA, u); float3 tg = W5.at(AA, u + 0.03).xyz - W5.at(AA, u - 0.03).xyz; tg = normalize(tg + (A7.xyz - A0.xyz) * 0.002 + float3(1e-3, 0.0, 0.0)); float3 rt = normalize(cross(float3(0.0, 0.0, 1.0), tg) + float3(1e-5, 0.0, 0.0)); float3 up = cross(tg, rt);
  float tb = P0 - c.w; float ds5 = length(c.xyz); float an = id * (kd < 0.5 ? 0.8976 : 3.1416) + ds5 * 0.0038 * lerp(0.80, 1.30, r2) + r1 * 1.1; float rd = kd < 0.5 ? lerp(24.0, 56.0, pow(saturate(u), 0.55)) * lerp(0.45, 1.20, r3) : lerp(10.0, 26.0, saturate(u)); rd *= 0.30 + 0.70 * smoothstep(0.0, 0.14, u); rd *= 1.0 + 0.16 * sin(ds5 * 0.031 + r4 * 6.2831853); q[i] = c.xyz + (rt * cos(an) + up * sin(an)) * rd; }
 float3 tg = normalize(q[1] - q[0] + float3(1e-4, 0.0, 0.0)); float3 cd = camL - q[0]; float ln = length(cd); float3 cv5 = cross(tg, cd / max(ln, 1.0)); float cl5 = max(length(cv5), 1e-3); float u = ux; float w = kd < 0.5 ? lerp(6.4, 1.2, u) * lerp(0.55, 1.45, r4) : lerp(40.0, 62.0, u) * lerp(0.8, 1.2, r3);
 w = max(w, ln * (kd < 0.5 ? 0.0021 : 0.004)) * (kd < 0.5 ? smoothstep(0.02, 0.20, cl5) : smoothstep(0.03, 0.30, cl5)); return q[0] + cv5 / cl5 * ((UV.y * 2.0 - 1.0) * w) - Lp;
}
float ps = 0.575; float cc = (P0 - id * 0.0125) / ps; float a = frac(cc) * ps; if (cc < 0.0 || a > 0.498 || P0 - a < 0.0) { return hid; }
float4 c = W5.at(AA, pow(a / 0.5, 0.83333)); float cy = floor(cc); float an = frac(r1 + cy * 0.381) * 6.2831853; float3 of = float3(cos(an) * 0.35, sin(an), 0.75 * cos(an * 1.7 + r2 * 6.0)) * lerp(12.0, 78.0, frac(r3 + cy * 0.618)); float3 p = c.xyz + of * (0.42 + 0.9 * a) + float3(0.0, 0.0, -70.0 * a * a); float3 f = camL - p; float ln = length(f); f /= max(ln, 1.0);
float ra = r2 * 30.0 + a * lerp(-9.0, 9.0, r4); float3 rt = normalize(cross(float3(0.0, 0.0, 1.0), f) + float3(1e-5, 0.0, 0.0)); float3 up = cross(f, rt); float2 xy = float2(UV.x * cos(ra) - UV.y * sin(ra), UV.x * sin(ra) + UV.y * cos(ra)); float z = max(lerp(1.3, 4.2, r4 * r4), ln * 0.0011) * saturate(1.0 - pow(a / 0.32, 1.6)) * smoothstep(150.0, 320.0, ln); return p + (rt * xy.x + up * xy.y) * z - Lp;"""
WAKE = """float kd = round(UV2.x); float3 lime = Col.rgb * float3(0.92, 1.18, 0.35); float3 pale = float3(0.80, 1.0, 0.42); float3 dark = float3(0.030, 0.42, 0.020); float u = UV.x; float ph = P1 > 0.0 ? saturate(1.0 - P1 / (kd > 1.5 ? 0.18 : 0.30)) : 1.0; float r2 = UV2.y; float r3 = UV3.x;
if (kd > 1.5) { float q = abs(UV.x) + abs(UV.y); float ed = smoothstep(0.55, 0.95, q) * step(q, 1.0); return float4(lerp(lime * 2.0, pale * 5.0, saturate(0.35 * r3 + 0.6 * ed)), step(q, 1.0) * (0.55 + 0.45 * ed) * ph * lerp(1.0, P2, 0.35)); }
float tb = P0 - W5.at(AA, u).w; float e = abs(UV.y * 2.0 - 1.0); float den5 = saturate(0.0045 / max(length(float2(ddx(u), ddy(u))), 1e-5)); float hd = pow(saturate(1.0 - u * 1.36), kd < 0.5 ? 1.20 : 1.5) * smoothstep(0.0, 0.05, u) * den5 * smoothstep(-0.002, 0.10, W5.end(AA, P0) - u + 0.10 * step(0.999, W5.end(AA, P0))); float4 n = Texture2DSample(Noise, NoiseSampler, float2(tb * 1.5 + r2 * 3.0, UV.y * 0.30 + r3 * 2.0 + UV1.x * 0.37));
if (kd < 0.5) { float cr = 1.0 - smoothstep(0.16, 0.50, e); float gl = pow(1.0 - e, 2.2); float br = 0.45 + 0.85 * smoothstep(0.30, 0.72, n.b); float k = saturate(1.0 - u * 1.25); return float4(lerp(dark * 1.4, lerp(lime * 2.0, pale * 5.6, saturate(cr * k * br * 0.75)), saturate(0.25 + 1.1 * k)), saturate(cr * 0.92 * br + gl * 0.34) * hd * ph * P2); }
float st = smoothstep(0.30 + 0.34 * u, 0.86, n.b * 0.75 + 0.35 * (1.0 - e)); float bd = pow(saturate(1.0 - e * e), 1.2); return float4(lerp(dark * 1.6, lime * 1.9, saturate(1.15 - 1.3 * u + 0.5 * st)), saturate(bd * (0.10 + 0.62 * st)) * hd * ph * 0.62 * P2);"""
# ════ 弾の出る瞬間（P0 = 撃ってからの秒）と溜め（P1 = 押している秒・P0 < 0）: UV2.x = 0 開く花びら / 1 よじれた輪 / 2 前へ散る火の粉 / 3 閃き / 4 巻き込まれる糸 / 5 小さな結晶 ════
CAST_WPO = """float kd = round(UV2.x); float id = round(UV1.x); float r1 = UV1.y; float r2 = UV2.y; float r3 = UV3.x; float r4 = UV3.y; float3 camL = float3(dot(Ox, Cp - Wp), dot(Oy, Cp - Wp), dot(cross(Ox, Oy), Cp - Wp)) + Lp; float3 hid = float3(-80.0, 0.0, 0.0) - Lp; float T = P0; float on = step(0.0, P0);
if (kd < 0.5) { float k5 = floor(id / 4.0 + 0.01); float f5 = id - 4.0 * k5; float t = saturate(T / lerp(0.18, 0.34, r1)); if (on < 0.5 || t >= 1.0) { return hid; } float o = J.eo(t * 1.5); float a = (k5 + 1.30 * (r1 - 0.5)) / 15.0 * 6.2831853 + 0.5 * t; float3 rd = float3(0.0, cos(a), sin(a)); float3 td = float3(0.0, -sin(a), cos(a)); float3 d = normalize(rd + float3(lerp(1.7, lerp(0.95, -0.35, r4), o), 0.0, 0.0) + td * (0.7 * (r3 - 0.5))); float3 nn = cross(d, td);
 float L = lerp(12.0, 60.0, r2 * r2 * r2) * o * (1.0 - J.eio(saturate((t - 0.40) / 0.60))); float W = L * lerp(0.055, 0.115, r3) + 0.8; float an = (f5 + 0.5 * UV.y) * 1.5707963 + r4 * 6.28 + 2.2 * t; float rg = step(0.1, abs(UV.y)); return rd * (14.0 + lerp(22.0, 78.0, r4) * o) + float3(lerp(6.0, 74.0, r3) * o, 0.0, 0.0) + d * (UV.x * L) + (td * cos(an) + nn * (sin(an) * 0.72)) * (rg * W) - Lp; }
if (kd < 1.5) { float t = saturate(T / (0.22 + 0.08 * id)); if (on < 0.5 || t >= 1.0) { return hid; } float a = UV.x * 6.2831853; float o = J.eo(t); float R = lerp(12.0, lerp(74.0, 50.0, id), o) * (1.0 + 0.045 * sin(a * 5.0 + T * 18.0 + id * 2.0)); float3 rd = float3(0.0, cos(a), sin(a)); float3 p = rd * R + float3(lerp(6.0, id > 0.5 ? 60.0 : -8.0, o) + 5.0 * sin(a * 3.0 - T * 14.0 + id), 0.0, 0.0); float3 cd = camL - p; float ln = length(cd); float3 tg = float3(0.0, -sin(a), cos(a)); float3 sd = normalize(cross(tg, cd / max(ln, 1.0)) + float3(1e-4, 0.0, 0.0)); float th = pow(saturate(0.5 + 0.5 * sin(a * 2.0 - T * 26.0 + id * 2.0)), 1.6) * saturate(0.35 + 0.65 * sin(a * 3.0 + id * 1.7 + T * 9.0)); return p + sd * ((UV.y * 2.0 - 1.0) * max(lerp(5.0, 1.6, t) * (0.10 + 0.90 * th), ln * 0.0010)) - Lp; }
if (kd < 2.5) { float t = saturate(T / lerp(0.20, 0.44, r2)); if (on < 0.5 || t >= 1.0) { return hid; } float a = r1 * 6.2831853; float3 d = normalize(float3(1.0, cos(a) * lerp(0.12, 0.85, r3), sin(a) * lerp(0.12, 0.85, r3))); float o = J.eo(t); float3 p = d * (18.0 + lerp(60.0, 330.0, r4) * o); float3 cd = camL - p; float ln = length(cd); float3 cv5 = cross(d, cd / max(ln, 1.0)); float cl5 = max(length(cv5), 1e-3); float Ls = lerp(34.0, 6.0, t) * lerp(0.6, 1.3, r2); return p + d * (UV.x * Ls * 0.5) + cv5 / cl5 * (UV.y * max(lerp(2.6, 0.8, t), ln * 0.0012)) - Lp; }
if (kd < 3.5) { if (on < 0.5) { if (P1 <= 0.0) { return hid; } float3 f0 = normalize(camL); float3 r0 = normalize(cross(float3(0.0, 0.0, 1.0), f0) + float3(1e-5, 0.0, 0.0)); return (r0 * UV.x + cross(f0, r0) * UV.y) * (46.0 * J.eo(P1 / 0.24)) - f0 * 6.0 - Lp; } if (T > 0.16) { return hid; } float3 f = normalize(camL - float3(12.0, 0.0, 0.0)); float3 rt = normalize(cross(float3(0.0, 0.0, 1.0), f) + float3(1e-5, 0.0, 0.0)); float3 up = cross(f, rt); return float3(12.0, 0.0, 0.0) + (rt * UV.x + up * UV.y) * (125.0 * (0.6 + 0.4 * J.eo(T / 0.10))) + f * 20.0 - Lp; }
float ck = J.eo(P1 / 0.28); if (P1 <= 0.0 || on > 0.5) { return hid; }
if (kd < 4.5) { float3 q[2]; float cc = P1 / 0.40 + r1; float x = frac(cc); if (P1 - x * 0.40 < -0.10) { return hid; } [unroll] for (int i = 0; i < 2; i++) { float y = saturate(x * 1.24 - 0.24 * (1.0 - UV.x) + 0.02 * i); float a = id / 8.0 * 6.2831853 + r2 * 0.8 + y * y * 5.2; float R = lerp(lerp(50.0, 92.0, r3), 7.0, pow(y, 1.6)); q[i] = float3(lerp(58.0, 0.0, y) * (r4 * 2.0 - 1.1), cos(a) * R, sin(a) * R); }
 float3 tg = normalize(q[1] - q[0] + float3(1e-4, 0.0, 0.0)); float3 cd = camL - q[0]; float ln = length(cd); float3 cv5 = cross(tg, cd / max(ln, 1.0)); float cl5 = max(length(cv5), 1e-3); return q[0] + cv5 / cl5 * ((UV.y * 2.0 - 1.0) * max(0.5 + 3.1 * UV.x * UV.x, ln * 0.0011)) - Lp; }
float b = P1 * 2.6; float c = P1 * 1.7; float3 g = Lp; g = float3(g.x * cos(b) - g.y * sin(b), g.x * sin(b) + g.y * cos(b), g.z); g = float3(g.x, g.y * cos(c) - g.z * sin(c), g.y * sin(c) + g.z * cos(c)); return g * ((0.050 + 0.085 * ck) * (1.0 + 0.10 * sin(P1 * 21.0))) - Lp;"""
CAST = """float kd = round(UV2.x); float T = max(P0, 0.0); float3 v = normalize(V); float3 lime = Col.rgb * float3(0.92, 1.18, 0.35); float3 pale = float3(0.80, 1.0, 0.42); float3 deep = float3(0.010, 0.20, 0.036); float3 kl = normalize(float3(-0.45, -0.35, 0.82));
if (kd < 0.5 || kd > 4.5) { float3 n = normalize(cross(ddx(Wp), ddy(Wp))); n = dot(n, v) < 0.0 ? -n : n; float df = saturate(dot(n, kl) * 0.6 + 0.4); float sp = pow(saturate(dot(reflect(-v, n), kl)), 12.0); float fr = pow(1.0 - saturate(dot(n, v)), 2.0);
 if (kd > 4.5) { float e = min(UV.x, min(UV.y, 1.0 - UV.x - UV.y)); float ln = 1.0 - smoothstep(0.012, 0.012 + max(fwidth(e) * 1.3, 0.002), e); float ck = saturate(P1 / 0.20); float cn = pow(saturate(dot(n, v)), 2.6) * (0.72 + 0.28 * sin(P1 * 21.0)); float3 g5 = lerp(deep * 1.7, lime * 1.45, smoothstep(0.12, 0.86, df)); g5 = lerp(g5, lime * 2.4, fr * 0.55); g5 = lerp(g5, pale * 6.0, saturate(cn * 0.62 + sp)); return float4(lerp(g5, pale * 4.6, ln * 0.34), saturate(0.50 + 0.34 * cn + 0.40 * fr + 0.24 * ln + sp) * ck * P2); }
 float t = saturate(T / lerp(0.18, 0.34, UV1.y)); float e = abs(UV.y) / max(min(UV.x / 0.30, (1.0 - UV.x) / 0.70), 0.02); float we = max(fwidth(e), 0.004); float ed = smoothstep(1.0 - max(2.0 * we, 0.07), 1.0 - 0.4 * we, e) * saturate(0.30 / we); float tp = UV.x * UV.x; float3 c = lerp(deep * 1.5, lime * 1.55, saturate(df * df * 1.25)); c = lerp(c, pale * 3.4, saturate(tp * 0.55 + ed * (0.15 + 0.75 * df))); c = lerp(c, pale * 6.5, saturate(sp * 1.2)); float gone = smoothstep(t * 1.30 - 0.32, t * 1.30 - 0.02, UV.x); return float4(c, saturate(0.26 + 0.40 * df + 0.35 * tp + 0.35 * ed + sp + 0.25 * fr) * gone * (1.0 - smoothstep(0.80, 1.0, t)) * P2); }
if (kd < 1.5) { float id = round(UV1.x); float t = saturate(T / (0.22 + 0.08 * id)); float a = UV.x * 6.2831853; float e = abs(UV.y * 2.0 - 1.0); float run = pow(saturate(0.5 + 0.5 * sin(a * 2.0 - T * 26.0 + id * 2.0)), 1.6) * saturate(0.35 + 0.65 * sin(a * 3.0 + id * 1.7 + T * 9.0)); float cr = 1.0 - smoothstep(0.22, 0.60, e); float gl = pow(1.0 - e, 2.0); return float4(lerp(lime * 2.0, pale * 6.0, saturate(cr * run * 1.2)), saturate(cr * (0.10 + 0.80 * run) + gl * 0.22 * run) * pow(1.0 - t, 1.5) * P2); }
if (kd < 2.5) { float t = saturate(T / lerp(0.20, 0.44, UV2.y)); float e = 1.0 - abs(UV.y); return float4(lerp(lime * 2.2, pale * 6.0, saturate(UV.x * 0.5 + 0.5)), saturate(e * 1.5) * smoothstep(-1.0, 0.45, UV.x) * (1.0 - smoothstep(0.55, 1.0, UV.x + 0.35 * abs(UV.y))) * (1.0 - t * t) * P2); }
if (kd < 3.5) { float q = length(UV); float g = pow(saturate(1.0 - q), 2.4); float a = atan2(UV.y, UV.x + 1e-4); float ry = pow(saturate(0.5 + 0.5 * sin(a * 7.0 + 0.7)), 3.0) * saturate(0.25 + 0.75 * sin(a * 3.0 + 2.1)) * pow(saturate(1.0 - q * (1.05 + 0.35 * sin(a * 5.0))), 1.8); float en = P0 < 0.0 ? 0.62 * saturate(P1 / 0.24) * (0.80 + 0.20 * sin(P1 * 21.0)) : smoothstep(0.0, 0.02, T) * exp(-T / 0.050) * (1.0 - smoothstep(0.11, 0.16, T)); return float4(lerp(lime * 2.0, pale * 6.0, saturate(g * 1.4)), saturate(g * 0.80 + ry * 0.34 * step(0.0, P0)) * en * P2); }
float e = abs(UV.y * 2.0 - 1.0); float cr = 1.0 - smoothstep(0.15, 0.55, e); float x = frac(P1 / 0.40 + UV1.y); return float4(lerp(lime * 1.7, pale * 5.6, saturate(cr * pow(UV.x, 2.0) * 1.1)), saturate(cr * 0.80 + pow(1.0 - e, 2.0) * 0.30) * pow(UV.x, 2.1) * smoothstep(0.0, 0.18, x) * smoothstep(1.0, 0.88, x) * saturate(P1 / 0.12) * P2);"""

def nc(s):
    """式の中の説明（// から行の終わりまで）を取る = UE の材に日本語を渡さない"""
    return re.sub(r"//[^\n]*", "", s)

# 光を受ける不透明の材の出口（UE）: 式 1 つから 色と抜き・法線（世界）・粗さ・遮り・発光
NR5 = "{ float nr5 = saturate((t0.r - t0.b) * 1.5) * (1.0 - dn5); em = em * (1.0 + 0.12 * (1.0 - dn5) + 0.45 * nr5 * dk5) + em.r * nr5 * float3(-0.06, 0.055, 0.115); }"      # 夜の赤だけ: 自分の光を 薄い紅へ
MUL5 = "lerp(lerp(t0 * 0.86 + 0.32, lerp(t0 * 0.46 + 0.62, float3(1.18, 0.50, 0.66), dk5), saturate((t0.r - t0.b) * 1.5)), lerp(float3(1.0, 1.0, 1.0), cmp5, KC * kcw), dn5)"      # 基の色に掛ける（昼 = 日の色の打ち消し・夜 = チームの色を少し）
FRO5 = "lerp(lerp(t0 * 0.90 + 0.26, lerp(float3(1.30, 0.98, 1.36), float3(1.70, 0.92, 1.26), dk5), 0.85 * saturate((t0.r - t0.b) * 1.5)), float3(0.80, 0.94, 1.0), 0.80 * dn5)"      # 霜の自分の光の色
# 自分の光の戻し: 光を受ける材では UE が発光に材の陰り（AO）を掛ける（2026-12-23・陰り 0 の計器の床が真っ黒 = 発光も 0）。昼はそのまま・夜は割り戻す（氷の割れ目の内の光が痩せない）
EMAO = "lerp(max(saturate(ao), 0.30), 1.0, dn5)"
# 夜のきらめき: 月は弱い（日の 1/7）ので、小さい面のきらめきだけは自分の光で起こす
GLI5 = "(lerp(SunC.rgb, float3(sl5, sl5, sl5), 0.8) * 3.0 + float3(0.90, 0.95, 1.0) * (GLU * 0.85 * (1.0 - dn5)))"
OUT_LIT = ("""
NR5_ float3 v5 = normalize(V); float gl5 = pow(saturate(dot(NWG, normalize(v5 + SunD.xyz))), 260.0) * glint; oNw = NW; oRo = saturate(ro); oAo = saturate(ao); oEm = (em + FRO5_ * (glow5 * KE * KW * fro5 * saturate(ao)) + GLI5_ * gl5) / EMAO_; return float4(saturate(base * MUL5_ * KB) * lerp(0.62, 1.0, saturate(ao)), mask);
""").replace("MUL5_", MUL5).replace("FRO5_", FRO5).replace("NR5_", NR5).replace("GLI5_", GLI5).replace("EMAO_", EMAO)
_ROT = "normalize(normalize(Ox) * %s.x + normalize(Oy) * %s.y + float3(0.0, 0.0, 1.0) * %s.z)"
_P = dict(P0=-1.0, P1=-1.0, P2=1.0, P3=0.0)      # 既定 = まだ出ていない（材の数が届く前の 1 コマに出さない）
_I = dict(KB=0.58, KC=1.04, KD=0.78, KE=1.0, KU=1.0, KW=0.62, KL=1.0)      # 氷の調子: 基の明るさ・日の色の打ち消し・しみの深さ・自分の光・すき間と横の面の光
_C = dict(Col=(1.0, 0.16, 0.20, 1.0))
_T4 = "float4 Team3 = Col;\n"
LITOUT = [("oNw", 3), ("oRo", 1), ("oAo", 1), ("oEm", 3)]
MATS = {
    "X5Film": dict(lit5=True, masked=True, code=nc(UE_L + NEU + _T4 + ICEC + T5 + DECL + FILM + OUT_LIT.replace("NWG", _ROT % ("gdir", "gdir", "gdir")).replace("NW", _ROT % ("n", "n", "n"))), outs=LITOUT,
                   inputs=["UV", "V", "Pd", "Ox", "Oy", "Exk"], tex=["X5MacA", "X5MacB", "X5Crk", "X5Ctr", "Noise", "X5SlA", "X5SlB"], params=dict(_P, **_I), vparams=dict(_C), wpo=nc(FILM_WPO), wpo_inputs=["Lp"], wpo_local=True, team=False, usage="mesh"),
    "X5Chunk": dict(prev=("P0", "P1"), lit5=True, onesided=True, code=nc(UE_L + NEU + _T4 + ICEC + T5 + DECL + CHUNK + OUT_LIT.replace("NWG", _ROT % ("gdir", "gdir", "gdir")).replace("NW", "n")), outs=LITOUT,
                    inputs=["UV", "UV1", "UV2", "UV3", "N", "V", "Vc", "Lp", "Pd", "Ox", "Oy", "Exk"], tex=["X5Fct"], params=dict(_P, **_I), vparams=dict(_C), wpo=nc(T5 + CHUNK_WPO), wpo_inputs=["UV", "UV1", "UV3", "Vc", "Lp"], wpo_local=True, team=False, usage="mesh"),
    "X5Slab": dict(prev=("P0", "P1"), lit5=True, onesided=True, code=nc(UE_L + NEU + _T4 + ICEC + T5 + DECL + SLAB + OUT_LIT.replace("NWG", _ROT % ("gdir", "gdir", "gdir")).replace("NW", "n")), outs=LITOUT,
                   inputs=["UV", "UV1", "UV2", "UV3", "N", "V", "Vc", "Lp", "Pd", "Ox", "Oy", "Exk"], tex=["Noise", "X5Crk", "X5Fct"], params=dict(_P, **_I), vparams=dict(_C), wpo=nc(T5 + SLAB_WPO), wpo_inputs=["UV", "UV1", "UV2", "Vc", "Lp"], wpo_local=True, team=False, usage="mesh"),
    "X5Spike": dict(vel=0.50, prev=("P0", "P1"), raw=True, onesided=True, table=True, code=nc(UE_L + NEUR + _T4 + ICEC + FSPH + SPIKE), inputs=["UV", "V", "Lp", "Wp", "Pd", "Exk"], tex=["X5Fct"], params=dict(_P, KN=0.80, KA5=0.90, KG=0.32, KF=1.0, KR=1.6, KL=1.0, KT=1.0), vparams=dict(_C, H0=(0.0, 0.0, 0.0, 0.0), H1=(0.0, 0.0, 0.0, 0.0), H2=(0.0, 0.0, 0.0, 0.0), H3=(0.0, 0.0, 0.0, 0.0)), wpo=nc(T5 + SPIKE_WPO), wpo_inputs=["UV", "UV1", "UV2", "UV3", "Lp"], wpo_local=True, team=False, usage="mesh", nf=(70.0, 150.0)),
    "X5Wall": dict(fade=True, vel=0.50, raw=True, code=nc(UE_L + NEUR + "float4 Team3 = float4(Team, 1.0);\n" + ICEC + WLH + WALL), inputs=["UV", "UV1", "UV2", "UV3", "N", "V", "Lp", "Tm", "Ox", "Pd", "Vc", "Wp", "Team", "Exk"], tex=["Noise", "X5Fct", "X5Crk", "X5WlR"], params=dict(Phase=0.0, Grow=0.0, Flash=0.0, EdgeL=0.0, EdgeR=0.0, KN=0.70, KL=1.0, KM=1.60), vparams=dict({"Hit%d" % i: (0.0, 0.0, 0.0, -99.0) for i in range(4)}, EdgeT=(-99.0, -99.0, 0.0, 0.0)), team=True, usage="mesh", nf=(70.0, 150.0)),
    "X5Brk": dict(vel=0.55, raw=True, onesided=True, code=nc(UE_L + NEUR + "float4 Team3 = float4(Team, 1.0);\n" + ICEC + WLH + BRK), inputs=["UV", "UV1", "UV2", "V", "N", "Ox", "Wp", "Lp", "Pd", "Vc", "Team", "Exk"], tex=["X5Fct", "X5Crk", "Noise"], params=dict(P0=9.0, P1=0.0, P2=0.0, P3=0.0, KN=0.70, KL=1.0), vparams=dict(_C), wpo=nc(BRK_WPO), wpo_inputs=["UV", "UV1", "UV2", "UV3", "Lp", "Vc", "Wp", "Cp", "Ox", "Oy"], wpo_local=True, team=True, usage="mesh", nf=(70.0, 150.0)),
    "X5Rime": dict(prev=("P0", "P1"), raw=True, opaque=True, onesided=True, code=nc(UE_L + NEUR + _T4 + ICEC + RIME), inputs=["UV", "UV1", "UV2", "UV3", "V", "Lp", "Wp", "Pd", "Exk"], tex=[], params=dict(_P, Sc=2.7, KN=0.80, KL=1.0), vparams=dict(Col=(0.40, 0.70, 1.0, 1.0)), wpo=nc(T5 + RIME_WPO), wpo_inputs=["UV", "UV1", "UV2", "UV3", "Vc", "Lp"], wpo_local=True, team=False, usage="mesh"),
    "X5Frst": dict(prev=("P0", "P1"), raw=True, onesided=True, code=nc(UE_L + NEUR + _T4 + ICEC + FRST), inputs=["UV", "UV1", "UV2", "UV3", "V", "Vc", "Pd", "Ox", "Oy", "Exk"], tex=["X5Frs"], params=dict(_P, Sc=2.7, KN=0.80, KL=1.0), vparams=dict(Col=(0.40, 0.70, 1.0, 1.0)), wpo=nc(T5 + RIME_WPO), wpo_inputs=["UV", "UV1", "UV2", "UV3", "Vc", "Lp"], wpo_local=True, team=False, usage="mesh"),
}
MATS["X5Rime"]["vparams"]["Vel"] = (0.0, 0.0, 0.0, 0.0)
MATS["X5Frst"]["vparams"]["Vel"] = (0.0, 0.0, 0.0, 0.0)
MATS["X5SpikeO"] = dict(MATS["X5Spike"], opaque=True)
MATS["X5Shd"] = dict(prev=("P0", "P1"), raw=True, opaque=True, onesided=True, table=True, code=nc(UE_L + NEUR + _T4 + ICEC + SHD_H + SHD), inputs=["UV", "UV1", "UV2", "UV3", "N", "V", "Vc", "Lp", "Wp", "Pd", "Exk"], tex=["X5Fct"], params=dict(_P, KN=0.80, KL=1.0), vparams=dict(_C), wpo=nc(SHD_H + SHD_WPO), wpo_inputs=["UV", "UV1", "UV2", "UV3", "Vc", "Lp"], wpo_local=True, team=False, usage="mesh")
_G = dict(Col=(1.0, 0.62, 0.16, 1.0), Ex=(134.0, 85.0, 36.0, 1.0), Vel=(0.0, 0.0, 0.0, 0.0)); _Q = dict(P0=0.0, P1=0.0, P2=1.0, P3=0.0)
_L = dict(Col=(0.445, 1.0, 0.065, 1.0), Ex=(134.5, 85.5, 36.0, 1.0), Lag=(0.0, 0.0, 0.0, 0.0))
_VS = ["UV", "UV1", "UV2", "UV3", "Lp", "Wp", "Cp", "Ox", "Oy"]
_A8 = {"A%d" % i: (0.0, 0.0, 0.0, 9.0) for i in range(8)}      # 飛んだ跡の道（w = 何秒前か・9 = まだ無い）
MATS.update({
    "X5Od": dict(vel=0.70, code=nc(OD_RAMP + OD_HEAD + OD), inputs=["UV", "UV1", "UV2", "UV3", "Pd"], tex=["Noise"], params=dict(_Q), vparams=dict(_G), wpo=nc(OD_PATH + OD_HEAD + OD_WPO), wpo_inputs=_VS, wpo_local=True, team=False, usage="mesh", nf=(70.0, 170.0)),
    "X5OdGlow": dict(code=nc(OD_GLOW), inputs=["Lp", "Wp", "Cp", "Ox", "Oy", "Pd", "Sdp"], tex=["Noise"], params=dict(_Q), vparams=dict(_G), team=False, usage="mesh", nf=(1.0, 2.0), onesided=True, nodepth=True),
    "X5OdPool": dict(code=nc(OD_RAMP + OD_POOL), inputs=["UV"], tex=["Noise"], params=dict(_Q), vparams=dict(_G), team=False, usage="mesh", nf=(60.0, 140.0)),
    "X5Jelly": dict( code=nc(JX + JELLY), inputs=["UV", "UV1", "UV2", "UV3", "V", "Vc", "Wp", "Pd", "Sdp"], tex=["Noise"], params=dict(P0=0.0, P1=0.0, P2=1.0, P3=1.0), vparams=dict(_L), wpo=nc(JX + JELLY_WPO), wpo_inputs=_VS, wpo_local=True, team=False, usage="mesh", nf=(70.0, 170.0)),
    "X5JHit": dict( code=nc(JX + HIT), inputs=["UV", "UV1", "UV2", "UV3", "V", "N", "Wp", "Ox", "Oy"], tex=["Noise"], params=dict(_Q), vparams=dict(_L), wpo=nc(JX + HIT_WPO), wpo_inputs=_VS, wpo_local=True, team=False, usage="mesh", nf=(70.0, 170.0)),
    "X5Vap": dict(raw=True, code=nc(UE_L + NEUR + _T4 + ICEC + T5 + VAP_H + VAP), inputs=["UV", "UV1", "UV2", "UV3", "Vc", "V", "Wp", "Pd", "Sdp", "Exk"], tex=["Noise"], params=dict(_P, KN=0.90, KL=1.0), vparams=dict(_C), wpo=nc(T5 + VAP_H + VAP_WPO), wpo_inputs=_VS + ["Vc"], wpo_local=True, team=False, usage="mesh", nf=(170.0, 260.0)),
    "X5Wake": dict( code=nc(JX + XW + WAKE), inputs=["UV", "UV1", "UV2", "UV3"], tex=["Noise"], params=dict(_Q), vparams=dict(_L, **_A8), wpo=nc(JX + XW + WAKE_WPO), wpo_inputs=_VS, wpo_local=True, team=False, usage="mesh", nf=(90.0, 220.0)),
    "X5Cast": dict( code=nc(JX + CAST), inputs=["UV", "UV1", "UV2", "UV3", "V", "Wp"], tex=[], params=dict(P0=-1.0, P1=0.0, P2=1.0, P3=0.0), vparams=dict(_L), wpo=nc(JX + CAST_WPO), wpo_inputs=_VS, wpo_local=True, team=False, usage="mesh", nf=(70.0, 170.0)),
    "X5JGlow": dict(code=nc(HGLOW), inputs=["Lp", "Wp", "Cp", "Ox", "Oy", "Pd", "Sdp"], tex=["Noise"], params=dict(_Q), vparams=dict(_L), team=False, usage="mesh", nf=(1.0, 2.0), onesided=True, nodepth=True),
})


def tables(npz):
    """杭の表（面の式・置き場）を式の頭に足す = spk.npz（x5_build.py が書く）"""
    def arr(nm, a):
        return "static const float4 %s[%d] = {%s};\n" % (nm, len(a), ",".join("float4(%.4g,%.4g,%.4g,%.5g)" % tuple(x) for x in a))
    pre = arr("SPS", npz["S"]) + arr("SPA", npz["A"]) + arr("SPP", npz["PL"])
    for k in MATS:
        if MATS[k].get("table") and "static const float4 SPP" not in MATS[k]["code"]:
            MATS[k]["code"] = pre + MATS[k]["code"]
            MATS[k]["wpo"] = arr("SPS", npz["S"]) + MATS[k]["wpo"]      # 押し出しも杭の根元の場所を読む（床の地図）
