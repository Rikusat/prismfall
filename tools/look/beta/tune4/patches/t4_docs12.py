# -*- coding: utf-8 -*-
# docs/59 C-382（tune4 の 2 つ目の追記 = ロール別の銃声とスキルの音の持ち越し）。1 回だけ当てる台本
import io

p = "docs/59_Candidate_Ledger.md"
s = io.open(p, encoding="utf-8", newline="").read()
nl = "\r\n" if "\r\n" in s else "\n"
if not s.endswith(nl):
    s += nl
assert "### C-382" not in s
s += nl + ("### C-382 [音・網・持ち越し = tune4 の 2 つ目の追記・2026-12-09] ロール別の銃声とスキルの音（docs/78 §5z-26 予定・docs/97 §8g・監査 tune4_f〜h）で確かめていない物・残した枝: "
           "① 耳での確かめ全部（CC は聞けない = 録音の区間・ログ・比まで）。倍率は前の音のいちばん大きい 0.3 秒の力に合わせた初めの値 = Ric の耳で決める（RUNBOOK BP12〜BP20）/ "
           "② 🔴 **透明の間の音を敵に聞かせるか**（今 = (A) 見通しの内・15 m・−12 dB / (B) 4 m = 地図と bot の目にそろえる / (C) 敵には鳴らさない）= Ric の判定待ち。P5 で透明の間の位置を敵に配らなくすると手元では作れない = この判定は P5 の形も決める（監査 f の材料）/ "
           "③ 音のスレッドの重さ（ドローンの向きの部品 = Panner + StereoDelay・1 つに 1 組）は未測定・ゲームスレッドの 1.37 ms の 1 フレーム（部品を作らず枠も 0）は名指していない / "
           "④ 1 発ごとの揺らし（高さ ±2%・大きさ ±1 dB）はアサルトの射撃だけ（Ric の文のとおり）= ほかの役の連射は同じ波の繰り返し / "
           "⑤ ジャマーの鍵の字 = 技の中身で当てた（コードの Q = 分身・E = パルス）・字どおり = `xgear.CCRoleJamSwap 1` / "
           "⑥ PopDecoy の計器の累計（`[CC-ROLE-NET]`）はプロセスの間ずっと・bot の分も入る = 比べる道具は行ごとの差で読む（`tools/net/xgear_role_net_check.py`）/ "
           "⑦ 見通しの無い割れの陰性対照は 1 台のラン（撮るリグ `popdecoy`）だけ = 形 A の bot の試合では起きなかった / "
           "⑧ 敵のドローンの見通しの門は WorldStatic の線だけ（結晶の壁など WorldDynamic の物は見通しを塞がない扱い）/ "
           "⑨ 試しの口を 2 つ足した（`xgear.CCVfxDo popdecoy`・`xgear.CCRigDroneHuman`・どちらも出荷の版に無い）。" + nl)
io.open(p, "w", encoding="utf-8", newline="").write(s)
print("docs59 ok")
