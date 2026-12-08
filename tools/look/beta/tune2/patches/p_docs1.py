# -*- coding: utf-8 -*-
# tune2 の文書（束とゲートの前に書ける分）: 台帳 C-352・docs/97・音の一覧・RUNBOOK の BN 群
import io, sys
R = "C:/Users/佐藤　陸/prismfall/prismfall/"
def load(p): return io.open(R + p, "r", encoding="utf-8", newline="").read()
def save(p, s): io.open(R + p, "w", encoding="utf-8", newline="").write(s)
def rep(s, a, b):
    if s.count(a) != 1:
        print("NG", a[:40], s.count(a)); sys.exit(2)
    return s.replace(a, b)
def nlof(s): return "\r\n" if "\r\n" in s else "\n"

# ── docs/59 C-352
p = "docs/59_Candidate_Ledger.md"
s = load(p); nl = nlof(s)
a = "  - **残り** = 最初の入力が届く前の当て推量 30 刻み（毎回 30 個 捨てる・害は小さい = 触っていない）/ 長いフレームそのもの（試合の頭の読み込み）を減らす事 / 欠け（loss）を足した条件での確かめ。"
b = a + nl + ("  - 🔴 **tune2（2026-12-08〜09・docs/78 §5z-19）= 「残り」の 2 つを直した**: ① 最初の入力の前の当て推量 30 刻み = 「害は小さい」は誤りだった（形 A のどの 1 本にも、出撃の直後に 53〜98 cm の戻しが 1 回 出ていた = これ）→ `xgear.CCNetFirstHold 1`（最初の入力が届くまで番号を進めない）② 頭の長いフレーム = 減らすのでなく、その間は予測を始めない → `xgear.CCNetWarmFrames 20`（続けて 20 フレームが 50 ms 以内になってから・上限 5 秒）。同じビルドの形 A: 前 4 本 = 出だしの戻し 1 本に 1 回・頭 10 秒の内の戻し 1〜4 回 → 今 5 本 = どちらも 0 回（`tools/look/beta/tune2/corr_b.md`）。① だけだと頭の 1.15 秒に 5 回・123 cm が表に出た = 2 つで 1 組。包みの欠け 2% の 1 本 = 戻し 2 回（5.2・5.3 cm）・サーバーが抜けを埋めた 8 回（`corr_e.md`）。残り = 試合の途中の長いフレーム（わざと 150 ms 止めると、その後 約 6 秒 小さい戻しが続く）・接触・サーバーが決める速さの切り替え。監査 = `tools/look/cc_final/net_audit_tune2_a.md`・`_b.md`。")
s = rep(s, a, b)
save(p, s)

# ── docs/97
p = "docs/97_SFX_Record.md"
s = load(p); nl = nlof(s)
a = "- 🔴 無くなった録音: 第 2 段・第 3 段の試合の出口の録音のうち"
b = ("- **tune2（2026-12-08〜09・docs/78 §5z-19）**: ① 置けない所で Q（サポートの加速パネル）を押した時の合図 = 今ある「使えない」の音 `ui_deny` を**自機から**（耳元ではない）+ スキルの枠の揺れ 160 ms（`xgear.CCHudDenyFx` 1 = 既定・0 = 無し）。専用の音が要るなら `tools/look/beta/tune1/REPORT_sound_list.md` の 9 番。② 音の資産の先読み `xgear.CCSfxPreload 1`（ElevenLabs の効果音と声を、最初に鳴らす時でなく声の回りの頭で読む・測った読み込み 7.6 ms）= 試合の途中で初めて鳴らす時の読み込みを無くす。③ 声の出どころの証人 `[CC-VOICE] 鳴らした … 出どころ = 高台 / 自機 / カメラの前 / 耳元`: 倒されている間に決着した時の勝敗の声 = 自機から（カメラから 3.8 m）・耳元 0 回（`C:/xgear_tools/tune2/fa_w1b`）。自機が無い / カメラから 30 m より遠い時は、耳元でなくカメラの 6 m 前から（試しの口でだけ通した）。" + nl + a)
s = rep(s, a, b)
save(p, s)

# ── 音の一覧
p = "tools/look/beta/tune1/REPORT_sound_list.md"
s = load(p); nl = nlof(s)
a = "| 9 | 加速パネルが置けなかった | 落とし口の上・橋の倒れる先で Q を押した（運動が受けない）| 音なし・HUD の合図もなし（Ric が決めること）|"
b = "| 9 | 加速パネルが置けなかった | 落とし口の上・橋の倒れる先で Q を押した（運動が受けない）か、サーバーの規則が退けた（下に床が無い・動く物の上）| 🔴 tune2（2026-12-09）: 仮に今ある `ui_deny`（「使えない」の音・自機から・本人だけ）+ Q の枠の揺れ 160 ms（`xgear.CCHudDenyFx`）。専用の音を作るなら: 名前 `panel_deny`・長さ 120〜180 ms・鳴る時 = 押して 0.06 秒後（手元で分かる時）か 0.45 秒〜（サーバーが退けた時）・誰に = 押した本人だけ（自機の位置から）・向き = 短く乾いた「噛まない留め具」（`panel_place` の逆）|"
s = rep(s, a, b)
save(p, s)

# ── RUNBOOK: BN 群（BM 群の前に足す）
p = "RUNBOOK_Ric.md"
s = load(p); nl = nlof(s)
a = "## BM 群 — 音の一新: ElevenLabs の 15 本・音の空間・声のアナウンス"
blk = """## BN 群 — tune2: 置けない Q の合図・ジャマーの分身の撃つ量・クライアントの引き戻しの直し（docs/78 §5z-19・Ric 2026-12-08 21:59）**未判定（Fable 5.2 / 2026-12-09）**

場所 = CORE CONQUEST の bot の試合。報告 = `tools/look/beta/tune2/REPORT_tune2.md`。前へ戻す = `xgear.CCHudDenyFx 0`（Q の合図）・`xgear.CCTuneB 3`（ジャマー）・`xgear.CCNetFirstHold 0` と `xgear.CCNetWarmFrames 0`（引き戻しの直し）。

| # | 役・場所 | 操作 | 何を見れば / 聴けばよいか |
|---|---|---|---|
| BN1 | サポート | 可動橋の倒れる先（橋の手前の床の縞の所）か落とし口の上で Q を押す | **短い「使えない」の音（自機から）と、Q の枠が左右に小さく揺れて一瞬 暗くなる**（0.16 秒）。置ける所で押した時は何も出ない。合図が出るのは押して約 0.06 秒後 |
| BN2 | サポート | ふつうの床で Q を押す（置ける）| 合図が出ない（パネルが置かれる）。再使用の間に押した時は、前からの「使えない」の音だけ（枠は揺れない = `xgear.CCHudDenyFx 2` で揺らせる）|
| BN3 | ジャマー | E で分身を出して、分身に敵を撃たせる | 分身の弾の手応え（当たった数字）が前より大きい = 本物の 0.65 倍（前 0.5）・奥の手の分身は 0.75 倍（前 0.6）。**強すぎないか・「分身は本物より弱い」がまだ読めるか**。前 = `xgear.CCTuneB 3` |
| BN4 | どの役でも（2 台で遊ぶ時 = サーバー + クライアント）| クライアントで入った直後に走り出す | 入った直後の 1〜2 秒、機体が動き出すのを待つ間が在る（フレームが落ち着くまで・最長 5 秒）。**その後、最初の一歩で後ろへ引き戻されない**。1 台で遊ぶ時（確認部屋・bot の試合）は何も変わらない |

""".replace("\n", nl)
s = rep(s, a, blk + a)
save(p, s)
print("docs1 OK")
