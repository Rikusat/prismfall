# -*- coding: utf-8 -*-
# tune5 の閉じの文書（docs/97・GATES.md・RUNBOOK・docs/59・HANDOFF・STATE）。全部の差し込みが通ってから最後に書く（途中で落ちたら何も書かない）。行末（LF / CRLF）は元のまま。
import io
import os

ROOT = "C:\\Users\\佐藤　陸\\prismfall\\prismfall\\"
NL = chr(10)
_OUT = {}
_CRLF = {}


def load(rel):
    if rel in _OUT:
        return _OUT[rel]
    t = io.open(ROOT + rel, encoding="utf-8", newline="").read()
    _CRLF[rel] = (chr(13) + NL) in t
    return t.replace(chr(13) + NL, NL)


def save(rel, s):
    _OUT[rel] = s


def rep(s, a, b):
    assert s.count(a) == 1, (a[:80], s.count(a))
    return s.replace(a, b)


def line_after(s, frag, new_lines):
    L = s.split(NL)
    hits = [i for i, l in enumerate(L) if frag in l]
    assert len(hits) == 1, (frag[:80], len(hits))
    L[hits[0] + 1:hits[0] + 1] = new_lines
    return NL.join(L)


def line_before(s, frag, new_lines):
    L = s.split(NL)
    hits = [i for i, l in enumerate(L) if l.startswith(frag)]
    assert len(hits) == 1, (frag[:80], len(hits))
    L[hits[0]:hits[0]] = new_lines
    return NL.join(L)


# ---------------- docs/97 ----------------
d = load("docs/97_SFX_Record.md")
d = line_after(d, "> 🔴 2026-12-09（tune4 の 3 つ目の追記・Ric 23:30〜23:55", [
    "> 🔴 2026-12-10（tune5・docs/78 §5z-28）: Ric の判定 =「全ての音 OK」= tune4 の倍率のまま確定。**まだ差し替えていない旧の音の洗い出し** = `tools/look/beta/tune5/SFX_inventory.md`（鳴りうる音 67 場面 = 済 26・未 41）。**コアの中の空気を入るたびに交互**（`xgear.CCSfxAmbCoreAlt 1` = 既定）・敵のドームの膜は既定 1 のまま確定・**音の処理の重さを測った**（手元のゲームスレッドの音の全部 平均 0.262 ms / フレーム・音のスレッドの描き 0.187 ms）= §8i。報告 = `tools/look/beta/tune5/REPORT_tune5.md`。",
])
d = line_after(d, "| `xgear.CCSfxAmbCoreLpHz`・`xgear.CCSfxAmbCoreOutGain` |", [
    "| `xgear.CCSfxAmbCoreAlt` | 1 | 0 | 🔴 tune5（docs/78 §5z-28）: コアの中の空気 A4-2・A4-3 = コアに入るたびに交互（世界ごとに 1 回目は A4-2）。0 = 前（空に合わせる = 朝・昼・夕焼け A4-2・夜 A4-3）= §8i |",
    "| `xgear.CCSfxAmbCoreAltGapSec` | 3 | 0 | 交互の時、コアの外にこの秒より長く居てから入った時だけ次の 1 本へ（縁の出入りで跳ばない）。0 = 入るたびに替える |",
])
d = rep(d, "| `xgear.CCDomeMuffle` | 1 | 0 | ドームの膜（",
        "| `xgear.CCDomeMuffle` | 1 | 0 | 🔴 Ric 2026-12-10 = 1 で確定（敵のドームでも掛ける・docs/78 §5z-28）。ドームの膜（")
d = line_before(d, "## 9. やってはいけない事", [
    "## 8i. 🔴 tune5: 旧の音の洗い出し・コアの中の空気を交互・音の処理の重さ（Ric 2026-12-10 05:55・docs/78 §5z-28）",
    "",
    "- **Ric の判定（tune4）**: 「全ての音 OK」= 倍率は今のまま確定 / 透明の音を敵に = 今のまま（F 15 m −12 dB・右クリック 8 m −18 dB）/ チームで共有した撃破の型の回数 = 今のまま / ジャマーの 2 本 = `xgear.CCRoleJamSwap 0` / ドームの膜 = 敵のドームでも（`xgear.CCDomeMuffle 1` = tune4 から既定）/ コアの中の空気 = 入るたびに交互（下）。C-381 は Fable の回で（この回では触らない）。",
    "- **旧の音の洗い出し**（段 1・読むだけ）= `tools/look/beta/tune5/SFX_inventory.md`。表 1 = 鳴りうる音 67 場面（済 = §5z-18〜27 の ElevenLabs が当たっている 26・未 = Lumina のまま 40 + 今は音が無い所に新しく足す 1）・表 2 = 今は音が無い場面 3（相手がこちらのコアを制圧中・ほかの機体の主射撃・前後の画面の曲）・表 3 = 鳴っていない旧のファイル 13 行（口で戻る）。「未」の行には ElevenLabs の下書き（何の音・長さ・一発 / 輪・似ていてほしい物）。🔴 どの旧の音も 1 つだけ無音にできる = `xgear.CCSfxP <名前>.vol=0`（差し替えの手順 1）。",
    "- **コアの中の空気を交互**（`XGearCCSoundAmb.cpp`）: 入る（自機がコアの真ん中から zone_r の内へ）たびに A4-2 ↔ A4-3。外に `xgear.CCSfxAmbCoreAltGapSec`（3）秒より短く居ただけなら同じ 1 本。世界の始めに数え直す（1 回目 = A4-2）。入るたびに `[CC-AMB] コアの中の空気 = A4-x ｜ 交互 = 替えた / 短く出ただけ = 替えない / この世界の 1 回目`・状態の行に「中の空気・交互〔替えた N・替えなかった M〕」。確かめ = 1 台のラン `role_core2`（出た時の重み = 片方 1.00・もう片方 0.00 = 同時に鳴らない・口 0 = 前）・`role_world2`（同じ地図を開き直した世界 2 の 1 回目 = A4-2）。🔴 確かめのランは `xgear.CCIdleFwd 0`（アイドリング前進が置いた自機を動かす）。",
    "- **敵のドームの膜**: 既定は tune4 から 1（変えない）。入った時に `[CC-ROLE-EV] ドームに入った = 敵 / 味方 のドーム ｜ 膜 掛ける / 掛けない`・30 秒の行に「うち敵のドーム 入った N・膜 M」。確かめ = 敵のドームで外の音 5 つに膜 / 陰性対照 `xgear.CCDomeMuffle 2` = 0 / 味方のドーム = 5。",
    "- **音の処理の重さ**（tune4 の未測定）= 口 `[CC-SOUND-COST]`（手元のゲームスレッドの音の全部 = HUD の TickSounds の 1 フレーム・30 秒ごと・内訳 = 出来事の拾い・声・世界の出来事・ループ・ロール・環境音）+ csvprofile の欄 `XGearSnd/GameMs`・`DroneFly`・`DroneBin`・`RoleLoops`（`CsvCategory Audio enable` でエンジンの音の欄 `Audio/*` も）。本試合・bot 8 機・5 分（`tools/look/beta/tune5/cost_c1.md`・道具 `tools/look/beta/tune5/cost_read.py`）: 手元の音の全部 平均 0.262 ms（99% 0.464・最大 4.7）= ゲームスレッドの約 3%・内訳 ロール 0.103・世界の出来事 0.097・拾い 0.051 / 音のスレッドの描き 平均 0.187 ms（うち残響 0.107）/ ドローンの向きの部品 1 つ +0.036 ms（源のエフェクト）/ 世界の最初のフレームの音の資産の読み 約 0.3 秒（試合の前に 1 回）。",
    "- **道具の直し**: 形 A の役の道具（`tools/net/xgear_role_net_check.py`）⑤ = 「35 / 35」の固定の字で tune4 の右クリックの追記から 🔴 のままだった → 「読んだ数 = 在るはずの数」へ / ④ に `[CC-SOUND-COST]`・`[CC-AMB] コアの中の空気` を足した（陰性対照 = サーバーのログの写しに 1 行足すと 🔴）。",
    "- **確かめていない**: 耳（RUNBOOK BP28・BP29）・4.7 ms の 1 フレームの原因（読み = 分身のループの枠の片付け）・資産の読み 0.3 秒が導線で画面の止まりに見えるか・配る版と低い PC の重さ。持ち越し = docs/59 C-384。",
    "",
])
save("docs/97_SFX_Record.md", d)

# ---------------- GATES.md ----------------
g = load("tools/look/beta/board/GATES.md")
g = g.rstrip(NL) + NL + NL + NL.join([
    "🔴 2026-12-10（tune5・docs/78 §5z-28・報告 `tools/look/beta/tune5/REPORT_tune5.md` §7）:",
    "- 既定 = tune4 と同じ + `xgear.CCSfxAmbCoreAlt 1`（コアの中の空気を入るたびに交互）。同じ種は tune4 と同じ 8 組（`z_det_g`・`j`・`l`・`m`・`n`・`o`・`p`・`q`）= 試合を変えていない・UE の型を足していない。🔴 C-381 は Fable の回で（Ric 2026-12-10）。",
    "- 最後のビルド t5_2a（コード 7e3eacd3）: 入口 16 / 16 + 陰性対照 2・導線 43 / 43・形 A 3 / 3（役の道具 ①④⑤ ✅・②③ = 場面が無い）・チームの撃破 15 / 15・同じ種 8 本 ✅（`det_t5w_*`）・出荷のコンパイル 成功（注意 4 行 = 全部 tune5 より前）・盤面 B 12 / 12（最小 87.0 fps）・盤面 A 14 / 14（最小 132.0 fps・停電の後に札 `t5_cc_fin2` で取り直し）・網の道具 ✅（陰性対照 42 / 42）。",
    "- 🔴 **停電でゲートが切れた時**: 切れたランの残り（.out・UE のログ・枚・道具の一時フォルダ）は消さずに名前を変えて脇へ（例 `C:/xgear_tools/_cut_outage_20261210_t5_cc_fin/`）→ 同じゲートを別の札で初めから取り直す（切れたランの数は表に混ぜない）。runlock の印は UE 0 本を tasklist で確かめてから `py -3 tools/xgear_runlock.py --force-unlock`（`--status` を `-X utf8` で回すと tasklist の出力で落ちる = 生存の判定は tasklist で別に）。",
    "- **音の重さを測る**（音を足した回に）: `bash tools/look/beta/tune5/scripts/p_cost.sh <札>`（写し = `C:/xgear_tools/tune5/p_cost.sh`・本試合 bot 8 機・csvprofile + `CsvCategory Audio enable`）→ `py -3 -I -X utf8 tools/look/beta/tune5/cost_read.py C:/xgear_tools/tune5/cost_<札>`。手元の音の全部 = ログの `[CC-SOUND-COST]`（30 秒ごと・世界の合計は試合の終わり）。",
    "- **コアの中の空気・ドームの膜を触った時に足す**: ログだけの 1 台のラン `bash C:/xgear_tools/tune5/role_log.sh <札> C:/xgear_tools/tune5/t5_core.txt 170 \"xgear.CCIdleFwd 0\"`（交互・敵 / 味方のドーム・陰性対照）・`… t5_world2.txt 100 \"xgear.CCIdleFwd 0\"`（世界 2 の数え直し）。🔴 置いた自機を止める = `xgear.CCIdleFwd 0`（アイドリング前進が自機を進める）。",
    "",
])
save("tools/look/beta/board/GATES.md", g)

# ---------------- RUNBOOK ----------------
r = load("RUNBOOK_Ric.md")
r = line_after(r, "| BP27 | `xgear.CCRoleSfx 0 / 1 / 2` |", [
    "| BP28 | 🔴 tune5: コアの中に入る → 3 秒より長く外へ出る → また入る（何度か）| コアの中の空気が入るたびに 2 本（A4-2 ↔ A4-3）で替わる（試合の 1 回目は A4-2）。縁で短く出入りしただけなら替わらない。前へ戻す = `xgear.CCSfxAmbCoreAlt 0`（空に合わせる）・入るたびに替える = `xgear.CCSfxAmbCoreAltGapSec 0` |",
    "| BP29 | 🔴 tune5: 敵のディフェンダー（bot）が E のドームを張った所に入る | 味方のドームと同じく、外の音がこもって薄く揺れる（敵のドームでも掛ける = Ric 2026-12-10）。味方のドームだけ = `xgear.CCDomeMuffle 2`・切る = `0` |",
])
save("RUNBOOK_Ric.md", r)

# ---------------- docs/59 ----------------
c = load("docs/59_Candidate_Ledger.md")
c = rep(c, "/ ② 🔴 **透明の間の音を敵に聞かせるか**（今 = (A) 見通しの内・15 m・−12 dB / (B) 4 m = 地図と bot の目にそろえる / (C) 敵には鳴らさない）= Ric の判定待ち。",
        "/ ② 🔴 **透明の間の音を敵に聞かせるか**（今 = (A) 見通しの内・15 m・−12 dB / (B) 4 m = 地図と bot の目にそろえる / (C) 敵には鳴らさない）= Ric の判定待ち → ✅ **Ric 2026-12-10（docs/78 §5z-28）= 今のまま**（F 15 m −12 dB・右クリック 8 m −18 dB）。")
c = rep(c, "/ ③ 音のスレッドの重さ（ドローンの向きの部品 = Panner + StereoDelay・1 つに 1 組）は未測定・",
        "/ ③ 音のスレッドの重さ（ドローンの向きの部品 = Panner + StereoDelay・1 つに 1 組）は未測定 → ✅ **tune5 で測った** = 部品 1 つ +0.036 ms / フレーム（源のエフェクト・本試合 bot 8 機・`tools/look/beta/tune5/cost_c1.md`）・")
c = c.rstrip(NL) + NL + NL + "### C-384 [音・持ち越し = tune5・2026-12-10] 旧の音の差し替えと音の重さの残り（docs/78 §5z-28・報告 `tools/look/beta/tune5/REPORT_tune5.md`）: ① 「未」の 41 行（`tools/look/beta/tune5/SFX_inventory.md` 表 1）= Ric が ElevenLabs で作る音を決めるまで待つ（差し替えの手順は前と同じ）。19「相手がこちらのコアを制圧している」は今のコードに鳴らす所が無い = 足すなら出来事のコードから / ② 世界の最初のフレームで音の資産を全部読む = 約 0.3 秒（本試合・1 台のラン）・入口のゲートの試合の世界で最大 204・243 ms。第 1 段・第 2 段の資産 111 本（読むのに約 0.1 秒）は今の既定では多くが使われない = 使う物だけ読めば軽くなる見込み（効き目は未測定）。導線で画面の止まりに見えるかも未確認 / ③ 手元のゲームスレッドの音 = 平均 0.262 ms のうちロール 0.103・世界の出来事 0.097 ms が大きい = 軽くする候補（毎フレームの機体・壁・灯の総なめ）/ ④ 本試合で 1 フレームだけ 4.7 ms（ロールの部分 4.47 ms・ジャマーの分身が 2 つ時間切れで消えた刻みと同じ = ループの枠の片付けと読む・名指しは未確認）/ ⑤ `py -3 -X utf8 tools/xgear_runlock.py --status` = tasklist の出力（cp932）を utf-8 で読んで落ちる（読み取りのスレッドの例外）= 「生存」が偽になり得る（停電の後の確かめでは tasklist で別に確かめた）。`acquire` も同じ `_alive` を使う = `-X utf8` で回す呼び手があれば、生きている持ち主を死んだと読む恐れ / ⑥ 耳の確かめ（RUNBOOK BP28・BP29）。" + NL
save("docs/59_Candidate_Ledger.md", c)

# ---------------- HANDOFF ----------------
h = load("HANDOFF.md")
h = rep(h, "> Last updated: **2026-12-10 未明（tune4 + 追記 3 つ = 全部済んで止まった・`tools/look/beta/tune4/REPORT_tune4.md`）** / 前: ",
        "> Last updated: **2026-12-10 朝（tune5 = 旧の音の洗い出し・コアの中の空気を交互・音の重さ = 全部済んで止まった・`tools/look/beta/tune5/REPORT_tune5.md`）** / 前: **2026-12-10 未明（tune4 + 追記 3 つ = 全部済んで止まった・`tools/look/beta/tune4/REPORT_tune4.md`）** / 前: ")
h = line_before(h, "> 🔴 **現在地（2026-12-10 未明 / tune4", [
    "> 🔴 **現在地（2026-12-10 朝 / tune5〔docs/78 §5z-28〕= 段 1 旧の音の洗い出し + 段 2 コアの中の空気を交互・敵のドームの膜・音の処理の重さ = 全部済んで止まった = Ric の判定待ち・Opus 5.5・枝 main・最後のビルド t5_2a = コード 7e3eacd3）**: 報告 = `tools/look/beta/tune5/REPORT_tune5.md`（Ric が決めること = §3 の 3 件 = 作る音の順・コアが取られそうの音を足すか・勝ち負けの効果音）。旧の音の表 = `tools/look/beta/tune5/SFX_inventory.md`（67 場面 = 済 26・未 41）。記録 = `tools/look/beta/tune5/STATE.md`（[T5-0]〜[T5-4]）。聴く順 = RUNBOOK BP28・BP29。閉じのゲート（t5_2a）= 入口 16/16・導線 43/43・形 A 3/3・チームの撃破 15/15・同じ種 8 本 同じ・出荷 成功・盤面 B 12/12（87.0 fps）・盤面 A 14/14（132.0 fps）・網の道具 ✅ 42/42。🔴 停電（08:38 頃）で盤面 A が切れた = 残りは `C:/xgear_tools/_cut_outage_20261210_t5_cc_fin/`・札 `t5_cc_fin2` で取り直した（失った物 = そのランだけ）。",
    "> 🔴 **この回の教え（次の人へ）**: ① CC のアイドリング前進（`xgear.CCIdleFwd 1` = 既定）は、リグで置いた自機を進める = 場所で確かめる 1 台のランは `xgear.CCIdleFwd 0` を足す（1 回目はコアに勝手に出入りした）。② 道具の線に資産の数を固定の字で書くと、資産を足した回に黙って 🔴 のままになる（形 A の役の道具 ⑤ = tune4 の右クリックの追記から）= 「読んだ数 = 在るはずの数」で書く。③ 停電の後 = ロック・fsck・runlock・書きかけの資産・切れたランの残りを見てから、切れたゲートは別の札で初めから。",
    "> **次の 1 手**: Ric の判定（REPORT §3 の 3 件）→ 作る音が決まったら差し替え（手順 = 先に無音 → 録音で無音 → 当てる → 同時に鳴らない → 口で戻す）。🔴 C-381 は Fable の回で（Ric = 2026-12-10 14:00 以降に別に頼む）。持ち越し = docs/59 C-384（音の資産の読み 0.3 秒・ロールと世界の出来事の重さ・4.7 ms の 1 フレーム・runlock の読み）。",
    ">",
])
save("HANDOFF.md", h)

# ---------------- STATE ----------------
st = load("tools/look/beta/tune5/STATE.md")
st = st.rstrip(NL) + NL + NL + NL.join([
    "## [T5-2] 段 2 の作り（ビルド t5_2a・コード 7e3eacd3）と確かめ",
    "",
    "- 段 1 の報告を出した後に続けた（Ric の文「段 2 = 段 1 の報告を出した後に続けてよい」）。差し込み = `tools/look/beta/tune5/patches/p5a.py`（ビルド t5_2a = エラー 0・注意 0）。",
    "- ① コアの中の空気を交互（`xgear.CCSfxAmbCoreAlt 1` 既定 / 0 前・`xgear.CCSfxAmbCoreAltGapSec 3`）② 音の重さの口（`[CC-SOUND-COST]`・csvprofile の欄 `XGearSnd/*`）③ 敵のドームの膜の証人の行（既定 `xgear.CCDomeMuffle 1` は tune4 から = 変えない）。UE の型は足していない。",
    "- 確かめ（ログだけの 1 台のラン・`C:/xgear_tools/tune5/role_log.sh`）: `role_core1` = アイドリング前進（`xgear.CCIdleFwd 1`）で置いた自機が勝手に動いた（コアに出入り・ドームの外へ出た = 膜 0）→ `role_core2`（`xgear.CCIdleFwd 0`）= 交互 1 回目 A4-2 → 外 6 秒 A4-3 → 外 1 秒 替えない → 外 6 秒 A4-2・口 0 = 前・出た時の重み 片方 1.00 / もう片方 0.00 ／ 敵のドームで膜 5・陰性対照（口 2）0・味方のドーム 5。`role_world2` = 世界 2 の 1 回目 A4-2（数え直した）。",
    "",
    "## [T5-3] 音の処理の重さ（本試合・bot 8 機・5 分・`C:/xgear_tools/tune5/cost_c1` → `cost_c1.md`）",
    "",
    "- 手元のゲームスレッドの音の全部 平均 0.262 ms（中央 0.253・99% 0.464・最大 4.7）= 内訳 ロール 0.103・世界の出来事 0.097・出来事の拾い 0.051・環境音 0.008・ループ 0.003・声 0.001。",
    "- 音のスレッドの描き（RenderAudio）平均 0.187 ms / フレーム（うち残響 0.107）・働き手のスレッドのエンジンの音 0.179。ドローンの向きの部品 1 つ = 源のエフェクト +0.036 ms（部品つき 739 フレーム・部品なし 1,136 フレーム）。",
    "- 1 ms を越えたフレーム 13（10 は始まりの 10 秒・1 つが 4.7 ms = ロールの部分 4.47 ms・ジャマーの分身が 2 つ消えた刻み）。世界の最初のフレームの音の資産の読み 約 0.3 秒。",
    "",
    "## [T5-4] 閉じのゲート（t5_2a）と停電",
    "",
    "- 入口 `gate_entry_t5_fin` ✅ 16/16 + 陰性対照 2・導線 `gate_flow_t5_fin` ✅ 43/43・形 A `gate_forma_t5_fin` ✅ 3/3（役の道具 ①④⑤ ✅・②③ 場面なし）・チームの撃破 `gate_teamkill_t5_fin` ✅ 15/15・同じ種 `det_t5w_g`〜`q` 8 本とも基準と文字まで同じ・出荷 `gate_ship_t5_fin` 成功（注意 4 = 全部 2026-11-23 以前）・盤面 B `t5_cck_fin` ✅ 12/12 最小 87.0 fps。",
    "- 形 A の役の道具の ⑤ が「35 / 35」の固定の字で 🔴（tune4 の右クリックの追記から = tune4 の閉じでも同じ 🔴 だった・報告で触れていなかった）→ 「読んだ数 = 在るはずの数」へ（a8d258e4）。④ に `[CC-SOUND-COST]`・コアの空気の行を足した（陰性対照 = サーバーのログの写しに 1 行足すと 🔴）。",
    "- 🔴 停電（08:38 頃）: 盤面 A `t5_cc_fin` が始まりから約 34 秒で切れた。確かめ = git のロック 0・fsck の誤り 0（dangling 7）・HEAD = 遠く（3544dcf6）・未コミット = 盤面 B の記録だけ（→ f8e8ee96）・UE 0 本・content の書きかけ 0。runlock の印（PID 4716 = 居ない）を `--force-unlock` で外した。残りは `C:/xgear_tools/_cut_outage_20261210_t5_cc_fin/` へ（README）→ 札 `t5_cc_fin2` で取り直し = ✅ 14/14 最小 132.0 fps。網の道具 ✅ 42/42。",
    "- 報告 = `tools/look/beta/tune5/REPORT_tune5.md`。この後 = Ric の判定を待って止まる。",
    "",
])
save("tools/look/beta/tune5/STATE.md", st)

for rel, s in _OUT.items():
    io.open(ROOT + rel, "w", encoding="utf-8", newline="").write(s.replace(NL, chr(13) + NL) if _CRLF.get(rel) else s)
print("written", len(_OUT), sorted(_OUT))
