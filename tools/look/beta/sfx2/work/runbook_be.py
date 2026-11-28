# -*- coding: utf-8 -*-
import io
import json

REPO = "C:/Users/佐藤　陸/prismfall/prismfall/"
D = json.load(open(REPO + "data/audio/cc_sfx_specs2.json", encoding="utf-8"))
by = {s["name"]: s for s in D["sounds"]}
HEAR = {
    "hit_taken": "胴に来る重い衝撃か・撃たれ続けてもうるさくないか・埋もれないか",
    "killed": "とどめの割れ → 低く沈む。頭の一打が強すぎないか",
    "impact": "床を走る重い衝撃。頭が荒れて（歪んで）聞こえないか",
    "anchor_field": "重い鉄の格子が落ちる。インパクトと取り違えないか",
    "ray_warn": "力が溜まって上がっていく = 落ちる時刻が読めるか",
    "ray_land": "落雷の割れ + 光の一打。インパクトと取り違えないか",
    "mirage": "本体が消える低い沈み + 6 つの澄んだ鳴り",
    "recovery_field": "温かく包む。低い胴が長すぎないか",
    "shot_assault": "🔴 いちばん多く聞く音。「ドッ」と低く太いか・電気のざらつきが在るか・5 分撃って疲れないか",
    "shot_spin_assault": "撃ち始めの溜めの唸り。1 発目を覆わないか（弾は遅れない）",
    "shot_tail_assault": "撃ち終わりの放電の尾。撃ち直した時に邪魔にならないか",
    "shot_defender": "いちばん重い砲か・機体の胴の鳴りが在るか",
    "shot_support": "アサルトより軽く明るい・澄んだ光の粒",
    "shot_spin_support": "サポートの溜めの唸り（アサルトより軽い）",
    "shot_tail_support": "サポートの放電の尾（澄んだ余韻）",
    "shot_operator": "重く締まった一撃 + 金属の鳴り",
    "shot_jammer": "いちばん軽く鋭い・電気の弾け",
    "decoy_shot": "ジャマーの弾と同じ系統でさらに細い",
    "hit_dealt": "発砲より重い衝撃 + 機体の金属。連射で濁らないか",
    "hit_surface": "🔴 新しい音。石と結晶に当たる衝撃。多すぎ・うるさくないか（外した弾ごとに鳴る・0.125 秒に 1 回まで）",
    "kill": "砕ける結晶 + 低い割れ",
}


def row(i, n):
    s = by[n]
    return "| %d | `%s` | %s | %s | %s |" % (i, n, s["label"], "有り" if s.get("stage1") else "無い（第 2 段で初めて鳴る）", HEAR.get(n, "低い胴が足されたか・役の技として聞き分けられるか"))


L = []
L.append("## BE 群 — 音の第 2 段 = 質の向上・重い低音の機体感（docs/78 §5z-4・Ric 2026-11-28）**未判定（Fable 5.2 → 続き Opus 5.5 / 2026-11-28）**")
L.append("")
L.append("報告 = `tools/look/beta/REPORT_beta_sfx2.md`・引き継ぎ = `tools/look/beta/sfx2/HANDOFF_sfx2.md`。🔴 合否は Ric の耳。作り直したのは戦いの芯の 37 個だけ（主射撃・着弾・被弾・撃破・スキルと右クリックの発動・奥の手）。橋・拠点・環境・HUD は第 1 段のまま。VFX は仮のまま。")
L.append("")
L.append("**口（どれが鳴るか）**: `xgear.CCSfxSet` = **2 = 第 2 段（既定）** / 1 = 第 1 段 / 0 = その前の合成音。口を変えた直後から、次に鳴る音が切り替わる。")
L.append("")
L.append("🔴 **聴き比べ（確認部屋でも本試合でも）= `xgear.CCSoundAB 5` を入れた直後に鳴るのは「第 1 段の音」→ 約 1 秒おいて「第 2 段の音」**（画面の左上に「▶ 第 1 段」「▶ 第 2 段（版 a）」と名前が出る）。1 組ずつ止まる = **PageDown 次・PageUp 前・End もう一度・Home 最初**。")
L.append("- `xgear.CCSoundAB 3` = 同じ順を止まらずに 37 組つづけて（約 90 秒）。`xgear.CCSoundAB 4` = 主射撃 5・当てた・被弾の「録りの違う版 a → b → c」（第 2 段だけ）。`xgear.CCSoundAB 0` = 切（試合の音に戻る）。")
L.append("- 第 2 段で初めて鳴る 5 個（面に当たった・溜めの唸り 2・放電の尾 2）は「第 1 段 = 無し」と出て、第 2 段だけ鳴る。")
L.append("- 前の聴き比べ（`xgear.CCSoundAB 1`・`2` = その前の合成音 → 第 1 段・74 個）は前のまま。")
L.append("")
L.append("エクスプローラーで聴く = `assets/audio/cc/listen/stage2/`（番号 = 下の順・`_1_stage1` = 第 1 段 → `_2_stage2` = 第 2 段 → `_3_stage2_b`・`_4_stage2_c` = 版・`_9_train_*` = 役の速さで 3 秒の連射・大きさは試合と同じ = 設定の既定の音量 0.8）。作り直す = `py -3 -X utf8 tools/audio/xgear_sfx_listen2.py`。")
L.append("")
L.append("試合の中の口（第 2 段で足した物）: 溜めの唸りの間 `xgear.CCSfxSpinGap 0.6`（前の弾からこの秒あいたら鳴る）・放電の尾 `xgear.CCSfxTailK 1.6`・面に当たった音の間 `xgear.CCSfxSurfGap 0.125`・この 3 つを切る `xgear.CCSfxNewEv 0`・大事な音で ほかを下げる量（第 2 段の口だけ）`xgear.CCSfxDuck2 0.35`（0.4 = 第 1 段と同じ）。")
L.append("")
L.append("| ID | 見る物 | どう見るか | 何を感じればよいか |")
L.append("|---|---|---|---|")
L.append("| BE1 | 「おもちゃ」が消えたか（主射撃 5 と着弾）| `xgear.CCSoundAB 5` で 9〜20 → 本試合でアサルトを 5 分 | 発砲が「ドッ」と低く太いか・光の弾でも重い兵器に聞こえるか・着弾が発砲より重いか。まだ軽い・電子音っぽい音があれば名前で |")
L.append("| BE2 | 聞き疲れ・濁り | 本試合 1 本（8 分）をヘッドホンと小さなスピーカーの両方で | 連射で低音がこもらないか・1 発ずつの山が聞こえるか・うるさくないか（8 分で主射撃 約 1,000 回・面に当たった 約 300 回）|")
L.append("| BE3 | 大事な音（1〜8）| `xgear.CCSoundAB 5` で 1〜8 → 本試合 | 撃たれた・倒された・敵の奥の手が、重くした射撃の中でも聞こえるか。奥の手の頭（インパクト）が荒れて聞こえないか（数 = 報告）|")
L.append("| BE4 | 役の聞き分け | `xgear.CCSoundAB 5` で 9・12・13・16・17 を続けて | ディフェンダーがいちばん重い・ジャマーがいちばん軽く鋭い・全部が同じ音になっていないか。ディフェンダーとオペレーターが似すぎていないか |")
L.append("| BE5 | 連射の始めと終わり | 本試合でアサルトかサポート: 撃つ → 1 秒休む → 撃つ | 撃ち始めの唸りと撃ち終わりの尾が「重い兵器」に効いているか・邪魔か（切る = `xgear.CCSfxNewEv 0`）。弾が遅れて出る感じがしないか（遅らせていない）|")
L.append("| BE6 | スキル・右クリック・版 | `xgear.CCSoundAB 5` で 22〜37 / `xgear.CCSoundAB 4` | 技に機体の低い胴が足されたか・技どうしを取り違えないか / 版 a・b・c が「同じ音の違う録り」に聞こえるか |")
L.append("| BE7 | 第 1 段へ戻したい音 | `xgear.CCSfxSet 1` ↔ `2` で同じ場面 | 第 1 段の方がよい音があれば名前で（設計に候補 A・B・C を残してある = 別の候補へも替えられる）|")
L.append("")
L.append("聴く順（影響度の高い音から = `xgear.CCSoundAB 3`・`5` と聴く用のフォルダと同じ）:")
L.append("")
L.append("| 順 | 名前 | 日本語の名 | 第 1 段の音 | 聴く所 |")
L.append("|---:|---|---|---|---|")
for i, n in enumerate(D["listen_first"], 1):
    L.append(row(i, n))
L.append("")
txt = "\n".join(L) + "\n"
p = REPO + "RUNBOOK_Ric.md"
s = io.open(p, encoding="utf-8", newline="").read()
crlf = "\r\n" in s
t = s.replace("\r\n", "\n")
if "## BE 群 — 音の第 2 段" in t:
    a = t.index("## BE 群 — 音の第 2 段")
    b = t.index("\n## ", a + 5) + 1
    t = t[:a] + txt + t[b:]
else:
    a = t.index("## BC 群 — 試合の空の流れ")
    t = t[:a] + txt + "\n" + t[a:]
if crlf:
    t = t.replace("\n", "\r\n")
io.open(p, "w", encoding="utf-8", newline="").write(t)
print("ok", len(txt))
