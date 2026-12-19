# -*- coding: utf-8 -*-
"""HUD4l: 台帳 docs/59 の C-402（帯の出方の訂正・BP200）・C-404（直した）・C-405（登録し直した）に「→ HUD4l」の行を足し、C-410（網の道具の死角）・C-411（他機の挙動の見え）を足す。2 度当てると止まる。"""
import io
import sys

P = r"C:\Users\佐藤　陸\prismfall\prismfall\docs\59_Candidate_Ledger.md"
t = io.open(P, encoding="utf-8").read()
if "### C-410" in t:
    sys.exit("🔴 もう在る（C-410）")


def after_block(head, add):
    """head で始まる項の本文の最後（次の空行の前）に add の行を足す"""
    global t
    i = t.index(head)
    j = t.find("\n\n", i)
    if j < 0:
        j = len(t)
    t = t[:j] + "\n" + add + t[j:]


after_block("### C-402 ", "- → **HUD4l（2026-12-19）**: Ric = 直さない・まず遊びの中で見る → RUNBOOK BP200（出撃点でブレーキ・照準の上の小さなひし形の左右の床の遠い縁）。🔴 出方の訂正 = 「17 コマに 1 回」は撮りの項目（4 コマおき）で数えた周期だった。遊びの中では TSR と距離場の陰が毎コマ 1 ずつ進む = 止まった景色では 68 コマごとに続けて 3 コマ（陽性対照の 3 つの組が続いた 3 コマ）。動いている時は未測定。")
after_block("### C-404 ", "- → **直した（HUD4l 2026-12-19・Ric = そろえる）**: 元は 2 つ = ① L-A のモードを GameMode に聞いていた ② 🔴 v13 の軽い描き方（Lumen の光の回り込みと映り込みを切る）を `AXGearGameMode::BeginPlay` だけが置いていた = 手の行で直に入るクライアントだけ Lumen を描いていた。`XGearLookLA.cpp` = 網のクライアントは盤面の表に聞く + クライアントの世界でだけ Lumen の 2 つを置く。戻す口 `xgear.LAClient`（1 色の仕上げ / 2 軽い描き方 / 既定 3 / 0 前）。確認部屋と同じ所・同じ空の時刻で帯の色の平均の差 0.5 階調以内（前 最大 16）・クライアントの重さ 17.03 → 10.47 ms（58.7 → 95.5 fps・往復 100 ms・bot あり・3 本 36 段）。🔴「機体の光の尾も切れている」は誤り（確認部屋でも `xgear.CCTrail 0` で出ない）。残り = 他機の傾き・足元の灯の強弱（C-411）。報告 `tools/look/beta/hud4l/REPORT_hud4l.md` §2・監査 `net_audit_hud4l.md`・`net_audit_hud4l2.md`。")
after_block("### C-405 ", "- → **登録し直した（HUD4l 2026-12-19・Ric = 登録し直す）**: 帯をそろえる撮り方（TSR 3・陰 1）で 12 場面・`xgear_pkg_shot.py set --keep-mask`（覆いと床 = 許容は前のまま・前の枚 = `C:\\xgear_tools\\hud4l\\baseline_prev`）。大きく変わったのは赤へ替える 4 場面だけ（塊の和 235〜375）= 床の遠い縁の細い線（TSR の前のコマの記憶 = 前の基準は替えて 3 コマ後の移る途中の色・HUD の hud_red・kill_red も同じ理由 = 陽性対照つきで名指し）。`ROLE_JITTER = (3, 1)`。")
t = t.rstrip("\n") + "\n\n" + (
    "### C-410 [道具・網 = 2026-12-19] **網の道具（`tools/net/xgear_net_audit.py`）は、名前が XGearCC で始まるファイルだけを読む**（網の監査 hud4l の注 4）\n"
    "共通の見えの部品（`XGearLook*.cpp`・`XGearGameMode.cpp`）で、規則の側だけに居る物（GameMode）に聞く所・GameMode だけが見えの設定を置く所は、道具の行に入らない。"
    "HUD4k・HUD4l で見つかった 2 つ（L-A のモード・v13 の Lumen）は、どちらもこの死角に在った。足すなら = N-2 の行に `XGearLook*.cpp` と `XGearGameMode.cpp` の「GameMode の読み・描き方の cvar の書き込み」を足し、今の在る所を歯止めの数にする（読む物 = `XGearLookLA.cpp` の GameMode の枝 1 か所・`XGearGameMode.cpp` の v13 の 3 行）。この版では直していない。\n\n"
    "### C-411 [見え・網 = 2026-12-19] 🔴 **対戦のクライアントでは、ほかの機体の傾き・機首の上下・足元の灯の強弱が出ない**（網の監査 hud4l の注 1・2・Ric が決める）\n"
    "L-A の挙動のビットは、機体の速さ・舵の利き・スロットルを読む。クライアントの他機は刻まない（XGearCCMovement.cpp 656）= その欄は 0 のまま・舵の利きは持ち主だけに配る（NetOwn）= クライアントの画の他機は傾き 0・揺れは手元の時計だけ・灯は定数の 0.8 倍。"
    "確認部屋（1 人の起動）と親（形 B）の画には出る = 親だけが他機の入力の手掛かりを持つ（P5 = 人どうしの前に扱う）。そろえる道（監査役の案）= 全員に届いている NetPose の速度と向き（と点火の旗）から手元で作る（スロットルや舵を全員へ配る直しは N-10 に触れる = 監査に戻す）。重さは未測定。\n"
)
io.open(P, "w", encoding="utf-8", newline="\n").write(t)
print("✅ C-402・C-404・C-405 に足した・C-410・C-411 を足した")
