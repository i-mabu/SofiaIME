# sofia-ime-tsf

[日本語](README.md) | [English](README.en.md)

Version 0.1.0

A foundation for a "real" SofiaIME built on the Windows Text Services
Framework (TSF). It combines a platform-independent conversion core
(testable on Linux) with a Windows-only TSF COM skeleton guarded by
`_WIN32`.

> **Note: Not verified on real Windows hardware.** The TSF skeleton has
> only been compiled and tested on Linux, where the Windows code is
> excluded by preprocessor guards. Registration, code signing, and
> on-device checks are still pending — see [INTEGRATION.md](INTEGRATION.md)
> (Japanese) for the staged plan.

## Features

- **Conversion core** (`src/converter.hpp` / `src/converter.cpp`)
  - Dictionary mapping readings to kanji, kana, kaomoji, and emoji
    candidates, ranked by score.
  - Reading normalization: trimming, katakana → hiragana, and
    romaji → hiragana (including sokuon and `nn` handling).
  - Prefix completion for incremental candidate display.
  - Fallback to the reading itself as a kana candidate when the
    dictionary has no entry.
  - `CandidateSession`: a selection state machine
    (Idle → Composing → Selecting → Committed / Cancelled) with
    next/prev wrap-around and index selection.
- **TSF skeleton** (`src/tsf_skeleton.hpp` / `src/tsf_skeleton.cpp`)
  - `SofiaTextService` class declaration implementing
    `ITfTextInputProcessorEx` (Windows only, `_WIN32` guarded), with a
    documented policy for adding `ITfKeyEventSink`,
    `ITfCompositionSink`, `ITfThreadMgrEventSink`, and others.
  - `DllRegisterServer` / `DllUnregisterServer` / `DllGetClassObject` /
    `DllCanUnloadNow` stubs.
  - CLSID and profile GUID are **placeholders** (all-zero style) and must
    be replaced with freshly generated GUIDs before any real
    registration. A `RegistrationPlan` helper makes the planned registry
    keys inspectable and detects placeholder GUIDs.
- **Demo CLI** (`sofia-ime-demo`): converts a reading given as an
  argument and prints the candidates.

## Build

Requires CMake 3.16+ and a C++17 compiler.

```sh
cmake -S . -B build -DCMAKE_BUILD_TYPE=Release
cmake --build build
cd build && ctest --output-on-failure
./sofia-ime-demo ねこ
```

## Layout

```
CMakeLists.txt
INTEGRATION.md      # Integration plan into SofiaIME v1 (Japanese)
src/
  converter.hpp/.cpp    # Platform-independent conversion core
  tsf_skeleton.hpp/.cpp # Windows TSF COM skeleton (_WIN32 guarded)
  main.cpp              # Demo CLI
tests/
  test_main.cpp         # Unit tests (no external framework)
```

## Status

- Version 0.1.0, initial foundation.
- Core logic is covered by unit tests runnable on Linux.
- **Windows behavior is unverified**: the TSF code path has not been
  built with MSVC, registered with `regsvr32`, signed, or tried on a
  real Windows machine yet.
