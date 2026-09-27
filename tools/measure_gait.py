#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""measure_gait.py — 移動クリップの「足が地面に対してどれだけ進むか」を実測する。

🔴 不具合29（2026-08-19）: 「歩く速さに対して足の回転が速い」。
不具合28 で Hip の焼き込み前進を剥がした結果、`guardian_motions.txt` の `speed_ref`
（レート = 現在速度 ÷ speed_ref）の較正が狂った。旧 speed_ref は
**焼き込み前進 + C++ 移動の合計**に合っていたが、いま前進は C++ だけになったので足が余る。

本ツールは **footskate ゼロ**を基準に正しい speed_ref を出す:

  speed_ref[m/s] = （in-place クリップで**接地足が後ろへ流れる速さ**）× 実スケール

接地足が地面に対して止まる条件は「機体の前進速度 = 接地足が体に対して後退する速さ」。
rate=1.0 のときの後退速度がそのまま「このクリップが想定している地面速度」になる。

較正ルール（CLAUDE.md §7）に従い、**独立した実測を 2 本**持つ:
  ① 焼き込み前進 ÷ 尺（原本クリップの root motion から）
  ② 接地足の後退速度（in-place クリップの前方運動学から）
①と②が一致すればクリップは正しく作られている。食い違えばクリップ自体に footskate がある。

使い方:
  py -3 tools/measure_gait.py                       # 既定 = 原本ディレクトリを全部
  py -3 tools/measure_gait.py --files a.glb b.glb
  py -3 tools/measure_gait.py --scale 12.11         # 実スケール（既定 = 12.0m ÷ 素体高）
"""
from __future__ import annotations

import argparse
import json
import math
import os
import struct
import sys

for _s in (sys.stdout, sys.stderr):
    try:
        _s.reconfigure(encoding="utf-8", errors="replace")
    except Exception:  # noqa: BLE001
        pass

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DEFAULT_DIR = os.path.join(REPO, "assets", "ai_processed", "guardian_motions")
GUARD_HEIGHT_M = 12.0        # XGearTuning::GuardHeightM
FOOT_KEYS = ("Foot", "Toe", "Ball")
# 🔴 v63: Tripo 出力の四足は骨名が `tripo::0_Right_Limb_3` 形式で、上の語を一つも含まない。
#   （実際に foxhound_walk.glb が「足ボーンなし → 対象外」で弾かれた）
#   末端セグメント = 各肢の**最大 index**を足とみなす。肢ごとに段数が違っても効く
#   （実測: 前肢 0..3 の 4 段 / 後肢 0..1 の 2 段）。
import re as _re
_LIMB = _re.compile(r"(\d+)_(Right|Left)_Limb_(\d+)$")


def _tripo_feet(names):
    """Tripo 四足リグの末端（= 接地する足）の index を返す。該当なしなら []"""
    best = {}
    for i, n in enumerate(names):
        m = _LIMB.search(n)
        if not m:
            continue
        limb = (m.group(1), m.group(2))          # (前後, 左右)
        seg = int(m.group(3))
        if limb not in best or seg > best[limb][0]:
            best[limb] = (seg, i)
    return [v[1] for v in best.values()]

COMPONENT = {5120: ("b", 1), 5121: ("B", 1), 5122: ("h", 2),
             5123: ("H", 2), 5125: ("I", 4), 5126: ("f", 4)}
NCOMP = {"SCALAR": 1, "VEC2": 2, "VEC3": 3, "VEC4": 4, "MAT4": 16}


def load_glb(path):
    with open(path, "rb") as f:
        data = f.read()
    magic, _v, length = struct.unpack("<III", data[:12])
    assert magic == 0x46546C67, path
    off, js, bin_off = 12, None, None
    while off < length:
        clen, ctype = struct.unpack("<II", data[off:off + 8])
        if ctype == 0x4E4F534A:
            js = json.loads(data[off + 8:off + 8 + clen].decode("utf-8"))
        elif ctype == 0x004E4942:
            bin_off = off + 8
        off += 8 + clen
        off += (4 - off % 4) % 4
    return data, js, bin_off


def read_acc(data, bin_off, js, idx):
    acc = js["accessors"][idx]
    fmt, size = COMPONENT[acc["componentType"]]
    n = NCOMP[acc["type"]]
    bv = js["bufferViews"][acc["bufferView"]]
    base = bin_off + bv.get("byteOffset", 0) + acc.get("byteOffset", 0)
    stride = bv.get("byteStride") or (n * size)
    return [list(struct.unpack_from("<" + fmt * n, data, base + i * stride))
            for i in range(acc["count"])]


# ---- 最小限のクォータニオン/行列（依存を増やさない） ----------------------------
def q_norm(q):
    m = math.sqrt(sum(c * c for c in q)) or 1.0
    return [c / m for c in q]


def q_slerp(a, b, t):
    d = sum(x * y for x, y in zip(a, b))
    if d < 0:
        b = [-x for x in b]
        d = -d
    if d > 0.9995:
        return q_norm([x + (y - x) * t for x, y in zip(a, b)])
    th = math.acos(max(-1.0, min(1.0, d)))
    s = math.sin(th)
    return [(math.sin((1 - t) * th) / s) * x + (math.sin(t * th) / s) * y for x, y in zip(a, b)]


def trs_matrix(t, q, s):
    x, y, z, w = q
    m = [[(1 - 2 * (y * y + z * z)) * s[0], (2 * (x * y - z * w)) * s[1], (2 * (x * z + y * w)) * s[2], t[0]],
         [(2 * (x * y + z * w)) * s[0], (1 - 2 * (x * x + z * z)) * s[1], (2 * (y * z - x * w)) * s[2], t[1]],
         [(2 * (x * z - y * w)) * s[0], (2 * (y * z + x * w)) * s[1], (1 - 2 * (x * x + y * y)) * s[2], t[2]],
         [0.0, 0.0, 0.0, 1.0]]
    return m


def mat_mul(a, b):
    return [[sum(a[i][k] * b[k][j] for k in range(4)) for j in range(4)] for i in range(4)]


def mat_pos(m):
    return (m[0][3], m[1][3], m[2][3])


def sample(times, vals, t, is_quat):
    """LINEAR サンプリング（glTF 既定）。回転は slerp。"""
    if t <= times[0]:
        return vals[0]
    if t >= times[-1]:
        return vals[-1]
    lo, hi = 0, len(times) - 1
    while hi - lo > 1:
        mid = (lo + hi) // 2
        if times[mid] <= t:
            lo = mid
        else:
            hi = mid
    u = (t - times[lo]) / max(times[hi] - times[lo], 1e-9)
    a, b = vals[lo], vals[hi]
    if is_quat:
        return q_slerp(q_norm(a), q_norm(b), u)
    return [x + (y - x) * u for x, y in zip(a, b)]


def mesh_span(js):
    """POSITION accessor の min/max から素体の最大寸法（= ランタイムの conform 基準）。"""
    span = 0.0
    for m in js.get("meshes", []):
        for p in m.get("primitives", []):
            ai = p.get("attributes", {}).get("POSITION")
            if ai is None:
                continue
            acc = js["accessors"][ai]
            if "min" in acc and "max" in acc:
                span = max(span, max(hi - lo for lo, hi in zip(acc["min"], acc["max"])))
    return span


class Rig:
    def __init__(self, path):
        self.data, self.js, self.bin_off = load_glb(path)
        self.nodes = self.js.get("nodes", [])
        self.names = [nd.get("name", "n%d" % i) for i, nd in enumerate(self.nodes)]
        self.parent = {}
        for i, nd in enumerate(self.nodes):
            for c in nd.get("children", []):
                self.parent[c] = i
        self.tracks = {}   # node -> path -> (times, vals)
        self.length = 0.0
        for anim in self.js.get("animations", []):
            for ch in anim["channels"]:
                smp = anim["samplers"][ch["sampler"]]
                times = [x[0] for x in read_acc(self.data, self.bin_off, self.js, smp["input"])]
                vals = read_acc(self.data, self.bin_off, self.js, smp["output"])
                self.tracks.setdefault(ch["target"]["node"], {})[ch["target"]["path"]] = (times, vals)
                self.length = max(self.length, times[-1] if times else 0.0)

    def local(self, i, t):
        nd = self.nodes[i]
        tr = list(nd.get("translation", [0, 0, 0]))
        ro = list(nd.get("rotation", [0, 0, 0, 1]))
        sc = list(nd.get("scale", [1, 1, 1]))
        tk = self.tracks.get(i, {})
        if "translation" in tk:
            tr = sample(*tk["translation"], t, False)
        if "rotation" in tk:
            ro = sample(*tk["rotation"], t, True)
        if "scale" in tk:
            sc = sample(*tk["scale"], t, False)
        return trs_matrix(tr, q_norm(ro), sc)

    def world(self, i, t, cache):
        if i in cache:
            return cache[i]
        m = self.local(i, t)
        p = self.parent.get(i)
        if p is not None:
            m = mat_mul(self.world(p, t, cache), m)
        cache[i] = m
        return m

    def locomotion_root(self):
        """前進が焼かれているノード（= 体の根）。無ければ Hip/Pelvis、それも無ければ 0。"""
        best, bd = None, 0.0
        for ni, tk in self.tracks.items():
            if "translation" not in tk:
                continue
            vals = tk["translation"][1]
            d = math.dist(vals[0], vals[-1])
            if d > bd:
                best, bd = ni, d
        if best is not None and bd > 1e-4:
            return best
        for key in ("Hip", "Pelvis", "Root"):
            for i, n in enumerate(self.names):
                if key in n:
                    return i
        # 🔴 v63: ここで `return 0` していたため、**in-place クリップ**（前進が焼かれていない）で
        #   ノード 0（= たまたま先頭の葉ボーン。実測では `tripo::Head_2`）を体の根と誤認し、
        #   サブツリーが 1 件になって足が 1 本も入らず「対象外」になっていた。
        #   → 骨格の**最上位関節**（他のどの joint の子でもない joint）を選ぶ。
        joints = set()
        for sk in self.js.get("skins", []):
            joints.update(sk.get("joints", []))
        if joints:
            child = set()
            for nd in self.nodes:
                child.update(nd.get("children", []))
            tops = [j for j in joints if j not in child] or                    [j for j in joints if all(j not in self.nodes[k].get("children", [])
                                             for k in joints)]
            if tops:
                return min(tops)
        return 0

    def subtree(self, i):
        out, stack = [], [i]
        while stack:
            k = stack.pop()
            out.append(k)
            stack.extend(self.nodes[k].get("children", []))
        return out

    def positions(self, t, idxs):
        cache = {}
        return {i: mat_pos(self.world(i, t, cache)) for i in idxs}


def analyze(path, scale_hint=None, samples=90, debug=False):
    rig = Rig(path)
    if rig.length <= 0:
        return None
    # 🔴 対象は **移動する体の部分木だけ**。実測で判明: `Root` は skin の joints に入っている
    #    のに**アニメでは動かない**（前進は子の `Hip` に焼かれている）。動かない Root を混ぜると、
    #    体が 1.45 進むぶんフレーム内レンジが進行軸で 1.54 まで膨らみ、体高 0.79 を超えて
    #    **進行軸を上軸と誤認する**（同じリグなのに clip ごとに up=0/1 とブレたのがこれ）。
    body = rig.locomotion_root()
    idxs = rig.subtree(body)
    ts = [rig.length * k / (samples - 1) for k in range(samples)]
    frames = [rig.positions(t, idxs) for t in ts]

    # 上軸 = **1 フレーム内**のボーン位置レンジが最大の軸（= 足〜頭の広がり）。
    # 🔴 全フレーム通しで測ると root motion の移動距離（walk 1.45 / run 2.83）が
    #    体高（1.0）を上回り、**進行方向を上軸と誤認する**（実測で踏んだ）。
    #    root motion は全ボーンを等しく動かすのでフレーム内レンジには効かない。
    rng = []
    for ax in range(3):
        per_frame = sorted((max(p[ax] for p in fr.values()) - min(p[ax] for p in fr.values()))
                           for fr in frames)
        rng.append(per_frame[len(per_frame) // 2])   # 中央値
    up = rng.index(max(rng))
    hor = [a for a in range(3) if a != up]
    height = rng[up]
    # 🔴 スケールはボーン張りではなく **メッシュの寸法**で決める（ランタイムと同じ基準）。
    #    ボーン張りは clip ごとに 0.73〜2.04 とブレて、そのまま倍率誤差になる（実測）。
    mh = mesh_span(rig.js)
    scale = scale_hint or (GUARD_HEIGHT_M / mh if mh > 0 else 1.0)

    feet = [i for i, n in enumerate(rig.names) if any(k in n for k in FOOT_KEYS)]
    if not feet:
        feet = _tripo_feet(rig.names)   # v63: Tripo 命名へのフォールバック
    # 🔴 v63: 足は**体の根のサブツリー内**に限る（frames はそこしか持っていない）。
    #   絞らないと KeyError で落ちる（実際に踏んだ）。
    feet = [f for f in feet if f in frames[0]]
    if not feet:
        return None

    # ---- ① root motion（体の前進）: 最も根に近い並進アニメの正味変位 -------------
    root_disp = 0.0
    root_name = ""
    for ni, tk in rig.tracks.items():
        if "translation" not in tk:
            continue
        _times, vals = tk["translation"]
        d = math.dist(vals[0], vals[-1])
        if d > root_disp:
            root_disp, root_name = d, rig.names[ni]

    # ---- ② 接地足の実測（原本クリップ = root motion 入りのまま）--------------------
    # 定義: **接地足が world で止まる速さ = そのクリップが想定している地面速度**。
    #   ground = （体の前進速度）−（接地足の world 前進速度）
    #          = 接地足が体に対して後退する速さ
    # 体の基準は **Hip（root ボーン）**。重心（全ボーン平均）だと四肢の振りで揺れて誤差になる
    # （最初そうして ①と 2〜3 倍食い違い、原因がこれだった）。
    hipi = next((i for i, n in enumerate(rig.names) if "Hip" in n),
                next((i for i, n in enumerate(rig.names) if "Pelvis" in n), None))
    if hipi is None:
        # 🔴 v63: Tripo 四足は Hip/Pelvis を持たず `tripo::Root` / `tripo::Spine_0` になる。
        #   体の根は既に `locomotion_root()` が求めているので、それへ落とす
        #   （「体の基準 = root ボーン」という定義は変えていない = 意味は同じ）。
        hipi = body
        if debug:
            print("  [gait] Hip/Pelvis 無し → locomotion_root(%s) を体の基準にする"
                  % rig.names[hipi])
    # 進行軸 = Hip が最も動いた水平軸（root motion のある原本ならこれが前方）
    fwd = max(hor, key=lambda a: abs(frames[-1][hipi][a] - frames[0][hipi][a]))
    sgn = 1.0 if frames[-1][hipi][fwd] >= frames[0][hipi][fwd] else -1.0
    lat = [a for a in hor if a != fwd][0]

    # 足ごとに「接地 = その足の高さが下位 25% にある区間」を取る
    stance_world, stance_rel, plant_slip = [], [], []
    for f in feet:
        hs = sorted(fr[f][up] for fr in frames)
        thr = hs[max(0, int(len(hs) * 0.25))]
        for k in range(len(ts) - 1):
            if frames[k][f][up] > thr or frames[k + 1][f][up] > thr:
                continue
            dt = ts[k + 1] - ts[k]
            if dt <= 0:
                continue
            vw = sgn * (frames[k + 1][f][fwd] - frames[k][f][fwd]) / dt          # world 前進
            vh = sgn * (frames[k + 1][hipi][fwd] - frames[k][hipi][fwd]) / dt    # 体の前進
            stance_world.append(vw)
            stance_rel.append(vh - vw)                                            # = 地面速度
            plant_slip.append(abs(vw))

    def med(v):
        return sorted(v)[len(v) // 2] if v else 0.0

    ground_v = med(stance_rel)
    foot_world_v = med(stance_world)
    if debug:
        print("   [dbg] up=%d fwd=%d lat=%d 接地サンプル=%d  足=%s"
              % (up, fwd, lat, len(stance_rel), ",".join(rig.names[i] for i in feet)))
        print("   [dbg] 接地足 world 速度 中央値=%.3f（0 が理想）/ 体の前進=%.3f / 地面速度=%.3f（素体単位）"
              % (foot_world_v, med([w + r for w, r in zip(stance_world, stance_rel)]), ground_v))

    return dict(path=path, length=rig.length, up=up, height=height, scale=scale,
                root_name=root_name, root_disp=root_disp,
                root_speed=(root_disp / rig.length) * scale,
                stance_speed=ground_v * scale,
                foot_slip=abs(foot_world_v) * scale,
                feet=[rig.names[i] for i in feet])


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dir", default=DEFAULT_DIR)
    ap.add_argument("--files", nargs="*", default=None)
    ap.add_argument("--scale", type=float, default=0.0)
    ap.add_argument("--samples", type=int, default=90)
    ap.add_argument("--debug", action="store_true")
    a = ap.parse_args()
    files = a.files or sorted(os.path.join(a.dir, f) for f in os.listdir(a.dir)
                              if f.lower().endswith(".glb"))
    print("%-10s %7s %8s %11s %11s %11s %9s" %
          ("clip", "尺(s)", "scale", "①root速度", "②地面速度", "接地滑り", "推奨ref"))
    print("-" * 76)
    for p in files:
        r = analyze(p, a.scale or None, a.samples, a.debug)
        if not r:
            print("%-16s  （アニメ/足ボーンなし → 対象外）" % os.path.basename(p)[:16])
            continue
        name = os.path.basename(p)[:-4].split("_")[-1]
        ref = r["stance_speed"] if r["stance_speed"] > 0.05 else r["root_speed"]
        print("%-10s %7.3f %8.2f %11.2f %11.2f %11.2f %9.2f"
              % (name, r["length"], r["scale"], r["root_speed"], r["stance_speed"],
                 r["foot_slip"], ref))
        agree = (abs(r["root_speed"] - r["stance_speed"])
                 / max(r["root_speed"], r["stance_speed"], 1e-6)) if r["root_speed"] > 0.05 else None
        if agree is not None:
            print("      ①②の一致度: 差 %.0f%%  %s"
                  % (agree * 100,
                     "✅ クリップは正しく作られている" if agree < 0.25
                     else "⚠ クリップ自体に footskate がある（②を採る）"))
    print("\n※ ①root速度 = 焼き込み前進 ÷ 尺（原本のみ / in-place 化後は 0）")
    print("※ ②接地足速度 = 接地足が体に対して後退する速さ = **footskate ゼロの地面速度**")
    print("※ 推奨ref を data/guardian_motions.txt の speed_ref 列へ入れる")


if __name__ == "__main__":
    sys.exit(main())
