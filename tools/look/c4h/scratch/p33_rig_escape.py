# -*- coding: utf-8 -*-
# C-4H 段 3 p33（その場で当てた内容の控え = 2026-11-17 18:5x に heredoc で適用済み。再実行しない）
#   行列のリグ: ① 縁に支えられて 0.6 秒 = 人の抜け方（口の中心へ舵を切って押す・7 秒まで）② ブーストの助走を 110m → 62m（計器が縁の前で切れていた）
#   ③ 葉の車線から全開の帯を 12 m/s 以上（車線から口へは横 3.5m 寄る = 縁で 14〜16 m/s が実測）④ 試しの結果に「人の抜け方」を書く
#   変更点（XGearCCGameMode.h / .cpp）:
#     h:  float HatchT ... HatchSupT = 0.f, HatchEscT = -1.f;
#     c1: lane の帯 15 → 12・名前「葉の車線から全開」
#     c2: boost の始め 110 → 62
#     c3: 置くときに HatchSupT・HatchEscT を戻す
#     c4: 段 3（落ちている）に人の抜け方（HatchSupT > 0.6 → 口の中心へ舵・0.6 の押し）・待ちを 5 → 7 秒
#     c5: 結果の行に「縁に支えられたので口の中心へ舵を切った（%.1f 秒）」
raise SystemExit("applied inline on 2026-11-17 (see header); kept as a record only")
