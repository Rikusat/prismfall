#!/usr/bin/env bash
# C-4H 段 7: サブ拠点の結晶の樹の計測のラン（1 本 = 1 ジョブ・同じランの框で A/B）= isle_measure.py が読む
#   M1（既定）= 計測: 框 tsw・tnw（真上 = 影）/ isw・inw・fe（外環 = 状態の色）/ top・v3・p_st_far（全体 = コアとの大きさの順）
#   M2（引数 2 = look）= Ric に見せる近景: p_st_near・p_st_back・p_st_up（台座の脇・背を向けた・見上げ = OPERATOR の追いカメラ）・p_st_ref_T1〜3（参照と同じ向き）・p_st_farR・isw
#   引数: 出力 dir・（任意）m1 | look・（任意）状態の色を測る段 ST（既定 3 = 今の既定）
#   🔴 C-4H 段 7（相談役の指摘）: 状態の色と襟・体の印は段 ST を数で固定して撮る（−1 = 既定の段で撮ると、既定を変えたときに印の類〔_T<段>〕が隠れた段を指す = 黙って甘くなる）
cd "/c/Users/佐藤　陸/prismfall/prismfall" || exit 9
out="$1"; mode="${2:-m1}"; ST="${3:-3}"
T1="SUBTREE_SW_T1:SUBTREE_NW_T1:ISL_SW_MARK_T1:ISL_NW_MARK_T1"
T2="SUBTREE_SW_T2:SUBTREE_NW_T2:ISL_SW_MARK_T2:ISL_NW_MARK_T2"
T3="SUBTREE_SW_T3:SUBTREE_NW_T3:ISL_SW_MARK_T3:ISL_NW_MARK_T3"
ISL="ISL_SW_MARK_T$ST:ISL_NW_MARK_T$ST:ISL_SW_ZONE:ISL_NW_ZONE"
BODY="SUBTREE_SW_T$ST:SUBTREE_NW_T$ST"
# 状態 = 樹の段・印・中州の状態の色・体へ配る・レリック（🔴 毎回全部書く = 前の状態が次の框を汚さない）
S() { echo "xgear.CCSubTree $1|xgear.CCKitMark $2|xgear.CCIsleState $3|xgear.CCIsleBody ${4:-1}|xgear.CCRelic ${5:-0}"; }
mkdir -p "$out"
if [ "$mode" = "look" ]; then
  FR="p_st_near/chase/-126.02/-106.92/0.07/88.6/-8/88~p_st_back/chase/-126.02/-106.92/0.07/268.6/-8/88~p_st_up/chase/-126.02/-106.92/0.07/88.6/20/88"
  FR="$FR~p_st_ref_T1/aerial/-116.54/-123.40/1.97/113.6/0/88~p_st_ref_T2/aerial/-112.22/-133.30/1.97/113.6/0/88~p_st_ref_T3/aerial/-105.75/-148.15/1.97/113.6/0/88"
  FR="$FR~p_st_farR/chase/-29.50/209.94/0.05/-106.9/-8/88~isw/aerial/-152.0/-152.0/6.0/62.5/-6/60"
  ONLY="p_st_near:p_st_back:p_st_up:p_st_ref_T1:p_st_ref_T2:p_st_ref_T3:p_st_farR:isw"
  A="$(S -1 - 0)|xgear.CCRole 3"
  B="$(S 0 - 0)||$(S 1 - 0)||$(S 2 - 0)||$(S 3 - 0)||$(S $ST - 3)||$(S 0 - 0 1 2)"
  printf '{"A": "def", "B1": "off", "B2": "t1", "B3": "t2", "B4": "t3", "B5": "s3", "B6": "prev", "A2": "def2"}\n' > "$out/states.json"
  SEC=420
else
  FR="tsw/aerial/-125.898/-101.950/120/90/-90/32~tnw/aerial/-125.898/101.950/120/-90/-90/32"
  FR="$FR~isw/aerial/-152.0/-152.0/6.0/62.5/-6/60~inw/aerial/-152.0/152.0/6.0/-62.5/-6/60~fe/aerial/215/0/25/180/-6/60"
  FR="$FR~p_st_far/chase/-29.50/-209.94/0.05/106.9/-8/88"
  ONLY="tsw:tnw:isw:inw:fe:top:v3:p_st_far"
  A="$(S -1 - 0)"
  B="$(S 0 - 0)||$(S 1 - 0)||$(S 2 - 0)||$(S 3 - 0)"
  B="$B||$(S 1 $T1 0)||$(S 2 $T2 0)||$(S 3 $T3 0)||$(S 0 CORE2 0)||$(S $ST $ISL 0)||$(S $ST $BODY 0)"
  B="$B||$(S $ST - 0)||$(S $ST - 1)||$(S $ST - 2)||$(S $ST - 3)||$(S $ST - 3 0)||$(S 0 - 0)||$(S 0 - 0 1 2)"
  cat > "$out/states.json" << 'EOF'
{"A": "def", "B1": "off", "B2": "t1", "B3": "t2", "B4": "t3", "B5": "mark_t1", "B6": "mark_t2", "B7": "mark_t3", "B8": "mark_core",
 "B9": "mark_isl", "B10": "mark_body", "B11": "s0", "B12": "s1", "B13": "s2", "B14": "s3", "B15": "s3nobody", "B16": "off2", "B17": "prev", "A2": "def2",
 "_state_tier": "STATE_TIER", "_cams": {"tsw": "-125.898/-101.950/120/90/-90/32", "tnw": "-125.898/101.950/120/-90/-90/32", "isw": "-152.0/-152.0/6.0/62.5/-6/60",
           "inw": "-152.0/152.0/6.0/-62.5/-6/60", "fe": "215/0/25/180/-6/60"}}
EOF
  sed -i "s/STATE_TIER/$ST/" "$out/states.json"
  SEC=660
fi
rm -f /c/UE/XGear5/Saved/Screenshots/XGearAuto/frame_*.png
MSYS_NO_PATHCONV=1 XGEAR_RUN_BY=cc py -3 tools/xgear_ready.py --field cc --map /Game/XGear/Maps/XGear_CCK_HaloB --skip-content --skip-build --lookdev --kill --skip-pull \
  --lookdev-sec $SEC --shots 1 --force-attack 0 \
  --exec-extra "xgear.CCHud 0, xgear.CCFrameABSettle 3, xgear.CCFrameExtra $FR, xgear.CCFrameOnly $ONLY, xgear.CCFrameABCmdA $A, xgear.CCFrameABCmdB $B, xgear.CCRig 8" > /dev/null 2>&1
rc=$?
cp /c/UE/XGear5/Saved/Screenshots/XGearAuto/frame_*.png "$out"/ 2>/dev/null
cp /c/UE/XGear5/Saved/Logs/XGear5.log "$out"/XGear5.log
echo "rc=$rc 枚 $(ls "$out"/frame_*.png 2>/dev/null | wc -l) → $out $(date +%H:%M)"
