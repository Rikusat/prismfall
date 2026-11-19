# -*- coding: utf-8 -*-
"""C-4H 段 9（相談役の最後の指摘）: ① 小さくした bot が周回を走った証人（ゲートのランの [CC-GEAR] = 8 機のロールと船体）② 今も読まれる所の古い文
   （オペレーターは変えていない・0.62 倍・4.91 m）に §13.8 への参照 ③ 未測定 2 行（寄せたカメラのオペレーターはゲートが通していない・登録済みの基準は build 57 の見え）。"""
import os
REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..", ".."))

WIT = ("ゲートのランの `[CC-GEAR]`（`tools/look/c4h/c4h9/gate_cck_roles_witness.txt`）= 8 機 = ASSAULT 2・**DEFENDER 2（1.97 × 2.20 × 1.19 m）**・**SUPPORT 2（2.46 × 1.86 × 0.94 m）**・OPERATOR 2"
       " = 小さくした DEFENDER・SUPPORT の bot が周回（2 回とも stall 0）・コアの内部・落とし口の行を走った")
UNM = ("未測定: ① 寄せたカメラのオペレーター（アーム ×0.787）はゲートが通していない（ゲートの自機は ASSAULT = カメラはゲートの行に入らない・Ric が部屋で見た）"
       " ② 登録済みの画素の基準は build 57 の見え = 今の見え（小さくした bot）で照合すると ② は外れる見込み（台座が入って Ric の合格の後に 1 回だけ登録し直す）")


def edit(rel, pairs):
    p = os.path.join(REPO, rel)
    raw = open(p, "rb").read()
    crlf = b"\r\n" in raw
    s = raw.decode("utf-8").replace("\r\n", "\n")
    for old, new in pairs:
        c = s.count(old)
        if c != 1:
            raise SystemExit("PATCH FAIL %s expected 1 found %d :: %r" % (rel, c, old[:90]))
        s = s.replace(old, new)
    if crlf:
        s = s.replace("\n", "\r\n")
    open(p, "wb").write(s.encode("utf-8"))
    print("ok", rel)


edit("docs/84_CC_Handling_and_Aim.md", [
    ("- **OPERATOR = 変えていない**",
     "- 🔴 **→ §13.8 で OPERATOR も `RoleCamK` 0.787 を入れた（Ric の AE の判定・面積 ÷ アサルト +0.9〜+1.3%）**。以下はその前の記録: **OPERATOR = 変えていない**"),
    ("| OPERATOR ×1.00（変えていない）|",
     "| OPERATOR ×1.00（この表の時点では変えていない → §13.8 = アーム ×0.787・面積 ÷ アサルト +0.9〜+1.3%）|"),
    ("- いちばん高い所: ASSAULT 3.47・**DEFENDER 5.14**・SUPPORT 4.06・OPERATOR 4.91",
     "- いちばん高い所（→ §13.8 で OPERATOR は 4.19 m）: ASSAULT 3.47・**DEFENDER 5.14**・SUPPORT 4.06・OPERATOR 4.91"),
    ("- content の回し直し: 盤面 A（17）89 秒・盤面 B（18）432 秒 = OK・",
     "- 走った機体の証人: " + WIT + "。\n- " + UNM + "。\n- content の回し直し: 盤面 A（17）89 秒・盤面 B（18）432 秒 = OK・"),
])

edit("HANDOFF.md", [
    ("・OPERATOR は変えていない ②", "・OPERATOR は変えていない（→ 段 9 の続きで 0.787 を入れた）②"),
    ("**Ric に決めてもらう物**: オペレーターの面積", "**Ric に決めてもらう物**（✅ 済み = AE の判定でそろえると決まり、入れた）: オペレーターの面積"),
    ("> **判定の後**: 決まった物を入れる → 🔴 **画素の基準を 1 回だけ登録し直す**（大きさで画が変わる",
     "> **判定の後**（✅ 済み = AE の判定を入れ、content と盤面 B 全段を回し直した。基準の登録は「台座が入って Ric の合格の後」へ移った = 上の「次」）: 決まった物を入れる → 🔴 **画素の基準を 1 回だけ登録し直す**（大きさで画が変わる"),
    ("③ ジャマーのスキル = C-4・当たりの大きさの差 = C-3 / C-4（C-350）・いちばん高いカメラの余裕 0.16 m = C-347。",
     "③ ジャマーのスキル = C-4・当たりの大きさの差 = C-3 / C-4（C-350）・いちばん高いカメラの余裕 0.16 m = C-347 "
     "④ `XGearCCTuning.h` の RoleHullK の注に「OPERATOR は変えない・0.62 倍」が残る = 次に C++ を触る版で直す（今はゲートの後のビルドになるため触らない）。"
     "\n> **段 9 の続きの証人と未測定**: " + WIT + " / " + UNM + "。"),
])

edit("REPORT_C4H_9.txt", [
    ("  ・回していない: 盤面 A のゲート（依頼の外 = 未測定）・PRISMFALL のゲート。JAMMER は bot の編成に居ない（周回は未測定のまま）。画素の基準は登録していない（台座が入って Ric の合格の後）。\n",
     "  ・走った機体の証人: " + WIT.replace("`", "") + "。\n"
     "  ・回していない: 盤面 A のゲート（依頼の外 = 未測定）・PRISMFALL のゲート。JAMMER は bot の編成に居ない（周回は未測定のまま）。画素の基準は登録していない（台座が入って Ric の合格の後）。\n"
     "  ・" + UNM + "。\n"
     "  ・XGearCCTuning.h の RoleHullK の注に「OPERATOR は変えない・0.62 倍」が残る = 次に C++ を触る版で直す（ゲートの後のビルドを作らないため今は触らない）。\n"),
])
print("ok p115")
