# -*- coding: utf-8 -*-
# docs/78 §5z-29 の文（ゲートに依らない分）: docs/59 C-386（フリーズ・電源断 = 持ち越し）・C-387（ジャマーの射撃の音 = 再現せず）・RUNBOOK BP35〜BP37
import io
import os

REPO = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..", "..", ".."))
OUT = {}


def load(rel):
    if rel not in OUT:
        t = io.open(os.path.join(REPO, rel), encoding="utf-8", newline="").read()
        OUT[rel] = [t.replace("\r\n", "\n"), "\r\n" in t]
    return OUT[rel][0]


def after_line(rel, start, new_lines):
    s = load(rel)
    L = s.split("\n")
    hits = [i for i, l in enumerate(L) if l.startswith(start)]
    assert len(hits) == 1, (rel, start, len(hits))
    L[hits[0] + 1:hits[0] + 1] = new_lines
    OUT[rel][0] = "\n".join(L)


after_line("docs/59_Candidate_Ledger.md", "### C-385 [音・網・持ち越し = tune5 の続き・2026-12-10]", [
    "",
    "### C-386 [PC・持ち越し = 2026-12-10] 🔴 **実走中の PC ごとのフリーズ（14:04）と、朝の電源断 2 回**（docs/78 §5z-29・跡 = `tools/look/beta/tune5/freeze/STAGE1_traces.md`・`STAGE3_read.md`）: "
    "**分けて書く** = ① 朝の 2 回（08:38・10:09 より後）= 家のブレーカー（同じ回路で暖房 = Ric の答え）= 原因は分かっている（PC の使う電力を下げる側の手 = 試合の外の fps の上限を入れた・段 2）/ "
    "② フリーズ（14:04:28〜34・同じ起動の 2 つ目の試合の 61 秒）= **原因は未確定**。跡 = Windows は Kernel-Power 41 だけ（青い画面・WHEA・画面のドライバのリセット・ディスクの誤り・dump = 0 件）・UE は普通の 81 fps から 6 秒で止まった（最後の行 = Audio Buffer Underrun）・裏で Adobe の更新（MSI）が 14:03:01 まで動いていた・同じ道筋の 2 回目の実走（14:33〜14:44・記録つき）は再現せず。"
    "候補の順（推測）= (1) PC の側の電源・ハード（Kernel-Power 41 が 30 日で 8 回）/ (2) 裏の更新 + メモリの圧（物理メモリの余裕 約 2.2 GB）+ HDD（D:）のページファイル（何もしていない時でも 1 回 0.36〜0.42 秒 掛かる事がある）/ (3) 画面のドライバ・USB の仮の画面 / (4) ゲームの側（今の証拠では支持されない = メモリもログの数も試合をまたいで増え続けない）/ (5) 熱（GPU 最高 69 ℃・CPU は取れない）。"
    "**次に止まった時に見る物**: 裏の記録（`tools/diag/xgear_freeze_mon.py` → `C:/xgear_tools/monitor/<日時>/mon.csv` の最後の数十秒 = late_ms・wr_ms が伸びたか〔PC 全体・C: の詰まり〕/ pages_in・pages_out・D_lat_ms〔ページング〕/ free_phys_mb / gpu_temp・gpu_power / ue_log_age）→ `py -3 -X utf8 tools/diag/xgear_freeze_read.py <フォルダ> --win \"名前=HH:MM:SS-HH:MM:SS\"`。"
    "Ric = 止まったら 2〜3 分待つ・NumLock のランプとディスクのランプを見る。🔴 CC のゲートの間も記録を回す（重さ 0.2〜0.4%）。違う条件（未測定）= PC の起動からの時間（フリーズの時 約 3 時間 47 分）・タイトルで待った時間（10 分）・裏の更新。",
    "",
    "### C-387 [音・持ち越し = 2026-12-10] 🔴 **ジャマーの射撃の音が Ric の実走で聞こえない**（docs/78 §5z-29・Ric = 誰にも撃たれていない時も、いつも聞こえなかった・アサルトは聞こえた）: "
    "CC のランでは再現していない = 録音 4 本（`tools/look/beta/tune5/rec/shot_shot1.md` = 5 ロールの射撃・`shot_flow2.md` = 製品の導線の本物の試合・`roletest1.md` = ロール別の音 44 本・透明を押したまま）で、ジャマーの射撃は出口に出ている（1 発の頭 −14.5〜−18.5 dBFS = サポートと同じ帯・原本との帯の差 1.9〜5.3 dB・差し替え 1 回目の口の前後で同じ・分身を出した時も）。"
    "大きさ（倍率を掛けた後）= 150 Hz から上 −30.7 dB（アサルト −31.3・サポート −30.5）= 小さくはない。Ric のログ = shot_jammer 58 回が鳴らす枝を通った（出口は未確認）。"
    "残る違い = Ric の保存した設定（音量 効果 0.30・CC のランは 0.80）と Ric の再生の側だけ。"
    "**次の手** = ① Ric が録音の切り出し（`C:/xgear_tools/tune5/listen/jammer_assault_jammer_ricvol.wav` = ジャマー → アサルト → ジャマー・Ric の音量に合わせた物）を聴く → 聞こえる = Ric の実走だけの不具合 → ② 起動の行に `--exec-extra \"xgear.CCSoundLog 1, xgear.CCSfxRec 120\"` を足して、Ric の実走の出口の音と 1 発ごとの行を録る / 聞こえない = 音そのもの（Ric の耳で大きさか音を決める・試す口 = `xgear.CCSfxP shot_jammer.vol=<倍率>`）。倍率などの直しは、再現するまで入れない。"
    "🔴 CC の誤り（消した読み 2 つ）: 「大事な音で下げられて埋もれる」（Ric の答えで消えた）・「力が 31 Hz の帯に寄っている」（測り直すと 150 Hz から上はアサルトと同じ）。",
])

after_line("RUNBOOK_Ric.md", "| BP34 | ", [
    "| BP35 | 🔴 docs/78 §5z-29 段 2: タイトル・試合の用意・設定・ロール選択・リザルト | この画面の間だけ fps の上限 60（前 = 約 660 fps で回りっぱなし）。マウスの動きやボタンの反応が鈍く感じないか。試合に入ると上限は外れる（前のまま）。値 = `xgear.CCMenuFps 120` など・前の作り = `xgear.CCMenuFps 0` |",
    "| BP36 | 🔴 docs/78 §5z-29 段 1: ジャマーで試合 → 撃つ | 射撃の音が聞こえるか（CC の録音では出ている = 再現せず）。先に `C:/xgear_tools/tune5/listen/jammer_assault_jammer_ricvol.wav`（ジャマー → アサルト → ジャマー）を聴いて、聞こえるかを教えてほしい。試す口 = `xgear.CCSfxP shot_jammer.vol=3` |",
    "| BP37 | 🔴 次に PC が止まった時 | 2〜3 分待つ・NumLock のランプが切り替わるか・ディスクのランプが点きっぱなしか → CC に伝える（CC は `C:/xgear_tools/monitor/` の記録の最後の数十秒を読む = docs/59 C-386）|",
])

for rel, (txt, crlf) in OUT.items():
    io.open(os.path.join(REPO, rel), "w", encoding="utf-8", newline="").write(txt.replace("\n", "\r\n") if crlf else txt)
print("written", sorted(OUT))
