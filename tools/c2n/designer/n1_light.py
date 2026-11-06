# -*- coding: utf-8 -*-
"""明るい昼の盤面の光の見積もり（相対単位: 太陽の法線照度 E_s = 1）。
- 露出の規則: 日向の道（反射率 0.20・水平）が表示の L* 45 になる露出に固定（v3 の道 L* 43〜46【測】）
- トーンカーブ: ACES の近似（Narkowicz 2015・前掛け 0.6）= UE の Film の既定に近い近似【仮定】。第 2 段の描画の道具とは曲線が違うので、目標は L*（表示）で持つ。
- 霧: 盤面の高さで消散係数 σ0・高さで指数的に減る（高さの減衰の長さ H）。
"""
import math

SUN_EL = 32.0
E_SKY_H = 0.35          # 空の拡散が水平面に与える照度（太陽の法線照度に対する比）【仮定・霞んだ明るい空】
BOUNCE = 0.088          # 床と雲海の照り返しが鉛直面に与える照度【仮定】= 0.5 × 反射率 0.2 × 0.83

def aces(x):
    x = 0.6 * x
    return max(0.0, (x * (2.51 * x + 0.03)) / (x * (2.43 * x + 0.59) + 0.14))

def Y_to_L(Y):
    return 116 * (Y ** (1 / 3)) - 16 if Y > 216 / 24389 else Y * 24389 / 27

def L_to_Y(L):
    return ((L + 16) / 116) ** 3 if L > 8 else L * 27 / 24389

def inv_aces(Y):
    lo, hi = 0.0, 1000.0
    for _ in range(200):
        m = (lo + hi) / 2
        if aces(m) < Y:
            lo = m
        else:
            hi = m
    return (lo + hi) / 2

def E_vert(az_normal_deg, sun_az=180.0):
    c = math.cos(math.radians(az_normal_deg - sun_az))
    return math.cos(math.radians(SUN_EL)) * max(0.0, c) + 0.5 * E_SKY_H * (1 + 0.3 * c) + BOUNCE

E_H_SUN = math.sin(math.radians(SUN_EL)) + E_SKY_H
E_H_SHADE = 0.9 * E_SKY_H

def lum(albedo, E):
    return albedo * E / math.pi

def main():
    out = []
    L_road = lum(0.20, E_H_SUN)
    x45 = inv_aces(L_to_Y(45))
    k = x45 / L_road
    out.append(f"日向の水平面の照度 = sin{SUN_EL:.0f}° + 空 {E_SKY_H} = {E_H_SUN:.3f} ｜ 日陰の水平面 = {E_H_SHADE:.3f}（日向の {100*E_H_SHADE/E_H_SUN:.0f}%・{math.log2(E_H_SUN/E_H_SHADE):.2f} EV 暗い）")
    out.append(f"露出: 道（反射率 0.20・日向）の輝度 {L_road:.4f} → 露出後 {x45:.3f}（L* 45）→ 露出の倍率 k = {k:.2f}")
    L18 = lum(0.18, E_H_SUN)
    out.append(f"単位の基準 = 反射率 18% の日向の水平面の輝度 L18 = {L18:.4f}（露出後 {k*L18:.3f}・L* {Y_to_L(aces(k*L18)):.1f}）")
    def show(name, L):
        x = k * L
        out.append(f"   {name:40s} 輝度 {L:.4f} = L18 × {L/L18:6.2f} ｜ 露出後 {x:6.3f} ｜ 表示 L* {Y_to_L(aces(x)):5.1f}")
        return x
    out.append("-- 面（拡散）")
    show("道 0.20 日向", L_road)
    show("道 0.20 日陰（影）", lum(0.20, E_H_SHADE))
    xw = show("明るい石 0.45 鉛直・太陽向き（西面）", lum(0.45, E_vert(180)))
    show("明るい石 0.45 鉛直・北/南向き（太陽と直角）", lum(0.45, E_vert(90)))
    show("明るい石 0.45 鉛直・東向き（太陽と逆）", lum(0.45, E_vert(0)))
    show("暗い金属 0.15 鉛直・太陽向き", lum(0.15, E_vert(180)))
    show("暗い金属 0.15 鉛直・東向き", lum(0.15, E_vert(0)))
    show("結晶の地 0.30 鉛直・太陽向き", lum(0.30, E_vert(180)))
    show("結晶の地 0.30 鉛直・東向き", lum(0.30, E_vert(0)))
    show("岩 0.18 鉛直・東向き（最も暗い面）", lum(0.18, E_vert(0)))
    out.append("-- 空・遠景の目標（v3 の L*【測】→ 必要な輝度）")
    sky = {}
    for nm, Lt in (("天頂寄りの空（v3 上中央 L* 40）", 40), ("太陽側（西）の地平の空（v3 左上 中央値 70）", 70), ("太陽側の空の明るい所（v3 左上 p90 92）", 92),
                   ("反太陽側（東）の地平の空（v3 右上 38〜43 → 42）", 42), ("南北の地平（太陽と直角）（目標 52）", 52),
                   ("太陽側の遠景の山（v3 左 60）", 60), ("反太陽側の遠景の山（v3 右 48）", 48), ("太陽側の雲海（v3 左 56）", 56), ("反太陽側の雲海（v3 右 43）", 43)):
        x = inv_aces(L_to_Y(Lt))
        sky[nm] = x
        out.append(f"   {nm:40s} 表示 L* {Lt:3d} ← 露出後 {x:6.3f} = L18 × {x/(k*L18):5.2f}")
    out.append("-- 発光の読み（明るい空の下）")
    x_sky_sun = sky["太陽側（西）の地平の空（v3 左上 中央値 70）"]
    x_sky_hot = sky["太陽側の空の明るい所（v3 左上 p90 92）"]
    need = max(3 * xw, 3 * x_sky_sun)
    thr = max(2 * xw, 2.5 * x_sky_sun)
    out.append(f"   基準 ① 日向の最も明るい拡散面（明るい石・西面）の 3 倍 = {3*xw:.2f} ｜ ② 太陽側の地平の空（中央値）の 3 倍 = {3*x_sky_sun:.2f} → 発光の下限 = 露出後 {need:.2f}（L18 × {need/(k*L18):.1f}）")
    out.append(f"   ブルームの閾値（露出後）= {thr:.2f}（明るい石の西面の 2 倍・太陽側の地平の空の 2.5 倍）。太陽のすぐ周りの空（v3 p90 = {x_sky_hot:.2f}）は滲んでよい（太陽の光の滲み）")
    for nm, x in (("コアの芯（白に近い芯）", 12.0), ("コアの縁・結晶の主色", 6.0), ("チーム色の帯（機体）", 6.0), ("道の縁の光の線", 3.0), ("景の結晶（盤面の外）", 3.0), ("発光の下限（基準 ①）", 1.75)):
        out.append(f"   {nm:30s} 露出後 {x:5.1f} = L18 × {x/(k*L18):5.1f}（表示 L* {Y_to_L(aces(x)):5.1f}・ブルーム {'あり' if x > 1.2 else 'なし'}）")
    out.append("-- 霧 1（霞）: 盤面の高さ z 0 で σ0 = 1/2,500 m・高さの e 倍の長さ H = 600m。光学的厚さ = σ0·d·(H/h)·(1 − e^(−h/H))（h = 視線が上がる高さ）")
    s0, H = 1 / 2500.0, 600.0
    def T(d, h):
        h = max(h, 1e-6)
        return math.exp(-s0 * d * (H / h) * (1 - math.exp(-h / H)))
    for nm, d, h in (("50m・高さ 2m", 50, 2), ("100m・5m", 100, 5), ("コア 185m・15m", 185, 15), ("400m・10m", 400, 10), ("縁の尾根 285m・10m", 285, 10),
                     ("遠景 R1 1.1km・75m", 1100, 75), ("遠景 R2 2.2km・210m", 2200, 210), ("遠景 R3 5.7km・710m", 5700, 710), ("R3 の足 5.7km・0m", 5700, 0.001),
                     ("西の巨大構造 3.5km・450m", 3500, 450)):
        t = T(d, h)
        extra = f" ｜ コアの縁 6.0 → {6.0*t + x_sky_sun*(1-t):.2f}（太陽側の地平の空 {x_sky_sun:.2f} の {(6.0*t + x_sky_sun*(1-t))/x_sky_sun:.1f} 倍）" if d <= 400 else ""
        out.append(f"   {nm:26s} 透過 {t:.3f}{extra}")
    out.append("-- 霧 2（雲海の靄）: z −60 で σ = 1/80 m・e 倍の長さ 12m → z −30 で盤面の霞の %.2f 倍・z 0 で %.2f 倍" % ((1/80)*math.exp(-30/12)/s0, (1/80)*math.exp(-60/12)/s0))
    out.append("-- 小さな発光の画面の大きさ（1600×900・垂直画角 57.0°）")
    for d in (30, 66, 100, 185):
        px_per_m = 900 / (2 * d * math.tan(math.radians(57.02 / 2)))
        out.append(f"   {d:4d} m: 1m = {px_per_m:5.1f} px ｜ 機体のチーム色の帯 0.15m = {0.15*px_per_m:4.1f} px（ブルームで 4〜8 倍に広がる）｜ 機体の全長 3.2m = {3.2*px_per_m:5.1f} px")
    out.append("-- 光の公平: 太陽の方位のずれ δ と、陣営の鏡映の位置の鉛直面の照度の差（太陽向きの成分に対する比）")
    for dd in (0.0, 1.0, 2.0, 5.0):
        worst = 0.0
        for a in range(0, 360, 5):
            e1 = E_vert(a, 180 + dd)
            e2 = E_vert(-a, 180 + dd)   # 鏡映 y → −y の面（法線の角度の符号が反転）
            worst = max(worst, abs(e1 - e2) / E_vert(180, 180))
        out.append(f"   δ = {dd:3.1f}°: 鏡映の組の鉛直面の照度の差 最大 {100*worst:4.1f}%（西面の照度に対して）・水平面 0%")
    # 東西のレーンの明るさの差（床と、内側の結晶の壁の見える面）
    out.append("-- 西（明るい）と東（暗い）の側面の道の框（V2 / V3）の平均の明るさ【導】= 框の構成 × 各部の露出後の値")
    shade_E, shade_W = 0.342, 0.035          # n1_model の影の割合（陰の結晶列 4 群・地上 9m・胸壁 1.8m）
    def floor(sh):
        return k * ((1 - sh) * lum(0.20, E_H_SUN) + sh * lum(0.20, E_H_SHADE))
    sky_sun_side = 0.5 * sky["太陽側（西）の地平の空（v3 左上 中央値 70）"] + 0.5 * sky["天頂寄りの空（v3 上中央 L* 40）"]
    sky_anti_side = 0.5 * sky["南北の地平（太陽と直角）（目標 52）"] + 0.5 * sky["天頂寄りの空（v3 上中央 L* 40）"]
    haze_sun, haze_anti = sky["太陽側の遠景の山（v3 左 60）"], sky["反太陽側の遠景の山（v3 右 48）"]
    cr_W = k * lum(0.30, E_vert(180)); cr_E = k * lum(0.30, E_vert(0))
    # 框の構成（第 3 節の数から）: 空 20% / 遠景と靄 15% / 床と空洞 59% / 内側の結晶の列 6%
    fW = 0.20 * sky_sun_side + 0.15 * haze_sun + 0.59 * floor(shade_W) + 0.06 * cr_W
    fE = 0.20 * sky_anti_side + 0.15 * haze_anti + 0.59 * floor(shade_E) + 0.06 * cr_E
    out.append(f"   床の平均（露出後）西 {floor(shade_W):.3f}（影 {100*shade_W:.1f}%）/ 東 {floor(shade_E):.3f}（影 {100*shade_E:.1f}%）→ 東 {100*(floor(shade_E)/floor(shade_W)-1):+.0f}%")
    out.append(f"   内側の結晶の列の見える面 西の道 = 西面（日向）{cr_W:.3f} / 東の道 = 東面（日陰）{cr_E:.3f}")
    out.append(f"   框の平均 西 {fW:.3f} / 東 {fE:.3f} → 東は {100*(fE/fW-1):+.0f}%（{math.log2(fW/fE):.2f} EV）")
    out.append(f"   暗い側の最も暗い所: 道の影 L* {Y_to_L(aces(k*lum(0.20, E_H_SHADE))):.1f} / 結晶の東面 L* {Y_to_L(aces(cr_E)):.1f} / 暗い金属の東面 L* {Y_to_L(aces(k*lum(0.15, E_vert(0)))):.1f}")
    return out

if __name__ == "__main__":
    print("\n".join(main()))
