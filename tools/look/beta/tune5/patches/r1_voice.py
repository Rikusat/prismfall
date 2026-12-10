# -*- coding: utf-8 -*-
# tune5 旧の音の差し替え 1 回目（docs/78 §5z-28・Ric 2026-12-10 09:58〜10:12）: 声の台帳の道具 xgear_voice_check.py に 28 行（WANT）と 1 本の作り（MONO）を足す。
#   1 本の作り = 左右を足して 1 dB より痩せる 5 本は L（左の ch だけ）/ 耳元のスコープを閉じる音は S（ステレオのまま = 開く音と同じ）/ ほかは M（左右を足して 2 で割る）。
#   痩せ（dB）= スクラッチパッドの受け入れ（oldsfx_accept.py）で測った値: core_taken −3.03・core_neutral −2.96・bridge_fall −1.46・hit_from_assault −1.40・bridge_creak −1.17
import io
import os

P = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..", "..", "audio", "xgear_voice_check.py")
P = os.path.normpath(P)
t = io.open(P, encoding="utf-8", newline="").read()
crlf = "\r\n" in t
t = t.replace("\r\n", "\n")

ROWS = [
    ("XGEAR_sfx_respawn_N27_4", "27 復帰した（リスポーン・自機）", "rep1_respawn", "M"),
    ("XGEAR_sfx_core_capture_warn_N19_2", "19 相手がこちらのコアを制圧している（新しく足す・取られる側のチームに相手の進み 10% ごと・段ごとに少し速く高く・自機）", "rep1_capwarn", "M"),
    ("XGEAR_sfx_core_lost_N21_1", "21 拠点を取られた（効果音・高台・声 Core lost は前のまま）", "rep1_caplost", "M"),
    ("XGEAR_sfx_core_taken_N20_2", "20 拠点を取った（効果音・高台・声 Core secured は前のまま）", "rep1_captaken", "L"),
    ("XGEAR_sfx_cap_tick_N18_4", "18 味方が制圧を進めている（10% ごと・1 段ごとに半音上げる仕組みはそのまま・自機）", "rep1_captick", "M"),
    ("XGEAR_sfx_hit_taken_from_assault_N23_1", "23 被弾（撃ってきた相手 = アサルト・自機）", "rep1_hit_as", "L"),
    ("XGEAR_sfx_hit_taken_from_defender_N23_2", "23 被弾（撃ってきた相手 = ディフェンダー・散弾 1 発につき 1 回だけ）", "rep1_hit_de", "M"),
    ("XGEAR_sfx_hit_taken_from_support_N23_3", "23 被弾（撃ってきた相手 = サポート）", "rep1_hit_su", "M"),
    ("XGEAR_sfx_hit_taken_from_jammer_N23_4", "23 被弾（撃ってきた相手 = ジャマー・分身の弾も）", "rep1_hit_ja", "M"),
    ("XGEAR_sfx_hit_taken_from_operator_N23op_2", "23 被弾（撃ってきた相手 = オペレーター）", "rep1_hit_op", "M"),
    ("XGEAR_sfx_hit_surface_N37_4", "37 自分の弾が面に当たった（その位置・鳴らすたびに音程 ±3%）", "rep1_hitsurf", "M"),
    ("XGEAR_sfx_boost_N35_1", "35 ブースト（自機）", "rep1_boost", "M"),
    ("XGEAR_sfx_killed_N26_2", "26 倒された（自分・自機）", "rep1_killed", "M"),
    ("XGEAR_sfx_deny_N36_4", "36 使えない（再使用中・封印中・EN 切れ・Q のパネルが置けない・自機）", "rep1_deny", "M"),
    ("XGEAR_sfx_ult_ready_N34_3", "34 奥の手（F）がたまった（自機）", "rep1_ult", "M"),
    ("XGEAR_sfx_endgame_warn_N09_1", "9 終盤の予告（高台）", "rep1_endwarn", "M"),
    ("XGEAR_sfx_overtime_N11_3", "11 延長に入った（高台）", "rep1_overtime", "M"),
    ("XGEAR_sfx_bridge_warn_N17_4", "17 可動橋が倒れ始めた（知らせ・高台・基本）", "rep1_bridge", "M"),
    ("XGEAR_sfx_bridge_warn_in_core_N17_1", "17 可動橋が倒れ始めた（知らせ・聞く人の機体がコアの中の時はこちらだけ）", "rep1_bridge_core", "M"),
    ("XGEAR_sfx_bridge_fall_N60_2", "60 可動橋が倒れる動き（橋の位置）", "rep1_bridgefall", "L"),
    ("XGEAR_sfx_core_neutral_D22b", "22 相手の拠点を中立に戻した（高台・加工 = N20-2 の逆再生 −5 半音）", "rep1_neutral", "L"),
    ("XGEAR_sfx_assault_RMB_scope_close_D40a", "40 アサルト スコープを閉じる（耳元 2D・開く音と対・加工 = R_AS_scope4 の逆再生）", "rep1_scopeout", "S"),
    ("XGEAR_sfx_defender_RMB_barrier_off_D47a", "47 ディフェンダー バリアを解く（自機・加工 = R_DF_saber4 の逆再生 −4 半音）", "rep1_barrieroff", "M"),
    ("XGEAR_sfx_tracked_D31a", "31 印が付いた（スキャンで見つかった・受ける側・加工 = OP_Q_ping2 の −5 半音）", "rep1_tracked", "M"),
    ("XGEAR_sfx_bridge_land_D61a", "61 可動橋が倒れ切る（橋の位置・加工 = DF_F_quake4 の −5 半音）", "rep1_bridgeland", "M"),
    ("XGEAR_sfx_bridge_creak_D62_1", "62 橋が倒れている間の軋み（橋の位置・加工 = N60-2 から切り出した 1 本・鳴らすたびに音程 ±4%）", "rep1_creak", "L"),
    ("XGEAR_sfx_fly_shift_down_D59", "59 飛行が低空へ切り替わった（加工 = R_OP_fly3 の音程を下げた物）", "rep1_flydown", "M"),
    ("XGEAR_sfx_fly_shift_up_D59", "59 飛行が高空へ切り替わった（加工 = R_OP_fly3 の音程を上げた物）", "rep1_flyup", "M"),
]
assert len(ROWS) == 28

old_tail = '"rmb_support_heal", None, (-9, -3))]'
assert t.count(old_tail) == 1
new_rows = ['"rmb_support_heal", None, (-9, -3)),',
            '        # 🔴 tune5 旧の音の差し替え 1 回目（docs/78 §5z-28・Ric 2026-12-10 09:58〜10:12）: ElevenLabs Sound Effects v3（Ric の有料プラン）20 本 + それを加工した 8 本（名前に D）・48 kHz / 16 bit / ステレオ・頭 −6 dBFS・28 本。番号 = tools/look/beta/tune5/SFX_inventory.md の表 1']
for i, (n, w, k, _m) in enumerate(ROWS):
    new_rows.append('        ("%s", 0, "旧の音の差し替え 1 回目: %s", "rep1", "%s", None, (-9, -3))%s' % (n, w, k, "]" if i == len(ROWS) - 1 else ","))
t = t.replace(old_tail, "\n".join(new_rows))

old_mono = '"XGEAR_sfx_support_RMB_heal_spring_loop_3": "S"}'
assert t.count(old_mono) == 1
t = t.replace(old_mono, '"XGEAR_sfx_support_RMB_heal_spring_loop_3": "S", ' + ", ".join('"%s": "%s"' % (n, m) for n, _w, _k, m in ROWS) + "}")

io.open(P, "w", encoding="utf-8", newline="").write(t.replace("\n", "\r\n") if crlf else t)
print("written", P)
