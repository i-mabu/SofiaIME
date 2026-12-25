# 📌 sofia-ime-tsf のビルド設定（バージョン 0.1.0）
cmake_minimum_required(VERSION 3.16)
project(sofia-ime-tsf VERSION 0.1.0 LANGUAGES CXX)

# 📌 C++17 を必須とし、コンパイラ拡張は使わない
set(CMAKE_CXX_STANDARD 17)
set(CMAKE_CXX_STANDARD_REQUIRED ON)
set(CMAKE_CXX_EXTENSIONS OFF)

# 📌 プラットフォーム非依存コアと TSF 骨格をライブラリ化する
add_library(sofia-ime-core
  src/converter.cpp
  src/tsf_skeleton.cpp
)
target_include_directories(sofia-ime-core PUBLIC src)

# 📌 警告を有効化して品質を保つ
if(MSVC)
  target_compile_options(sofia-ime-core PRIVATE /W4)
else()
  target_compile_options(sofia-ime-core PRIVATE -Wall -Wextra -Wpedantic)
endif()

# 📌 動作確認用デモ実行ファイル
add_executable(sofia-ime-demo src/main.cpp)
target_link_libraries(sofia-ime-demo PRIVATE sofia-ime-core)

# 📌 テストを CTest に登録する
enable_testing()
add_executable(sofia-ime-tests tests/test_main.cpp)
target_link_libraries(sofia-ime-tests PRIVATE sofia-ime-core)
add_test(NAME sofia-ime-tests COMMAND sofia-ime-tests)
