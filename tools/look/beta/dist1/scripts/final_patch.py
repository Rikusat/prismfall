# DIST1: 監査の最後の読み直し（net_audit_dist1c）と、遅れ 0 の閉じる試し 3 本の結果を、報告・台帳・記憶へ書く
import io
R = r"C:\Users\佐藤　陸\prismfall\prismfall"

def patch(p, pairs):
    s = io.open(p, encoding="utf-8").read()
    for a, b in pairs:
        assert s.count(a) == 1, (p, a[:50], s.count(a))
        s = s.replace(a, b, 1)
    io.open(p, "w", encoding="utf-8", newline="").write(s)
    print("✅", p)

patch(R + r"\tools\look\beta\dist1\REPORT_dist1.md", [
    ("- **止まった所**: 無し（済んだので止まって待つ）。網の監査役の最後の読み直しの答えは §9 に写した。",
     "- **止まった所**: 無し（済んだので止まって待つ）。網の監査は 3 回とも破り 0・最後に残った 1 件（閉じる知らせが届くか）も遅れ 0 の試しで埋めた（§9）。"),
    ("- 網: 配る版のクライアントの窓を閉じると、サーバーは **+0.04〜0.07 秒で「Cleanup」で接続を閉じた**（時間切れ 0）。前の終わり方 +0.15 秒。🔴 外から落とした（taskkill と同じ）陽性対照も +0.18 秒の同じ行 = 同じ PC の中では OS が死んだ口をすぐ知らせるので見分けられない。代わりに**止めた（固まった）陽性対照 = 60.01 秒で TIMED OUT**（log が「消えた相手」を書ける証人）。別の PC をまたいだ切断は未測定。",
     "- 網: 配る版のクライアントの窓を閉じると、サーバーは **+0.04〜0.07 秒で接続を閉じた**（時間切れ 0・前の終わり方 +0.15 秒）。🔴 往復 100 ms の遅れをサーバー側に置いたランでは、外から落とした（taskkill と同じ）陽性対照も同じ「Cleanup」の行（+0.18 秒）= 同じ PC の中では OS が死んだ口をすぐ知らせるので見分けられなかった → **遅れ 0 の 3 本で見分けた**（網の監査の推し）: 速い終わり方 = サーバーが閉じる知らせを受けた行（`Bunch.bClose == true`・Result=ControlChannelClose・+0.05 秒）/ 前の終わり方 = 同じ行（+0.06 秒）/ 外から落とす = その行 0・Result=Cleanup（+0.14 秒）。= **速い終わり方でもクライアントは閉じる知らせを送れている**。止めた（固まった）陽性対照 = 60.01 秒で TIMED OUT。別の PC をまたいだ切断は未測定（閉じる知らせが送れているので、待ちは起きない見込み）。"),
    ("## 9. 網の監査役の最後の読み直し（9298736d..3300841d）\n\n（監査役の答えをここへ写す）",
     "## 9. 網の監査役の最後の読み直し（9298736d..3300841d・`tools/look/cc_final/net_audit_dist1c.md`）\n\n"
     "- 破り 0。(a) 段の戻しと描画の旗の戻しは「-XGearJoin で移動した後・着いた世界がクライアント」の時だけ = 親・1 人・起動の世界に触らない。変わるのは手元の HUD・カーソル・入力を送るかどうか（サーバーは 1 つずつ確かめる）。(b) 読み戻しの出し直しと LUT を根に付けるのは見えだけ。(c) -XGearJoin の後に別の移動（落ちてタイトルへ）でも、新しい GameMode が段を置き直す = 困る所なし。\n"
     "- 判断できない 1 件（クライアントの閉じる知らせがサーバーに届いたかの証拠が無い）→ 推しの 1 本（サーバーの遅れ 0）を 3 本回して埋めた（§3a の網の行）。\n"
     "- 注（記録だけ）: LUT を根に付けたのは共通の部品 = PRISMFALL の 2 試合目から見えが変わり得る（未測定・PF は切り離し中）。ログインの URL に PC の名前が載る（エンジンの既定・サーバーは PLAYER n に上書きして配らない・親の log には残る）= Steam の段で名前の出どころを決める時に見る。"),
])

patch(R + r"\docs\59_Candidate_Ledger.md", [
    ("台本 `tools/look/beta/dist1/scripts/net_close.ps1`（-Kill / -Freeze）。",
     "台本 `tools/look/beta/dist1/scripts/net_close.ps1`（-Kill / -Freeze）。\n- → **見分けた（同じ日・網の監査 net_audit_dist1c の推し）**: サーバーの遅れを 0 にすると、閉じる知らせを受けた行（`UChannel::ReceivedSequencedBunch: Bunch.bClose == true`・Result=ControlChannelClose）が速い終わり方（+0.05 秒）と前の終わり方（+0.06 秒）に出て、外から落とした 1 本には出ない（Result=Cleanup・+0.14 秒）= 速い終わり方でも閉じる知らせは送れている。🔴 学び = 切断の確かめはサーバーの遅れ 0 で回す（遅れを置くと OS の知らせが先に着いて同じ行になる）。"),
])

M = r"C:\Users\佐藤　陸\.claude\projects\C--Users------prismfall-prismfall\memory\dist1-ship-net-lessons.md"
patch(M, [
    ("3. 同じ PC の中では、外から落としたクライアント（taskkill /F）もサーバーはすぐ「Cleanup」で閉じる = きれいに閉じた時と log が同じ。",
     "3. 同じ PC の中で、サーバーに遅れ（NetEmulation）を置くと、外から落としたクライアント（taskkill /F）もサーバーはすぐ「Cleanup」で閉じる = きれいに閉じた時と log が同じになる。🔴 遅れ 0 なら見分けられる = きれいに閉じた時だけ `Bunch.bClose == true`・Result=ControlChannelClose の行が出る（taskkill は出ない）= 切断の確かめは遅れ 0 で。"),
])
