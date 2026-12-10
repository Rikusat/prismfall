# -*- coding: utf-8 -*-
# docs/100 §7.1 段 A の記録の直し（書いた事が証拠と合っていない所）:
#   REPORT の頭に §11 への案内・§10 の口の行・§11.2-1・§11.3-4・§11.5（警告の数・証人の範囲）・§11.6・§11.7 / RUNBOOK BP40・BP52 / docs/86 に BlueTeam の行 / GATES.md の証人の範囲 / 並べた画の名札
import io
import os

ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..", "..", ".."))


def rd(p):
    return io.open(os.path.join(ROOT, p), encoding="utf-8", newline="").read()


def wr(p, s):
    io.open(os.path.join(ROOT, p), "w", encoding="utf-8", newline="").write(s)


def rep(s, a, b, cnt=1):
    assert s.count(a) == cnt, (s.count(a), a[:60])
    return s.replace(a, b)


# ---- REPORT ----
p = "tools/look/beta/tune5/REPORT_tune5_hud.md"
s = rd(p)
nl = "\r\n" if "\r\n" in s else "\n"
a = "> 見えだけを変えた（規則と網は変えていない = 複製の変数・口の追加 0）。"
s = rep(s, a, "> 🔴 **追記 3（2026-12-10 22:15 = 色の決まりの改め = 実際のチームの色）は §11**。§1〜§10 は追記 1・2 の時点の文（最後のビルド t5_h3b・色は相対色・網は変えていない）= §11 で、色の決まりと最後のビルド（t5_c3b）と網（複製の変数 1 つ）が変わった。" + nl + a.replace("> 見えだけを変えた", "> （追記 1・2）見えだけを変えた"))
s = rep(s, "| `xgear.CCHudTeamArt` | 0 | 色の決め方（0 相対・1 チームの番号・2 絵だけ逆）|",
        "| `xgear.CCHudTeamArt` | 0 | 部品の絵の色の決め方（0 = 色の決まりに合わせる・2 = 絵だけ逆）。🔴 1 の意味は §11 で替えた（前 = チームの番号 A = 青 / 今 = 相対色の絵）|")
s = rep(s, "| 1 | 色を決めるのは「世界の始め」（試合ごとに盤面を読み直すので、試合ごとに 1 回）| 試合の途中で色が替わらない。タイトル → 試合の間に読み直しが入る | — |",
        "| 1 | 色を決めるのは「世界の始め」（盤面を読み込んだ時）= タイトルへ着いた時に 1 回。タイトル → 試合の用意 → ロール選択 → 秒読み → 試合は同じ世界 = 同じ色（導線のゲートのログの順で確かめた）。リザルトの「タイトルへ」「もう一度」は盤面を読み直す = 次の試合で引き直す | 試合の途中でも、ロール選択と試合の間でも色が替わらない。⚠「もう一度」の道はコードの読みだけ（ランは通していない）| — |")
s = rep(s, "原本の端で光が少し切れているが、描く大きさでは段は見えない（CC の目）。資産は直していない。直すかは Ric の目で。",
        "原本の端で光が少し切れているが、描く大きさでは段は見えない（CC の目）。資産は直していない。直すかは Ric の目で。⚠ 夜の枚は「暗い空の時刻」で撮った物で、照準の後ろは壁と床 = **空そのものを背にした枚は未撮影**（撮るリグでカメラを上へ向けられない）。")
s = rep(s, "| 出荷のコンパイル | 成功（警告は前からの 5 行だけ）|", "| 出荷のコンパイル | 成功（CC のファイルの警告 10 行 = どれも 2026-11 の行・今日の日付の行 0）|")
s = rep(s, "| 同じ種 8 本（g・j・l・m・n・o・p・q）| 8 / 8 が基準 `z2_det_*` と文字まで同じ。どのランにも「青 = チーム A」の行 |",
        "| 同じ種 8 本（g・j・l・m・n・o・p・q）| 8 / 8 が基準 `z2_det_*` と文字まで同じ。どのランにも「青 = チーム A（道具のラン = 引かない）」の行 |" + nl +
        "| 色の証人の行（道具のランは引かない = 青 = チーム A）| 同じ種 10 本・形 A のサーバー・入口（5 行）・導線（4 行）・チーム撃破のサーバー = 在る・ほかの値 0。盤面 B・盤面 A のランはログを残していない = 未確認 |")
s = rep(s, "`hud/teamcolor_map_top.jpg`（地図・上の得点）。", "`hud/teamcolor_map_top.jpg`（地図・上の得点）・`hud/teamcolor_capture_core.jpg`（サブ拠点の占領の途中）。")
s = rep(s, "| 倒された時の板と字 | `hud/teamcolor_field.jpg`（右下 = 復帰の秒読み）|", "| 倒された時の板と字 | `hud/teamcolor_field.jpg`（右下 = 倒された直後・復帰の秒読み）|")
s = rep(s, "- 盤面 A で自チーム赤の画 = 未撮影。",
        "- 盤面 A で自チーム赤の画 = 未撮影。" + nl +
        "- **コアの持ち主の灯・コアの占領の棒が進んでいる画 = 未撮影**（下見の口 `xgear.CCCoreOwner 0 / 1` では盤面 B の見えが変わらなかった = `hud/teamcolor_capture_core.jpg` の右 2 列。bot の試合の枚ではコアの棒が 0% のまま）。サブ拠点の占領の途中と占領した後（札・地図・結晶の色）は撮れている。" + nl +
        "- 赤の照準を、空そのものを背にして撮った枚 = 未撮影（夜の枚の背は壁と床）。")
wr(p, s)

# ---- RUNBOOK ----
p = "RUNBOOK_Ric.md"
s = rd(p)
s = rep(s, "| BP40 | 同 ③: 色の決め方（🔴 Ric が決めること）| ", "| BP40 | 同 ③: 色の決め方（🔴 **決着 = Ric 2026-12-10 22:15: 実際のチームの色 → BP47〜BP52 を見る**。この行は前の文 = `xgear.CCHudTeamArt 1` の意味は「相対色の絵」に替わった）| ")
s = rep(s, "画 = `hud/teamcolor_red_crosshair.jpg`。前の色の決まりへ = `xgear.CCTeamColorAbs 0`（相対色 = 自分はいつも青）|",
        "画 = `hud/teamcolor_red_crosshair.jpg`（⚠ CC の夜の枚の背は壁と床 = **空を背にした見えは Ric の目で**: マウスを画面の上 3 割へ上げて空へ向ける）。前の色の決まりへ = `xgear.CCTeamColorAbs 0`（相対色 = 自分はいつも青）|")
wr(p, s)

# ---- docs/86 ----
p = "docs/86_CC_Network_Design.md"
s = rd(p)
nl = "\r\n" if "\r\n" in s else "\n"
L = s.split(nl)
hit = [i for i, l in enumerate(L) if l.startswith("| 🔴 規則のビット（`Rule5t`）|")]
assert len(hit) == 1 and "BlueTeam" not in s
ncol = L[hit[0]].count("|") - 1
row = "| 🔴 チームの色（`AXGearCCGameState::BlueTeam`・docs/100 §7.1・Ric 2026-12-10 22:15）| 青で描くチームの番号（0 = A / 1 = B）= 1 バイト・全員に同じ値・**見えだけ**（規則・運動・bot は読まない = 道具の行 `n10_color_in_rules`）。決めるのはサーバーの GameMode（世界の始め = 試合ごとに 1 回・実時間の時計のビット = 試合の種と FMath の乱数を使わない・道具が起こしたランは引かない = 自チーム青）。手元は毎フレーム写して、替わったら塗り直す（OnRep・型は足していない）。口 `xgear.CCTeamColor`・相対色へ = `xgear.CCTeamColorAbs 0` |"
row += " |" * max(0, ncol - 2)
L.insert(hit[0] + 1, row)
wr(p, nl.join(L))

# ---- GATES ----
p = "tools/look/beta/board/GATES.md"
s = rd(p)
s = rep(s, "が在る事（道具のランは色を引かない）(2)", "が在る事（道具のランは色を引かない。t5_c3b で見た = 同じ種・形 A のサーバー・入口・導線・チーム撃破のサーバー / 盤面 B・A はログを残していない = 未確認）(2)")
wr(p, s)

# ---- 並べた画の名札 ----
p = "tools/look/beta/tune5/scripts/mk_color_sheets2.py"
s = rd(p)
s = rep(s, '("lowhp", "被弾が続いた後（体力が少ない）")', '("lowhp", "倒された直後（復帰の秒読み）")')
wr(p, s)
print("docs2 ok")
