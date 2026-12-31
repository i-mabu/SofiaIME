# Changelog

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

- 構成最適化: 巨大化した `tools/generate_data.py`（約77KB）から手作業データ表を `tools/data_kaomoji.py` / `tools/data_emoji.py` / `tools/data_dictionary.py` へ分割し、生成スクリプト本体は書き出し処理だけにした。再生成した `data/*.json` 3件は分割前とハッシュ一致。

- 英語のみだったCONTRIBUTINGを日本語正本化した（日本語 `CONTRIBUTING.md` を新規作成、英語は `CONTRIBUTING.en.md`）。Issue・Pull Requestテンプレートも日英併記にした。

- ドキュメント構成を最適化: 日本語READMEを正本（`README.md`）とし、英語版を `README.en.md` へ移した（言語切替リンクと参照を更新）。

- DependabotにPySide6-Essentials / shiboken6のignoreを
  追加した。新しいQtのWindows icuuc.dll依存を避けるため
  6.6.3.1へ意図的に固定しており、固定を外す判断が出るまで
  6.6.3.2以上の更新提案を止める

- Issue・Pull Requestテンプレートを追加した（全リポジトリCI・設定再確認、2026-12-28）

### Added

- C++ TSF foundation under `tsf/` (conversion core, candidate
  session, TSF COM skeleton, integration plan). Not yet built with
  MSVC or verified on a real Windows machine.

## [0.1.0] - 2026-12-25

### Added

- Resident conversion candidate window summoned by a global hotkey
  (default `Ctrl+Alt+Space`, configurable), with focus restore and
  clipboard paste back into the original app.
- Japanese conversion: romaji-to-kana conversion and a bundled
  kana-kanji dictionary (1,300+ entries) with longest-match sentence
  conversion.
- Mixed candidates: kanji, hiragana, katakana, kaomoji, and emoji in
  one list, labelled by kind.
- Kaomoji palette: 365 entries in 17 categories, searchable by
  reading or keyword.
- Emoji palette: 658 entries in 10 categories, searchable by reading
  or browsed by category.
- IME-style keys: Space / Shift+Space, arrows, `1`–`9`, Enter, Esc,
  Tab mode switch.
- Favorites (Ctrl+D) and input history, persisted as JSON.
- User entries via the UI or `user_kaomoji.json` / `user_emoji.json` /
  `user_dictionary.json` in the user data folder.
- System tray residency, optional autostart (HKCU Run), single
  instance, clipboard restore after paste.
- Staged plan toward a real TSF text service in `docs/TSF_PLAN.md`.
