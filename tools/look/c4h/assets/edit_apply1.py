# -*- coding: utf-8 -*-
"""edit tools/look/c4h/apply_kit.py: mesa v4 default = 'pairs' (only the 4 same-adjacent pairs change), 'ring' = full re-run of the rule kept as an option."""
import io
p = r"C:\Users\佐藤　陸\prismfall\prismfall\tools\look\c4h\apply_kit.py"
s = io.open(p, encoding="utf-8", newline="").read()
nl = "\r\n" if "\r\n" in s else "\n"
s = s.replace("\r\n", "\n")


def rep(old, new, n=1):
    global s
    assert s.count(old) == n, (s.count(old), old[:80])
    s = s.replace(old, new)


# 1) constants
rep('''MESA_KEYS4 = MESA_KEYS + ("CC_MESA_02",)
''', '''MESA_KEYS4 = MESA_KEYS + ("CC_MESA_02",)
# 新しい割り当ての作り方: "pairs" = 前の割り当てを写し、隣どうしが同じ資産の対だけ、片方（象限の番号が偶数の側 = 盤面の中心について点対称）を CC_MESA_02 へ替える（替わるのは 4 か所だけ）
#                         "ring"  = 候補に CC_MESA_02 を足して環の全体の決まりを回し直す（12 か所が替わる・CC_MESA_02 は 6 か所 = tools/look/c4h/assets_report.md §2 の [F]）
MESA4_MODE = "pairs"
''')
# 2) mesa_assign signature + seq
rep('''def mesa_assign(mesas, keys):
''', '''def mesa_assign(mesas, keys, seq=None):
''')
rep('''       🔴 build は keys = MESA_KEYS の結果が s3_mesa の列と一致する事を毎回確かめる（一致しなければ建てない）= この写しが前の式と同じである事の証人"""
''', '''       seq = 台地ごとの資産を決め打ちする列（環の全体の最小化を回さない）。向き・倍率・高さの式は同じ。
       🔴 build は keys = MESA_KEYS の結果が s3_mesa の列と一致する事を毎回確かめる（一致しなければ建てない）= この写しが前の式と同じである事の証人"""
''')
rep('''    nk, nm_ = len(keys), len(mesas)
    best = None
    for k0 in range(nk):
        cost = [[1e18] * nk for _ in range(nm_)]
''', '''    nk, nm_ = len(keys), len(mesas)
    best = (0.0, [keys.index(k_) for k_ in seq]) if seq else None
    for k0 in (() if seq else range(nk)):
        cost = [[1e18] * nk for _ in range(nm_)]
''')
# 3) build: a4
rep('''    a4 = mesa_assign(mesas, MESA_KEYS4)
    for j in range(len(mesas)):
        if a4[j]["key"] == a3[j]["key"]:
''', '''    if MESA4_MODE == "pairs":
        seq4 = [a_["key"] for a_ in a3]
        for j in range(len(mesas)):
            if a3[j]["key"] == a3[j - 1]["key"]:
                seq4[j if mesas[j]["qi"] % 2 == 0 else j - 1] = "CC_MESA_02"
        a4 = mesa_assign(mesas, MESA_KEYS4, seq=seq4)
    else:
        a4 = mesa_assign(mesas, MESA_KEYS4)
    for j in range(len(mesas)):
        if a4[j]["key"] == a3[j]["key"]:
''')
rep('''    lines.append("[S4-MESA] 近い台地の新しい割り当て（xgear.CCKitAsset のビット %d・xgear.LB のビット %d・当たり無し・影なし）: %d か所 = %s ｜''',
    '''    lines.append("[S4-MESA] 近い台地の新しい割り当て（" + MESA4_MODE + "・xgear.CCKitAsset のビット %d・xgear.LB のビット %d・当たり無し・影なし）: %d か所 = %s ｜''')
io.open(p, "w", encoding="utf-8", newline="").write(s.replace("\n", nl))
print("ok")
