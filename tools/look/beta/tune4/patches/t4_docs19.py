# -*- coding: utf-8 -*-
# 監査 j（tools/look/cc_final/net_audit_tune4_j.md・通す）の文: L-j1（記録の言い過ぎ）・L-j4（数の細部）・L-j3 の直しの記録（ビルド t4_3d）・判断できない 3（証拠の置き場）・RUNBOOK BP24。
# 1 回だけ当てる台本（最後に書けたかを数える）
import io


def rd(p):
    return io.open(p, encoding="utf-8", newline="").read()


def wr(p, s):
    io.open(p, "w", encoding="utf-8", newline="").write(s)


def rep1(s, a, b):
    assert s.count(a) == 1, (s.count(a), a[:60])
    return s.replace(a, b)


# ---- docs/97 ----
p = "docs/97_SFX_Record.md"
s = rd(p)
nl = "\r\n" if "\r\n" in s else "\n"
s = rep1(s, "= 大きい側へは誤らせない: 透明の入りから F の秒（表の 6 秒）+ 0.3 秒を過ぎても透明なら右クリックへ倒す（監査 i D-i1 = F の切れ目に右クリックを押したままだと旗が 0 にならず、F の大きさで鳴り続けた）。",
         "= 大きい側への誤りは、透明の入りから F の秒 + 0.3 秒まで（F の後に続く右クリックの頭の 0.3 秒・湧きを F と誤った時）: その秒を過ぎても透明なら右クリックへ倒す"
         "（監査 i D-i1 = F の切れ目に右クリックを押したままだと旗が 0 にならず、F の大きさで鳴り続けた）。F の秒 = 表の 6 秒とサーバーの数の口（`xgear.CC5tP MirageSec=`）の短い方"
         "（監査 j L-j1・手元の口では短くしかできない = 1 台とリッスンの親は口の値に合う・離れたクライアントで口を入れていない時は、サーバーで F を短くした分だけ長い）。")
s = rep1(s, "・30 秒の行が 30・60 秒で抜けた）→ 世界の始めに消す", "・30 秒の行が 0・30・60 秒の 3 本とも抜けた〔世界 2 の最初の行が t=90〕）→ 世界の始めに消す")
s = rep1(s, "消す前の値を証人の行 `[CC-ROLE] 世界の始めに前の世界の時刻を消した` に出す）。",
         "消す前の値を証人の行 `[CC-ROLE] 世界の始めに前の世界の時刻を消した` に出す）。"
         "🔴 網の監査 j（`tools/look/cc_final/net_audit_tune4_j.md`・通す）の L-j3（網の外・前から在った・ビルド t4_3d）: 音の本体にも同じ形の残りがあった"
         "（大事な音の下げの窓・近い奥の手〔同じ原因の被弾〕・放電の尾・音ごとの最後の時刻・世界の出来事の 30 秒の行）= 2 試合目・2 回目の確認部屋で、被弾の音が鳴らない・大事な音の下げ（× 0.35）が前の世界の窓の終わりまで戻らない・各音の最初の 1 発が × 0.6"
         "（台本 `scripts/role_Lj3.txt` = 世界 1 で自分の F と近い敵の F → 開き直す → 世界 2 で被弾・自分の F を 2 回・試合の終わりの数の行。直す前 `role_Lj3pre` = 世界 2 の被弾の音 0〔同じ原因 10〕・下げ 3 回〔2 回目の F は下げたまま〕・最初の F × 0.6"
         " / 直した後 `role_Lj3post` = 被弾の音 10・下げ 5 回〔毎回 0.5 秒で戻した〕・最初の F 1.349）→ SetSink で消す + 証人の行 `[CC-SOUND] 世界の始めに前の世界の時刻を消した` + 下げた・戻した時の行（`xgear.CCSoundLog 1` の時）。"
         "L-j1 の物差しの確かめ: 既定 = 6.30 秒で倒れた（`role_Di1d`）/ `xgear.CC5tP MirageSec=5` = F 5.0 秒・5.30 秒で倒れ、F だけの時は倒れない（`role_Di1m5`）。録音の表の写し = `tools/look/beta/tune4/rec_tables_rmb.md`。")
s = rep1(s, nl + "14. 重さの A-B-A は順を逆にした 2 本で読む",
         nl + "15. **世界の時刻を静的な値に持つと、世界が替わった後に前の値で判断する**（世界の時計は世界ごとに 0 から・CC のランは 1 プロセス 1 世界なので出ない）= tune4 監査 i L-i1・j L-j3 → 世界の始め（`SetSink`・`ResetRole`・`ResetWorld`）で消し、消す前の値を証人の行に出す。確かめは同じ地図を `open` で開き直す台本（`tools/look/beta/tune4/scripts/role_Li1.txt`・`role_Lj3.txt`）。"
         + nl + "14. 重さの A-B-A は順を逆にした 2 本で読む")
wr(p, s)

# ---- docs/86 §6 ----
p = "docs/86_CC_Network_Design.md"
s = rd(p)
s = rep1(s, "見分けを誤った時・ミラージュの後に続く透明は右クリックの値で鳴らす（透明の入りから F の秒 + 0.3 秒で右クリックへ倒す = 監査 i D-i1）。",
         "見分けを誤った時・ミラージュの後に続く透明は、透明の入りから F の秒 + 0.3 秒を過ぎたら右クリックの値で鳴らす（それまでは F の値 = 大きい側への誤りはこの秒まで・F の秒 = 表の 6 秒とサーバーの数の口の短い方 = 監査 i D-i1・j L-j1）。")
wr(p, s)

# ---- docs/59 C-383 ----
p = "docs/59_Candidate_Ledger.md"
s = rd(p)
s = rep1(s, "本物の導線のゲートではミラージュの音 0 回）/ ",
         "本物の導線のゲートではミラージュの音 0 回 = `C:/xgear_tools/board/gate_entry_t4_fin3/flow.log` の `[CC-SOUND-WORLD] t=… 鳴らした … ミラージュ 0`・5 つの世界）/ ")
s = rep1(s, "閉じの形 A のログで見る（監査 i の判断できない 2）。",
         "閉じの形 A のログで見る（監査 i の判断できない 2）/ "
         "⑧ 形 A の D-i1 は台本で起こせない（`xgear.CCVfxDo` はサーバーの GameMode の口 = クライアントでは働かない・台本の口は手元だけ）= bot のジャマーが F の切れ目で右クリックを押したままの時だけ・組は試合の秒・チーム・ロールで作る（監査 j の判断できない 1）/ "
         "⑨ 監査 j L-j3（音の本体の世界をまたぐ時刻 = 2 試合目の被弾の音・大事な音の下げ）は直した（t4_3d・docs/97 §8h）。")
wr(p, s)

# ---- RUNBOOK BP24 ----
p = "RUNBOOK_Ric.md"
s = rd(p)
s = rep1(s, "敵の側で聴く = 見えていて 8 m の内だけ、とても小さく（F の透明は 15 m）|",
         "敵の側で聴く = 見えていて 8 m の内だけ、とても小さく（F の透明は 15 m）。F の後も右クリックを押し続けると、6 秒の少し後に右クリックの音へ替わる |")
wr(p, s)

# ---- 書いた後に数える ----
c97 = io.open("docs/97_SFX_Record.md", encoding="utf-8").read()
c86 = io.open("docs/86_CC_Network_Design.md", encoding="utf-8").read()
c59 = io.open("docs/59_Candidate_Ledger.md", encoding="utf-8").read()
crb = io.open("RUNBOOK_Ric.md", encoding="utf-8").read()
checks = [("docs/97 L-j1", "大きい側への誤りは、透明の入りから F の秒 + 0.3 秒まで" in c97 and "大きい側へは誤らせない" not in c97),
          ("docs/97 L-j4", "0・30・60 秒の 3 本とも抜けた" in c97), ("docs/97 L-j3", "role_Lj3post" in c97), ("docs/97 §8 15", "15. **世界の時刻を静的な値に持つと" in c97),
          ("docs/86 L-j1", "大きい側への誤りはこの秒まで" in c86), ("docs/59 ⑧⑨", "⑧ 形 A の D-i1 は台本で起こせない" in c59 and "⑨ 監査 j L-j3" in c59),
          ("docs/59 置き場", "gate_entry_t4_fin3/flow.log" in c59), ("RUNBOOK BP24", "6 秒の少し後に右クリックの音へ替わる" in crb)]
for nm, ok in checks:
    print(("✅ " if ok else "🔴 ") + nm)
assert all(ok for _n, ok in checks)
