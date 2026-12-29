# -*- coding: utf-8 -*-
"""RI1 段 1d: VFX の見えの下見（UE なし）。材の式 = tools/vfx/x2_shaders.py・網 = x2_meshes.py・絵 = x2_textures.py をそのまま GPU（D3D11）で描く。
   何のため = content の工程（1 回 数分〜28 分）と撮りの前に、色・線の太さ・形・動きの並びを数秒で見て直す。合否は UE の画で決める（これは下見）。
   置き場 = C:/xgear_tools/vfx_x2/look/（道具の実行ファイル・途中の物）。git に入れない。
   UE と違う所（既知）: にじみは近似・時間の平滑（TSR）は 2 倍の大きさで描いて縮める・光を受ける物は描かない・画の調子は UE の既定の曲線（青の補正と色域の拡げを省く）。

   使い方: from x2_look import Look; L = Look(W, H, cam=…, pitch=…, fov=88, bg="…jpg"); L.draw("IceDisc", "IcePlate", pos=…, …); L.render("出す.png")
"""
import math, tempfile, shutil
import os
import runpy
import subprocess
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = "C:/xgear_tools/vfx_x2/look"
TEXD = "C:/xgear_tools/vfx_x2/tex"
BLUE = (0.20, 0.55, 1.00)
RED = (1.00, 0.16, 0.20)
LIME = (0.4452, 1.0, 0.0648)

_SEM = {"UV": "TEXCOORD0", "UV1": "TEXCOORD1", "UV2": "TEXCOORD2", "UV3": "TEXCOORD3"}


def _exe():
    """道具を作る（元が新しい時だけ）"""
    os.makedirs(OUT, exist_ok=True)
    src = os.path.join(HERE, "x2_look", "x2look.cpp")
    exe = OUT + "/x2look.exe"
    if os.path.exists(exe) and os.path.getmtime(exe) > os.path.getmtime(src):
        return exe
    vc = r"C:\Program Files (x86)\Microsoft Visual Studio\2022\BuildTools\VC\Auxiliary\Build\vcvars64.bat"
    cpp = OUT + "/x2look.cpp"
    with open(src, "rb") as f, open(cpp, "wb") as g:
        g.write(b"\xef\xbb\xbf" + f.read())
    bat = OUT + "/_mk.bat"
    with open(bat, "w", encoding="ascii") as f:
        f.write('@echo off\r\ncall "%s" >nul\r\ncd /d C:\\xgear_tools\\vfx_x2\\look\r\ncl /nologo /O2 /EHsc /std:c++17 /utf-8 x2look.cpp /Fe:x2look.exe\r\n' % vc)
    r = subprocess.run(["cmd", "/c", bat.replace("/", "\\")], capture_output=True, text=True, encoding="cp932", errors="replace")
    if not os.path.exists(exe) or r.returncode != 0:
        raise SystemExit("🔴 下見の道具を作れない:\n" + r.stdout[-2000:] + r.stderr[-2000:])
    return exe


# ---- 画の調子（UE の既定のフィルムの曲線。AP1 で 1 成分ずつ）と、その逆 ----
_S2A = np.array([[0.6131324, 0.3395381, 0.0474166], [0.0701245, 0.9163940, 0.0134515], [0.0205877, 0.1095745, 0.8697854]])   # sRGB → AP1
_A2S = np.linalg.inv(_S2A)
_AY = np.array([0.2722287168, 0.6740817658, 0.0536895174])
_SL, _TOE, _SH, _BC, _WC = 0.88, 0.55, 0.26, 0.0, 0.04


def _curve(x):
    ts = 1 + _BC - _TOE; ss = 1 + _WC - _SH
    bt = (0.18 + _BC) / ts - 1
    tm = math.log10(0.18) - 0.5 * math.log((1 + bt) / (1 - bt)) * (ts / _SL)
    sm = (1 - _TOE) / _SL - tm
    shm = _SH / _SL - sm
    lc = np.log10(np.maximum(x, 1e-9))
    st = _SL * (lc + sm)
    toe = -_BC + (2 * ts) / (1 + np.exp((-2 * _SL / ts) * (lc - tm)))
    sho = (1 + _WC) - (2 * ss) / (1 + np.exp((2 * _SL / ss) * (lc - shm)))
    toe = np.where(lc < tm, toe, st); sho = np.where(lc > shm, sho, st)
    t = np.clip((lc - tm) / (shm - tm), 0, 1)
    t = 1 - t if shm < tm else t
    t = (3 - 2 * t) * t * t
    return np.maximum(0, toe + (sho - toe) * t)


_LX = np.logspace(-5, 2.2, 4096); _LY = np.maximum.accumulate(_curve(_LX) + np.arange(4096) * 1e-9)


def tonemap(lin):
    c = np.maximum(lin @ _S2A.T, 0)
    y = (c @ _AY)[..., None]; c = y + (c - y) * 0.96
    c = np.interp(np.maximum(c, 1e-5), _LX, _LY)
    y = (c @ _AY)[..., None]; c = y + (c - y) * 0.93
    c = np.clip(c @ _A2S.T, 0, 1)
    return np.where(c <= 0.0031308, c * 12.92, 1.055 * np.power(c, 1 / 2.4) - 0.055)


def untone(srgb):
    c = np.where(srgb <= 0.04045, srgb / 12.92, ((srgb + 0.055) / 1.055) ** 2.4)
    c = np.maximum(c @ _S2A.T, 0)
    y = (c @ _AY)[..., None]; c = np.maximum(y + (c - y) / 0.93, 1e-5)
    c = np.interp(np.minimum(c, _LY[-1] * 0.999), _LY, _LX)
    y = (c @ _AY)[..., None]; c = np.maximum(y + (c - y) / 0.96, 0)
    return np.maximum(c @ _A2S.T, 0)


def _blur(a, s):
    from scipy.ndimage import gaussian_filter1d
    return gaussian_filter1d(gaussian_filter1d(a, s, axis=0, mode="nearest"), s, axis=1, mode="nearest")


VS = """
struct VI { float3 p : POSITION; float3 n : NORMAL; float2 u0 : TEXCOORD0; float2 u1 : TEXCOORD1; float2 u2 : TEXCOORD2; float2 u3 : TEXCOORD3; float4 c : COLOR; };
struct VO { float4 sp : SV_Position; float3 wp : TEXCOORD0; float3 n : TEXCOORD1; float2 u0 : TEXCOORD2; float2 u1 : TEXCOORD3; float2 u2 : TEXCOORD4; float2 u3 : TEXCOORD5; float4 vc : TEXCOORD6; float pd : TEXCOORD7; float3 lp : TEXCOORD8; };
cbuffer CB : register(b0) { float4 c[48]; };
#define VP0 c[0]
#define VP1 c[1]
#define VP2 c[2]
#define VP3 c[3]
#define W0 c[4]
#define W1 c[5]
#define W2 c[6]
#define CAM c[7]
#define MISC c[8]
#define OXv c[9]
#define OYv c[10]
#define NF c[11]
"""


class Look:
    def __init__(self, W=1280, H=720, cam=(-718, 0, 296), pitch=-8.0, yaw=0.0, fov=88.0, ss=2, bg=None, expo=0.595, name="look"):
        self.W, self.H, self.ss = W, H, ss
        self.cam = np.array(cam, float); self.pitch, self.yaw, self.fov = pitch, yaw, fov
        self.bg = bg; self.expo = expo; self.name = name
        self.X = runpy.run_path(os.path.join(HERE, "x2_shaders.py"))
        self.frames = [[]]
        self.labels = [""]
        self.meshes = {}; self._mod = None
        p, y = math.radians(pitch), math.radians(yaw)
        self.f = np.array([math.cos(p) * math.cos(y), math.cos(p) * math.sin(y), math.sin(p)])
        self.r = np.array([-math.sin(y), math.cos(y), 0.0])
        self.u = np.cross(self.f, self.r)
        self.k = 1.0 / math.tan(math.radians(fov) / 2)
        self.floor_z = 0.0
        self.boxes = []

    def frame(self, label=""):
        if self.frames[-1] or self.labels[-1]:
            self.frames.append([]); self.labels.append(label)
        else:
            self.labels[-1] = label

    def mesh(self, nm):
        if nm in self.meshes:
            return
        if self._mod is None:
            self._mod = runpy.run_path(os.path.join(HERE, "x2_meshes.py"))
            self._all = {}
        B = self._mod
        if not self._all:
            self._all = B["build_all"]()
        self.meshes[nm] = self._all[nm]

    def draw(self, mesh, mat, pos=(0, 0, 0), yaw=0.0, scale=(1, 1, 1), team=None, P=None, sp=None, vp=None, tm=None, M=None, blend=1):
        """mesh = 網の名前 / mat = 材の表の鍵 / team = (r, g, b)（材が Team を読む時）/ P = {P0:…} / vp = {Col:(…)}"""
        self.mesh(mesh)
        if np.isscalar(scale):
            scale = (scale, scale, scale)
        if M is None:
            a = math.radians(yaw)
            R = np.array([[math.cos(a), -math.sin(a), 0], [math.sin(a), math.cos(a), 0], [0, 0, 1.0]])
            M = R * np.array(scale)[None, :]
        self.frames[-1].append(dict(mesh=mesh, mat=mat, pos=np.array(pos, float), M=np.array(M, float), team=team, P=dict(P or {}), vp=dict(vp or {}), tm=tm, blend=blend))

    # ---- HLSL を組む ----
    def _shader(self, key):
        d = self.X["MATS"][key]
        T = self.X["_TYPES"]
        sp = list(d.get("params", {})); vp = list(d.get("vparams", {})); tex = list(d.get("tex", []))
        src = "#define Texture2DSample(T, S, UV) T.Sample(S, UV)\n#define Texture2DSampleBias(T, S, UV, B) T.Sample(S, UV)\n" + VS   # 2 倍の大きさで描くので、UE の補正（約 -0.76 段）の代わりに -1 段が掛かっている
        for i, t in enumerate(tex):
            src += "Texture2D %s : register(t%d);\n" % (t, i)
        src += "Texture2D<float> SDepth : register(t7);\nSamplerState Smp : register(s0);\n"

        def fn(nm, ret, code, ins, pre, with_tex):
            args = ["%s %s" % (T[i], i) for i in ins] + ["float %s" % p for p in sp] + ["float4 %s" % p for p in vp]
            if with_tex:
                args += ["SamplerState %sSampler" % t for t in tex]
            return "%s %s(%s)\n{\n%s\n%s\n}\n" % (ret, nm, ", ".join(args), self.X["PRELUDE"] + "\n" + pre, code.replace(";", ";\n"))
        src += fn("MatFn", "float4", d["code"], d["inputs"], self.X["PRELUDE2"], True)
        common = {"Rt": "MISC.y", "Sd": "MISC.z", "Team": "c[12].xyz", "Lin": "0.0", "Tm": "MISC.x", "Ox": "OXv.xyz", "Oy": "OYv.xyz", "Cp": "CAM.xyz"}
        spx = ["c[%d].%s" % (16 + i // 4, "xyzw"[i % 4]) for i in range(len(sp))]
        vpx = ["c[%d]" % (24 + i) for i in range(len(vp))]
        vin = dict(common, UV="i.u0", UV1="i.u1", UV2="i.u2", UV3="i.u3", Vc="i.c", Lp="i.p", N="nw", Wp="wp", V="normalize(CAM.xyz - wp)")
        wpo = ""
        if d.get("wpo"):
            src += fn("WpoFn", "float3", d["wpo"], d["wpo_inputs"], self.X["PRELUDE2_VS"], False)
            call = "WpoFn(%s)" % ", ".join([vin[i] for i in d["wpo_inputs"]] + spx + vpx)
            wpo = ("float3 off = %s; " % call) + ("wp += float3(dot(W0.xyz, off), dot(W1.xyz, off), dot(W2.xyz, off));" if d.get("wpo_local") else "wp += off;")
        src += ("VO VSMain(VI i) { VO o; float3 wp = float3(dot(W0, float4(i.p, 1)), dot(W1, float4(i.p, 1)), dot(W2, float4(i.p, 1)));"
                " float3 nw = normalize(float3(dot(W0.xyz, i.n), dot(W1.xyz, i.n), dot(W2.xyz, i.n))); %s"
                " o.sp = float4(dot(VP0, float4(wp, 1)), dot(VP1, float4(wp, 1)), dot(VP2, float4(wp, 1)), dot(VP3, float4(wp, 1)));"
                " o.wp = wp; o.n = nw; o.u0 = i.u0; o.u1 = i.u1; o.u2 = i.u2; o.u3 = i.u3; o.vc = i.c; o.pd = o.sp.w; o.lp = i.p; return o; }\n" % wpo)
        pin = dict(common, UV="i.u0", UV1="i.u1", UV2="i.u2", UV3="i.u3", Vc="i.vc", Pc="float4(1,1,1,1)", Lp="i.lp", Op="float3(dot(i.wp - float3(W0.w, W1.w, W2.w), float3(W0.x, W1.x, W2.x)) / max(dot(float3(W0.x, W1.x, W2.x), float3(W0.x, W1.x, W2.x)), 1e-8), dot(i.wp - float3(W0.w, W1.w, W2.w), float3(W0.y, W1.y, W2.y)) / max(dot(float3(W0.y, W1.y, W2.y), float3(W0.y, W1.y, W2.y)), 1e-8), dot(i.wp - float3(W0.w, W1.w, W2.w), float3(W0.z, W1.z, W2.z)) / max(dot(float3(W0.z, W1.z, W2.z), float3(W0.z, W1.z, W2.z)), 1e-8))", N="normalize(i.n)", Wp="i.wp", V="normalize(CAM.xyz - i.wp)", Ts="(ff ? 1.0 : -1.0)",
                   Pd="i.pd", Sdp="SDepth.Load(int3(i.sp.xy, 0))")
        call = "MatFn(%s)" % ", ".join([pin[i] for i in d["inputs"]] + spx + vpx + ["Smp"] * len(tex))
        cap = ("{ float mx = max(r.r, max(r.g, r.b)); r.rgb *= min(1.0, %.3f / max(mx, 0.001)); }" % d["cap"]) if d.get("cap") else ""
        src += ("float4 PSMain(VO i, bool ff : SV_IsFrontFace) : SV_Target { float4 r = %s; %s r.a = saturate(r.a * saturate((i.pd - NF.x) / NF.y)); r.rgb = r.rgb * MISC.w; return r; }\n" % (call, cap))
        if d.get("opaque"):
            src = src.replace("float4 PSMain(VO i, bool ff : SV_IsFrontFace) : SV_Target {", "struct PO { float4 c : SV_Target0; float d : SV_Target1; };\nPO PSMain(VO i, bool ff : SV_IsFrontFace) { PO o;")
            src = src.replace("r.a = saturate(r.a * saturate((i.pd - NF.x) / NF.y)); r.rgb = r.rgb * MISC.w; return r; }", "o.c = float4(r.rgb * MISC.w, %s); o.d = i.pd; return o; }" % ("0.0) * 0.0 + float4(0, 0, 0, 0" if d.get("depthonly") else "1.0"))   # depthonly（RI1 段 2b）= 奥行きだけ書く（背景の画に写っている機体で隠れるように）
        return src, tex, sp, vp, d

    def render(self, out, sheet_cols=0, label=True, crop=None, scale=1.0, bloom=0.12, save=True):
        exe = _exe()
        os.makedirs(OUT + "/live", exist_ok=True); wk = tempfile.mkdtemp(prefix=self.name + "_", dir=OUT + "/live").replace("\\", "/")      # その回だけの置き場 = 読み終えたら自分の分だけ片付ける（1 回 60〜350 MB が残り続けて C: を食っていた）
        W, H = self.W * self.ss, self.H * self.ss
        asp = self.W / self.H
        near, far = 10.0, 60000.0
        z = np.array([far / (far - near), -near * far / (far - near)])
        rows = [np.append(self.r * self.k, -self.r @ self.cam * self.k), np.append(self.u * self.k * asp, -self.u @ self.cam * self.k * asp),
                np.append(self.f * z[0], -self.f @ self.cam * z[0] + z[1]), np.append(self.f, -self.f @ self.cam)]
        L = ["size %d %d" % (W, H)]
        shd = {}; txs = set()
        for fr in self.frames:
            for d in fr:
                if d["mat"] not in shd:
                    s = self._shader(d["mat"]); shd[d["mat"]] = s
                    with open("%s/%s.hlsl" % (wk, d["mat"]), "w", encoding="ascii", errors="replace") as f:
                        f.write(s[0])
                    txs |= set(s[1])
        for t in sorted(txs):
            im = Image.open("%s/T_X2_%s.png" % (TEXD, t)).convert("RGBA")
            a = np.asarray(im, np.float32); raw = []; w0, h0 = im.size; n = 0
            while True:
                raw.append((a + 0.5).astype(np.uint8).tobytes()); n += 1
                if a.shape[0] == 1 and a.shape[1] == 1:
                    break
                a = a[:a.shape[0] // 2 * 2 or 1, :a.shape[1] // 2 * 2 or 1]
                if a.shape[0] > 1:
                    a = (a[0::2] + a[1::2]) * 0.5
                if a.shape[1] > 1:
                    a = (a[:, 0::2] + a[:, 1::2]) * 0.5
            with open("%s/t_%s.raw" % (wk, t), "wb") as f:
                f.write(b"".join(raw))
            L.append("tex %s %s/t_%s.raw %d %d %d" % (t, wk, t, w0, h0, n))
        for nm, m in self.meshes.items():
            v = np.array(m.v, np.float32).reshape(-1, 18); ix = np.array(m.t, np.uint32)
            # UE の網の組み立ては頂点の色の RGB を sRGB に直して 8 bit で持つ（StaticMeshBuilder.cpp の ToFColor(true)・材はその値をそのまま読む）。A は直さない
            c = np.clip(v[:, 14:17], 0, 1); v[:, 14:17] = np.round(np.where(c <= 0.0031308, c * 12.92, 1.055 * np.maximum(c, 1e-9) ** (1 / 2.4) - 0.055) * 255) / 255; v[:, 17] = np.round(np.clip(v[:, 17], 0, 1) * 255) / 255
            v = v.reshape(-1)
            with open("%s/m_%s.bin" % (wk, nm), "wb") as f:
                f.write(np.array([len(v) // 18, len(ix)], np.uint32).tobytes() + v.tobytes() + ix.tobytes())
            L.append("mesh %s %s/m_%s.bin" % (nm, wk, nm))
        # 奥行きだけの床（Sdp が読む・背景の画の色は後で Python が重ねる）
        g = 30000.0; fz = self.floor_z
        fl = np.zeros((4, 18), np.float32); fl[:, :3] = [(-g, -g, fz), (g, -g, fz), (g, g, fz), (-g, g, fz)]; fl[:, 5] = 1
        with open("%s/m__floor.bin" % wk, "wb") as f:
            f.write(np.array([4, 6], np.uint32).tobytes() + fl.tobytes() + np.array([0, 1, 2, 0, 2, 3], np.uint32).tobytes())
        L.append("mesh _floor %s/m__floor.bin" % wk)
        with open("%s/_floor.hlsl" % wk, "w", encoding="ascii") as f:
            f.write(VS + "VO VSMain(VI i) { VO o = (VO)0; float4 wp = float4(i.p, 1); o.sp = float4(dot(VP0, wp), dot(VP1, wp), dot(VP2, wp), dot(VP3, wp)); o.pd = o.sp.w; o.wp = i.p; return o; }\n"
                    "struct PO { float4 c : SV_Target0; float d : SV_Target1; };\nPO PSMain(VO i) { PO o; o.c = float4(0, 0, 0, 0); o.d = i.pd; return o; }\n")
        L.append("shader _floor %s/_floor.hlsl" % wk)
        for k in shd:
            L.append("shader %s %s/%s.hlsl" % (k, wk, k))
        for n, fr in enumerate(self.frames):
            L.append("frame %s/f_%d.raw 0 0 0" % (wk, n))

            def consts(d):
                c = np.zeros((48, 4))
                for i in range(4):
                    c[i] = rows[i]
                for i in range(3):
                    c[4 + i, :3] = d["M"][i]; c[4 + i, 3] = d["pos"][i]
                c[7, :3] = self.cam
                c[8] = (d["tm"] if d["tm"] is not None else 12.34, 0.3, 0.4, self.expo)
                c[9, :3] = d["M"][:, 0]; c[10, :3] = d["M"][:, 1]
                return c
            c = consts(dict(M=np.eye(3), pos=np.zeros(3), tm=0))
            L.append("draw _floor _floor 0 0 0 " + " ".join("%.7g" % x for x in c.reshape(-1)))
            for d in sorted(fr, key=lambda q: 0 if shd[q["mat"]][4].get("opaque") else 1):   # 不透明を先に
                src, tex, sp, vp, md = shd[d["mat"]]
                c = consts(d)
                nf = md.get("nf") or (70.0, 150.0); c[11, :2] = nf
                c[12, :3] = d["team"] or (0.8, 0.8, 0.85)
                for i, p in enumerate(sp):
                    c[16 + i // 4, i % 4] = d["P"].get(p, md["params"][p])
                for i, p in enumerate(vp):
                    c[24 + i] = d["vp"].get(p, md["vparams"][p])
                L.append("draw %s %s %d %d %d %s " % (d["mesh"], d["mat"], (2 if md.get("onesided") else 0) + (10 if md.get("nodepth") else 0), 0 if md.get("opaque") else d["blend"], len(tex), " ".join(tex)) + " ".join("%.7g" % x for x in c.reshape(-1)))
        L.append("end")
        with open(wk + "/scene.txt", "w", encoding="ascii") as f:
            f.write("\n".join(L) + "\n")
        r = subprocess.run([exe.replace("/", "\\"), wk + "/scene.txt"], capture_output=True, text=True, encoding="utf-8", errors="replace")
        if os.environ.get("X2LOOK_TIME"):
            print("\n".join(l for l in r.stdout.splitlines() if l.startswith("T ") and "_floor" not in l))
        if "OK" not in r.stdout:
            raise SystemExit("🔴 下見の道具: " + (r.stdout + r.stderr)[-3000:])
        FR = [np.fromfile("%s/f_%d.raw" % (wk, n), np.float16) for n in range(len(self.frames))]
        if not os.environ.get("X2_KEEP"):
            shutil.rmtree(wk, ignore_errors=True)
        if self.bg:
            b = np.asarray(Image.open(self.bg).convert("RGB").resize((W, H), Image.LANCZOS), np.float32) / 255.0
            bgl = untone(b)
        else:
            bgl = np.full((H, W, 3), 0.35)
        ims = []
        for n in range(len(self.frames)):
            a = FR[n].reshape(H, W, 4).astype(np.float32)
            lin = a[..., :3] + bgl * (1.0 - np.clip(a[..., 3:4], 0, 1))
            if self.ss > 1:
                s = self.ss; lin = np.minimum(lin, 24.0).reshape(self.H, s, self.W, s, 3).mean((1, 3))
                e = a[..., :3].reshape(self.H, s, self.W, s, 3).mean((1, 3))
            else:
                e = a[..., :3]
            if bloom > 0:
                br = np.clip(e - 1.0, 0, 6)
                lin = lin + bloom * (0.5 * _blur(br, self.W / 320) + 0.3 * _blur(br, self.W / 90) + 0.2 * _blur(br, self.W / 30))
            im = Image.fromarray((np.clip(tonemap(lin), 0, 1) * 255 + 0.5).astype(np.uint8))
            if crop:
                im = im.crop(crop)
            if scale != 1.0:
                im = im.resize((int(im.width * scale), int(im.height * scale)), Image.LANCZOS)
            if label and self.labels[n]:
                dr = ImageDraw.Draw(im)
                ft = ImageFont.truetype("C:/Windows/Fonts/meiryo.ttc", 16)
                bb = dr.textbbox((0, 0), self.labels[n], font=ft); dr.rectangle((0, 0, bb[2] + 10, bb[3] + 6), fill=(0, 0, 0)); dr.text((5, 1), self.labels[n], fill=(255, 255, 255), font=ft)
            ims.append(im)
        if not save:
            return ims
        cols = sheet_cols or min(len(ims), 2)
        rowsn = (len(ims) + cols - 1) // cols
        w, h = ims[0].size
        sh = Image.new("RGB", (w * cols + 4 * (cols - 1), h * rowsn + 4 * (rowsn - 1)))
        for i, im in enumerate(ims):
            sh.paste(im, ((i % cols) * (w + 4), (i // cols) * (h + 4)))
        sh.save(out, quality=90)
        return sh.size


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    print(_exe())
