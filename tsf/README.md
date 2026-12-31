# sofia-ime-tsf

[日本語](README.md) | [English](README.en.md)

バージョン 0.1.0

Windows の Text Services Framework（TSF）で動く「本物版」SofiaIME の
土台です。プラットフォーム非依存の変換コア（Linux でテスト可能）と、
`_WIN32` ガード付きの Windows 専用 TSF COM 骨格を組み合わせています。

> **注意: Windows 実機では未確認です。** TSF 骨格は Linux 上で
> （Windows コードをプリプロセッサで除外した状態で）ビルド・テストした
> だけです。登録・コード署名・実機確認は未実施で、段階計画は
> [INTEGRATION.md](INTEGRATION.md) にまとめています。

## 機能

- **変換コア**（`src/converter.hpp` / `src/converter.cpp`）
  - 読みから漢字・かな・顔文字・絵文字の候補を返す辞書（スコア順）。
  - 読みの正規化: 前後空白の除去、カタカナ→ひらがな、
    ローマ字→ひらがな（促音・「nn」の扱いを含む）。
  - 前方一致による補完候補。
  - 辞書に無い読みは、読み自体をかな候補として返すフォールバック。
  - `CandidateSession`: 候補選択の状態機械
    （Idle → Composing → Selecting → Committed / Cancelled）。
    次／前候補の循環、番号指定選択に対応。
- **TSF 骨格**（`src/tsf_skeleton.hpp` / `src/tsf_skeleton.cpp`）
  - `ITfTextInputProcessorEx` を実装する `SofiaTextService` のクラス宣言
    （Windows 専用、`_WIN32` ガード付き）。`ITfKeyEventSink`、
    `ITfCompositionSink`、`ITfThreadMgrEventSink` 等の追加方針も明記。
  - `DllRegisterServer` / `DllUnregisterServer` / `DllGetClassObject` /
    `DllCanUnloadNow` のスタブ。
  - CLSID とプロファイル GUID は**プレースホルダ**（全ゼロ系）であり、
    実登録前に必ず新規 GUID へ差し替えること。登録予定のレジストリ
    キーは `RegistrationPlan` で確認でき、プレースホルダ検出も行う。
- **デモ CLI**（`sofia-ime-demo`）: 引数の読みを変換して候補を表示。

## ビルド

CMake 3.16 以上と C++17 コンパイラが必要です。

```sh
cmake -S . -B build -DCMAKE_BUILD_TYPE=Release
cmake --build build
cd build && ctest --output-on-failure
./sofia-ime-demo ねこ
```

## 構成

```
CMakeLists.txt
INTEGRATION.md          # SofiaIME 第一版への取り込み計画
src/
  converter.hpp/.cpp    # プラットフォーム非依存の変換コア
  tsf_skeleton.hpp/.cpp # Windows TSF COM 骨格（_WIN32 ガード付き）
  main.cpp              # デモ CLI
tests/
  test_main.cpp         # 単体テスト（外部フレームワーク不要）
```

## 状態

- バージョン 0.1.0、初期の土台。
- コアロジックは Linux で実行できる単体テストでカバー。
- **Windows での動作は未確認**: MSVC ビルド、`regsvr32` 登録、署名、
  Windows 実機での入力確認はいずれも未実施。
