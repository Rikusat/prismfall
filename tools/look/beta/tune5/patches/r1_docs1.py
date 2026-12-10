# -*- coding: utf-8 -*-
# tune5 旧の音の差し替え 1 回目（docs/78 §5z-28・Ric 2026-12-10 09:58〜10:12）の文（確かめた物だけ・ゲートと重さは閉じの後に足す）:
#   docs/97 §1 の注・§4-6 の口の行・新しい §8j / RUNBOOK BP30〜BP34 / SFX_inventory.md の済・未 / 声の README / STATE [T5-5]
#   全部の場所を先に確かめてから最後に書く（途中で落ちても何も書かない）。
import io
import os

REPO = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..", "..", ".."))
OUT = {}


def load(rel):
    if rel in OUT:
        return OUT[rel][0]
    t = io.open(os.path.join(REPO, rel), encoding="utf-8", newline="").read()
    crlf = "\r\n" in t
    OUT[rel] = [t.replace("\r\n", "\n"), crlf]
    return OUT[rel][0]


def save(rel, s):
    OUT[rel][0] = s


def after_line(s, frag, new_lines):
    L = s.split("\n")
    hits = [i for i, l in enumerate(L) if frag in l]
    assert len(hits) == 1, (frag[:80], len(hits))
    L[hits[0] + 1:hits[0] + 1] = new_lines
    return "\n".join(L)


def before_line(s, frag, new_lines):
    L = s.split("\n")
    hits = [i for i, l in enumerate(L) if l.startswith(frag)]
    assert len(hits) == 1, (frag[:80], len(hits))
    L[hits[0]:hits[0]] = new_lines
    return "\n".join(L)


# ---------------- docs/97 ----------------
d = load("docs/97_SFX_Record.md")
d = after_line(d, "> 🔴 2026-12-10（tune5・docs/78 §5z-28）: Ric の判定 =「全ての音 OK」", [
    "> 🔴 2026-12-10（tune5 の続き・Ric 09:58〜10:12・docs/78 §5z-28）: **旧の音の差し替え 1 回目 = 22 場面を Ric の 28 本へ**（`xgear.CCSfxRep1 1` = 既定・0 = 前・2 = 無音 / ElevenLabs Sound Effects v3 の 20 本 + それを加工した 8 本）+ **新しい出来事 19「相手がこちらのコアを制圧している」**（取られる側のチームに相手の進み 10% ごと）・被弾は撃ってきた相手のロールで 5 本・可動橋の知らせは聞く人がコアの中なら別の 1 本（§8j）。Ric の手順どおり、口 2 で当て先の前の音が無音になる事を録音で確かめてから口 1。",
])
d = after_line(d, "| `xgear.CCSfxAmbCoreAltGapSec` | 3 | 0 |", [
    "| `xgear.CCSfxRep1` | 1 | 0 | 🔴 tune5 旧の音の差し替え 1 回目（§8j）: 1 = 新 / 0 = 前（新しい音も 19 も鳴らない）/ 2 = 無音（前も新も鳴らさない = 確かめ）。口 3 の時だけ |",
    "| `xgear.CCSfxRep1Cycle` | 0 | — | 試し: N 秒ごとに 口 0 → 2 → 1（同じランの中の比べ）|",
    "| `xgear.CCSfxCapWarnScope` | 1 | 0（鳴らさない）| 19 の範囲: 1 = こちらのコアから始まった相手の制圧（中立化の後も同じ棒が満ちるまで）/ 2 = 中立のコアを相手が取りかけている時も |",
    "| `xgear.CCSfxCapWarnRise` | 0.5 | 0（上げない）| 19 の段（相手の進み 10%）ごとに上げる高さ（半音・UE の音程の倍率 = 速さも一緒に上がる・9 段目で 4 半音）|",
    "| `xgear.CCSfxCapWarnGain` | 1 | — | 19 の音量の倍率（表の倍率 0.216 の上に掛ける）|",
    "| `xgear.CCSfxHitDefGap` | 0.35 | 0（見送らない）| ディフェンダーから受けた被弾の音 = 前のディフェンダーからの被弾の音からこの秒の内は鳴らさない（散弾 1 発 = 9 粒につき 1 回・Ric「単発のみ」）|",
    "| `xgear.CCSfxRepTest` | 0 | — | 試し: 当て先 31 個を本物の Play の道で 口 0 → 2 → 1（2.8 秒おき・録音の確かめ）|",
])
d = before_line(d, "## 9. やってはいけない事", [
    "## 8j. 🔴 tune5: 旧の音の差し替え 1 回目（Ric 2026-12-10 09:58〜10:12・docs/78 §5z-28）",
    "",
    "- **原本と許諾**: Ric の Downloads の `XGEAR_oldsfx_replace_v1.zip`（28 本）= 信用しない物としてスクラッチパッドの空のフォルダへ取り出し、`assets/audio/cc/voice/` へ写した（加工しない・上書きなし・70722d17）。"
    "**ElevenLabs Sound Effects v3（Ric の有料プランで作成 = 商用に使える）の 20 本**（名前に N）+ **名前に D が付く 8 本 = 採用済みの ElevenLabs の音を、ディレクターが逆再生・音程・切り出しで加工した物**。48 kHz / 16 bit / ステレオ・頭 −6 dBFS。声の台帳 106 行（`data/audio/cc_voice_manifest.json`）。",
    "  - 加工の 8 本の元（docs/78 §5z-28 の Ric の判定の字のまま）: 22 中立に戻した = N20-2 の逆再生 −5 半音 / 40 スコープを閉じる = R_AS_scope4 の逆再生 / 47 バリアを解く = R_DF_saber4 の逆再生 + −4 半音 / 31 見つかった = OP_Q_ping2 の −5 半音 / 61 橋が着く = DF_F_quake4 の −5 半音 / 62 橋の軋み = N60-2 から切り出した 1 本 / 59 低空 ↔ 高空 = R_OP_fly3 の音程を下げた物と上げた物。",
    "- **1 本の作り**: M 22（左右を足して 2 で割る）/ L 5（左右を足すと 1 dB より痩せる = core_taken −3.0・core_neutral −3.0・bridge_fall −1.5・hit_from_assault −1.4・bridge_creak −1.2 dB → 左の ch だけ）/ S 1（スコープを閉じる = 開く音と同じ耳元 2D・ステレオのまま）。",
    "- **倍率（初めの値）** = `tools/audio/xgear_oldsfx_gain.py`（前の音 = 口 3 で鳴っていた第 3 段の原本のいちばん大きい 0.3 秒の力に合わせる・2.0 で頭打ち）。🔴 頭打ちで前より小さい 4 本 = 取られた −3.9 dB・延長 −5.7 dB・倒された −0.7 dB・橋が倒れる −0.5 dB（上げる口 = `xgear.CCSfxP cap_lost.vol=1.5` など = 名前の表の音量の口は新しい音にも効く）。"
    "組 = 被弾 5 本（5 本の平均の力を前の被弾へ）と可動橋の知らせ 2 本（基本を前の知らせへ）は組で 1 つの倍率 = Ric が zip で聴いた本どうしの大きさの差を残す。19 = 前の音が無い = 制圧の刻みの前の力と同じ（差 0 dB）。",
    "- **鳴らす所・位置・誰に聞こえるか** = 名前の表のまま（Ric「表 1 の今の扱いのまま」）= 波だけ替える（`XGearCCSoundRep.cpp`・PlayNewNow のロール別の音の後・ElevenLabs の 6 本の前）。当て先 = 9 終盤の予告・11 延長・17 可動橋の知らせ・18 制圧の刻み・20 取った・21 取られた・22 中立に戻した・23 被弾・26 倒された・27 復帰・31 見つかった・34 奥の手・35 ブースト・36 使えない・37 面に当たった・40 スコープを閉じる・47 バリアを解く・59 低空 ↔ 高空・60 橋が倒れる・61 橋が着く・62 橋の軋み（番号 = `tools/look/beta/tune5/SFX_inventory.md` の表 1）。",
    "- **新しい出来事 19（相手がこちらのコアを制圧している）**: 規則の棒（`CoreProgress` = 中立化 4 秒 + 制圧 6 秒の 1 本・10% = 1 機で 1 秒）を手元で読み、こちらのコアから始まった相手の制圧（`CoreCapTeam` = 相手・始まった時の `CoreOwner` = こちら）の段 1〜9 で鳴らす（自機に付ける = 制圧の刻みと同じ所）。"
    "段ごとに 0.5 半音ずつ高く速く（9 段目 = 4 半音）。持ち主が替わった刻み（40% = 中立化 = 取られた音 + 声 Core lost）から 0.3 秒の内の段は見送る（重ねない）。網に新しく配る値は無い（前から全員に配っている棒を読むだけ）。",
    "- **被弾 = 撃ってきた相手のロール**（Ric の判定 10:10・10:12）: アサルト N23-1 / ディフェンダー N23-2（散弾 1 発につき 1 回 = `xgear.CCSfxHitDefGap` 0.35 秒）/ サポート N23-3 / ジャマー N23-4（分身の弾も = 分身の役は本体の写し）/ オペレーター N23op-2。"
    "🔴 網 = 持ち主だけの被弾の向きの知らせ `HitFrom` に撃った機体の役 1 バイト（`FromRole`）を足した（書くのは `ApplyDamage` の前からの同じ枝だけ・10 回/秒まで・役は全員に見える欄 = 敵に配らない値ではない・台帳の注）。前の連続被弾の口（`HitMerge`・`HitYield`・`HitFast`）はそのまま効く。",
    "- **可動橋の知らせ**（Ric「N17_bridgewarn1 はコア内での聞こえ方」）: 聞く人の機体（倒れている間はカメラ）がコアの中（盤面の表の core の点から zone_r 31 m の内 = 環境音の「コアの中」と同じ物差し）なら N17-1、外なら N17-4（片方だけ）。",
    "- **面に当たった・橋の軋み** = 1 本だけ = 鳴らすたびに音程 ±3% / ±4%（音の専用の乱数）。制圧の刻みの「1 段ごとに半音上げる」は前のまま。",
    "- **手順**（Ric「既定の音は無音にしてから差し替える」= §8g・§8h と同じ）: 止める口（Play の入口・口 2）を先に作り → 録音で無音を確かめ → 口 1 で波を替え、前の音が同時に鳴らない事を録音で確かめ → 口 0 で前の音へ戻る（新しい音・19 は鳴らない）。",
    "- **確かめ（録音 + ログ・ビルド t5_r1a）**: ① 試し `rep_test1`（`xgear.CCSfxRepTest 1` = 当て先 31 個 × 口 0 → 2 → 1・本物の Play の道・`tools/audio/xgear_rep_rec.py`）= **93 / 93 ✅**。口 2 = 31 個とも録音 −240 dBFS（完全に 0）・止めた行 1・口 1 = 前の音 0・新しい音 1・包絡の相関 0.91〜1.00・オクターブの帯の差 新 0.0〜0.1 dB / 前 4.2〜31.5 dB（表 = `tools/look/beta/tune5/rec/rep_test1.md`）。"
    "② 本物の場面 `rep_real1`（`tools/audio/xgear_rep_script.py --real` = 敵が 5 ロールで自機を撃つ・自機がコアを取る・敵がこちらのコアを取る・コアの中で橋を倒す × 口 2 → 1）= ✅。口 2 の区間 = 録音 −240 dBFS（当て先 24 回を止めた）/ 口 1 = 被弾 12 回が全部撃った相手のロールどおり（ディフェンダー = 散弾 2 発で 2 回）・19 = 段 1〜3・5〜9 の 8 回（段 4 は取られた音の刻みで見送り）・取られた 2・中立に戻した 2・取った 2・制圧の刻み 18・橋の知らせ = コアの中の 1 本・橋が倒れる 2・着く 2・軋み 35。",
    "  - 🔴 CC の物差しの誤り（直した）: 初めは録音と原本の波形そのままの相互相関で「新しい音か」を見た → 高い音の多い物ほど標本の細かいずれで 0.1〜0.4 まで落ちた（同じ窓の包絡の相関 0.99・帯の差 0.1 dB = 同じ音だった）→ 包絡 + オクターブの帯に替えた。",
    "- **資産の読み** = 世界の最初のフレームで 28 本を読む（11〜22 ms・`[CC-REP] 旧の音の差し替え 1 回目の資産を読んだ: 28 / 28`）。",
    "- **残した物**（この回で替えない・Ric の判定）: 13〜15 勝ち・負け・引き分けの効果音 = 今のまま（Ric が部屋で `xgear.CCSfxP win.vol=0,lose.vol=0,draw.vol=0` で無音にして聴いてから決める）/ 1〜5・29・30・43〜45・52・53・55・58・63・64 = Lumina のまま（後回し）。",
    "- **確かめていない**: 耳（RUNBOOK BP30〜BP34）・分身の弾でのジャマーの被弾の音（読み = 分身の役は本体の写し・場面で撃たせていない）・形 A での被弾のロール（HP の減りと HitFrom の届く順）・延長の本物の場面（試しの口だけ）。",
    "",
])
save("docs/97_SFX_Record.md", d)

# ---------------- RUNBOOK ----------------
r = load("RUNBOOK_Ric.md")
r = after_line(r, "| BP29 | 🔴 tune5: 敵のディフェンダー（bot）が E のドームを張った所に入る", [
    "| BP30 | 🔴 tune5 旧の音の差し替え 1 回目（docs/78 §5z-28・Ric の聴く順の 1）: 倒されて **復帰** → **コアを取る**（制圧の刻み → 取った）→ 敵がこちらのコアに入る（**取られそう** = 相手の進み 10% ごと・段ごとに少し速く高く → 40% で **取られた** → 100% でもう一度 取られた）→ 相手のコアを **中立に戻す** | 前の Lumina の音が 1 つも混ざらず、新しい音だけ（前へ戻す = `xgear.CCSfxRep1 0`・当て先を全部無音で聴く = `2`）。取られそうの上がり方 = `xgear.CCSfxCapWarnRise`（半音・既定 0.5）・大きさ = `xgear.CCSfxCapWarnGain` |",
    "| BP31 | 🔴 同（聴く順の 2）: bot の試合で **被弾をロールごとに**（アサルト・ディフェンダー・サポート・ジャマー〔分身の弾も〕・オペレーター）→ 自分の弾を壁に **当てる** → **ブースト** → **倒される** → 再使用中のキーを押す（**使えない**）→ **奥の手がたまる** | 撃ってきた相手で被弾の音が 5 通りに替わる・ディフェンダーの散弾は 1 発につき 1 回（`xgear.CCSfxHitDefGap`）・面に当たった音は鳴らすたびに少し高さが揺れる（±3%）|",
    "| BP32 | 🔴 同（聴く順の 3）: **終盤の予告**（4:40）→ （同点で終われば）**延長** → 終盤（5:00）の **可動橋の知らせ** を コアの外で 1 回・別の試合でコアの中で 1 回 → 橋が **倒れる** → **着く** → 倒れている間の **軋み** | 可動橋の知らせ = コアの中に居る時だけ「コアの中の聞こえ方」の 1 本（片方だけ）。軋みは鳴らすたびに高さが揺れる（±4%）。取られた・延長・倒された・橋が倒れるの 4 つは倍率の頭打ちで前より小さい（上げる = `xgear.CCSfxP cap_lost.vol=1.5` など）|",
    "| BP33 | 🔴 同（聴く順の 4）: アサルトの右クリックで **スコープを閉じる** → ディフェンダーの右クリックで **バリアを解く** → 敵のオペレーターの Q で **スキャンで見つかる** → オペレーターで建物に近づいて **低空 ↔ 高空** | スコープを閉じる音は開く音と同じ耳元・ほかは自機から |",
    "| BP34 | 🔴 同（Ric の文 = この回で替えない）: 勝ち・負け・引き分けの効果音を無音にして試合の終わりを聴く = `xgear.CCSfxP win.vol=0,lose.vol=0,draw.vol=0` | 終了の音（X2-3）と勝敗の声だけで足りるか（要るなら次の回で作る）|",
])
save("RUNBOOK_Ric.md", r)

# ---------------- SFX_inventory.md ----------------
s = load("tools/look/beta/tune5/SFX_inventory.md")
head, sep, tail = s.partition("## 表 2.")
assert sep
NEWROW = {
    9: ("`XGEAR_sfx_endgame_warn_N09_1`（前 = `endgame_warn`（CC3）= 口 0）", "ElevenLabs", None, "`xgear.CCSfxRep1`"),
    11: ("`XGEAR_sfx_overtime_N11_3`（前 = `overtime`）", "ElevenLabs", None, "`xgear.CCSfxRep1`"),
    17: ("`XGEAR_sfx_bridge_warn_N17_4`・聞く人の機体がコアの中 = `XGEAR_sfx_bridge_warn_in_core_N17_1`（片方だけ）（前 = `bridge`）", "ElevenLabs", None, "`xgear.CCSfxRep1`"),
    18: ("`XGEAR_sfx_cap_tick_N18_4`（1 段ごとに半音上げる仕組みはそのまま）（前 = `cap_tick`）", "ElevenLabs", None, "`xgear.CCSfxRep1`・`xgear.CCSfxCapTickRise`"),
    19: ("`XGEAR_sfx_core_capture_warn_N19_2`（新しく足した = 相手の進み 10% ごと・段ごとに 0.5 半音ずつ速く高く・取られた音の刻みは見送る）", "ElevenLabs", "取られる側のチーム", "`xgear.CCSfxRep1`・`xgear.CCSfxCapWarnScope`・`CapWarnRise`・`CapWarnGain`"),
    20: ("`XGEAR_sfx_core_taken_N20_2` + 声 `XGEAR_vo_core_secured_CoreSecured_2`（前 = `cap_taken`）", "ElevenLabs", None, "`xgear.CCSfxRep1`"),
    21: ("`XGEAR_sfx_core_lost_N21_1` + 声 `XGEAR_vo_core_lost_CoreLost_1`（前 = `cap_lost`）", "ElevenLabs", None, "`xgear.CCSfxRep1`"),
    22: ("`XGEAR_sfx_core_neutral_D22b`（前 = `cap_neutral`）", "ElevenLabs（加工 = N20-2 の逆再生 −5 半音）", None, "`xgear.CCSfxRep1`・`xgear.CCSfxCapNeutral`"),
    23: ("撃ってきた相手のロール = アサルト `XGEAR_sfx_hit_taken_from_assault_N23_1`・ディフェンダー `…_defender_N23_2`（散弾 1 発につき 1 回）・サポート `…_support_N23_3`・ジャマー `…_jammer_N23_4`（分身の弾も）・オペレーター `…_operator_N23op_2`（前 = `hit_taken` 版 3）", "ElevenLabs", None, "`xgear.CCSfxRep1`・`xgear.CCSfxHitDefGap`・`CCSfxHitMerge`・`HitYield`・`HitFast`"),
    26: ("`XGEAR_sfx_killed_N26_2`（前 = `killed`）", "ElevenLabs", None, "`xgear.CCSfxRep1`"),
    27: ("`XGEAR_sfx_respawn_N27_4`（前 = `respawn`）", "ElevenLabs", None, "`xgear.CCSfxRep1`"),
    31: ("`XGEAR_sfx_tracked_D31a`（前 = `tracked`）", "ElevenLabs（加工 = OP_Q_ping2 の −5 半音）", None, "`xgear.CCSfxRep1`"),
    34: ("`XGEAR_sfx_ult_ready_N34_3`（前 = `ult_ready`）", "ElevenLabs", None, "`xgear.CCSfxRep1`"),
    35: ("`XGEAR_sfx_boost_N35_1`（前 = `boost`）", "ElevenLabs", None, "`xgear.CCSfxRep1`・`xgear.CCSfxBoostGap`"),
    36: ("`XGEAR_sfx_deny_N36_4`（前 = `ui_deny`）", "ElevenLabs", None, "`xgear.CCSfxRep1`"),
    37: ("`XGEAR_sfx_hit_surface_N37_4`（1 本・鳴らすたびに音程 ±3%）（前 = `hit_surface` 版 3）", "ElevenLabs", None, "`xgear.CCSfxRep1`・`xgear.CCSfxSurfGap`"),
    40: ("`XGEAR_sfx_assault_RMB_scope_close_D40a`（耳元・開く音と対）（前 = `scope_out`）", "ElevenLabs（加工 = R_AS_scope4 の逆再生）", None, "`xgear.CCSfxRep1`"),
    47: ("`XGEAR_sfx_defender_RMB_barrier_off_D47a`（前 = `barrier_off`）", "ElevenLabs（加工 = R_DF_saber4 の逆再生 −4 半音）", None, "`xgear.CCSfxRep1`"),
    59: ("`XGEAR_sfx_fly_shift_down_D59`・`XGEAR_sfx_fly_shift_up_D59`（前 = `fly_shift_down`・`fly_shift_up`）", "ElevenLabs（加工 = R_OP_fly3 の音程を下げた / 上げた）", None, "`xgear.CCSfxRep1`・`xgear.CCSfxTune`"),
    60: ("`XGEAR_sfx_bridge_fall_N60_2`（前 = `bridge_fall`）", "ElevenLabs", None, "`xgear.CCSfxRep1`"),
    61: ("`XGEAR_sfx_bridge_land_D61a`（前 = `bridge_land`）", "ElevenLabs（加工 = DF_F_quake4 の −5 半音）", None, "`xgear.CCSfxRep1`"),
    62: ("`XGEAR_sfx_bridge_creak_D62_1`（1 本・鳴らすたびに音程 ±4%）（前 = `bridge_creak` 版 3）", "ElevenLabs（加工 = N60-2 から切り出した 1 本）", None, "`xgear.CCSfxRep1`"),
}
L = head.split("\n")
done = []
for i, l in enumerate(L):
    for n, (fn, src, who, kuchi) in NEWROW.items():
        if l.startswith("| %d | " % n):
            c = l.split("|")
            assert len(c) == 11, (n, len(c))
            c[3] = " %s " % fn
            c[4] = " %s " % src
            if who:
                c[5] = " %s " % who
            c[7] = " **済（1 回目）** "
            c[8] = " %s " % kuchi
            c[9] = " —（1 回目 = Ric 2026-12-10 09:58〜10:12 の採用・docs/97 §8j）"
            L[i] = "|".join(c)
            done.append(n)
assert sorted(done) == sorted(NEWROW), (sorted(done), sorted(NEWROW))
head = "\n".join(L)
head = head.replace("- 鳴りうる音 = **67 行（場面ごと）= 済 26・未 41**。",
                    "- 🔴 **1 回目の差し替え（Ric 2026-12-10 09:58〜10:12・docs/78 §5z-28・docs/97 §8j）= 22 行を済にした → 済 48・未 19**（未 = 1〜5・13〜15・29・30・43〜45・52・53・55・58・63・64）。口 = `xgear.CCSfxRep1`（1 新・0 前・2 無音）。下の「済・未」は 1 回目の後の値（ファイル名の欄の「前 =」は口 0 で鳴る前の音）。\n- 鳴りうる音 = **67 行（場面ごと）= 済 26・未 41**（段 1 の時の数）。", 1)
assert "済 48・未 19" in head
s = head + sep + tail
s = after_line(s, "| 13 | 前の合成（コードの 33 音", [
    "| 14 | 🔴 1 回目の差し替えで替えた前の音 22（`endgame_warn`・`overtime`・`bridge`・`cap_tick`・`cap_taken`・`cap_lost`・`cap_neutral`・`hit_taken`（版 3）・`killed`・`respawn`・`tracked`・`ult_ready`・`boost`・`ui_deny`・`hit_surface`（版 3）・`scope_out`・`barrier_off`・`fly_shift_down`・`fly_shift_up`・`bridge_fall`・`bridge_land`・`bridge_creak`（版 3））| Lumina（CC3）| 1 回目の差し替え（docs/78 §5z-28）で波を替えた（鳴らす所は前のまま）| `xgear.CCSfxRep1 0` |",
])
save("tools/look/beta/tune5/SFX_inventory.md", s)

# ---------------- 声の README ----------------
v = load("assets/audio/cc/voice/README.md")
v = v.rstrip("\n") + "\n" + "- 🔴 旧の音の差し替え 1 回目 28 本（Ric 2026-12-10 09:58〜10:12・docs/78 §5z-28・docs/97 §8j）: ElevenLabs Sound Effects v3 = Ric の有料プランで作成 = 商用に使える 20 本（名前に N）+ 名前に D が付く 8 本 = 採用済みの ElevenLabs の音をディレクターが逆再生・音程・切り出しで加工した物・48 kHz / 16 bit / ステレオ・頭 −6 dBFS。Ric の Downloads の `XGEAR_oldsfx_replace_v1.zip` の中身を加工せずに写した（上書きなし）。番号（N27・D22b など）= `tools/look/beta/tune5/SFX_inventory.md` の表 1 の番号。取り込みの 1 本の作り = M 22・L 5・S 1（表 `data/audio/cc_voice_manifest.json` の mono）。\n"
save("assets/audio/cc/voice/README.md", v)

# ---------------- STATE ----------------
t = load("tools/look/beta/tune5/STATE.md")
t = t.rstrip("\n") + "\n\n" + "\n".join([
    "## [T5-5] 旧の音の差し替え 1 回目（docs/78 §5z-28 の Ric 2026-12-10 09:58〜10:12・ビルド t5_r1a → t5_r1b）",
    "",
    "- 🔴 2 回目の停電（報告 09:15 の後・PC の起動 10:16:55）: 確かめ = ロック 0・fsck の誤り 0（dangling 7）・HEAD = 遠く（e4a27377）・未コミット 0・UE 0・runlock の印なし・content の書きかけ 0。会話の記録に 10:09:30 の会話の要約の行だけがあり Ric の文が無かった = Ric に貼り直してもらった。Downloads の zip は Ric が落とし直した（28 本 = CRC OK）。",
    "- docs/78 §5z-28 の追記（Ric が置いた）をそのままコミット（9aaa112f）。",
    "- 受け入れ（70722d17）: zip = 信用しない物としてスクラッチパッドの空のフォルダへ取り出し → 28 本を `assets/audio/cc/voice/` へ（加工なし・上書きなし）・声の台帳 106 行（1 本の作り M 22・L 5・S 1）。content 31 = 新しく 28・入れ直し 0（t5_r1c）。",
    "- 実装（55bac75f・ビルド t5_r1a = エラー 0・注意 0）: `XGearCCSoundRep.cpp`（当て先 22 の波を替える・19 = 相手がこちらのコアを制圧している・被弾 = 撃った相手のロール・可動橋の知らせ = コアの中で別の 1 本・面に当たった ±3%・軋み ±4%）+ つなぎ込み `patches/r1a.py` + 網 = `HitFrom.FromRole`（1 バイト・持ち主だけ）+ 倍率 `tools/audio/xgear_oldsfx_gain.py`。口 = `xgear.CCSfxRep1` 1 / 0 / 2。UE の型は足していない（C-381）。網の道具 ✅・陰性対照 42/42。",
    "- 録音の確かめ（t5_r1a）: 試し `rep_test1` = 93 / 93 ✅（口 2 = 31 個とも −240 dBFS）/ 本物の場面 `rep_real1` = ✅（口 2 = −240 dBFS・被弾 12 回が全部ロールどおり・19 = 8 回 + 段 4 を見送り・橋の知らせ = コアの中）。🔴 CC の物差しの誤り = 波形そのままの相関 → 包絡 + オクターブの帯（docs/97 §8j）。",
    "- r1b（ビルド t5_r1b）: TickRep 自身の重さの計器（[CC-REP] の 30 秒の行の末尾）。形 A の役の道具 ④ に [CC-REP*] の行（前の証拠 fa_role_mis・fa_role_warn2 = 正しい引数で ✅ 5/5）。",
    "- 網の監査（読むだけ・Opus）を起こした → 返りを待ってから閉じのゲート（入口・導線・形 A・チームの撃破・同じ種 8 本・出荷・盤面 B・盤面 A・網の道具）。",
    "",
])
save("tools/look/beta/tune5/STATE.md", t)

for rel, (txt, crlf) in OUT.items():
    io.open(os.path.join(REPO, rel), "w", encoding="utf-8", newline="").write(txt.replace("\n", "\r\n") if crlf else txt)
print("written", sorted(OUT))
