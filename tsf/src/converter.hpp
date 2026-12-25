// 📌 SofiaIME 変換コアの公開インターフェース（プラットフォーム非依存）
#pragma once

#include <cstddef>
#include <string>
#include <vector>

namespace sofia {

// 📌 ライブラリのバージョン文字列
inline constexpr const char* kVersion = "0.1.0";

// 📌 候補の種類（漢字・かな・顔文字・絵文字）
enum class CandidateKind { Kanji, Kana, Kaomoji, Emoji };

// 📌 変換候補ひとつ分
struct Candidate {
  std::string text;
  CandidateKind kind = CandidateKind::Kanji;
  std::string reading;
  int score = 0;
};

// 📌 候補種別を日本語ラベルへ変換する
std::string candidateKindLabel(CandidateKind kind);

// 📌 読みの正規化（前後空白除去・カタカナ→ひらがな・ローマ字→ひらがな）
std::string normalizeReading(const std::string& input);

// 📌 ローマ字列をひらがなへ変換する（変換できない部分はそのまま残す）
std::string romajiToHiragana(const std::string& input);

// 📌 カタカナをひらがなへ変換する（UTF-8 対応）
std::string katakanaToHiragana(const std::string& input);

// 📌 読みから候補を引く辞書
class Dictionary {
 public:
  // 📌 辞書へ候補を1件追加する（読みは正規化して保持）
  void add(std::string reading, std::string text, CandidateKind kind,
           int score = 0);

  // 📌 読みに完全一致する候補をスコア降順で返す
  std::vector<Candidate> lookup(const std::string& reading) const;

  // 📌 読みの前方一致で候補を返す（補完用途）
  std::vector<Candidate> prefixLookup(const std::string& prefix,
                                      std::size_t limit = 20) const;

  // 📌 登録済み候補の総数
  std::size_t size() const { return entries_.size(); }

  // 📌 登録済みの読み一覧（重複なし・登録順）
  std::vector<std::string> readings() const;

 private:
  std::vector<Candidate> entries_;
};

// 📌 既定辞書（漢字・顔文字・絵文字を含む初期データ）を構築する
Dictionary makeDefaultDictionary();

// 📌 読み→候補列への変換器
class Converter {
 public:
  // 📌 辞書を受け取って変換器を作る
  explicit Converter(Dictionary dictionary);

  // 📌 読みを変換する（辞書に無ければ読み自体をかな候補として返す）
  std::vector<Candidate> convert(const std::string& reading) const;

  // 📌 前方一致の補完候補を返す
  std::vector<Candidate> complete(const std::string& prefix,
                                  std::size_t limit = 20) const;

  // 📌 保持している辞書への参照
  const Dictionary& dictionary() const { return dictionary_; }

 private:
  Dictionary dictionary_;
};

// 📌 候補選択セッションの状態
enum class SessionState { Idle, Composing, Selecting, Committed, Cancelled };

// 📌 候補選択の状態機械（入力中→選択中→確定／取消）
class CandidateSession {
 public:
  // 📌 変換器を受け取ってセッションを作る
  explicit CandidateSession(const Converter& converter);

  // 📌 読みで入力を開始し、候補を用意する（状態は Composing）
  void start(const std::string& reading);

  // 📌 次の候補へ進む（末尾で先頭へ戻る）
  bool next();

  // 📌 前の候補へ戻る（先頭で末尾へ回る）
  bool prev();

  // 📌 指定番号の候補を選ぶ（範囲外は失敗）
  bool select(std::size_t index);

  // 📌 現在の候補で確定し、確定文字列を返す
  std::string commit();

  // 📌 入力を取り消し、元の読みを返す
  std::string cancel();

  // 📌 現在の状態
  SessionState state() const { return state_; }

  // 📌 現在の読み（正規化済み）
  const std::string& reading() const { return reading_; }

  // 📌 候補一覧
  const std::vector<Candidate>& candidates() const { return candidates_; }

  // 📌 現在選択中の候補（無ければ nullptr）
  const Candidate* current() const;

  // 📌 現在の選択位置
  std::size_t selectedIndex() const { return selected_; }

 private:
  const Converter& converter_;
  SessionState state_ = SessionState::Idle;
  std::string reading_;
  std::vector<Candidate> candidates_;
  std::size_t selected_ = 0;
};

}  // namespace sofia
