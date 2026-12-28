// XGearCCCfg — cvar から決まる設定と調整値の口（完成フェーズ 段 1 ④-1・docs/86 §2）。
//   名前空間の自由関数。世界にも GameMode にも依らない = サーバーにもクライアントにも在る。
//   中身は AXGearCCGameMode のアクセサから移した物（GameMode の同じ名前の関数は転送の 1 行）。
//   挙動の組（HandIdx・Hand・FillMove・MobilityEff・Role*・IdleFwdOn・RigBoostOn）= サーバーとクライアントで同じ値でなければならない（後で GameState から配る）。
//   エイム・自由アングル（Aim*・FreeLook*）= 手元の設定（プレイヤーごと・配らない）。灯（GlowMul・HeadMul・BlueCandIdx・TeamColor）= 手元の見えの設定。
#pragma once

#include "CoreMinimal.h"
#include "XGearCCTuning.h"

class UXGearCCMovement;
class UWorld;

namespace XGearCCCfg
{
	// ---- 挙動の組 ----
	int32 HandIdx();
	const XGearCC::FHandSet& Hand();
	float MobilityEff(int32 RoleIdx);   // 圧縮後の機動の倍率
	float RoleVMax(int32 RoleIdx);
	float RoleAcc(int32 RoleIdx);
	float RoleOmega0(int32 RoleIdx);
	void FillMove(int32 RoleIdx, UXGearCCMovement* M);   // 役割と挙動の組から決まる数を全部 M へ書く（純粋に「役割と組 → 数」）
	bool IdleFwdOn();
	bool RigBoostOn();                  // xgear.CCRigBoost（リグの機体がブーストを使う）

	// ---- 手元の設定（エイム・自由アングル）----
	int32 AimIdx();
	const XGearCC::FAimSet& Aim();
	int32 AimSensStep();
	float AimSensDeg();                 // マウスの 1 カウントあたりの角 °（組の値 × 感度の段。xgear.CCAimSens で直に上書き）
	float AimTauSec();                  // 照準の追従の時定数 s
	int32 FreeLookToggle();             // 0 = 押している間（既定）/ 1 = 切り替え
	int32 FreeLookReturn();             // 0 = すぐ / 1 = なめらか（既定）/ 2 = 船体がその向きへ向き直る
	int32 FreeLookNums();               // 0 = 保持の組（エイム 2）の数（既定）/ 1 = 今のエイムの組と同じ数
	float FreeLookYawLimit();           // 左右の範囲（船首から）。180 = 全方向
	float FreeLookReturnTau();          // なめらかに戻る時定数 s
	const XGearCC::FAimSet& FreeLookSet();
	float FreeLookSens();
	float FreeLookTau();
	const TCHAR* FreeLookReturnName(int32 R);

	// ---- 🔴 段 6: 保存する設定（docs/89 §8。置き場 = XGearPlatform の FXGearSettings）----
	void ApplySettings(const TCHAR* Why);   // 保存した設定を手元の cvar へ当てる（自動のランは当てない = ログに残す）
	FString SettingsLines();                // 設定の画面の CC の行
	void SettingsButton(int32 Which);       // 0 照準− / 1 照準+ / 2 自由− / 3 自由+ / 4 方式 / 5 戻り方 / 6 効果+ / 7 知らせ+
	// 🔴 Ric 2026-11-24（指示 9）: CC のタイトルの「設定」の画面の行（名前・今の値・− / + で 1 段）。0 照準の感度 / 1 自由アングルの感度 / 2 自由アングル / 3 離したとき / 4 全体の音量 / 5 効果の音量 / 6 知らせの音量
	int32 SettingsRowCount();
	FString SettingsRowName(int32 Row);
	FString SettingsRowValue(int32 Row);
	void SettingsRowStep(int32 Row, int32 Dir);
	float Volume(int32 Cat);                // 0 = 効果 / 1 = 知らせ（全体 × 種類）
	// 🔴 段 6: CC の HUD の書体（欧文 Roboto + 日本語 = 置き場の書体 か エンジン同梱の DroidSansFallback）。xgear.CCHudFont 0 = エンジンの小さい書体
	class UFont* HudFont();
	class UFont* HudFontLight();   // p228: 名札の細い書体（欧文 Roboto-Light + 日本語 XGearJPLight.ttf）。無ければ HudFont() へ落ちて 1 回だけ 🔴
	// 🔴 β P2（Ric 2026-11-24・docs/78 §5u-2）: 書体の組（見え 4 のとき HUD の字はすべてこれ = HudFont / HudFontLight もこれを返す）= xgear.CCHudFontSet（1 A・2 B・3 C・0 = 前の書体）。
	//    Face 0 = 字（欧字 斜めの SemiBold + 日本語 Medium）/ 1 = 名札の細い字（欧字 Light + 日本語 Light）/ 2 = 数字（欧字 斜めの Bold だけ）。無い = 前の書体へ落ちる（1 回 🔴）
	int32 HudFontSet();
	// 🔴 tune6 段 4（Ric 2026-12-11・docs/94 §2.14）: HUD の全刷新（HUD3）
	int32 Hud3();                       // xgear.CCHud3（1 = 既定 = 新しい HUD / 0 = 前の HUD 全体）
	float Hud3Back();                   // xgear.CCHud3Back（枠の下に敷く暗い板の不透明度・既定 0.60）
	float HudDarkDim();                 // xgear.CCHudDarkDim（終盤の暗闇の中で HUD の明るさに掛ける数・既定 1.0 = 変えない）
	float HudXhair5();                  // xgear.CCHudXhair5（照準 v5 の大きさ = 画 256 に掛ける数・既定 0.175 = 1600 × 900 で約 45 px〔tune7・前 = 0.35〕）
	int32 Hud3Ring();                   // xgear.CCHud3Ring（復帰待ちの輪: 0 = 既定 = 復帰に向けて満ちる / 1 = 残りが減る）
	int32 Hud3TeamFrame();              // xgear.CCHud3TeamFrame（1 = 枠の色 = 自チームの色 / 0 = いつも青の絵）
	int32 Hud3Hourglass();              // xgear.CCHud3Hourglass（0 = 終盤までの時計を出さない / 1 = 出す）
	int32 Hud3Panel();                  // xgear.CCHud3Panel（1 = 左下のパネルを右へ伸ばす / 0 = 前の形）
	int32 Hud3Fit();                    // xgear.CCHud3Fit（1 = 受けの中の印を、形がひし形に収まる中心と大きさで置く / 0 = 絵の中心）
	int32 HudChibi();                   // xgear.CCHudChibi（デフォルメの画を出す所のビット: 1 味方の列 / 2 自分のパネル / 4 キルログ / 8 名札）
	int32 HudChibiTest();               // xgear.CCHudChibiTest（1 = 試しの画）
	int32 HudChibiVer();                // xgear.CCHudChibiVer（6 = v6 の 2 層 = 既定 / 5 = v5 の 2 層 / 1 = v1 の 1 層）
	int32 Hud3Killer();                 // xgear.CCHud3Killer（2 = 既定 = 倒した敵のデフォルメの機体 + 倒した敵のチームの色の枠 / 1 = tune7 = 倒した敵のひし形の印 / 0 = その前 = 自分の印）
	int32 Hud3RingClear();              // xgear.CCHud3RingClear（1 = 復帰待ちの間、輪の中に写る機体の印・名札・棒を描かない）
	void SetHud3Live(bool bLive);       // このフレームは HUD3 で描く（HUD がフレームの頭で置く）
	bool Hud3Live();
	// 🔴 HUD4（Ric 2026-12-14・docs/94 §2.15〜2.16）: HUD3 の配置のまま見えを HUD4 の部品へ（1 = 既定 / 0 = HUD3）
	int32 Hud4();                       // xgear.CCHud4
	int32 Hud4Blur();                   // xgear.CCHud4Blur（後ろのぼかし: 1 = 板ごと〔Slate〕/ 2 = 1 枚〔post buffer〕/ 0 = ぼかさない）
	float Hud4BlurPx();                 // xgear.CCHud4BlurPx（σ・見本 1672 幅の画素 = 画面の高さ ÷ 941 を掛けて使う・既定 6）
	float Hud4White();                  // xgear.CCHud4White（板の白の混ぜ・既定 0.06）
	float Hud4Dark();                   // xgear.CCHud4Dark（板の暗い色 #0A0E16 の濃さ・既定 0.18）
	float Hud4Glint();                  // xgear.CCHud4Glint（上の縁の照り・既定 0.55）
	float Hud4Refl();                   // xgear.CCHud4Refl（斜めの淡い反射・既定 0.05）
	float Hud4TextShadow();             // xgear.CCHud4TextShadow（字の後ろの淡い暗い影・既定 0）
	int32 HudMock();                    // xgear.CCHudMock（比べの画の場面 = 見本の数と名前で描く・既定 0・チート）
	void SetHud4Live(bool bLive);       // このフレームは HUD4 で描く（HUD がフレームの頭で置く）
	// 🔴 HUD4（批評役 3 回目）: HUD4 のチームの色 = xgear.CCHud4TeamTone 0（既定）= TeamColor と同じ / 1 = 部品の青（78, 184, 232）と赤（232, 85, 114）
	int32 Hud4TeamTone();
	float Hud4SkillK();                 // 🔴 HUD4b 段 F1: xgear.CCHud4SkillK（スキルの絵・キーの札・間隔の倍率・既定 1.30）
	float Hud4StoreK();                 // 🔴 HUD4b 段 F2: xgear.CCHud4StoreK（右上のストアの倍率・既定 0.75）
	int32 HudTrackAll();                // 🔴 HUD4b 段 G 直し 13: xgear.CCHudTrackAll（字間を全部の字で効かせる・既定 0）
	int32 HudStamp();                   // 🔴 HUD4b 段 G 直し 10: xgear.CCHudStamp（枚に HUD の時計を刻む・既定 0）
	int32 HudLayerLog();                // 🔴 HUD4c 4: xgear.CCHudLayerLog（世界の印と定位置の HUD の重なりを名指しする計器・既定 0）
	int32 HudLayerHits();               // 🔴 HUD4c 4: 重なりの始まりの数（撮る口 15 が読む）
	void NoteHudLayerHit();
	int32 HudCoreMarkMock();            // 🔴 HUD4c 4: xgear.CCHudCoreMarkMock（見本の場面 = コアの方向の印を左の端の味方の列と撃破の札の間へ・既定 0）
	float HudCoreMarkMockY();           // xgear.CCHudCoreMarkMockY（その高さ・既定 0.28）
	int32 Hud4SmallEdge();              // 🔴 HUD4b 段 F 直し 6: xgear.CCHud4SmallEdge（小さい字の縁取り 2 画素・既定 1）
	float Hud4StoreInfoK();             // 🔴 HUD4b 段 F2: xgear.CCHud4StoreInfoK（R の画面の説明の欄の倍率・既定 1）
	float H4VicCamLookZ();              // 🔴 HUD4b 段 G 直し 6: xgear.CCH4VicCamLookZ（勝ちのカメラが見る所の高さ cm）
	int32 H4Victory();                  // 🔴 HUD4b 段 G3: xgear.CCH4Victory（勝利の演出）
	int32 H4MapV(); float H4MapZoom(); int32 H4MapFull(); int32 H4MapMock();   // 🔴 HUD4b 段 H: ミニマップ v2・全体の地図
	bool MapOpen(); void SetMapOpen(bool bOpen);   // 🔴 HUD4b 段 H2: 全体の地図が開いている（HUD が毎フレーム置く・2 フレーム置かれなければ切れる）
	bool MapStopsAim();                 // 🔴 HUD4b 段 H2: 全体の地図の間は照準と射撃を止める（xgear.CCH4MapStop）
	int32 H4Dmg(); int32 H4Jam(); int32 H4Danger();   // 🔴 HUD4b 段 G4: ダメージの合計と知らせの行・妨害・危険の縁
	int32 H4DmgMock(); int32 H4ShieldMock(); float H4JamMock(); float H4DangerMock();   // 🔴 HUD4b 段 G4: 見本の口
	float H4VicHold();                  // 🔴 HUD4b 段 G3: xgear.CCH4VicHold（勝ちの時にリザルトへ移るまでの秒）
	int32 H4VicCam();                   // 🔴 HUD4b 段 G3: xgear.CCH4VicCam（自分の機体のカメラへ替える）
	FVector H4VicCamOfs();              // 🔴 HUD4b 段 G3: 勝ちのカメラ（前・横・高さ cm）
	int32 H4VicMock();                  // 🔴 HUD4b 段 G3: xgear.CCH4VicMock（確認部屋で流す）
	int32 Hud4MarkV();                  // 🔴 HUD4b 段 F3: xgear.CCHud4MarkV（1 = 細い線の印・0 = 前の絵）
	float Hud4MarkPx();                 // 🔴 HUD4b 段 F3: xgear.CCHud4MarkPx（印の一辺・1080p の画素・既定 34）
	int32 Hud4BlurBand();               // 🔴 HUD4b 段 F4: xgear.CCHud4BlurBand（1 = 板ごとのぼかしを形の内の帯 3 本で）
	FLinearColor Hud4TeamColor(int32 Team, int32 LocalTeam);
	// 🔴 HUD4 段 B（docs/100 §9.6・§9.7）: ストアのガワ（手元だけ・購入の仕組みは無い）
	bool StoreOpen();                   // R のストアの画面が開いている（HUD が毎フレーム置く・2 フレーム置かれなければ切れる）= 照準と射撃を止める・カーソルを出す
	void SetStoreEscEaten();            // ストアが Esc を食べた（閉じた）= このフレームから 3 フレームの間、流れと確認部屋の Esc は同じ押しを読まない
	bool StoreEscEaten();
	void SetStoreOpen(bool bOpen);
	int32 StoreKeysPractice();          // xgear.CCStoreKeysPractice（1 = 確認部屋でも 1・2・3・R・G はストア / 0 = 練習の口）
	bool StoreKeysOff();                // 実キーのリグ（練習の口のキーを試す）の間 = ストアのキーを止める
	void SetStoreKeysOff(bool bOff);
	int32 StoreBal();                   // xgear.CCStoreBal（残高の見え・−1 = ガワの既定 0）
	int32 StoreRate();                  // xgear.CCStoreRate（+N/s の見え・0 = 出さない）
	int32 StoreBought();                // xgear.CCStoreBought（買った後の見えのビット 1 = 1 番・2 = 2 番・4 = 3 番・−1 = ガワの状態）
	FString StoreRsv();                 // xgear.CCStoreRsv（予約の並び = 品の番号の字の並び 例 "21" = 2 番が #1・1 番が #2 / 空 = ガワの状態）
	int32 StoreFund();                  // xgear.CCStoreFund（基金の帯 = 埋まった区切り 0〜5・−1 = ガワの状態）
	int32 StoreSel();                   // xgear.CCStoreSel（選ぶ品 0〜2・−1 = ガワの状態）
	int32 StoreOpenForce();             // xgear.CCStoreOpen（1 = R の画面を開いたままの見え・0 = ガワの状態）
	float StoreHold();                  // xgear.CCStoreHold（長押しの輪の満ちの見え 0〜1・−1 = ガワの状態）
	// 🔴 HUD4 段 C（docs/94 §2.17）: リスポーン待ちの画面の口
	int32 Resp4();                      // xgear.CCResp4（1 = 既定 = HUD4 のリスポーン待ちの画面 / 0 = 段 A の輪）
	float Resp4BlinkSec();              // xgear.CCResp4BlinkSec（下段の点滅の周期 1.6 秒）
	float Resp4BlinkMin();              // xgear.CCResp4BlinkMin（最も暗い時の明るさ 0.35）
	float Resp4Plate();                 // xgear.CCResp4Plate（暗い板の濃さの倍率 1 = 絵のまま 0.62〜0.79）
	float Resp4Blur();                  // xgear.CCResp4Blur（後ろのぼかし 11 = 1080 の画素の σ・0 = ぼかさない）
	int32 Resp4MockRun();               // xgear.CCResp4MockRun（見本の場面 3 の残り秒 = 0 で 7 秒のまま / 1 で 10 → 0 を回す）
	float Resp4Slow();                  // xgear.CCResp4Slow（入り・出・数の替わりの動きを N 倍遅く = 撮る時）
	int32 StoreHoldKind();
	int32 Meet();                       // 🔴 HUD4 段 D: xgear.CCMeet（1 = 既定 = 作戦会議 / 0 = 前のロール選択の画面）              // xgear.CCStoreHoldKind（xgear.CCStoreHold の輪の種類 2 = 左 = 自チームの色・既定 / 3 = 右 = 白）
	int32 StoreRsvNow();                // xgear.CCStoreRsvNow（1〜3 = 値が変わった時にその品の予約を足す / 外す = 右長押しと同じ・動きを見る）
	float StoreFlySlow();               // xgear.CCStoreFlySlow（予約の動きの長さの倍率・既定 1 = 550 ms・撮る時に遅く）
	void SetStoreRect(int32 K, const FVector4f& R);   // HUD が描いた品（0〜2）と予約の口（10〜12）の線の箱（画面の画素）= 実キーのリグがカーソルを置く所
	FVector4f StoreRect(int32 K);
	bool Hud4Live();
	class UFont* HudFontOfSet(int32 Set, int32 Face);   // Face 3 = 大きな数字（Ric 2026-11-25: 組 7 = Kanit・ほかの組 = その組の数字）
	float HudFaceDy(int32 Set, int32 Face);             // 字の縦の位置を書体 A にそろえる（em・字の上の端に足す・xgear.CCHudFaceDy 0 = 0）

	// ---- 🔴 docs/78 §5t（Ric 2026-11-24）: 右クリックのアビリティ・ジャマーの強化・進む壁（サーバーの規則が読む = 手元の見えは GameState::Rule5t を読む）----
	int32 Skill5t();                    // xgear.CC5t（ビット 1 右クリック / 2 ジャマーの強化 / 4 進む壁 / 8 bot が使う・既定 15・0 = b272 の振る舞い）
	int32 Tune();                       // 🔴 docs/78 §5z-15: xgear.CCTune（機体とスキルの調整のビット・0 = 前の仕様）
	int32 TuneB();                      // 🔴 docs/78 §5z-17: xgear.CCTuneB（1 衛星攻撃 v2 / 2 巡回する分身・サーバーだけ）
	int32 VoKillTeam();                 // 🔴 tune4（docs/78 §5z-24）: xgear.CCVoKillTeam（1 = 撃破のアナウンスをチームで共有）
	float KillChainSec();               // xgear.CCVoKillChainSec（連続の撃破と数える秒・サーバーの規則と手元の前の道の両方が読む）
	int32 RoleMisfire();                // 🔴 docs/78 §5z-26: xgear.CCRoleMisfire（1 = 分身を割った本人へ知らせる・サーバーは数を書く / 手元は鳴らす）
	float RoleMisfireCd();              // xgear.CCRoleMisfireCd（同じ本人へ知らせる間隔 秒）
	int32 RoleDroneWarn();              // xgear.CCRoleDroneWarn（1 = ドローンに狙われて近い本人の SeenBits 4 を書く）
	float DroneWarnM();                 // xgear.CCDroneWarnM（近いと数える距離 m）
	int32 Ri();                         // 🔴 RI1 段 2: xgear.CCRi（サーバーの規則が読む・1 オーバードライブ / 2 回復の弾 / 4 スローフィールド / 8 エナジーシールド / 16 財布・購入・ポーチ / 32 ロール専用アイテム・既定 63）
	int32 PanelAll();                   // 🔴 Rb 2026-12-28 23:27: xgear.CCPanelAll（サーバーの規則が、品の加速パネルを置く時だけ読む・1 = 敵も味方も踏める = 既定 / 0 = 前 = 置いたチームだけ）
	bool LocalUnknown(const class UWorld* W);     // 🔴 RI1 段 3（台帳 C-458）: クライアントで手元の人の機体がまだ届いていない = 敵味方で門を分ける見えは「全部 敵」に倒す
	int32 LocalTeamTrue(const class UWorld* W);   // 手元の人の機体の本当のチーム（届いていなければ −1・リグを見ない）
	void NoMeNote(const class UWorld* W, int32 Site, int32 VictimTeam, bool bAsAlly);   // 計器（開発の版だけ）: 門 0 当たりの光 / 1 撃破の見せ場 / 2 杭の穴 / 3 回復の弾 / 4 状態の効果 / 5 スキルの効果の門 / 6 機体ごとの技の見え / 7 復帰の光 / 8 間の効果
	void NoMeTick(const class UWorld* W, float Dt);                                      // 計器: 本当の窓のフレームを数え、行 [CC-NOME] を出す
	int32 RiOf(const class UWorld* W);  // 🔴 RI1 段 2: 全員に配られた技の規則のビット（GameState::RuleRi）
	int32 TuneOf(const class UWorld* W);   // 全員に配られたビット（GameState::Rule5t の上の 8 ビット）= 手元の見えが読む
	const struct XGearCC::FWeapon& WeaponOf(int32 Role, int32 TuneBits);   // 役とビットから武器の行（xgear.CC5tP の上書きつき）
	float AltP(const TCHAR* Key, float Def);   // xgear.CC5tP の "名前=値" の上書き（無ければ Def = XGearCC::Alt の表の値）
	FString AltPLine();                 // 今の上書きの一覧（記録の行）

	// ---- 手元の見えの設定 ----
	int32 OperatorEndgame();            // 段 8 の候補: xgear.CCOperatorEndgame（1 = 既定 = 終盤の上乗せあり）
	int32 Balance();                    // 段 7: xgear.CCBalance（0 = 倍率なし）
	float BalDmgK(int32 Role);          // 段 7: 主射撃のダメージの役ごとの倍率（0 のとき 1.0）
	float GlowMul();                    // 機体の足元の灯の倍率（xgear.CCGlowMul・既定 1）
	float HeadMul();                    // 機体の前照灯の倍率（xgear.CCHeadMul・既定 1）
	int32 BlueCandIdx();
	int32 HudLook();                    // 🔴 段 6 b: 試合の HUD の見え（xgear.CCHudLook・既定 1 / 0 = 前の見え）
	bool NetWaitAllow();                // p250c: 入力の列が空で貸しが上限のとき、遅い時計の許しで待つ（xgear.CCNetWaitAllow・既定 1・サーバーだけが読む）
	bool NetFirstHold();                // 🔴 tune2: 最初の入力が届くまで番号を進めない（xgear.CCNetFirstHold・既定 1・サーバーだけが読む）
	int32 MoveKindWant(const TCHAR*& OutWhy);   // 🔴 tune9 段 1: 走行の型（xgear.CCMoveKind・−1 = 自動 = 1。道具のランは 0）= サーバーだけが読む（試合の始めに GameState::MoveKind へ）
	int32 NetWarmFrames();              // 🔴 tune2: 自機の予測を始める前の「落ち着いたフレーム」の数（xgear.CCNetWarmFrames・既定 20・手元だけが読む）
	float CloneShotKOf(int32 TuneBits, bool bUlt);   // 🔴 tune2: 分身の弾の倍率（xgear.CCTuneB のビット 4 で + 0.15）
	float CloneCdSecOf(int32 TuneBits);   // 🔴 tune3: 分身（E）の再使用の秒（xgear.CCTuneB のビット 8 で 16 → 12）
	int32 RiLook();                     // 🔴 RI1 段 2: xgear.CCRiLook（技 3 つの新しい見え = 1 霜 / 2 ロックの印 / 4 オーバードライブの金の縁と秒 / 8 過熱の輪・既定 15。重さと画素の A-B-A の口 = 手元の見えだけ）
	int32 HudDenyFx();                  // 🔴 tune2: 置けない Q の合図（xgear.CCHudDenyFx・0 無し / 1 置けない Q だけ / 2 「使えない」の音の時は全部）
	float HudDenyHold();               // 確かめ（tune2）: 揺れを止めて描く進み（出荷の版では -1）
	bool RigPanelReject();              // 試しの口（tune2）
	bool RigPanelRejectKill();          // 試しの口（tune3 段 0）: 退けた刻みにその機体を倒す
	bool RigPanelNoUndo();              // 試しの口（tune3）: 退けても速さを戻さない = 台本 37 ⑥〜⑧ の陰性対照（出荷の版では偽）
	float RigKill2Sec();                // 試しの口（tune4）: 人の機体が同じ刻みに 2 機を倒す試合の秒（出荷の版では 0）
	float RigKill2LagSec();             // 試しの口（tune4）: リグの段 1 の撃破の知らせをずらす秒（+ = 後に・− = 先に。出荷の版では 0）
	float RigDroneHumanSec();           // 試しの口（tune4 の 2 つ目の追記・網の監査 g の N-13）: 敵のオペレーターの bot が人の機体へドローンを出し始める試合の秒（出荷の版 = 0）
	float RigPlaceHatchSec();           // 試しの口（tune2）
	bool RigSpeedK1();                  // 試しの口（tune2）: 速さの倍率を配らない（出荷の版では偽）
	int32 FxShard();                    // p251: 破片の形（xgear.CCFxShard・1 = 既定 = 薄い半透明の剥片 / 0 = 前の六角柱の不透明の破片）
	int32 FxP1();                       // docs/93 P1: 効果のビット（xgear.CCFxP1・既定 7・1 倒れる絵 / 2 弾の筋・当たり・砲口 / 4 機体の色分け / 8 スキル = 8 は予約 / 16 素材つきの版〔爆発のコマ送り・弾の尾・機体の部品〕= 既定は切）
	int32 FxLook();                     // 🔴 段 6 b: 帯・見せ弾・火花の見え（xgear.CCFxLook・既定 1 / 0 = 前）
	FLinearColor TeamColor(int32 Team, int32 LocalTeam);   // 相対色: LocalTeam = 青の候補 / ほか = 赤
	// 🔴 docs/100 §7.1（Ric 2026-12-10）: 実際のチームの色。青のチームの番号はサーバーが決めて GameState::BlueTeam で配る。手元は毎フレーム写す
	bool TeamColorAbs();                                // xgear.CCTeamColorAbs（1 既定 = 実際の色 / 0 = 相対色 = 前の作り）
	bool TeamIsBlue(int32 Team, int32 LocalTeam);       // このチームを青で描くか（実際の色 = 青のチームか / 相対色 = 自分のチームか）
	int32 ColorTeam(const UWorld* W);                   // 青で描くチームの番号（実際の色 = サーバーの決めた青のチーム / 相対色 = 手元の自機のチーム）
	void SyncBlueTeam(const UWorld* W);                 // GameState の BlueTeam を手元の写しへ（描く側が毎フレーム呼ぶ）
	int32 BlueTeamNow();                                // 手元の写し（0 = チーム A が青 / 1 = チーム B が青）
	bool BoardSwapAB();                                 // 焼いた A = 青・B = 赤の盤面の材を入れ替えて当てるか（実際の色で、青のチーム = B）
	int32 LocalTeam(const UWorld* W);   // 最初のローカルのプレイヤーコントローラーの機体（AXGearCCPawn）の Team。居なければ 0
}

// GameMode（確認部屋のキー・リグ・表の印字）がまだ読み書きする cvar の変数（定義 = XGearCCCfg.cpp）
extern int32 GXGearCCBlue;
extern float GXGearCCMobK;
extern float GXGearCCVMax;
extern float GXGearCCAcc;
extern float GXGearCCOmega0;
extern int32 GXGearCCRide;
extern int32 GXGearCCHand;
extern int32 GXGearCCAim;
extern int32 GXGearCCAimSensStep;
extern int32 GXGearCCBoostInf;
extern int32 GXGearCCRigBoost;
extern int32 GXGearCCFreeLookToggle;
extern int32 GXGearCCFreeLookReturn;
extern int32 GXGearCCFreeLookNums;
