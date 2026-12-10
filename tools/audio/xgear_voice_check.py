# -*- coding: utf-8 -*-
"""Ric が用意した声・アナウンスの原本（assets/audio/cc/voice/）の受け入れ + 表（data/audio/cc_voice_manifest.json）。
   見る物: 形式（48 kHz / 16 bit / mono）・長さ・頭（ピーク dBFS）・頭と尻の無音（−60 dBFS 未満の続き）・頭と尻の標本の大きさ（0 から始まらない = プチの元）・直流・
           隣どうしの標本の跳び（最大・プチの目安）。
   py -3 -I -X utf8 tools/audio/xgear_voice_check.py            # 受け入れの表を出す
   py -3 -I -X utf8 tools/audio/xgear_voice_check.py --write    # 表（sha256・長さ・頭）を書く
   py -3 -I -X utf8 tools/audio/xgear_voice_check.py --mix <撃破の音.wav>   # 撃破の音と同時に鳴らした時の頭と大きさ（重ねの確かめ）"""
import array, hashlib, json, math, os, sys, wave
sys.stdout.reconfigure(encoding="utf-8")
REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
DIR = os.path.join(REPO, "assets", "audio", "cc", "voice")
MAN = os.path.join(REPO, "data", "audio", "cc_voice_manifest.json")
# 役（0 = 朝と昼 / 1 = 夕焼け / 2 = 夜）= Ric 2026-12-08 の追記
# 役: kind = kill（撃破のボイス・slot 0 朝と昼 / 1 夕焼け / 2 夜）/ sfx（効果音）/ vo（試合のアナウンス）。key = C++ が読む鍵。len = 長さの線 ms（None = 見ない）・pk = 頭の線 dBFS（下, 上）
WANT = [("XGEAR_kill_FrameDown_v2_TB_R1", 0, "撃破のボイス: 朝と昼（試合の 0:00〜3:00）", "kill", "kill_day", (700, 770), (-99, -3)),
        ("XGEAR_kill_FrameDown_v2_TC_R1", 1, "撃破のボイス: 夕焼け（3:00〜5:00）", "kill", "kill_sunset", (700, 770), (-99, -3)),
        ("XGEAR_kill_FrameDown_v2_TA_R1", 2, "撃破のボイス: 夜（5:00〜・終盤）", "kill", "kill_night", (700, 770), (-99, -3)),
        # 🔴 Ric 2026-12-09 07:36〜07:41（docs/78 §5z-22）: 連続キルの声（空で切り替えない・5 キル目からは 4 キルの声）
        ("XGEAR_kill_x2_TwoFramesDown_K2A_1", 3, "連続キルの声: 2 キル（Two frames down.）", "kill", "kill_x2", (850, 1050), (-99, -3)),
        ("XGEAR_kill_x3_ThreeFramesDown_K3A_2", 4, "連続キルの声: 3 キル（Three frames down!）", "kill", "kill_x3", (850, 1050), (-99, -3)),
        ("XGEAR_kill_x4_FourFramesDown_K4C_2", 5, "連続キルの声: 4 キルから（Four frames down!）", "kill", "kill_x4", (850, 1050), (-99, -3)),
        # 🔴 Ric 2026-12-09 07:47〜08:24（docs/78 §5z-23）: 撃破の音の型の部品（金属音 = 0 秒・祝福の結晶と和音 = 0.8 秒に声と同時）。2〜4 キル = 1 キルの音の音程を +2 / +4 / +7 半音。見本（XGEAR_kill_template_ref_x*_dry）は取り込まない = 物差し
        ("XGEAR_kill_sfx_x1_metal", 0, "撃破の音の型: 1 キル・金属音", "ktpl", "ktpl_1_metal", (500, 1300), (-9, -3)),
        ("XGEAR_kill_sfx_x1_celebrate_crystal", 0, "撃破の音の型: 1 キル・祝福（結晶の粒）", "ktpl", "ktpl_1_celebrate_crystal", (500, 1300), (-9, -3)),
        ("XGEAR_kill_sfx_x1_celebrate_chord", 0, "撃破の音の型: 1 キル・祝福（和音）", "ktpl", "ktpl_1_celebrate_chord", (500, 1300), (-9, -3)),
        ("XGEAR_kill_sfx_x2_metal", 1, "撃破の音の型: 2 キル・金属音", "ktpl", "ktpl_2_metal", (500, 1300), (-9, -3)),
        ("XGEAR_kill_sfx_x2_celebrate_crystal", 1, "撃破の音の型: 2 キル・祝福（結晶の粒）", "ktpl", "ktpl_2_celebrate_crystal", (500, 1300), (-9, -3)),
        ("XGEAR_kill_sfx_x2_celebrate_chord", 1, "撃破の音の型: 2 キル・祝福（和音）", "ktpl", "ktpl_2_celebrate_chord", (500, 1300), (-9, -3)),
        ("XGEAR_kill_sfx_x3_metal", 2, "撃破の音の型: 3 キル・金属音", "ktpl", "ktpl_3_metal", (500, 1300), (-9, -3)),
        ("XGEAR_kill_sfx_x3_celebrate_crystal", 2, "撃破の音の型: 3 キル・祝福（結晶の粒）", "ktpl", "ktpl_3_celebrate_crystal", (500, 1300), (-9, -3)),
        ("XGEAR_kill_sfx_x3_celebrate_chord", 2, "撃破の音の型: 3 キル・祝福（和音）", "ktpl", "ktpl_3_celebrate_chord", (500, 1300), (-9, -3)),
        ("XGEAR_kill_sfx_x4_metal", 3, "撃破の音の型: 4 キルから・金属音", "ktpl", "ktpl_4_metal", (500, 1300), (-9, -3)),
        ("XGEAR_kill_sfx_x4_celebrate_crystal", 3, "撃破の音の型: 4 キルから・祝福（結晶の粒）", "ktpl", "ktpl_4_celebrate_crystal", (500, 1300), (-9, -3)),
        ("XGEAR_kill_sfx_x4_celebrate_chord", 3, "撃破の音の型: 4 キルから・祝福（和音）", "ktpl", "ktpl_4_celebrate_chord", (500, 1300), (-9, -3)),
        ("XGEAR_sfx_defender_shotgun_fire_2", 0, "効果音: ディフェンダーのショットガンの発射", "sfx", "shotgun", None, (-9, -3)),
        ("XGEAR_sfx_hit_confirm_2", 0, "効果音: 自分の弾が当たった確定音（Ric の追記の名前は _1・置かれたのは _2）", "sfx", "hit", None, (-9, -3)),
        ("XGEAR_sfx_operator_strike_warning_1", 0, "効果音: 衛星攻撃の予告（2.0 秒）", "sfx", "bar_warn", (1900, 2050), (-9, -3)),
        ("XGEAR_sfx_operator_strike_impact_1", 0, "効果音: 衛星攻撃の着弾", "sfx", "bar_land", None, (-9, -3)),
        ("XGEAR_sfx_support_speedpad_deploy_1", 0, "効果音: 加速パネルを置いた", "sfx", "pan_place", None, (-9, -3)),
        ("XGEAR_sfx_support_speedpad_boost_2", 0, "効果音: 加速パネルで加速した", "sfx", "pan_boost", None, (-9, -3)),
        ("XGEAR_vo_match_start_CombatEngaged_2", 0, "アナウンス: 試合開始", "vo", "vo_start", None, (-99, -1)),
        ("XGEAR_vo_core_secured_CoreSecured_2", 0, "アナウンス: 自分のチームがコアを取った", "vo", "vo_core_up", None, (-99, -1)),
        ("XGEAR_vo_core_lost_CoreLost_1", 0, "アナウンス: 自分のチームがコアを取られた", "vo", "vo_core_down", None, (-99, -1)),
        ("XGEAR_vo_one_minute_OneMinuteRemaining_2", 0, "アナウンス: 残り 1 分", "vo", "vo_1min", None, (-99, -1)),
        ("XGEAR_vo_victory_MissionCompleteVictory_1", 0, "アナウンス: 勝利", "vo", "vo_win", None, (-99, -1)),
        ("XGEAR_vo_defeat_MissionFailedDefeat_1", 0, "アナウンス: 敗北", "vo", "vo_lose", None, (-99, -1)),
        # 🔴 Ric 2026-12-09 14:40〜17:27（docs/78 §5z-25）: 試合の合図（ElevenLabs・Ric の有料プラン・48 kHz / 16 bit / mono・頭 −6 dBFS）。声 = ElevenLabs の既定の声 Brian（男性）を言葉ごとに切った物。
        #    見本 XGEAR_countdown_ref_sequence_v2 は表に入れない（取り込まない = 間と音量の物差し）。v1 の XGEAR_countdown_ref_sequence は古い = 使わない（原本として置いてあるだけ）
        ("XGEAR_vo_countdown_3_Three_Brian1", 3, "試合の合図: 秒読みの声 3（男性）", "cue", "cue_vo3", (400, 700), (-9, -3)),
        ("XGEAR_vo_countdown_2_Two_Brian1", 2, "試合の合図: 秒読みの声 2（男性）", "cue", "cue_vo2", (400, 700), (-9, -3)),
        ("XGEAR_vo_countdown_1_One_Brian1", 1, "試合の合図: 秒読みの声 1（男性）", "cue", "cue_vo1", (400, 700), (-9, -3)),
        ("XGEAR_sfx_countdown_tick_B1_3", 0, "試合の合図: 秒読みの音（声と同時・× 0.550）", "cue", "cue_tick", (400, 700), (-9, -3)),
        ("XGEAR_sfx_countdown_go_S0_4", 0, "試合の合図: 0 の合図（× 0.700）", "cue", "cue_go", (900, 1100), (-9, -3)),
        ("XGEAR_vo_match_start_CombatEngaged_Brian_CB1", 0, "試合の合図: 試合開始の声（男性・0 の合図の 0.7 秒後）", "cue", "cue_start", (1000, 1500), (-9, -3)),
        ("XGEAR_sfx_match_end_X2_3", 0, "試合の合図: 終了の音（決着の 1 打の替わり・3 秒・× 1.261）", "cue", "cue_end", (2900, 3100), (-9, -3)),
        # 🔴 Ric 2026-12-09 18:43〜19:28（docs/78 §5z-26）: ロール別の銃声とスキルの音（ElevenLabs Sound Effects v3・Ric の有料プラン・48 kHz / 16 bit / ステレオ・頭 −6 dBFS・32 本）。
        #    取り込みは 1 本にした物だけ（MONO の表 = L 左だけ / M 左右を足す）= 資産の名前 <名前>_L / <名前>_M
        ("XGEAR_sfx_assault_fire_1", 0, "アサルト: 射撃（1 発ごとに音程 ±2%・音量 ±1 dB の揺らぎ）", "role", "role_assault_fire", None, (-9, -3)),
        ("XGEAR_sfx_assault_Q_turbo_ignite_3", 0, "アサルト: Q 発動の瞬間", "role", "role_assault_q_ignite", None, (-9, -3)),
        ("XGEAR_sfx_assault_Q_ground_friction_loop_3", 0, "アサルト: Q の間に地面を進んでいる時（ループ・小さめ −6 dB）", "role", "role_assault_q_friction", None, (-9, -3)),
        ("XGEAR_sfx_assault_E_charge_2", 0, "アサルト: E 発動の瞬間", "role", "role_assault_e_charge", None, (-9, -3)),
        ("XGEAR_sfx_assault_E_burn_loop_1", 0, "アサルト: E の間（ループ）", "role", "role_assault_e_burn", None, (-9, -3)),
        ("XGEAR_sfx_assault_F_roar_glass_4", 0, "アサルト: F", "role", "role_assault_f_roar", None, (-9, -3)),
        ("XGEAR_sfx_support_fire_4", 0, "サポート: 射撃（アサルトより軽く・遅い）", "role", "role_support_fire", None, (-9, -3)),
        ("XGEAR_sfx_support_Q_panel_set_3", 0, "サポート: Q パネルを置く時（前の speedpad_deploy_1 の替わり）", "role", "role_support_q_set", None, (-9, -3)),
        ("XGEAR_sfx_support_Q_panel_boost_2", 0, "サポート: Q 踏んで加速した時（前の speedpad_boost_2 の替わり）", "role", "role_support_q_boost", None, (-9, -3)),
        ("XGEAR_sfx_support_E_static_loop_1", 0, "サポート: E 麻痺のビームを当てている間（ループ）", "role", "role_support_e_static", None, (-9, -3)),
        ("XGEAR_sfx_support_E_target_short_3", 0, "サポート: E 当てられた相手の位置から", "role", "role_support_e_target", None, (-9, -3)),
        ("XGEAR_sfx_support_F_field_open_4", 0, "サポート: F 回復フィールドを開いた時", "role", "role_support_f_open", None, (-9, -3)),
        ("XGEAR_sfx_support_F_field_calm_loop_2", 0, "サポート: F 中に居る機体だけに居る間（ループ）", "role", "role_support_f_calm", None, (-9, -3)),
        ("XGEAR_sfx_jammer_fire_1", 0, "ジャマー: 射撃（軽め・遅め）", "role", "role_jammer_fire", None, (-9, -3)),
        ("XGEAR_sfx_jammer_Q_error_1", 0, "ジャマー: Q", "role", "role_jammer_q", None, (-9, -3)),
        ("XGEAR_sfx_jammer_E_robot_boot_3", 0, "ジャマー: E 分身", "role", "role_jammer_e", None, (-9, -3)),
        ("XGEAR_sfx_jammer_F_robots_boot_3", 0, "ジャマー: F", "role", "role_jammer_f", None, (-9, -3)),
        ("XGEAR_sfx_jammer_cloak_loop_2", 0, "ジャマー: 透明の間（透明の機体の位置から・相手には小さめ・ループ）", "role", "role_jammer_cloak", None, (-9, -3)),
        ("XGEAR_sfx_jammer_clone_misfire_enemy_boot4_x2", 0, "ジャマー: 敵が分身を撃った時（撃った敵の本人だけ）", "role", "role_jammer_misfire", None, (-9, -3)),
        ("XGEAR_sfx_operator_fire_mortar_2", 0, "オペレーター: 射撃（迫撃砲のポン）", "role", "role_operator_fire", None, (-9, -3)),
        ("XGEAR_sfx_operator_Q_scan_ping_1", 0, "オペレーター: Q スキャンを始めた時", "role", "role_operator_q_scan", None, (-9, -3)),
        ("XGEAR_sfx_operator_Q_target_found_ping_2", 0, "オペレーター: Q 敵を特定した時", "role", "role_operator_q_found", None, (-9, -3)),
        ("XGEAR_sfx_operator_E_drone_deploy_4", 0, "オペレーター: E ドローンを出す時", "role", "role_operator_e_deploy", None, (-9, -3)),
        ("XGEAR_sfx_operator_E_drone_fly_loop_1", 0, "オペレーター: E 飛んでいる間（ドローンの位置・向きで位相・ループ）", "role", "role_operator_e_fly", None, (-9, -3)),
        ("XGEAR_sfx_operator_E_drone_laser_loop_1", 0, "オペレーター: E 敵に当てている間（ループ）", "role", "role_operator_e_laser", None, (-9, -3)),
        ("XGEAR_sfx_operator_E_drone_warn_enemy_2", 0, "オペレーター: E 狙われた敵の本人だけ・ドローンが近づいた時", "role", "role_operator_e_warn", None, (-9, -3)),
        ("XGEAR_sfx_defender_Q_rockwall_4", 0, "ディフェンダー: Q 壁が迫る間（壁の位置）", "role", "role_defender_q", None, (-9, -3)),
        ("XGEAR_sfx_defender_E_dome_deploy_1", 0, "ディフェンダー: E ドームを張った時", "role", "role_defender_e_deploy", None, (-9, -3)),
        ("XGEAR_sfx_defender_E_dome_hum_loop_3", 0, "ディフェンダー: E 張っている間（ドームの位置・ループ）", "role", "role_defender_e_hum", None, (-9, -3)),
        ("XGEAR_sfx_defender_E_dome_enter_4", 0, "ディフェンダー: E 機体がドームに入った瞬間（その機体の本人）", "role", "role_defender_e_enter", None, (-9, -3)),
        ("XGEAR_sfx_defender_F_ground_slam_4", 0, "ディフェンダー: F", "role", "role_defender_f_slam", None, (-9, -3)),
        ("XGEAR_sfx_defender_F_heavy_damage_2", 0, "ディフェンダー: F を受けた機体の位置から", "role", "role_defender_f_hit", None, (-9, -3)),
        # 🔴 Ric 2026-12-09 23:30〜23:55（docs/78 §5z-27）: 右クリックの音 9 本（ElevenLabs Sound Effects v3・Ric の有料プラン・48 kHz / 16 bit / ステレオ・頭 −6 dBFS）。MONO の S = ステレオのまま
        ("XGEAR_sfx_assault_RMB_scope_deploy_4", 0, "アサルト 右クリック: スコープを開いた時（耳元 2D = この音だけ）", "role", "rmb_assault_scope", None, (-9, -3)),
        ("XGEAR_sfx_defender_RMB_barrier_deploy_4", 0, "ディフェンダー 右クリック: バリアを張った時（自分の機体の位置から）", "role", "rmb_defender_barrier", None, (-9, -3)),
        ("XGEAR_sfx_defender_RMB_barrier_block_4", 0, "ディフェンダー 右クリック: バリアが弾を止めた時（当たった位置から・間と同時の数を絞る）", "role", "rmb_defender_block", None, (-9, -3)),
        ("XGEAR_sfx_operator_RMB_lift_4", 0, "オペレーター 右クリック: 飛んで上がり始めた時", "role", "rmb_operator_lift", None, (-9, -3)),
        ("XGEAR_sfx_operator_RMB_flight_loop_3", 0, "オペレーター 右クリック: 飛んでいる間（自分の機体の位置から・ループ）", "role", "rmb_operator_flight", None, (-9, -3)),
        ("XGEAR_sfx_operator_RMB_point_mark_2", 0, "オペレーター 右クリック: 着地の点を指した時", "role", "rmb_operator_mark", None, (-9, -3)),
        ("XGEAR_sfx_operator_RMB_land_1", 0, "オペレーター 右クリック: 着地した時", "role", "rmb_operator_land", None, (-9, -3)),
        ("XGEAR_sfx_jammer_RMB_invisible_loop_4", 0, "ジャマー 右クリック: インビジブルの間（ジャマーの位置から・相手には小さめ・ループ）", "role", "rmb_jammer_invisible", None, (-9, -3)),
        ("XGEAR_sfx_support_RMB_heal_spring_loop_3", 0, "サポート 右クリック: 回復ビームを当てている間（回復している本人と、回復されている味方の本人の両方・ループ）", "role", "rmb_support_heal", None, (-9, -3)),
        # 🔴 tune5 旧の音の差し替え 1 回目（docs/78 §5z-28・Ric 2026-12-10 09:58〜10:12）: ElevenLabs Sound Effects v3（Ric の有料プラン）20 本 + それを加工した 8 本（名前に D）・48 kHz / 16 bit / ステレオ・頭 −6 dBFS・28 本。番号 = tools/look/beta/tune5/SFX_inventory.md の表 1
        ("XGEAR_sfx_respawn_N27_4", 0, "旧の音の差し替え 1 回目: 27 復帰した（リスポーン・自機）", "rep1", "rep1_respawn", None, (-9, -3)),
        ("XGEAR_sfx_core_capture_warn_N19_2", 0, "旧の音の差し替え 1 回目: 19 相手がこちらのコアを制圧している（新しく足す・取られる側のチームに相手の進み 10% ごと・段ごとに少し速く高く・自機）", "rep1", "rep1_capwarn", None, (-9, -3)),
        ("XGEAR_sfx_core_lost_N21_1", 0, "旧の音の差し替え 1 回目: 21 拠点を取られた（効果音・高台・声 Core lost は前のまま）", "rep1", "rep1_caplost", None, (-9, -3)),
        ("XGEAR_sfx_core_taken_N20_2", 0, "旧の音の差し替え 1 回目: 20 拠点を取った（効果音・高台・声 Core secured は前のまま）", "rep1", "rep1_captaken", None, (-9, -3)),
        ("XGEAR_sfx_cap_tick_N18_4", 0, "旧の音の差し替え 1 回目: 18 味方が制圧を進めている（10% ごと・1 段ごとに半音上げる仕組みはそのまま・自機）", "rep1", "rep1_captick", None, (-9, -3)),
        ("XGEAR_sfx_hit_taken_from_assault_N23_1", 0, "旧の音の差し替え 1 回目: 23 被弾（撃ってきた相手 = アサルト・自機）", "rep1", "rep1_hit_as", None, (-9, -3)),
        ("XGEAR_sfx_hit_taken_from_defender_N23_2", 0, "旧の音の差し替え 1 回目: 23 被弾（撃ってきた相手 = ディフェンダー・散弾 1 発につき 1 回だけ）", "rep1", "rep1_hit_de", None, (-9, -3)),
        ("XGEAR_sfx_hit_taken_from_support_N23_3", 0, "旧の音の差し替え 1 回目: 23 被弾（撃ってきた相手 = サポート）", "rep1", "rep1_hit_su", None, (-9, -3)),
        ("XGEAR_sfx_hit_taken_from_jammer_N23_4", 0, "旧の音の差し替え 1 回目: 23 被弾（撃ってきた相手 = ジャマー・分身の弾も）", "rep1", "rep1_hit_ja", None, (-9, -3)),
        ("XGEAR_sfx_hit_taken_from_operator_N23op_2", 0, "旧の音の差し替え 1 回目: 23 被弾（撃ってきた相手 = オペレーター）", "rep1", "rep1_hit_op", None, (-9, -3)),
        ("XGEAR_sfx_hit_surface_N37_4", 0, "旧の音の差し替え 1 回目: 37 自分の弾が面に当たった（その位置・鳴らすたびに音程 ±3%）", "rep1", "rep1_hitsurf", None, (-9, -3)),
        ("XGEAR_sfx_boost_N35_1", 0, "旧の音の差し替え 1 回目: 35 ブースト（自機）", "rep1", "rep1_boost", None, (-9, -3)),
        ("XGEAR_sfx_killed_N26_2", 0, "旧の音の差し替え 1 回目: 26 倒された（自分・自機）", "rep1", "rep1_killed", None, (-9, -3)),
        ("XGEAR_sfx_deny_N36_4", 0, "旧の音の差し替え 1 回目: 36 使えない（再使用中・封印中・EN 切れ・Q のパネルが置けない・自機）", "rep1", "rep1_deny", None, (-9, -3)),
        ("XGEAR_sfx_ult_ready_N34_3", 0, "旧の音の差し替え 1 回目: 34 奥の手（F）がたまった（自機）", "rep1", "rep1_ult", None, (-9, -3)),
        ("XGEAR_sfx_endgame_warn_N09_1", 0, "旧の音の差し替え 1 回目: 9 終盤の予告（高台）", "rep1", "rep1_endwarn", None, (-9, -3)),
        ("XGEAR_sfx_overtime_N11_3", 0, "旧の音の差し替え 1 回目: 11 延長に入った（高台）", "rep1", "rep1_overtime", None, (-9, -3)),
        ("XGEAR_sfx_bridge_warn_N17_4", 0, "旧の音の差し替え 1 回目: 17 可動橋が倒れ始めた（知らせ・高台・基本）", "rep1", "rep1_bridge", None, (-9, -3)),
        ("XGEAR_sfx_bridge_warn_in_core_N17_1", 0, "旧の音の差し替え 1 回目: 17 可動橋が倒れ始めた（知らせ・聞く人の機体がコアの中の時はこちらだけ）", "rep1", "rep1_bridge_core", None, (-9, -3)),
        ("XGEAR_sfx_bridge_fall_N60_2", 0, "旧の音の差し替え 1 回目: 60 可動橋が倒れる動き（橋の位置）", "rep1", "rep1_bridgefall", None, (-9, -3)),
        ("XGEAR_sfx_core_neutral_D22b", 0, "旧の音の差し替え 1 回目: 22 相手の拠点を中立に戻した（高台・加工 = N20-2 の逆再生 −5 半音）", "rep1", "rep1_neutral", None, (-9, -3)),
        ("XGEAR_sfx_assault_RMB_scope_close_D40a", 0, "旧の音の差し替え 1 回目: 40 アサルト スコープを閉じる（耳元 2D・開く音と対・加工 = R_AS_scope4 の逆再生）", "rep1", "rep1_scopeout", None, (-9, -3)),
        ("XGEAR_sfx_defender_RMB_barrier_off_D47a", 0, "旧の音の差し替え 1 回目: 47 ディフェンダー バリアを解く（自機・加工 = R_DF_saber4 の逆再生 −4 半音）", "rep1", "rep1_barrieroff", None, (-9, -3)),
        ("XGEAR_sfx_tracked_D31a", 0, "旧の音の差し替え 1 回目: 31 印が付いた（スキャンで見つかった・受ける側・加工 = OP_Q_ping2 の −5 半音）", "rep1", "rep1_tracked", None, (-9, -3)),
        ("XGEAR_sfx_bridge_land_D61a", 0, "旧の音の差し替え 1 回目: 61 可動橋が倒れ切る（橋の位置・加工 = DF_F_quake4 の −5 半音）", "rep1", "rep1_bridgeland", None, (-9, -3)),
        ("XGEAR_sfx_bridge_creak_D62_1", 0, "旧の音の差し替え 1 回目: 62 橋が倒れている間の軋み（橋の位置・加工 = N60-2 から切り出した 1 本・鳴らすたびに音程 ±4%）", "rep1", "rep1_creak", None, (-9, -3)),
        ("XGEAR_sfx_fly_shift_down_D59", 0, "旧の音の差し替え 1 回目: 59 飛行が低空へ切り替わった（加工 = R_OP_fly3 の音程を下げた物）", "rep1", "rep1_flydown", None, (-9, -3)),
        ("XGEAR_sfx_fly_shift_up_D59", 0, "旧の音の差し替え 1 回目: 59 飛行が高空へ切り替わった（加工 = R_OP_fly3 の音程を上げた物）", "rep1", "rep1_flyup", None, (-9, -3))]

# 🔴 2 ch の原本を 1 本にして取り込む物（L = 左の ch だけ / M = 左右を足して 2 で割る / D = 左の ch を左右に = 2 ch・向きの部品へ / S = ステレオのまま = 耳元のスコープ・自分の周りの回復のループ）。足すと 1 dB より痩せる物は L・D（環境音と同じ確かめ）
MONO = {"XGEAR_sfx_assault_fire_1": "M", "XGEAR_sfx_assault_Q_turbo_ignite_3": "M", "XGEAR_sfx_assault_Q_ground_friction_loop_3": "L", "XGEAR_sfx_assault_E_charge_2": "M", "XGEAR_sfx_assault_E_burn_loop_1": "M", "XGEAR_sfx_assault_F_roar_glass_4": "M", "XGEAR_sfx_support_fire_4": "M", "XGEAR_sfx_support_Q_panel_set_3": "L", "XGEAR_sfx_support_Q_panel_boost_2": "M", "XGEAR_sfx_support_E_static_loop_1": "M", "XGEAR_sfx_support_E_target_short_3": "M", "XGEAR_sfx_support_F_field_open_4": "M", "XGEAR_sfx_support_F_field_calm_loop_2": "M", "XGEAR_sfx_jammer_fire_1": "M", "XGEAR_sfx_jammer_Q_error_1": "M", "XGEAR_sfx_jammer_E_robot_boot_3": "L", "XGEAR_sfx_jammer_F_robots_boot_3": "M", "XGEAR_sfx_jammer_cloak_loop_2": "M", "XGEAR_sfx_jammer_clone_misfire_enemy_boot4_x2": "L", "XGEAR_sfx_operator_fire_mortar_2": "M", "XGEAR_sfx_operator_Q_scan_ping_1": "M", "XGEAR_sfx_operator_Q_target_found_ping_2": "M", "XGEAR_sfx_operator_E_drone_deploy_4": "M", "XGEAR_sfx_operator_E_drone_fly_loop_1": "D", "XGEAR_sfx_operator_E_drone_laser_loop_1": "L", "XGEAR_sfx_operator_E_drone_warn_enemy_2": "M", "XGEAR_sfx_defender_Q_rockwall_4": "M", "XGEAR_sfx_defender_E_dome_deploy_1": "M", "XGEAR_sfx_defender_E_dome_hum_loop_3": "M", "XGEAR_sfx_defender_E_dome_enter_4": "M", "XGEAR_sfx_defender_F_ground_slam_4": "M", "XGEAR_sfx_defender_F_heavy_damage_2": "M", "XGEAR_sfx_assault_RMB_scope_deploy_4": "S", "XGEAR_sfx_defender_RMB_barrier_deploy_4": "M", "XGEAR_sfx_defender_RMB_barrier_block_4": "M", "XGEAR_sfx_operator_RMB_lift_4": "M", "XGEAR_sfx_operator_RMB_flight_loop_3": "M", "XGEAR_sfx_operator_RMB_point_mark_2": "M", "XGEAR_sfx_operator_RMB_land_1": "M", "XGEAR_sfx_jammer_RMB_invisible_loop_4": "M", "XGEAR_sfx_support_RMB_heal_spring_loop_3": "S", "XGEAR_sfx_respawn_N27_4": "M", "XGEAR_sfx_core_capture_warn_N19_2": "M", "XGEAR_sfx_core_lost_N21_1": "M", "XGEAR_sfx_core_taken_N20_2": "L", "XGEAR_sfx_cap_tick_N18_4": "M", "XGEAR_sfx_hit_taken_from_assault_N23_1": "L", "XGEAR_sfx_hit_taken_from_defender_N23_2": "M", "XGEAR_sfx_hit_taken_from_support_N23_3": "M", "XGEAR_sfx_hit_taken_from_jammer_N23_4": "M", "XGEAR_sfx_hit_taken_from_operator_N23op_2": "M", "XGEAR_sfx_hit_surface_N37_4": "M", "XGEAR_sfx_boost_N35_1": "M", "XGEAR_sfx_killed_N26_2": "M", "XGEAR_sfx_deny_N36_4": "M", "XGEAR_sfx_ult_ready_N34_3": "M", "XGEAR_sfx_endgame_warn_N09_1": "M", "XGEAR_sfx_overtime_N11_3": "M", "XGEAR_sfx_bridge_warn_N17_4": "M", "XGEAR_sfx_bridge_warn_in_core_N17_1": "M", "XGEAR_sfx_bridge_fall_N60_2": "L", "XGEAR_sfx_core_neutral_D22b": "L", "XGEAR_sfx_assault_RMB_scope_close_D40a": "S", "XGEAR_sfx_defender_RMB_barrier_off_D47a": "M", "XGEAR_sfx_tracked_D31a": "M", "XGEAR_sfx_bridge_land_D61a": "M", "XGEAR_sfx_bridge_creak_D62_1": "L", "XGEAR_sfx_fly_shift_down_D59": "M", "XGEAR_sfx_fly_shift_up_D59": "M"}

def db(x):
    return 20.0 * math.log10(x) if x > 0 else -120.0

def read(path):
    with wave.open(path, "rb") as w:
        ch, sw, sr, n = w.getnchannels(), w.getsampwidth(), w.getframerate(), w.getnframes()
        raw = w.readframes(n)
    if sw != 2:
        return ch, sw, sr, n, None
    a = array.array("h"); a.frombytes(raw)
    if ch > 1: a = a[::ch]
    return ch, sw, sr, n, [x / 32768.0 for x in a]

def measure(path):
    ch, sw, sr, n, s = read(path)
    r = {"ch": ch, "bits": sw * 8, "sr": sr, "ms": round(1000.0 * n / sr, 1)}
    if s is None:
        return r
    pk = max(abs(x) for x in s)
    th = 10 ** (-60 / 20.0)
    lead = next((i for i, x in enumerate(s) if abs(x) >= th), len(s))
    tail = next((i for i, x in enumerate(reversed(s)) if abs(x) >= th), len(s))
    jump = max(abs(s[i] - s[i - 1]) for i in range(1, len(s)))
    ji = max(range(1, len(s)), key=lambda i: abs(s[i] - s[i - 1]))
    rms = math.sqrt(sum(x * x for x in s) / len(s))
    r.update({"peak_db": round(db(pk), 2), "rms_db": round(db(rms), 2), "lead_silence_ms": round(1000.0 * lead / sr, 1), "tail_silence_ms": round(1000.0 * tail / sr, 1),
              "first_db": round(db(abs(s[0])), 1), "last_db": round(db(abs(s[-1])), 1), "dc": round(sum(s) / len(s), 5),
              "max_jump": round(jump, 3), "max_jump_ms": round(1000.0 * ji / sr, 1)})
    return r

def main():
    rows = []
    for name, slot, when, kind, key, wlen, wpk in WANT:
        p = os.path.join(DIR, name + ".wav")
        if not os.path.isfile(p):
            print("🔴 無い: assets/audio/cc/voice/%s.wav（%s）" % (name, when)); rows.append({"name": name, "slot": slot, "when": when, "kind": kind, "key": key, "file": name + ".wav", "sha256": None}); continue
        m = measure(p)
        sha = hashlib.sha256(open(p, "rb").read()).hexdigest()
        ok_fmt = m["sr"] == 48000 and m["bits"] == 16 and (m["ch"] == 1 or (m["ch"] == 2 and name in MONO))   # 2 ch = 取り込みで 1 本にする物だけ
        ok_len = (wlen is None) or (wlen[0] <= m["ms"] <= wlen[1])
        ok_pk = wpk[0] <= m.get("peak_db", 0) <= wpk[1]
        ok_edge = m.get("first_db", 0) <= -50 and m.get("last_db", 0) <= -50
        print("%s %s ｜ %d Hz / %d bit / %d ch %s ｜ 長さ %.1f ms %s ｜ 頭 %.2f dBFS %s・RMS %.1f dB ｜ 頭の無音 %.1f ms・尻の無音 %.1f ms ｜ 最初の標本 %.1f dB・最後の標本 %.1f dB %s ｜ 直流 %.5f ｜ 隣の標本の跳びの最大 %.3f（%.1f ms の所）｜ %d バイト" % (
            "✅" if (ok_fmt and ok_len and ok_pk and ok_edge) else "⚠", name, m["sr"], m["bits"], m["ch"], "✅" if ok_fmt else "🔴", m["ms"], ("✅" if wlen else "") if ok_len else "⚠（線 %d〜%d ms の外）" % wlen,
            m.get("peak_db", 0), "✅" if ok_pk else "⚠（線 %d〜%d dBFS の外）" % wpk, m.get("rms_db", 0), m.get("lead_silence_ms", 0), m.get("tail_silence_ms", 0),
            m.get("first_db", 0), m.get("last_db", 0), "✅" if ok_edge else "⚠（0 から始まらない / 終わらない = プチの元）", m.get("dc", 0), m.get("max_jump", 0), m.get("max_jump_ms", 0), os.path.getsize(p)))
        rows.append(dict({"name": name, "slot": slot, "when": when, "kind": kind, "key": key, "file": name + ".wav", "sha256": sha, "bytes": os.path.getsize(p), "mono": MONO.get(name, "")}, **m))
    if "--mix" in sys.argv:
        kp = sys.argv[sys.argv.index("--mix") + 1]
        _, _, ksr, _, k = read(kp)
        gains = [1.0, 0.71, 0.5]
        for name, slot, when, kind, key, wlen, wpk in WANT:
            p = os.path.join(DIR, name + ".wav")
            if not os.path.isfile(p) or kind != "kill": continue
            _, _, sr, _, v = read(p)
            kk = k
            if sr != ksr:   # 直線の補間で声の標本化へ合わせる（頭の目安には足りる）
                n2 = int(len(k) * sr / ksr); kk = []
                for i in range(n2):
                    x = i * ksr / sr; j = int(x); f = x - j
                    kk.append(k[j] * (1 - f) + (k[j + 1] if j + 1 < len(k) else 0.0) * f)
            out = []
            for g in gains:
                n = max(len(v), len(kk))
                mix = [(v[i] if i < len(v) else 0.0) + g * (kk[i] if i < len(kk) else 0.0) for i in range(n)]
                w = int(0.2 * sr); e_v = sum(x * x for x in v[:w]); e_k = sum((g * x) ** 2 for x in kk[:w])
                out.append("撃破の音 × %.2f → 重ねた頭 %.2f dBFS・最初の 0.2 秒の力 声 ÷ 撃破の音 = %+.1f dB" % (g, db(max(abs(x) for x in mix)), 10 * math.log10(e_v / e_k) if e_k > 0 and e_v > 0 else 0.0))
            kpk = db(max(abs(x) for x in k)); krms = db(math.sqrt(sum(x * x for x in k) / len(k)))
            print("  重ね %s + %s（撃破の音だけ = 頭 %.2f dBFS・RMS %.1f dB・%.0f ms）: %s" % (name[-8:], os.path.basename(kp), kpk, krms, 1000.0 * len(k) / ksr, " / ".join(out)))
    if "--write" in sys.argv:
        doc = {"what": "Ric が用意した音の原本（撃破のボイス 3・効果音 6・試合のアナウンス 6・docs/78 §5z-18・Ric 2026-12-08）",
               "source": "ElevenLabs（有料のプラン = 商用に使える）で作った声 + 確定音・軽い加工（Ric）", "voice": "XGEAR AURA-01 Robotic", "made": "2026-12-08", "placed": "2026-12-08 15:37（撃破のボイス 3）・16:16〜16:20（効果音 6・アナウンス 6）= Ric",
               "dir": "assets/audio/cc/voice", "ue_dir": "/Game/XGear/Audio/Voice", "sounds": rows}
        json.dump(doc, open(MAN, "w", encoding="utf-8", newline="\n"), ensure_ascii=False, indent=1)
        print("書いた:", os.path.relpath(MAN, REPO))

main()
