# -*- coding: utf-8 -*-
"""RI1 段 1c の締めの記録: 報告の命令の行を、窓つきで起こした command.txt から写す（1 字ずつ同じ）・RUNBOOK BP212〜BP215・HANDOFF・台帳 C-426〜C-429・GATES・STATE。
  docs/78・96・100 は Ric が置く文書 = 書き足さない。2 回当てると落ちる。"""
import io

R = "C:/Users/佐藤　陸/prismfall/prismfall/"
D = "C:/xgear_tools/ri1s1c/"


def rd(p):
    return io.open(p, encoding="utf-8-sig", newline="").read()


def load(p):
    raw = rd(R + p)
    nl = "\r\n" if "\r\n" in raw else "\n"
    return raw.replace("\r\n", "\n"), nl


def wr(p, s, nl):
    io.open(R + p, "w", encoding="utf-8", newline="").write(s.replace("\n", nl))
    print("ok", p)


def one(s, a, p):
    assert s.count(a) == 1, (p, a[:60], s.count(a))


cmd = {k: rd(D + "room_%s/command.txt" % t).strip() for k, t in (("1", "c2"), ("1r", "c2r"), ("2", "h2"), ("2b", "h3"), ("3", "w1"))}
for k, v in cmd.items():
    assert v.startswith('"C:\\Program Files\\Epic Games') and v.endswith('"') and "\n" not in v, k
    assert not any(c in v for c in "&<>^%|"), (k, "cmd で意味を持つ字")
assert cmd["1r"] == cmd["1"].replace("0:-190:90", "0:-190:270")                      # 「見たい時だけ」の替え方も、起こした行と同じ
assert cmd["2b"] == cmd["2"].replace("16.5:-184.8:120", "23.9:-185.5:175")
print("命令の長さ:", {k: len(v) for k, v in cmd.items()})

# --- 報告 ---
p = "tools/look/beta/ri1/REPORT_ri1_s1c.md"
s, nl = load(p)
for k in ("1", "2", "3"):
    one(s, "{CMD_%s}" % k, p)
    s = s.replace("{CMD_%s}" % k, cmd[k])
wr(p, s, nl)

# --- RUNBOOK ---
p = "RUNBOOK_Ric.md"
s, nl = load(p)
assert "| BP212 |" not in s
for bp, to in (("BP208", "BP212"), ("BP209", "BP213"), ("BP210", "BP213")):
    a = "| %s | 🔴 RI1 段 1b（" % bp
    one(s, a, p)
    s = s.replace(a, "| %s | （**判定済み** Ric 2026-12-20 19:15・docs/96 §6.11 → 段 1c の %s）RI1 段 1b（" % (bp, to))
ls = s.split("\n")
i = [n for n, x in enumerate(ls) if x.startswith("| BP211 |")]
assert len(i) == 1
rows = [
    "| BP212 | 🔴 RI1 段 1c（Ric 2026-12-20・報告 `tools/look/beta/ri1/REPORT_ri1_s1c.md` §3 ①）: **奥の手 = 予告・長い飛び出し・全方位**（cmd に貼る・1 行 = 1 回の Enter・何も押さずに見る・窓が黒い間は起動の途中 20〜40 秒・自機が中心で 9.5 秒ごとに出る・自チーム赤）: `%s` | 杭の先が少し出て止まる予告が読めるか・勢いよく長く飛び出すか・自分の周りの全部の向きに在るか・白い筋が細くなったか。見たい時だけ = 行の中の `0:-190:90` を `0:-190:270` に替えると後ろ半分 |" % cmd["1"],
    "| BP213 | 🔴 RI1 段 1c（報告 §3 ②）: **回復の弾**（cmd に貼る・1 行 = 1 回の Enter・3.5 秒ごとに左の味方へ飛ぶ・斜めから見る置き方・自チーム青・1.3 倍）: `%s` | 頭を味方へ向けて地面と平行に泳ぐか・多面の殻が拍に合わせて縮んで光るか・ホロ感・ロックの印（合った瞬間の白い光と回る破線の輪）。見たい時だけ = `16.5:-184.8:120` を `23.9:-185.5:175` に替えると、撃った人の後ろから見た画（同心の輪が味方に重なって見える） |" % cmd["2"],
    "| BP214 | 🔴 RI1 段 1c（報告 §3 ③）: **壁（Q）の白い筋の前と後**（cmd に貼る・1 行 = 1 回の Enter・壁が 12 秒ごとに 1 枚・2.5 秒ごとに 太い筋〔今〕 ↔ 細い筋〔直した物〕 が自動で入れ替わる）: `%s` | 太い筋と細い筋のどちらが良いか・細さはちょうど良いか。合格なら次の段で口 `xgear.CCWallThin` を既定に入れる |" % cmd["3"],
    "| BP215 | RI1 段 1c（報告 §3・**見たい時だけ**）: 並べた画 = `C:\\xgear_tools\\ri1s1c\\cmp\\` の `weight_field_1b_1c.jpg`（切・段 1b・段 1c と ms）・`weight_field_particles.jpg`（粒の有無と ms・昼と夜）・`weight_heal.jpg`（弾と ms）・`room1_front_back.jpg`・`room2_heal_side.jpg`・`room3_wall.jpg` | 場の重さ（粒込み + 0.28 ms・線 0.15 の外）を受けるか・粒を減らしてよいか |",
]
ls[i[0] + 1:i[0] + 1] = rows
wr(p, "\n".join(ls), nl)

# --- HANDOFF ---
p = "HANDOFF.md"
s, nl = load(p)
a = "> Last updated: **2026-12-20 夕（RI1 段 1b = 見えの直し）"
one(s, a, p)
s = s.replace(a, "> Last updated: **2026-12-21 未明（RI1 段 1c = 見えの直し 2 回目・停電と枠切れをまたいだ）・前 = 2026-12-20 夕（RI1 段 1b = 見えの直し）")
b = "> 🔴 **現在地（2026-12-20 夕 / RI1 段 1b（見えの直しだけ）= 済んで Ric の確認部屋の判定待ち"
one(s, b, p)
now = ("> 🔴 **現在地（2026-12-21 未明 / RI1 段 1c（見えの直しだけ）= 済んで Ric の確認部屋の判定待ち・始めは Fable 5.2・22:59 から Opus 5.5・枝 main・開発の版のビルド c8・content c3・梱包はし直していない）**: "
       "報告 = `tools/look/beta/ri1/REPORT_ri1_s1c.md`・途中の状態 = `STATE_s1c.md`。杭 v3（予告 → 長い飛び出し・全方位・白い筋を細く・126 本）・回復の弾 v3（頭を味方へ・床と平行・多面の殻の入れ子）・ロックの印・壁（Q）の白い筋（口 `xgear.CCWallThin` 既定 0 = Ric が合格したら次の段で既定へ）。前の見えは `xgear.CCRiDemoOld 1`（段 1）・`2`（段 1b）。"
       "批評 = 同じ批評役の中で 杭 2.76 → 3.72・弾 2.96 → 3.52（線 4.5 に届かない = 台帳 C-426。段 1b の報告の 3.85・4.24 とは基準が違う = 比べない）。ゲート = 同じ種 9 / 9・入口 16 / 16・導線 44 / 44・形 A 3 / 3・チーム撃破 15 / 15・盤面 B 最小 88.0 fps・HUD の画素の基準 20 / 20・壁の口 0 の差 0.003 %。"
       "重さ = 場 材だけ + 0.20・粒込み + 0.28 ms（線 0.15 の外）。🔴 段 1・1b で報告した粒込みの数は、測りの最後が試合の終盤に重なって大きすぎた（直した数 = 段 1 + 0.21・段 1b + 0.26・台帳 C-427）。"
       "確認部屋 = RUNBOOK BP212〜BP215。Ric が決めること = 見えの合否・場の重さ・線に届かない見えの残り・UE の撮影の控え `_archive`（12 GB）を消してよいか。"
       "🔴 ゲートの結果の置き場 = `C:\\xgear_tools\\<段>\\gates\\`（`C:\\xgear_tools\\board` は使わない = 道具が断る・環境の値 `XGEAR_GATE_DIR`）。ゲートの 1 段 = `bash tools/look/beta/ri1/scripts/g1c.sh <札> <種類>`。"
       "停電（2026-12-20 22:46:47）で失われた物は無い・CC の本体は 2.1.353。次 = Ric の判定 → 壁の口を既定へ + 段 2（規則）。`C:\\xgear_tools\\incoming\\` の zip 2 つ（role_items_v2・skill_icons_ri1）は解いていない。C: の空き 18.7 GB。")
s = s.replace(b, now + "\n>\n" + b)
wr(p, s, nl)

# --- 台帳 ---
p = "docs/59_Candidate_Ledger.md"
s, nl = load(p)
assert "### C-426" not in s
s = s.rstrip("\n") + "\n\n" + "\n".join([
    "### C-426 [見え = RI1 段 1c 2026-12-21・持ち越し] **杭と回復の弾は批評の線 4.5 に届いていない（段 1c の最後 = 杭 3.72・弾 3.52）= Ric の確認部屋（RUNBOOK BP212〜BP214）の判定を先にする**",
    "",
    "- 元 = `tools/look/beta/ri1/REPORT_ri1_s1c.md` §5、`CRIT_s1c_r2.md`。C-424（段 1b の 3.85・4.24）の続き。🔴 基準の頭と軸が変わった = 数は比べない（同じ段 1b の版が、この段の回では 2.79・3.04）。",
    "- 残り: 杭 = 高い杭が照準・「184 m」の印・機体に重なる・六角柱と尖った先が同じ型・根元に割れや霜が無い・続く 8 秒が同じ絵・砕けた欠片が四角い板・青は白っぽい / 弾 = 撃った人の後ろからは同心の輪（的）に見えて味方と名札を覆う・糸が読みにくい・赤い床の上で にじみ が橙に寄る。",
    "- 値の調整では届かない（2 回目の上がり幅 − 0.08・+ 0.19）= 網の作り直しか、Ric の指示と引き換えの物。",
    "- 最後の直し（ロックの印・当たりの輪の高さ・当たりの後の殻の消え方 = ビルド c7・c8）は批評を通していない。",
    "- 使わなくなった網 `SM_X2_JellyCapB` が content に残っている = 次に content の工程 30 を回す時に消す（今消すと、成果物の数が違う = 工程 30 が全部走る）。",
    "",
    "### C-427 [道具・重さ = RI1 段 1c 2026-12-21・直した] 🔴 **重さの実時間の測りの最後の段が、試合の終盤に重なっていた = 段 1・1b・1c の「粒込み」の数が大きすぎた**",
    "",
    "- 測り方 = 40 秒 × 9 段（切 ↔ 入）。最後の B（実秒 280〜320）が、試合の 280 秒の橋の床の印と 300 秒の終盤の始まりに重なる。ここだけ + 0.27〜+ 0.52 ms と出て、平均に入っていた（どのランも同じ形）。",
    "- 直した数（場の粒込み）= 段 1 + 0.28 → **+ 0.21**・段 1b + 0.32 → **+ 0.26**・段 1c の途中 + 0.37 → **+ 0.28** ms。弾の粒込み = + 0.09 → + 0.03（段 1）・+ 0.09 → + 0.04（段 1b・1.5 倍）。止めた姿（材だけ）は 260 秒までで、重なっていない。",
    "- 測り方の決まり: 試合 900 秒・終盤 880 秒（`xgear.CCMatchSec 900, xgear.CCEndgameSec 880`）・先頭の 1 段は捨てる・最後の切の段も記録に残す（並びの最後に切をもう 1 つ足す）・順を逆にした 2 本・両隣の切がそろわない B は使わない。読む道具 = `tools/look/beta/ri1/scripts/weight_clean.py`。",
    "",
    "### C-428 [重さ = RI1 段 1c 2026-12-21・Ric の判定待ち] **スローフィールドの粒込み + 0.28 ms（線 0.15 の外）・材だけ + 0.20 ms**",
    "",
    "- 並べた画と ms = `C:\\xgear_tools\\ri1s1c\\cmp\\weight_field_1b_1c.jpg`・`weight_field_particles.jpg`（RUNBOOK BP215）。粒を全部やめると + 0.11 ms。",
    "- 軽くする道 = 続く間の粒（昇る粒・漂うもや）を減らす: 昼は粒の有無で変わる画素が揺れの床と同じ（0.3〜0.7 % ↔ 0.3 %）・夜は 1.0〜1.6 %（床 0.5 %）で光の粒が見える = Ric の目が要る。どの系が重いかは測れていない（揺れ 0.31 ms の中）。",
    "- 見えを出している最中の盤面 B の最低 fps・場 2 つと弾 2 発の重なりは未測定。",
    "",
    "### C-429 [道具 = RI1 段 1c 2026-12-21・直した] **HUD の画素の基準の 20 場面には、壁（Q）などの技が 1 つも写らない = 「20 / 20」は技の見えの証拠にならない**",
    "",
    "- 壁の材を口の後ろで替えた時、「画素の基準が変わらない」を 20 / 20 で示すのは空振りだった。3 組の撮りは bot なしで、壁を出した行 0（ログで数えた）。",
    "- 代わりの確かめ = 変える前のビルドで撮った同じ命令の枚 ↔ 最後のビルド + 陽性対照（口 1）+ 材の資産と式のハッシュ（`tools/look/beta/ri1/scripts/wall0_check.py`）。技の材に触る段では、**直す前に、その技が写る枚を先に撮っておく**。",
    "",
])
wr(p, s, nl)

# --- GATES ---
p = "tools/look/beta/board/GATES.md"
s, nl = load(p)
assert "g1c.sh" not in s
s = s.rstrip("\n") + "\n\n" + "\n".join([
    "🔴 2026-12-21（RI1 段 1c・`tools/look/beta/ri1/REPORT_ri1_s1c.md`）: **結果の置き場は呼ぶ側が渡す** = `XGEAR_GATE_DIR=C:/xgear_tools/<段の置き場>/gates`。`run_ready.sh`・`gate_p3a.sh`・`tune2/det_seed.sh` は、渡さなければ動かず、`C:\\xgear_tools\\board`（DIST1 で消した置き場と同じ名前）を渡すと断る（`gate_dir.sh`）。この文書の前の行の `C:/xgear_tools/board/…` は、その置き場に読み替える。ほかの古い台本（`*_cap.sh`・`sf_fix.sh` など）は board を決め打ちのまま = 使う時に直す。",
    "- ゲートの 1 段 = `bash tools/look/beta/ri1/scripts/g1c.sh <札> <種類>`（det・deta・entry・flow・forma・teamkill・ship・cck・shot・net）。1 つ終わるたびに `scripts/gate_log.py` で 1 行書いてコミットする（前の札の結果を読まないよう、終わりの印の時刻も見る）。",
    "- 🔴 技の材・網に触る段は、**直す前に**その技が写る枚を撮っておく（HUD の画素の基準の 20 場面に技は写らない = 20 / 20 は証拠にならない・台帳 C-429）。",
    "- 🔴 重さの実時間の測りは、試合の 280 秒（橋の印）と 300 秒（終盤）を窓に入れない = `xgear.CCMatchSec 900, xgear.CCEndgameSec 880`（台帳 C-427）。",
    "- 確認部屋の弾は、味方を自機の横 約 55°・9.5 m に置くと、飛ぶ向きを斜めから見られる（真後ろからは頭の向きが読めない）。",
    "",
])
wr(p, s, nl)

# --- STATE ---
p = "tools/look/beta/ri1/STATE_s1c.md"
s, nl = load(p)
a = "## 依頼のどこまで済んだか\n"
one(s, a, p)
s = s.replace(a, "🔴 **2026-12-21 未明: 全部済んだ**。報告 = `REPORT_ri1_s1c.md`。ゲートの残りは全部通った（`data/gates_s1c.txt` の 1 行ずつ）。止まって Ric の判定（確認部屋 BP212〜BP214 と、報告 §2 の 4 つ）を待つ。下の表は再開の時（2026-12-20 23:27）の状態のまま残す。重さの「粒込み」の数は、その後に直した（報告 §4.2）。\n\n" + a)
wr(p, s, nl)
