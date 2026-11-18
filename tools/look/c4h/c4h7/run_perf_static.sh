#!/usr/bin/env bash
# C-4H 段 7: サブ拠点の結晶の樹の費用（最悪の見え = 樹を間近で見上げる据え置きの框・同じランの中で状態を 65 秒ずつ保つ）。🔴 1 本 = 1 ジョブ
#   状態 = A 樹なし → T2 → T3 → 樹なし → T3 → T2 → 樹なし（A2 = 樹なしの取り直し）= 交互・各 65 秒（[PERFW2] の 30 秒の窓が状態ごとに丸ごと 1 つ以上入る）
#   読む = py -3 -X utf8 tools/look/c4h/c4h7/perf_static_read.py <出力 dir>
#   引数: 出力 dir
cd "/c/Users/佐藤　陸/prismfall/prismfall" || exit 9
out="$1"
FR="pw/aerial/-125.898/-116.0/2.0/90/18/88"
S() { echo "xgear.CCSubTree $1|xgear.CCKitMark -|xgear.CCIsleState 0|xgear.CCIsleBody 1|xgear.CCRelic 0"; }
A="$(S 0)"
B="$(S 2)||$(S 3)||$(S 0)||$(S 3)||$(S 2)||$(S 0)"
mkdir -p "$out"
rm -f /c/UE/XGear5/Saved/Screenshots/XGearAuto/frame_*.png
MSYS_NO_PATHCONV=1 XGEAR_RUN_BY=cc py -3 tools/xgear_ready.py --field cc --map /Game/XGear/Maps/XGear_CCK_HaloB --skip-content --skip-build --lookdev --kill --skip-pull \
  --lookdev-sec 660 --shots 1 --force-attack 0 \
  --exec-extra "xgear.CCHud 0, xgear.CCFrameABSettle 65, xgear.CCFrameExtra $FR, xgear.CCFrameOnly pw, xgear.CCFrameABCmdA $A, xgear.CCFrameABCmdB $B, xgear.CCRig 8" > /dev/null 2>&1
rc=$?
cp /c/UE/XGear5/Saved/Screenshots/XGearAuto/frame_*.png "$out"/ 2>/dev/null
cp /c/UE/XGear5/Saved/Logs/XGear5.log "$out"/XGear5.log
echo "rc=$rc 枚 $(ls "$out"/frame_*.png 2>/dev/null | wc -l) → $out $(date +%H:%M)"
