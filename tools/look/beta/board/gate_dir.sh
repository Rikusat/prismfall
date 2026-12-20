#!/usr/bin/env bash
# 🔴 RI1 段 1c（Ric 2026-12-20 23:26）: ゲート・ビルド・content の結果の置き場を 1 か所で決める。
#   呼ぶ側が環境の値 XGEAR_GATE_DIR で渡す（例 C:/xgear_tools/ri1s1c/gates）= 段ごとに別の置き場。渡さなければ動かない。
#   C:/xgear_tools/board は使わない = DIST1（2026-12-19）で消した置き場と同じ名前（古い報告が指す枚の対応表 = C:/xgear_tools/board_ref/map.tsv）= 取り違える。
#   使う台本 = board/run_ready.sh・board/gate_p3a.sh・tune2/det_seed.sh。出す物 = その置き場の道（/c/… の形）1 行。断る時 = rc 2。
D="${XGEAR_GATE_DIR:-}"
if [ -z "$D" ]; then
  echo "🔴 結果の置き場が無い = 起こさない。XGEAR_GATE_DIR=C:/xgear_tools/<段の置き場>/gates を渡す（C:/xgear_tools/board は使わない = DIST1 で消した置き場と同じ名前）" >&2
  exit 2
fi
U="$(cygpath -u "$D")"; U="${U%/}"
case "$(printf '%s' "$U" | tr 'A-Z' 'a-z')" in
  */xgear_tools/board|*/xgear_tools/board/*)
    echo "🔴 置き場 $D は使わない = DIST1 で消した置き場と同じ名前。C:/xgear_tools/<段の置き場>/gates を渡す" >&2
    exit 2 ;;
esac
mkdir -p "$U" || exit 2
printf '%s\n' "$U"
