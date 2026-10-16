// XGearVisualProbe — 🔴 v114 / docs/65 §3: 出荷品質の精査機構（ポップ / 静止 / 無反応）
//
// 正典 = docs/65 §3。三原則「**出るときは生まれ、居る間は生きており、触れば応える。**」
//
// 🔴 **なぜ画素ではなく「描画の入力」を測るのか**（docs/56 §1e の適用）:
//   v89 で画素プローブを書いたとき、枠線とキー文字を拾って状態を取り違え、
//   **閾値を 2 度動かしかけた**。そこで測る対象を「描画を駆動している値」へ移した。
//   本件はさらに **フレーム分解能**が要る:
//     ・ポップ = 「1 フレームで 0% → 100%」。**全フレームを見ないと**中間の有無は言えない。
//     ・スクショは 1 枚あたり 400ms 級のヒッチを作る（[PERFFLOOR] が計器由来として除外している）。
//       連続フレームを撮ると **DeltaTime が膨らみ、0.25s の遷移が 1 フレームで終わる** —
//       つまり**計器が、測ろうとしている遷移そのものを壊す**（「計器は自分を測る」）。
//   → したがって**毎フレームの描画パラメータを engine 側で記録する**のが唯一健全な経路。
//      画素側は **dt に依らない「静止」の突合**にだけ使う（§3 の独立 2 経路 = docs/56 §1d）。
//
// 🔴 **計測専用**。ゲームの挙動・判定・経済・見えに一切触れない（docs/65 §0a 不可侵）。
//   既定で**何も変えない**。`xgear.VisProbeCtl` は**検査の対照専用**（既定 0）。
#pragma once

#include "CoreMinimal.h"

class UWorld;

namespace XGearVis
{
// 1 要素 × 1 フレームの標本。描画している当人が毎フレーム呼ぶ。
//   Alpha = 不透明度（0〜1）/ Scale = **連続量**（大きさ・充填率・針の角度など）
//   X,Y,W,H = 画面上の外形[px] / C = 色
//   🔴 「描いていないフレームは呼ばない」= それが**不在**の定義になる。
XGEAR5_API void Note(const TCHAR* Key, float Alpha, float Scale,
                     float X, float Y, float W, float H, const FColor& C);

// 常設 HUD など「後から重なるもの」を障害物として登録する（v113 §R の死角対策）。
//   描画順を持つので、**後に描かれたものだけ**が遮蔽として数えられる。
XGEAR5_API void NoteBlocker(const TCHAR* Key, float X, float Y, float W, float H);

// 入力が**受理された**フレームに呼ぶ（反応検査の起点）。
//   ElemKey = その入力が変化させるはずの要素。
XGEAR5_API void NoteInput(const TCHAR* InputKey, const TCHAR* ElemKey);

// フレーム末に 1 回（AXGearHUD::DrawHUD の最後）。在/不在の確定と集計を行う。
XGEAR5_API void Frame(UWorld* World);

// ラン終了時（[SMOKE] end / EndPlay）。棚卸しの全文を出す。
XGEAR5_API void Report();

// 🔴 検査の対照（既定 0 = 製品は一切変わらない）
//   1 = 指定要素（ストア）に 0.25s のフェードインを**足す** → ポップ検出器の**陰性**対照
//       （「遷移があれば ポップ と言わない」ことの証明。常に ポップ と言う検出器は無価値）
XGEAR5_API int32 Ctl();
}
