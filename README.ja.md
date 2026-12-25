# SofiaIME（仮名称）

[English](README.md) | [日本語](README.ja.md)

> **SofiaIMEは仮名称です。**今後変わる可能性があります。

<img src="assets/sofiaime.png" width="96" alt="SofiaIME アイコン">

顔文字・絵文字入力機能付きの、Windows向け常駐型日本語入力ソフトです。
どのアプリでもグローバルホットキーで呼び出し、読みを打つと
漢字・かな・顔文字・絵文字が混ざった変換候補が出ます。
Enterで確定すると、元のアプリへそのまま入力されます。

![変換候補](docs/screenshot-convert.png)

## 機能

- **変換候補**: 読みをひらがな・ローマ字どちらでも入力でき
  （`わらい` / `warai` / `きょう`）、漢字・ひらがな・カタカナ・
  顔文字・絵文字が種類ラベル付きで1つの候補一覧に並びます。
- **日本語変換**: ローマ字→かな変換と、同梱のかな漢字辞書
  （1,300語超）による最長一致の文変換。本格的なIME変換エンジンでは
  なく小さな辞書です。本物のTSFテキストサービス化の段階計画は
  [docs/TSF_PLAN.md](docs/TSF_PLAN.md) にあります。C++のTSF土台は
  [`tsf/`](tsf/README.ja.md) にあります。
- **顔文字パレット**: 17カテゴリ365件。読み・キーワードで検索
  （`ないてる`、`ありがとう`、`ねこ` など）。
- **絵文字パレット**: 10カテゴリ658件。読み検索
  （`わらい`、`ねこ`、`ハート`）とカテゴリ一覧の両方から選べます。
- **IME風のキー操作**: Spaceで次候補、Shift+Spaceで前候補、
  矢印キーで選択、`1`〜`9`で番号確定、Enterで確定、Escで閉じる、
  Tabでモード切替。
- **お気に入り・履歴**: よく使うものを★登録（Ctrl+D）。
  最近入力したものは履歴に残ります。
- **自分用データ**: UIから顔文字・絵文字を追加できるほか、
  ユーザーデータフォルダのJSON
  （`user_kaomoji.json`、`user_emoji.json`、`user_dictionary.json`）を
  直接編集できます。
- **トレイ常駐**: グローバルホットキー（既定 `Ctrl+Alt+Space`、
  変更可能）、自動起動の切り替え、二重起動防止。
- **クリップボード保護**: 貼り付け後に元のクリップボード内容へ
  戻します（設定で切り替え可能）。

## 使い方

1. `SofiaIME.exe` を起動します。タスクトレイに常駐します。
2. 任意のアプリで `Ctrl+Alt+Space` を押します。
3. 読みを打ち、候補を選んでEnterを押します。
4. 候補ウィンドウが閉じ、元のアプリへ入力されます。

モードは 変換 / 顔文字 / 絵文字 / ★お気に入り / 履歴 の5つで、
Tabで切り替わります。

![顔文字パレット](docs/screenshot-kaomoji.png)

## 設定

候補ウィンドウかトレイメニューの「設定」から開きます。

- ホットキー: プリセット、または `ctrl+shift+k`、`ctrl+;` のような
  自由表記。
- 自動起動: HKCUのRunキーへ登録（管理者権限不要）。
- クリップボード復元、貼り付けまでの待ち時間。

設定・履歴・お気に入りは `%APPDATA%\SofiaIME\` に保存されます。

## 開発

```bat
py -3.12 -m venv .venv
.venv\Scripts\python.exe -m pip install -r requirements.txt pytest
.venv\Scripts\python.exe -m pytest tests -q
.venv\Scripts\python.exe main.py --show
```

単体exeは `build_windows.bat`（PyInstaller）、インストーラーは
`build_installer.bat`（Inno Setup）で作ります。

同梱データは `tools/generate_data.py` で `data/kaomoji.json`、
`data/emoji.json`、`data/dictionary.json` へ生成します。
顔文字は一般的なものを手作業で選び、絵文字はUnicodeの標準的な
一覧から用意しています。特定サイトのデータベースは複製していません。

## 状態

- バージョン0.1.0、初版。
- 変換コアはLinuxでテストし、Windows向けにパッケージしています。
  **Windows実機での確認は未実施です**: ホットキー登録、フォーカス
  復帰、貼り付け、トレイ表示、自動起動は実機確認が必要です。
- exeは未署名のため、初回起動時にSmartScreenの警告が出る場合があります。

## ライセンス

MIT
