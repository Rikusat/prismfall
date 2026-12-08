// XGearCCSoundGen.h — 🔴 生成物（tools/audio/xgear_sfx_cpp.py が data/audio/cc_sfx_specs.json〔第 1 段〕・cc_sfx_specs2.json〔第 2 段〕・cc_sfx_specs3.json〔第 3 段〕から作る・手で直さない）
//   並び = 前の 33 個（XGearCCSound.cpp の前の合成の表 GR[] と同じ）→ 第 1 段の新しい音（設計の並び）→ 第 2 段だけの音（specs2 の並び）→ 第 3 段だけの音（末尾・specs3 の並び）。
//   X(列挙の名, 名前, 日本語の名, 種類 0 効果 / 1 知らせ, 大事さ 1〜5, ループ, 頭 秒, 近 m, 遠 m（0 = 自機 = 2D・距離なし）, ピッチの揺らし %, 音量の揺らし dB, 同時の数, 長さ 秒, 前の音の添字（−1 = 前は鳴っていなかった）, 前の倍率, 大事な音 = 基準 C7 の 9 つ〔下げない組・ダッキング・距離の下限〕,
//     第 2 段の資産が在る音か 0 / 1, 版の数 1〜3（a・_b・_c）, 第 2 段のピッチの揺らし %, 第 2 段の音量の揺らし dB, 第 2 段の長さ 秒〔第 2 段に無い音 = 0・1・第 1 段と同じ数〕,
//     第 3 段の資産が在る音か 0 / 1, 第 3 段の版の数, 第 3 段のピッチの揺らし %, 第 3 段の音量の揺らし dB, 第 3 段の長さ 秒〔第 3 段に無い音 = 0・1・前の段と同じ数〕)
//   XGEAR_CC_SOUND_LISTEN = 聴き比べの順（大事さの順 → 設計の並び = 影響度の高い音から・RUNBOOK と聴く用のフォルダと同じ・第 1 段の 74 個）
//   XGEAR_CC_SOUND_LISTEN2 = 第 2 段の聴き比べの順（cc_sfx_specs2.json の listen_first）/ XGEAR_CC_SOUND_LISTEN3 = 第 3 段の聴き比べの順（cc_sfx_specs3.json の listen_first = 聴き比べ 6）
//   XGEAR_CC_SKY_* = 空の時刻の重ね替え（cc_sfx_specs3.json の sky_mix = 判定の道具 xgear_sfx_judge3.py の L8 と同じ数）
#pragma once

#define XGEAR_CC_SOUND_OLD_COUNT 33
#define XGEAR_CC_SOUND_STAGE1_COUNT 74
#define XGEAR_CC_SOUND_STAGE2_COUNT 37
#define XGEAR_CC_SOUND_STAGE2END_COUNT 79
#define XGEAR_CC_SOUND_STAGE3_COUNT 72

#define XGEAR_CC_SOUND_LIST(X) \
	X(ShotAssault, "shot_assault", "主射撃（アサルト・パルス砲）", 0, 3, 0, 0.000f, 0.0f, 0.0f, 4.00f, 1.00f, 3, 0.130f, 0, 1.00f, 0, 1, 3, 4.00f, 1.00f, 0.190f, 1, 3, 4.00f, 1.00f, 0.190f) \
	X(ShotDefender, "shot_defender", "主射撃（ディフェンダー・重砲）", 0, 3, 0, 0.000f, 0.0f, 0.0f, 2.00f, 0.80f, 2, 0.200f, 1, 1.00f, 0, 1, 3, 3.00f, 0.80f, 0.415f, 1, 3, 3.00f, 0.80f, 0.415f) \
	X(ShotSupport, "shot_support", "主射撃（サポート・ニードル）", 0, 3, 0, 0.000f, 0.0f, 0.0f, 3.00f, 1.00f, 3, 0.120f, 2, 1.00f, 0, 1, 3, 3.00f, 1.00f, 0.170f, 1, 3, 3.00f, 1.00f, 0.170f) \
	X(ShotOperator, "shot_operator", "主射撃（オペレーター・誘導ダート 3 発）", 0, 3, 0, 0.000f, 0.0f, 0.0f, 2.00f, 0.80f, 2, 0.200f, 3, 1.00f, 0, 1, 3, 3.00f, 0.80f, 0.300f, 1, 3, 3.00f, 0.80f, 0.300f) \
	X(ShotJammer, "shot_jammer", "主射撃（ジャマー・アーク散弾）", 0, 3, 0, 0.000f, 0.0f, 0.0f, 3.00f, 1.00f, 2, 0.160f, 4, 1.00f, 0, 1, 3, 3.00f, 1.00f, 0.300f, 1, 3, 3.00f, 1.00f, 0.300f) \
	X(HitDealt, "hit_dealt", "当てた", 0, 2, 0, 0.000f, 0.0f, 0.0f, 2.00f, 1.00f, 2, 0.150f, 5, 1.00f, 0, 1, 3, 4.00f, 1.00f, 0.198f, 1, 3, 4.00f, 1.00f, 0.198f) \
	X(HitTaken, "hit_taken", "当てられた", 0, 1, 0, 0.000f, 0.0f, 0.0f, 5.00f, 1.50f, 2, 0.165f, 6, 1.00f, 1, 1, 3, 4.00f, 1.00f, 0.236f, 1, 3, 4.00f, 1.00f, 0.280f) \
	X(Kill, "kill", "撃破", 1, 2, 0, 0.000f, 0.0f, 0.0f, 1.00f, 0.00f, 2, 0.280f, 7, 1.00f, 0, 1, 1, 1.00f, 0.00f, 0.540f, 1, 1, 1.00f, 0.00f, 0.540f) \
	X(Killed, "killed", "倒された", 1, 1, 0, 0.000f, 0.0f, 0.0f, 0.00f, 0.00f, 1, 0.600f, 8, 1.00f, 1, 1, 1, 0.00f, 0.00f, 0.600f, 1, 1, 0.00f, 0.00f, 0.600f) \
	X(CrystalGrow, "crystal_grow", "壁が止まって固まる", 0, 2, 0, 0.000f, 8.0f, 60.0f, 1.50f, 0.50f, 2, 0.500f, 9, 1.00f, 0, 1, 1, 1.50f, 0.50f, 0.500f, 0, 1, 1.50f, 0.50f, 0.500f) \
	X(CrystalBreak, "crystal_break", "壁の節が割れる", 0, 3, 0, 0.000f, 6.0f, 60.0f, 2.00f, 1.00f, 4, 0.420f, 10, 1.00f, 0, 0, 1, 2.00f, 1.00f, 0.420f, 1, 1, 2.00f, 1.00f, 0.440f) \
	X(BeamRepair, "beam_repair", "リペアビーム（サポート Q）", 0, 2, 0, 0.000f, 0.0f, 0.0f, 1.00f, 0.30f, 1, 0.550f, 11, 1.00f, 0, 1, 1, 1.00f, 0.30f, 0.550f, 0, 1, 1.00f, 0.30f, 0.550f) \
	X(BeamStun, "beam_stun", "スタンビーム（サポート E）", 0, 2, 0, 0.000f, 0.0f, 0.0f, 1.00f, 0.30f, 1, 0.450f, 12, 1.00f, 0, 1, 1, 1.00f, 0.30f, 0.450f, 1, 1, 1.00f, 0.30f, 0.450f) \
	X(Stunned, "stunned", "麻痺した（自機）", 0, 2, 0, 0.000f, 0.0f, 0.0f, 0.00f, 0.00f, 1, 0.300f, 13, 1.00f, 0, 0, 1, 0.00f, 0.00f, 0.300f, 1, 1, 0.00f, 0.00f, 0.325f) \
	X(Scan, "scan", "リコンスキャン（オペレーター Q）", 0, 2, 0, 0.000f, 0.0f, 0.0f, 1.00f, 0.30f, 1, 0.500f, 14, 1.00f, 0, 1, 1, 1.00f, 0.30f, 0.500f, 1, 1, 1.00f, 0.30f, 0.500f) \
	X(Drone, "drone", "追尾ドローン（オペレーター E）", 0, 2, 0, 0.000f, 0.0f, 0.0f, 1.00f, 0.30f, 1, 0.500f, 15, 1.00f, 0, 1, 1, 1.00f, 0.30f, 0.500f, 1, 1, 1.00f, 0.30f, 0.500f) \
	X(DecoyOut, "decoy_out", "影分身（ジャマー Q）", 0, 2, 0, 0.000f, 0.0f, 0.0f, 1.00f, 0.30f, 1, 0.450f, 16, 1.00f, 0, 1, 1, 1.00f, 0.30f, 0.450f, 0, 1, 1.00f, 0.30f, 0.450f) \
	X(DecoyPop, "decoy_pop", "分身が割れる", 0, 3, 0, 0.000f, 0.0f, 0.0f, 2.00f, 0.50f, 2, 0.340f, 17, 1.00f, 0, 0, 1, 2.00f, 0.50f, 0.340f, 1, 1, 2.00f, 0.50f, 0.315f) \
	X(Sealed, "sealed", "封印された（自機）", 0, 2, 0, 0.000f, 0.0f, 0.0f, 0.00f, 0.00f, 1, 0.500f, 18, 1.00f, 0, 0, 1, 0.00f, 0.00f, 0.500f, 1, 1, 0.00f, 0.00f, 0.399f) \
	X(Rush, "rush", "ブレードラッシュ（アサルト Q）", 0, 2, 0, 0.000f, 6.0f, 45.0f, 1.50f, 0.50f, 2, 0.380f, 19, 1.00f, 0, 1, 1, 1.50f, 0.50f, 0.380f, 0, 1, 1.50f, 0.50f, 0.380f) \
	X(Impact, "impact", "ゲートインパクト（アサルト F）", 0, 1, 0, 0.000f, 10.0f, 80.0f, 1.00f, 0.30f, 2, 0.900f, 20, 1.00f, 1, 1, 1, 1.00f, 0.30f, 0.900f, 1, 1, 1.00f, 0.30f, 0.900f) \
	X(RayWarn, "ray_warn", "サテライトレイ 前触れ（オペレーター F）", 0, 1, 0, 0.000f, 10.0f, 100.0f, 0.00f, 0.00f, 2, 1.480f, 21, 1.00f, 1, 1, 1, 0.00f, 0.00f, 1.480f, 1, 1, 0.00f, 0.00f, 1.480f) \
	X(RayLand, "ray_land", "サテライトレイ 着弾", 0, 1, 0, 0.000f, 10.0f, 100.0f, 1.00f, 0.30f, 2, 0.700f, 22, 1.00f, 1, 1, 1, 1.00f, 0.30f, 0.700f, 1, 1, 1.00f, 0.30f, 1.000f) \
	X(Boost, "boost", "ブースト", 0, 3, 0, 0.000f, 0.0f, 0.0f, 2.00f, 0.80f, 2, 0.320f, 23, 1.00f, 0, 0, 1, 2.00f, 0.80f, 0.320f, 1, 1, 2.00f, 0.80f, 0.455f) \
	X(CapTick, "cap_tick", "制圧 進む（10% ごと）", 1, 3, 0, 0.000f, 0.0f, 0.0f, 1.00f, 0.50f, 2, 0.130f, 24, 1.00f, 0, 0, 1, 1.00f, 0.50f, 0.130f, 1, 1, 1.00f, 0.50f, 0.170f) \
	X(CapTaken, "cap_taken", "制圧 取った", 1, 2, 0, 0.000f, 0.0f, 0.0f, 0.00f, 0.00f, 1, 0.600f, 25, 1.00f, 0, 0, 1, 0.00f, 0.00f, 0.600f, 1, 1, 0.00f, 0.00f, 0.740f) \
	X(CapLost, "cap_lost", "制圧 取られた", 1, 2, 0, 0.000f, 0.0f, 0.0f, 0.00f, 0.00f, 1, 0.600f, 26, 1.00f, 1, 0, 1, 0.00f, 0.00f, 0.600f, 1, 1, 0.00f, 0.00f, 0.890f) \
	X(EndgameWarn, "endgame_warn", "終盤の予告（4:40）", 1, 2, 0, 0.000f, 0.0f, 0.0f, 0.00f, 0.00f, 1, 0.480f, 27, 1.00f, 0, 0, 1, 0.00f, 0.00f, 0.480f, 1, 1, 0.00f, 0.00f, 1.030f) \
	X(Bridge, "bridge", "可動橋が倒れ始めた（知らせ）", 1, 2, 0, 0.000f, 0.0f, 0.0f, 0.00f, 0.00f, 1, 0.900f, 28, 1.00f, 0, 0, 1, 0.00f, 0.00f, 0.900f, 1, 1, 0.00f, 0.00f, 1.390f) \
	X(Countdown, "countdown", "秒読み（5〜1・始まり）", 1, 2, 0, 0.000f, 0.0f, 0.0f, 0.00f, 0.00f, 1, 0.180f, 29, 1.00f, 0, 0, 1, 0.00f, 0.00f, 0.180f, 1, 1, 0.00f, 0.00f, 0.410f) \
	X(Win, "win", "勝ち", 1, 1, 0, 0.700f, 0.0f, 0.0f, 0.00f, 0.00f, 1, 1.400f, 30, 1.00f, 0, 0, 1, 0.00f, 0.00f, 1.400f, 1, 1, 0.00f, 0.00f, 1.440f) \
	X(Lose, "lose", "負け", 1, 1, 0, 0.700f, 0.0f, 0.0f, 0.00f, 0.00f, 1, 1.300f, 31, 1.00f, 0, 0, 1, 0.00f, 0.00f, 1.300f, 1, 1, 0.00f, 0.00f, 1.340f) \
	X(Confirm, "confirm", "画面の決定", 0, 4, 0, 0.000f, 0.0f, 0.0f, 1.00f, 0.00f, 2, 0.120f, 32, 1.00f, 0, 0, 1, 1.00f, 0.00f, 0.120f, 1, 1, 1.00f, 0.00f, 0.100f) \
	X(DecoyShot, "decoy_shot", "分身の弾（味方の分身だけ）", 0, 3, 0, 0.000f, 5.0f, 45.0f, 4.00f, 1.50f, 6, 0.120f, -1, 0.00f, 0, 1, 1, 4.00f, 1.00f, 0.200f, 0, 1, 4.00f, 1.00f, 0.200f) \
	X(WallPush, "wall_push", "進む壁 押し出す（ディフェンダー Q）", 0, 2, 0, 0.000f, 8.0f, 60.0f, 1.50f, 0.50f, 2, 0.560f, 9, 1.00f, 0, 1, 1, 1.50f, 0.50f, 0.560f, 0, 1, 1.50f, 0.50f, 0.560f) \
	X(WallFade, "wall_fade", "壁が崩れる（8 秒の寿命）", 0, 3, 0, 0.000f, 6.0f, 45.0f, 2.00f, 1.00f, 2, 0.600f, -1, 0.00f, 0, 0, 1, 2.00f, 1.00f, 0.600f, 1, 1, 2.00f, 1.00f, 0.580f) \
	X(Canopy, "canopy", "天蓋（ディフェンダー E）", 0, 2, 0, 0.000f, 8.0f, 55.0f, 1.00f, 0.30f, 2, 0.600f, 9, 1.00f, 0, 1, 1, 1.00f, 0.30f, 0.600f, 0, 1, 1.00f, 0.30f, 0.600f) \
	X(AnchorField, "anchor_field", "アンカーフィールド（ディフェンダー F）", 0, 1, 0, 0.000f, 10.0f, 80.0f, 1.00f, 0.30f, 2, 1.000f, 20, 0.80f, 1, 1, 1, 1.00f, 0.30f, 1.000f, 1, 1, 1.00f, 0.30f, 1.000f) \
	X(BarrierOn, "barrier_on", "バリア 入（ディフェンダー右クリック）", 0, 3, 0, 0.000f, 0.0f, 0.0f, 1.00f, 0.50f, 1, 0.420f, -1, 0.00f, 0, 1, 1, 1.00f, 0.50f, 0.420f, 1, 1, 1.00f, 0.50f, 0.420f) \
	X(BarrierOff, "barrier_off", "バリア 切", 0, 3, 0, 0.000f, 0.0f, 0.0f, 1.00f, 0.50f, 1, 0.350f, -1, 0.00f, 0, 0, 1, 1.00f, 0.50f, 0.350f, 1, 1, 1.00f, 0.50f, 0.287f) \
	X(ArmorBreak, "armor_break", "アーマーブレイク（アサルト E）", 0, 2, 0, 0.000f, 0.0f, 0.0f, 1.00f, 0.30f, 1, 0.450f, 20, 0.70f, 0, 1, 1, 1.00f, 0.30f, 0.450f, 0, 1, 1.00f, 0.30f, 0.450f) \
	X(ScopeIn, "scope_in", "スコープ 入（アサルト右クリック）", 0, 3, 0, 0.000f, 0.0f, 0.0f, 1.00f, 0.00f, 1, 0.300f, -1, 0.00f, 0, 1, 1, 1.00f, 0.00f, 0.300f, 0, 1, 1.00f, 0.00f, 0.300f) \
	X(ScopeOut, "scope_out", "スコープ 切", 0, 3, 0, 0.000f, 0.0f, 0.0f, 1.00f, 0.00f, 1, 0.300f, -1, 0.00f, 0, 0, 1, 1.00f, 0.00f, 0.300f, 1, 1, 1.00f, 0.00f, 0.295f) \
	X(RecoveryField, "recovery_field", "リカバリーフィールド（サポート F）", 0, 1, 0, 0.000f, 10.0f, 70.0f, 1.00f, 0.30f, 2, 0.950f, 11, 1.00f, 1, 1, 1, 1.00f, 0.30f, 0.950f, 0, 1, 1.00f, 0.30f, 0.950f) \
	X(Road, "road", "マジックディメンション（サポート右クリック）", 0, 3, 0, 0.000f, 0.0f, 0.0f, 1.00f, 0.30f, 1, 0.420f, -1, 0.00f, 0, 1, 1, 1.00f, 0.30f, 0.420f, 0, 1, 1.00f, 0.30f, 0.420f) \
	X(FlyUp, "fly_up", "飛ぶ（オペレーター右クリック 入）", 0, 3, 0, 0.000f, 0.0f, 0.0f, 1.00f, 0.30f, 1, 0.320f, -1, 0.00f, 0, 1, 1, 1.00f, 0.30f, 0.320f, 0, 1, 1.00f, 0.30f, 0.320f) \
	X(FlyDown, "fly_down", "降りる（着地）", 0, 3, 0, 0.000f, 0.0f, 0.0f, 1.00f, 0.30f, 1, 0.450f, -1, 0.00f, 0, 0, 1, 1.00f, 0.30f, 0.450f, 1, 1, 1.00f, 0.30f, 0.570f) \
	X(FlyLoop, "fly_loop", "飛んでいる間（ループ）", 0, 5, 1, 0.000f, 0.0f, 0.0f, 0.00f, 0.00f, 1, 0.000f, -1, 0.00f, 0, 0, 1, 0.00f, 0.00f, 0.000f, 1, 1, 0.00f, 0.00f, 0.000f) \
	X(FlyLow, "fly_low", "EN が切れた = 着地を指す", 1, 2, 0, 0.000f, 0.0f, 0.0f, 0.00f, 0.00f, 1, 0.500f, -1, 0.00f, 0, 0, 1, 0.00f, 0.00f, 0.500f, 1, 1, 0.00f, 0.00f, 0.671f) \
	X(JamPulse, "jam_pulse", "ジャミングパルス（ジャマー E）", 0, 2, 0, 0.000f, 0.0f, 0.0f, 1.00f, 0.30f, 1, 0.500f, 18, 1.00f, 0, 1, 1, 1.00f, 0.30f, 0.500f, 0, 1, 1.00f, 0.30f, 0.500f) \
	X(Mirage, "mirage", "ミラージュ（ジャマー F）", 0, 1, 0, 0.000f, 10.0f, 70.0f, 1.00f, 0.30f, 2, 1.000f, 16, 1.00f, 1, 1, 1, 1.00f, 0.30f, 1.000f, 0, 1, 1.00f, 0.30f, 1.000f) \
	X(CloakOn, "cloak_on", "透明 入（ジャマー右クリック）", 0, 3, 0, 0.000f, 0.0f, 0.0f, 1.00f, 0.30f, 1, 0.400f, -1, 0.00f, 0, 1, 1, 1.00f, 0.30f, 0.400f, 0, 1, 1.00f, 0.30f, 0.400f) \
	X(CloakOff, "cloak_off", "透明 切", 0, 3, 0, 0.000f, 0.0f, 0.0f, 1.00f, 0.30f, 1, 0.420f, -1, 0.00f, 0, 0, 1, 1.00f, 0.30f, 0.420f, 1, 1, 1.00f, 0.30f, 0.409f) \
	X(Slowed, "slowed", "減速した（自機）", 0, 2, 0, 0.000f, 0.0f, 0.0f, 0.00f, 0.00f, 1, 0.450f, -1, 0.00f, 0, 0, 1, 0.00f, 0.00f, 0.450f, 1, 1, 0.00f, 0.00f, 0.466f) \
	X(ArmorBroken, "armor_broken", "破甲を受けた（自機）", 0, 2, 0, 0.000f, 0.0f, 0.0f, 0.00f, 0.00f, 1, 0.320f, -1, 0.00f, 0, 0, 1, 0.00f, 0.00f, 0.320f, 1, 1, 0.00f, 0.00f, 0.349f) \
	X(Tracked, "tracked", "張り付かれた / 印が付いた（自機）", 1, 2, 0, 0.000f, 0.0f, 0.0f, 0.00f, 0.00f, 1, 0.400f, -1, 0.00f, 0, 0, 1, 0.00f, 0.00f, 0.400f, 1, 1, 0.00f, 0.00f, 0.386f) \
	X(UltReady, "ult_ready", "奥の手がたまった", 1, 2, 0, 0.000f, 0.0f, 0.0f, 0.00f, 0.00f, 1, 0.600f, -1, 0.00f, 0, 0, 1, 0.00f, 0.00f, 0.600f, 1, 1, 0.00f, 0.00f, 0.930f) \
	X(Respawn, "respawn", "復帰した", 1, 2, 0, 0.000f, 0.0f, 0.0f, 0.00f, 0.00f, 1, 0.500f, -1, 0.00f, 0, 0, 1, 0.00f, 0.00f, 0.500f, 1, 1, 0.00f, 0.00f, 0.740f) \
	X(Draw, "draw", "引き分け", 1, 1, 0, 0.700f, 0.0f, 0.0f, 0.00f, 0.00f, 1, 1.050f, 31, 0.60f, 0, 0, 1, 0.00f, 0.00f, 1.050f, 1, 1, 0.00f, 0.00f, 1.030f) \
	X(MatchEnd, "match_end", "決着の瞬間", 1, 1, 0, 0.000f, 0.0f, 0.0f, 0.00f, 0.00f, 1, 1.200f, -1, 0.00f, 0, 0, 1, 0.00f, 0.00f, 1.200f, 1, 1, 0.00f, 0.00f, 1.290f) \
	X(Overtime, "overtime", "延長に入った", 1, 2, 0, 0.000f, 0.0f, 0.0f, 0.00f, 0.00f, 1, 0.960f, -1, 0.00f, 0, 0, 1, 0.00f, 0.00f, 0.960f, 1, 1, 0.00f, 0.00f, 1.140f) \
	X(UiBack, "ui_back", "画面の戻る", 0, 4, 0, 0.000f, 0.0f, 0.0f, 1.00f, 0.00f, 2, 0.140f, 32, 0.60f, 0, 0, 1, 1.00f, 0.00f, 0.140f, 1, 1, 1.00f, 0.00f, 0.100f) \
	X(UiMove, "ui_move", "画面のなぞる（選んでいる所が変わる）", 0, 4, 0, 0.000f, 0.0f, 0.0f, 2.00f, 0.50f, 2, 0.040f, -1, 0.00f, 0, 0, 1, 2.00f, 0.50f, 0.040f, 1, 1, 2.00f, 0.50f, 0.040f) \
	X(UiTick, "ui_tick", "値を変える（設定・bot の強さ）", 0, 4, 0, 0.000f, 0.0f, 0.0f, 2.00f, 0.50f, 2, 0.040f, 32, 0.50f, 0, 0, 1, 2.00f, 0.50f, 0.040f, 1, 1, 2.00f, 0.50f, 0.060f) \
	X(UiOpen, "ui_open", "開く（Tab の得点表・抜ける確かめ）", 0, 4, 0, 0.000f, 0.0f, 0.0f, 1.00f, 0.00f, 1, 0.140f, 32, 0.60f, 0, 0, 1, 1.00f, 0.00f, 0.140f, 1, 1, 1.00f, 0.00f, 0.130f) \
	X(UiDeny, "ui_deny", "使えない（再使用中・封印中・EN 切れ）", 0, 4, 0, 0.000f, 0.0f, 0.0f, 1.00f, 0.00f, 1, 0.160f, -1, 0.00f, 0, 0, 1, 1.00f, 0.00f, 0.160f, 1, 1, 1.00f, 0.00f, 0.150f) \
	X(BridgeFall, "bridge_fall", "可動橋が倒れる動き（距離）", 0, 2, 0, 0.000f, 20.0f, 300.0f, 0.00f, 0.00f, 2, 1.600f, -1, 0.00f, 0, 0, 1, 0.00f, 0.00f, 1.600f, 1, 1, 0.00f, 0.00f, 2.280f) \
	X(BridgeLand, "bridge_land", "可動橋が倒れ切る（距離）", 0, 1, 0, 0.000f, 20.0f, 300.0f, 0.00f, 0.00f, 2, 0.640f, -1, 0.00f, 0, 0, 1, 0.00f, 0.00f, 0.640f, 1, 1, 0.00f, 0.00f, 0.640f) \
	X(LanternOn, "lantern_on", "ランタンが点く（距離）", 0, 3, 0, 0.000f, 3.0f, 25.0f, 3.00f, 1.50f, 4, 0.400f, -1, 0.00f, 0, 0, 1, 3.00f, 1.50f, 0.400f, 1, 1, 3.00f, 1.50f, 0.850f) \
	X(LanternLoop, "lantern_loop", "灯のそば（ループ・距離）", 0, 5, 1, 0.000f, 1.5f, 12.0f, 0.00f, 0.00f, 1, 0.000f, -1, 0.00f, 0, 0, 1, 0.00f, 0.00f, 0.000f, 1, 1, 0.00f, 0.00f, 0.000f) \
	X(AmbMorning, "amb_morning", "環境 朝（ループ）", 0, 5, 1, 0.000f, 0.0f, 0.0f, 0.00f, 0.00f, 1, 0.000f, -1, 0.00f, 0, 0, 1, 0.00f, 0.00f, 0.000f, 1, 1, 0.00f, 0.00f, 0.000f) \
	X(AmbDay, "amb_day", "環境 昼（ループ）", 0, 5, 1, 0.000f, 0.0f, 0.0f, 0.00f, 0.00f, 1, 0.000f, -1, 0.00f, 0, 0, 1, 0.00f, 0.00f, 0.000f, 1, 1, 0.00f, 0.00f, 0.000f) \
	X(AmbSunset, "amb_sunset", "環境 夕焼け（ループ）", 0, 5, 1, 0.000f, 0.0f, 0.0f, 0.00f, 0.00f, 1, 0.000f, -1, 0.00f, 0, 0, 1, 0.00f, 0.00f, 0.000f, 1, 1, 0.00f, 0.00f, 0.000f) \
	X(AmbNight, "amb_night", "環境 夜（ループ）", 0, 5, 1, 0.000f, 0.0f, 0.0f, 0.00f, 0.00f, 1, 0.000f, -1, 0.00f, 0, 0, 1, 0.00f, 0.00f, 0.000f, 1, 1, 0.00f, 0.00f, 0.000f) \
	X(ShotSpinAssault, "shot_spin_assault", "連射の始め（アサルト・溜めの唸り）", 0, 3, 0, 0.000f, 0.0f, 0.0f, 2.00f, 0.50f, 1, 0.320f, -1, 0.00f, 0, 1, 1, 2.00f, 0.50f, 0.320f, 0, 1, 2.00f, 0.50f, 0.320f) \
	X(ShotTailAssault, "shot_tail_assault", "連射の終わり（アサルト・放電の尾）", 0, 3, 0, 0.000f, 0.0f, 0.0f, 3.00f, 1.00f, 1, 0.420f, -1, 0.00f, 0, 1, 1, 3.00f, 1.00f, 0.420f, 0, 1, 3.00f, 1.00f, 0.420f) \
	X(ShotSpinSupport, "shot_spin_support", "連射の始め（サポート・溜めの唸り）", 0, 3, 0, 0.000f, 0.0f, 0.0f, 2.00f, 0.50f, 1, 0.280f, -1, 0.00f, 0, 1, 1, 2.00f, 0.50f, 0.280f, 0, 1, 2.00f, 0.50f, 0.280f) \
	X(ShotTailSupport, "shot_tail_support", "連射の終わり（サポート・放電の尾）", 0, 3, 0, 0.000f, 0.0f, 0.0f, 3.00f, 1.00f, 1, 0.380f, -1, 0.00f, 0, 1, 1, 3.00f, 1.00f, 0.380f, 0, 1, 3.00f, 1.00f, 0.380f) \
	X(HitSurface, "hit_surface", "面に当たった", 0, 3, 0, 0.000f, 12.0f, 70.0f, 4.00f, 1.00f, 3, 0.234f, -1, 0.00f, 0, 1, 3, 4.00f, 1.00f, 0.234f, 1, 3, 4.00f, 1.00f, 0.234f) \
	X(BridgeCreak, "bridge_creak", "可動橋が倒れている間の軋み（橋ごと・距離）", 0, 3, 0, 0.000f, 15.0f, 220.0f, 4.00f, 2.00f, 4, 0.560f, -1, 0.00f, 0, 0, 1, 4.00f, 2.00f, 0.560f, 1, 3, 4.00f, 2.00f, 0.560f) \
	X(CapNeutral, "cap_neutral", "拠点が中立に戻った（どちらの持ち物でもない）", 1, 2, 0, 0.000f, 0.0f, 0.0f, 0.00f, 0.00f, 2, 0.700f, -1, 0.00f, 0, 0, 1, 0.00f, 0.00f, 0.700f, 1, 1, 0.00f, 0.00f, 0.700f) \
	X(AmbWind, "amb_wind", "雲海の風（4 つの空の下に続く 1 本）", 0, 5, 1, 0.000f, 0.0f, 0.0f, 0.00f, 0.00f, 1, 0.000f, -1, 0.00f, 0, 0, 1, 0.00f, 0.00f, 0.000f, 1, 1, 0.00f, 0.00f, 0.000f) \
	X(AmbCrystal, "amb_crystal", "結晶の鳴り（まばらな一発）", 0, 5, 0, 0.000f, 0.0f, 0.0f, 6.00f, 2.00f, 2, 1.360f, -1, 0.00f, 0, 0, 1, 6.00f, 2.00f, 1.360f, 1, 3, 6.00f, 2.00f, 1.360f) \
	X(ShotShotgun, "shot_shotgun", "主射撃（ディフェンダー・重散弾）", 0, 3, 0, 0.000f, 0.0f, 0.0f, 3.00f, 0.80f, 2, 0.430f, -1, 0.00f, 0, 0, 1, 3.00f, 0.80f, 0.430f, 1, 3, 3.00f, 0.80f, 0.430f) \
	X(PanelPlace, "panel_place", "加速パネルを置いた（サポート Q・距離）", 0, 2, 0, 0.000f, 6.0f, 60.0f, 2.00f, 0.50f, 2, 0.620f, -1, 0.00f, 0, 0, 1, 2.00f, 0.50f, 0.620f, 1, 1, 2.00f, 0.50f, 0.620f) \
	X(PanelBoost, "panel_boost", "加速パネルを踏んだ = 加速の入り（距離）", 0, 3, 0, 0.000f, 6.0f, 60.0f, 3.00f, 0.80f, 3, 0.600f, -1, 0.00f, 0, 0, 1, 3.00f, 0.80f, 0.600f, 1, 1, 3.00f, 0.80f, 0.600f) \
	X(BarrageWarn, "barrage_warn", "衛星攻撃の予告（2 秒・距離）", 0, 1, 0, 0.000f, 10.0f, 100.0f, 0.00f, 0.00f, 2, 1.980f, -1, 0.00f, 0, 0, 1, 0.00f, 0.00f, 1.980f, 1, 1, 0.00f, 0.00f, 1.980f) \
	X(BarrageLand, "barrage_land", "衛星攻撃の着弾（距離・16 発が続く）", 0, 1, 0, 0.000f, 10.0f, 100.0f, 3.00f, 1.00f, 4, 0.700f, -1, 0.00f, 0, 0, 1, 3.00f, 1.00f, 0.700f, 1, 2, 3.00f, 1.00f, 0.700f) \
	X(DecoyScout, "decoy_scout", "巡回する分身が探っている（味方にだけ・距離）", 0, 3, 0, 0.000f, 4.0f, 40.0f, 4.00f, 1.00f, 2, 0.320f, -1, 0.00f, 0, 0, 1, 4.00f, 1.00f, 0.320f, 1, 1, 4.00f, 1.00f, 0.320f) \
	X(FlyShiftDown, "fly_shift_down", "飛行が低空へ切り替わった（距離）", 0, 2, 0, 0.000f, 8.0f, 80.0f, 2.00f, 0.50f, 2, 0.480f, -1, 0.00f, 0, 0, 1, 2.00f, 0.50f, 0.480f, 1, 1, 2.00f, 0.50f, 0.480f) \
	X(FlyShiftUp, "fly_shift_up", "飛行が高空へ切り替わった（距離）", 0, 2, 0, 0.000f, 8.0f, 80.0f, 2.00f, 0.50f, 2, 0.480f, -1, 0.00f, 0, 0, 1, 2.00f, 0.50f, 0.480f, 1, 1, 2.00f, 0.50f, 0.480f) \

#define XGEAR_CC_SOUND_LISTEN(X) \
	X(HitTaken) \
	X(Killed) \
	X(CapLost) \
	X(RayWarn) \
	X(RayLand) \
	X(Impact) \
	X(AnchorField) \
	X(Mirage) \
	X(RecoveryField) \
	X(ShotAssault) \
	X(ShotDefender) \
	X(ShotSupport) \
	X(ShotOperator) \
	X(ShotJammer) \
	X(HitDealt) \
	X(Boost) \
	X(ScopeIn) \
	X(ScopeOut) \
	X(CrystalBreak) \
	X(CapTick) \
	X(WallPush) \
	X(Rush) \
	X(CrystalGrow) \
	X(WallFade) \
	X(DecoyShot) \
	X(Win) \
	X(Lose) \
	X(Draw) \
	X(MatchEnd) \
	X(BridgeLand) \
	X(Kill) \
	X(Canopy) \
	X(ArmorBreak) \
	X(BeamRepair) \
	X(BeamStun) \
	X(Scan) \
	X(Drone) \
	X(FlyLow) \
	X(DecoyOut) \
	X(JamPulse) \
	X(Stunned) \
	X(Sealed) \
	X(Slowed) \
	X(ArmorBroken) \
	X(Tracked) \
	X(UltReady) \
	X(Respawn) \
	X(CapTaken) \
	X(EndgameWarn) \
	X(Bridge) \
	X(Countdown) \
	X(Overtime) \
	X(BridgeFall) \
	X(BarrierOn) \
	X(BarrierOff) \
	X(Road) \
	X(FlyUp) \
	X(FlyDown) \
	X(DecoyPop) \
	X(CloakOn) \
	X(CloakOff) \
	X(LanternOn) \
	X(Confirm) \
	X(UiBack) \
	X(UiMove) \
	X(UiTick) \
	X(UiOpen) \
	X(UiDeny) \
	X(FlyLoop) \
	X(LanternLoop) \
	X(AmbMorning) \
	X(AmbDay) \
	X(AmbSunset) \
	X(AmbNight) \

#define XGEAR_CC_SOUND_LISTEN2(X) \
	X(HitTaken) \
	X(Killed) \
	X(Impact) \
	X(AnchorField) \
	X(RayWarn) \
	X(RayLand) \
	X(Mirage) \
	X(RecoveryField) \
	X(ShotAssault) \
	X(ShotSpinAssault) \
	X(ShotTailAssault) \
	X(ShotDefender) \
	X(ShotSupport) \
	X(ShotSpinSupport) \
	X(ShotTailSupport) \
	X(ShotOperator) \
	X(ShotJammer) \
	X(DecoyShot) \
	X(HitDealt) \
	X(HitSurface) \
	X(Kill) \
	X(Rush) \
	X(ArmorBreak) \
	X(WallPush) \
	X(CrystalGrow) \
	X(Canopy) \
	X(JamPulse) \
	X(DecoyOut) \
	X(BeamRepair) \
	X(BeamStun) \
	X(Scan) \
	X(Drone) \
	X(ScopeIn) \
	X(BarrierOn) \
	X(Road) \
	X(FlyUp) \
	X(CloakOn) \

#define XGEAR_CC_SOUND_LISTEN3(X) \
	X(CapLost) \
	X(HitTaken) \
	X(Killed) \
	X(Impact) \
	X(AnchorField) \
	X(RayWarn) \
	X(RayLand) \
	X(BridgeFall) \
	X(BridgeCreak) \
	X(BridgeLand) \
	X(Bridge) \
	X(CapTick) \
	X(CapTaken) \
	X(CapNeutral) \
	X(Countdown) \
	X(EndgameWarn) \
	X(Overtime) \
	X(MatchEnd) \
	X(Win) \
	X(Lose) \
	X(Draw) \
	X(Respawn) \
	X(UltReady) \
	X(AmbMorning) \
	X(AmbDay) \
	X(AmbSunset) \
	X(AmbNight) \
	X(AmbWind) \
	X(AmbCrystal) \
	X(LanternOn) \
	X(LanternLoop) \
	X(UiMove) \
	X(Confirm) \
	X(UiBack) \
	X(UiTick) \
	X(UiOpen) \
	X(UiDeny) \
	X(Stunned) \
	X(Sealed) \
	X(Slowed) \
	X(ArmorBroken) \
	X(Tracked) \
	X(FlyLow) \
	X(BarrierOff) \
	X(ScopeOut) \
	X(CloakOff) \
	X(FlyDown) \
	X(FlyLoop) \
	X(Boost) \
	X(CrystalBreak) \
	X(WallFade) \
	X(DecoyPop) \
	X(ShotAssault) \
	X(ShotDefender) \
	X(ShotSupport) \
	X(ShotOperator) \
	X(ShotJammer) \
	X(HitDealt) \
	X(HitSurface) \
	X(Kill) \
	X(BeamStun) \
	X(Scan) \
	X(Drone) \
	X(BarrierOn) \
	X(ShotShotgun) \
	X(PanelPlace) \
	X(PanelBoost) \
	X(BarrageWarn) \
	X(BarrageLand) \
	X(DecoyScout) \
	X(FlyShiftDown) \
	X(FlyShiftUp) \

#define XGEAR_CC_SKY_EQUAL_POWER 1
#define XGEAR_CC_SKY_CRYSTAL_MIN_S 7.00f
#define XGEAR_CC_SKY_CRYSTAL_MAX_S 16.00f
#define XGEAR_CC_SKY_WIND_KEYS(X) \
	X(0.0f, 0.800f) \
	X(90.0f, 1.000f) \
	X(180.0f, 0.900f) \
	X(300.0f, 0.700f) \

#define XGEAR_CC_SKY_CRYSTAL_KEYS(X) \
	X(0.0f, 0.600f) \
	X(90.0f, 0.500f) \
	X(180.0f, 0.800f) \
	X(300.0f, 1.000f) \

