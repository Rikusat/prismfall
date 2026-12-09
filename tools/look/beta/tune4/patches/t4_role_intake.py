# -*- coding: utf-8 -*-
# tune4 の 2 つ目の追記（Ric 2026-12-09 18:43〜19:28・ロール別の銃声とスキルの音・docs/78 §5z-26 予定）= 受け入れと取り込みの道具。1 回だけ当てる台本
#   原本 = ElevenLabs Sound Effects v3・Ric の有料プラン・48 kHz / 16 bit / ステレオ・頭 −6 dBFS（32 本）。
#   3D で鳴らす = 1 本へ。左右を足すと 1 dB より痩せる 6 本 = 左の ch だけ（L）/ 残り 26 本 = 左右を足して 1 本（M = (L+R)/2・痩せ 0.0〜0.9 dB）。
#   原本は触らない（取り込みの時に作業の場所で 1 本を作る = 環境音の content 32 と同じ作り）。資産の名前 = <名前>_L / <名前>_M
import io

ROLE = [
    # (名前, 鍵, いつ, 1 本の作り)
    ("XGEAR_sfx_assault_fire_1", "role_assault_fire", "アサルト: 射撃（1 発ごとに音程 ±2%・音量 ±1 dB の揺らぎ）", "M"),
    ("XGEAR_sfx_assault_Q_turbo_ignite_3", "role_assault_q_ignite", "アサルト: Q 発動の瞬間", "M"),
    ("XGEAR_sfx_assault_Q_ground_friction_loop_3", "role_assault_q_friction", "アサルト: Q の間に地面を進んでいる時（ループ・小さめ −6 dB）", "L"),
    ("XGEAR_sfx_assault_E_charge_2", "role_assault_e_charge", "アサルト: E 発動の瞬間", "M"),
    ("XGEAR_sfx_assault_E_burn_loop_1", "role_assault_e_burn", "アサルト: E の間（ループ）", "M"),
    ("XGEAR_sfx_assault_F_roar_glass_4", "role_assault_f_roar", "アサルト: F", "M"),
    ("XGEAR_sfx_support_fire_4", "role_support_fire", "サポート: 射撃（アサルトより軽く・遅い）", "M"),
    ("XGEAR_sfx_support_Q_panel_set_3", "role_support_q_set", "サポート: Q パネルを置く時（前の speedpad_deploy_1 の替わり）", "L"),
    ("XGEAR_sfx_support_Q_panel_boost_2", "role_support_q_boost", "サポート: Q 踏んで加速した時（前の speedpad_boost_2 の替わり）", "M"),
    ("XGEAR_sfx_support_E_static_loop_1", "role_support_e_static", "サポート: E 麻痺のビームを当てている間（ループ）", "M"),
    ("XGEAR_sfx_support_E_target_short_3", "role_support_e_target", "サポート: E 当てられた相手の位置から", "M"),
    ("XGEAR_sfx_support_F_field_open_4", "role_support_f_open", "サポート: F 回復フィールドを開いた時", "M"),
    ("XGEAR_sfx_support_F_field_calm_loop_2", "role_support_f_calm", "サポート: F 中に居る機体だけに居る間（ループ）", "M"),
    ("XGEAR_sfx_jammer_fire_1", "role_jammer_fire", "ジャマー: 射撃（軽め・遅め）", "M"),
    ("XGEAR_sfx_jammer_Q_error_1", "role_jammer_q", "ジャマー: Q", "M"),
    ("XGEAR_sfx_jammer_E_robot_boot_3", "role_jammer_e", "ジャマー: E 分身", "L"),
    ("XGEAR_sfx_jammer_F_robots_boot_3", "role_jammer_f", "ジャマー: F", "M"),
    ("XGEAR_sfx_jammer_cloak_loop_2", "role_jammer_cloak", "ジャマー: 透明の間（透明の機体の位置から・相手には小さめ・ループ）", "M"),
    ("XGEAR_sfx_jammer_clone_misfire_enemy_boot4_x2", "role_jammer_misfire", "ジャマー: 敵が分身を撃った時（撃った敵の本人だけ）", "L"),
    ("XGEAR_sfx_operator_fire_mortar_2", "role_operator_fire", "オペレーター: 射撃（迫撃砲のポン）", "M"),
    ("XGEAR_sfx_operator_Q_scan_ping_1", "role_operator_q_scan", "オペレーター: Q スキャンを始めた時", "M"),
    ("XGEAR_sfx_operator_Q_target_found_ping_2", "role_operator_q_found", "オペレーター: Q 敵を特定した時", "M"),
    ("XGEAR_sfx_operator_E_drone_deploy_4", "role_operator_e_deploy", "オペレーター: E ドローンを出す時", "M"),
    ("XGEAR_sfx_operator_E_drone_fly_loop_1", "role_operator_e_fly", "オペレーター: E 飛んでいる間（ドローンの位置・向きで位相・ループ）", "L"),
    ("XGEAR_sfx_operator_E_drone_laser_loop_1", "role_operator_e_laser", "オペレーター: E 敵に当てている間（ループ）", "L"),
    ("XGEAR_sfx_operator_E_drone_warn_enemy_2", "role_operator_e_warn", "オペレーター: E 狙われた敵の本人だけ・ドローンが近づいた時", "M"),
    ("XGEAR_sfx_defender_Q_rockwall_4", "role_defender_q", "ディフェンダー: Q 壁が迫る間（壁の位置）", "M"),
    ("XGEAR_sfx_defender_E_dome_deploy_1", "role_defender_e_deploy", "ディフェンダー: E ドームを張った時", "M"),
    ("XGEAR_sfx_defender_E_dome_hum_loop_3", "role_defender_e_hum", "ディフェンダー: E 張っている間（ドームの位置・ループ）", "M"),
    ("XGEAR_sfx_defender_E_dome_enter_4", "role_defender_e_enter", "ディフェンダー: E 機体がドームに入った瞬間（その機体の本人）", "M"),
    ("XGEAR_sfx_defender_F_ground_slam_4", "role_defender_f_slam", "ディフェンダー: F", "M"),
    ("XGEAR_sfx_defender_F_heavy_damage_2", "role_defender_f_hit", "ディフェンダー: F を受けた機体の位置から", "M"),
]

# ---- 受け入れの道具（xgear_voice_check.py）----
p = "tools/audio/xgear_voice_check.py"
s = io.open(p, encoding="utf-8", newline="").read()
nl = "\r\n" if "\r\n" in s else "\n"


def rep(a, b, cnt=1):
    global s
    assert s.count(a) == cnt, (s.count(a), a[:80])
    s = s.replace(a, b)


a = '        ("XGEAR_sfx_match_end_X2_3", 0, "試合の合図: 終了の音（決着の 1 打の替わり・3 秒・× 1.261）", "cue", "cue_end", (2900, 3100), (-9, -3))]'
rows = ['        ("XGEAR_sfx_match_end_X2_3", 0, "試合の合図: 終了の音（決着の 1 打の替わり・3 秒・× 1.261）", "cue", "cue_end", (2900, 3100), (-9, -3)),',
        '        # 🔴 Ric 2026-12-09 18:43〜19:28（docs/78 §5z-26）: ロール別の銃声とスキルの音（ElevenLabs Sound Effects v3・Ric の有料プラン・48 kHz / 16 bit / ステレオ・頭 −6 dBFS・32 本）。',
        '        #    取り込みは 1 本にした物だけ（MONO の表 = L 左だけ / M 左右を足す）= 資産の名前 <名前>_L / <名前>_M']
for i, (nm, key, when, mono) in enumerate(ROLE):
    rows.append('        ("%s", 0, "%s", "role", "%s", None, (-9, -3))%s' % (nm, when, key, "]" if i == len(ROLE) - 1 else ","))
rep(a, nl.join(rows))
rep("def db(x):", "# 🔴 2 ch の原本を 1 本にして取り込む物（L = 左の ch だけ / M = 左右を足して 2 で割る）。足すと 1 dB より痩せる物は L（環境音と同じ確かめ）" + nl +
    "MONO = {" + ", ".join('"%s": "%s"' % (nm, mono) for nm, _k, _w, mono in ROLE) + "}" + nl + nl + "def db(x):")
rep('        ok_fmt = m["sr"] == 48000 and m["bits"] == 16 and m["ch"] == 1',
    '        ok_fmt = m["sr"] == 48000 and m["bits"] == 16 and (m["ch"] == 1 or (m["ch"] == 2 and name in MONO))   # 2 ch = 取り込みで 1 本にする物だけ')
rep('rows.append(dict({"name": name, "slot": slot, "when": when, "kind": kind, "key": key, "file": name + ".wav", "sha256": sha, "bytes": os.path.getsize(p)}, **m))',
    'rows.append(dict({"name": name, "slot": slot, "when": when, "kind": kind, "key": key, "file": name + ".wav", "sha256": sha, "bytes": os.path.getsize(p), "mono": MONO.get(name, "")}, **m))')
io.open(p, "w", encoding="utf-8", newline="").write(s)
print("voice_check ok")

# ---- 取り込みの工程（31_import_cc_voice.py）----
p = "tools/ue/31_import_cc_voice.py"
s = io.open(p, encoding="utf-8", newline="").read()
nl = "\r\n" if "\r\n" in s else "\n"
rep("import hashlib" + nl + "import json" + nl + "import os" + nl + "import unreal" + nl,
    "import hashlib" + nl + "import json" + nl + "import os" + nl + "import wave" + nl + "import unreal" + nl)
rep('VER = "v1"' + nl,
    'VER = "v1"' + nl +
    '# 🔴 tune4 の 2 つ目の追記（docs/78 §5z-26）: 表の mono = L（左の ch だけ）/ M（左右を足して 2 で割る）の行 = 作業の場所で 1 本を作り、<名前>_L / <名前>_M として取り込む（原本は触らない = 環境音の content 32 と同じ作り）' + nl +
    'TMP = os.path.join(unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_intermediate_dir()), "XGearVoice")' + nl +
    nl +
    'def to_mono(src, dst, how):' + nl +
    '    """ステレオの WAV を 1 本の WAV に（16 bit・L = 左の標本をそのまま / M = (L + R) / 2 を丸める）。"""' + nl +
    '    w = wave.open(src, "rb")' + nl +
    '    ch, sw, sr, n = w.getnchannels(), w.getsampwidth(), w.getframerate(), w.getnframes()' + nl +
    '    raw = w.readframes(n)' + nl +
    '    w.close()' + nl +
    '    if ch != 2 or sw != 2:' + nl +
    '        raise RuntimeError("[VOICE-IMPORT] 🔴 1 本にできない（%d ch・%d bit）: %s" % (ch, sw * 8, src))' + nl +
    '    mv = memoryview(raw).cast("h")' + nl +
    '    if how == "L":' + nl +
    '        out = mv[0::2].tobytes()' + nl +
    '    else:' + nl +
    '        import array' + nl +
    '        a = array.array("h", mv[0::2]); b = array.array("h", mv[1::2])' + nl +
    '        out = array.array("h", (int(round((x + y) / 2.0)) for x, y in zip(a, b))).tobytes()' + nl +
    '    os.makedirs(os.path.dirname(dst), exist_ok=True)' + nl +
    '    o = wave.open(dst, "wb")' + nl +
    '    o.setnchannels(1); o.setsampwidth(2); o.setframerate(sr); o.writeframes(out)' + nl +
    '    o.close()' + nl)
rep("    items.append((name, wav, sha))" + nl,
    "    mono = r.get(\"mono\") or \"\"" + nl +
    "    items.append((name + (\"_\" + mono if mono in (\"L\", \"M\") else \"\"), wav, sha + mono))" + nl)
rep("    t = unreal.AssetImportTask()" + nl + "    t.filename = wav" + nl,
    "    src = wav" + nl +
    "    if aname.endswith(\"_L\") or aname.endswith(\"_M\"):" + nl +
    "        src = os.path.join(TMP, aname + \".wav\")" + nl +
    "        to_mono(wav, src, aname[-1])" + nl +
    "    t = unreal.AssetImportTask()" + nl + "    t.filename = src" + nl)
rep("    elif a.get_editor_property(\"sound_asset_compression_type\") != unreal.SoundAssetCompressionType.PCM:" + nl,
    "    elif (aname.endswith(\"_L\") or aname.endswith(\"_M\")) and int(a.get_editor_property(\"num_channels\")) != 1:" + nl +
    "        miss.append(aname + \"（1 本でない）\")" + nl +
    "    elif a.get_editor_property(\"sound_asset_compression_type\") != unreal.SoundAssetCompressionType.PCM:" + nl)
io.open(p, "w", encoding="utf-8", newline="").write(s)
print("import31 ok")

# ---- 取り込みの工程: ループの印（名前に _loop_ = 輪で作った物）----
s = io.open(p, encoding="utf-8", newline="").read()
nl = "\r\n" if "\r\n" in s else "\n"
rep("    a.set_editor_property(\"loading_behavior\", unreal.SoundWaveLoadingBehavior.FORCE_INLINE)" + nl,
    "    a.set_editor_property(\"loading_behavior\", unreal.SoundWaveLoadingBehavior.FORCE_INLINE)" + nl +
    "    if \"_loop_\" in aname:" + nl +
    "        a.set_editor_property(\"looping\", True)   # 🔴 tune4 の 2 つ目の追記: 名前に _loop_ = 輪で作った物（ループで鳴らす）" + nl)
rep("    elif (aname.endswith(\"_L\") or aname.endswith(\"_M\")) and int(a.get_editor_property(\"num_channels\")) != 1:" + nl,
    "    elif \"_loop_\" in aname and not bool(a.get_editor_property(\"looping\")):" + nl +
    "        miss.append(aname + \"（ループでない）\")" + nl +
    "    elif (aname.endswith(\"_L\") or aname.endswith(\"_M\")) and int(a.get_editor_property(\"num_channels\")) != 1:" + nl)
io.open(p, "w", encoding="utf-8", newline="").write(s)
print("import31 loop ok")
