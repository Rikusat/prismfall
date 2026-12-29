# -*- coding: utf-8 -*-
"""x6_look — 本作成 1 回目の材と網（x6_shaders.py・x6_build.py）を UE なしで描く下見 + 式の確かめ（fxc）。数秒で見て直すための物 = 合否は UE の画で決める。

使い方:  py -3 -X utf8 tools/vfx/x6_look.py check                                   … 全部の材の式を fxc に通す（UE 用の頭）
         py -3 -X utf8 tools/vfx/x6_look.py <場面>[n] <出す.jpg> [秒,秒…] [列] [切り取り x0,y0,x1,y1] [倍率]   … n を付けると夜
場面 = s1〜s4 構え（自分・敵 6.5 m・味方 8 m・敵 25 m）/ k1〜k4 破甲（6.5 m・11 m・25 m・自分）/ g1 自分のゲートインパクト / g3 敵の（外 20 m）/ c1 制圧 2 倍（自分）/ c3 味方 / p1… パネル
下敷き = 実物の効果なしの枚（D:/xgear_tools/vfx_r1/cap/bgd・bgn = 撮った時のカメラの場所を <名>.txt から読む）
"""
import inspect
import math
import os
import re
import subprocess
import sys
import tempfile
import textwrap
import time

import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__)).replace("\\", "/")
sys.path.insert(0, HERE)
import x5_look as L5
import x2_look
import x5_build as XB
import x5_shaders as X5S
import x6_build as X6B
import x6_post as X6P
import x6_shaders as XS

D6 = os.environ.get("X6_DIR", "C:/xgear_tools/vfx_x2/x6")
CAP = "D:/xgear_tools/vfx_r1/cap/"
VIO = (.42, .16, 1., 1.); RED, BLUE = L5.RED, L5.BLUE
WARM = tuple(float(x) for x in os.environ.get("X6_WARM", "1.0,0.74,0.44").split(",")) + (1.,)      # パネルと加速の尾の色（Rb 2026-12-28 23:27 = だれが見ても同じ温かい白・C++ の Warm6 と同じ数）
BGN = "X6Bg%d" % os.getpid()
_T5 = {k: v for k, v in L5.PV.items() if k.startswith("X5")}
BZ = (-34., -23., -23., -23., -23.)      # 機体の中心から見た船体の原点の高さ cm（役 0 は下敷きの画に灰色の船体を重ねて合わせた = −34 でぴったり）
SDM = L5.SD5 + "#define SVP6 g_sp5\nstatic float3 g_fw6; static float g_ex6;\n"      # 式の中の色の名前 c と、下見の定数の並び c[] がぶつからないよう、先に控えを取る


def pv6():
    """UE の材の表 → 下見の材の表（場面の光を 4 つ組の口に・背景の曲がりは下敷きの画を読む）"""
    out = {}
    for k, d in XS.MATS.items():
        e = dict(d); c = d["code"]
        c = c.replace(XS.nc(XS.UE_L.replace("* KL", "")), "float GLU = SunC.a > 0.001 ? SunC.a : 1.0;\n").replace(XS.nc(XS.UE_L), XS.PV_L).replace(XS.nc(XS.GL6), "" if d.get("lit6") else "float GLU = SunC.a > 0.001 ? SunC.a : 1.0;\n").replace(XS.nc(XS.DAYU), "float DAY5 = step(MISC.w, 0.8); float DRK5 = 0.0;\n").replace("((float3)ResolvedView.ViewForward)", "g_fw6")
        e["inputs"] = [i for i in d["inputs"] if i != "Exk"]; e["vparams"] = dict(d["vparams"])
        if "SunC" in c:
            e["vparams"].update(L5.LIGHTS["day"])
        if d.get("lit6"):
            i = c.index("oNw = "); t = c[i:]; q = {n: re.search(n + r" = (.*?);", t).group(1) for n in ("oNw", "oRo", "oMe", "oAo", "oSp", "oEm")}; bs = re.search(r"return float4\((.*?), 1\.0\);", t).group(1); j = c.rindex("\n", 0, i) + 1
            c = X5S.LIT + "float GLU = SunC.a > 0.001 ? SunC.a : 1.0; float3 SK6 = SkyC.rgb * (MISC.w < 0.8 ? float3(0.80, 1.22, 2.05) : float3(1.0, 1.0, 1.0)); float3 SU6 = SunC.rgb * (MISC.w < 0.8 ? float3(0.42, 0.86, 1.9) : float3(1.0, 1.0, 1.0));\n" + c[:j] + c[j:i] + "float3 b6_ = %s; float me6 = %s; float3 l6 = LT.lit(b6_ * (1.0 - me6), %s, normalize(CAM.xyz - Wp), (%s) * saturate(4.0 * (%s)), 1.0, max(%s, 0.12), 0.08 * (%s), SunD.xyz, SU6, SK6) + LT.lit(float3(0.0, 0.0, 0.0), %s, normalize(CAM.xyz - Wp), %s, 1.0, max(%s, 0.12), 0.04 + 0.60 * me6, SunD.xyz, SU6, SK6) * me6 * (b6_ * 2.4 + 0.05); return float4(l6 + %s, 1.0);" % (bs, q["oMe"], q["oNw"], q["oAo"], q["oSp"], q["oRo"], q["oSp"], q["oNw"], q["oAo"], q["oRo"], q["oEm"])
            e["vparams"].update(L5.LIGHTS["day"]); e["opaque"] = True
            if "Wp" not in e["inputs"]:
                e["inputs"] = e["inputs"] + ["Wp"]
        if "Pf" in (d.get("wpo_inputs") or []):      # 前のコマの形の口（動きの記録用）= 下見では 0
            e["wpo"] = "float Pf = 0.0; float DT6 = 0.0166;\n" + d["wpo"]; e["wpo_inputs"] = [i for i in d["wpo_inputs"] if i != "Pf"]
        e["code"] = c; e["tex"] = list(d.get("tex", [])) + ([BGN] if d.get("scn") else []); out[k] = e
    return out


PV6 = pv6()


def _render6():
    """x2_look.Look.render の写し。描いた後の処理だけ、速い物（x6_post = にじみの元は「描いた後 − 描く前」）に替える"""
    s = textwrap.dedent(inspect.getsource(x2_look.Look.render)); i = s.index("        a = FR[n].reshape(H, W, 4)"); j = s.index("        if crop:"); assert s.count("bgl = untone(b)") == 1 and s.count("return ims\n") == 1
    s = s[:i] + "        im = Image.fromarray(X6P.post(FR[n].reshape(H, W, 4), bgl, bloom))\n" + s[j:]; s = s.replace("bgl = untone(b)", "bgl = X6P.ungrade(b)"); x2_look.__dict__["X6P"] = X6P; g = {}; exec(compile(s, "render6", "exec"), x2_look.__dict__, g); return g["render"]


class Look6(L5.Look5):
    render_ = _render6()

    def __init__(s, bgname="N00", night=False, **k):
        r = CAP + ({"e": "bgs/", "u": "bgu/"}.get(night) or ("bgn/" if night else "bgd/")) + bgname; night = night is True;      # e = 夕焼け 180 秒・u = 日暮れ 240 秒（光の数は昼のまま）
        t = open(r + ".txt", encoding="utf-8").readline().split("｜"); w = [float(x) for x in t[0].split()]; c = [float(x) for x in t[1].split()]
        s.me = np.array(w[2:5]); s.myaw = w[5]; s.night = night; s.nm6 = bgname; k = dict(dict(W=1920, H=1080, ss=1), **k)
        super().__init__(cam=tuple(c[:3]), pitch=c[3], yaw=c[4], fov=c[5], bg=r + "_0000.jpg", expo=1.05 if night else .595, name="x6_" + bgname, **k); s.floor_z = 7.0; s.X["MATS"].update(PV6); s.lp = dict(L5.LIGHTS["night" if night else "day"]); s.sc = 1.0 / s.expo

    def _shader(s, key):
        if key not in PV6:
            return super()._shader(key)
        r = x2_look.Look._shader(s, key); q = r[0]; k = "float4 MatFn("; sg = "float4 PSMain(VO i, bool ff : SV_IsFrontFace) : SV_Target {"; so = "PO PSMain(VO i, bool ff : SV_IsFrontFace) { PO o;"; assert q.count(k) == 1 and (q.count(sg) == 1 or q.count(so) == 1)
        h = SDM + ("#define SCN6(o) (pow(max(%s.SampleLevel(Smp, clamp((g_sp5 + (o) * %.4f) / float2(%d.0, %d.0), 0.001, 0.999), 0).rgb, 0.0), 4.0) * (10.0 / g_ex6))\n" % (BGN, s.H * s.ss / 1080.0, s.W * s.ss, s.H * s.ss) if PV6[key].get("scn") else "") + "#define SPX6 (%.4f)\n#define SDP6(o) SDF5_(g_sp5 + (o) * SPX6)\n" % (s.H * s.ss / 1080.0)      # 隣の画素の奥行き（UE は 34 の SDPDEF）
        e6 = "MISC.w" if PV6[key].get("raw") or PV6[key].get("lit6") else "min(MISC.w, 0.595)"      # 自分の光だけの材 = 露出の倍率 ExpK が昼も夜も同じ明るさにそろえる（実機の倍率 GAIN6 はこの明るさに合わせた数）
        if e6 != "MISC.w":
            w6 = "r.rgb = r.rgb * MISC.w;"; assert q.count(w6) == 1; q = q.replace(w6, "r.rgb = r.rgb * %s;" % e6)
        q = q.replace(k, h + k).replace(sg, sg + " g_sp5 = i.sp.xy; g_fw6 = normalize(VP3.xyz); g_ex6 = %s;" % e6).replace(so, so + " g_sp5 = i.sp.xy; g_fw6 = normalize(VP3.xyz); g_ex6 = MISC.w;"); return (L5.PRE + q,) + tuple(r[1:])

    def m6(s, nm):
        if nm not in s.meshes:
            d = D6 if nm.startswith("X6") else L5.D; v, t = X6B.load_mesh(d, nm)

            class M:
                pass
            m = M(); m.v = v.reshape(-1); m.t = t.astype(np.uint32); s.meshes[nm] = m

    def d6(s, mesh, mat, pos, yaw=0., scale=(1, 1, 1), P=None, col=None, tm=None, M=None, **vp):
        """col = 色・ほかの 4 つ組は名前で。光を受ける材（raw・lit6）には場面の光を露出の逆数で渡す"""
        s.m6(mesh); d = PV6[mat]; v = dict(vp)
        if "SunC" in d["vparams"]:
            v.update({k: tuple(np.array(q[:3]) * (s.sc if k != "SunD" else 1.)) + (s.sc if k == "SunC" else 0.,) for k, q in s.lp.items() if k in ("SunD", "SunC", "SkyC", "SunE", "SkyE")})
        if col is not None:
            v["Col"] = col
        s.draw(mesh, mat, pos=pos, yaw=yaw, scale=scale, P=P, vp={k: q for k, q in v.items() if k in d["vparams"]}, tm=tm, M=M)

    def hull(s, pos, yaw, role=0):
        """船体（奥行きだけ = 色は下敷きの画に在る）"""
        nm = "HullG%d" % role; q = XB.HULLS[role][1]
        if nm not in s.meshes:
            L5.hull(s, (0, 0, -90000)); s.frames[-1].pop(); V, T, N = XB.glb_mesh(XB.AIP % L5.RK[role]); n = N / np.maximum(np.linalg.norm(N, axis=1), 1e-9)[:, None]; F = np.zeros((len(T) * 3, 18), np.float32); F[:, 0:3] = V[T].reshape(-1, 3); F[:, 3:6] = np.repeat(n, 3, 0); F[:, 14:18] = 1.; r = np.arange(len(F)).reshape(-1, 3)

            class M:
                pass
            m = M(); m.v = F.reshape(-1); m.t = r[:, [0, 2, 1]].reshape(-1).astype(np.uint32); s.meshes[nm] = m
        s.draw(nm, "HullDepth", pos=(pos[0], pos[1], pos[2] + BZ[role]), yaw=yaw - 90., scale=(q, q, q))

    def film(s, mat, pos, yaw, role=0, P=None, col=None, **vp):
        q = XB.HULLS[role][1]; s.d6("X6Hull_%d" % role, mat, (pos[0], pos[1], pos[2] + BZ[role]), yaw=yaw - 90., scale=(q, q, q), P=P, col=col, **vp)

    def out(s, path, cols=0, crop=None, scale=1.0, label=True, save=True):
        for t in sorted({t for fr in s.frames for d in fr for t in (PV6.get(d["mat"]) or _T5.get(d["mat"]) or {}).get("tex", [])}):      # 使う絵 = X5 の置き場へ 1 か所に
            if t.startswith("X6") and t != BGN:
                a, b = "%s/T_X2_%s.png" % (D6, t), "%s/T_X2_%s.png" % (L5.D, t)
                if not os.path.exists(b) or XB.sha(a) != XB.sha(b):
                    import shutil
                    shutil.copyfile(a, b)
        p = "%s/T_X2_%s.png" % (L5.D, BGN); b = np.asarray(Image.open(s.bg).convert("RGB").resize((s.W, s.H), Image.LANCZOS), np.float32) / 255.; Image.fromarray((np.clip(X6P.ungrade(b) / 10., 0, 1) ** .25 * 255 + .5).astype(np.uint8)).save(p)
        try:
            return s.render_(path, sheet_cols=cols, label=label, crop=crop, scale=scale, save=save)
        finally:
            os.unlink(p)


# ════ 場面 ════
def eo(x):
    x = min(max(x, 0.), 1.); return 1 - (1 - x) ** 3


def smooth(a, b, x):
    x = min(max((x - a) / (b - a), 0.), 1.); return x * x * (3. - 2. * x)


def rot(yaw):
    a = math.radians(yaw); return np.array([math.cos(a), math.sin(a), 0.]), np.array([-math.sin(a), math.cos(a), 0.])


HOLD = 6.0


def stance(L, pos, yaw, t, own, role=0, pitch=-8., end=None, col=VIO):
    """構え（C++ と同じ並び）: 床の光 → 船体の膜 → 弧の束 → 砲口のレンズ"""
    pos = np.array(pos, float); D = np.linalg.norm(pos - L.cam); sz = 1. if own else min(max(D / 800., 1.), 2.4); fw, rt = rot(yaw); p1 = max(t - (HOLD - 1.), 0.) if end is None else end; f = (pos[0], pos[1], L.floor_z)
    R0 = 160. if own else 150.; ex = (134., 85., 36., R0); mv = (0., 0., 0., 1. if own else 1.15 * sz ** .55); P = dict(P0=t, P1=p1, P2=1., P3=float(own))
    L.d6("X5Quad", "X6ArcFloor", (f[0], f[1], f[2] + 1.2), yaw=yaw, scale=(4.2, 4.2, 1.), P=dict(P, Hf=420.), col=col, Ex=ex, Mv=mv); L.film("X6ArcRim", pos, yaw, role, P=P, col=col, Ex=ex, Mv=mv); L.d6("X6Arc", "X6Arc", f, yaw=yaw, P=P, col=col, Ex=ex, Mv=mv)
    pr = math.radians(pitch if own else 0.); d = fw * math.cos(pr) + np.array([0, 0, math.sin(pr)]); mz = pos + np.array([0, 0, 30.]) + d * 194.; y = rt; z = np.cross(d, y); mz = mz - d * (8. if own else 20.) - z * (11. if own else 6.); L.d6("X6Lens", "X6Lens", mz, M=np.stack([d, y, z], 1), P=P, col=col, Ex=ex, Mv=(0., 0., 0., float(os.environ.get("X6_LENO", "2.50")) if own else float(os.environ.get("X6_LENF", "2.60")) * sz ** .32))


OWNC = tuple(float(x) for x in os.environ.get("X6_OWNC", "18,-34,24").split(","))      # 自分の割れ目の真ん中（横・前・高さ cm・機体の軸）


def crack(L, pos, yaw, t, frm, role=0, end=0., col=VIO, seed=-0.26, own=0):
    """破甲: frm = 撃った側の場所。当たった所 = 船体の箱の、撃った側を向いた面"""
    pos = np.array(pos, float); d = np.array(frm, float) - pos; d[2] = 0; d /= np.linalg.norm(d); fw, rt = rot(yaw - 90.)
    lo = lambda v: np.array([v @ fw, v @ rt, v[2]]); dl = lo(d); e = np.array([85., 134., 30.]) * .62; k = 1. / math.sqrt((dl[0] / e[0]) ** 2 + (dl[1] / e[1]) ** 2 + 1e-9); h = np.array([dl[0] * k, dl[1] * k, 14. - BZ[role]]); n = np.array([dl[0], dl[1], .45]); n /= np.linalg.norm(n)
    w = pos + fw * h[0] + rt * h[1] + np.array([0, 0, h[2] + BZ[role]]); nw = fw * n[0] + rt * n[1] + np.array([0, 0, n[2]])
    if own: sd = 1. if dl[0] >= 0 else -1.; sf, bk, up = OWNC; h = np.array([sd * sf, bk, up - BZ[role]]); n = np.array([sd * .16, -.82, .55]); n /= np.linalg.norm(n)      # 自分の機体 = 後ろの自分の目から見える、背中の上（当たった側へ寄せる）
    p1 = end if end > 0 else (t - 3.55) / .45; L.film("X6Crack", pos, yaw, role, P=dict(P0=t, P1=p1, P2=1., P3=float(own)), col=col, Hit=tuple(h) + (float(os.environ.get("X6_SEED", str(seed))),), Hn=tuple(n) + (float(os.environ.get("X6_OWNS", "240")) if own else float(os.environ.get("X6_FOES", "310")),), Ec=(85. * .62, 134. * .62, 34., -BZ[role]), Mv=(float(os.environ.get("X6_REHIT", "0")), 0., 0., 0.))
    D = np.linalg.norm(pos - L.cam); tk = min(max(D / 800., 1.), 2.4)
    def hit(w, nw, o, sp, re=None):
        y = np.cross([0, 0, 1.], nw); y /= np.linalg.norm(y); z = np.cross(nw, y); L.d6("X6Hit", "X6Hit", w + nw * 4., M=np.stack([nw, y, z], 1), P=dict(P0=t if re is None else re * 1.3, P1=0. if re is not None else (t - .30) / .45 if own and o < .5 else p1, P2=1., P3=o), col=col, Mv=(0. if re is None else 1., 0., 0., (.8 if own else tk) * (1. if re is None else .95)))
    if not own or t < .75: hit(w, nw, 0., 230.)
    rs = float(os.environ.get("X6_RESEC", "-9"))      # 当て直しの小さい当たり（構えの弾がまた当たった効果の秒）
    if rs > -5 and 0 <= t - rs < .50: hit(w + np.array([0., 12., 9.]), nw, 0., 0., re=t - rs)
    if own: hit(pos + fw * h[0] + rt * h[1] + np.array([0, 0, h[2] + BZ[role]]), fw * n[0] + rt * n[1] + np.array([0, 0, n[2]]), 1., 210.)      # 自分 = 背中の割れ目からも漏れる
    lt6 = min(max((p1 + 2.6) / 2.6, 0.), 1.); lt6 = lt6 * lt6 * (3 - 2 * lt6); bq = ((t + .9 * lt6 * lt6) / .80) % 1.; ss = lambda a, b, x: (lambda u: u * u * (3 - 2 * u))(min(max((x - a) / (b - a), 0.), 1.)); pu = math.exp(-bq * 4.2) * ss(0., .05, bq) * ss(.35, .7, t); pl = (.9 * math.exp(-max(t - .04, 0) / .12) + (.24 + .50 * pu) * (1 - min(max(p1, 0.), 1.))); L.d6("X5Quad", "X6Pool", (w[0], w[1], L.floor_z + 1.1), yaw=0., scale=(1.9, 1.9, 1.), P=dict(P0=pl, P1=0., P2=1., P3=1.), col=col)


def gate(L, o, t, team, life=.45, Rs=1400., own=0):
    """ゲートインパクト: 床 → 壁 → ほこりと火花"""
    o = np.array((o[0], o[1], L.floor_z), float); ex = (Rs, life, 0., 0.); P = dict(P0=t, P1=0., P2=1., P3=float(own))
    L.d6("X5Quad", "X6WFloor", o + [0, 0, 1.0], scale=(14.8, 14.8, 1.), P=dict(P, Hf=1480.), col=team, Ex=ex)
    if t < life:
        L.d6("X6Ring", "X6Wall", o, P=P, col=team, Ex=ex, Cn=tuple(o) + (0.,))
    L.d6("X6Dust", "X6Dust", o, P=P, col=team, Ex=ex)


def cap(L, pos, t, own, team, bl=1., yaw=0., ph=1.1):
    """制圧 2 倍: 床の光（渦を巻いて足元へ吸い込まれる筋 + 弧の映り込み）→ 弧 2 本と全周の細い糸・両脇で昇る筋。Mv = 回り始めの角・横の比・弧の高さ・太さ"""
    pos = np.array(pos, float); D = np.linalg.norm(pos - L.cam); sz = 1. if own else min(max(D / 800., 1.), 2.4); R0 = 134. * (1.08 if own else 1.22); f = np.array((pos[0], pos[1], L.floor_z)); P = dict(P0=t, P1=bl, P2=min(max((6. - t) / .30, 0.), 1.), P3=float(own))
    mv = (ph, CAPEY[0] if own else CAPEY[1], CAPZ[0] if own else CAPZ[1], sz ** .8); ex = (134., 85., 36., R0)
    cr = float(os.environ.get("X6_CAPR", "4.8")); L.d6("X5Quad", "X6CapFloor", f + [0, 0, 1.3], yaw=yaw, scale=(cr, cr, 1.), P=dict(P, Hf=cr * 100.), col=team, Ex=ex, Mv=mv); L.d6("X6Cap", "X6Cap", f, yaw=yaw, P=P, col=team, Ex=ex, Mv=mv)


CAPEY = (.86, .84); CAPZ = (26., 15.)      # 弧の楕円の横の比・床からの高さ cm（自分・ほかの機体。C++ の X6CapDraw と同じ数）


def pad(L, ct, t, yaw=0., end=0., hit=None):
    """加速パネル: 床の光 → 装置（不透明）→ 光の膜と柱（だれが見ても同じ・チームの色なし = Rb 2026-12-28 23:27）"""
    team = WARM
    ct = np.array((ct[0], ct[1], L.floor_z), float); ta = .30; ph = .35 * t + .55 * (.5 * t * t / ta if t < ta else t - .5 * ta); P = dict(P0=t, P1=end, P2=1., P3=1., Ph=ph * 2.); arm = min(t / ta, 1.)
    L.d6("X6Pad", "X6Pad", ct, yaw=yaw, P=dict(P, Arm=arm), col=team, Hit=tuple(hit) if hit else (0., 0., 9., 0.)); fw = PV6["X6PadFloor"].get("params", {}).get("Fw", 0.); hf = PV6["X6PadFloor"].get("params", {}).get("Hf", 540.) if fw else 460.; cy, sy = math.cos(math.radians(yaw)), math.sin(math.radians(yaw)); L.d6("X5Quad", "X6PadFloor", ct + [fw * cy, fw * sy, .6], yaw=yaw, scale=(hf / 100., hf / 100., 1.), P=dict(P, Hf=hf, **({"Fw": fw} if fw else {})), col=team)
    L.d6("X6PadFx", "X6PadFx", ct, yaw=yaw, P=P, col=team)


NOZ = ((-76., 2.5, -2.5, 12.5, 0.), (-62., 0., -6., 9.5, 31.), (-36., 0., 5., 12., 0.), (-12., 0., 27., 12., 0.), (-104., 0., 22., 9.5, 16.5))      # 推進口（機体の真ん中から前 +・横・上 cm・半径・左右の開き。役ごと = 船体の網を真後ろから描いて測った。C++ の KNoz6 と同じ数）


def tail(L, pos, yaw, t, ln=500., end=0., bend=0., own=1, role=0, nx=0.):
    q = NOZ[role]; team = WARM; pos = np.array(pos, float); sz = 1. if own else min(max(np.linalg.norm(pos - L.cam) / 800., 1.), 2.4); kw = dict(col=team, Ex=(134., 85., 50., ln), Mv=(bend, float(own), t * 3400., sz ** .8), Nz=(q[0] + nx, q[1], q[2] + pos[2] - L.floor_z, q[3]), Nd=(-1., 0., 0., q[4])); P = dict(P0=t, P1=end, P2=1., P3=float(own))
    if "X6TailFloor" in PV6: L.d6("X5Quad", "X6TailFloor", (pos[0], pos[1], L.floor_z + 1.2), yaw=yaw, scale=(4.2, 4.2, 1.), P=dict(P, Hf=420.), **kw)      # 床へ落ちる噴きの光
    L.d6("X6Tail", "X6Tail", (pos[0], pos[1], L.floor_z), yaw=yaw, P=P, **kw)


FOE = dict(N06=(650., 180.), NY6=(650., 180.), NB6=(650., 180.), N11=(1100., 150.), N25=(2500., 300.), N95=(900., 500.), N08=(4600., 900.), N00=(4600., 900.), NP6=(4600., 900.), NP9=(2600., 400.)); ALY = dict(N08=(800., -300.), N95=(800., -400.))


def run(w, out, ts=None, cols=2, crop=None, scale=.5, team=RED, save=True):
    n = {"n": True, "e": "e", "u": "u"}.get(w[-1], False); q = w.rstrip("neu"); bg = dict(s1="N00", s5="NY6", s6="NB6", s2="N06", s3="N08", s4="N25", k1="N06", k2="N11", k3="N25", k4="N00", g1="N95", g3="N25", g0="N00", c1="N00", c3="N08", c2="N06", c4="N25", p1="NP6", p3="NP9", p4="N00", p2="NP6", t1="NP6", t2="N06", t3="N08").get(q, "N00"); R6 = float(os.environ.get("X6_RES", "0.73")); L = Look6(bg, n, W=int(round(1920 * R6)), H=int(round(1080 * R6)))      # 実機は 73 % で描いて伸ばす = 細い線の太さを実機とそろえる（X6_RES=1 で原寸）
    me = L.me; foe = me + np.array(FOE[bg] + (0.,)); aly = me + np.array(ALY[bg] + (0.,)) if bg in ALY else None; foet = BLUE if team == RED else RED
    for t in ts or {"s": [.07, .18, .40, 1.5, 5.4, 5.9], "k": [.03, .07, .14, .32, 1.0, 3.0], "g": [.04, .08, .13, .20, .30, .42], "c": [.10, .30, 1.0, 1.1, 1.2, 2.0], "p": [.05, .12, .22, .34, .55, 2.0], "t": [.05, .12, .30, .80]}[q[0]]:
        L.frame("%s %.2f 秒" % (w, t)); L.hull(me, 0.)
        if bg in FOE:
            L.hull(foe, 90. if q in ("t2", "s5") else 0. if q == "s6" else 180.)
        if aly is not None:
            L.hull(aly, 100. if q == "t3" else 180., 1)
        if q == "s1":
            stance(L, me, 0., t, 1)
        elif q in ("s2", "s4"):
            stance(L, foe, 180., t, 0)
        elif q in ("s5", "s6"):      # 敵を真横から（s5）・真後ろから（s6）
            stance(L, foe, 90. if q == "s5" else 0., t, 0)
        elif q == "s3":
            stance(L, aly, 180., t, 0, 1)
        elif q in ("k1", "k2", "k3"):
            crack(L, foe, 180., t, me, end=min(max((t - 3.5) / .5, 0), 1))
        elif q == "k4":
            crack(L, me, 0., t, me + [900, 100, 0], end=min(max((t - 3.5) / .5, 0), 1), own=1)
        elif q in ("g1", "g0"):
            gate(L, me, t, team, own=1)
            if t > .3:
                cap(L, me, t - .0, 1, team)
        elif q == "g3":
            gate(L, me + [float(os.environ.get("X6_GX", "2000")), 100., 0.], t, foet)
        elif q == "c1":
            cap(L, me, t, 1, team)
        elif q == "c3":
            cap(L, aly, t, 0, team, yaw=180.); L.film("X6ArcRim", aly, 180., 1, P=dict(P0=t, P1=0., P2=.55 * smooth(.34, .9, t), P3=0.), col=team, Ex=(134., 85., 36., 163.), Mv=(0., 0., 0., 1.))
        elif q in ("c2", "c4"):
            cap(L, foe, t, 0, foet, yaw=180.); L.film("X6ArcRim", foe, 180., 0, P=dict(P0=t, P1=0., P2=.55 * smooth(.34, .9, t), P3=0.), col=foet, Ex=(134., 85., 36., 163.), Mv=(0., 0., 0., 1.))
        elif q == "p1":
            pad(L, me + [500., 0., 0.], t, yaw=float(os.environ.get("X6_PYAW", "0")), end=max(t - 2.6, 0) / .4)
        elif q == "p2":
            xh = min(-230. + 4400. * t, 240.); pad(L, me + [-xh, 0., 0.], 3. + t, hit=(xh, 0., t, 1.)); tail(L, me, 0., t, ln=900.)
        elif q == "p3":
            pad(L, me + [900., 0., 0.], t, yaw=float(os.environ.get("X6_PYAW", "0")))
        elif q == "p4":
            pad(L, me + [float(os.environ.get("X6_FAR", "2600")), -100., 0.], t)
        elif q == "t1":
            tail(L, me + [float(os.environ.get("X6_TX", "0")), 0., 0.], 0., t, ln=630. * (1. - np.exp(-t * 12.)), end=max(t - 1.2, 0) / .26, nx=float(os.environ.get("X6_NX", "0")))
        elif q == "t2":
            tail(L, foe, 90., t, ln=630. * (1. - np.exp(-t * 12.)), end=max(t - 1.2, 0) / .26, own=0)
        elif q == "t3":
            tail(L, aly, 100., t, ln=630. * (1. - np.exp(-t * 12.)), end=max(t - 1.2, 0) / .26, own=0, role=1)
        elif q == "j0":
            pass
    return L.out(out, cols=cols, crop=tuple(int(round(c * R6)) for c in crop) if crop else None, scale=scale / R6, save=save)


# ════ 式の確かめ（UE 用の頭のまま fxc に通す）════
UEM = "#define SVP6 (P6.xy)\n#define SCN6(o) (float3(0.5, 0.5, 0.5) + (o).xyx * 0.001)\n#define SPX6 (0.73)\n#define SDP6(o) (900.0 + (o).x + (o).y)\nstatic float4 P6;\nstruct SP6 { float4 SvPosition; };\nstatic SP6 Parameters;\n"


def rules():
    bad = 0; s34 = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "ue", "34_build_cc_vfx6.py"), encoding="utf-8").read(); q = re.search(r"^X6_TEX = \{(.*?)\}$", s34, re.M); have = set(re.findall(r'"(X6\w+)"', q.group(1))) if q else set()      # 絵の表（工程 34）に無い絵を材が使っていないか = UE を起こす前に止める
    for nm, d in XS.MATS.items():
        for t in d.get("tex", []):
            if t.startswith("X6") and t not in have:
                bad += 1; print("🔴 %s: 絵 %s が工程 34 の表 X6_TEX に無い" % (nm, t))
    for nm, d in XS.MATS.items():
        for w, t in (("code", d.get("code", "")), ("wpo", d.get("wpo") or "")):
            i = d.get("inputs" if w == "code" else "wpo_inputs") or []
            if d.get("vel") and (("Sdp" in i and w != "code") or "SDO5(" in t):      # 式の Sdp・SDP6 は、動きの記録を書く段だけ工程 34 が消す
                bad += 1; print("🔴 %s（%s）: 動きの向き（vel）と場面の深さ（Sdp）は一緒に使えない" % (nm, w))
            if "#" in t or "//" in t:
                bad += 1; print("🔴 %s（%s）: 式に # か // が在る = UE では式が 1 行につぶれて、その後ろが全部消える" % (nm, w))
            if "SCN6(" in t and not d.get("scn"):
                bad += 1; print("🔴 %s（%s）: 背景の色を読むのに scn=True が無い" % (nm, w))
            if "SDP6(" in t and "Sdp" not in i:
                bad += 1; print("🔴 %s（%s）: 隣の深さを読むのに入力 Sdp が無い" % (nm, w))
            if w == "wpo" and any(k in t for k in ("ddx(", "ddy(", "fwidth(", "Sdp", "SCN6(", "SDP6(")):
                bad += 1; print("🔴 %s: 頂点の段で使えない物が在る" % nm)
            for a in ("Sdp", "Pd", "Lp", "Vc", "Wp", "Cp", "Ox", "Oy", "UV1", "UV2", "UV3"):
                if re.search(r"(?<![A-Za-z0-9_])%s(?![A-Za-z0-9_])" % a, t) and a not in i:
                    bad += 1; print("🔴 %s（%s）: 入力 %s が並びに無い" % (nm, w, a))
    return bad


def check():
    fxc = r"C:\Program Files (x86)\Windows Kits\10\bin\10.0.26100.0\x64\fxc.exe"; X = L5.Look5(W=64, H=64).X; T = dict(X["_TYPES"], Exk="float", Pf="float"); bad = rules(); C5 = dict(float=".x", float2=".xy", float3=".xyz", float4="")
    from concurrent.futures import ThreadPoolExecutor

    def one(j):
        key, d, part = j; vel = part == "vel"; part = "code" if vel else part; code = ("\n#define DT6 (0.0166)\n" if "DT6" in d[part] else "") + "\n#define VELP5 %d\n" % vel + ("#define Sdp 1000000.0\n#undef SDP6\n#define SDP6(o) 1000000.0\n" if vel else "") + d[part] + ("\n#undef Sdp\n" if vel else ""); ins = d["inputs"] if part == "code" else (["UV2", "Lp", "Pf"] if part == "flow" else d["wpo_inputs"]); args = ["%s %s" % (T[i], i) for i in ins] + ["float %s" % p for p in d.get("params", {})] + ["float4 %s" % p for p in d.get("vparams", {})]; call = ["k5[%d]%s" % (n, C5[a.split()[0]]) for n, a in enumerate(args)]
        tex = list(d.get("tex", [])) if part == "code" else []; decl = "".join("Texture2D %s; SamplerState %sSampler;\n" % (t, t) for t in tex); outs = d.get("outs", []) if part == "code" else []
        src = ("#define Texture2DSample(T, S, UV) T.Sample(S, UV)\n#define Texture2DSampleLevel(T, S, UV, L) T.SampleLevel(S, UV, L)\n#define Texture2DSampleGrad(T, S, UV, X, Y) T.SampleGrad(S, UV, X, Y)\n" + UEM + L5.STUB + decl
               + "%s fn(%s%s)\n{\n%s\n%s\n%s\n}\n" % ("float4" if part == "code" else "float3", ", ".join(args), "".join(", inout float%s %s" % ("" if w == 1 else str(w), o) for o, w in outs), X["PRELUDE"], X["PRELUDE2"] if part == "code" else X["PRELUDE2_VS"], code.replace(";", ";\n"))
               + "float4 main(float4 p : SV_Position) : SV_Target { P6 = p; Parameters.SvPosition = p; %s float4 r = %s; return r%s; }\n" % ("".join("float%s %s = 0; " % ("" if w == 1 else str(w), o) for o, w in outs), ("fn(%s%s)" if part == "code" else "float4(fn(%s%s), 1.0)") % (", ".join(call), "".join(", " + o for o, _ in outs)), "".join(" + %s" % ("%s.xyzz" % o if w == 3 else o) for o, w in outs)))
        f = tempfile.NamedTemporaryFile("w", suffix=".hlsl", delete=False, encoding="ascii"); f.write(src); f.close(); aso = f.name + ".txt"; r = subprocess.run([fxc, "/nologo", "/T", "ps_5_0", "/E", "main", "/Fc", aso, f.name], capture_output=True, text=True, encoding="cp932", errors="replace"); ni = ""
        if r.returncode == 0:
            q = re.search(r"Approximately (\d+) instruction", open(aso, encoding="ascii", errors="replace").read()); ni = q.group(1) if q else "?"; os.unlink(aso)
        os.unlink(f.name); return key, "vel" if vel else part, r.returncode, ni, ((r.stdout or "") + (r.stderr or "")).replace(f.name, "<式>")[:1500], src
    jobs = [(k, d, p) for k, d in XS.MATS.items() for p in (("code",) + tuple(q for q in ("vel", "wpo", "flow") if d.get(q)))]      # vel = 動きの記録を書く段の形
    with ThreadPoolExecutor(8) as ex:
        for key, part, rc, ni, msg, src in ex.map(one, jobs):
            w = [l for l in msg.splitlines() if "warning" in l]
            if rc:
                bad += 1; print("🔴 %s.%s\n%s" % (key, part, msg)); open(tempfile.gettempdir() + "/x6_bad_%s_%s.hlsl" % (key, part), "w", encoding="ascii").write(src)
            else:
                print("✅ %-10s %-4s 命令 %s%s" % (key, part, ni, (" ・警告 %d: %s" % (len(w), w[0][:150])) if w else ""))
    print("落ちた %d / %d" % (bad, len(jobs))); return 1 if bad else 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8"); t0 = time.time()
    if len(sys.argv) > 1 and sys.argv[1] == "check":
        sys.exit(check())
    if len(sys.argv) < 3:
        raise SystemExit(__doc__)
    a = sys.argv + [""] * 6; ims = []; crop = tuple(int(x) for x in a[5].split(",")) if a[5] else None      # 場面は + でつなげる（例 s1+s1n = 昼と夜を 1 枚の紙に）
    for w in a[1].split("+"):
        ims += run(w, None, [float(x) for x in a[3].split(",")] if a[3] else None, 1, crop, float(a[6] or .5), BLUE if os.environ.get("X6_TEAM") == "2" else RED, save=False)
    c = int(a[4] or 2); w, h = ims[0].size; sh = Image.new("RGB", (w * c + 4 * (c - 1), (h + 4) * ((len(ims) + c - 1) // c) - 4))
    for i, im in enumerate(ims):
        sh.paste(im, ((i % c) * (w + 4), (i // c) * (h + 4)))
    sh.save(a[2], quality=90); print(sh.size, "%.1f 秒" % (time.time() - t0))
