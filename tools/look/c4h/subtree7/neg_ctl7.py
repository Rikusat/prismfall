# -*- coding: utf-8 -*-
"""C-4H 段 7（設計の役）: 陰性対照 = 当てた kit（影の写し）の crystal_gen2.build_all が、樹の決まりを破った形を「建てない」で止めるか。
   盤面は設計の台本（影の写しの design_c2p.make）で 1 回だけ組み、組ごとに B.M を組む前の類へ戻してから build_all を呼ぶ（書き出しの全部は回さない = 軽い）。
   組: 0 対照（何も壊さない = 止まらない）/ 1 帯（根元の合わせを外す = 台座の外へ張り出す）/ 2 鏡映（北西を鏡映しない）/ 3 行（樹の行を 1 つずらして書く = 面の表の検査）
   / 4 参考 = 帯の高さ 9 m（🔴 陰性対照ではない: CLEAR_M は合わせと検査の両方に効く = 止まらず、帯に合わせて直す本数が対照より増えるのが正しい）
   py -3 -X utf8 neg_ctl7.py <影の根> <作業 dir>"""
import contextlib
import io
import os
import sys
import time

SH, WORK = sys.argv[1], sys.argv[2]
os.makedirs(WORK, exist_ok=True)
os.environ.setdefault("C2P_FAST", "1")
for p in (os.path.join(SH, "tools", "c2n", "designer"), os.path.join(SH, "tools", "c2n", "kit"), os.path.join(SH, "tools")):
    sys.path.insert(0, p)
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
import numpy as np  # noqa: E402
import crystal_gen2 as C2  # noqa: E402
import crystal_tree as CT  # noqa: E402
import design_c2p as D  # noqa: E402

assert os.path.normcase(os.path.dirname(C2.__file__)) == os.path.normcase(os.path.join(SH, "tools", "c2n", "kit")), "🔴 影の写しの kit を読んでいない: %s" % C2.__file__
t0 = time.time()
with contextlib.redirect_stdout(io.StringIO()):
    B = D.make(quiet=True)
B._design_mod = D
M0 = dict(B.M)
print("[NEG7] 盤面を組んだ %.0f 秒（影の写し %s）・kit = %s" % (time.time() - t0, SH, C2.__file__))
orig = {"_fit": CT._fit, "place": CT.place, "build": CT.build, "CLEAR_M": CT.CLEAR_M}


def run(name, setup):
    B.M = dict(M0)
    for k, v in orig.items():
        setattr(CT, k, v)
    setup()
    out = io.StringIO()
    stopped, msg = False, ""
    try:
        with contextlib.redirect_stdout(out):
            C2.build_all(B, os.path.join(WORK, name))
    except SystemExit as e:
        stopped, msg = True, str(e)
    except Exception as e:  # noqa: BLE001
        stopped, msg = True, "例外 %r" % (e,)
    log = out.getvalue()
    keys = [ln for ln in log.splitlines() if ln.startswith(("[SUBTREE-BAND] SUBTREE_SW_T1", "[SUBTREE-MIRROR]", "[CRYS2-TAB]", "[SUBTREE-FIT]"))]
    for k, v in orig.items():
        setattr(CT, k, v)
    return stopped, msg, keys


def no_fit():
    def f(make, tilt, L, mode, *a, **k):
        return make(tilt, L), tilt, L, 0
    CT._fit = f


def no_mirror():
    def pl(c, T, sy):
        return orig["place"](c, T, 1.0)
    CT.place = pl


def shift_rows():
    def bld(B_, tab, meshes, emit=C2.emit, **kw):
        def bad_emit(mesh, tab_, c, cid):
            n = C2.emit(mesh, tab_, c, cid)
            # 書いた頂点の行の番号を 1 つ前へ（= 材が隣の結晶の面を解く・樹の最初の行は標の最後の行を読む）
            k = len(mesh.UV) - 3 * n
            for i in range(k, len(mesh.UV)):
                u = mesh.UV[i]
                mesh.UV[i] = (u[0], u[1], u[2], u[3] - 1.0)
            return n
        return orig["build"](B_, tab, meshes, emit=bad_emit, **kw)
    CT.build = bld


def clear9():
    CT.CLEAR_M = 9.0
    # build の既定の引数（clear_m=CLEAR_M）は定義の時に決まる = 呼ぶ所で渡す
    def bld(B_, tab, meshes, emit=C2.emit, **kw):
        kw["clear_m"] = 9.0
        return orig["build"](B_, tab, meshes, emit=emit, **kw)
    CT.build = bld


def fit_counts(keys):
    import re
    out_ = []
    for k in keys:
        m = re.search(r"直した結晶 (\d+) 本", k)
        if k.startswith("[SUBTREE-FIT]") and m:
            out_.append(int(m.group(1)))
    return out_


rows = []
fit0 = None
for name, setup, want, ref in (("c0_control", lambda: None, False, False), ("c1_band", no_fit, True, False), ("c2_mirror", no_mirror, True, False),
                               ("c3_rows", shift_rows, True, False), ("c4_clear9", clear9, False, True)):
    t1 = time.time()
    stopped, msg, keys = run(name, setup)
    fc = fit_counts(keys)
    if name == "c0_control":
        fit0 = fc
    ok = stopped == want
    extra = ""
    if ref:
        grew = bool(fit0) and len(fc) == len(fit0) and all(a > b for a, b in zip(fc, fit0))
        ok = ok and grew
        extra = "（参考 = 陰性対照ではない）直した本数 段 1〜3 = %s（対照 %s）= %s ｜ " % (" / ".join(map(str, fc)), " / ".join(map(str, fit0 or [])), "増えた" if grew else "🔴 増えない")
    rows.append((name, stopped, want, ok, msg, keys, time.time() - t1, ref))
    print("[NEG7] %-11s %s止まった %s（期待 %s）%s ｜ %.0f 秒 ｜ %s" % (name, extra, "はい" if stopped else "いいえ", "はい" if want else "いいえ", "✅" if ok else "🔴", time.time() - t1, msg[:160]))
    for k in keys:
        print("        " + k[:220])
main_ = [r for r in rows if not r[7]]
ref_ = [r for r in rows if r[7]]
print("[NEG7] まとめ: %d / %d が期待どおり（対照は止まらない・壊した 3 組は止まる）%s ｜ 参考 %d / %d（帯の値を変えると合わせが変わる）%s" % (
    sum(1 for r in main_ if r[3]), len(main_), "✅" if all(r[3] for r in main_) else "🔴", sum(1 for r in ref_ if r[3]), len(ref_), "✅" if all(r[3] for r in ref_) else "🔴"))
