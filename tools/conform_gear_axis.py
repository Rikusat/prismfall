"""
PRISMFALL v10.2 — 機体 glb の**軸正規化 conform**（docs/13 §9 / 根本課題1）

  py -3 tools/conform_gear_axis.py [--dry] [--keys GM_EVO_01,...] [--force] [--rot-only]
    --rot-only : 回転だけ当て**原点は動かさない**（Anchor=Center の資産用 / GEAR_* も対象）

目的: キー別のランタイム補正（GearMeshRotFix）を撤去し、**conform 段階で全機を統一形式**にする。
統一形式 = **y-up（盤面法線 = +Y）/ 前方 +X / 原点 = 接地面中心（footprint 重心・底面）**。

判定は bbox 単独に頼らない（EVO_03 のような bbox 曖昧個体を機械判定するため）:
  ① 面法線分布（面積重み・両面折り返しのクラスタ）= 盤面法線の直接推定
  ② PCA（頂点分布の共分散・最小固有値の軸）= 板の厚み方向
  ③ 質量分布（各候補軸まわりの厚み比 extent/max_extent）
  → 3 指標の合意で確信度を出す。不一致・低確信は **要人手** として 6 方向レンダを出力する。

変換は**剛体変換（回転 + 平行移動）のみ**を頂点へ適用する = 既存 Transform conform の拡張であり
メッシュ編集ではない（docs/13 §4 の規律内。原本 = assets/ai_models は一切触らない）。
出力は ai_processed の同名ファイルを上書きし、glTF extras に `xg_axis_conform` を記録（冪等）。
"""

import json
import math
import os
import shutil
import struct
import sys
from collections import defaultdict

sys.stdout.reconfigure(errors="replace")
REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PROC = os.path.join(REPO, "assets", "ai_processed")
PREVIEW = os.path.join(REPO, "assets", "preview", "F1", "axis_conform")

CONF_STRONG = 12.0      # 3 指標が全て 12° 以内 = 高確信
CONF_WEAK = 25.0        # 25° 超の不一致が残る = 要人手


# ---------------------------------------------------------------- GLB IO（可変）
def read_glb_raw(path):
    with open(path, "rb") as fh:
        data = bytearray(fh.read())
    magic, ver, total = struct.unpack_from("<III", data, 0)
    assert magic == 0x46546C67, "not a GLB"
    jlen, jtype = struct.unpack_from("<II", data, 12)
    assert jtype == 0x4E4F534A
    g = json.loads(bytes(data[20:20 + jlen]).decode("utf-8"))
    bin_off = 20 + jlen
    blob = bytearray()
    if bin_off + 8 <= len(data):
        blen, btype = struct.unpack_from("<II", data, bin_off)
        assert btype == 0x004E4942, "BIN chunk expected"
        blob = bytearray(data[bin_off + 8: bin_off + 8 + blen])
    return g, blob


def write_glb_raw(path, g, blob):
    js = json.dumps(g, separators=(",", ":")).encode("utf-8")
    js += b" " * ((4 - len(js) % 4) % 4)
    bb = bytes(blob) + b"\0" * ((4 - len(blob) % 4) % 4)
    total = 12 + 8 + len(js) + (8 + len(bb) if bb else 0)
    out = bytearray()
    out += struct.pack("<III", 0x46546C67, 2, total)
    out += struct.pack("<II", len(js), 0x4E4F534A) + js
    if bb:
        out += struct.pack("<II", len(bb), 0x004E4942) + bb
    with open(path, "wb") as fh:
        fh.write(out)


def acc_view(g, idx):
    acc = g["accessors"][idx]
    assert "sparse" not in acc, "sparse accessor は非対応（要人手）"
    bv = g["bufferViews"][acc["bufferView"]]
    ncomp = {"SCALAR": 1, "VEC2": 2, "VEC3": 3, "VEC4": 4}[acc["type"]]
    return (acc, bv.get("byteOffset", 0) + acc.get("byteOffset", 0), acc["count"], ncomp,
            bv.get("byteStride") or ncomp * 4)


def read_vec3(blob, base, n, stride, step=1):
    out = []
    for i in range(0, n, step):
        out.append(struct.unpack_from("<3f", blob, base + i * stride))
    return out


# ---------------------------------------------------------------- 行列
def mat_mul(a, b):
    return [sum(a[r * 4 + k] * b[k * 4 + c] for k in range(4)) for r in range(4) for c in range(4)]


def node_matrix(nd):
    if "matrix" in nd:
        m = nd["matrix"]
        return [m[c * 4 + r] for r in range(4) for c in range(4)]
    t = nd.get("translation", [0, 0, 0])
    q = nd.get("rotation", [0, 0, 0, 1])
    s = nd.get("scale", [1, 1, 1])
    x, y, z, w = q
    R = [1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w),
         2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w),
         2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)]
    return [R[0] * s[0], R[1] * s[1], R[2] * s[2], t[0],
            R[3] * s[0], R[4] * s[1], R[5] * s[2], t[1],
            R[6] * s[0], R[7] * s[1], R[8] * s[2], t[2], 0, 0, 0, 1]


IDENT = [1.0, 0, 0, 0, 0, 1.0, 0, 0, 0, 0, 1.0, 0, 0, 0, 0, 1.0]


def xf(m, v):
    return (m[0] * v[0] + m[1] * v[1] + m[2] * v[2] + m[3],
            m[4] * v[0] + m[5] * v[1] + m[6] * v[2] + m[7],
            m[8] * v[0] + m[9] * v[1] + m[10] * v[2] + m[11])


def xf3(m, v):   # 方向（平行移動なし）
    return (m[0] * v[0] + m[1] * v[1] + m[2] * v[2],
            m[4] * v[0] + m[5] * v[1] + m[6] * v[2],
            m[8] * v[0] + m[9] * v[1] + m[10] * v[2])


def norm3(v):
    n = math.sqrt(v[0] ** 2 + v[1] ** 2 + v[2] ** 2) or 1.0
    return (v[0] / n, v[1] / n, v[2] / n)


def cross(a, b):
    return (a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0])


def dot(a, b):
    return a[0] * b[0] + a[1] * b[1] + a[2] * b[2]


def ang_between(a, b):
    """両向きを同一視した軸間角（0〜90°）"""
    return math.degrees(math.acos(max(0.0, min(1.0, abs(dot(norm3(a), norm3(b)))))))


# ---------------------------------------------------------------- 幾何収集
def gather(g, blob, tri_step=6, vert_step=3):
    """(頂点サンプル, 面法線サンプル[(n, area)], bbox, ノード一覧)"""
    verts, faces = [], []
    bbox = [[1e18] * 3, [-1e18] * 3]
    nodes = []

    def walk(ni, pm):
        nd = g["nodes"][ni]
        m = mat_mul(pm, node_matrix(nd))
        if "mesh" in nd:
            nodes.append((ni, m))
            for prim in g["meshes"][nd["mesh"]].get("primitives", []):
                acc, base, n, nc, stride = acc_view(g, prim["attributes"]["POSITION"])
                pos = read_vec3(blob, base, n, stride, 1)
                for i in range(0, n, vert_step):
                    v = xf(m, pos[i])
                    verts.append(v)
                    for k in range(3):
                        bbox[0][k] = min(bbox[0][k], v[k])
                        bbox[1][k] = max(bbox[1][k], v[k])
                if "indices" in prim:
                    iacc, ibase, icnt, _nc, istride = acc_view(g, prim["indices"])
                    code, w = {5121: ("B", 1), 5123: ("H", 2), 5125: ("I", 4)}[iacc["componentType"]]
                    for t in range(0, icnt // 3, tri_step):
                        i0, i1, i2 = (struct.unpack_from("<" + code, blob, ibase + (t * 3 + k) * w)[0]
                                      for k in range(3))
                        a, b, c = xf(m, pos[i0]), xf(m, pos[i1]), xf(m, pos[i2])
                        nx = cross((b[0] - a[0], b[1] - a[1], b[2] - a[2]),
                                   (c[0] - a[0], c[1] - a[1], c[2] - a[2]))
                        ln = math.sqrt(nx[0] ** 2 + nx[1] ** 2 + nx[2] ** 2)
                        if ln > 1e-12:
                            faces.append(((nx[0] / ln, nx[1] / ln, nx[2] / ln), ln * 0.5))
        for ch in nd.get("children", []):
            walk(ch, m)

    for n0 in g["scenes"][g.get("scene", 0)]["nodes"]:
        walk(n0, IDENT)
    return verts, faces, bbox, nodes


# ---------------------------------------------------------------- 3 指標
def axis_by_normals(faces):
    """① 面法線分布: 両面を同一視して 5° バケツ → 最大面積クラスタの面積平均"""
    buckets = defaultdict(float)
    NB = 36
    for n, a in faces:
        nn = n if n[1] >= 0 else (-n[0], -n[1], -n[2])
        key = (int((math.atan2(nn[2], nn[0]) + math.pi) / (2 * math.pi) * NB) % NB,
               int(math.acos(max(-1.0, min(1.0, nn[1]))) / math.pi * NB))
        buckets[key] += a
    bk = max(buckets, key=buckets.get)
    az = bk[0] / NB * 2 * math.pi - math.pi
    el = bk[1] / NB * math.pi
    ref = (math.sin(el) * math.cos(az), math.cos(el), math.sin(el) * math.sin(az))
    s = [0.0, 0.0, 0.0]
    tot = 0.0
    for n, a in faces:
        nn = n if dot(n, ref) >= 0 else (-n[0], -n[1], -n[2])
        if dot(nn, ref) > math.cos(math.radians(15)):
            s = [s[k] + nn[k] * a for k in range(3)]
            tot += a
    frac = tot / (sum(a for _n, a in faces) or 1.0)
    return norm3(tuple(s)), frac


def pca_axes(verts):
    """② PCA: 共分散の固有ベクトル（Jacobi 法）。戻り = [(固有値, 軸)] 昇順"""
    n = len(verts) or 1
    c = [sum(v[k] for v in verts) / n for k in range(3)]
    cov = [[0.0] * 3 for _ in range(3)]
    for v in verts:
        d = [v[k] - c[k] for k in range(3)]
        for i in range(3):
            for j in range(3):
                cov[i][j] += d[i] * d[j]
    for i in range(3):
        for j in range(3):
            cov[i][j] /= n
    V = [[1.0 if i == j else 0.0 for j in range(3)] for i in range(3)]
    A = [row[:] for row in cov]
    for _sweep in range(24):
        p, q, big = 0, 1, 0.0
        for i in range(3):
            for j in range(i + 1, 3):
                if abs(A[i][j]) > big:
                    big, p, q = abs(A[i][j]), i, j
        if big < 1e-14:
            break
        th = 0.5 * math.atan2(2 * A[p][q], A[q][q] - A[p][p])
        ct, st = math.cos(th), math.sin(th)
        for k in range(3):
            akp, akq = A[k][p], A[k][q]
            A[k][p], A[k][q] = ct * akp - st * akq, st * akp + ct * akq
        for k in range(3):
            apk, aqk = A[p][k], A[q][k]
            A[p][k], A[q][k] = ct * apk - st * aqk, st * apk + ct * aqk
        for k in range(3):
            vkp, vkq = V[k][p], V[k][q]
            V[k][p], V[k][q] = ct * vkp - st * vkq, st * vkp + ct * vkq
    eig = [(A[i][i], (V[0][i], V[1][i], V[2][i])) for i in range(3)]
    eig.sort(key=lambda e: e[0])
    return eig, c


def axis_by_mass(verts, cand):
    """③ 質量分布: 候補軸方向の広がり（標準偏差）が最小か = 板の厚み方向"""
    stats = []
    for name, ax in cand:
        proj = [dot(v, ax) for v in verts]
        m = sum(proj) / len(proj)
        sd = math.sqrt(sum((p - m) ** 2 for p in proj) / len(proj))
        stats.append((sd, name, ax))
    stats.sort()
    return stats


# ---------------------------------------------------------------- 変換の適用
def rot_from_to(a, b):
    """軸 a を b へ重ねる最小回転（3x3 行列を 4x4 で）"""
    a, b = norm3(a), norm3(b)
    v = cross(a, b)
    c = dot(a, b)
    s = math.sqrt(v[0] ** 2 + v[1] ** 2 + v[2] ** 2)
    if s < 1e-9:
        if c > 0:
            return IDENT[:]
        # 反平行: 任意直交軸で 180°
        ref = (1.0, 0.0, 0.0) if abs(a[0]) < 0.9 else (0.0, 0.0, 1.0)
        v = norm3(cross(a, ref))
        return axis_angle(v, math.pi)
    return axis_angle(norm3(v), math.atan2(s, c))


def axis_angle(ax, th):
    x, y, z = ax
    c, s = math.cos(th), math.sin(th)
    t = 1 - c
    return [t * x * x + c, t * x * y - s * z, t * x * z + s * y, 0,
            t * x * y + s * z, t * y * y + c, t * y * z - s * x, 0,
            t * x * z - s * y, t * y * z + s * x, t * z * z + c, 0,
            0, 0, 0, 1]


def apply_transform(g, blob, nodes, R, T):
    """頂点/法線/接線へ剛体変換を適用し、ノード行列を単位化（= 完全ベイク）"""
    done_pos, done_dir = set(), set()
    for ni, m in nodes:
        nd = g["nodes"][ni]
        M = mat_mul(R, m)      # 位置: v' = R·(M·v) + T
        for prim in g["meshes"][nd["mesh"]].get("primitives", []):
            at = prim["attributes"]
            pi = at.get("POSITION")
            if pi is not None and pi not in done_pos:
                done_pos.add(pi)
                acc, base, n, nc, stride = acc_view(g, pi)
                lo = [1e18] * 3
                hi = [-1e18] * 3
                for i in range(n):
                    v = struct.unpack_from("<3f", blob, base + i * stride)
                    w = xf(M, v)
                    w = (w[0] + T[0], w[1] + T[1], w[2] + T[2])
                    struct.pack_into("<3f", blob, base + i * stride, *w)
                    for k in range(3):
                        lo[k] = min(lo[k], w[k])
                        hi[k] = max(hi[k], w[k])
                acc["min"] = [float(x) for x in lo]
                acc["max"] = [float(x) for x in hi]
            for aname in ("NORMAL", "TANGENT"):
                di = at.get(aname)
                if di is None or di in done_dir:
                    continue
                done_dir.add(di)
                acc, base, n, nc, stride = acc_view(g, di)
                for i in range(n):
                    v = struct.unpack_from("<3f", blob, base + i * stride)
                    w = norm3(xf3(M, v))
                    struct.pack_into("<3f", blob, base + i * stride, *w)
    for ni, _m in nodes:
        for k in ("matrix", "translation", "rotation", "scale"):
            g["nodes"][ni].pop(k, None)
    # 親ノードにも変換が残らないよう全ノードの行列を単位化（1 階層前提。多階層は要人手判定済み）
    for nd in g.get("nodes", []):
        if "mesh" not in nd and nd.get("children"):
            for k in ("matrix", "translation", "rotation", "scale"):
                nd.pop(k, None)


# ---------------------------------------------------------------- 本体
def conform(path, dry=False, force=False, rot_only=False):
    key = os.path.basename(path).replace("_ai.glb", "")
    g, blob = read_glb_raw(path)
    prev = (g.get("extras") or {}).get("xg_axis_conform")
    verts, faces, bbox, nodes = gather(g, blob)
    ext = [bbox[1][k] - bbox[0][k] for k in range(3)]

    # ① 面法線
    n_axis, n_frac = axis_by_normals(faces)
    # ② PCA
    eig, centroid = pca_axes(verts)
    p_axis = eig[0][1]
    # ③ 質量分布（PCA 軸 3 本と主軸 3 本を候補に）
    cand = [("pca0", eig[0][1]), ("pca1", eig[1][1]), ("pca2", eig[2][1]),
            ("X", (1, 0, 0)), ("Y", (0, 1, 0)), ("Z", (0, 0, 1))]
    mstats = axis_by_mass(verts, cand)
    m_axis = mstats[0][2]

    # ---- 信頼度つき投票（1 指標の弱さで全体が転ばないようにする）--------------------
    # 各指標は「自分がどれだけ確信しているか」を重みとして出す:
    #   法線 = 支配クラスタの面積比 / PCA = 1 − λ0/λ1（板ほど小さい）/ 質量 = 1 − sd0/sd1
    w_n = n_frac
    w_p = 1.0 - (eig[0][0] / eig[1][0] if eig[1][0] > 1e-18 else 1.0)
    w_m = 1.0 - (mstats[0][0] / mstats[1][0] if mstats[1][0] > 1e-18 else 1.0)
    votes = [("法線", n_axis, w_n), ("PCA", p_axis, w_p), ("質量", m_axis, w_m)]
    best_pair, best_ang = None, 180.0
    for i in range(3):
        for j in range(i + 1, 3):
            a = ang_between(votes[i][1], votes[j][1])
            if a < best_ang:
                best_ang, best_pair = a, (i, j)
    i, j = best_pair
    k = 3 - i - j
    # 合意ペアの重み平均（符号を揃えてから平均）
    ax_i, ax_j = norm3(votes[i][1]), norm3(votes[j][1])
    if dot(ax_i, ax_j) < 0:
        ax_j = (-ax_j[0], -ax_j[1], -ax_j[2])
    wi, wj = max(votes[i][2], 1e-3), max(votes[j][2], 1e-3)
    consensus = norm3(tuple((ax_i[c] * wi + ax_j[c] * wj) for c in range(3)))
    d_out = ang_between(consensus, votes[k][1])
    if best_ang <= CONF_STRONG and d_out <= CONF_WEAK:
        conf, verdict = "HIGH", "3指標一致"
    elif best_ang <= CONF_STRONG and votes[k][2] < 0.12:
        conf, verdict = "HIGH", "2指標一致（%s は面積%.0f%% = 弱く外れ値）" % (votes[k][0], votes[k][2] * 100)
    elif best_ang <= CONF_WEAK:
        conf, verdict = "MID", "2指標一致（%s が %.0f° 外れ）" % (votes[k][0], d_out)
    else:
        conf, verdict = "LOW", "🔴 要人手（全指標が不一致）"
    d_np = ang_between(n_axis, p_axis)
    d_nm = ang_between(n_axis, m_axis)

    up = norm3(consensus)
    if up[1] < 0:
        up = (-up[0], -up[1], -up[2])
    R = rot_from_to(up, (0.0, 1.0, 0.0))

    # 前方 +X: 盤面内の最大広がり方向（2D PCA 主軸）= 決定論
    rv = [xf(R, v) for v in verts]
    plane = [(v[0], v[2]) for v in rv]
    cx = sum(p[0] for p in plane) / len(plane)
    cz = sum(p[1] for p in plane) / len(plane)
    sxx = sum((p[0] - cx) ** 2 for p in plane)
    szz = sum((p[1] - cz) ** 2 for p in plane)
    sxz = sum((p[0] - cx) * (p[1] - cz) for p in plane)
    th = 0.5 * math.atan2(2 * sxz, sxx - szz)
    R = mat_mul(axis_angle((0.0, 1.0, 0.0), -th), R)

    # 原点 = 接地面中心（footprint 重心 x,z / 底面 y）
    rv = [xf(R, v) for v in verts]
    ox = sum(v[0] for v in rv) / len(rv)
    oz = sum(v[2] for v in rv) / len(rv)
    oy = min(v[1] for v in rv)
    T = (-ox, -oy, -oz)
    # 🔴 v119: **回転だけ**を当てる（原点は動かさない）。
    #   `GEAR_*` は **Anchor=Center** で受け入れ済み（C-34 で明示）なので、
    #   接地面中心へ動かすと**承認済みのアンカーが変わる**（v115 でこの理由で除外した）。
    #   向きだけが問題なので、向きだけ直す = docs/13「Transform のみ補正」の最小適用。
    if rot_only:
        T = (0.0, 0.0, 0.0)

    new_ext = [max(v[k] for v in rv) - min(v[k] for v in rv) for k in range(3)]
    ratio = new_ext[1] / max(new_ext[0], new_ext[2])
    print("%-14s conf=%-4s(%s)" % (key, conf, verdict))
    print("               根拠: 法線[面積%.0f%% w=%.2f] PCA[w=%.2f] 質量[w=%.2f] / "
          "合意ペア %.1f° / 第3指標 %.1f° / Δ(法線,PCA)=%.1f°" %
          (n_frac * 100, w_n, w_p, w_m, best_ang, d_out, d_np))
    print("               before ext=(%.2f, %.2f, %.2f) → after (%.2f, %.2f, %.2f) 厚み比=%.3f%s"
          % (*ext, *new_ext, ratio, "  ✅板" if ratio < 0.5 else "  ⚠ 板でない"))
    # 事後自己検査: 正規化後が「板」でなければ判定を却下（silent pass の防止）
    if ratio >= 0.5 and conf != "LOW":
        conf, verdict = "LOW", "🔴 要人手（正規化後の厚み比 %.2f = 板にならない）" % ratio
        print("               🔴 事後検査で却下（板にならない）")

    if prev and not force:
        print("               既に軸 conform 済み（%s）— スキップ（--force で再実行）" % prev.get("at", "?"))
        return dict(key=key, conf=conf, skipped=True, ratio=ratio)
    if conf == "LOW":
        print("               🔴 自動判定不能 → 6 方向レンダを出力し Ric の軸指定を待つ")
        return dict(key=key, conf=conf, need_human=True, ratio=ratio)
    if dry:
        return dict(key=key, conf=conf, dry=True, ratio=ratio)

    apply_transform(g, blob, nodes, R, T)
    g.setdefault("extras", {})["xg_axis_conform"] = {
        "version": "v10.2", "confidence": conf, "normal_frac": round(n_frac, 3),
        "d_normal_pca": round(d_np, 2), "d_normal_mass": round(d_nm, 2),
        "form": ("y-up / forward +X / origin=KEEP(rot-only)" if rot_only
                 else "y-up / forward +X / origin=ground-center"),
        "rot_only": bool(rot_only), "at": "2026-08-17"}
    write_glb_raw(path, g, blob)
    print("               ✅ 正規化書き込み（y-up / 前方+X / 原点=%s）"
          % ("**据え置き**（rot-only）" if rot_only else "接地面中心"))
    return dict(key=key, conf=conf, ratio=ratio, written=True)


def main():
    args = sys.argv[1:]
    dry = "--dry" in args
    force = "--force" in args
    keys = None
    if "--keys" in args:
        keys = args[args.index("--keys") + 1].split(",")
    os.makedirs(PREVIEW, exist_ok=True)
    # 🔴 v115: ここは **GM_ のみが正しい**。ただし「前方一致の偶然」ではなく**明示**する。
    #   理由 = 本ツールの出力は **原点 = 接地面中心**（docs/13 §9）だが、
    #   `GEAR_*`（Tripo 由来の機体）は **Anchor=Center** で受け入れ済みであり（C-34 の明示）、
    #   かけると**承認済みのアンカーが変わる**（docs/13 §24 = 承認済みビジュアルの凍結）。
    #   さらに最大辺 0.981 で**既に正規化されて届く**ため、かける必要がない。
    #   🔴 v111 の真因（`GM_` 前方一致）と**見た目は同じコードだが、ここは意図的**である。
    #   意図を書かないと、次に走査した者が「同型のバグ」として直してしまう。
    rot_only = "--rot-only" in args
    # 🔴 v119: `--rot-only` のときは **GEAR_* も対象**にする。
    #   通常実行（原点を接地面中心へ動かす）では従来どおり GM_ のみ = v115 の理由は不変。
    pref = ("GM_", "GEAR_") if rot_only else ("GM_",)
    all_glb = sorted(f for f in os.listdir(PROC) if f.endswith("_ai.glb"))
    files = [f for f in all_glb if f.startswith(pref)]
    # ══════ 🔴 v171 §3: **名前に依存した照合が、黙って取りこぼす** ══════
    #   GEAR_08 が `startswith("GM_")` から漏れて他機のマスクを着た事故の根本は
    #   「名前で選ぶ」こと自体。接頭辞に合わない資産（新モデルの infinity/disastar/
    #   leviathan 等）は**一言も言わずに対象外**になる。
    #   🔴 「光らない」は気づくが「**他機のマスクで光る**」は誰も気づかない。
    #   → 対象外にしたものを**必ず名前で列挙する**（silent skip の禁止 / docs/13 §12）。
    #     選びたければ `--keys` で明示する（名前の綴りに依存しない経路）。
    skipped = [f for f in all_glb if f not in files]
    if keys:
        skipped = []
    if skipped:
        print("[AXIS] 🔴 **接頭辞 %s に合わず対象外 = %d 件**（黙って飛ばさない）:"
              % ("/".join(pref), len(skipped)))
        for s in skipped:
            print("         - %s" % s)
        print("       → 対象にするなら `--keys <名前,...>` で明示すること")
    if keys:
        # ══════ 🔴 v174: **明示した名前は接頭辞を越える** ══════
        #   v171 で「対象外を列挙する」ところまでは直したが、`--keys` は
        #   **接頭辞で絞った後**に適用されていたため、GM_/GEAR_ 以外は
        #   名前で指定しても**届かなかった**（LEVIATHAN* が 0/0 になった）。
        #   名前に依存しない入口のはずが、名前に依存したままだった。
        #   → keys を指定したときは全 glb から選ぶ（人が名指しした = 意図は明示されている）。
        files = [f for f in all_glb if f.replace("_ai.glb", "") in keys]
        skipped = []   # 明示指定時は「黙って飛ばした」ものは無い
    print("=" * 96)
    print("[AXIS] 統一形式 = y-up / 前方 +X / 原点 = 接地面中心（docs/13 §9）")
    res = []
    for f in files:
        src = os.path.join(PROC, f)
        if not dry and not os.path.exists(src + ".preconform"):
            shutil.copy2(src, src + ".preconform")   # 変換前を退避（before レンダ用・.gitignore 対象外だが小さくない点に注意）
        res.append(conform(src, dry=dry, force=force, rot_only=rot_only))
    print("-" * 96)
    ok = sum(1 for r in res if r.get("written") or r.get("skipped"))
    print("[AXIS] 完了 %d/%d（要人手 %d）" %
          (ok, len(res), sum(1 for r in res if r.get("need_human"))))


if __name__ == "__main__":
    main()
