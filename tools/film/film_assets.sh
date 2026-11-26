#!/usr/bin/env bash
# 撮影用の資産を作る（1 本 = 1 ジョブ・UE のエディタを画面なしで起こす）。出力 = C:/xgear_tools/film/film_assets.txt・終わりの印 = .done
mkdir -p /c/xgear_tools/film
cp "/c/Users/佐藤　陸/prismfall/prismfall/tools/film/film_assets.py" /c/xgear_tools/film/film_assets.py
rm -f /c/xgear_tools/film/film_assets.done
"/c/Program Files/Epic Games/UE_5.7/Engine/Binaries/Win64/UnrealEditor-Cmd.exe" "C:\UE\XGear5\XGear5.uproject" "-ExecutePythonScript=C:/xgear_tools/film/film_assets.py" -stdout -unattended -nosplash > /c/xgear_tools/film/film_assets.txt 2>&1
echo "rc=$? $(date +%H:%M:%S) $(grep -a -c 'FILM-ASSET' /c/xgear_tools/film/film_assets.txt)" > /c/xgear_tools/film/film_assets.done
