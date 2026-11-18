# -*- coding: utf-8 -*-
"""C-4H 段 8: Ric の AC 群の判定（2026-11-19「クオリティ素晴らしい」）を正典（docs/83 §12）と台帳（C-339〜C-341）へ。"""
import os
REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..", ".."))


def edit(rel, fn):
    p = os.path.join(REPO, rel)
    raw = open(p, "rb").read()
    crlf = b"\r\n" in raw
    s = raw.decode("utf-8").replace("\r\n", "\n")
    s = fn(s)
    if crlf:
        s = s.replace("\n", "\r\n")
    open(p, "wb").write(s.encode("utf-8"))
    print("ok", rel)


D83 = """
### 12.6 🔴 Ric の判定（2026-11-19・AC 群 =「クオリティ素晴らしい」）と、それを入れた物（C-4H 段 8）
- ① **樹の大きさ = 28 m（T3）で決まり**（`XGearCC::SubTreeTierDefault` 3 のまま）。費用 = 予算の決まりの測り方（統制ラン）で測る（REPORT_C4H_8）。
- ② **カメラが樹の根元の束に入る件 = A（カメラだけを止める見えない柱）**。機体と弾は素通り。🔴 **外環の縁の落下止めと同じく「カメラの例外」としてだけ扱う**（機体が触れる当たりには広げない = docs/78 §5b の例外は「外環の縁の落下止め」と「中州の樹の根元のカメラの柱」の 2 つ）。
  - 作り（C++・build 54）: 中州ごとに 1 本・台座の上面（z 1.27）→ 床 + 5.3 m（z 5.37）・半径 3.0 m（台座の八角の外接）の円柱。応答 = **Camera のチャンネルだけ Block・ほかは全部 Ignore**・物の種類 = Destructible（CC は使わない = 格子の物の種類の問い合わせに入らない）・見えない・影なし。樹を出している間だけ有効（`xgear.CCSubTree 0` で切れる）・`xgear.CCCamPillar 0` で置かない（前）。
  - 追いカメラのアームの探り = `USpringArmComponent` の既定の `ProbeChannel` = `ECC_Camera`（14 cm の球）。CC の他の線（光の公平・射線・落下・格子）は全部 `ECC_Visibility` か物の種類 = 柱を見ない。
  - 証人 `[CC-CAMPILLAR]`（起動時と切り替えのたび）= 柱を貫く水平の線を 3 つのチャンネルで引いて読み戻す: 有効 = Camera が柱で止まる 2 / 2・Visibility（弾・射線）0・Pawn（機体）0 ✅ / 切った・樹なし = Camera も素通り（陰性対照）✅（`tools/look/c4h/c4h8/pillar_b54_witness.txt`）。🔴 機体は台座の上へ行けない = 「機体は素通り」は応答の読み戻しと線で示した物。
  - 枚（`assets/preview/CC/C4H8_1_cam_pillar.jpg`）: 台座に背を向けて寄ると、柱なし = 画面が結晶の面で埋まる / 柱あり = アームが縮んでカメラが自機の真後ろへ寄る（自機は大きく写るが隠れない・前は開ける = 壁を背にしたときと同じ振る舞い）。
- ③ **樹の体にも状態の色（青・赤）を付ける** = `xgear.CCIsleBody` 1（既定のまま）。制圧の規則（どちらが取ったか）は C-3。
- ④ **見えの決まりの主色は自機の窓を除いて数える**（暗い東の行と同じ窓 = 画面の下 38%・横の真ん中 50%）= `tools/xgear_cc_freeze.py`。窓を掛けるのは自機の後ろから撮る框（配置の frame 行の種類 chase = d1・d2m・m2・osw）だけ・行の全体（主色と框ごとの和）に掛ける。T3 の撮影で 0.529 / 0.941 ✅・陰性対照（色相を 180° 回す `--neg-main`）0.025 ❌。
- 画素の基準 = 樹の見えで 1 回登録し直す（REPORT_C4H_8）。
"""


def d83(s):
    assert "### 12.6 " not in s
    return s.rstrip("\n") + "\n" + D83


def ledger(s):
    adds = {
        "### C-339 ": "  - 🔴 **判定（Ric 2026-11-19 AC 群）= 28 m（T3）で決まり・「クオリティ素晴らしい」**。体の状態の色 = 付ける（`xgear.CCIsleBody` 1）。28 m の費用 = 統制ラン（REPORT_C4H_8）。\n",
        "### C-340 ": "  - 🔴 **判定（Ric 2026-11-19）= A（カメラだけを止める見えない柱）**・外環の縁と同じくカメラの例外としてだけ（機体が触れる当たりには広げない）→ 入れた（build 54・`xgear.CCCamPillar`・証人 `[CC-CAMPILLAR]`・docs/83 §12.6）。\n",
        "### C-341 ": "  - 🔴 **判定（Ric 2026-11-19）= 自機の窓を除いて数える** → 入れた（`tools/xgear_cc_freeze.py`・行の全体・chase の框だけ・陰性対照 `--neg-main`・docs/83 §12.6）。\n",
    }
    for head, line in adds.items():
        i = s.index(head)
        j = s.index("\n### ", i + 5)
        block = s[i:j].rstrip("\n") + "\n" + line + "\n"
        s = s[:i] + block + s[j + 1:]
    return s


edit("docs/83_CC_Extension_Design.md", d83)
edit("docs/59_Candidate_Ledger.md", ledger)
print("ok p97")
