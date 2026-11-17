# -*- coding: utf-8 -*-
"""C-4H 段 3 の追い（Ric 2026-11-17 の答え）:
  1) xgear.CCFreeLookSens = 自由アングル（Shift）の感度を直に（照準の xgear.CCAimSens と対）+ 表の印字の鍵に足す
  2) Y7 の [F] を答え済みへ（docs/84 §7・RUNBOOK Y 群）
  3) docs/81 の取り下げの訂正 = E14（落とし口の下の襟）は残す・取り下げは E7（鎖）と筒の当たりの面だけ（docs/81・docs/70）
全部の置換が「ちょうど 1 回」当たることを先に確かめ、1 つでも外れたら何も書かない。"""
import os
import sys

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
REPO = r"C:\Users\佐藤　陸\prismfall\prismfall"
GM = os.path.join(REPO, "tools", "ue", "cpp_src", "XGear", "XGearCCGameMode.cpp")
TU = os.path.join(REPO, "tools", "ue", "cpp_src", "XGear", "XGearCCTuning.h")
D84 = os.path.join(REPO, "docs", "84_CC_Handling_and_Aim.md")
RB = os.path.join(REPO, "RUNBOOK_Ric.md")
D70 = os.path.join(REPO, "docs", "70_Shelved_Specs.md")
D81 = os.path.join(REPO, "docs", "81_CC_Order_Sheet.md")

EDITS = {
    GM: [
        ('TEXT("CC C-4H: エイムの感度を直に °/カウント で（-1 = 組の値 × 感度の段）"));\n',
         'TEXT("CC C-4H: エイムの感度を直に °/カウント で（-1 = 組の値 × 感度の段）"));\n'
         'static float GXGearCCFreeLookSens = -1.f;   // 🔴 C-4H 段 3（Ric 2026-11-17）: 自由アングルの感度も設定で変えられる（照準の xgear.CCAimSens と対）\n'
         'static FAutoConsoleVariableRef CVarXGearCCFreeLookSens(TEXT("xgear.CCFreeLookSens"), GXGearCCFreeLookSens,\n'
         '\tTEXT("CC C-4H 段 3: 自由アングル（Shift）の感度を直に °/カウント で（-1 = PlayerDefaults::FreeLookSensDeg 0.096 × 感度の段 / xgear.CCFreeLookNums 1 のときは照準と同じ数が勝つ）"));\n'),
        (': PlayerDefaults::FreeLookSensDeg * AimSensSteps[AimSensStep()]; }',
         ': (GXGearCCFreeLookSens > 0.f ? GXGearCCFreeLookSens : PlayerDefaults::FreeLookSensDeg * AimSensSteps[AimSensStep()]); }'),
        ('TEXT("%d|%d|%.5f|%.4f|%.3f|%.3f|%.3f|%.3f|%d|%d|%d|%.1f|%.3f"), HandIdx(), AimIdx(), AimSensDeg(), AimTauSec(),',
         'TEXT("%d|%d|%.5f|%.4f|%.3f|%.3f|%.3f|%.3f|%d|%d|%d|%.1f|%.3f|%.5f"), HandIdx(), AimIdx(), AimSensDeg(), AimTauSec(),'),
        ('FreeLookToggle(), FreeLookReturn(), FreeLookNums(), FreeLookYawLimit(), FreeLookReturnTau());',
         'FreeLookToggle(), FreeLookReturn(), FreeLookNums(), FreeLookYawLimit(), FreeLookReturnTau(), FreeLookSens());   // 🔴 段 3: 自由アングルの感度を変えても表を印字し直す'),
    ],
    TU: [
        ('constexpr float FreeLookSensDeg = 0.096f;  // 自由アングルの感度 °/カウント（同じ段 4 のとき自由アングルの行に出ていた数 = Ric の判定の「0.096」）',
         'constexpr float FreeLookSensDeg = 0.096f;  // 自由アングル（Shift）の感度 °/カウント（xgear.CCFreeLookSens = 直に・キー 0 = 段 × 0.6〜1.6）。Ric 2026-11-17 確定 =「0.096」は自由アングルの数（照準へ舵は 0.160）'),
    ],
    D84: [
        ('| 自由アングルの感度 °/カウント | **0.096** | （段で）| 0 |',
         '| 自由アングルの感度 °/カウント | **0.096** | `xgear.CCFreeLookSens`（直に・-1 = 既定 × 段。🔴 段 3 の追いで足した）| 0（段）・U（照準と同じ数にする）|'),
        ('- 🔴 **[F] 感度の読み**: ',
         '- ✅ **感度の読み（[F] → Ric の答え 2026-11-17 = この読みのとおり）**: 0.096 は**自由アングル（Shift）の感度**・照準へ舵は 0.160 のまま。'
         '両方を既定（`PlayerDefaults::AimSensDeg` / `FreeLookSensDeg`）にし、設定で変えられる（`xgear.CCAimSens` / `xgear.CCFreeLookSens` = 直に・キー 0 = 段は両方に掛かる）。根拠の記録: '),
        ('照準も 0.096 にする読みなら 1 行（`PlayerDefaults::AimSensDeg`）。',
         '（照準も 0.096 にする読みは採らない = Ric の答え）。'),
    ],
    RB: [
        ('⑤ 感度の読み（0.096）**。',
         '⑤ ~~感度の読み（0.096）~~ = ✅ 答え済み（Ric 2026-11-17: 自由アングル 0.096・照準 0.160）**。'),
        ('🔴 [F] 感度: 前回いちばん長く乗った状態 = 段 4（照準 0.160・自由アングル 0.096）を既定にした。「照準も 0.096」の意味なら教えてください（1 行）|',
         '✅ 感度（Ric 2026-11-17 の答え）= 照準へ舵 0.160・自由アングル（Shift）0.096 のまま。両方 PlayerDefaults の既定・直に変える = `xgear.CCAimSens` / `xgear.CCFreeLookSens`（段 = キー 0 は両方に掛かる）|'),
    ],
    D70: [
        ('発注 E7・E14 は取り下げ（docs/81 v8）。',
         '発注 E7（鎖の節）と筒の当たりの面は取り下げ（docs/81 v8）。🔴 E14（落とし口の下の襟）は残す（Ric の訂正 2026-11-17 = 落とし口は自由落下の口として残る）。'),
    ],
    D81: [
        ('= 筒に属する発注 **E7（鎖の節）・E14（落とし口の襟）を取り下げた**。',
         '= 筒に属する発注 **E7（鎖の節）と筒の当たりの面（手続きの壁 4 枚）を取り下げた**。🔴 **E14（落とし口の襟）は残す**（Ric の訂正 2026-11-17 = 落とし口は自由落下の口として残る）。'),
        ('| **7** | E11・~~E14~~ | CC_TB_BUFFER_01・~~CC_TB_HATCH_COLLAR_01~~（bridge/）| 採取台の先の車止め / ~~落とし口の下の襟~~（🔴 E14 は取り下げ v8 = 筒に属する）| 6・~~16~~ | 組 L（葉）| ◎・— |',
         '| **7** | E11・E14 | CC_TB_BUFFER_01・CC_TB_HATCH_COLLAR_01（bridge/）| 採取台の先の車止め / 落とし口の下の襟（葉の下面の角の石・v8 も残す = 自由落下の口の縁）| 6・16 | 組 L（葉）| ◎・— |'),
        ('| ~~**E14**~~（v6 で新規・🔴 v8 取り下げ）| ~~CC_TB_HATCH_COLLAR_01~~ | 落とし口の襟',
         '| **E14**（v6 で新規・v8 も残す = 自由落下の口の縁）| CC_TB_HATCH_COLLAR_01 | 落とし口の襟'),
        ('E14 CC_TB_HATCH_COLLAR_01（🔴 v8 取り下げ = 頼まない）',
         'E14 CC_TB_HATCH_COLLAR_01'),
    ],
}

out = {}
bad = []
for path, pairs in EDITS.items():
    raw = open(path, "rb").read()
    crlf = b"\r\n" in raw
    s = raw.decode("utf-8").replace("\r\n", "\n")
    for old, new in pairs:
        n = s.count(old)
        if n != 1:
            bad.append("%s: %d hits for %r" % (os.path.basename(path), n, old[:60]))
            continue
        s = s.replace(old, new)
    out[path] = (s, crlf)
if bad:
    print("ABORT (nothing written):")
    for b in bad:
        print("  ", b)
    sys.exit(1)
for path, (s, crlf) in out.items():
    data = s.replace("\n", "\r\n") if crlf else s
    with open(path, "wb") as fh:
        fh.write(data.encode("utf-8"))
    print("wrote", os.path.relpath(path, REPO), "(CRLF)" if crlf else "(LF)")
print("ok")
