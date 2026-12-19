# DIST1: 台帳 docs/59 に、閉じた・直した行（C-395・403・408・409・411）と新しい行（C-412〜416）を足す（字の差し込みだけ・前の字は変えない）
import io
P = r"C:\Users\佐藤　陸\prismfall\prismfall\docs\59_Candidate_Ledger.md"
s = io.open(P, encoding="utf-8").read()
nl = "\r\n" if "\r\n" in s else "\n"
L = s.split(nl)
if any("C-412 [" in l for l in L):
    print("C-412 は在る = 足さない"); raise SystemExit(0)

CLOSE = {
    "C-395": "- → **閉じた（DIST1 2026-12-19・Ric = 配る版では印を付けて閉じる）**: 配る版（ビルドの旗 `XGEAR_WITH_PROBE` = 0）は `xgear.CCFxSet` を口ごと外した（3 に固定 = 前の VFX の道 0 に届かない・exe に名前の字 0 = 梱包の中身のゲート (a) の F2 の行）。開発の版と測る版は今のまま（撮りの台本 STATIC と基準の撮り方は替えない = Cheat の印にしなかった理由）。報告 `tools/look/beta/dist1/REPORT_dist1.md` §3b〜3e。",
    "C-403": "- → **直した（DIST1 2026-12-19）**: 名指し = 閉じた後の残りの全部が、OS がプロセスを畳む中の NVIDIA のドライバー（nvwgf2umx.dll → NvMemMapStoragex.dll）のシェーダーのディスクの控えの片付け（外からスレッドを止めて読んだ積み重ね 131 回の全部）。直し = 製品の版だけ、エンジンの片付けの後（C の atexit）でその場で終える（`XGearCCExit.cpp`・戻す = `-XGearSlowExit`）。タイトル 30.65 → 1.13 秒・試合 37.27 → 0.99 秒（丸ごとの配る版）。次の起動への効き = 差なし。報告 §3a。",
    "C-408": "- → **閉じた（DIST1 2026-12-19）**: ゲート (a) に F2 の行（閉じた口・外した計器と起動の引数の 25 種の字 = 配る版 0 / 測る版 22 在る + 開発の版だけの 3 無い・残す字の陽性対照 `-XGearJoin=`・`XGearSlowExit`）。`xgear.CCKillTestFrom`・`Near` は開発の版に残す（RUNBOOK の BP194・BP197 が使う）。報告 §3b〜3e。",
    "C-409": "- → **済んだ（DIST1 2026-12-19・Ric = board だけ）**: board（28.35 GB・20,141 個・守る物 0）を消した = 空き 20.48 → 47.61 GB。古い REPORT・docs が指していた枚 4,995 枚は長辺 960 px の JPEG で `C:\\xgear_tools\\board_ref`（0.38 GB・対応表 map.tsv）。丸ごとの梱包を 4 回通した後の空き 37 GB。",
    "C-411": "- → **直した（DIST1 2026-12-19・Ric = そろえる）**: クライアントの他機の傾きと機首を、全員に届いている姿（速度と向き）から手元で作る（新しく配る物 0・網の監査 破り 0）。同じ機体のサーバーの値との差の平均 傾き 6.10° → 0.61°（相関 0.09 → 0.99）・機首 1.68° → 0.59°（0.10 → 0.92）。足元の灯は推さない = サーバー（確認部屋と同じ道）でも bot の灯は 0.80 倍で一定 = 一定でそろっている（速さで推すと bot が明るくなりずれた）。重さ +0.33 ms（−3.0 fps・段の幅は重なる）。戻す口 `xgear.CCProxyMotion`（配る版は閉じた口）。報告 §4。",
}
NEW = [
    "### C-412 [網・見え = DIST1 2026-12-19・閉じた] 🔴 **`-XGearJoin` で網に入る製品の版のクライアントだけに出た 3 つ**（URL で入る開発の版のクライアントでは出ない = 起動の世界が無い）",
    "① 入りはサーバーで成功したのに、画面に CC の入口のタイトルが残り遊べなかった（導線の段 = 静的な値が世界をまたいで残る）② ①を直すと HUD の下が真っ黒（入口の画面が止めた世界の描画の旗 = 画面の側・戻す GameMode はクライアントに居ない）③ 色の表（LUT）が無かった（起動の世界で読んだ表が移動のゴミ集めで消え、1 回だけ読む旗で二度と読まれない）。→ 着いたクライアントの世界で段と描画の旗を戻す・読めた表を根に付ける（`XGearCCFrameRec.cpp`・`XGearLookLA.cpp`）。直した後 = 測る版のクライアントの読み戻しが確認部屋と 1 字も違わない。🔴 学び = 製品の版の網の確かめは `-XGearJoin` の形で回す。報告 §3f。",
    "",
    "### C-413 [配る前 = DIST1 2026-12-19] **配る版の置き場に `XGear5-Win64-Shipping.pdb`（238 MB・デバッグの記号）が入る**（Ric が決める）",
    "丸ごとの梱包の既定。推し = 配る物からは外し、手元に残す（落ちた時の読み解き用）。外すのはフォルダから 1 個除くだけ（梱包の作り直しは要らない）。報告の Ric が決めること 1。",
    "",
    "### C-414 [網・道具 = DIST1 2026-12-19] **同じ PC の中では、外から落としたクライアントもサーバーはすぐ「Cleanup」で閉じる**（時間切れにならない）",
    "配る版を閉じた時（+0.04〜0.07 秒）・前の終わり方（+0.15 秒）・外から落とした時（+0.18 秒）がサーバーの log で同じ行（UNetConnection::Close・Result=Cleanup）= OS が死んだ口をすぐ知らせる。log が「消えた相手」を書ける証人は、止めた（NtSuspendProcess）陽性対照 = 60.01 秒で TIMED OUT。別の PC をまたいだ切断（閉じる知らせが届くか）は未測定。台本 `tools/look/beta/dist1/scripts/net_close.ps1`（-Kill / -Freeze）。",
    "",
    "### C-415 [道具 = DIST1 2026-12-19] **製品の版は `-UserDir` の `Saved\\Config\\Windows\\Engine.ini` を、読んだ後に消す**（先頭に `;METADATA=(Diff=true, UseCommands=true)` を付けても）",
    "読まれた事は測る版の probe の読み戻し（ビット 511 → 0・Lumen 0/0 → 1/1）で確かめた。ini の注入の確かめは「走った後のファイル」でなく読み戻しで見る。台本 `tools/look/beta/dist1/scripts/ginj.sh`・`inj_sum.py`。",
    "",
    "### C-416 [見え・持ち越し = DIST1 2026-12-19] **他機の傾きの突き合わせは走行の型 0 で測った**（道具のランの引数 = 網の監査 net_audit_dist1 の N-13 の注）",
    "式は型によらず同じ（向きの変わる速さと前後の速さ）だが、製品の既定（型 1）のランでは未測定。次に網と見えを触る版で、`xgear.CCMoveKind 1` のサーバーで 1 本。",
    "",
]

def insert_after_entry(tag, text):
    hi = [i for i, l in enumerate(L) if l.startswith("### " + tag + " ")]
    assert len(hi) == 1, (tag, len(hi))
    j = hi[0] + 1
    while j < len(L) and not L[j].startswith("### "):
        j += 1
    k = j
    while k > hi[0] + 1 and L[k - 1].strip() == "":
        k -= 1
    L.insert(k, text)

for tag, text in CLOSE.items():
    insert_after_entry(tag, text)
# 新しい行は C-411 の塊の後ろ
hi = [i for i, l in enumerate(L) if l.startswith("### C-411 ")][0]
j = hi + 1
while j < len(L) and not L[j].startswith("### "):
    j += 1
if j == len(L) and L[-1].strip() != "":
    L.append("")
for k, t in enumerate(NEW):
    L.insert(j + k, t)
io.open(P, "w", encoding="utf-8", newline="").write(nl.join(L))
print("✅ 台帳: 閉じた行 5・新しい行 5")
