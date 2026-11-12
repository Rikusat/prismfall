# -*- coding: utf-8 -*-
"""L-B 段 1: 結晶 v2 の形（docs/82 §5.2）と「面の式の表」（docs/82 §5.3）。

  前の生成器（crystal_gen.py）は消さない（xgear.CCCrystalLook 0〜2 の見え = 前の形・前の glb はバイト一致）。v2 は crystal_gen が残す 2 つの記録から作る:
    群生 = 群れの記録（RECC: 置き場・大きさ・種・根元の広がりの上限・鏡映）→ 群れを 0 から組む（🔴 置き場・大きさ・鏡映の対は前と同じ = [C2NC-POS]・[C2NC-REP] の入力は変わらない）
    コア = 結晶 1 本ごとの記録（REC: 柱の下の輪・上の輪・先端・軸）→ 🔴 柱の面は前の面そのまま（当たりの類 = 断面と位置を 1 頂点も変えない）・先端だけ水晶の面へ

  1 本 = 凸の多面体（面の式 n·(p − O) ≤ d の交わり・O = 根元の中心 = 床の高さの点）:
     柱 6 面   = 向かい合う面の幅が不揃いな六角（先細り 0〜2.5°・型「先細り」3〜7°・「針」1〜3°）
     先端     = 水晶の面の決まり: 大 3 面と小 3 面が交互（面と軸の角 34〜43°・小さい面は肩が落ちる）+ 型ごとの面
     型       = 尖り / 先細り / 板（向かい合う柱の 2 面が近い）/ のみ（1 面が大きく落ちる）/ 欠け（斜めの割れ面）/ 針（細い）/ 両頭（地面に転がる・両端に先端）/ 前のまま（コアの足元）
     底       = 根元の埋めた端（傾いた結晶ほど深く埋める = 傾いた側の底が床の上に出ない）
  群れ = 地面の下の 1 点（根・深さ = 大きさ × 0.2）から扇に開く大 1〜3・中 3〜7 + 大・中の足元に付く小 7〜16（太さ ÷ 長さ: 大 0.12〜0.17・中 0.15〜0.22・小 0.21〜0.33）
  🔴 コアの「前のまま」: 先端の面（新しい面・前の面のどちらか）が床 + BAND_KEEP_M より下に掛かる結晶は前の 6 面の尖りのまま
     = 床 + BAND_KEEP_M より下では見えと当たりが同じ面の交わり（検査 [CRYS2-BAND]）。BAND_KEEP_M = 2.5m（機体の帯の上端 1.01m・射線の目 1.5m より上）
  面の表   = 結晶 1 本 = 1 行（幅 TAB_W = 20 画素・16 ビット RGBA の PNG）: 画素 0〜15 = 面 (n·0.5 + 0.5, d ÷ D_MAX) / 16 = (軸, 太さ ÷ S_MAX) /
            17 = (長さ ÷ D_MAX, 種, 色の番号 ÷ 8, 型 ÷ 8) / 18 = (面の数 ÷ 16, 柱の面の数 ÷ 16, 底の面が在る = 1, 中の濃淡 0〜1)。
  中の濃淡 = crystal_gen.richness（群生: 種類・置き場の x・群れの中の段）/ richness_core（コア: 軸からの距離）= 乱数でなく場所で決まる（Ric 2026-11-12）。
            頂点は (O − 頂点) と行の番号を TEXCOORD_0 / 1 に持つ（前の「芯の軸」と同じ置き場）・頂点の色 R = 軸に沿った位置 0〜1・G = 面の種類 ÷ 2。
  検査     = [CRYS2-TAB] 表（PNG に書いた値）から読み戻した面の式に、その結晶の頂点が全部乗っているか（外へ出る量・面からの距離の最大 ≤ 1cm）
"""
import math
import os
import struct
import sys
import zlib

import numpy as np

import cc_scenery_gen as G
import crystal_gen as CG      # 濃淡の規則（richness・richness_core = 真実源は crystal_gen.py）

PLANES = 16
TAB_W = 20
D_MAX = 64.0          # 面の距離の符号化の幅（m）
S_MAX = 8.0           # 太さの符号化の幅（m）
BAND_KEEP_M = 2.5     # コア: 先端の面がこの高さ（床から）より下へ掛かる結晶は前の形のまま
ROOT_DEPTH_K = 0.20   # 群れの根の深さ ÷ 群れの大きさ
TERM_DEG = (34.0, 43.0)                       # 先端の大きい面と軸の角（水晶の r 面 ≈ 38°）
KINDS = ("point", "point", "taper", "tabular", "chisel", "broken", "needle")
KIND_ID = {"keep": 0, "point": 1, "needle": 2, "chisel": 3, "broken": 4, "tabular": 5, "taper": 6, "double": 7}
ASPECT = {"L": (6.0, 8.4), "M": (4.6, 6.8), "S": (3.0, 4.8)}      # 長さ ÷ 太さ（半径）


def _v(a):
    return np.asarray(a, dtype=np.float64)


def _unit(v):
    return v / max(1e-12, float(np.linalg.norm(v)))


def _frame(ax):
    e1 = _unit(np.cross(ax, (0.0, 0.0, 1.0) if abs(ax[2]) < 0.99 else (1.0, 0.0, 0.0)))
    return e1, np.cross(ax, e1)


def _ri(rng, n):
    return min(n - 1, int(rng.r(0.0, float(n))))


# ---------------------------------------------------------------- 面の表
class Table:
    def __init__(self):
        self.rows = []

    def add(self, c, cid):
        assert len(c["P"]) <= PLANES, "🔴 面が %d 枚（上限 %d）" % (len(c["P"]), PLANES)
        self.rows.append({"P": c["P"], "ax": c["ax"], "s": c["s"], "L": c["L"], "seed": c["seed"], "kind": c["kind"], "typ": c["typ"], "cid": int(cid),
                          "rich": float(c["rich"])})
        return len(self.rows) - 1

    def encode(self):
        H = max(1, len(self.rows))
        a = np.zeros((H, TAB_W, 4), np.float64)
        a[:, :PLANES, :] = (0.5, 0.5, 1.0, (D_MAX - 0.01) / D_MAX)        # 使わない面 = 上向き・遠い（決して効かない）
        for r, row in enumerate(self.rows):
            P = row["P"]
            assert float(P[:, 3].min()) > 0.0 and float(P[:, 3].max()) < D_MAX, "🔴 面の距離が符号化の幅の外（%.3f〜%.3f）" % (P[:, 3].min(), P[:, 3].max())
            assert row["s"] < S_MAX and row["L"] < D_MAX
            a[r, :len(P), :3] = P[:, :3] * 0.5 + 0.5
            a[r, :len(P), 3] = P[:, 3] / D_MAX
            a[r, 16, :3] = row["ax"] * 0.5 + 0.5
            a[r, 16, 3] = row["s"] / S_MAX
            a[r, 17] = (row["L"] / D_MAX, (row["seed"] % 256) / 255.0, row["cid"] / 8.0, KIND_ID[row["kind"]] / 8.0)
            a[r, 18] = (len(P) / 16.0, sum(1 for t in row["typ"] if t == 0) / 16.0, 1.0 if row["typ"][-1] == 2 else 0.0, row["rich"])      # 底の面 = 最後の面（両頭には無い）
        return np.clip(np.round(a * 65535.0), 0, 65535).astype(np.uint16)

    @staticmethod
    def decode_planes(u16row):
        f = u16row.astype(np.float64) / 65535.0
        n = f[:PLANES, :3] * 2.0 - 1.0
        n /= np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-9)
        return np.concatenate([n, f[:PLANES, 3:4] * D_MAX], 1), int(round(f[18, 0] * 16.0))


def write_png16(path, arr):
    """16 ビット RGBA の PNG（H, W, 4・uint16）"""
    H, W, _ = arr.shape

    def chunk(tag, data):
        c = struct.pack(">I", len(data)) + tag + data
        return c + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)
    raw = b"".join(b"\x00" + arr[y].astype(">u2").tobytes() for y in range(H))
    with open(path, "wb") as fh:
        fh.write(b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", W, H, 16, 6, 0, 0, 0)) + chunk(b"IDAT", zlib.compress(raw, 9)) + chunk(b"IEND", b""))


def read_png16(path):
    """書いた PNG を読み戻す（検査用・フィルタ 0 だけ = write_png16 の形）"""
    b = open(path, "rb").read()
    assert b[:8] == b"\x89PNG\r\n\x1a\n"
    i, W, H, dat = 8, 0, 0, b""
    while i < len(b):
        n, tag = struct.unpack(">I", b[i:i + 4])[0], b[i + 4:i + 8]
        if tag == b"IHDR":
            W, H, bd, ct = struct.unpack(">IIBB", b[i + 8:i + 18])
            assert (bd, ct) == (16, 6)
        elif tag == b"IDAT":
            dat += b[i + 8:i + 8 + n]
        i += 12 + n
    raw = zlib.decompress(dat)
    row = 1 + W * 8
    out = np.zeros((H, W, 4), np.uint16)
    for y in range(H):
        assert raw[y * row] == 0
        out[y] = np.frombuffer(raw[y * row + 1:(y + 1) * row], dtype=">u2").reshape(W, 4)
    return out


# ---------------------------------------------------------------- 凸の多面体（面の式 → 頂点と面）
def polyhedron(P):
    """P = (m, 4)・n·x ≤ d。戻り = [(面の番号, 頂点 (k, 3)〔外から見て順に並ぶ〕)]。頂点 = 3 面の交点のうち全部の面の内にある点"""
    m = len(P)
    N, D = P[:, :3], P[:, 3]
    idx = np.array([(i, j, k) for i in range(m) for j in range(i + 1, m) for k in range(j + 1, m)])
    A = N[idx]
    ok = np.abs(np.linalg.det(A)) > 1e-7
    X = np.linalg.solve(A[ok], D[idx[ok]][..., None])[..., 0]
    scale = max(1.0, float(np.abs(D).max()))
    X = X[(X @ N.T - D[None, :]).max(1) <= 1e-7 * scale]
    if len(X) == 0:
        return []
    key = np.round(X / (2e-5 * scale)).astype(np.int64)
    _, first = np.unique(key, axis=0, return_index=True)
    X = X[np.sort(first)]
    faces = []
    for i in range(m):
        pts = X[np.abs(X @ N[i] - D[i]) <= 4e-5 * scale]
        if len(pts) < 3:
            continue
        c = pts.mean(0)
        n = N[i]
        e1 = _unit(np.cross(n, (0.0, 0.0, 1.0) if abs(n[2]) < 0.9 else (1.0, 0.0, 0.0)))
        e2 = np.cross(n, e1)
        order = np.argsort(np.arctan2((pts - c) @ e2, (pts - c) @ e1))
        faces.append((i, pts[order]))
    return faces


# ---------------------------------------------------------------- 形（局所: 軸 = +z・根元 z = 0・太さ = 1）
def form_local(rng, asp, kind, bury):
    """戻り = (面 (m, 4)〔太さの単位〕, 面の種類〔0 柱 / 1 先端 / 2 底〕)。乱数は rng だけ（鏡映の対は同じ種 = 同じ形）"""
    P, K = [], []
    taper = math.radians({"taper": rng.r(3.0, 7.0), "needle": rng.r(1.0, 3.0)}.get(kind, rng.r(0.0, 2.5)))
    rot = rng.r(0.0, math.pi / 3)
    a = [rng.r(0.80, 1.12) for _ in range(6)]
    if kind == "tabular":
        a[0] *= 0.55
        a[3] *= 0.55
    ths = []
    for k in range(6):
        th = rot + k * math.pi / 3 + rng.r(-0.07, 0.07)
        ths.append(th)
        n = np.array([math.cos(th) * math.cos(taper), math.sin(th) * math.cos(taper), math.sin(taper)])
        P.append(np.append(n, n @ np.array([a[k] * math.cos(th), a[k] * math.sin(th), 0.0])))
        K.append(0)
    apex = np.array([rng.r(-0.22, 0.22), rng.r(-0.22, 0.22), asp])
    al_big = math.radians(rng.r(*TERM_DEG))                      # 面と軸の角
    big = _ri(rng, 2)

    def term(z_sign, apx, only_big=False):
        for k in range(6):
            is_big = (k % 2 == big)
            if only_big and not is_big:
                continue
            al = al_big if is_big else al_big + math.radians(rng.r(-4.0, 6.0))
            n = np.array([math.cos(ths[k]) * math.cos(al), math.sin(ths[k]) * math.cos(al), z_sign * math.sin(al)])
            off = 0.0 if is_big else rng.r(0.10, 0.42)
            P.append(np.append(n, n @ apx + off))                 # 小さい面 = 外へずらす（肩が落ちる・先端は大 3 面が作る）
            K.append(1)
    term(1.0, apex)
    if kind == "chisel":            # 1 面が大きく落ちる（のみの刃の先）
        th = ths[_ri(rng, 6)]
        al = math.radians(rng.r(24.0, 32.0))
        n = np.array([math.cos(th) * math.cos(al), math.sin(th) * math.cos(al), math.sin(al)])
        P.append(np.append(n, n @ apex - rng.r(0.45, 0.8)))
        K.append(1)
    if kind == "broken":            # 欠けた先（斜めの平らな割れ面）
        th = ths[_ri(rng, 6)] + rng.r(0.0, math.pi / 3)
        al = math.radians(rng.r(56.0, 72.0))
        n = np.array([math.cos(th) * math.cos(al), math.sin(th) * math.cos(al), math.sin(al)])
        P.append(np.append(n, n @ np.array([0.0, 0.0, asp * rng.r(0.62, 0.8)])))
        K.append(1)
    if kind == "double":            # 両頭 = 下の端にも先端（地面に転がす）
        term(-1.0, np.array([apex[0] * -0.6, apex[1] * -0.6, 0.0]), only_big=True)      # 下の端 = 大 3 面だけ（面の数の上限 16 = 柱 6 + 先端 6 + 3）
    else:
        P.append(np.array([0.0, 0.0, -1.0, bury]))
        K.append(2)
    return np.array(P, np.float64), K


def _world(Pl, ax, s, mirror=(1.0, 1.0)):
    """局所の面 → 盤面の面（O からの距離 m）。mirror = (sx, sy) = 置いた先の鏡映（法線を写す）"""
    e1, e2 = _frame(ax)
    R = np.stack([e1, e2, ax], 1)
    nw = Pl[:, :3] @ R.T
    return np.concatenate([nw * np.array([mirror[0], mirror[1], 1.0])[None, :], Pl[:, 3:4] * s], 1)


# ---------------------------------------------------------------- 群生
def cluster2(rc):
    """群れの記録 1 つ → 結晶の一覧（盤面の座標）。乱数 = 記録の種だけ（鏡映の対 = 同じ種 = 同じ形の鏡像）"""
    size = float(rc["size"])
    sd = int(rc["seed"])
    rng = G.Rng((sd * 2654435761 + 97) & 0x7FFFFFFF)
    dens = float(rc.get("density") or 1.0)
    k_open = float(rc.get("opening") or 1.0) * (1.0 if rc.get("tilt_max") is None else float(rc["tilt_max"]) / 28.0)
    depth = ROOT_DEPTH_K * size
    nL = 1 + (1 if rng.u() < 0.55 else 0) + (1 if rng.u() < 0.25 else 0)
    nM = max(2, int(round(rng.r(3.0, 7.0) * dens)))
    nS = max(4, int(round(rng.r(7.0, 16.0) * dens)))
    a0 = rng.r(0.0, 2.0 * math.pi)
    out = []

    def put(tier, L, tilt, az, base=None, kind=None):
        asp = rng.r(*ASPECT[tier])
        tl = math.radians(min(62.0, tilt))
        ax = np.array([math.sin(tl) * math.cos(az), math.sin(tl) * math.sin(az), math.cos(tl)])
        if base is None:
            base = np.array([0.0, 0.0, -depth]) + ax * (depth / ax[2])      # 根から軸に沿って床まで進んだ点
        kind = kind or KINDS[_ri(rng, len(KINDS))]
        thin = 0.72 if kind == "needle" else 1.0
        s = L / asp * thin
        bury = min(2.4, 0.35 + math.tan(tl))                               # 傾いた結晶ほど深く埋める（太さの単位）
        sub = G.Rng((sd * 7919 + len(out) * 104729 + 13) & 0x7FFFFFFF)
        Pl, K = form_local(sub, asp / thin, kind, bury)
        out.append({"tier": tier, "O": base, "ax": ax, "s": s, "L": L, "kind": kind, "Pl": Pl, "typ": K, "bury": bury * s, "tilt": math.degrees(tl)})

    for i in range(nL):
        L = size * (rng.r(0.92, 1.0) if i == 0 else rng.r(0.62, 0.86))
        put("L", L, (rng.r(0.0, 6.0) if i == 0 else rng.r(6.0, 15.0)) * k_open, a0 + 2.0 * math.pi * i / nL + rng.r(-0.5, 0.5), kind="point" if i == 0 else None)
    for i in range(nM):
        put("M", size * rng.r(0.28, 0.57), rng.r(18.0, 44.0) * k_open, a0 + 2.0 * math.pi * (i + rng.r(-0.35, 0.35)) / nM)
    n_big = len(out)
    for i in range(nS):
        j = _ri(rng, n_big)
        a2 = rng.r(0.0, 2.0 * math.pi)
        base = out[j]["O"] + np.array([math.cos(a2), math.sin(a2), 0.0]) * out[j]["s"] * rng.r(1.0, 2.2)
        put("S", size * rng.r(0.075, 0.22), rng.r(22.0, 60.0) * k_open, a2, base=base)
    # 両頭（地面に転がる小さな結晶）: 根元の広がりの上限が無い群れ（空洞・衛星 = 開けた地面）だけ・0〜2 本
    if rc.get("reach") is None:
        for i in range(_ri(rng, 3)):
            a2 = rng.r(0.0, 2.0 * math.pi)
            L = size * rng.r(0.10, 0.18)
            asp = rng.r(3.2, 4.4)
            s = L / asp
            d = size * rng.r(0.20, 0.34)
            az = rng.r(0.0, 2.0 * math.pi)
            ax = _unit(np.array([math.cos(az), math.sin(az), rng.r(0.03, 0.12)]))
            sub = G.Rng((sd * 7919 + len(out) * 104729 + 13) & 0x7FFFFFFF)
            Pl, K = form_local(sub, asp, "double", 0.0)
            base = np.array([d * math.cos(a2), d * math.sin(a2), 0.0]) - ax * (0.5 * L) + np.array([0.0, 0.0, 0.62 * s])
            out.append({"tier": "D", "O": base, "ax": ax, "s": s, "L": L, "kind": "double", "Pl": Pl, "typ": K, "bury": 0.0, "tilt": 85.0})
    # 根元の広がりの上限（台・柱の冠の上の群れ = 根元を上面の内に収める）
    reach = rc.get("reach")
    ext = max(float(np.hypot(c["O"][0], c["O"][1])) + 0.6 * c["s"] for c in out)
    kd = 1.0 if (reach is None or ext <= reach) else float(reach) / ext
    sx, sy = float(rc.get("sx", 1.0)), float(rc.get("sy", 1.0))
    T = np.array([rc["x"], rc["y"], rc["z"]], np.float64)
    res = []
    for i, c in enumerate(out):
        O = np.array([c["O"][0] * kd, c["O"][1] * kd, c["O"][2]])
        P = _world(c["Pl"], c["ax"], c["s"], (sx, sy))
        axw = np.array([sx * c["ax"][0], sy * c["ax"][1], c["ax"][2]])
        Ow = np.array([sx * O[0], sy * O[1], O[2]]) + T
        if c["kind"] == "double":
            # 両頭 = 原点を軸の中ほどへ（下の端の先端の面は根元の点を通る = 面の距離が 0 以下になる → 表に書けない）
            sh = axw * (0.5 * c["L"])
            P = np.concatenate([P[:, :3], (P[:, 3] - P[:, :3] @ sh)[:, None]], 1)
            Ow = Ow + sh
        res.append({"O": Ow, "ax": axw, "s": c["s"], "L": c["L"], "kind": c["kind"], "P": P, "typ": c["typ"], "tier": c["tier"], "tilt": c["tilt"],
                    "seed": (sd * 31 + i * 17) % 251, "bury": c["bury"], "rich": CG.richness(rc.get("kind"), float(rc["x"]), c["tier"])})
    return res, {"n": len(res), "nL": nL, "nM": nM, "nS": nS, "kd": kd, "ext": ext * kd}


# ---------------------------------------------------------------- コア（前の柱の面のまま・先端だけ）
def core_crystal(rec, core=None):
    """記録 1 本 → 結晶（柱 6 面 = 前の面そのまま・先端 = 水晶の面 / 床 + BAND_KEEP_M より下に掛かるなら前の 6 面の尖り）
       戻り = (結晶, 前のままか, 前の形との頂点の違い m, 先端の面のいちばん低い所〔床から m〕)"""
    lo, hi, apex, ax, a0 = _v(rec["lo"]), _v(rec["hi"]), _v(rec["apex"]), _unit(_v(rec["ax"])), _v(rec["a0"])
    O = a0 + ax * float(rec["bury"])
    c_lo, c_hi = lo.mean(0), hi.mean(0)
    seed = (int(round(rec["L"] * 1e4)) * 73856093 ^ int(round(rec["r0"] * 1e5)) * 19349663 ^ int(rec["k"]) * 83492791) & 0x7FFFFFFF
    sym = bool(rec.get("sym"))
    sides = []
    for i in range(len(lo)):
        j = (i + 1) % len(lo)
        nn = _unit(np.cross(lo[j] - lo[i], hi[j] - lo[i]))
        if nn @ (lo[i] - c_lo) < 0:
            nn = -nn
        sides.append(nn)
    r_top = float(np.mean(np.linalg.norm(hi - c_hi, axis=1)))

    def radial(n):
        return _unit(n - (n @ ax) * ax)

    def planes(kind):
        P, K = [], []
        for i, nn in enumerate(sides):
            P.append(np.append(nn, nn @ (lo[i] - O)))
            K.append(0)
        if kind == "keep":
            for i in range(len(hi)):
                j = (i + 1) % len(hi)
                nn = _unit(np.cross(hi[j] - hi[i], apex - hi[i]))
                if nn @ (hi[i] - c_hi) < 0:
                    nn = -nn
                P.append(np.append(nn, nn @ (apex - O)))
                K.append(1)
        else:
            r2 = G.Rng(seed ^ 0x2545F491)
            al_big = math.radians(r2.r(*TERM_DEG))
            big = _ri(r2, 2)
            for i, nn in enumerate(sides):
                is_big = (i % 2 == big)
                al = al_big if is_big else al_big + math.radians(0.0 if sym else r2.r(-4.0, 6.0))
                n = _unit(radial(nn) * math.cos(al) + ax * math.sin(al))
                off = 0.0 if is_big else (0.25 if sym else r2.r(0.10, 0.42)) * r_top
                P.append(np.append(n, n @ (apex - O) + off))
                K.append(1)
            if kind == "chisel":
                al = math.radians(r2.r(24.0, 32.0))
                n = _unit(radial(sides[_ri(r2, 6)]) * math.cos(al) + ax * math.sin(al))
                P.append(np.append(n, n @ (apex - O) - r2.r(0.45, 0.8) * r_top))
                K.append(1)
            elif kind == "broken":
                k0 = _ri(r2, 6)
                u = r2.r(0.0, 1.0)
                al = math.radians(r2.r(56.0, 72.0))
                n = _unit(radial((1.0 - u) * sides[k0] + u * sides[(k0 + 1) % 6]) * math.cos(al) + ax * math.sin(al))
                P.append(np.append(n, n @ (a0 + ax * (float(rec["L"]) + float(rec["bury"])) * r2.r(0.70, 0.86) - O)))
                K.append(1)
        P.append(np.append(-ax, -ax @ (a0 - O)))
        K.append(2)
        return np.array(P), K
    kind = "point" if sym else ("point", "point", "point", "chisel", "broken")[_ri(G.Rng(seed), 5)]
    P, K = planes(kind)
    faces = polyhedron(P)
    z_term = min([float(pts[:, 2].min()) for fi, pts in faces if K[fi] == 1] + [1e9])       # O からの高さ（O = 床の点）
    z_low = min(z_term, float(hi[:, 2].min()) - float(O[2]))
    keep = z_low < BAND_KEEP_M
    dev = 0.0
    if keep:
        kind = "keep"
        P, K = planes(kind)
        faces = polyhedron(P)
        # 前の形（lo・hi・apex）と v2 の頂点の違い = 前の形が凸であること（凸でなければ面の交わりは前の形と違う = 数で出す）
        V = np.concatenate([pts for _fi, pts in faces]) + O[None, :]
        old = np.concatenate([lo, hi, apex[None, :]])
        dev = max(float(np.min(np.linalg.norm(V - o[None, :], axis=1))) for o in old)
        dev = max(dev, max(float(np.min(np.linalg.norm(old - v[None, :], axis=1))) for v in V))
    co = core or {"x": 0.0, "y": 0.0, "r_foot": 1.0}
    rich = CG.richness_core(math.hypot(float(O[0]) - co["x"], float(O[1]) - co["y"]) / max(1e-6, co["r_foot"]))
    return ({"O": O, "ax": ax, "s": float(rec["r0"]), "L": float(rec["L"]) + float(rec["bury"]), "kind": kind, "P": P, "typ": K, "seed": seed % 251,
             "tier": "C", "tilt": math.degrees(math.acos(max(-1.0, min(1.0, ax[2])))), "bury": float(rec["bury"]), "faces": faces, "rich": rich}, keep, dev, z_low)


# ---------------------------------------------------------------- メッシュへ
def emit(mesh, tab, c, cid):
    faces = c.get("faces") or polyhedron(c["P"])
    row = tab.add(c, cid)
    O, ax, L = c["O"], c["ax"], max(1e-6, c["L"])
    n_tri = 0
    for fi, pts in faces:
        n = c["P"][fi, :3]
        g = c["typ"][fi] / 2.0
        a = pts[0]
        for q in range(1, len(pts) - 1):
            b, cc = pts[q], pts[q + 1]
            if np.cross(b - a, cc - a) @ n < 0:
                b, cc = cc, b
            tri = (a, b, cc)
            mesh.tri_flat(*[tuple(float(x) for x in (p + O)) for p in tri],
                          cols=tuple((min(1.0, max(0.0, float(p @ ax) / L)), g, 0.0, 1.0) for p in tri),
                          uvs=tuple((float(-p[0]), float(-p[1]), float(-p[2]), float(row)) for p in tri))
            n_tri += 1
    return n_tri


def verify_table(u16, meshes):
    """[CRYS2-TAB] PNG から読み戻した面の式に、結晶の頂点が全部乗っているか。戻り = (外へ出る量の最大 m, 面からの距離の最大 m)"""
    out_max = on_max = 0.0
    for m in meshes:
        UV = np.asarray(m.UV, np.float64)
        if len(UV) == 0:
            continue
        rows = np.round(UV[:, 3]).astype(int)
        rel = -UV[:, :3]
        order = np.argsort(rows, kind="stable")
        rows_s, rel_s = rows[order], rel[order]
        cut = np.flatnonzero(np.diff(rows_s)) + 1
        for seg in np.split(np.arange(len(rows_s)), cut):
            pl, n = Table.decode_planes(u16[rows_s[seg[0]]])
            v = rel_s[seg] @ pl[:n, :3].T - pl[:n, 3][None, :]
            out_max = max(out_max, float(v.max()))
            on_max = max(on_max, float(np.sort(np.abs(v), axis=1)[:, 2].max()))      # 頂点 = 3 面以上の上
    return out_max, on_max


def _float_check(B, roots):
    """[CRYS2-FLOAT] v2 の根元（大・中・小）の真下に地面があるか（設計の [C2NC-FLOAT] と同じ道具・同じ閾値 0.30m）"""
    DC = getattr(B, "_design_mod", None)
    if DC is None or not getattr(DC, "_ground_index", None):
        DC = next((m for m in list(sys.modules.values()) if getattr(m, "_ground_index", None) and getattr(m, "_ground_below", None)), None)
    if DC is None:
        return "[CRYS2-FLOAT] 🔴 設計の地面の道具（_ground_index）が見つからない = 測れていない"
    gi = DC._ground_index(B)
    mist = getattr(B, "mist", None)
    n = n_float = n_none = n_mist = 0
    worst = []
    for (x, y, z0, s, bury, tag) in roots:
        n += 1
        if DC._ground_above(gi, x, y, z0 + 0.5, z0 + 6.0):
            continue
        g = DC._ground_below(gi, x, y, z0 + 0.5)
        bot = z0 - bury
        if mist and math.hypot(x, y) <= mist["r"] and bot <= mist["z"] + 0.30 and (g is None or g < mist["z"]):
            n_mist += 1
            continue
        if g is None:
            n_none += 1
            worst.append((99.0, tag, x, y))
            continue
        if bot - g > 0.30:
            n_float += 1
            worst.append((bot - g, tag, x, y))
    worst.sort(reverse=True)
    return "[CRYS2-FLOAT] v2 の根元 %d 本: 浮く（埋めた根元の下端が地面より 0.30m 以上上）%d 本・真下に支えが無い %d 本・霧の中 %d 本 %s%s" % (
        n, n_float, n_none, n_mist, "✅" if not worst else "🔴",
        ("（悪い順: " + "・".join("%s (%.1f, %.1f) %s" % (t, x, y, "支え無し" if w >= 99 else "%.2fm" % w) for w, t, x, y in worst[:8]) + "）") if worst else "")


def build_all(B, gen_dir):
    """盤面 B.M の結晶の類 → v2 の類（CRYSTAL2・CORE2）と面の表（gen_dir/CRYSTAB.png）。戻り = build.json に入れる dict"""
    tab = Table()
    info = {"classes": {}}
    lines = []
    meshes = []
    # ---- 群生
    src = B.M.get("CRYSTAL")
    recc = getattr(src, "RECC", None) or []
    if recc:
        m2 = B.M["CRYSTAL2"] = G.Mesh("CRYSTAL2")
        meshes.append(m2)
        n_c = n_t = 0
        kinds, tiers, roots, lights = {}, {}, [], []
        rich_by = {}
        ratio = {"L": [], "M": [], "S": []}
        for ci, rc in enumerate(recc):
            cs, _st = cluster2(rc)
            for c in cs:
                n_t += emit(m2, tab, c, 0)
                n_c += 1
                kinds[c["kind"]] = kinds.get(c["kind"], 0) + 1
                tiers[c["tier"]] = tiers.get(c["tier"], 0) + 1
                rich_by.setdefault(rc.get("kind") or "?", []).append(c["rich"])
                if c["tier"] in ratio:
                    ratio[c["tier"]].append(c["s"] / c["L"])
                    roots.append((float(c["O"][0]), float(c["O"][1]), float(rc["z"]), c["s"], c["bury"], "群れ %d" % ci))
            if rc["size"] >= 6.0:
                lights.append({"x": round(float(rc["x"]), 3), "y": round(float(rc["y"]), 3), "z": round(float(rc["z"]), 3), "size": round(float(rc["size"]), 3)})
        old_n = len(getattr(src, "REC", []) or [])
        info["classes"]["CRYSTAL2"] = {"src": "CRYSTAL", "cid": 0, "crystals": n_c, "tris": n_t, "clusters": len(recc), "kinds": kinds, "tiers": tiers,
                                       "old_crystals": old_n, "old_tris": len(src.I) // 3}
        info["root_lights"] = lights
        lines.append("[CRYS2] 群生: 群れ %d・結晶 %d 本（前 %d 本）・三角形 %d（1 本 %.1f・前 %d = 1 本 18）｜ 段 %s ｜ 型 %s ｜ 太さ ÷ 長さ 大 %.2f〜%.2f・中 %.2f〜%.2f・小 %.2f〜%.2f ｜ 根の灯の候補（大きさ ≥ 6m）%d 群" % (
            len(recc), n_c, old_n, n_t, n_t / max(1, n_c), len(src.I) // 3, tiers, kinds,
            min(ratio["L"]), max(ratio["L"]), min(ratio["M"]), max(ratio["M"]), min(ratio["S"]), max(ratio["S"]), len(lights)))
        lines.append(_float_check(B, roots))
        all_r = [v for vs in rich_by.values() for v in vs]
        hist = np.histogram(all_r, bins=5, range=(0.0, 1.0))[0]
        info["classes"]["CRYSTAL2"]["rich"] = {k: [round(min(v), 3), round(float(np.mean(v)), 3), round(max(v), 3), len(v)] for k, v in sorted(rich_by.items())}
        lines.append("[CRYS2-RICH] 中の濃淡（0 淡い 〜 1 濃い・場所で決まる = crystal_gen.richness）: 群生 %d 本 平均 %.2f・5 段の本数 %s ｜ 種類ごと（最小 / 平均 / 最大）%s" % (
            len(all_r), float(np.mean(all_r)), list(int(h) for h in hist),
            "・".join("%s %.2f / %.2f / %.2f" % (k, min(v), float(np.mean(v)), max(v)) for k, v in sorted(rich_by.items()))))
    # ---- コア
    srcC = B.M.get("CORE")
    rec = getattr(srcC, "REC", None) or []
    if rec:
        assert len(rec) * 18 == len(srcC.I) // 3, "🔴 コアの記録 %d 本 × 18 ≠ 三角形 %d（記録が抜けた）" % (len(rec), len(srcC.I) // 3)
        mc = B.M["CORE2"] = G.Mesh("CORE2")
        meshes.append(mc)
        n_t = n_keep = 0
        kinds = {}
        dev_max = 0.0
        low_new = 1e9
        core_rich = []
        for r in rec:
            c, keep, dev, zlow = core_crystal(r, getattr(srcC, "REC_CORE", None))
            core_rich.append(c["rich"])
            n_t += emit(mc, tab, c, 1)
            kinds[c["kind"]] = kinds.get(c["kind"], 0) + 1
            n_keep += 1 if keep else 0
            dev_max = max(dev_max, dev)
            if not keep:
                low_new = min(low_new, zlow)
        info["classes"]["CORE2"] = {"src": "CORE", "cid": 1, "crystals": len(rec), "tris": n_t, "kinds": kinds, "keep": n_keep, "keep_dev_max_m": dev_max,
                                    "new_term_low_m": low_new}
        lines.append("[CRYS2-BAND] コア %d 本・三角形 %d（前 %d）・型 %s ｜ 前の形のまま %d 本（頂点の違いの最大 %.5fm %s）｜ 先端を替えた %d 本 = 先端の面のいちばん低い所 床 +%.2fm（≥ %.1fm %s）= 床 +%.1fm より下は見えと当たりが同じ面" % (
            len(rec), n_t, len(srcC.I) // 3, kinds, n_keep, dev_max, "✅" if dev_max <= 0.01 else "🔴 > 1cm", len(rec) - n_keep, low_new, BAND_KEEP_M,
            "✅" if low_new >= BAND_KEEP_M else "🔴", BAND_KEEP_M))
    if rec:
        info["classes"]["CORE2"]["rich"] = [round(min(core_rich), 3), round(float(np.mean(core_rich)), 3), round(max(core_rich), 3)]
        lines.append("[CRYS2-RICH] コア %d 本: 最小 %.2f / 平均 %.2f / 最大 %.2f（軸の上 %.2f → 足元の縁 %.2f = crystal_gen.richness_core）" % (
            len(core_rich), min(core_rich), float(np.mean(core_rich)), max(core_rich), CG.RICH_CORE[0], CG.RICH_CORE[1]))
    u16 = tab.encode()
    os.makedirs(gen_dir, exist_ok=True)
    png = os.path.join(gen_dir, "CRYSTAB.png")
    write_png16(png, u16)
    out_max, on_max = verify_table(read_png16(png), meshes)
    ok = out_max <= 0.01 and on_max <= 0.01
    lines.append("[CRYS2-TAB] 面の表 %d 行 × %d 画素（16 ビット・%s）｜ 読み戻した面の式と頂点: 外へ出る量の最大 %.4fm・面からの距離の最大 %.4fm（≤ 0.01m %s）" % (
        len(tab.rows), TAB_W, os.path.basename(png), out_max, on_max, "✅" if ok else "🔴"))
    info.update({"file": "CRYSTAB.png", "rows": len(tab.rows), "w": TAB_W, "planes": PLANES, "d_max": D_MAX, "s_max": S_MAX,
                 "tab_out_max_m": out_max, "tab_on_max_m": on_max, "band_keep_m": BAND_KEEP_M})
    for ln in lines:
        print(ln)
    info["lines"] = lines
    if not ok:
        raise SystemExit("🔴 [CRYS2-TAB] 面の表と頂点が合わない（上の行）= 材が違う面を解く")
    return info
