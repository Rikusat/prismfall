#!/usr/bin/env bash
# 出荷の版で撮るリグが退けられる証人（Ric 2026-11-25 の 4 = 前回「判断できない」とした物）。段ごとに 1 ジョブ（鎖にしない）。
#   引数 1 = 段: pkg（出荷の版を作る = 最小の Cook = ハローベイスンだけ・置き場 C:/xgear_tools/pkg_ship）
#                 wit（作った出荷の版で証人 2 本 = ① コンソールの道 -XGearCvarWitness ② -ExecCmds の道 -XGearCvarWitnessLate）
#                 dev（陽性対照 = エディタの -game で ② と同じ引数 = 開発の版では効くこと）
#   出力: C:/xgear_tools/pkg/ship_<段>.txt と .done・証人の中身 = C:/xgear_tools/pkg/ship_wit/
#   🔴 -ExecCmds に入れる口: cheat の口 = 撮るリグと監査の口（xgear.CCShotPair・CCShotMenus・CCHudAuditBad・CCHudPartHide・CCShotDarkEV）/
#      対照 = cheat でない口（xgear.CCShotEvery = 撮るリグの定期の枚・置ける）。対照が変われば -ExecCmds は走った = cheat の口が変わらないのは閉じているから
cd "/c/Users/佐藤　陸/prismfall/prismfall" || exit 9
K="$1"
O="/c/xgear_tools/pkg"; W="$O/ship_wit"; mkdir -p "$O" "$W"
# 🔴 PKG1（2026-12-18）: 出す所の守り（UAT に渡す字そのものを、起こす前に消さない置き場と比べる = tools/ue/pkg_guard.py）。
#    前の結果の札（.done）を消すより前に置く（守りの陰性対照を回した時に、前の ship_pkg.done を消してしまった = REPORT_pkg1.md §6）
SD="${PKG_STAGE:-C:\\xgear_tools\\pkg_ship}"
if [ "$K" = "pkg" ]; then
  py -3 -X utf8 tools/ue/pkg_guard.py "$SD" > "$O/ship_pkg.guard.txt" 2>&1 || { cat "$O/ship_pkg.guard.txt"; exit 6; }
  [ "${PKG_GUARD_ONLY:-0}" = "1" ] && { cat "$O/ship_pkg.guard.txt"; echo "rc=0 PKG_GUARD_ONLY = 守りだけ（UAT は起こしていない）"; exit 0; }
fi
rm -f "$O/ship_$K.done"
CMDS="xgear.CCShotEvery 7, xgear.CCShotPair 9, xgear.CCShotMenus 31, xgear.CCHudAuditBad 7, xgear.CCHudPartHide 1, xgear.CCShotDarkEV -9"
EXE="/c/xgear_tools/pkg_ship/Windows/XGear5/Binaries/Win64/XGear5-Win64-Shipping.exe"
T0=$(date +%s)
case "$K" in
  pkg)
    P=/c/UE/XGear5/Saved; STAMP=$(date +%m%d_%H%M)
    # 前の Cook の出力が混ざらないように退避（消さない = run_pkg.sh と同じ）
    [ -d "$P/Cooked/Windows" ] && mv "$P/Cooked/Windows" "$P/Cooked/Windows_old_$STAMP"
    [ -d /c/xgear_tools/pkg_ship ] && mv /c/xgear_tools/pkg_ship "/c/xgear_tools/pkg_ship_old_$STAMP"
    MSYS_NO_PATHCONV=1 "/c/Program Files/Epic Games/UE_5.7/Engine/Build/BatchFiles/RunUAT.bat" BuildCookRun \
      "-project=C:\\UE\\XGear5\\XGear5.uproject" -noP4 -platform=Win64 -clientconfig=Shipping \
      -build -cook -stage -pak -nocompileeditor -utf8output -unattended \
      -map=/Game/XGear/Maps/XGear_CCK_HaloB "-stagingdirectory=$SD" > "$O/ship_pkg.txt" 2>&1
    rc=$?
    ls -la "$EXE" >> "$O/ship_pkg.txt" 2>&1 || rc=$((rc + 1)) ;;
  wit)
    rm -f "$W/console.txt" "$W/late.txt"
    # ① コンソールの道（エンジンの初期化の直後に cheat の口を全部 +1 してみて戻す・終わる）
    MSYS_NO_PATHCONV=1 timeout 240 "$EXE" -windowed -ResX=1280 -ResY=720 "-XGearCvarWitness=C:/xgear_tools/pkg/ship_wit/console.txt" > "$O/ship_wit.txt" 2>&1
    r1=$?
    # ② -ExecCmds の道（試合の世界が始まって 4 秒の後に、置きたい値と今の値を書いて終わる）
    MSYS_NO_PATHCONV=1 timeout 300 "$EXE" -windowed -ResX=1280 -ResY=720 "-XGearCvarWitnessLate=C:/xgear_tools/pkg/ship_wit/late.txt" "-ExecCmds=$CMDS" >> "$O/ship_wit.txt" 2>&1
    r2=$?
    echo "① rc=$r1 ② rc=$r2" >> "$O/ship_wit.txt"
    head -1 "$W/console.txt" >> "$O/ship_wit.txt" 2>/dev/null
    cat "$W/late.txt" >> "$O/ship_wit.txt" 2>/dev/null
    rc=0; [ -s "$W/console.txt" ] || rc=1; [ -s "$W/late.txt" ] || rc=$((rc + 2)) ;;
  dev)
    rm -f "$W/late_dev.txt"
    MSYS_NO_PATHCONV=1 timeout 400 "/c/Program Files/Epic Games/UE_5.7/Engine/Binaries/Win64/UnrealEditor.exe" "C:\\UE\\XGear5\\XGear5.uproject" /Game/XGear/Maps/XGear_CCK_HaloB \
      -game -windowed -ResX=1280 -ResY=720 -nosplash "-XGearCvarWitnessLate=C:/xgear_tools/pkg/ship_wit/late_dev.txt" "-ExecCmds=$CMDS" > "$O/ship_dev.txt" 2>&1
    rc=$?
    cat "$W/late_dev.txt" >> "$O/ship_dev.txt" 2>/dev/null
    [ -s "$W/late_dev.txt" ] || rc=$((rc + 2)) ;;
  *) echo "段の名前が違う: $K"; rc=9 ;;
esac
echo "rc=$rc $(date +%H:%M:%S) 秒=$(( $(date +%s) - T0 ))" > "$O/ship_$K.done"
