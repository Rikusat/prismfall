# -*- coding: utf-8 -*-
"""C-4H 段 4（資産の役）: 機体の受け入れ（OPERATOR_01 の機首 = 目の側）の置き換え。apply_kit3.py が読む。
   P = [(ファイル, [(前, 後), …])]"""

P = []

# ================================================================ tools/cc_gear_intake.py
P.append(("tools/cc_gear_intake.py", [
    ('''TRIS_LIMIT = 25000   # docs/13:90（超えても受け取る。数を出すだけ）
''',
     '''TRIS_LIMIT = 25000   # docs/13:90（超えても受け取る。数を出すだけ）
# 🔴 C-4H 段 4（Ric 2026-11-17）: 機首を形の推定（細く低い端）でなく「目（センサーの頭）のある側」で決める機体。値 = 原本の glTF の軸。
#    OPERATOR_01 = 生成のとき Multi-view の欄がずれた（Front = 真上の画・Back = 正面の画）。形の推定は尾の先（−X・端 15% の断面 0.060 × 0.025）を機首と読む = 逆向き。
#    目 = 頭（高さの 64% より上で胴から離れる中心線の塊・X +0.049〜+0.206）の +X の面のレンズ。水平 8 方向から描いたレンズの色の画素 +X 3,869 / −X 908・
#    その面の法線の平均 (+0.670, +0.016, +0.013)。参照画 concept/ref/CORE_CONQUEST/operator_ref.png もレンズが前・柄は後ろから頭へ上る（tools/look/c4h/assets3/op_eye.txt）。
#    tools/ue/17_build_cc_basin.py もこの表を読む（UE の中の形の推定で機首を逆にしない）
FRONT_BY_EYE = {"OPERATOR_01": "+X"}
_AX = {"+X": (1, 0), "-X": (-1, 0), "+Z": (0, 1), "-Z": (0, -1)}


def _rot_axis(ax, deg):
    """glTF の水平の軸 ax を Y まわりに deg 回した先の軸（conform_static_front と同じ向き: +X → +Z が −90°）"""
    x, z = _AX[ax]
    c, s = math.cos(math.radians(deg)), math.sin(math.radians(deg))
    x2, z2 = x * c + z * s, -x * s + z * c
    return next(k for k, (a, b) in _AX.items() if abs(a - x2) < 1e-6 and abs(b - z2) < 1e-6)
'''),
    ('''        m = measure(os.path.join(RAW_DIR, f))
        rot = ROT[m["nose"]]
        rots.add(rot)
''',
     '''        m = measure(os.path.join(RAW_DIR, f))
        front = FRONT_BY_EYE.get(os.path.splitext(f)[0].upper())      # 🔴 C-4H 段 4: 目の側で決めた機体
        rot = ROT[front or m["nose"]]
        rots.add(rot)
'''),
    ('''                 "" if m["end_ratio"] >= 4.0 else " = 🔴 差が小さい・前後を取り違えうる", rot))
''',
     '''                 "" if m["end_ratio"] >= 4.0 else " = 🔴 差が小さい・前後を取り違えうる", rot))
        if front:
            print("     🔴 機首は形の推定（%s）でなく目の側（%s = FRONT_BY_EYE・C-4H 段 4）で決めた → 回転 Y %+.0f°（形の推定の端は出力で %s を指す）"
                  % (m["nose"], front, rot, _rot_axis(m["nose"], rot)))
'''),
    ('''        m2 = measure(out)
        ok = (m2["nose"] == "+Z") and abs(m2["bottom_y"]) < 1e-3
        print("     出力 %s を測り直し: 機首 %s・底 Y %.4f → %s"
              % (os.path.relpath(out, REPO).replace(os.sep, "/"), m2["nose"], m2["bottom_y"], "✅" if ok else "🔴"))
''',
     '''        m2 = measure(out)
        want2 = _rot_axis(m["nose"], rot)       # 形の推定の端を回した先（目で決めない機体 = +Z / 目で決めた機体 = 形の推定が指す端の行き先）
        ok = (m2["nose"] == want2) and abs(m2["bottom_y"]) < 1e-3 and (front is None or _rot_axis(front, rot) == "+Z")
        print("     出力 %s を測り直し: 機首（形の推定）%s（期待 %s%s）・底 Y %.4f → %s"
              % (os.path.relpath(out, REPO).replace(os.sep, "/"), m2["nose"], want2, "" if not front else "・目の側 %s → %s" % (front, _rot_axis(front, rot)),
                 m2["bottom_y"], "✅" if ok else "🔴"))
'''),
]))

# ================================================================ tools/ue/17_build_cc_basin.py（UE の中の機首の補正）
P.append(("tools/ue/17_build_cc_basin.py", [
    ('''YAW_FIX = {"+X": 0.0, "+Y": -90.0, "-X": 180.0, "-Y": 90.0}   # 機首を +X へ向けるヨー（UE: +X → +Y が正）
''',
     '''YAW_FIX = {"+X": 0.0, "+Y": -90.0, "-X": 180.0, "-Y": 90.0}   # 機首を +X へ向けるヨー（UE: +X → +Y が正）


def _front_by_eye():
    """🔴 C-4H 段 4: 機首を「目の側」で決めた機体の表（真実源 = tools/cc_gear_intake.py の FRONT_BY_EYE）。受け入れが目の側を glTF の +Z（= UE の +Y）へ回してある。
       読めなければ止める（黙って形の推定へ落ちない = 尾を前にして走らせない）"""
    import sys as _sys
    if os.path.join(REPO, "tools") not in _sys.path:
        _sys.path.insert(0, os.path.join(REPO, "tools"))
    import importlib
    import cc_gear_intake as _GI
    importlib.reload(_GI)
    return dict(_GI.FRONT_BY_EYE)
'''),
    ('''        fix = YAW_FIX[m["nose"]]
        rows.append((key, fix, ext, m))
''',
     '''        fix = YAW_FIX[m["nose"]]
        if (key[3:] if key.startswith("CC_") else key) in eye_tab:
            # 🔴 C-4H 段 4: 目の側で決めた機体 = 形の推定（細く低い端 = 尾）は使わない。両方を印字する
            m = dict(m, shape_nose=m["nose"], nose="+Y", by_eye=eye_tab[key[3:] if key.startswith("CC_") else key])
            fix = YAW_FIX["+Y"]
        rows.append((key, fix, ext, m))
'''),
    ('''    rows, bad = [], []
    keys = sorted({p.split("/")[4] for p in (eal.list_assets(AI_ROOT, recursive=True) or []) if p.startswith(AI_ROOT + "/CC_")})
''',
     '''    rows, bad = [], []
    eye_tab = _front_by_eye()      # 🔴 C-4H 段 4
    keys = sorted({p.split("/")[4] for p in (eal.list_assets(AI_ROOT, recursive=True) or []) if p.startswith(AI_ROOT + "/CC_")})
'''),
    ('''                           f"対称の一致率 面X=0 {m['sym_x']:.2f}・面Y=0 {m['sym_y']:.2f} ｜ 機首 = {m['nose']}"
''',
     '''                           f"対称の一致率 面X=0 {m['sym_x']:.2f}・面Y=0 {m['sym_y']:.2f} ｜ 機首 = {m['nose']}"
                           f"{('（目の側 = cc_gear_intake.FRONT_BY_EYE・形の推定 ' + m['shape_nose'] + ' = 尾は使わない）') if m.get('by_eye') else ''}"
'''),
]))
