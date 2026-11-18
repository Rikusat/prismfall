#!/usr/bin/env bash
# C-4H 段 8: カメラだけを止める見えない柱の効き（1 本 = 1 ジョブ・同じランで柱 0 ↔ 1）
#   框 = p_st_back / p_st_backR（台座に背を向けた OPERATOR = カメラが台座の上）・p_st_near（樹へ向いた）
#   状態 = A 既定（柱あり）,B1 柱なし,B2 柱あり,B3 樹なし（柱も切れる）,B4 既定（A2 = 既定の取り直し）
cd "/c/Users/佐藤　陸/prismfall/prismfall" || exit 9
out="$1"
FR="p_st_back/chase/-126.02/-106.92/0.07/268.6/-8/88~p_st_backR/chase/-126.02/106.92/0.07/91.4/-8/88~p_st_near/chase/-126.02/-106.92/0.07/88.6/-8/88"
S() { echo "xgear.CCSubTree $1|xgear.CCCamPillar $2|xgear.CCKitMark -|xgear.CCIsleState 0|xgear.CCRelic 0"; }
A="$(S -1 1)|xgear.CCRole 3"
B="$(S -1 0)||$(S -1 1)||$(S 0 1)||$(S -1 1)"
mkdir -p "$out"
printf '{"A": "def", "B1": "pillar0", "B2": "pillar1", "B3": "tree0", "B4": "def_b", "A2": "def2"}\n' > "$out/states.json"
rm -f /c/UE/XGear5/Saved/Screenshots/XGearAuto/frame_*.png
MSYS_NO_PATHCONV=1 XGEAR_RUN_BY=cc py -3 tools/xgear_ready.py --field cc --map /Game/XGear/Maps/XGear_CCK_HaloB --skip-content --skip-build --lookdev --kill --skip-pull \
  --lookdev-sec 240 --shots 1 --force-attack 0 \
  --exec-extra "xgear.CCHud 0, xgear.CCFrameABSettle 3, xgear.CCFrameExtra $FR, xgear.CCFrameOnly p_st_back:p_st_backR:p_st_near, xgear.CCFrameABCmdA $A, xgear.CCFrameABCmdB $B, xgear.CCRig 8" > /dev/null 2>&1
rc=$?
cp /c/UE/XGear5/Saved/Screenshots/XGearAuto/frame_*.png "$out"/ 2>/dev/null
cp /c/UE/XGear5/Saved/Logs/XGear5.log "$out"/XGear5.log
echo "rc=$rc 枚 $(ls "$out"/frame_*.png 2>/dev/null | wc -l) → $out $(date +%H:%M)"
