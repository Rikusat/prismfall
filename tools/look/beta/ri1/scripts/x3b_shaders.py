# -*- coding: utf-8 -*-
"""RI1 段 1b: 材の式を tools/vfx/x2_shaders.py に足す（段 1 の材は残す = 口 xgear.CCRiDemoOld 1 で並べる）
  IceSpike2 = 杭の作り直し（コアの結晶の作りを移す: 屈折した向きで拾う明暗・軸からの距離で光る芯 = 自チームの色・縁の面取り・根元の乳白・横筋・きらめき・終わりに片が砕けて飛ぶ）
  Jelly2 = ホロの馴染み（透ける・縁ほど明るく中は薄い・面の線と走査線は薄く・物との交わりを柔らかく・にじみと床の光の版）
  HoloThread / HoloFlat = 暗い縁の無い柔らかい光の帯（クラゲの糸・当たりの輪）/ MistI = 氷の色の柔らかいもや（光を受けない札）"""
import io

P = r"C:\Users\佐藤　陸\prismfall\prismfall\tools\vfx\x2_shaders.py"
raw = io.open(P, encoding="utf-8", newline="").read()
nl = "\r\n" if "\r\n" in raw else "\n"
s = raw.replace("\r\n", "\n")

NEW = r'''# ════ RI1 段 1b（docs/96 §6.10 = Ric の確認部屋の判定）════
# ---- 氷の杭 v2（SM_X2_IceSpikes2・コアの結晶の作りを半透明の式へ移した物 = tools/look/beta/ri1/RESEARCH_core_crystal.md）
#      UV = 根元の中心からの矢 x・y cm / UV1 = (矢 z cm, 突き出す時刻 秒) / UV2 = 軸の向き x・y / UV3 = (高さの段 0 根元〜1 肩〜2 先, 片の中心の高さ cm)
#      頂点の色 = (杭ごとの乱数, 根元の半径 cm ÷ 64〔取り込みでガンマが掛かる = 2.2 乗で戻す〕, 片ごとの乱数, 面の幅の座標)
#      P0 = 出してからの秒 / P1 = 終わり始めてからの秒（負 = まだ）/ P2 = 濃さ / P3 = 網の向き rad（屈折した向きを網の中の向きへ戻す）/ Col = 自チームの色（内の光と面の色味）
_SPK2_HEAD = (
    "float3 w = float3(UV.x, UV.y, UV1.x); float te = UV1.y; float3 a = float3(UV2.x, UV2.y, sqrt(max(1.0 - dot(UV2, UV2), 0.01)));"
    " float he = UV3.x; float hs = UV3.y; float rs = Vc.r; float sr = Vc.b;"
    " float fr = saturate((te - 0.34) / 0.56);"
    " float tb = 0.30 * (1.0 - fr) + 0.10 * sr; float x = saturate((P1 - tb) / 0.50) * step(0.0, P1);"   # 砕ける進み 0〜1（外の杭から・片ごとにずらす）
)
ICE_SPIKE2 = (
    _SPK2_HEAD +
    " float tw = saturate(he - 1.0); float hn = saturate(he * 0.5);"
    " float r0 = pow(saturate(Vc.g), 2.2) * 64.0; float u = Vc.a;"
    " float3 n = normalize(N); float3 v = normalize(V); float ndv = abs(dot(n, v)); float fres = pow(1.0 - ndv, 2.5);"
    " float du = min(u, 1.0 - u); float de = lerp(du, (du - 0.5 * tw) / max(1.0 - tw, 0.08), step(1.0, he));"
    " float edge = 1.0 - smoothstep(0.0, fwidth(de) * 1.5 + 0.03, de);"                                 # 稜線（面取りの照り）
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
    " float core = exp(-pow(cd / max(r0 * 0.60, 3.0), 2.0)) * (0.30 + 0.70 * smoothstep(0.0, 0.22, hn)) * (1.0 - 0.55 * smoothstep(0.72, 1.0, hn));"
    " float3 team = Col.rgb; float3 ice = " + ICE_L + ";"
    " float3 body = lerp(team * 0.40, lerp(team, ice, 0.50), saturate(ei)) * (0.66 + 0.55 * fh);"
    " body = lerp(body, ice * 1.05, saturate(er * er * 0.55 * (0.30 + 0.70 * fres)));"
    " float3 col = body + team * (1.9 * core) + " + WHITE + " * (core * core * 0.8);"
    " float root = 1.0 - smoothstep(0.0, 0.16, hn); col = lerp(col, " + WHITE + " * 1.15, root * 0.72);"      # 根元の乳白
    " float stri = smoothstep(0.90, 1.0, sin(he * (r0 * 0.5 + 16.0) + rs * 30.0)) * step(he, 1.0) * 0.16; col = col + " + WHITE + " * stri;"   # 柱の面の横筋
    " float spk = pow(saturate(dot(rl, sun)), 40.0) * (0.5 + 0.5 * sin(Tm * 5.0 + fh * 40.0)); col = col + " + WHITE + " * (spk * 1.5);"       # きらめき
    " float age = P0 - te;"
    " float tipf = sin(saturate((age - 0.12) / 0.10) * 3.14159265) * smoothstep(1.2, 2.0, he) * step(P1, 0.0); col = col + " + WHITE + " * (tipf * 2.0);"
    " col = lerp(col, " + WHITE + " * 1.3, saturate(edge * 0.9 + shl * 0.45));"
    " float al = max(lerp(0.50, 0.86, saturate(fres + core * 0.6 + root * 0.6)), edge * 0.97) * (1.0 - smoothstep(0.55, 1.0, x)) * step(0.0, age);"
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
    " float3 col = lime * lerp(1.25, 2.0, inner) + " + WHITE + " * (0.20 * fr + 0.80 * inner * inner);"
    " float al = lerp(0.07, 0.30, inner) + fr * lerp(0.62, 0.35, inner) + edge * lerp(0.16, 0.26, inner) + scan;"
    " float df = saturate((Sdp - Pd) / 45.0);"                                                          # 物（機体・床）との交わりを柔らかく
    " float halo = step(1.5, P1) * step(P1, 2.5); float flo = step(2.5, P1);"
    " al = lerp(al * df, pow(ndv, 2.2) * 0.24 * df, halo); col = lerp(col, lime * 1.5, halo);"          # にじみ = 輪郭へ向けて消える光の塊
    " al = lerp(al, pow(saturate(hv), 1.8) * 0.55, flo); col = lerp(col, lime * 1.35, flo);"            # 床の光 = 中心が濃い円盤
    " return float4(col, saturate(al) * (1.0 - saturate(P3)) * Col.a * P2);"
)
# ---- 柔らかい光の帯（暗い縁なし）: クラゲの糸（網 Ribbon・カメラへ向く）と当たりの輪（網 RingMid）。P1 = 1 で両端を細く薄く / P2 = 芯の明るさ
HOLO_THREAD = (
    "float v = abs((UV.y - 0.5) * 2.0);"
    " float core = 1.0 - smoothstep(0.0, 0.55, v); float glow = 1.0 - smoothstep(0.15, 1.0, v);"
    " float ends = lerp(1.0, saturate(UV.x / 0.06) * saturate((1.0 - UV.x) / 0.45), saturate(P1));"
    " float3 col = Col.rgb * (1.1 + 0.9 * core * max(P2, 0.1)) + " + WHITE + " * (core * core * 0.45);"
    " return float4(col, saturate(core * 0.85 + glow * 0.30) * ends * Col.a);"
)
MATS.update({
    "IceSpike2": dict(code=sub(ICE_SPIKE2, SK=1.25), inputs=["UV", "UV1", "UV2", "UV3", "N", "V", "Vc", "Tm"], params=dict(P4), vparams=dict(COLP), wpo=ICE_SPIKE2_WPO,
                      wpo_inputs=["UV", "UV1", "UV2", "UV3", "Vc", "Lp"], wpo_local=True, team=False, usage="mesh", onesided=True, nf=(250.0, 450.0)),
    "Jelly2": dict(code=JELLY2, inputs=["UV", "UV1", "UV3", "N", "V", "Tm", "Pd", "Sdp"], params=dict(P4), vparams=dict(COLP), wpo=JELLY_WPO, wpo_inputs=["UV2", "UV3"], wpo_local=True,
                   team=False, usage="mesh", nf=(40.0, 90.0)),
    "HoloThread": dict(code=HOLO_THREAD, inputs=["UV"], params=dict(P4), vparams=dict(COLP), wpo=BEAM_WPO, wpo_inputs=["Lp", "Ox", "Oy", "Cp", "Wp"], team=False, usage="mesh", nf=(60.0, 140.0)),
    "HoloFlat": dict(code=HOLO_THREAD, inputs=["UV"], params=dict(P4), vparams=dict(COLP), team=False, usage="mesh", nf=(60.0, 140.0)),
    "MistI": dict(code=sub(FB_DUST, DCOL=v3(0.78, 0.93, 1.0), DOP=0.42), inputs=["UV", "Rt", "Sd", "Lin"], tex=["Dust"], team=False, seed="world", usage="particle"),   # 氷の色のもや（光を受けない = 夜も沈まない）
})
'''
a = 'VER = "x2-v'
assert s.count(a) == 1 and "ICE_SPIKE2" not in s
i = s.index(a)
s = s[:i] + NEW + s[i:]
io.open(P, "w", encoding="utf-8", newline="").write(s.replace("\n", nl))
print("ok")
