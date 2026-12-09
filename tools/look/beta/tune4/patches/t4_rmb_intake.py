# -*- coding: utf-8 -*-
# tune4 の 3 つ目の追記（Ric 2026-12-09 23:30〜23:55・docs/78 §5z-27 予定）= 右クリックの音 9 本の受け入れと取り込みの道具。1 回だけ当てる台本（heredoc を使わない）
#   原本 = ElevenLabs Sound Effects v3・Ric の有料プラン・48 kHz / 16 bit / ステレオ・頭 −6 dBFS。
#   1 本の作り: S = ステレオのまま（スコープ = Ric が耳元 2D を許した唯一の音 / 回復のループ = 自分の機体の周りの音楽・足すと 3.9 dB 痩せる）/ M = 左右を足して 2 で割る（7 本・痩せ 0.0〜0.7 dB）
import io

RMB = [
    ("XGEAR_sfx_assault_RMB_scope_deploy_4", "rmb_assault_scope", "アサルト 右クリック: スコープを開いた時（耳元 2D = この音だけ）", "S"),
    ("XGEAR_sfx_defender_RMB_barrier_deploy_4", "rmb_defender_barrier", "ディフェンダー 右クリック: バリアを張った時（自分の機体の位置から）", "M"),
    ("XGEAR_sfx_defender_RMB_barrier_block_4", "rmb_defender_block", "ディフェンダー 右クリック: バリアが弾を止めた時（当たった位置から・間と同時の数を絞る）", "M"),
    ("XGEAR_sfx_operator_RMB_lift_4", "rmb_operator_lift", "オペレーター 右クリック: 飛んで上がり始めた時", "M"),
    ("XGEAR_sfx_operator_RMB_flight_loop_3", "rmb_operator_flight", "オペレーター 右クリック: 飛んでいる間（自分の機体の位置から・ループ）", "M"),
    ("XGEAR_sfx_operator_RMB_point_mark_2", "rmb_operator_mark", "オペレーター 右クリック: 着地の点を指した時", "M"),
    ("XGEAR_sfx_operator_RMB_land_1", "rmb_operator_land", "オペレーター 右クリック: 着地した時", "M"),
    ("XGEAR_sfx_jammer_RMB_invisible_loop_4", "rmb_jammer_invisible", "ジャマー 右クリック: インビジブルの間（ジャマーの位置から・相手には小さめ・ループ）", "M"),
    ("XGEAR_sfx_support_RMB_heal_spring_loop_3", "rmb_support_heal", "サポート 右クリック: 回復ビームを当てている間（回復している本人と、回復されている味方の本人の両方・ループ）", "S"),
]


def load(p):
    s = io.open(p, encoding="utf-8", newline="").read()
    return s, ("\r\n" if "\r\n" in s else "\n")


def rep(s, a, b, cnt=1):
    assert s.count(a) == cnt, (s.count(a), a[:90])
    return s.replace(a, b)


# ---- 受け入れの道具 ----
p = "tools/audio/xgear_voice_check.py"
s, nl = load(p)
last = '("XGEAR_sfx_defender_F_heavy_damage_2", 0, "ディフェンダー: F を受けた機体の位置から", "role", "role_defender_f_hit", None, (-9, -3))]'
assert s.count(last) == 1, "last role row"
rows = [last[:-1] + ",",
        "        # 🔴 Ric 2026-12-09 23:30〜23:55（docs/78 §5z-27）: 右クリックの音 9 本（ElevenLabs Sound Effects v3・Ric の有料プラン・48 kHz / 16 bit / ステレオ・頭 −6 dBFS）。MONO の S = ステレオのまま"]
for i, (nm, key, when, mono) in enumerate(RMB):
    rows.append('        ("%s", 0, "%s", "role", "%s", None, (-9, -3))%s' % (nm, when, key, "]" if i == len(RMB) - 1 else ","))
s = rep(s, last, nl.join(rows))
a = 'MONO = {'
i0 = s.index(a)
i1 = s.index("}", i0)
s = s[:i1] + ", " + ", ".join('"%s": "%s"' % (nm, mono) for nm, _k, _w, mono in RMB) + s[i1:]
s = rep(s, "# 🔴 2 ch の原本を 1 本にして取り込む物（L = 左の ch だけ / M = 左右を足して 2 で割る / D = 左の ch を左右に = 2 ch・向きの部品へ）。",
        "# 🔴 2 ch の原本を 1 本にして取り込む物（L = 左の ch だけ / M = 左右を足して 2 で割る / D = 左の ch を左右に = 2 ch・向きの部品へ / S = ステレオのまま = 耳元のスコープ・自分の周りの回復のループ）。")
io.open(p, "w", encoding="utf-8", newline="").write(s)
print("voice_check ok")

# ---- 取り込みの工程: S = そのまま写して <名前>_S（2 ch のまま）----
p = "tools/ue/31_import_cc_voice.py"
s, nl = load(p)
s = rep(s, "    items.append((name + (\"_\" + mono if mono in (\"L\", \"M\", \"D\") else \"\"), wav, sha + mono))" + nl,
        "    items.append((name + (\"_\" + mono if mono in (\"L\", \"M\", \"D\", \"S\") else \"\"), wav, sha + mono))" + nl)
s = rep(s, "    if aname.endswith(\"_L\") or aname.endswith(\"_M\") or aname.endswith(\"_D\"):" + nl,
        "    if aname.endswith(\"_S\"):" + nl +
        "        src = os.path.join(TMP, aname + \".wav\")" + nl +
        "        os.makedirs(TMP, exist_ok=True)" + nl +
        "        import shutil" + nl +
        "        shutil.copyfile(wav, src)   # 🔴 S = ステレオのまま（名前だけ替えて取り込む = 原本は触らない）" + nl +
        "    elif aname.endswith(\"_L\") or aname.endswith(\"_M\") or aname.endswith(\"_D\"):" + nl)
s = rep(s, "    elif aname.endswith(\"_D\") and int(a.get_editor_property(\"num_channels\")) != 2:" + nl,
        "    elif (aname.endswith(\"_D\") or aname.endswith(\"_S\")) and int(a.get_editor_property(\"num_channels\")) != 2:" + nl)
io.open(p, "w", encoding="utf-8", newline="").write(s)
print("import31 ok")

# ---- 倍率の道具: S の測り方と 9 行 ----
p = "tools/audio/xgear_role_gain.py"
s, nl = load(p)
s = rep(s, '    ("DeFHit", "XGEAR_sfx_defender_F_heavy_damage_2", "M", "new3/slowed", 1.0, 0.0, "new"),' + nl + "]",
        '    ("DeFHit", "XGEAR_sfx_defender_F_heavy_damage_2", "M", "new3/slowed", 1.0, 0.0, "new"),' + nl +
        "    # 🔴 3 つ目の追記（docs/78 §5z-27）: 右クリック 9 本" + nl +
        '    ("AsScope", "XGEAR_sfx_assault_RMB_scope_deploy_4", "S", "new2/scope_in", 1.0, 0.0, "swap"),' + nl +
        '    ("DeBarrier", "XGEAR_sfx_defender_RMB_barrier_deploy_4", "M", "new3/barrier_on", 1.0, 0.0, "swap"),' + nl +
        '    ("DeBlock", "XGEAR_sfx_defender_RMB_barrier_block_4", "M", "new3/hit_surface", 1.0, 0.0, "new"),' + nl +
        '    ("OpLift", "XGEAR_sfx_operator_RMB_lift_4", "M", "new2/fly_up", 1.0, 0.0, "swap"),' + nl +
        '    ("OpFlight", "XGEAR_sfx_operator_RMB_flight_loop_3", "M", "new3/fly_loop", 1.0, 0.0, "new"),' + nl +
        '    ("OpMark", "XGEAR_sfx_operator_RMB_point_mark_2", "M", "new3/fly_low", 1.0, 0.0, "new"),' + nl +
        '    ("OpLand", "XGEAR_sfx_operator_RMB_land_1", "M", "new3/fly_down", 1.0, 0.0, "swap"),' + nl +
        '    ("JaInvis", "XGEAR_sfx_jammer_RMB_invisible_loop_4", "M", "new2/cloak_on", 1.0, -10.0, "new"),' + nl +
        '    ("SuHeal", "XGEAR_sfx_support_RMB_heal_spring_loop_3", "S", "new2/beam_repair", 1.0, -6.0, "new"),' + nl + "]")
s = rep(s, "    if ch == 1:" + nl + "        x = [v / 32768.0 for v in a]" + nl,
        "    if ch == 1:" + nl + "        x = [v / 32768.0 for v in a]" + nl +
        "    elif how == \"S\":" + nl +
        "        x = [((a[i] * a[i] + a[i + 1] * a[i + 1]) / 2.0) ** 0.5 / 32768.0 for i in range(0, len(a), 2)]   # ステレオのまま = 左右の平均の力" + nl)
io.open(p, "w", encoding="utf-8", newline="").write(s)
print("role_gain ok")
