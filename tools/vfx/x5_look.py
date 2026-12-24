# -*- coding: utf-8 -*-
"""x5_look — 磨き込みの材と網（x5_shaders.py・x5_build.py）を UE なしで描く下見 + 式の確かめ（fxc）。数秒で見て直すための物 = 合否は UE の画で決める。

使い方:  py -3 -X utf8 tools/vfx/x5_look.py check                        … 全部の材の式を fxc に通す（UE 用の頭と、下見用の頭の両方）
         py -3 -X utf8 tools/vfx/x5_look.py <場面> <出す.jpg> [秒,秒…]     … 場面 = field / fieldn / fieldk / burst / end / spike / od / odrun / odtime / odend / jelly / jellyn / jhit / wall / wallb / walln / grow / brk / wend
UE と違う所 = 影（下見は大きい杭 18 本の近似）・にじみ・時間の平滑・画の調子は x2_look.py の近似
"""
import math
import os
import shutil
import subprocess
import sys
import tempfile
import time

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__)).replace("\\", "/")
sys.path.insert(0, HERE)
import x5_build as XB
sys.path.insert(0, XB.VFX)
import x2_look
from x2_look import Look
import x5_shaders as XS
import x5_grade
x2_look.tonemap = x5_grade.grade; x2_look.untone = x5_grade.ungrade      # 画の調子 = 盤面 B の試合中の色の仕上げ（曲線・彩度・LUT）を同じ順で

D = os.environ.get("X5_DIR", "C:/xgear_tools/vfx_x2/x5")
DAY = "C:/xgear_tools/ri1s1d/shot_CF/off_s_1_start.png"; NIGHT = "C:/xgear_tools/ri1s1d/shot_CN/off_s_1_start.png"; DAYB = "C:/xgear_tools/ri1s1d/shot_CB/off_s_1_start.png"
RED = (1.0, .16, .20, 1.0); BLUE = (.20, .55, 1.0, 1.0)
# 場面の光（昼 = 実の値: 太陽 盤面 (-0.927, 0, 0.375)・色 (1, .638, .418)。床の色から合わせた比）
LIGHTS = {"day": dict(SunD=(-.927, 0., .375, 0), SunC=(2.4, 1.53, 1.0, 0), SkyC=(.56, .36, .88, 0)), "night": dict(SunD=(-.927, 0., .375, 0), SunC=(.0936, .0959, .120, 0), SkyC=tuple(float(x) for x in os.environ.get("X5_NSKY", ".112,.092,.35").split(",")) + (0,)), "dark": dict(SunD=(-.05, .03, .998, 0), SunC=(.03, .035, .07, 0), SkyC=(.04, .04, .10, 0))}
# 不透明の物に当たる実の光 = 白い材の枚（cal1・2026-12-23）から戻した値（白い面が太陽を向いた時・空の分）。式の中の SunC・SkyC（描画の値）とは別 = 大気と照り返しの分だけ暖かい
_SE = (1.25, .876, .60); _KE = (1.25, 1.36, .443)
for _k in LIGHTS:
    LIGHTS[_k]["SunE"] = tuple(a * b for a, b in zip(LIGHTS[_k]["SunC"], _SE)) + (0,); LIGHTS[_k]["SkyE"] = tuple(a * b for a, b in zip(LIGHTS[_k]["SkyC"], _KE)) + (0,)
    LIGHTS[_k]["SunC"], LIGHTS[_k]["SkyC"] = LIGHTS[_k]["SunE"], LIGHTS[_k]["SkyE"]      # 式の中の SunC・SkyC も実の光（2026-12-23: 描画の太陽の値は π で割った後の値 = 白い面の明るさ）
# 夜と終盤の暗闇は実物の材の中の値（材の光の値を画面に出した計器の撮り cal7・cal11 × 露出 0.595。暗闇 = 真っ暗の間は真上からの弱い光だけ・露出は 1.189 = 効果の明るさの倍率 ExpK 0.5 はその打ち消し → 自分の光は下見の尺で 1.0 のまま）
for _k, _s, _y in (("night", (.230, .167, .149), (.120, .110, .265)), ("dark", (.0826, .0730, .0900), (.0144, .0110, .0297))):
    LIGHTS[_k]["SunC"] = LIGHTS[_k]["SunE"] = _s + (0,); LIGHTS[_k]["SkyC"] = LIGHTS[_k]["SkyE"] = _y + (0,)
SPK = XB.load_spk(D)
XS.tables(SPK)
for _t in ("Noise",):      # 前からある絵 = 前の置き場から写して、1 か所で読む
    _a, _b = "%s/T_X2_%s.png" % (x2_look.TEXD, _t), "%s/T_X2_%s.png" % (D, _t)
    if not os.path.exists(_b) or XB.sha(_a) != XB.sha(_b):
        shutil.copyfile(_a, _b)
x2_look.TEXD = D


def _arr(nm, a):
    return "static const float4 %s[%d] = {%s};\n" % (nm, len(a), ",".join("float4(%.4g,%.4g,%.4g,%.5g)" % tuple(x) for x in a))


_big = sorted(range(len(SPK["S"])), key=lambda i: -SPK["S"][i][3])[:18]
SHPRE = _arr("SHS", SPK["S"][_big]) + _arr("SHA", SPK["A"][_big]) + "static const int NSH = 18;\n"
PRE = "#define Texture2DSampleLevel(T, S, UV, L) T.SampleLevel(S, UV, L)\n#define Texture2DSampleGrad(T, S, UV, X, Y) T.SampleGrad(S, UV, X, Y)\n#define Exk 1.0\n#define VELP5 0\n" + ("#define FMAP5(q) float4((q).y > 500.0 ? 45.0 : 0.0, (q).x < -600.0 ? 0.0 : 1.0, 0.0, 0.0)\n" if os.environ.get("X5_PIT") else "#define FMAP5(q) float4(0.0, 1.0, 0.0, 0.0)\n")      # 床の地図（X5_PIT=1 = 左が穴・奥が 45 cm の段の試し）

SD5 = """static float2 g_sp5;
float SDF5_(float2 p) { uint w; uint h; SDepth.GetDimensions(w, h); return SDepth.Load(int3(clamp(p, 0.0, float2(w, h) - 1.0), 0)); }
float FPF5_() { uint w; uint h; SDepth.GetDimensions(w, h); return 0.5 * w * length(VP0.xyz); }
#define SDO5(o) SDF5_(g_sp5 + (o))
#define VR5 normalize(VP0.xyz)
#define VU5 normalize(VP1.xyz)
#define FP5 FPF5_()
"""

def pv_mats():
    """UE の材の表 → 下見の材の表: 場面の光を 4 つ組の口にし、光を受ける不透明の材は下見の照らしの式で閉じる"""
    out = {}
    for k, d in XS.MATS.items():
        e = dict(d); c = d["code"].replace(XS.nc(XS.UE_L), XS.PV_L).replace(XS.nc(XS.DAYU), "float DAY5 = step(MISC.w, 0.8); float DRK5 = 0.0;\n").replace("((float3)ResolvedView.ViewForward)", "normalize(VP3.xyz)"); e["inputs"] = [i for i in d["inputs"] if i not in ("Exk", "Team")]; e["vparams"] = dict(d["vparams"])
        if d["code"] != c:
            e["vparams"].update(LIGHTS["day"])
        if "Team" in d["inputs"]:
            c = c.replace("float4 Team3 = float4(Team, 1.0);\n", "float4 Team3 = Col;\n"); e["vparams"]["Col"] = RED
        if d.get("lit5"):
            i = c.index("oNw = "); t = c[i:]; nw = t[6:t.index(";")]; j = c.rindex("\n", 0, i) + 1
            c = XS.LIT + c[:j] + c[j:i] + XS.nc(XS.SHADOW) + """float3 cl5 = LT.lit(saturate(base * MUL5_ * KB) * lerp(0.62, 1.0, saturate(ao)), %s, v5, ao * cont, sh, ro, 0.04, sun, SunE.rgb, SkyE.rgb) + (em + FRO5_ * (glow5 * KE * KW * fro5 * saturate(ao)) + GLI5_ * gl5 * lerp(1.0, sh, dn5)) * (saturate(ao) / EMAO_); clip(mask - 0.5); return float4(cl5, 1.0);""".replace("GLI5_", XS.GLI5).replace("EMAO_", XS.EMAO).replace("MUL5_", XS.MUL5).replace("FRO5_", XS.FRO5) % nw
            if "Wp" not in e["inputs"]:
                e["inputs"] = e["inputs"] + ["Wp"]
            e["opaque"] = True
        e["code"] = c; e["team"] = False; out[k] = e
    return out


PV = pv_mats()


class Look5(Look):
    def __init__(s, *a, **k):
        k.setdefault("name", "x5_" + (sys.argv[1] if len(sys.argv) > 1 else "x")); super().__init__(*a, **k); s.X["MATS"].update(PV)      # 作業の置き場 = 場面ごと（同じ名前の 2 本を同時に回すと壊れる）

    def _shader(s, key):
        r = super()._shader(key)
        if key in PV and "SDO5(" in PV[key]["code"]:             # 隣の画素の奥行き（UE は 33 の SDDEF）
            q = r[0]; k = "float4 MatFn("; assert q.count(k) == 1 and q.count("float4 PSMain(VO i, bool ff : SV_IsFrontFace) : SV_Target {") == 1
            q = q.replace(k, SD5 + k).replace("float4 PSMain(VO i, bool ff : SV_IsFrontFace) : SV_Target {", "float4 PSMain(VO i, bool ff : SV_IsFrontFace) : SV_Target { g_sp5 = i.sp.xy;"); r = (q,) + tuple(r[1:])
        return ((PRE + (SHPRE if PV.get(key, {}).get("lit5") else "") + r[0],) + tuple(r[1:])) if key in PV else r

    def m5(s, nm, order=None):
        if nm not in s.meshes or order is not None:
            v, t = XB.load_mesh(D, nm); t = t if order is None else sorted_tris(v, t, order)

            class M:
                pass
            m = M(); m.v = v.reshape(-1); m.t = t.astype(np.uint32); s.meshes[nm] = m


def sorted_tris(V, T, cam):
    """部品の Sort Triangles の代わり: 遠い三角から描く"""
    t = T.reshape(-1, 3); c = V[t][:, :, :3].mean(1); return t[np.argsort(-np.linalg.norm(c - np.array(cam), axis=1))].reshape(-1)


def scene(light="day", team=RED, **k):
    k = dict(dict(bg=DAY if light == "day" else NIGHT, expo=1.0), **k); L = Look5(**k); L.lp = dict(LIGHTS[light], Col=team); return L


def field(L, t, end=-1.0, spike="X5Spike", parts=os.environ.get("X5_PARTS", "fbcsv"), yaw=0.0):
    P = dict(P0=t, P1=end, P2=1.0, P3=math.radians(yaw)); L.m5("X5Spike", order=tuple(L.cam))
    if "f" in parts:
        L.m5("X5Film"); L.draw("X5Film", "X5Film", P=P, vp=L.lp, yaw=yaw)
    if "b" in parts:
        L.m5("X5Slab"); L.draw("X5Slab", "X5Slab", P=P, vp=L.lp, yaw=yaw)
    if "c" in parts:
        for nm in ("X5ChunkB", "X5ChunkS"):
            L.m5(nm); L.draw(nm, "X5Chunk", P=P, vp=L.lp, yaw=yaw)
    if "s" in parts:
        L.draw("X5Spike", spike, P=P, vp=L.lp, yaw=yaw)
        if end >= 0.0:
            L.m5("X5Shd"); L.draw("X5Shd", "X5Shd", P=P, vp=L.lp, yaw=yaw)
    if "v" in parts:
        L.m5("X5Vap"); L.draw("X5Vap", "X5Vap", P=P, vp=L.lp, yaw=yaw)


EXT = (134.0, 85.0, 36.0)


def hull(L, pos, yaw=0.0, grey=False):
    import runpy
    if "Hull" not in L.meshes:
        LO = runpy.run_path(os.path.dirname(XB.VFX) + "/look/beta/ri1/scripts/look_od.py"); q = LO["look"](W=64, H=64, ss=1); L.meshes["Hull"] = q.meshes["Hull"]
        for k in ("HullDepth", "HullGrey"):
            L.X["MATS"][k] = q.X["MATS"][k]
    L.draw("Hull", "HullGrey" if grey else "HullDepth", pos=pos, yaw=yaw)


RK = ("ASSAULT", "DEFENDER", "SUPPORT", "OPERATOR", "JAMMER")


def rime(L, k, pos, yaw, t, end=-1., bite=0., far=1., vel=(0, 0, 0)):
    """船体（灰色）+ 霜: 網は資産の座標 = 部品の向き −90°・倍率（ゲームの Body と同じ）"""
    s = XB.HULLS[k][1]; nm = "HullG%d" % k
    if nm not in L.meshes:
        hull(L, (0, 0, -900)); V, T, N = XB.glb_mesh(XB.AIP % RK[k]); n = N / np.maximum(np.linalg.norm(N, axis=1), 1e-9)[:, None]; F = np.zeros((len(T) * 3, 18), np.float32); F[:, 0:3] = V[T].reshape(-1, 3); F[:, 3:6] = np.repeat(n, 3, 0); F[:, 14:18] = 1.; q = np.arange(len(F)).reshape(-1, 3)

        class M:
            pass
        m = M(); m.v = F.reshape(-1); m.t = q[:, [0, 2, 1]].reshape(-1).astype(np.uint32); L.meshes[nm] = m
    L.draw(nm, "HullGrey", pos=pos, yaw=yaw - 90., scale=(s, s, s))
    for m5 in ("X5Rime", "X5Frst"):
        L.m5("%s_%d" % (m5, k)); L.draw("%s_%d" % (m5, k), m5, pos=pos, yaw=yaw - 90., scale=(s, s, s), P=dict(P0=t, P1=end, P2=bite, P3=far, Sc=s), vp=dict({q: v for q, v in L.lp.items() if q != "Col"}, Vel=tuple(vel) + (0,)), tm=t)


def aura(L, pos, yaw, t, end=0., own=0, k=1., wide=1., vel=(0, 0, 0), role=0):
    for nm in ("X5Od", "X5Ell", "X5Quad"):
        L.m5(nm)
    vp = dict(Col=(1.0, .62, .16, 1.), Ex=EXT + (wide,), Vel=tuple(vel) + (0,)); P = dict(P0=t, P1=end, P2=k, P3=float(own))
    L.draw("X5Quad", "X5OdPool", pos=(pos[0], pos[1], 4.), yaw=yaw, scale=(3.3, 3.3, 1.), P=P, vp=vp, tm=t); L.draw("X5Ell", "X5OdGlow", pos=pos, yaw=yaw, P=P, vp=vp, tm=t); L.draw("X5Od", "X5Od", pos=pos, yaw=yaw, P=P, vp=vp, tm=t)
    if role is not None:                                     # 機体の峰と縁の照り返し（船体の網の膜）
        q = XB.HULLS[role][1]; L.m5("X5Frst_%d" % role); L.draw("X5Frst_%d" % role, "X5OdRim", pos=(pos[0], pos[1], pos[2] - 23.), yaw=yaw - 90., scale=(q, q, q), P=P, vp=vp, tm=t)


def jelly(L, pos, d, t, sz=1.10, un=0., k=1., lag=(0, 0, 0), aim=(1., 0., 0., 0.), gr=None):
    L.m5("X5Jelly"); d = np.array(d, float); d /= np.linalg.norm(d); r = np.cross([0, 0, 1.], d); r /= np.linalg.norm(r); u = np.cross(d, r); a = t * .7; y = r * math.cos(a) + u * math.sin(a); z = np.cross(d, y)
    P = dict(P0=t, P1=un, P2=k, P3=(.40 + .60 * (1 - (1 - min(t / .24, 1)) ** 3)) if gr is None else gr); M = np.stack([d, y, z], 1) * sz
    if os.environ.get("HV_SHELL", "1") == "1":      # 既定 = 網の殻（C++ の xgear.CCRiVfxShell 1）
        L.draw("X5Jelly", "X5JShell", pos=pos, M=M, P=P, vp=dict(Lag=tuple(lag) + (0,), Aim=aim), tm=t); return
    L.m5("X5Ell")
    o = [("X5Jelly", "X5Jelly", dict(Lag=tuple(lag) + (0,), Aim=aim)), ("X5Ell", "X5JBody", dict(Aim=aim))]
    for me, ma, vp in (o[::-1] if float(d @ (np.array(pos, float) - np.array(L.cam, float))) > 0 else o):      # 離れて行く弾 = 腕と糸が殻の手前（C++ の DrawX5Heal と同じ）
        L.draw(me, ma, pos=pos, M=M, P=P, vp=vp, tm=t)


def eo3(x):
    x = min(max(x, 0.), 1.); return 1 - (1 - x) ** 3


def eio3(x):
    x = min(max(x, 0.), 1.); return 4 * x ** 3 if x < .5 else 1 - (2 - 2 * x) ** 3 / 2


def heal_prog(t, dur, kp=.6):
    """C++ の JellyProg と同じ: 1 拍の前 3 割で 75 % 進む"""
    if t <= 0:
        return 0.
    n = max(dur / kp, 1.); k = t / kp; i = math.floor(k); f = k - i; return min(1., (i + (.75 * eo3(f / .3) if f < .3 else .75 + .25 * eio3((f - .3) / .7))) / n)


def heal_path(a, b, u, ksz=1.3):
    """C++ の HealPath と同じ"""
    a, b = np.array(a, float), np.array(b, float); d = np.linalg.norm(b - a); f = b - a; f[2] = 0; f /= np.linalg.norm(f); sd = np.cross((0, 0, 1.), f); p = a + (b - a) * u + sd * (math.sin(u * d / 520. * 2 * math.pi) * 22. * math.sin(min(max(u, 0), 1) * math.pi) * ksz)
    x = min(max((u - .70) / .30, 0), 1); p[2] += 90. * u * (1 - x * x * (3 - 2 * x)); return p


WAGE = (0., .05, .10, .16, .23, .31, .40, .50)


def heal_shot(L, a, b, t, dur, sz=1.105, body=True, wake=True, cast=True):
    """弾 1 発（撃ってからの秒 t）: 体 + 飛んだ跡 + 出る瞬間"""
    u = heal_prog(t, dur); hit = t - dur
    if wake:
        L.m5("X5Wake"); vp = dict(Col=(.445, 1., .064, 1.))
        for i, w in enumerate(WAGE):
            q = heal_path(a, b, heal_prog(max(t - w, 0), dur)) - np.array(a, float); vp["A%d" % i] = (*q, w)
        L.draw("X5Wake", "X5Wake", pos=a, P=dict(P0=t, P1=max(hit, 0.), P2=1.), vp=vp, tm=t)
    if cast and t < .5:
        f = np.array(b, float) - np.array(a, float); L.m5("X5Cast"); L.draw("X5Cast", "X5Cast", pos=a, yaw=math.degrees(math.atan2(f[1], f[0])), P=dict(P0=t, P1=0., P2=1.), vp=dict(Col=(.445, 1., .064, 1.)), tm=t)
    if body and hit <= 0:
        d = heal_path(a, b, min(u + .02, 1)) - heal_path(a, b, max(u - .02, 0)); d[2] *= .35; x = min(max((u - .55) / .45, 0), 1); jelly(L, heal_path(a, b, u), d, t, sz=sz * (.70 + .30 * min(u / .25, 1)) * (1 + .30 * x * x * (3 - 2 * x)))


def jhit(L, pos, yaw, t, role=0, aim=(1., 0., 0., 0.)):
    fw = 1. + 1.3 * min(max((np.linalg.norm(np.array(pos, float) - np.array(L.cam)) / 100. - 6.) / 14., 0.), 1.); vp = dict(Ex=(134.5, 85.5, 36., fw)); L.m5("X5Hit"); L.m5("X5Ell")
    L.draw("X5Ell", "X5JGlow", pos=(pos[0], pos[1], pos[2] + 42), yaw=yaw, P=dict(P0=t), vp=vp, tm=t); L.draw("X5Hit", "X5JHit", pos=pos, yaw=yaw, P=dict(P0=t), vp=dict(vp, Aim=aim), tm=t)
    q = XB.HULLS[role][1]; L.m5("X5Frst_%d" % role); L.draw("X5Frst_%d" % role, "X5JRim", pos=(pos[0], pos[1], pos[2] + 22.), yaw=yaw - 90., scale=(q, q, q), P=dict(P0=t), vp=vp, tm=t)      # 機体の峰を下から上へ昇る光
    if t < .22:      # 傘がほどけながら相手に被さる
        jelly(L, (pos[0], pos[1], pos[2] + 48), (1, 0, 0), .64 + t, un=t / .22, sz=1.44, aim=aim[:3] + (aim[3] * .75,))


def wall(L, pos, yaw, mask=31, P=None, tm=12.3, vp=None):
    a = math.radians(yaw); w = lambda i: (pos[0] - math.sin(a) * (i - 2) * 280., pos[1] + math.cos(a) * (i - 2) * 280., pos[2])
    for i in sorted(range(5), key=lambda i: -np.hypot(w(i)[0] - L.cam[0], w(i)[1] - L.cam[1])):
        if (mask >> i) & 1:
            q = dict(Phase=2., Grow=1., Flash=0., EdgeL=.5 if i == 0 else 1. if not (mask >> (i - 1)) & 1 else 0., EdgeR=.5 if i == 4 else 1. if not (mask >> (i + 1)) & 1 else 0.); q.update(P or {}); L.m5("X5Wall_%d" % i); L.draw("X5Wall_%d" % i, "X5Wall", pos=w(i), yaw=yaw, P=q, vp=dict(L.lp, **(vp or {})), tm=tm)


def brk(L, pos, yaw, i, age, gen=0., push=1.):
    a = math.radians(yaw); o = (i - 2) * 280.; L.m5("X5Brk_%d" % i); L.draw("X5Brk_%d" % i, "X5Brk", pos=(pos[0] - math.sin(a) * o, pos[1] + math.cos(a) * o, pos[2]), yaw=yaw, P=dict(P0=age, P1=gen, P2=push), vp=L.lp, tm=12.3)


def run(w, out, ts):
    if w in ("field", "fieldn", "fieldk", "burst", "end"):
        li = dict(fieldn="night", fieldk="dark").get(w, "day"); L = scene(li, W=960 if w in ("burst", "end") else 1280, H=540 if w in ("burst", "end") else 720)
        for t in ts or dict(burst=[.32, .50, .80, 1.30, 1.44, 1.60], end=[.02, .12, .24, .36, .46, .58]).get(w, [6.0]):
            L.frame("%s %.2f 秒" % (w, t)); field(L, 8.0 + t if w == "end" else t, t if w == "end" else -1.0)
        return L.render(out, sheet_cols=1 if w[:5] == "field" else 2)
    if w == "fieldb":
        L = scene("day", BLUE, bg=DAYB); L.frame("青"); field(L, 6.0); return L.render(out)
    if w in ("f1", "f1b", "f2", "f2b", "f1n", "f1bn", "f2bn", "f1k", "f1bk", "f2bk"):
        b = "b" in w; L = scene({"n": "night", "k": "dark"}.get(w[-1], "day"), BLUE if b else RED, bg="C:/xgear_tools/ri1vfx/cap/%s/%s_0000.jpg" % ("n1" if w[-1] == "n" else "k6", w[:2].upper()) if w[-1] in "nk" else (DAYB if b else DAY), W=1280, H=720, expo=float(os.environ.get("X5_NEX", "1.0")) if w.endswith("n") else 1.0, cam=(-302. if w[:2] == "f1" else -2002., 0., 180.), pitch=-8., yaw=0., fov=88.); L.frame(w); field(L, (ts or [6.0])[0]); return L.render(out)
    if w in ("fs", "fsn", "fsb", "fsbn"):      # 場の出るまでの続き（ゲームの F1 と同じカメラ）
        n = w.endswith("n"); b = "b" in w; L = scene("night" if n else "day", BLUE if b else RED, bg="C:/xgear_tools/ri1vfx/cap/n1/F1_0000.jpg" if n else (DAYB if b else DAY), W=800, H=450, cam=(-302., 0., 180.), pitch=-8., yaw=0., fov=88.)
        for t in ts or [.08, .16, .22, .30, .45, .70, 1.0, 1.36, 1.42, 1.50, 1.65, 2.0]:
            L.frame("%.2f 秒" % t); field(L, t)
        return L.render(out, sheet_cols=3)
    if w in ("cast", "castn", "shot", "shotn", "hold", "holdn", "shotin", "shotinn"):      # 撃つ側 = 溜め・出る瞬間・飛んだ跡（ゲームの H1 と同じカメラ・味方 16 m）/ shotin = 受ける側
        n = w.endswith("n"); q = w[:-1] if n and w != "shotin" else w; q = "shotin" if w == "shotinn" else q; n = w in ("castn", "shotn", "holdn", "shotinn"); C = "C:/xgear_tools/ri1vfx/cap/" + ("n1" if n else "a5")
        L = scene("night" if n else "day", bg=C + ("/H2_0000.jpg" if q == "shotin" else "/H1_0001.jpg"), expo=1.05 if n else .595, W=800, H=450, cam=(-302.3, 0., 175.1), pitch=-8., yaw=0., fov=88.); A, B = ((170., 0., 118.), (1600., 150., 48.)) if q != "shotin" else ((1430., 135., 118.), (0., 0., 48.)); du = .64
        for t in ts or dict(cast=[.01, .03, .06, .10, .14, .19, .25, .32, .40], shot=[.10, .20, .30, .40, .52, .63, .68, .80, .95], shotin=[.06, .14, .22, .32, .44, .56, .63, .70, .85], hold=[.05, .10, .16, .22, .30, .40, .55, .75, 1.0])[q]:
            L.frame("%.2f 秒" % t); hull(L, (0, 0, 48))
            if q == "hold":
                L.m5("X5Cast"); L.draw("X5Cast", "X5Cast", pos=(150., 0., 66.), yaw=6., P=dict(P0=-1., P1=t, P2=1.), vp=dict(Col=(.445, 1., .064, 1.)), tm=t)
            else:
                heal_shot(L, A, B, t, du)
                if t > du:
                    jhit(L, (B[0], B[1], B[2] - 45.), 0., t - du)
        return L.render(out, sheet_cols=3)
    if w in ("rime", "rimen", "rimet"):      # 場で遅い機体の霜: 自機（追いカメラ）と 5 機ぶんの敵（7 m）/ t = 出るまでと消えるまでの続き
        n = w == "rimen"; L = scene("night" if n else "day", bg="C:/xgear_tools/ri1vfx/cap/n1/F1_0000.jpg" if n else DAY, W=800, H=450, cam=(-302., 0., 180.), pitch=-8., yaw=0., fov=88. if w == "rime" else 60.)
        if w == "rimet":
            for t, e, b in ((.08, -1, 0), (.18, -1, 0), (.30, -1, 0), (.60, -1, 0), (3., -1, 1.), (3., .06, 0), (3., .16, 0), (3., .30, 0), (3., .45, 0)):
                L.frame("%.2f 秒%s" % (t, " ・ 解けて %.2f" % e if e >= 0 else "")); rime(L, 0, (0, 0, 12), 0., t, e, b)
            return L.render(out, sheet_cols=3)
        for k in range(5):
            L.frame("自機 " + RK[k]); rime(L, k, (0, 0, 12), 0., 3.)
        for k in range(5):
            L.frame("敵 7 m " + RK[k]); L.cam = np.array((-150., 0., 180.)); rime(L, k, (550, 0, 12), 160., 3., far=1.15)
        return L.render(out, sheet_cols=5)
    if w == "spike":
        L = scene("day", W=960, H=720, cam=(-420, 60, 240), yaw=24., pitch=-9., fov=52.); L.frame("杭の近く"); field(L, 6.0); return L.render(out)
    if w in ("od", "odrun"):
        L = scene()
        for t in ts or [.12, .30, 1.2, 2.4]:
            L.frame("自機 %.2f 秒" % t); hull(L, (0, 0, 42)); aura(L, (0, 0, 42), 0., t, own=1, vel=(18, 0, 0) if w == "odrun" else (0, 0, 0))
        return L.render(out, sheet_cols=2)
    if w in ("odtime", "odend"):
        L = scene(W=640, H=400, bg="C:/xgear_tools/ri1vfx/dev/bg_od.jpg", cam=(-430., -300., 250.), pitch=-19.5, yaw=34.9, fov=62.)
        for t in ts or ([.04, .08, .12, .18, .26, .36, .55, .9, 1.4, 1.9, 2.4, 3.] if w == "odtime" else [0., .15, .3, .5, .7, .9]):
            L.frame("%.2f" % t); hull(L, (0, 0, 42), grey=True); aura(L, (0, 0, 42), 0., t if w == "odtime" else 4. + .35 * t, end=0. if w == "odtime" else t)
        return L.render(out, sheet_cols=4 if w == "odtime" else 3)
    if w in ("jelly", "jellyn"):
        L = scene(bg=NIGHT if w == "jellyn" else DAYB, expo=.595)
        for t in ts or [.35, .75, 1.15, 1.6]:
            L.frame("%.2f 秒" % t); jelly(L, (-200 + 700 * t, 60 + 160 * t, 215 - 30 * t), (1, .22, -.06 + .10 * math.sin(t * 6)), t)
        return L.render(out, sheet_cols=2)
    if w == "jback":
        L = scene(bg=DAYB, W=960, H=540, expo=.595, cam=(-302., 0., 180.), pitch=-8., yaw=0., fov=88.)
        for t in ts or [.14, .28, .42, .60]:
            u = t / .85; L.frame("撃つ側 %.2f 秒" % t); jelly(L, (120 + 1580 * u, 20 + 130 * u, 75 + 60 * math.sin(math.pi * u)), (1, .085, .10 * math.cos(math.pi * u)), t, sz=1.10 * (.70 + .30 * min(u / .25, 1)))
        return L.render(out, sheet_cols=2)
    if w == "jhit":
        L = scene(bg=DAYB, W=960, H=540, expo=.595)
        for t in ts or [.05, .16, .30, .46, .66, .95]:
            L.frame("当たって %.2f 秒" % t); jhit(L, (874, 384, 0), -28., t)
        return L.render(out, sheet_cols=3)
    if w in ("wall", "wallb", "walln"):
        L = scene("night" if w == "walln" else "day", BLUE if w == "wallb" else RED, bg=dict(wallb=DAYB, walln=NIGHT).get(w, DAY)); L.frame("12 m"); wall(L, (500, 0, 0), 0); L.frame("20 m 斜め"); wall(L, (1300, 100, 0), 180 + 35); return L.render(out, sheet_cols=1)
    if w == "grow":
        L = scene(W=640, H=360)
        for ph, f in ((0, 0), (1.2, 0), (1.45, 0), (1.75, 0), (2, 1), (2, .4)):
            L.frame("Phase %g Flash %g" % (ph, f)); wall(L, (400, 0, 0), 0, P=dict(Phase=ph, Flash=f))
        return L.render(out, sheet_cols=3)
    if w in ("whit", "whitn"):         # 撃たれた壁（14 m・0〜0.5 秒）
        L = scene("night" if w == "whitn" else "day", RED, bg=NIGHT if w == "whitn" else DAY, W=800, H=450, cam=(-302., 0., 180.), pitch=-4., yaw=0., fov=60.)
        for t in ts or [0., .03, .07, .13, .20, .30]:
            L.frame("当たって %.2f 秒" % t); L.lp = dict(L.lp, Hit0=(1330., 60., 150., 12.3 - t) if t > 0 else (0, 0, 0, -99.)); wall(L, (1400, 0, 0), 180)
        return L.render(out, sheet_cols=3)
    if w in ("w2", "w2b", "w2n"):      # ゲームの W2 と同じ低いカメラ・14 m 先の壁
        L = scene("night" if w == "w2n" else "day", BLUE if w == "w2b" else RED, bg=dict(w2b=DAYB, w2n=NIGHT).get(w, DAY), W=1280, H=720, cam=(-302., 0., 180.), pitch=-8., yaw=0., fov=88.); L.frame(w); wall(L, (1400, 0, 0), 180); return L.render(out)
    if w in ("br2", "br2e"):           # ゲームの W1 と同じ距離の割れ（e = 寿命の終わり）
        L = scene(W=720, H=440, cam=(-302., 0., 180.), pitch=-2., yaw=0., fov=50.)
        for t in (ts or ([.0, .02, .05, .09, .15, .25, .4, .6, .9] if w == "br2" else [.0, .06, .12, .2, .3, .42, .56, .72, .9])):
            L.frame("%.2f 秒" % t); wall(L, (1100, 0, 0), 180, mask=27 if w == "br2" else 0)
            for i in ([2] if w == "br2" else range(5)):
                brk(L, (1100, 0, 0), 180, i, t, 0. if w == "br2" else 1., -1. if w == "br2" else 0.)
        return L.render(out, sheet_cols=3)
    if w == "brk":
        L = scene(W=960, H=540)
        for t in ts or (0.02, .10, .22, .40, .65, 1.0):
            L.frame("割れて %.2f 秒" % t); wall(L, (420, 0, 0), 0, mask=27); brk(L, (420, 0, 0), 0, 2, t)
        return L.render(out, sheet_cols=2)
    if w == "wend":
        L = scene("day", BLUE, bg=DAYB, W=960, H=540)
        for t in ts or (.05, .20, .40, .60, .85, 1.1):
            L.frame("寿命で崩れる %.2f 秒" % t)
            for i in range(5):
                brk(L, (420, 0, 0), 0, i, t, 1., 0.)
        return L.render(out, sheet_cols=2)
    if w in ("o2", "o2e", "j2", "j3", "h3", "o2n", "o2en", "j2n", "h3n"):      # ゲームの撮りの枚（cap/a5・夜は cap/<X5_NBG>）を下敷きに、同じカメラで（オーラ 自機 / 敵 12 m・弾 撃つ側 / 受ける側）。露出の倍率 .595 = 試合の昼の値
        C = "C:/xgear_tools/ri1vfx/cap/" + (os.environ.get("X5_NBG", "n1") if w.endswith("n") else "a5"); q = w.rstrip("n"); bg, cz = dict(o2=("O1_0000", 174.), o2e=("O2_0000", 174.), j2=("H1_0001", 175.1), j3=("H2_0000", 175.3), h3=("H2_0000", 175.3))[q]
        L = scene("night" if w.endswith("n") else "day", bg="%s/%s.jpg" % (C, bg), expo=.595 if not w.endswith("n") else 1.05, W=1280, H=720, cam=(-302.3, 0., cz), pitch=-8., yaw=0., fov=88.)
        if q in ("o2", "o2e"):
            p = (0, 0, 51) if q == "o2" else (1200, 150, 51)
            for t in ts or [.12, .18, .25, .5, 1.0, 1.7, 2.4, 3.5]:
                L.frame("%.2f 秒" % t); hull(L, p, yaw=0. if q == "o2" else 180.); aura(L, p, 0. if q == "o2" else 180., t, own=1 if q == "o2" else 0)
        elif q == "h3":
            for t in ts or [.05, .12, .20, .30, .42, .52, .62, .75]:
                L.frame("当たって %.2f 秒" % t); hull(L, (0, 0, 48)); jhit(L, (0, 0, 3), 0., t)
        else:
            a, b = np.array((150., 10., 70.)), np.array((1700., 150., 48.)); a, b = (a, b) if q == "j2" else (np.array((1550., 140., 70.)), np.array((0., 0., 48.)))
            for u in ts or [.10, .25, .42, .60, .75, .90]:
                t = u * .62; pos = a + (b - a) * u + np.array((0, 0, 60. * math.sin(math.pi * u))); d = (b - a) / np.linalg.norm(b - a) + np.array((0, 0, .11 * math.cos(math.pi * u))); L.frame("進み %.2f" % u)
                if q == "j3":
                    hull(L, (0, 0, 48))
                jelly(L, pos, d, t + .02, sz=1.10 * (.70 + .30 * min(u / .25, 1)))
        return L.render(out, sheet_cols=2)
    raise SystemExit("🔴 知らない場面: " + w)


STUB = "struct FV5 { float4 SkyIrradianceEnvironmentMap[8]; float4 SkyLightColor; };\nstruct FR5 { float4 DirectionalLightColor; float3 DirectionalLightDirection; float3 ViewForward; };\ncbuffer CV5 { FV5 View; FR5 ResolvedView; float4 k5[64]; };\n"


def rules():
    """UE の決まりとのぶつかり（下見では出ない物）: 「動きの向き」（vel）を書く半透明の材は、場面の深さ（Sdp）を読めない = 材が丸ごと既定の材に落ちる（2026-12-23 content v13 で X5Vap）"""
    bad = 0
    for nm, d in XS.MATS.items():
        for w, t in (("code", d.get("code", "")), ("wpo", d.get("wpo") or "")):
            i = d.get("inputs" if w == "code" else "wpo_inputs") or []
            if d.get("vel") and ("Sdp" in i or "Sdp" in t):
                bad += 1; print("🔴 %s（%s）: 動きの向き（vel）と場面の深さ（Sdp）は一緒に使えない" % (nm, w))
            if "#" in t or "//" in t:
                bad += 1; print("🔴 %s（%s）: 式に # か // が在る = UE では式が 1 行につぶれて、その後ろが全部消える（2026-12-23 X5Frst が既定の材に落ちた）" % (nm, w))
    return bad


def check():
    """全部の材の式を fxc に通す: UE 用（描画の値の頭 = 型だけの仮の物）。落ちた物の名と行を出す"""
    import re
    fxc = r"C:\Program Files (x86)\Windows Kits\10\bin\10.0.26100.0\x64\fxc.exe"; X = Look5(W=64, H=64).X; T = dict(X["_TYPES"], Exk="float"); bad = rules()
    from concurrent.futures import ThreadPoolExecutor

    def one(j):
        key, d, part = j; code = d["code"] if part == "code" else d["wpo"]; ins = d["inputs"] if part == "code" else d["wpo_inputs"]; args = ["%s %s" % (T[i], i) for i in ins] + ["float %s" % p for p in d.get("params", {})] + ["float4 %s" % p for p in d.get("vparams", {})]; n = 0; call = []
        for a in args:
            t = a.split()[0]; call.append("k5[%d]%s" % (n, dict(float=".x", float2=".xy", float3=".xyz", float4="")[t])); n += 1
        outs = d.get("outs", []) if part == "code" else []; decl = "".join("Texture2D %s; SamplerState %sSampler;\n" % (t, t) for t in list(d.get("tex", [])) + (["FMap"] if "FMAP5(" in code else []))
        src = ("#define Texture2DSample(T, S, UV) T.Sample(S, UV)\n#define Texture2DSampleLevel(T, S, UV, L) T.SampleLevel(S, UV, L)\n#define Texture2DSampleGrad(T, S, UV, X, Y) T.SampleGrad(S, UV, X, Y)\n" + "#define FMAP5(q) Texture2DSampleLevel(FMap, FMapSampler, (q) / 3000.0 + 0.5, 0.0)\n" + STUB + "#define VELP5 " + ("1" if os.environ.get("X5_VELP") else "0") + "\n" + "#define SDO5(o) (k5[60].x + dot(o, k5[60].yz))\n#define VR5 k5[61].xyz\n#define VU5 k5[62].xyz\n#define FP5 k5[63].x\n" + decl + X["PRELUDE"] + "\n" + (X["PRELUDE2"] if part == "code" else X["PRELUDE2_VS"]) + "\n"
               + "%s fn(%s%s)\n{\n%s\n}\n" % ("float4" if part == "code" else "float3", ", ".join(args), "".join(", inout float%s %s" % ("" if w == 1 else str(w), o) for o, w in outs), code.replace(";", ";\n"))
               + "float4 main(float4 p : SV_Position) : SV_Target { %s float4 r = %s; return r%s; }\n" % ("".join("float%s %s = 0; " % ("" if w == 1 else str(w), o) for o, w in outs), ("fn(%s)" if part == "code" else "float4(fn(%s), 1)") % ", ".join(call + [o for o, w in outs]), "".join(" + %s.%s" % (o, "x" if w == 1 else "xyzz") for o, w in outs)))
        src = src.replace("%s.x" % "oRo", "oRo").replace("oAo.x", "oAo"); f = tempfile.NamedTemporaryFile("w", suffix=".hlsl", delete=False, encoding="ascii"); f.write(src); f.close(); aso = f.name + ".txt"
        r = subprocess.run([fxc, "/nologo", "/T", "ps_5_0", "/E", "main", "/Fc", aso, f.name], capture_output=True, text=True, encoding="cp932", errors="replace"); ni = ""
        if r.returncode == 0:
            q = re.search(r"Approximately (\d+) instruction", open(aso, encoding="ascii", errors="replace").read()); ni = q.group(1) if q else "?"; os.unlink(aso)
        os.unlink(f.name); return key, part, r.returncode, ni, ((r.stdout or "") + (r.stderr or "")).replace(f.name, "<式>")[:1500], src
    jobs = [(k, d, p) for k, d in XS.MATS.items() for p in (("code", "wpo") if d.get("wpo") else ("code",))]
    with ThreadPoolExecutor(8) as ex:
        for key, part, rc, ni, msg, src in ex.map(one, jobs):
            w = [l for l in msg.splitlines() if "warning" in l]
            if rc:
                bad += 1; print("🔴 %s.%s\n%s" % (key, part, msg)); open(tempfile.gettempdir() + "/x5_bad_%s_%s.hlsl" % (key, part), "w", encoding="ascii").write(src)
            else:
                print("✅ %-9s %-4s 命令 %s%s" % (key, part, ni, (" ・警告 %d: %s" % (len(w), w[0][:150])) if w else ""))
    print("落ちた %d / %d" % (bad, len(jobs))); return 1 if bad else 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8"); t0 = time.time()
    if len(sys.argv) > 1 and sys.argv[1] == "check":
        sys.exit(check())
    if len(sys.argv) < 3:
        raise SystemExit(__doc__)
    print(run(sys.argv[1], sys.argv[2], [float(x) for x in sys.argv[3].split(",")] if len(sys.argv) > 3 else None), "%.1f 秒" % (time.time() - t0))
