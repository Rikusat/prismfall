# -*- coding: utf-8 -*-
"""RI1 段 1: tools/vfx/x2_shaders.py に X3 の材の式 3 つを足す（氷の床の板 IcePlate・氷の杭 IceSpike・クラゲの傘 Jelly）。在れば足さない。"""
import io

P = r"C:\Users\佐藤　陸\prismfall\prismfall\tools\vfx\x2_shaders.py"
raw = io.open(P, encoding="utf-8", newline="").read()
nl = "\r\n" if "\r\n" in raw else "\n"
s = raw.replace("\r\n", "\n")
if "ICE_PLATE = (" in s:
    print("在る")
    raise SystemExit(0)

ADD = r'''
# ════ RI1 段 1（X3 = docs/96 §6.5〜§6.7・設計 tools/look/beta/ri1/DESIGN_ri1.md §8.4・§8.5）════
#   数と時刻 = ディレクターの見本のスクリプト（defender_ult_mock_v1.py・support_q_heal_mock_v1.py）。参照画（ref_private）からは docs/96 §6.7 の「取る物」だけ = 形の柄と色の組は自前。
ICE_G = "(TT < 0.25 ? 0.0 : (TT < 0.55 ? 0.42 * F.eo((TT - 0.25) / 0.30, 0.0) : 0.42 + 0.58 * F.eo((TT - 0.55) / 0.75, 0.0)))"   # 凍結の広がり g(t): 溜め 0.25 秒 → 1 波 42% → 2 波 100%（1.30 秒）
ICE_LUMP = "(1.0 + 0.07 * sin(3.0 * TH + 1.0) + 0.05 * sin(5.0 * TH + 2.0) + 0.03 * sin(9.0 * TH + 0.4))"                            # 凸凹の縁（3・5・9 の波）= 網 ice_lump と同じ式
ICE_D = "float3(0.376, 0.659, 0.863)"   # 氷の暗い所 #60A8DC
ICE_L = "float3(0.973, 0.988, 1.0)"     # 氷の明るい所 #F8FCFF
ICE_GLOW = "float3(0.588, 0.910, 1.0)"  # 根元の光 #96E8FF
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
    " float sc = (0.55 + 0.45 * k) * (1.0 - 0.5 * F.eo(ek, 0.0));"
    " float alm = k * (1.0 - ek * ek * ek) * inside;"
    " float inset = (1.0 - sc) * 0.42;"
    " float body = smoothstep(inset, inset + 0.035, e);"
    " float seam = body * (1.0 - smoothstep(0.02, 0.085, e - inset));"
    " float bevel = body * (1.0 - smoothstep(0.0, 0.025, abs(e - inset - 0.15)));"
    " float bright = exp(-max(g * crf - cd, 0.0) / 0.9) * saturate((1.60 - P0) / 0.25) * step(P1, 0.0);"
    " float shim = 0.07 * sin(2.2 * Tm + cc.x * 0.7 + cc.y * 0.4 + h * 6.28);"
    " float va = lerp(0.20, 0.64, h); float dk = lerp(0.52, 1.18, hb);"
    " float2 w = p * 1.15 + float2(sin(p.y * 0.9 + Tm * 0.55), cos(p.x * 0.8 - Tm * 0.45)) * 0.35;"
    " float ca = (1.0 - smoothstep(0.0, 0.075, abs(sin(w.x * 2.1 + sin(w.y * 1.7 + h * 6.28))))) * body;"
    " float thin = 1.0 - 0.55 * smoothstep(0.80, 1.0, dd0 / rf);"
    " float3 col = lerp(" + ICE_D + " * dk, " + ICE_L + ", 0.25 + 0.75 * bright) * Col.rgb * CK;"
    " float al = saturate((va * (1.0 + 0.7 * bright) + shim) * thin) * body;"
    " col = lerp(col, " + WHITE + " * WK, saturate(seam * 0.72 + bevel * 0.18 + ca * 0.22));"
    " al = saturate(al + seam * 0.72 * thin + bevel * 0.10 + ca * 0.10) * alm;"
    " col = col + " + WHITE + " * (bright * 0.9 * body);"
    " float rl = (1.0 - smoothstep(0.035, 0.11, abs(dd0 - rf))) * Rim.a * F.eo((P0 - 1.15) / 0.25, 0.0) * (1.0 - saturate(P1 / 0.15) * step(0.0, P1));"
    " col = lerp(col, Rim.rgb * RK, rl); al = max(al, rl * 0.95);"
    " return float4(col, al * Col.a * P2);"
)
# ---- 氷の杭（SM_X2_IceSpikes・1 つの網に 58 本）: UV = (高さの割合, 杭ごとの乱数)・UV1 = 矢 xy cm・UV2 = (矢 z cm, 突き出す時刻 秒)・UV3 = (中心からの割合, 面ごとの乱数)
#      P0 = 出してからの秒 / P1 = 終わり始めてからの秒（負 = まだ）/ P2 = 濃さ / P3 = 未使用。当たりは無い（見えだけ）
ICE_SPIKE = (
    "float hf = UV.x; float rs = UV.y; float te = UV2.y; float fr = UV3.x; float fnd = UV3.y;"
    " float3 n = normalize(N); float ndv = abs(dot(n, normalize(V)));"
    " float fres = pow(1.0 - ndv, 2.2);"
    " float lb = saturate(dot(n, normalize(float3(-0.55, -0.37, 0.75))));"
    " float3 shd = lerp(" + ICE_D + ", " + ICE_L + ", 0.20 + 0.80 * lb);"
    " float3 col = lerp(" + ICE_GLOW + " * 1.35, shd, smoothstep(0.0, 0.34, hf));"
    " col = lerp(col, " + WHITE + ", smoothstep(0.52, 1.0, hf) * 0.80);"
    " col = col * (0.82 + 0.30 * fnd) + " + WHITE + " * (fres * 0.75);"
    " float age = P0 - te;"
    " float tip = sin(saturate((age - 0.12) / 0.10) * 3.14159265) * smoothstep(0.55, 1.0, hf) * step(P1, 0.0);"
    " col = col + " + WHITE + " * (tip * 2.2);"
    " float ek = saturate((P1 - (0.05 + 0.35 * (1.0 - fr) + 0.04 * rs)) / 0.30) * step(0.0, P1);"
    " float al = (0.80 + 0.14 * fres) * (1.0 - ek * ek * ek) * step(0.0, age);"
    " return float4(col * Col.rgb * SK, saturate(al) * Col.a * P2);"
)
ICE_SPIKE_WPO = (
    "float3 w = float3(UV1.x, UV1.y, UV2.x); float te = UV2.y; float fr = UV3.x; float rs = UV.y;"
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
    " float3 lime = Col.rgb; float3 dk = lime * 0.40;"
    " float3 cEdge = lerp(dk, lime * 2.3 + " + WHITE + " * 0.6, P1);"
    " float3 cFace = lerp(lime * 0.95, lime * 2.9 + " + WHITE + " * 1.3, P1);"
    " float3 col = lerp(cFace, cEdge, edge) + float3(0.96, 1.0, 0.86) * (scan * 1.2 + accent * 1.6);"
    " float al = lerp(face + scan, lerp(0.78, 0.96, P1), edge);"
    " al = saturate(al + accent * 0.6 + (1.0 - ndv) * 0.10) * (1.0 - saturate(P3));"
    " return float4(col * JK, al * Col.a * P2);"
)
JELLY_WPO = (
    "float3 dl = float3(UV2.x, UV2.y, UV3.x);"
    " return dl * saturate(P0);"
)
MATS.update({
    "IcePlate": dict(code=sub(ICE_PLATE, CK=1.05, WK=1.7, RK=2.4), inputs=["UV", "Tm"], params=dict(P4, Rm=14.0), vparams=dict(COLP, Rim=(1.0, 0.29, 0.42, 1.0)), team=False, usage="mesh", nf=(60.0, 140.0)),
    "IceSpike": dict(code=sub(ICE_SPIKE, SK=1.15), inputs=["UV", "UV2", "UV3", "N", "V"], params=dict(P4), vparams=dict(COLP), wpo=ICE_SPIKE_WPO, wpo_inputs=["UV", "UV1", "UV2", "UV3"], wpo_local=True,
                     team=False, usage="mesh", onesided=True, nf=(250.0, 450.0)),
    "Jelly": dict(code=sub(JELLY, JK=1.0), inputs=["UV", "UV1", "UV3", "N", "V", "Tm"], params=dict(P4), vparams=dict(COLP), wpo=JELLY_WPO, wpo_inputs=["UV2", "UV3"], wpo_local=True, team=False, usage="mesh", nf=(40.0, 90.0)),
})
'''

a = 'VER = "x2-v54"'
assert s.count(a) == 1
s = s.replace(a, ADD.lstrip("\n") + 'VER = "x2-v55"   # v55 = RI1 段 1（X3）: 氷の床の板 IcePlate・氷の杭 IceSpike・クラゲの傘 Jelly ｜ 前 = ' + 'x2-v54"[:-1] + "', 1) if False else s.replace(a, ADD.lstrip("\n") + 'VER = "x2-v55"')
io.open(P, "w", encoding="utf-8", newline="").write(s.replace("\n", nl))
print("✅ x2_shaders.py に X3 の式 3 つ")
