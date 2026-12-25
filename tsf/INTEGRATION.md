# SofiaIME 第一版への取り込み方と段階計画

この文書は、SofiaIME の `tsf/` に取り込んだ TSF 土台（バージョン 0.1.0）を
Windows TSF ベースの「本物版」として育てるための計画です。

> **現状: Windows 実機未確認。** 本プロジェクトは Linux 上で変換コアの
> ビルドとテストを通した段階であり、TSF 部分（`_WIN32` ガード内）は
> MSVC でのビルドすら未実施です。常駐型の第一版とは分けて育てます。

## 取り込み方針

- 変換コア（`src/converter.hpp` / `src/converter.cpp`）はプラットフォーム
  非依存なので、そのまま SofiaIME 側へ持ち込める。辞書データは
  `makeDefaultDictionary()` の初期データを起点に、第一版で使っている
  候補データ（漢字・顔文字・絵文字）を移行していく。
- TSF 骨格（`src/tsf_skeleton.hpp` / `src/tsf_skeleton.cpp`）は DLL 化が
  前提。第一版の実行形態（常駐アプリ等）とは別に、テキストサービス
  DLL としてビルドし、設定画面や辞書編集は第一版側の UI を流用する
  分担を想定する。
- 候補選択の状態機械（`CandidateSession`）は、TSF の組成
  （composition）と候補ウィンドウの両方から使えるよう、UI 非依存の
  まま保つ。

## インターフェース宣言方針

段階的に以下の順で実装する（`plannedInterfaces()` と対応）。

1. `ITfTextInputProcessorEx` — 有効化／無効化の入口（骨格済み）。
2. `ITfKeyEventSink` — キー入力の横取り。読みの蓄積と変換キー
   （Space で次候補、Enter で確定、Esc で取消）を
   `CandidateSession` へ橋渡しする。
3. `ITfCompositionSink` — 組成の開始・終了通知。確定文字列を
   ドキュメントへ書き込む経路を作る。
4. `ITfThreadMgrEventSink` — フォーカス移動時の状態リセット。
5. `ITfDisplayAttributeProvider` — 組成中の下線・色付け。
6. `ITfCandidateListUIElement` — 候補ウィンドウのアクセシビリティ対応。

クラスファクトリ（`IClassFactory`）と `DllGetClassObject` の本実装も
第2段階で合わせて行う。

## 段階計画

### 第1段階: 土台（本バージョン 0.1.0、完了）

- 変換コアと候補選択状態機械、単体テスト（Linux）。
- TSF 骨格宣言、登録関数スタブ、プレースホルダ GUID の明記と検出。

### 第2段階: Windows ビルドと最小入力

- MSVC（Visual Studio）で DLL としてビルドできる CMake 設定を追加する
  （`.def` ファイルまたは `__declspec(dllexport)`、x64 / ARM64 対応）。
- GUID を新規生成し、プレースホルダを差し替える。
  `RegistrationPlan::usesPlaceholderGuid` が false になることを確認する。
- `ITfKeyEventSink` と組成（`ITfComposition`）を実装し、メモ帳で
  「読み入力 → 候補選択 → 確定」が通る最小経路を作る。
- 候補ウィンドウはまず自前描画の簡易版でよい。

### 第3段階: 登録・署名・配布

- `DllRegisterServer` の本実装:
  `ITfInputProcessorProfiles::Register` / `AddLanguageProfile`
  （日本語 0x0411）でプロファイル登録し、
  `ITfCategoryMgr::RegisterCategory` で必要なカテゴリ
  （`GUID_TFCAT_TIP_KEYBOARD` 等）を登録する。
- インストーラー（管理者権限で `regsvr32` 相当の登録を行う）か、
  登録／解除用バッチを用意する。アンインストール時の登録解除も必須。
- DLL とインストーラーへコード署名する。署名証明書が無い間は、
  SmartScreen 警告が出る旨を配布ページに明記する。
- 設定・辞書ファイルの置き場所（`%APPDATA%` 配下など）と、
  第一版とのデータ共有方法を決める。

### 第4段階: 実機確認

- Windows 11 実機で以下を確認する（現時点ではすべて未確認）。
  - 言語バー／設定の入力方式一覧に SofiaIME が現れ、切り替えできる。
  - メモ帳、ブラウザ、Office 系アプリ、ゲーム等で入力・確定できる。
  - 候補ウィンドウの位置・表示、顔文字・絵文字候補の確定結果。
  - 他の IME（Microsoft IME 等）との切り替えで状態が壊れない。
  - アンインストール後に登録が残らない。
- 不具合が出たら、変換コア側は Linux の単体テストへ再現ケースを
  追加してから直す（コアと TSF 層の切り分けを保つ）。

## 注意点

- GUID は一度配布したら変更しない。プレースホルダのまま登録しない
  よう、登録関数はプレースホルダ検出で中止する作りにしてある。
- TSF DLL は入力先プロセスへ読み込まれるため、クラッシュは
  ホストアプリを巻き込む。例外を DLL 境界の外へ漏らさず、
  辞書読み込み等の失敗時は素通し（未変換）へフォールバックする。
- 32bit アプリ対応が必要なら x86 版 DLL も併せてビルド・登録する。
