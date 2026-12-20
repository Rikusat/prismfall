# -*- coding: utf-8 -*-
"""RI1 段 1c: 材を足す（tools/vfx/x2_shaders.py の VER の行の前）。段 1b の式（ICE_SPIKE2・JELLY2）と今の壁の式（CRYSTAL_WALL）は 1 字も変えない = 新しい式は「前の式の字を置き換えた写し」で作る。
  IceSpike3   = 杭 v3: 白い稜線・肩の線・根元の白を細く弱く / 予告（少し出て止まる・光る）→ 飛び出し（軸に 0.26 秒・太さは 0.34 秒で追う）
  Jelly3      = 回復の弾 v3: 薄い面 + 細い面の線 + 口の縁の帯。縮む時（P0 が小さい）に線と縁が強く光る。P1 = 層（0 外の殻 / 1 内の殻 / 4 芯）
  CrystalWall2 = ディフェンダーの壁（Q）の白い筋（継ぎ目の線・にじみ・頂点の星）を細く小さく（口 xgear.CCWallThin 1 の時だけ使う）
2 回当てると落ちる。"""
import io

P = "C:/Users/佐藤　陸/prismfall/prismfall/tools/vfx/x2_shaders.py"
raw = io.open(P, encoding="utf-8", newline="").read()
nl = "\r\n" if "\r\n" in raw else "\n"
s = raw.replace("\r\n", "\n")
assert "ICE_SPIKE3" not in s
anchor = 'VER = "x2-v55"'
assert s.count(anchor) == 1
add = r'''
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
     " float ant = step(0.0, age) * step(bage, 0.0); col = col + team * (1.6 * ant * (0.7 + 0.3 * sin(Tm * 24.0 + rs * 9.0)));"   # 予告の間 = 出た先が自チームの色で脈打つ
     " col = lerp(col, " + WHITE + " * 1.5, saturate(edge * 0.55 + shl * 0.22));"),
    ("edge * 0.92)", "edge * 0.75)"),
])
ICE_SPIKE3_WPO = _SPK3_HEAD + _rep(ICE_SPIKE2_WPO[len(_SPK2_HEAD):], [
    (" float k = F.eo((P0 - te) / 0.14, 0.0);",
     " float pk = 0.11 * F.eo((P0 - tp) / 0.10, 0.0);"                                                  # 予告 = 背の 11 % まで出て止まる
     " float bk = F.eo((P0 - te) / 0.26, 0.0);"                                                         # 飛び出し = 0.26 秒（速く出て減速・行き過ぎ無し）
     " float hold = step(tp, P0) * (1.0 - step(te, P0));"
     " float k = lerp(pk * (1.0 + 0.10 * sin(P0 * 41.0 + rs * 20.0) * hold), 1.0, bk);"                  # 止まっている間は細かく震える
     " float kr = lerp(0.40, 1.0, F.eo((P0 - te) / 0.34, 0.0));"),                                       # 太さは遅れて追う（細い槍が突き出てから太る）
    (" float3 off = -a * (dot(w, a) * (1.0 - k));",
     " float ya = dot(w, a); float3 wpp = w - a * ya; float3 off = -a * (ya * (1.0 - k)) - wpp * (1.0 - kr);"),
])
# ---- 回復の弾 v3（多面の殻の入れ子・網 JellyCap / JellyCapB / PolyCore）: P0 = 開き（1 開 … 0.1 縮）/ P1 = 層（0 外の殻・1 内の殻・4 芯）/ P2 = 濃さ / P3 = ほどけ
JELLY3 = (
    "float de = min(UV.x, min(UV.y, UV1.x)); float hv = UV3.y; float rnd = UV1.y;"
    " float3 n = normalize(N); float ndv = abs(dot(n, normalize(V)));"
    " float fr = pow(1.0 - ndv, 2.0);"                                                                   # 縁ほど明るい
    " float inner = step(0.5, P1) * step(P1, 1.5); float corek = step(3.5, P1);"
    " float fl = saturate(1.0 - P0);"                                                                    # 縮み
    " float w = max(fwidth(de), 0.02);"
    " float line = 1.0 - smoothstep(w * 0.8 + 0.5, w * 2.2 + 1.5, de);"                                  # 面の縁の細い線
    " float glow = 1.0 - smoothstep(0.0, w * 6.0 + 3.0, de);"                                            # 線のにじみ
    " float rim = (1.0 - smoothstep(0.0, 0.09, hv)) * (1.0 - corek);"                                    # 口の縁の帯
    " float shim = 0.5 + 0.5 * sin(rnd * 40.0 + Tm * 2.6);"                                              # 面ごとの明滅
    " float scan = smoothstep(0.92, 1.0, frac(hv * 7.0 - Tm * 0.7)) * 0.07;"                            # 走査線（薄く）
    " float3 lime = Col.rgb;"
    " float hot = 0.35 + 0.65 * fl;"                                                                     # 縮む時に線と縁が強く光る
    " float3 col = lime * (0.70 + 0.35 * shim + 0.5 * inner)"
    " + lime * ((1.1 * line + 0.5 * glow + 1.3 * rim) * (0.6 + 0.9 * hot))"
    " + " + WHITE + " * ((0.55 * line + 0.75 * rim) * hot * hot + 0.20 * fr * fr);"
    " float face = lerp(0.05, 0.13, inner) + 0.07 * shim * rnd;"                                         # 面は薄い = 後ろの層が透ける
    " float al = face + fr * lerp(0.70, 0.55, inner) + line * (0.55 + 0.35 * hot) + glow * 0.14 + rim * (0.55 + 0.40 * hot) + scan;"
    " col = lerp(col, lime * 1.25 + " + WHITE + " * (0.75 + 0.55 * fl), corek);"                         # 芯 = 強い光
    " al = lerp(al, 0.62 + 0.30 * line + 0.25 * fl, corek);"
    " float df = saturate((Sdp - Pd) / 45.0);"
    " return float4(col, saturate(al) * df * (1.0 - saturate(P3)) * Col.a * P2);"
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
    "Jelly3": dict(MATS["Jelly2"], code=JELLY3),
    "CrystalWall2": dict(MATS["CrystalWall"], code=sub(CRYSTAL_WALL2, GB=2.4, GC=3.6)),
})
'''
s = s.replace(anchor, add.lstrip("\n") + anchor)
io.open(P, "w", encoding="utf-8", newline="").write(s.replace("\n", nl))
print("ok")
