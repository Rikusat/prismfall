# -*- coding: utf-8 -*-
"""HUD4 段 B: ストアのガワの実キーのリグ（xgear.CCStoreRig 1）の判定。UE なし。
  py -3 -X utf8 tools/look/beta/hud4/scripts/h4_store_check.py <ue.log> [--neg 行の番号]
  行 = リグの始め〜終わりの間の [CC-STORE] の行が、決まった順に 1 つずつ現れるか（前の行の後ろで探す）+ 終わりの数（開いている間の射撃・右クリックの技の入力 = 0）
       + Esc の 2 つ（開いている間 = タイトルへ戻る？が出ない / 閉じた後 = 出る = 陽性対照）
  --neg N = 陰性対照: 行 N の手がかりの行をログから抜いた写しで判定（その行が 🔴 になるはず）
  --resp = 段 C（xgear.CCStoreRig 2）: リグが自機を倒した行が始めより前に在り、キーの段 13 個の「倒れ中」が全部「はい」か
           （--resp-neg = 陰性対照: 「倒れ中 はい」を 1 つ「いいえ」に替えた写しで判定 = 🔴 になるはず）
"""
import io
import re
import sys

ROWS = [
    ("開く（R）", "[CC-STORE] R = 画面を開いた"),
    ("選ぶ（2 のタップ）", "[CC-STORE] 2 キー = 2 番を選んだ"),
    ("閉じる（Esc）", "[CC-STORE] Esc = 画面を閉じた"),
    ("1 の長押し → 光る", "[CC-STORE] 数字キーの長押し 0.8 秒 = 1 番の枠が光った"),
    ("開く（R・2 回目）", "[CC-STORE] R = 画面を開いた"),
    ("カーソルで指す → 3 番", "[CC-STORE] マウスで指した = 3 番を選んだ"),
    ("右の長押し → 3 番を予約", "[CC-STORE] 右長押し = 3 番を予約した"),
    ("カーソルで指す → 2 番", "[CC-STORE] マウスで指した = 2 番を選んだ"),
    ("左の長押し → 光る", "[CC-STORE] 左長押し 0.8 秒 = 2 番の枠が光った"),
    ("口の品を右の長押し → 予約を外す", "[CC-STORE] 右長押し = 3 番の予約を外した"),
    ("G の長押し → 基金の帯", "[CC-STORE] G 長押し = 基金の帯"),
    ("G のタップ → 区切り 1", "[CC-STORE] G のタップ = 区切りを 1 つ埋めた（1 / 5"),
    ("閉じる（Esc・2 回目）", "[CC-STORE] Esc = 画面を閉じた"),
]


def main():
    a = sys.argv[1:]
    neg = None
    if "--neg" in a:
        i = a.index("--neg")
        neg = int(a[i + 1])
        a = a[:i] + a[i + 2:]
    resp = "--resp" in a or "--resp-neg" in a
    resp_neg = "--resp-neg" in a
    a = [x for x in a if x not in ("--resp", "--resp-neg")]
    lines = [l.rstrip("\n") for l in io.open(a[0], encoding="utf-8", errors="replace")]
    st = [i for i, l in enumerate(lines) if "[CC-STORE-RIG] 始め" in l]
    en = [i for i, l in enumerate(lines) if "[CC-STORE-RIG] 終わり" in l]
    if not st or not en:
        print("[STORE-CHECK] 🔴 リグの始めか終わりの行が無い（xgear.CCStoreRig 1 で走らせる）｜ 始め %d・終わり %d" % (len(st), len(en)))
        return 1
    seg = lines[st[0]:en[0] + 1]
    if neg is not None:
        if not 1 <= neg <= len(ROWS):
            print("[STORE-CHECK] 陰性対照の行は 1〜%d（手がかりの行が在る行だけ）" % len(ROWS))
            return 2
        key = ROWS[neg - 1][1]
        hit = [i for i, l in enumerate(seg) if key in l]
        if hit:
            # 行 N の手がかり = 前の行の後ろで最初に現れる物 = それより前の行の手がかりの位置を順に辿って決める
            pos = 0
            for k, (_n, kk) in enumerate(ROWS):
                j = next((i for i in range(pos, len(seg)) if kk in seg[i]), None)
                if j is None:
                    break
                if k == neg - 1:
                    seg = seg[:j] + seg[j + 1:]
                    break
                pos = j + 1
        print("[STORE-CHECK] 陰性対照: 行 %d（%s）の手がかりの行を抜いた写しで判定" % (neg, ROWS[neg - 1][0]))
    ok, ng, pos = 0, 0, 0
    for n, (name, key) in enumerate(ROWS, 1):
        j = next((i for i in range(pos, len(seg)) if key in seg[i]), None)
        if j is None:
            print("  🔴 %2d %s ｜ 「%s」が前の行の後ろに無い" % (n, name, key))
            ng += 1
            continue
        print("  ✅ %2d %s ｜ %s" % (n, name, seg[j][seg[j].index("[CC-STORE]"):][:90]))
        ok += 1
        pos = j + 1
    m = re.search(r"開いていたフレーム (\d+)・その間の射撃の入力 (\d+) フレーム・右クリックの技の入力 (\d+) フレーム", seg[-1])
    if m:
        of, fi, al = int(m.group(1)), int(m.group(2)), int(m.group(3))
        good = of > 0 and fi == 0 and al == 0
        print("  %s %2d 開いている間は射撃と右クリックの技が出ない ｜ 開いていたフレーム %d・射撃 %d・右クリックの技 %d" % ("✅" if good else "🔴", len(ROWS) + 1, of, fi, al))
        ok += good
        ng += (not good)
    else:
        print("  🔴 %2d 終わりの数の行が読めない" % (len(ROWS) + 1))
        ng += 1
    # Esc: 開いている間 = タイトルへ戻る？が出ない / 閉じた後 = 出る（陽性対照）
    i15 = next((i for i, l in enumerate(seg) if "[CC-STORE-RIG] 15.0 秒" in l), None)
    pre = [l for l in (seg[:i15] if i15 is not None else seg) if "試合の途中の Esc" in l]
    post = [l for l in (seg[i15:] if i15 is not None else []) if "試合の途中の Esc" in l]
    good = len(pre) == 0
    print("  %s %2d 開いている間の Esc で「タイトルへ戻る？」が出ない ｜ %d 行" % ("✅" if good else "🔴", len(ROWS) + 2, len(pre)))
    ok += good
    ng += (not good)
    if post:
        print("  ✅ %2d 陽性対照 = 閉じた後の Esc で「タイトルへ戻る？」が出る ｜ %d 行" % (len(ROWS) + 3, len(post)))
        ok += 1
    else:
        print("  ⚪ %2d 陽性対照 = 閉じた後の Esc で「タイトルへ戻る？」が出ない = 流れの段が試合でない場面（数えない）" % (len(ROWS) + 3))
    cur = [l for l in seg if "[CC-STORE-RIG]" in l and "カーソル" in l]
    for l in cur:
        print("     " + l[l.index("[CC-STORE-RIG]"):][:120])
    if resp:
        # 段 C: リスポーン待ちの間に 1 巡（xgear.CCStoreRig 2）
        kill = [l for l in lines[:st[0]] if "[CC-STORE-RIG] 自機を倒した" in l]
        good = bool(kill) and "倒れ中 はい" in kill[-1]
        print("  %s %2d リグが始めの前に自機を倒した ｜ %s" % ("✅" if good else "🔴", len(ROWS) + 4, kill[-1][kill[-1].index("[CC-STORE-RIG]"):][:80] if kill else "行が無い"))
        ok += good
        ng += (not good)
        dd = [l for l in seg if "[CC-STORE-RIG] 倒れ中" in l]
        if resp_neg and dd:
            k = len(dd) // 2
            dd[k] = dd[k].replace("倒れ中 はい", "倒れ中 いいえ")
            print("[STORE-CHECK] 陰性対照: 「倒れ中」の %d 行目を「いいえ」に替えた写しで判定" % (k + 1))
        yes = sum(1 for l in dd if "倒れ中 はい" in l)
        good = len(dd) == 13 and yes == 13
        print("  %s %2d キーの段 13 個が全部リスポーン待ちの間 ｜ 「倒れ中」の行 %d・うち「はい」%d" % ("✅" if good else "🔴", len(ROWS) + 5, len(dd), yes))
        ok += good
        ng += (not good)
    print("[STORE-CHECK] %s %d / %d 行" % ("✅" if ng == 0 else "🔴", ok, ok + ng))
    return 0 if ng == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
