#!/bin/bash
# D: 出撃の直後の 2 コマの「撮る / 撮らない」の対。違いは xgear.ShotSec の 9 と 10 だけ（出撃 = 約 9.3 秒）。使い方: dp.sh <札> <on|off>
cd "C:/Users/佐藤　陸/prismfall/prismfall" || exit 9
case "$2" in on) S="1;2;3;4;5;6;7;8;9;10;11;12;13";; pre) S="1;2;3;4;5;6;7;8.65;12;13";; off) S="1;2;3;4;5;6;7;12;13";; *) echo "on か off"; exit 9;; esac
bash D:/xgear_tools/vfx_off/dev/sh.sh "$1" 22 "xgear.CCPreSec 8, xgear.CCMoveKind 1, xgear.CCRole 1, xgear.ShotSec $S" 0 | tail -3 | cut -c1-160
py -3 -X utf8 D:/xgear_tools/vfx_off/dev/sortie.py --show "shot_$1/" | awk '/^---/ || /次まで +([4-9]|[1-9][0-9]+)）/' | cut -c1-200 | head -24
