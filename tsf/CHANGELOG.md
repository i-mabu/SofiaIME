# Changelog

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

## [0.1.0] - 2026-12-25

### Added

- Platform-independent conversion core: reading-to-candidate dictionary
  (kanji, kana, kaomoji, emoji), reading normalization
  (katakana/romaji → hiragana), prefix completion, and a candidate
  selection state machine.
- Windows TSF COM skeleton (`_WIN32` guarded): `SofiaTextService`
  implementing `ITfTextInputProcessorEx`, registration function stubs
  (`DllRegisterServer` and friends), placeholder GUID detection, and a
  registration plan helper.
- Demo CLI (`sofia-ime-demo`) and unit tests runnable on Linux via CTest.
- `INTEGRATION.md` describing how to fold this foundation into SofiaIME
  v1, including registration, signing, and on-device verification steps.

### Notes

- Not verified on real Windows hardware. The TSF code path has not been
  built with MSVC, registered, signed, or tested on a Windows machine.
