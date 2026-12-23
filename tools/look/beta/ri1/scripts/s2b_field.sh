#!/usr/bin/env bash
# RI1 段 2b: 場の外と中の速さ（台本 76）を 1 本回して、表を出す。1 回の呼び出しに 1 本（UE は 1 つだけ）。
#   使い方: s2b_field.sh solo <札> <型 0|1> <役> ["足す命令"]     1 台（実キーの口・約 2 分）
#           s2b_field.sh net  <札> <型 0|1> <役> ["足すサーバーの命令"]   サーバー + クライアント（往復 100 ms・約 3 分）
#   終わっていなければ同じ行をもう一度（待つだけ）。表 = tools/net/xgear_ri_field_speed.py（結果の写し = <出力>/speed.txt）
set -o pipefail   # 🔴 監査 2 巡目 気づき 2: 読む道具の赤がパイプで消えていた
cd "/c/Users/佐藤　陸/prismfall/prismfall" || exit 9
M=$1; T=$2; K=$3; R=$4; X="${5:-}"
D=C:/xgear_tools/ri1s2b; J="py -3 -X utf8 tools/xgear_job.py"
SS=96; SN=112; case "$X" in *"CCRiFieldC0 3"*) SS=56; SN=76;; esac   # 場ありの 3 回だけ（xgear.CCRiFieldC0 3）= 走らせる秒も短く
keys() { py -3 -c "
import sys
t0=float(sys.argv[1]); p=sys.argv[2] if len(sys.argv)>2 else ''; o=[]
for c in range(6):
    b=t0+13*c
    k=['w','w+space',''][c%3]
    o+=['m%.1f:%sctrl+b'%(b-0.3,p),'m%.1f:%s'%(b+2.2,(p+k).strip('+')),'m%.1f:%sctrl+b'%(b+9.2,p)]
print('|'.join(o))" "$1" "$2"; }   # 引数 2 = 押し続けるキー（形 A = shift+ = 向きの固定: 置き直しの後も手元の照準が前の向き = 台帳 C-441 ① = 斜めに走って壁に当たった）
# 🔴 網の監査 段 2b 1 巡目 気づき 4: 同じ札の結果が在れば黙って使っていた = 建て直した後に、前のビルドの結果を読んだ。実行ファイル・VFX の資産・HUD の絵（2 巡目 気づき 2）より古い結果なら断る
old() { local R=/c/xgear_tools/ri1s2b/gj_$1.txt U; [ -e "$R" ] || return 0
  for U in /c/UE/XGear5/Binaries/Win64/UnrealEditor-XGear5.dll "$(ls -t /c/UE/XGear5/Content/XGear/VFX/*.uasset 2>/dev/null | head -1)" "$(ls -t /c/UE/XGear5/Content/XGear/UI/CC/*.uasset 2>/dev/null | head -1)"; do
    [ -n "$U" ] && [ "$R" -ot "$U" ] && { echo "🔴 結果 gj_$1.txt は $(basename "$U") より古い = 前のビルドの結果 = 使わない。別の札で回す"; exit 8; }; done; return 0; }
started() { [ -e /c/xgear_tools/ri1s2b/gj_$N.txt ] || { echo "🔴 起きていない（包みが断った）= 待たずに終わる"; exit 5; }; }   # 🔴 断られたジョブを 560 秒待った（2026-12-23）
case "$M" in
  solo) N=fs_$T; O=/c/xgear_tools/ri1s2b/rt_fs_$T
        old $N; [ -e /c/xgear_tools/ri1s2b/gj_$N.txt ] || $J start $N --dir $D -- bash tools/look/beta/ri1/scripts/s2b_ritest.sh fs_$T $SS "xgear.CCIdleFwd 1, xgear.CCRuleTest 76, xgear.CCRi 7, xgear.CCMoveKind $K, xgear.CCRole $R, xgear.CCSpdLog 1, xgear.CCRiFieldT0 8, xgear.CCProtoKeysAt $(keys 8)${X:+, $X}" | tail -1 | cut -c1-60; started
        $J wait $N --dir $D 560 | tail -1 | cut -c1-80
        cat $O.done 2>/dev/null
        py -3 -X utf8 tools/net/xgear_ri_field_speed.py $O/ue.log --json $O/speed.json 2>&1 | tee $O/speed.txt;;
  net)  N=net_fs_$T; O=/c/xgear_tools/ri1s2b/gates/$N
        old $N; [ -e /c/xgear_tools/ri1s2b/gj_$N.txt ] || MSYS_NO_PATHCONV=1 $J start $N --dir $D -- py -3 -X utf8 tools/net/xgear_net_run.py --map /Game/XGear/Maps/XGear_CCK_HaloB --sec $SN --lag 100 --jitter 10 --res 1280x720 \
          --server-exec "xgear.CCMatch 1, xgear.CCBots 1, xgear.CCBotPlayer 0, xgear.CCRuleTest 76, xgear.CCRi 7, xgear.CCMoveKind $K, xgear.CCRole $R, xgear.CCJoinNoFree 1, xgear.CCSpdLog 1, xgear.CCRiFieldT0 28${X:+, $X}" \
          --client-exec "xgear.CCSpdLog 1, xgear.CCProtoKeysAt $(keys 28 shift+)" --out C:/xgear_tools/ri1s2b/gates/$N | tail -1 | cut -c1-60; started
        $J wait $N --dir $D 560 | tail -1 | cut -c1-80
        cat /c/xgear_tools/ri1s2b/gj_$N.done 2>/dev/null; tail -2 /c/xgear_tools/ri1s2b/gj_$N.txt | cut -c1-260
        py -3 -X utf8 tools/net/xgear_ri_field_speed.py $O/server.log $O/client.log --json $O/speed.json 2>&1 | tee $O/speed.txt;;
  *) echo "形が違う: $M"; exit 9;;
esac
