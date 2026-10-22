// XGearData.h — 🔴 v124 / docs/56 §4: **検査が読む値は、人が読む文から取らない。**
//
// なぜ要るか（3 版の実害）
// ----------------------
//   v117  正規表現が**半角スペース 1 個**を取り違えて全件を捨てた
//   v122  「太字の内側に単位がある」を**2 回**取り違えた（`**129 個**` ↔ `**129** 個`）
//   v123  列番号を 1 つずらして読み、**実ログには出ていた陽性を FAIL と報告しかけた**
//
//   いずれも「**実装は正しいのに検査が壊れた**」= 検査の信用が落ちる最悪の型。
//   そして 3 件とも原因は同じで、**人向けの日本語の文から値を拾っていた**ことにある。
//   文は読みやすさのために書き換わる（単位の位置・区切り・順番）。
//   読みやすさを直すたびに検査が壊れるなら、**取り方そのものが壊れている**。
//
// 規則（docs/56 §4 / Ric 裁定 v124）
// ---------------------------------
//   🔴 同じ型の欠陥を 3 版続けて踏んだら、個別に直すのをやめて**構造を変える**。
//
// 何をしたか
// ----------
//   人向けの行は**そのまま残す**（Ric が読む量は減らさない）。
//   その隣に、**機械だけが読む 1 行**を出す:
//
//      [XGDATA] gear.size key=GEAR_09 w=0.647 d=0.242 h=0.981 area=0.635
//
//   ・値は**名前で引く**（位置・列番号で引かない）
//   ・区切りは**半角スペース 1 個**、`k=v` のみ。装飾・単位・太字を**入れない**
//   ・文字列値は `"` で囲む（空白を含められる）
//   → 人向けの文をいくら書き換えても、検査は一切壊れない。
#pragma once

#include "CoreMinimal.h"

namespace XGearData
{
// 1 レコード分の組み立て。使い方:
//     XGearData::FRec R(TEXT("gear.size"));
//     R.Add(TEXT("key"), Key).Add(TEXT("w"), W).Add(TEXT("area"), A);
//     R.Emit();
struct FRec
{
	explicit FRec(const TCHAR* InTag) : Tag(InTag) {}

	FRec& Add(const TCHAR* K, float V)
	{
		Body += FString::Printf(TEXT(" %s=%.4f"), K, V);
		return *this;
	}
	// 🔴 UE5 の FRotator / FVector は **double**。float だけだと
	//   `Add(TEXT("roll"), Rot.Roll)` が float/int32/bool の間で曖昧になり、
	//   呼び出し側にキャストを強いる（= 書き間違いの余地を作る）。
	//   計器は「正しく使うのが易しい」側に倒す。
	FRec& Add(const TCHAR* K, double V)
	{
		Body += FString::Printf(TEXT(" %s=%.4f"), K, (float)V);
		return *this;
	}
	FRec& Add(const TCHAR* K, int32 V)
	{
		Body += FString::Printf(TEXT(" %s=%d"), K, V);
		return *this;
	}
	FRec& Add(const TCHAR* K, bool V)
	{
		Body += FString::Printf(TEXT(" %s=%d"), K, V ? 1 : 0);
		return *this;
	}
	// 文字列は "" で囲む。中の " は落とす（書式を壊さないことを最優先する）
	FRec& Add(const TCHAR* K, const FString& V)
	{
		Body += FString::Printf(TEXT(" %s=\"%s\""), K, *V.Replace(TEXT("\""), TEXT("")));
		return *this;
	}

	void Emit() const
	{
		// 🔴 Warning で出す（Log だと既定の verbosity で落ちる版がある = 検査が空振りする）
		UE_LOG(LogTemp, Warning, TEXT("[XGDATA] %s%s"), *Tag, *Body);
	}

private:
	FString Tag;
	FString Body;
};
}   // namespace XGearData
