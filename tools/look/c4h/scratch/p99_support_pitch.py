# -*- coding: utf-8 -*-
"""C-4H 段 8（Ric 2026-11-19 の答え =「水平に起こす」）: 受け入れでサポートの機首を起こす（回転だけ = Transform のみ・メッシュは 1 頂点も触らない = docs/13 §4）。
  ① tools/conform_static_front.py: --rot-x-deg（ヨーでそろえた後の横の軸 = glTF の X まわりに機首〔+Z〕を上げる角・正 = 機首上げ）。
     0 でないときだけ: 回した後の全頂点の最小 Y で底を求める（前の作りは局所の最小 Y = ヨーだけなら正しいがピッチでは底がずれる）。
     0 のとき = 前と同じ道（ほかの機体の出力はバイトまで前と同じ）。matrix の根は止める（未対応）。
  ② tools/cc_gear_intake.py: PITCH_FIX = {"SUPPORT_01": 33.0}（資産の役の測り = 長手 × 高さの面の主軸 −32.9°・gears_report8.md）。
     起こした機体の検査 = 長手 × 高さの面の主軸が ±3° の内（形から推した機首の端は参考 = 起こすと縦の形が変わる）。"""
import os
REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..", ".."))


class Patch:
    def __init__(self, rel):
        self.p = os.path.join(REPO, rel)
        raw = open(self.p, "rb").read()
        self.crlf = b"\r\n" in raw
        self.s = raw.decode("utf-8").replace("\r\n", "\n")

    def rep(self, old, new, n=1):
        c = self.s.count(old)
        if c != n:
            raise SystemExit("PATCH FAIL %s expected %d found %d :: %r" % (os.path.basename(self.p), n, c, old[:100]))
        self.s = self.s.replace(old, new)

    def save(self):
        s = self.s.replace("\n", "\r\n") if self.crlf else self.s
        open(self.p, "wb").write(s.encode("utf-8"))
        print("ok", os.path.basename(self.p))


c = Patch(os.path.join("tools", "conform_static_front.py"))
c.rep('    ap.add_argument("--out-dir", default=os.path.join(REPO, "assets", "ai_processed"))\n',
      '    ap.add_argument("--rot-x-deg", type=float, default=0.0,\n'
      '                    help="C-4H 段 8: ヨーでそろえた後の横の軸（glTF の X）まわりに機首（+Z）を上げる角 °（正 = 機首上げ）。"\n'
      '                         "ルートの回転だけ = Transform のみ。0 = 前と同じ（ほかの機体はバイトまで同じ）")\n'
      '    ap.add_argument("--out-dir", default=os.path.join(REPO, "assets", "ai_processed"))\n')
c.rep('    if mat_roots:\n        if a.origin_bottom:\n',
      '    if mat_roots and a.rot_x_deg != 0.0:\n'
      '        sys.exit("🔴 matrix ノードへの --rot-x-deg は未対応（必要になったら拡張する）")\n'
      '    if mat_roots:\n        if a.origin_bottom:\n')
c.rep('    q = [0.0, math.sin(th / 2.0), 0.0, math.cos(th / 2.0)]\n',
      '    q = [0.0, math.sin(th / 2.0), 0.0, math.cos(th / 2.0)]\n'
      '    if a.rot_x_deg != 0.0:\n'
      '        # 🔴 C-4H 段 8: 機首上げ = X まわりに −角（+Z の先が +Y へ上がる向き）を、ヨーの後に掛ける\n'
      '        tx = math.radians(-a.rot_x_deg)\n'
      '        q = quat_mul([math.sin(tx / 2.0), 0.0, 0.0, math.cos(tx / 2.0)], q)\n')
c.rep('    if a.origin_bottom:\n        lo = None\n',
      '    if a.origin_bottom and a.rot_x_deg != 0.0:\n'
      '        # 🔴 C-4H 段 8: ピッチを掛けたときは、回した後の全頂点（ノードの階層の変換を掛けた）の最小 Y で底を求める\n'
      '        lo = world_min_y(js, bin_bytes)\n'
      '        for r in trs_roots:\n'
      '            nd = js["nodes"][r]\n'
      '            t = nd.get("translation", [0.0, 0.0, 0.0])\n'
      '            nd["translation"] = [t[0], round(t[1] - lo, 8), t[2]]\n'
      '        print("   原点を根元へ（ピッチ %+.1f° の後の全頂点の最小 Y）: Y を %+.4f 平行移動" % (a.rot_x_deg, -lo))\n'
      '    elif a.origin_bottom:\n        lo = None\n')
c.rep('        "tool": "conform_static_front.py", "rot_y_deg": a.rot_y_deg,\n',
      '        "tool": "conform_static_front.py", "rot_y_deg": a.rot_y_deg, "rot_x_deg": a.rot_x_deg,\n')
c.rep('    print("   ルートノード %d 個に Y %+.0f° を適用" % (len(roots), a.rot_y_deg))\n',
      '    print("   ルートノード %d 個に Y %+.0f° を適用%s" % (len(roots), a.rot_y_deg, ("・X まわりに機首上げ %+.1f°（C-4H 段 8）" % a.rot_x_deg) if a.rot_x_deg != 0.0 else ""))\n')
c.rep('def quat_mul(a, b):\n',
      'def world_min_y(js, bin_bytes):\n'
      '    """C-4H 段 8: ノードの階層の変換（TRS）を掛けた全頂点の最小 Y（POSITION = float の VEC3）"""\n'
      '    import struct as _st\n'
      '\n'
      '    def mat(nd):\n'
      '        if "matrix" in nd:\n'
      '            m = nd["matrix"]\n'
      '            return [[m[0], m[4], m[8], m[12]], [m[1], m[5], m[9], m[13]], [m[2], m[6], m[10], m[14]], [0, 0, 0, 1]]\n'
      '        x, y, z, w = nd.get("rotation", [0.0, 0.0, 0.0, 1.0])\n'
      '        sx, sy, sz = nd.get("scale", [1.0, 1.0, 1.0])\n'
      '        tx, ty, tz = nd.get("translation", [0.0, 0.0, 0.0])\n'
      '        R = [[1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)],\n'
      '             [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)],\n'
      '             [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)]]\n'
      '        return [[R[0][0] * sx, R[0][1] * sy, R[0][2] * sz, tx], [R[1][0] * sx, R[1][1] * sy, R[1][2] * sz, ty],\n'
      '                [R[2][0] * sx, R[2][1] * sy, R[2][2] * sz, tz], [0, 0, 0, 1]]\n'
      '\n'
      '    def mul(A, B):\n'
      '        return [[sum(A[i][k] * B[k][j] for k in range(4)) for j in range(4)] for i in range(4)]\n'
      '\n'
      '    lo = [None]\n'
      '\n'
      '    def walk(i, M):\n'
      '        nd = js["nodes"][i]\n'
      '        M2 = mul(M, mat(nd))\n'
      '        if "mesh" in nd:\n'
      '            for pr in js["meshes"][nd["mesh"]]["primitives"]:\n'
      '                ac = js["accessors"][pr["attributes"]["POSITION"]]\n'
      '                if ac.get("componentType") != 5126:\n'
      '                    sys.exit("🔴 POSITION が float でない = 底を求められない")\n'
      '                bv = js["bufferViews"][ac["bufferView"]]\n'
      '                start = bv.get("byteOffset", 0) + ac.get("byteOffset", 0)\n'
      '                stride = bv.get("byteStride", 0) or 12\n'
      '                for k in range(ac["count"]):\n'
      '                    x, y, z = _st.unpack_from("<3f", bin_bytes, start + k * stride)\n'
      '                    yy = M2[1][0] * x + M2[1][1] * y + M2[1][2] * z + M2[1][3]\n'
      '                    lo[0] = yy if lo[0] is None else min(lo[0], yy)\n'
      '        for ch in nd.get("children", []):\n'
      '            walk(ch, M2)\n'
      '\n'
      '    I4 = [[1, 0, 0, 0], [0, 1, 0, 0], [0, 0, 1, 0], [0, 0, 0, 1]]\n'
      '    for r in js["scenes"][js.get("scene", 0)]["nodes"]:\n'
      '        walk(r, I4)\n'
      '    if lo[0] is None:\n'
      '        sys.exit("🔴 頂点が無く底を決められない")\n'
      '    return lo[0]\n'
      '\n'
      '\n'
      'def quat_mul(a, b):\n')
c.save()

g = Patch(os.path.join("tools", "cc_gear_intake.py"))
g.rep('FRONT_BY_EYE = {"OPERATOR_01": "+X", "DEFENDER_01": "+X", "SUPPORT_01": "+X", "JAMMER_01": "+X"}\n',
      'FRONT_BY_EYE = {"OPERATOR_01": "+X", "DEFENDER_01": "+X", "SUPPORT_01": "+X", "JAMMER_01": "+X"}\n'
      '# 🔴 C-4H 段 8（Ric 2026-11-19 =「水平に起こす」）: 機首下げで生成された機体を、ヨーでそろえた後に横の軸まわりに起こす角 °（正 = 機首上げ・Transform のみ）。\n'
      '#    SUPPORT_01 = 長手 × 高さの面の主軸 −32.9°（資産の役 tools/look/c4h/gears_report8.md の傾きの表）→ 33° 起こす。検査 = 起こした後の主軸が ±3° の内\n'
      'PITCH_FIX = {"SUPPORT_01": 33.0}\n'
      'PITCH_TOL_DEG = 3.0\n'
      '\n'
      '\n'
      'def pitch_axis_deg(path):\n'
      '    """長手（Z）× 高さ（Y）の面の点の主軸の角 °（+ = 機首〔+Z〕上がり）= 起こした後の水平の検査"""\n'
      '    js, bn, _size = read_glb(path)\n'
      '    P, _t = points(js, bn)\n'
      '    n = len(P)\n'
      '    mz = sum(p[2] for p in P) / n\n'
      '    my = sum(p[1] for p in P) / n\n'
      '    szz = sum((p[2] - mz) ** 2 for p in P) / n\n'
      '    syy = sum((p[1] - my) ** 2 for p in P) / n\n'
      '    szy = sum((p[2] - mz) * (p[1] - my) for p in P) / n\n'
      '    return math.degrees(0.5 * math.atan2(2 * szy, szz - syy))\n')
g.rep('                            "--src", os.path.join(RAW_DIR, f), "--key", key, "--rot-y-deg", "%g" % rot, "--origin-bottom"],\n',
      '                            "--src", os.path.join(RAW_DIR, f), "--key", key, "--rot-y-deg", "%g" % rot, "--origin-bottom"]\n'
      '                           + (["--rot-x-deg", "%g" % PITCH_FIX[os.path.splitext(f)[0].upper()]] if os.path.splitext(f)[0].upper() in PITCH_FIX else []),\n')
g.rep('        ok = (m2["nose"] == want2) and abs(m2["bottom_y"]) < 1e-3 and (front is None or _rot_axis(front, rot) == "+Z")\n',
      '        pitch = PITCH_FIX.get(os.path.splitext(f)[0].upper())\n'
      '        if pitch is None:\n'
      '            ok = (m2["nose"] == want2) and abs(m2["bottom_y"]) < 1e-3 and (front is None or _rot_axis(front, rot) == "+Z")\n'
      '        else:\n'
      '            # 🔴 C-4H 段 8: 起こした機体 = 縦の形が変わる = 形から推した機首の端は参考。検査 = 長手 × 高さの面の主軸が ±3° の内・底 0・目の側が +Z\n'
      '            pa0, pa1 = pitch_axis_deg(os.path.join(RAW_DIR, f)), pitch_axis_deg(out)\n'
      '            ok = abs(pa1) <= PITCH_TOL_DEG and abs(m2["bottom_y"]) < 1e-3 and (front is None or _rot_axis(front, rot) == "+Z")\n'
      '            print("     🔴 起こした（PITCH_FIX %+.1f°）: 長手 × 高さの面の主軸 原本 %+.1f°（原本の軸のまま測った値）→ 出力 %+.1f°（±%.0f° が条件）%s"\n'
      '                  % (pitch, pa0, pa1, PITCH_TOL_DEG, "✅" if abs(pa1) <= PITCH_TOL_DEG else "🔴"))\n')
g.save()
print("ok p99")

# 🔴 当てた後に tools/cc_gear_intake.py を直接直した（長手の軸を引数に = 原本は前の軸 +X・出力は Z）= p99b の記録は STATE [M5]
