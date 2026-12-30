# Changelog

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

- CIへ同時実行制御（PRのみキャンセル）・タイムアウト・checkout資格情報の非残置を追加し、Dependabotの実行時刻・クールダウン・PR上限を他リポジトリと統一した（PySide6-Essentials / shiboken6の固定ignoreは保持）。`CONTRIBUTING.ja.md` を追加し、`.gitignore` へOS生成物を補った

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
