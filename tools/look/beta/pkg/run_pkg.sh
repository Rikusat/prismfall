#!/usr/bin/env bash
# 配る版（Development・Win64）を作って測る 1 本 = 1 ジョブ（Ric 2026-11-24 指示 7 = 外す前と後の大きさと時間）。
#   引数 1 = 札（出力 C:/xgear_tools/pkg/<札>.txt と .done）/ 残り = BuildCookRun に足す引数（任意）
#   🔴 Cook と梱包のマップは UE の設定（Config/DefaultGame.ini の ProjectPackagingSettings）に従う = 前 = 指定なし（全部のマップ）/ 後 = ハローベイスンだけ。
#   測る物: 工程ごとの秒（UAT の記録）・Cook の出力の大きさ・梱包（Staged）の大きさ・pak の大きさ。
#   🔴 前の Cook の出力が残っていると梱包に混ざる = 始める前に Saved/Cooked/Windows と Saved/StagedBuilds/Windows を札の名前で退避（消さない）。
cd "/c/Users/佐藤　陸/prismfall/prismfall" || exit 9
T="$1"; shift
O="/c/xgear_tools/pkg"; mkdir -p "$O"
# 🔴 PKG1（2026-12-18）: 出す所の守り = 既定の置き場と、足した引数の -stagingdirectory= を、起こす前に消さない置き場と比べる（tools/ue/pkg_guard.py）
SD='C:\UE\XGear5\Saved\StagedBuilds'
for A in "$@"; do case "$A" in -stagingdirectory=*) SD="${A#-stagingdirectory=}";; esac; done
py -3 -X utf8 tools/ue/pkg_guard.py "$SD" > "$O/$T.guard.txt" 2>&1 || { cat "$O/$T.guard.txt"; exit 6; }
[ "${PKG_GUARD_ONLY:-0}" = "1" ] && { cat "$O/$T.guard.txt"; echo "rc=0 PKG_GUARD_ONLY = 守りだけ（UAT は起こしていない）"; exit 0; }
rm -f "$O/$T.done"
P=/c/UE/XGear5/Saved
STAMP=$(date +%m%d_%H%M)
[ -d "$P/Cooked/Windows" ] && mv "$P/Cooked/Windows" "$P/Cooked/Windows_old_$STAMP"
[ -d "$P/StagedBuilds/Windows" ] && mv "$P/StagedBuilds/Windows" "$P/StagedBuilds/Windows_old_$STAMP"
T0=$(date +%s)
MSYS_NO_PATHCONV=1 "/c/Program Files/Epic Games/UE_5.7/Engine/Build/BatchFiles/RunUAT.bat" BuildCookRun \
  "-project=C:\\UE\\XGear5\\XGear5.uproject" -noP4 -platform=Win64 -clientconfig=Development \
  -build -cook -stage -pak -nocompileeditor -utf8output -unattended "$@" > "$O/$T.txt" 2>&1
rc=$?
T1=$(date +%s)
CK=$(du -sb "$P/Cooked/Windows" 2>/dev/null | cut -f1)
ST=$(du -sb "$P/StagedBuilds/Windows" 2>/dev/null | cut -f1)
PK=$(find "$P/StagedBuilds/Windows" -name "*.pak" -o -name "*.ucas" -o -name "*.utoc" 2>/dev/null | xargs -r du -cb 2>/dev/null | tail -1 | cut -f1)
NM=$(grep -a -c "LogCook: Display: Cooking /Game/.*\.umap\|Cooking .*\.umap" "$O/$T.txt")
echo "rc=$rc $(date +%H:%M:%S) 秒=$((T1 - T0)) cooked_bytes=${CK:-0} staged_bytes=${ST:-0} pak_bytes=${PK:-0} umap_lines=$NM" > "$O/$T.done"
