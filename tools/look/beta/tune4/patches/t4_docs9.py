# -*- coding: utf-8 -*-
# tune4 の 2 つ目の追記（Ric 2026-12-09 18:43〜19:28・docs/78 §5z-26 予定）の文: docs/97 = §1 の注・口の表・新しい §8g（ロール別の銃声とスキルの音）。1 回だけ当てる台本
import io

p = "docs/97_SFX_Record.md"
s = io.open(p, encoding="utf-8", newline="").read()
nl = "\r\n" if "\r\n" in s else "\n"


def rep(a, b):
    global s
    assert s.count(a) == 1, (s.count(a), a[:80])
    s = s.replace(a, b)


L = s.split(nl)
i = [k for k, l in enumerate(L) if l.startswith("> 🔴 2026-12-09（tune4 の追記・Ric 14:40〜17:27・docs/78 §5z-25 予定）")]
assert len(i) == 1
L.insert(i[0] + 1, "> 🔴 2026-12-09（tune4 の 2 つ目の追記・Ric 18:43〜19:28・docs/78 §5z-26 予定）: **ロール別の銃声とスキルの音を Ric の 32 本へ**（`xgear.CCRoleSfx 1` = 既定。Ric の手順「既定の音は無音にしてから差し替える」= 当て先の前の音は止める口を先に作り、録音で無音を確かめてから新しい音を当てた = §8g）。")
s = nl.join(L)

a = "| `xgear.CCMatchCueTest` | 0 | — | 試し: 1 = 開始の合図を今から / 2 = 終了の合図 → 勝利の声 / 3 = → 敗北の声（済むと 0 に戻る）|" + nl
rep(a, a +
    "| `xgear.CCRoleSfx` | 1 | 0 | 🔴 ロール別の音（§8g）。1 = 新（当て先の前の音を止めて新しい音）/ 0 = 前（新しい音は鳴らさない）/ 2 = 無音（前も新も鳴らさない = 確かめ）。前と新が同時に鳴る値は無い |" + nl +
    "| `xgear.CCRoleJamSwap` | 0 | — | ジャマーの 2 本の当て方。0 = 技の中身で（分身 = robot_boot・パルス = error）/ 1 = Ric の表の鍵の字で（コードの Q = 分身・E = パルスと逆）|" + nl +
    "| `xgear.CCRoleCloakFoe` | 1 | 0 | 透明の間のループを敵にも小さく（見通しの内・`xgear.CCRoleCloakFoeM` 15 m・`xgear.CCRoleCloakFoeDb` −12 dB）。0 = 自分と味方だけ |" + nl +
    "| `xgear.CCDomeMuffle` | 1 | 0 | ドームの膜（自機がドームの中 = 外の音を `xgear.CCDomeHz` 3200 Hz で削り `xgear.CCDomeWobble` ±12%・4 Hz で揺らす）。1 = 味方と敵のドームで同じ / 2 = 味方のドームだけ / 0 = 切る |" + nl +
    "| `xgear.CCDroneSpatial` | 1 | 0 | ドローンの飛ぶ音の向き（左右の時間差 `xgear.CCDroneItdMs` 0.66 ms・左右の大きさ `xgear.CCDronePanK` 0.6・真後ろで `xgear.CCDroneRearHz` 5500 Hz・ドップラー）。0 = ほかの音と同じ |" + nl +
    "| `xgear.CCRoleMisfire` | 1 | 0 | 分身を割った本人への音（サーバー = 持ち主だけの器に数を書く・手元 = 鳴らす・`xgear.CCRoleMisfireCd` 1.5 秒に 1 回まで）|" + nl +
    "| `xgear.CCRoleDroneWarn` | 1 | 0 | ドローンに狙われて `xgear.CCDroneWarnM` 25 m の内の本人への知らせ（サーバー = SeenBits 4・手元 = `xgear.CCRoleWarnSec` 2 秒おき）|" + nl +
    "| `xgear.CCRoleTest` | 0 | — | 試し（陽性対照）: 1 = 32 本を表の順に 1.5 秒おきに 1 回ずつ（自機から・済むと 0 に戻る）。`xgear.CCRoleSfxCycle N` = N 秒ごとに口 0 → 2 → 1 / `xgear.CCRoleScriptFile` = 台本（出荷の版に無い）|" + nl)

sec = [
    "## 8g. 🔴 ロール別の銃声とスキルの音（Ric 2026-12-09 18:43〜19:28・docs/78 §5z-26 予定・tune4 の 2 つ目の追記）",
    "",
    "- **原本と許諾**: ElevenLabs Sound Effects v3（**Ric の有料プランで作成 = 商用に使える**）・48 kHz / 16 bit / **ステレオ**・頭 −6 dBFS・32 本。Ric の Downloads の `XGEAR_role_sfx_v1.zip`（31 本）・`XGEAR_role_sfx_v1b.zip`（1 本 = support_F_field_calm_loop_2）の中身を `assets/audio/cc/voice/` へそのまま写した（加工しない・Ric の原本として git）。台帳 `data/audio/cc_voice_manifest.json`（69 行・kind `role`）・受け入れ `tools/audio/xgear_voice_check.py`・取り込み content 31。",
    "- **3D で鳴らすための 1 本**（原本は触らない・取り込みの時に作業の場所で作る = 環境音の content 32 と同じ作り）: 左右を足すと 1 dB より痩せる物 = 左の ch だけ（`_L`・6 本: assault_Q_ground_friction_loop_3 1.3 dB・jammer_E_robot_boot_3 2.4・jammer_clone_misfire 1.5・operator_E_drone_laser_loop_1 2.9・support_Q_panel_set_3 1.1・drone_fly は下の D）/ 残り 25 本 = 左右を足して 2 で割る（`_M`・痩せ 0.0〜0.9 dB）/ ドローンの飛ぶ音 = 左の ch を左右に（`_D` = 2 ch・向きの部品は 2 ch の入力でだけ効く）。",
    "- 🔴 **手順（Ric「既定の音は無音にしてから差し替える。これにより旧の音が重なる心配がなくなります」）**: ① 当て先の前の音を止める口を先に作った = 鳴らす口 `Play` の入口（頭の遅らせより前）で名前ごとに止める + HUD の 2 か所（サポートの Q の道の音・ドローンが張り付いた時の見られている音）。② 口 2（無音）で録音して当て先から何も出ないことを確かめた。③ 新しい音を当て、口 1 で前の音が 1 回も鳴らないことを確かめた。④ 口 0 = 新しい音は鳴らさない。新しい資産が無い当て先は止めない（黙らない = 前の音で鳴る）。",
    "- **鳴らし方**: 置き換え = 名前の表の波だけ替える（鳴らす所・誰に・位置・距離の減り・大事な音の下げは前のまま）。新しい瞬間とループ = `XGearCCSoundRole.cpp`（手元に届いている値だけを読む: 機体の StatusBits・BeamFoe・AltBits / 区画 / 壁 / ドローン / 持ち主だけの NetSkill）。敵の機体から鳴らす音は確定音と同じ門（透明でない・見通し）。倍率の初めの値 = `tools/audio/xgear_role_gain.py`（置き換え = 前の音のいちばん大きい 0.3 秒の力に合わせる / 新しい瞬間とループ = 近い前の音から差 dB）= Ric の耳で決める。2.0 で頭打ち = ドローンを出す（前より −2.0 dB）・地面の一撃（−1.2 dB）。",
    "",
    "| 役 | 瞬間 | 新しい音（1 本の作り）| 位置 | 誰に | 大きさ（倍率・初めの値）| 止めた前の音 |",
    "|---|---|---|---|---|---|---|",
    "| アサルト | 射撃（自分の弾）| assault_fire_1（M）| 自機 | 撃った本人（他の機体の弾は前と同じく鳴らさない）| × 0.617（前の主射撃と同じ力）・1 発ごとに高さ ±2%・大きさ ±1 dB | 主射撃の波・撃ち始めの唸り・撃ち終わりの尾 |",
    "| | Q 発動 | assault_Q_turbo_ignite_3（M）| 自機 / 突進した機体 | 全員（前と同じ・敵は見通しの門）| × 1.088 | rush の波 |",
    "| | Q の間（地面を進む）| assault_Q_ground_friction_loop_3（L）| 自機 | 本人 | rush −6 dB（× 0.466）・入り 0.04 秒 | — |",
    "| | E 発動 | assault_E_charge_2（M）| 自機 | 本人 | × 1.083 | armor_break の波 |",
    "| | E の間 | assault_E_burn_loop_1（M）| 構えている機体 | 本人・味方・敵（見通しの門）| armor_break −8 dB（× 0.836）・5→45 m | — |",
    "| | F | assault_F_roar_glass_4（M）| 自機 / 区画の位置 | 全員（前と同じ）| × 1.686 | impact の波（大事な音のまま）|",
    "| サポート | 射撃 | support_fire_4（M）| 自機 | 本人 | × 0.752 | 主射撃の波・唸り・尾 |",
    "| | Q パネルを置く | support_Q_panel_set_3（L）| パネルの位置 | 全員（前と同じ）| × 1.730（前の speedpad_deploy_1 × 0.92 と同じ力）| speedpad_deploy_1・本人の道の音 |",
    "| | Q 踏んで加速 | support_Q_panel_boost_2（M）| 加速した機体 | 本人と見えている人（前と同じ）| × 0.891 | speedpad_boost_2 |",
    "| | E 当てている間 | support_E_static_loop_1（M）| サポートの機体 | 本人・味方・敵（見通し・当てられている本人）| beam_stun −6 dB（× 0.707）・5→45 m | 押した時の beam_stun |",
    "| | E 当てられた相手 | support_E_target_short_3（M）| 当てられた機体（つながった瞬間）| 全員（相手が敵なら見通しの門）| stunned と同じ力（× 1.605）・6→50 m | 当てられた本人の slowed・stunned |",
    "| | F 開いた | support_F_field_open_4（M）| 自機 / 区画の位置 | 全員（前と同じ）| × 1.088 | recovery_field の波 |",
    "| | F 中に居る間 | support_F_field_calm_loop_2（M）| 自機 | 味方の回復フィールドの中に居る本人だけ（入り 0.15 秒・出て 0.15 秒で消える）| recovery_field −10 dB（× 0.405）| — |",
    "| ジャマー | 射撃 / 分身の射撃 | jammer_fire_1（M）| 自機 / 分身の砲口 | 本人 / 本人と味方（前と同じ）| × 0.710 / × 0.450（前の分身の弾と同じ力）| 主射撃の波・分身の弾 |",
    "| | パルス（コードの E）| jammer_Q_error_1（M）| 自機 / 区画 | 全員（前と同じ = 距離で減らない）| × 0.902 | jam_pulse |",
    "| | 分身（コードの Q）| jammer_E_robot_boot_3（L）| 自機 | 本人 | × 0.852 | decoy_out |",
    "| | F | jammer_F_robots_boot_3（M）| 自機 / 湧いた所 | 全員（前と同じ）| × 1.949 | mirage |",
    "| | 透明の間 | jammer_cloak_loop_2（M）| 透明の機体 | 本人・味方（3→30 m）・**敵は見通しの内・15 m の内・さらに −12 dB** | cloak_on −8 dB（× 0.214）| 透明の入りと切りの一発（cloak_on・cloak_off）|",
    "| | 敵が分身を撃った | jammer_clone_misfire_enemy_boot4_x2（L）| 撃った本人の自機 | 割った本人だけ（網 = 持ち主だけの MisfireSeq・1.5 秒に 1 回まで）| hit_confirm と同じ力（× 0.635）| —（前は何も鳴らなかった）|",
    "| オペレーター | 射撃 | operator_fire_mortar_2（M）| 自機 | 本人 | × 0.703 | 主射撃の波 |",
    "| | Q スキャン | operator_Q_scan_ping_1（M）| 自機 | 本人 | × 0.516 | scan（高い雑音の音は使わない）|",
    "| | Q 敵を特定 | operator_Q_target_found_ping_2（M）| 自機 | 本人（味方の器のスキャンの印が延びた時・スキャンの 0.35 秒後より後）| scan −2 dB（× 0.446）| — |",
    "| | E ドローンを出す | operator_E_drone_deploy_4（M）| 自機 | 本人 | × 2.000（頭打ち）| drone |",
    "| | E 飛んでいる間 | operator_E_drone_fly_loop_1（D）| ドローン（向きの部品）| 全員・3→45 m | drone −8 dB（× 0.355）| — |",
    "| | E 当てている間 | operator_E_drone_laser_loop_1（L）| ドローン | 全員・3→40 m | drone −6 dB（× 0.437）| 当てられた本人の見られている音（張り付いた瞬間）|",
    "| | E 狙われた本人 | operator_E_drone_warn_enemy_2（M）| 自機 | 狙われた本人だけ（網 = SeenBits 4・25 m の内・2 秒おき）| tracked −6 dB（× 0.208）| — |",
    "| ディフェンダー | 射撃 | （変えない = shotgun_fire_2）| | | | |",
    "| | Q 壁が迫る間 | defender_Q_rockwall_4（M）| 壁（壁に付けて動く・止まったら 0.15 秒で消す）| 全員・8→60 m | wall_push と同じ力（× 1.489）| wall_push（本人と世界）|",
    "| | E 張った | defender_E_dome_deploy_1（M）| 自機 / 区画 | 全員（前と同じ）| × 1.008 | canopy |",
    "| | E 張っている間 | defender_E_dome_hum_loop_3（M）| ドームの真ん中 | 全員・4→45 m（中に居る人 = × 1.4・4 Hz の揺れ ±15%）| canopy −12 dB（× 0.205）| — |",
    "| | E ドームに入った | defender_E_dome_enter_4（M）| 自機 | 入った本人だけ（味方・敵のドーム）| canopy −6 dB（× 0.353）| — |",
    "| | F | defender_F_ground_slam_4（M）| 自機 / 区画 | 全員（前と同じ）| × 2.000（頭打ち）| anchor_field |",
    "| | F 受けた機体 | defender_F_heavy_damage_2（M）| 減速が掛かった機体（敵のアンカーの中）| 全員（相手が敵なら見通しの門）| slowed と同じ力（× 0.880）・6→50 m | 受けた本人の slowed |",
    "",
    "- **残した物**（当て先の外）: 当たりの手応え（hit_dealt・hit_taken・hit_surface・kill = 全ロール共通のダメージの合図）/ 分身の周り（decoy_scout・decoy_pop）/ 壁の後の段（crystal_grow・crystal_break・wall_fade）/ ディフェンダーの射撃 / 封印・破甲を受けた本人の音（sealed・armor_broken）/ 飛行（右クリック）の音。",
    "- 🔴 **ジャマーの鍵の字**: Ric の表は「Q = error / E = 分身」・コードは Q = 影分身・E = ジャミングパルス（docs/89 と同じ）= **技の中身で当てた**（分身 = robot_boot・パルス = error）。字どおり = `xgear.CCRoleJamSwap 1`。",
    "- **ドームの膜**（UE の音の制御 1）: 自機がドームの中 = ドームの外から鳴る位置のある音を 3200 Hz で削り、削りの Hz を ±12%・4 Hz で揺らす（薄い膜の震え）+ そのドームのうなりを中で × 1.4・4 Hz の揺れ。入る・出るの切り替え = 毎フレーム（一発の音は鳴り始めの時の内外で決まる = 短いので途中では替えない・ループは毎フレーム）。コアの中のこもり（`xgear.CCSfxAmbV2`・2200 Hz）と重なる時 = 低い方（強い方）。自分の音・被弾・当てた・声とアナウンスは削らない。🔴 推し = 味方と敵のドームで同じ（`xgear.CCDomeMuffle 1`）= 膜は物なので敵のドームでも「中に居る」は同じく読めるべき・味方だけ = 2。",
    "- **ドローンの向き**（UE の音の制御 2）: エンジンに既定で入っている Synthesis の部品だけで組んだ（新しいプラグインは入れない = 起動時に UE の型が増えると同じ種の試合がずれる = docs/59 C-381）。2 ch のループ → 左右の振り（Panner = 真横で 0.6）→ 左右の時間差（StereoDelay = 左 0.66 ×（1 + r）ms・右 0.66 ×（1 − r）ms・r = 0.5 × sin 方位 = 真横で 0.66 ms）→ 後ろで高い所を削る（真後ろ 5500 Hz）→ ドップラー（高さ = 343 ÷（343 + 遠ざかる速さ）・0.85〜1.18・0.12 秒でならす）。2 m の内 = 真ん中へ寄せる。🔴 **前と後ろの限り**: 左右の時間差と大きさの差は、ステレオ（ヘッドホンでも）では前と後ろが同じに聞こえる（左右に同じ差を作る点が前後に 2 つある）= 後ろの削りが音色の手がかり 1 つだけ（耳の形の手がかり = HRTF は無い）。近づく・遠ざかるはドップラーで読める。",
    "- 🔴 **確かめ**（録音 + ログ・`tools/audio/xgear_role_script.py` が台本を書き、`tools/audio/xgear_role_rec.py` が区間ごとに測る・撮るリグ `xgear.CCVfxDo` で製品の入力の道から技を押す・当て先でない音は全部 0 = 口 2 の区間が無音かを録音で見る・1 つの役で口 0 → 2 → 1 を同じランの中で）: 役 5 つ + 敵の側（敵のビーム・アンカー・透明・ドローン・分身を撃つ）の **区間 27 / 27 合格**（ラン A4 = 9・B4 = 12・C2 = 6 区間）= 口 2 の 9 区間は録音が完全に 0（−200 dBFS）・口 1 の区間に前の当て先の音 0 回・口 0 の区間に新しい音 0 回。新しい瞬間とループ 15 種が鳴った（分身を撃った本人の音 = 割った瞬間 1 回）。",
    "- 🔴 **確かめで見つけて直した物**（3 つ）: ① ドローンに付けたレーザーのループが、ドローンが消えた後も切り離されて GC まで 46〜49 秒鳴り続けた（付けた先が消えたら止める = `SpawnSoundAttached` の bStopWhenAttachedToDestroyed を true へ）。② 向きの部品の鎖の「余韻の間 音源を生かす」（既定 入）を切った（ループの音源は余韻が終わったと数えられない）。③ 口 2 の間に割れた分身の知らせが、口 1 へ戻った後に遅れて鳴った（新の口でない間は変わり目の記憶を捨てる = 戻った最初のフレームは覚えるだけ）。",
    "- **重さ**（手元のゲームスレッド・`[CC-ROLE]` の行・資産の読み込みを除く）: 平均 0.064 ms / フレーム・最大 1.35 ms（ラン C2・5,534 フレーム。最大のフレームの中身は未測定）。音のスレッドの向きの部品（Panner + StereoDelay・ドローン 1 つに 1 組）の重さ = 未測定。盤面 B の fps は閉じのゲートで測る。",
    "",
]
rep(nl + "## 9. やってはいけない事", nl + nl.join(sec) + nl + "## 9. やってはいけない事")
io.open(p, "w", encoding="utf-8", newline="").write(s)
print("docs97 ok")
