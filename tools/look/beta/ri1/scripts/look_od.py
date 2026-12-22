# RI1 段 2b D: オーバードライブの金のオーラの下見（UE なし・tools/vfx/x2_look.py）。機体 = 資産の glb をそのまま読む（自機 = 奥行きだけ・背景の画に写っている機体で隠す / 前の機体 = 灰の面）
#   使い方: py -3 -X utf8 tools/look/beta/ri1/scripts/look_od.py <own|foe|time|align> <出す.jpg> [秒]
import json
import struct
import sys

sys.path.insert(0, r"C:/Users/佐藤　陸/prismfall/prismfall/tools/vfx")
sys.stdout.reconfigure(encoding="utf-8")
from x2_look import *

ROOT = "C:/Users/佐藤　陸/prismfall/prismfall/"
BG_OWN = "C:/xgear_tools/ri1s2/shot_e1day/hud_blue_s_1_start.png"
BG_DAY = "C:/xgear_tools/ri1s1c/shot_F3/off_s_1_start.jpg"
GOLD = (1.0, 0.68, 0.14)
EXT = (134.5, 85.5, 36.0)


class GMesh:
    pass


def hull(path, long_m=2.69):
    b = open(path, "rb").read(); n = struct.unpack("<I", b[12:16])[0]; j = json.loads(b[20:20 + n]); bi = b[28 + n:]

    def acc(i):
        a = j["accessors"][i]; bv = j["bufferViews"][a["bufferView"]]; o = bv.get("byteOffset", 0) + a.get("byteOffset", 0)
        nc = {"SCALAR": 1, "VEC2": 2, "VEC3": 3, "VEC4": 4}[a["type"]]; ty = {5126: np.float32, 5123: np.uint16, 5125: np.uint32}[a["componentType"]]
        st = bv.get("byteStride")
        if st and st != nc * ty().nbytes:
            raw = np.frombuffer(bi, np.uint8, st * a["count"], o).reshape(a["count"], st)[:, :nc * ty().nbytes]
            return np.frombuffer(raw.tobytes(), ty).reshape(-1, nc)
        return np.frombuffer(bi, ty, a["count"] * nc, o).reshape(-1, nc)
    pr = j["meshes"][0]["primitives"][0]
    P = acc(pr["attributes"]["POSITION"]).astype(np.float64); N = acc(pr["attributes"]["NORMAL"]).astype(np.float64); I = acc(pr["indices"]).reshape(-1).astype(np.uint32)
    c = (P.min(0) + P.max(0)) / 2; k = long_m * 100.0 / (P.max(0) - P.min(0)).max()

    def ax(a, s=1.0):   # glb の +Z = 機首（UE で -90° の補正の後）・+X = 左・+Y = 上
        return np.stack([a[:, 2] * s, -a[:, 0] * s, a[:, 1] * s], 1)
    m = GMesh(); v = np.zeros((len(P), 18)); v[:, 0:3] = ax(P - c, k); v[:, 3:6] = ax(N); v[:, 14:18] = 1
    m.v = v.reshape(-1); m.t = I
    return m


HMAT = dict(code="float3 n = normalize(N); float d = saturate(dot(n, normalize(float3(-0.4, -0.35, 0.85)))) * 0.8 + 0.2; float f = pow(1.0 - saturate(dot(n, normalize(V))), 3.0); return float4(float3(0.10, 0.10, 0.16) * d * 3.0 + float3(0.25, 0.28, 0.4) * f, 1.0);",
            inputs=["N", "V"], team=False, usage="mesh", opaque=True)


OZ = 62.0            # 自機の中心の高さ cm（床 0）
CAM_OWN = (-302.0, 0.0, OZ + 104.0)   # アーム 3.05 m・注視点 +0.52 m・ピッチ -8°（[CC-CAM] の行）


def look(W=1920, H=1080, bg=BG_OWN, cam=CAM_OWN, pitch=-8.0, name=None, ss=1, **kw):
    L = Look(W, H, cam=cam, pitch=pitch, bg=bg, name=name or "od_" + (sys.argv[1] if len(sys.argv) > 1 and sys.argv[1].isalnum() else "x"), ss=ss, **kw)   # 置き場を下見の種類ごとに分ける（同時に回すと混ざった）
    L.X["MATS"]["HullDepth"] = dict(HMAT, depthonly=True); L.X["MATS"]["HullGrey"] = HMAT
    L._mod = None; L.meshes["Hull"] = hull(ROOT + "assets/ai_models/core_conquest/gears/ASSAULT_01.glb")
    return L


def aura(L, pos, yaw, t, end=0.0, own=0, k=1.0, wide=1.0, col=GOLD):
    vp = dict(Col=col + (1.0,), Ex=EXT + (wide,)); P = dict(P0=t, P1=end, P2=k, P3=float(own))
    L.draw("Disc", "OdPool", pos=(pos[0], pos[1], 4.0), yaw=yaw, scale=(3.4, 3.0, 1.0), P=P, vp=dict(Col=col + (1.0,)), tm=t)
    L.draw("OdBands", "OdAura", pos=pos, yaw=yaw, P=P, vp=vp, tm=t)


if __name__ == "__main__":
    which, out = sys.argv[1], sys.argv[2]
    if which == "align":
        L = look(ss=1); L.frame("自機の網 = 灰で重ねた（位置合わせ）"); L.draw("Hull", "HullGrey", pos=(0, 0, OZ)); print(L.render(out, sheet_cols=1))
    if which == "own":
        ts = [float(x) for x in (sys.argv[3].split(",") if len(sys.argv) > 3 else ["0.15", "0.6", "1.7", "2.6"])]
        L = look(ss=1)
        for t in ts:
            L.frame("自機 %.2f 秒" % t); L.draw("Hull", "HullDepth", pos=(0, 0, OZ)); aura(L, (0, 0, OZ), 0.0, t, own=1)
        print(L.render(out, sheet_cols=2, scale=0.6))
    if which == "foe":
        t = float(sys.argv[3]) if len(sys.argv) > 3 else 1.7
        L = look(ss=2, W=1600, H=900, bg=BG_DAY)
        L.frame("相手 12 m・20 m・35 m（%.2f 秒）" % t)
        for (x, y, yw) in ((900.0, -420.0, 150.0), (1700.0, 260.0, 200.0), (3200.0, -300.0, 180.0)):
            L.draw("Hull", "HullGrey", pos=(x, y, OZ), yaw=yw); aura(L, (x, y, OZ), yw, t, wide=1.0 + 0.8 * min(max((x - 1500.0) / 6000.0, 0.0), 1.0))
        print(L.render(out, sheet_cols=1))
    if which == "time":
        ts = [float(x) for x in sys.argv[3].split(",")] if len(sys.argv) > 3 else [0.05, 0.12, 0.2, 0.35, 0.6, 1.0, 1.4, 1.8, 2.2, 2.6, 3.0, 3.4]
        L = look(ss=2, W=640, H=400, bg=None, cam=(-430.0, -300.0, 250.0), pitch=-19.5, yaw=34.9, fov=62.0)
        for t in ts:
            L.frame("%.2f 秒" % t); L.draw("Hull", "HullGrey", pos=(0, 0, OZ), yaw=0.0); aura(L, (0, 0, OZ), 0.0, t)
        print(L.render(out, sheet_cols=4 if len(ts) > 6 else 3))
    if which == "end":   # 終わり（過熱）= 0.35 秒で散る
        L = look(ss=2, W=640, H=400, bg=None, cam=(-430.0, -300.0, 250.0), pitch=-19.5, yaw=34.9, fov=62.0)
        for e in (0.0, 0.2, 0.4, 0.6, 0.8, 0.95):
            L.frame("終わりの進み %.2f" % e); L.draw("Hull", "HullGrey", pos=(0, 0, OZ), yaw=0.0); aura(L, (0, 0, OZ), 0.0, 4.0 + 0.35 * e, end=e)
        print(L.render(out, sheet_cols=3))
