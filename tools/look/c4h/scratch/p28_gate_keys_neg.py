# -*- coding: utf-8 -*-
# C-4H 段 2 p28: ① 実キーの行にも証人（付け替えたキー・自由アングル・T Y U の段が黙って抜けると「✅ N / N」のまま N が減る）
#                ② 陰性対照の道具: 段 2 のログ（ゲートの 3 本目・盤面 B の全段 1 本目）へ切り替え + 自由アングルの証人の対照を足す
import io, os
from patchlib import rep

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))))

GP = os.path.join(REPO, "tools", "xgear_gate_table.py")
g = io.open(GP, encoding="utf-8").read()
g = rep(g, '''    bad = [r for r in rows if r.startswith('🔴')]
    ok = (x.group(1) == '✅') and x.group(2) == x.group(3) and not bad
    return ok, '実キーを PlayerController の入力の口へ入れて %s / %s 段''',
        '''    bad = [r for r in rows if r.startswith('🔴')]
    # 🔴 C-4H 段 2: 付け替えたキー（B・Space）・Alt で止まらない・自由アングル（Shift）・T Y U の段の証人
    WIT = ['ブレーキ（B）', 'ブースト（W + Space）', 'Alt では止まらない', '自由アングル = 進行方向を固定', '自由アングルの方式（T）', '自由アングルの戻り方（Y）', '自由アングルの数（U）']
    miss = [w for w in WIT if not any(w in r for r in rows)]
    ok = (x.group(1) == '✅') and x.group(2) == x.group(3) and not bad and not miss
    if miss:
        bad = bad + ['証人の行が無い: ' + w for w in miss]
    return ok, '実キーを PlayerController の入力の口へ入れて %s / %s 段''', name="g1")
io.open(GP, "w", encoding="utf-8", newline="\n").write(g)

NP = os.path.join(REPO, "tools", "look", "c4h", "neg_gate_rows.py")
n = io.open(NP, encoding="utf-8").read()
n = rep(n, '''    A = os.path.join(S, "f_a9_r2", "XGear5.log")       # 盤面 A の全段・既定の組 2・build13（ゲートと同じ引数）
    C = os.path.join(S, "m_c15_r2_b0", "XGear5.log")   # 盤面 B のコアの内部・組 2・build12''',
        '''    # 🔴 C-4H 段 2: 段 2 の最終ビルドのゲートのログ（盤面 A の全段の 3 本目・盤面 B の全段の 1 本目 = gate1.sh の後に控えた物）
    A = os.path.join(S, "guard2", "cc_run3.log")
    C = os.path.join(S, "guard2", "cck_run1.log")''', name="n1")
n = rep(n, '''        ("エイム: 判定の行を消す", A, "cc", "エイム（合成", drop(r"\\[CC-AIM-RIG\\] 判定"), "未測定"),''',
        '''        ("エイム: 判定の行を消す", A, "cc", "エイム（合成", drop(r"\\[CC-AIM-RIG\\] 判定"), "未測定"),
        ("エイム: 自由アングルの切り替え式の行を消す（段 2）", A, "cc", "エイム（合成", drop(r"\\[CC-AIM-RIG\\] .*切り替え式"), "❌"),
        ("エイム: 照準へ舵の芯の行を 1 つ消す（段 2）", A, "cc", "エイム（合成", drop(r"\\[CC-AIM-RIG\\] .*照準へ舵の芯（挙動の組 3.*・左 へ"), "❌"),
        ("実キー: 書き換えなし（陽性対照）", A, "cc", "実キーの経路", None, "✅"),
        ("実キー: 自由アングルの行を 🔴 に（段 2）", A, "cc", "実キーの経路", sub_first(r"\\[CC-KEY-RIG\\] ✅ 自由アングル = ", "[CC-KEY-RIG] 🔴 自由アングル = "), "❌"),
        ("実キー: ブレーキ（B）の行を全部消す（段 2）", A, "cc", "実キーの経路", drop(r"\\[CC-KEY-RIG\\] ✅ ブレーキ（B）"), "❌"),
        ("実キー: T の行を消す（段 2）", A, "cc", "実キーの経路", drop(r"\\[CC-KEY-RIG\\] ✅ 自由アングルの方式（T）"), "❌"),''', name="n2")
io.open(NP, "w", encoding="utf-8", newline="\n").write(n)
print("ok")
