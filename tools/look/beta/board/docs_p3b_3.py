# -*- coding: utf-8 -*-
"""β P3b の記録 その 3: RUNBOOK AM5・AM6 / 監査 β P3b への CC の対応 / STATE [B3B-2] / HANDOFF の頭。
   py -3 -X utf8 tools/look/beta/board/docs_p3b_3.py"""
import io
import os
import sys

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..", ".."))


def rw(rel, fn):
    p = os.path.join(REPO, rel)
    raw = io.open(p, encoding="utf-8", newline="").read()
    crlf = "\r\n" in raw
    s = fn(raw.replace("\r\n", "\n"))
    io.open(p, "w", encoding="utf-8", newline="").write(s.replace("\n", "\r\n") if crlf else s)
    print("ok", rel)


def runbook(s):
    a = "| AM4 | （網・目では見えない）C-352 の直し |"
    i = s.index(a)
    j = s.index("\n", i) + 1
    add = ("| AM5 | 破片を薄く半透明に（既定）| 撃破を見る（bot の試合・確認部屋）。`xgear.CCFxShard 0`（前 = 六角柱の不透明の破片）↔ `1`。画 = `assets/preview/CC/P3B_5_glass_shards_zoom.jpg`・`P3B_6_glass_shards_timeline.jpg`（上 = 前・中 = 今・下 = 素材つきの版）| 「薄くて透明感のある結晶のかけら」に見えるか。白い結晶の前で沈んでいないか（真ん中が透けて、縁の帯が濃い色）。小さすぎ / 細すぎないか。床に残る残骸が前より目立たなくなった事が気になるか |\n"
           "| AM6 | 素材つきの版（候補・既定は切）| `xgear.CCFxP1 23` ↔ `7`。入れた瞬間に 1 回だけ読み込みで引っかかる（約 0.45 秒）| 爆発の絵を作り変えた（火と煙の白い塊 → 結晶が砕ける衝撃の輪 = 切り子の多角形の輪が広がる）。輪が白い盤面の前で読めるか。機体の部品 + 薄い破片の組み合わせでよいか。🔴 批評のラウンドはまだ = 既定にしていない |\n")
    assert "| AM5 |" not in s
    return s[:j] + add + s[j:]


AUDIT = """
| 監査の番号 | CC の対応 | 証拠 |
|---|---|---|
| B-1 | 直した（p250c）: 台帳の `ServerMove` の checks の「遅い側」・docs/86 §3 の表・§3b（貸しは時間では戻らない、の訂正を含む）・§8・運動の注を差し替えた | `git show` の p250c のコミット |
| B-2 | 直した（p250c）: 口 `xgear.CCNetWaitAllow` を設定の表（`XGearCCCfg`）へ移し、運動は機体が書いた素の欄 `bNetWaitAllow` だけを読む。道具の型を `\\bG(XGear)?CC[A-Z]\\w+` へ広げ、陰性対照を 1 つ足した | 直す前（広げた道具）= 🔴 66（線 ≤ 63）→ 直した後 = ✅ 63。陰性対照 34 / 34 |
| J-1 | 取った: 最後のビルド（p251b）で止めない形 A を 直し 入（fa_q6）と 切（fa_q7）で 1 本ずつ = どちらも 遅れて捨てた 30・持ち戻し 2 回（切り替え 1・入力の欠け 1・接触 0）| `C:/xgear_tools/net/fa_q6`・`fa_q7` |
| J-2 | 一部だけ取った: 欠け 2% + 止め 500 ms × 3・直し 入（fa_q8）= 列は 5.0 へ戻る・遅れて捨てた 356・持ち戻し 43 回・許しで待った 24 刻み・最後の貸し 5 / 12。🔴 欠け 5%・大きい揺れは未測定 | `C:/xgear_tools/net/fa_q8` |
| J-3 | fa_q3〜q5 は p250b の後のビルド: ビルドのログ `C:/xgear_tools/board/b250.done` = 13:16:57・fa_q3 の起動 = 13:18 以降（「許しで待った」の欄が出るのは fa_q3 から）| b250.txt・fa_q3 の server.log |
| J-4 | 取った（最後のビルド p251b）: 盤面 A 14 / 14・盤面 B 12 / 12・PRISMFALL 前と同じ形・出荷の構成のコンパイル 通過・同じ種 50 / 50 | `tools/look/beta/REPORT_beta_P3b.md` のゲートの表 |
| J-5 | 残り（動いていない）: 素材つきの版を入れた形 A・β を配るビルドの形・方式 2 の端・敵のクライアントで分身と本物が同じである枚 | — |
| L-3 | 直した（p250c）: 止める所を `#if !UE_BUILD_SHIPPING` で囲んだ | 出荷の構成のコンパイル 通過 |
| L-8 | 直した: `netq_read.py` の判定 = 止めた回ごとに「空の割合 ≤ 前 + 2 ポイント・遅れて捨てた ≤ 前 + 5 個 / 窓」（貸しの数は見ない）| fa_q2 = 1 回目の後 🔴（戻らない）・fa_q5 = ✅ |
| L-1・L-2・L-4〜L-7・L-9 | 触っていない（P5 の前の宿題として docs/59 C-352 の「残り」と報告に書いた）| — |
"""


def audit(s):
    a = "下の行は CC が書いた（監査役の文ではない）。直した後の確かめは REPORT_beta_P3b.md。\n"
    assert s.count(a) == 1 and "| B-2 | 直した（p250c）" not in s
    return s.replace(a, a + AUDIT)


STATE = (
    "[B3B-2] 🔴 β P3b の区切り（2026-11-23 15 時台・最後のコード p251b・Fable 5.2）。記録 = tools/look/beta/REPORT_beta_P3b.md。ゲート（最後のビルド）= 導線 18 / 18・盤面 A 14 / 14（131 fps）・盤面 B 12 / 12（90 fps）・PRISMFALL 前と同じ形（88 fps）・Shipping 通過・同じ種 50 / 50（b_det_p3b2 = 新しく回した）・形 A 止めない 30 個 / 2 回（fa_q6）。監査役 β P3b = 破っている 2（台帳と docs/86 の文・道具の数え方）→ p250c で直した（広げた道具で 66 → 63）。\n"
    "    済んだ物: 揺れ 2.4 秒（前は実際 0.57 秒）/ 山を遠くへ（xgear.CCRidgeFar・_SILT）/ 岩を 36 m 下げる（design_c2p.RIM_DROP・遺跡 6 つは岩の台）/ 先読み 1,633 → 1,208 ms（素材つきの版は入れた時だけ読む）/ C-352 の名指しと直し（xgear.CCNetWaitAllow・[CC-NETQ]・xgear.CCNetHitchMs）/ 破片を薄く半透明に（xgear.CCFxShard 1・SM_CC_VfxShard2・M_CC_Vfx_ShardGlass）/ 爆発の絵 Boom2（衝撃の輪・素材つきの版だけ）。content 18 = BETA-B6・22 = v28。\n"
    "    🔴 途中（C = VFX）: スキル 15 個の効果（xgear.CCFxP1 のビット 8）= 未着手・批評のラウンド 0 回 = 線 7 未達。今の見えの地図 = tools/look/beta/vfx/skill_map.md（ブレードラッシュ・ミラージュ・飛行・スキャンは世界に何も出していない・サテライトレイの着弾の絵が無い・XGearCCVfx::Cast は試合で呼ばれていない）。次の 1 手 = xgear.CCVfxDo にスキルを起こす命令を足す（今は無い = xgear.CCNetAutoSkill 1 が Q → F → E を 12 秒の周期で押す）→ 前の枚を 15 個 → 無い物から作る → 壁とドームを切り子と六角の格子へ → 批評役（基準 = tools/look/beta/vfx/criteria.md の V5）。\n"
    "    🔴 私の手違い: c9d54c0 で Ric の data/evo_models.txt（未コミットの編集）を巻き込んでコミットした（git add -A tools data）→ リポジトリの中身だけ前の版へ戻すコミットを足した（手元は Ric の編集のまま）。data/ を丸ごと足さない。/ 同じ種のゲートを前の段と同じ名前（p3b）で回すと、在る結果を使い回して新しい試合を回さない = 名前を替える。\n"
    "    罠: 盤面 B のゲートの集計「ok=12 ng=1」は ✅ の行の中の「未測定 0」を数えた表示（❌ は 0）/ 半透明の破片は体を光らせると白い盤面で沈む = 縁の帯を不透明に濃く・真ん中だけ透かす / content 22 の「古い絵を消して作り直す」道は通った（v28）/ 監査役はファイルを書けない = 返りを CC が写す。\n"
)


def state(s):
    assert "[B3B-2]" not in s
    if not s.endswith("\n"):
        s += "\n"
    return s + STATE


HAND = (
    "> 🔴 **現在地（2026-11-23 午後 / β P3b = P3a の直し 2 つ・近くの岩を床より下げる・C-352 の直し・破片を薄く半透明に = 区切りまで済み。C〔VFX〕のスキル 15 個と批評のラウンド = 未着手 = Fable 5.2）** → **読む 1 枚 = `tools/look/beta/REPORT_beta_P3b.md`**・細部 = STATE の [B3B-1]・[B3B-2]・部屋 = RUNBOOK の AM 群。\n"
    "> **済んだ物**: 争奪の揺れ 2.4 秒（🔴 前は「3.6 秒」と書いて実際は約 0.57 秒だった）= `xgear.LBParam GlowWobbleSec` / 遠景の山を遠くへ = `xgear.CCRidgeFar`（霧を掛けない材 `_SILT`）/ 縁の崖と結晶を 36 m 下げた = `design_c2p.RIM_DROP`（遺跡 6 つは岩の台）/ 先読み 1,633 → 1,208 ms / 破片 = `xgear.CCFxShard 1`（薄い半透明）/ C-352 = `xgear.CCNetWaitAllow 1`（計器 `[CC-NETQ]`・試しの口 `xgear.CCNetHitchMs`・道具 `tools/look/beta/net/`）。\n"
    "> **最後のビルド（p251b）のゲート**: 導線 18 / 18・盤面 A 14 / 14（131 fps）・盤面 B 12 / 12（90 fps）・PRISMFALL 前と同じ形・Shipping 通過・同じ種 50 / 50・形 A 30 個 / 2 回・監査役 β P3b（破っている 2 → p250c で直した）。\n"
    "> 🔴 **C（VFX）の残り**: スキル 15 個の効果（ビット 8）= 未着手・批評のラウンド 0 回・線 7 未達。地図 = `tools/look/beta/vfx/skill_map.md`。素材つきの版（`xgear.CCFxP1 23`）= 爆発の絵を衝撃の輪へ作り変えた・既定は切のまま。\n"
    "> **次の 1 手**: `xgear.CCVfxDo` にスキルを起こす命令を足す → 今の見えを 15 個 撮る → 無い物（ブレードラッシュ・サテライトレイの着弾・分身が出た瞬間・スキャン・飛行）から作る → 壁とドーム → 批評役。\n"
    "> 🔴 **決まり（この段で踏んだ）**: `git add -A data` をしない（Ric の `data/evo_models.txt` を巻き込んだ = 戻した）/ ゲートの名前を前の段と同じにしない（同じ種の比べが在る結果を使い回す）/ docs/80 13.19 は手元に無かった（追記の本文で進めた）。\n"
    ">\n"
)


def handoff(s):
    a = "> 🔴 **現在地（2026-11-23 朝 / β: 盤面の見えの直し + 名札の見え方"
    assert s.count(a) == 1 and "β P3b = P3a の直し 2 つ" not in s
    return s.replace(a, HAND + a.replace("**現在地（", "**前の現在地（"))


rw("RUNBOOK_Ric.md", runbook)
rw("tools/look/cc_final/net_audit_beta_p3b.md", audit)
rw("tools/look/c4h/STATE.md", state)
rw("HANDOFF.md", handoff)
