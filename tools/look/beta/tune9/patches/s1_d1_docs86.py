# -*- coding: utf-8 -*-
# tune9 段 1: docs/86 の N-14 の行と §1 B の行に、走行の型（案 B）を書き足す（CC 起案の docs = CC が直してよい）
import io
import os

P = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..", "..", "..", "docs", "86_CC_Network_Design.md"))
s = io.open(P, encoding="utf-8", newline="").read()
nl = "\r\n" if "\r\n" in s else "\n"
a = "・`net_audit_tune8_r4.md` 軽い 1〜3） |"
assert s.count(a) == 1, s.count(a)
add = ("・`net_audit_tune8_r4.md` 軽い 1〜3）。"
       "🔴 **tune9 段 1（Ric 2026-12-13 08:05・docs/78 §5z-34 末尾・案 B）= 網でも動く形にした**: 走行の型 = `AXGearCCGameState::MoveKind`（平たい uint8・255 = 未定 = 前の走行）。"
       "サーバーが試合ごとに決める（規則の Begin = 出撃の秒読みの間 = 全機が動けない間・規則の無い世界は世界の時刻 1 秒に 1 回）。元 = サーバーの口 `xgear.CCMoveKind`（−1 = 自動 = 1 = 新しい走行 / 道具のラン〔起動の引数 -XGearNoSavedSettings / -XGearSettingsFile=〕は 0 = 今のゲートと基準をそのまま / 0・1 = 口で指定）。"
       "機体が毎フレーム運動の欄 `MoveKind` へ写す（運動は cvar を読まない）。**型 1 では刻む機体は全部（人・bot・分身・台本・リグ・網の役を問わず）同じ式（`ProtoGround` ほか）を踏む** = `ProtoEnter` の網の役・bot・台本の門は型 1 では通す（道具の行 `n14_move_role_gate` = 運動の中の役の門の数・段 1 = 12・減る向きだけ）。"
       "型 1 の組 = コードの表をロールで引く（`CCProtoFillTable`・cvar を読まない = N-3）。次の刻みへ持ち越して動きに効く欄（跳ね返りの窓・Shift を離した後の窓 = 刻みの数・前の刻みの Shift）は状態の一覧・`NetOwn`（PBounceN・PReturnN・Flags2 の 32）・`CCApplyNet` へ（N-4）。"
       "クライアントは型が届くまで自機の予測を始めない。他機の浮き = 全員への姿の旗 1（点火中 = 型 1 の地上では Space）を読む（新しく配る物 0）。"
       "上の例外（口の試作 `xgear.CCProto`）は型 0 のスタンドアロンの世界だけに残る（型 1 の世界では口の試作は掛からない）。監査 = `tools/look/cc_final/net_audit_tune9_s1.md` |")
s = s.replace(a, add)
io.open(P, "w", encoding="utf-8", newline="").write(s)
print("ok")
