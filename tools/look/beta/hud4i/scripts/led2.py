# -*- coding: utf-8 -*-
"""HUD4i: 台帳に C-398〜C-401 を足す（末尾）。"""
import io

P = "C:/Users/佐藤　陸/prismfall/prismfall/docs/59_Candidate_Ledger.md"
s = io.open(P, encoding="utf-8", newline="").read()
crlf = "\r\n" in s
if crlf:
    s = s.replace("\r\n", "\n")
assert "### C-398 " not in s
s = s.rstrip("\n") + "\n\n" + (
    "### C-398 [ゲート・環境 = 2026-12-18] 🔴 **盤面 B の性能の行が ❌ 最小 37 fps（HUD4i・build_i5）= Ric が開いたままの配る版が動いている条件**（報告 `tools/look/beta/hud4i/REPORT_hud4i.md` §7）\n"
    "17:16 より前のラン 91〜93 fps → 後 43〜44 fps（描く側の待ちが 2 倍・GPU の時間は同じ）。前の版（k6）のコードに戻して建てても同じ条件で 43 fps = 今日のコードではない。配る版（CPU 2 コア分を使い続ける・GPU 0 %）との因果は、止めて測っていない = 未確定。Ric が閉じた後に測り直す。メモリの門は UnrealEditor しか見ない = XGear5 が動いていても通す（門に足すかは別の版）。\n\n"
    "### C-399 [HUD = 2026-12-18] **撃破の印（相手の位置の印）は歳 1.8 秒で消える = 依頼の「3 秒」と違う**（HUD4i §4）\n"
    "対戦の形のクライアントで測った: サーバーの撃破から 0.10〜0.21 秒で出て、1.65〜1.73 秒 出て消える。作りどおり（3 秒 = 行を選ぶ窓・2.5 秒 = 手元の撃破の時計）。3 秒にするかは Ric の判断。撃破の手柄の台本（`xgear.CCKillTest`）は当たりの知らせを送らないので印が出ない（測りは `xgear.CCKillTestNear 1`）。\n\n"
    "### C-400 [HUD・部品 = 2026-12-18] **選ばれた品の枠（item_slot_selected・光つき）の節の丸の中は触っていない**（HUD4i §3 ②）\n"
    "丸の中に、描く台本が後から足す光（α 103）が入っている = 細い線の残りだけを分けて消せない。ディレクターの台本 `hud4/src/draw.py` の消す塗りを直せば（1 行）、線の残りは元から無くなる。CC の道具の側の消し（`xgear_ui_prep_h4.py` の `clean_nodes`）は、台本が直れば何も消さなくなる（残して害は無い）。\n\n"
    "### C-401 [道具 = 2026-12-18] **画素の基準の道具は、1 か所 1〜11 画素の直しを ❌ と見ない**（HUD4i §5）\n"
    "数え方 = 差 > 24・16 画素以上の塊。直し ①②（丸の真上・節の丸の中）は 20 場面とも ✅ のまま（生の画素では 14〜164 個 変わる）。小さな直しの版は、生の画素の数と場所の画（`tools/look/beta/hud4i/scripts/fix_diff.py`・`changed_map.py`）を別に出す。道具の線を細かくするかは未定（世界の 1 画素の揺れを拾う）。\n")
if crlf:
    s = s.replace("\n", "\r\n")
io.open(P, "w", encoding="utf-8", newline="").write(s)
print("ok")
