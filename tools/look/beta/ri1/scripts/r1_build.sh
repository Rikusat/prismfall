#!/bin/bash
# RI1 段 4b（s4_build.sh の写し・s3_build.sh の写し・置き場 D:/xgear_tools/vfx_r1）: 開発の版のビルド・取り込みを、包み tools/xgear_job.py で 1 ジョブ起こして前景で待つ（1 回の呼び出しに 1 本）。
# 使い方: s2b_build.sh build <札> ｜ s2b_build.sh cont <札> <段の番号> ｜ 終わっていなければ同じ行をもう一度（待つだけ）
cd "/c/Users/佐藤　陸/prismfall/prismfall"
K=$1; T=$2; D=D:/xgear_tools/vfx_r1; J="py -3 -X utf8 tools/xgear_job.py"
export XGEAR_GATE_DIR=D:/xgear_tools/vfx_r1/gates
# 🔴 2026-12-23: XG_X2_MESHES / XG_X2_MATS で一部だけ取り込む時は、前の回の効果（NS_X1_ 約 300 個）を作り直さない口も必ず付ける（付け忘れて約 10 分よけいにかかった）
[ -n "$XG_X2_MESHES$XG_X2_MATS$XG_X2_TEX" ] && export XG_X2_ONLY=1
# 🔴 VFX の外しの回: XG_PL_ONLY=1 = 仮の見えの系（_Pl）と材だけを作る（在る資産は作り直さない）
[ -n "$XG_PL_ONLY" ] && export XG_PL_ONLY
case "$K" in
  build) N=build_$T; A="--skip-pull --no-launch --kill --skip-content";;
  cont)  N=cont_$T;  A="--skip-pull --skip-build --content $3 --no-launch --kill";;
  *) echo "種類が違う: $K"; exit 9;;
esac
# 🔴 監査 2 巡目 気づき 2: 同じ札の前の結果を使い回す見張り = 元（C++ / 建てる台本と VFX の式）が結果より新しければ断る
if [ -e /d/xgear_tools/vfx_r1/gj_$N.txt ]; then
  if [ "$K" = build ]; then NEW=$(find tools/ue/cpp_src/XGear -newer /d/xgear_tools/vfx_r1/gj_$N.txt -type f | head -1); else NEW=$(find tools/ue tools/vfx -maxdepth 1 -name '*.py' -newer /d/xgear_tools/vfx_r1/gj_$N.txt | head -1); fi
  [ -n "$NEW" ] && { echo "🔴 結果 gj_$N.txt は $NEW より古い = 使わない。別の札で回す"; exit 8; }
fi
# 🔴 一部だけ作る回（XG_X2_* / XG_PL_ONLY）は、起こす前に工程 30 の「済み」の印だけを無効にする: 印は中身のハッシュで付く = 材だけの回が印を付けた後、同じ元で系の回を起こすと「済み」で飛ばされ、何も作らずに rc=0 で終わった（2026-12-28 cont_c4）
if [ "$K" = cont ] && [ ! -e /d/xgear_tools/vfx_r1/gj_$N.txt ] && [ -n "$XG_X2_ONLY$XG_PL_ONLY" ]; then py -3 -X utf8 -c "import sys; sys.path.insert(0,'tools'); import xgear_cache; print('[印] 工程 30 の済みの印を無効にした:', xgear_cache.invalidate('30_build_cc_vfx2.py'))"; fi
[ -e /d/xgear_tools/vfx_r1/gj_$N.txt ] || $J start $N --dir $D -- bash tools/look/beta/board/run_ready.sh vfx_r1_$N $A | tail -1 | cut -c1-60
[ -e /d/xgear_tools/vfx_r1/gj_$N.txt ] || { echo "🔴 起きていない（包みが断った）= 待たずに終わる"; exit 5; }
$J wait $N --dir $D 560 | tail -1 | cut -c1-70
cat /d/xgear_tools/vfx_r1/gates/vfx_r1_$N.done 2>/dev/null
grep -n 'error\|エラー\|🔴' /d/xgear_tools/vfx_r1/gates/vfx_r1_$N.txt 2>/dev/null | head -20 | cut -c1-300
tail -3 /d/xgear_tools/vfx_r1/gates/vfx_r1_$N.txt 2>/dev/null | cut -c1-240
# 🔴 2026-12-29: 結果の印が rc=0 でなければ、最後の行も赤で終わる（最後の 1 行だけ見て、Python の失敗〔c63a・rc=5・PyErr 14〕を見落としかけた）
grep -q '^rc=0 ' /d/xgear_tools/vfx_r1/gates/vfx_r1_$N.done 2>/dev/null || { echo "🔴 失敗: $(cat /d/xgear_tools/vfx_r1/gates/vfx_r1_$N.done 2>/dev/null)"; exit 5; }
# 🔴 2026-12-23: 材の組み立ての失敗が 1 つでもあれば赤で終わる（content v1 は材 9 個が落ちていたのに rc=0 だった）
if [ "$K" = cont ]; then ME=$(LC_ALL=C grep -a -o 'X2MatErr=[0-9]*' /d/xgear_tools/vfx_r1/gates/vfx_r1_$N.done 2>/dev/null | cut -d= -f2); [ "${ME:-x}" = 0 ] || { echo "🔴 材の組み立ての失敗 = ${ME:-読めない}（前の壊れた材を読んだ行も数える = もう 1 回回して 0 を確かめる）"; exit 7; }
  # 仮の見えだけを作る回は、終わりの行を必ず読む（別の道を通った時に「通った」と読まない）
  if [ "$XG_PL_ONLY" = 1 ]; then cp /c/UE/XGear5/Saved/Logs/XGear5.log /d/xgear_tools/vfx_r1/gates/ue_$N.log 2>/dev/null; grep -a 'END（正常終了.*XG_PL_ONLY' /d/xgear_tools/vfx_r1/gates/ue_$N.log | tail -1 | cut -c1-260 | grep . || { echo "🔴 仮の見えの終わりの行が無い（UE のログ ue_$N.log）"; exit 6; }; fi
fi
