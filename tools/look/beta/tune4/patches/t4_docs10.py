# -*- coding: utf-8 -*-
# tune4 の 2 つ目の追記: 網の監査 round f の直しを docs/97 §8g へ（分身の知らせの門・敵のドローンの門・透明の上限・状態の札）。1 回だけ当てる台本
import io

p = "docs/97_SFX_Record.md"
s = io.open(p, encoding="utf-8", newline="").read()


def rep(a, b):
    global s
    assert s.count(a) == 1, (s.count(a), a[:80])
    s = s.replace(a, b)


rep("| | 敵が分身を撃った | jammer_clone_misfire_enemy_boot4_x2（L）| 撃った本人の自機 | 割った本人だけ（網 = 持ち主だけの MisfireSeq・1.5 秒に 1 回まで）| hit_confirm と同じ力（× 0.635）| —（前は何も鳴らなかった）|",
    "| | 敵が分身を撃った | jammer_clone_misfire_enemy_boot4_x2（L）| 撃った本人の自機 | 割った本人だけ（網 = 持ち主だけの MisfireSeq・1.5 秒に 1 回まで・🔴 割った本人から分身へ見通しが在った時か本人のチームの印が付いた分身だけ = 網の監査 f D-1）| hit_confirm と同じ力（× 0.635）| —（前は何も鳴らなかった）|")
rep("| | E 飛んでいる間 | operator_E_drone_fly_loop_1（D）| ドローン（向きの部品）| 全員・3→45 m | drone −8 dB（× 0.355）| — |",
    "| | E 飛んでいる間 | operator_E_drone_fly_loop_1（D）| ドローン（向きの部品）| 味方のドローン = 全員・3→45 m / 🔴 敵のドローン = カメラからの見通しの内だけ（網の監査 f L-1 = 打ち上げの瞬間に操る機体の位置を壁越しに出さない）| drone −8 dB（× 0.355）| — |")
rep("| | E 当てている間 | operator_E_drone_laser_loop_1（L）| ドローン | 全員・3→40 m | drone −6 dB（× 0.437）| 当てられた本人の見られている音（張り付いた瞬間）|",
    "| | E 当てている間 | operator_E_drone_laser_loop_1（L）| ドローン | 全員・3→40 m（敵のドローンは見通しの内）| drone −6 dB（× 0.437）| 当てられた本人の見られている音（張り付いた瞬間）|")
rep("| | E 狙われた本人 | operator_E_drone_warn_enemy_2（M）| 自機 | 狙われた本人だけ（網 = SeenBits 4・25 m の内・2 秒おき）| tracked −6 dB（× 0.208）| — |",
    "| | E 狙われた本人 | operator_E_drone_warn_enemy_2（M）| 自機 | 狙われた本人だけ（網 = SeenBits 4・25 m 未満で入・27 m を越えて切・2 秒おき・壁越しでも = 狙われた事実は本人にだけ届けてよい・状態の札には出さない）| tracked −6 dB（× 0.208）| — |")
rep("| | 透明の間 | jammer_cloak_loop_2（M）| 透明の機体 | 本人・味方（3→30 m）・**敵は見通しの内・15 m の内・さらに −12 dB** | cloak_on −8 dB（× 0.214）| 透明の入りと切りの一発（cloak_on・cloak_off）|",
    "| | 透明の間 | jammer_cloak_loop_2（M）| 透明の機体 | 本人・味方（3→30 m）・**敵は見通しの内・15 m の内・さらに −12 dB**（🔴 上限はコードで固定・口はチートの口 = 網の監査 f D-3・Ric の判定待ち）| cloak_on −8 dB（× 0.214）| 透明の入りと切りの一発（cloak_on・cloak_off）|")
a = "- **重さ**（手元のゲームスレッド・`[CC-ROLE]` の行・資産の読み込みを除く）:"
rep(a, "- 🔴 **網の監査 round f（Opus・`tools/look/cc_final/net_audit_tune4_f.md`）= 直してから通す → 直した**: D-1 分身の知らせを `PopDecoy` で数え、見通しか印の在る時だけ（見送った数の計器 `[CC-ROLE-NET]`）/ D-2 状態の札はビット 1・2 だけ（ビット 4 は音だけ）/ D-3 透明の音の距離・大きさはチートの口 + コードで上限 / L-1 敵のドローンの音はカメラからの見通しの内 / L-2 ビット 4 に 2 m の戻りの幅 / L-3 台帳の書き手の見張り（`MisfireN`・`MisfireNextT` = XGearCCSkills.cpp だけ）+ 網の道具の陰性対照 2 つ（40 / 40）/ L-4 docs/86 §6 の透明の音の行。\n" + a)
io.open(p, "w", encoding="utf-8", newline="").write(s)
print("docs97 ok")
