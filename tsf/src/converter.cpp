// 📌 SofiaIME 変換コアの実装（辞書・正規化・候補選択状態機械）
#include "converter.hpp"

#include <algorithm>
#include <cctype>
#include <map>
#include <utility>

namespace sofia {
namespace {

// 📌 UTF-8 文字列をコードポイント列へ分解する（不正バイトはそのまま通す）
std::vector<char32_t> decodeUtf8(const std::string& input) {
  std::vector<char32_t> out;
  std::size_t i = 0;
  while (i < input.size()) {
    const unsigned char lead = static_cast<unsigned char>(input[i]);
    if (lead < 0x80) {
      out.push_back(lead);
      ++i;
      continue;
    }
    int length = 0;
    char32_t code = 0;
    if ((lead & 0xE0) == 0xC0) {
      length = 2;
      code = lead & 0x1F;
    } else if ((lead & 0xF0) == 0xE0) {
      length = 3;
      code = lead & 0x0F;
    } else if ((lead & 0xF8) == 0xF0) {
      length = 4;
      code = lead & 0x07;
    } else {
      out.push_back(lead);
      ++i;
      continue;
    }
    bool valid = i + static_cast<std::size_t>(length) <= input.size();
    for (int k = 1; valid && k < length; ++k) {
      const unsigned char cont =
          static_cast<unsigned char>(input[i + static_cast<std::size_t>(k)]);
      if ((cont & 0xC0) != 0x80) {
        valid = false;
        break;
      }
      code = static_cast<char32_t>((code << 6) | (cont & 0x3F));
    }
    if (!valid) {
      out.push_back(lead);
      ++i;
      continue;
    }
    out.push_back(code);
    i += static_cast<std::size_t>(length);
  }
  return out;
}

// 📌 コードポイント列を UTF-8 文字列へ戻す
std::string encodeUtf8(const std::vector<char32_t>& points) {
  std::string out;
  for (char32_t code : points) {
    if (code < 0x80) {
      out.push_back(static_cast<char>(code));
    } else if (code < 0x800) {
      out.push_back(static_cast<char>(0xC0 | (code >> 6)));
      out.push_back(static_cast<char>(0x80 | (code & 0x3F)));
    } else if (code < 0x10000) {
      out.push_back(static_cast<char>(0xE0 | (code >> 12)));
      out.push_back(static_cast<char>(0x80 | ((code >> 6) & 0x3F)));
      out.push_back(static_cast<char>(0x80 | (code & 0x3F)));
    } else {
      out.push_back(static_cast<char>(0xF0 | (code >> 18)));
      out.push_back(static_cast<char>(0x80 | ((code >> 12) & 0x3F)));
      out.push_back(static_cast<char>(0x80 | ((code >> 6) & 0x3F)));
      out.push_back(static_cast<char>(0x80 | (code & 0x3F)));
    }
  }
  return out;
}

// 📌 ASCII 文字だけ小文字化する
std::string lowerAscii(std::string value) {
  for (char& ch : value) {
    ch = static_cast<char>(std::tolower(static_cast<unsigned char>(ch)));
  }
  return value;
}

// 📌 文字列が ASCII のみかどうか判定する
bool isAsciiOnly(const std::string& value) {
  return std::all_of(value.begin(), value.end(), [](unsigned char ch) {
    return ch < 0x80;
  });
}

}  // namespace

// 📌 候補種別の日本語ラベル
std::string candidateKindLabel(CandidateKind kind) {
  switch (kind) {
    case CandidateKind::Kanji:
      return "漢字";
    case CandidateKind::Kana:
      return "かな";
    case CandidateKind::Kaomoji:
      return "顔文字";
    case CandidateKind::Emoji:
      return "絵文字";
  }
  return "不明";
}

// 📌 カタカナ（ァ〜ヶ）をひらがなへ寄せる
std::string katakanaToHiragana(const std::string& input) {
  std::vector<char32_t> points = decodeUtf8(input);
  for (char32_t& code : points) {
    if (code >= 0x30A1 && code <= 0x30F6) {
      code -= 0x60;
    }
  }
  return encodeUtf8(points);
}

// 📌 ローマ字→ひらがな変換表（長い音節を優先して照合する）
std::string romajiToHiragana(const std::string& input) {
  static const std::map<std::string, std::string> kTable = {
      {"kya", "きゃ"}, {"kyu", "きゅ"}, {"kyo", "きょ"},
      {"sha", "しゃ"}, {"shu", "しゅ"}, {"sho", "しょ"},
      {"cha", "ちゃ"}, {"chu", "ちゅ"}, {"cho", "ちょ"},
      {"nya", "にゃ"}, {"nyu", "にゅ"}, {"nyo", "にょ"},
      {"hya", "ひゃ"}, {"hyu", "ひゅ"}, {"hyo", "ひょ"},
      {"mya", "みゃ"}, {"myu", "みゅ"}, {"myo", "みょ"},
      {"rya", "りゃ"}, {"ryu", "りゅ"}, {"ryo", "りょ"},
      {"gya", "ぎゃ"}, {"gyu", "ぎゅ"}, {"gyo", "ぎょ"},
      {"ja", "じゃ"},  {"ju", "じゅ"},  {"jo", "じょ"},
      {"bya", "びゃ"}, {"byu", "びゅ"}, {"byo", "びょ"},
      {"pya", "ぴゃ"}, {"pyu", "ぴゅ"}, {"pyo", "ぴょ"},
      {"shi", "し"},   {"chi", "ち"},   {"tsu", "つ"},
      {"ka", "か"}, {"ki", "き"}, {"ku", "く"}, {"ke", "け"}, {"ko", "こ"},
      {"sa", "さ"}, {"si", "し"}, {"su", "す"}, {"se", "せ"}, {"so", "そ"},
      {"ta", "た"}, {"ti", "ち"}, {"tu", "つ"}, {"te", "て"}, {"to", "と"},
      {"na", "な"}, {"ni", "に"}, {"nu", "ぬ"}, {"ne", "ね"}, {"no", "の"},
      {"ha", "は"}, {"hi", "ひ"}, {"hu", "ふ"}, {"fu", "ふ"}, {"he", "へ"},
      {"ho", "ほ"},
      {"ma", "ま"}, {"mi", "み"}, {"mu", "む"}, {"me", "め"}, {"mo", "も"},
      {"ya", "や"}, {"yu", "ゆ"}, {"yo", "よ"},
      {"ra", "ら"}, {"ri", "り"}, {"ru", "る"}, {"re", "れ"}, {"ro", "ろ"},
      {"wa", "わ"}, {"wo", "を"},
      {"ga", "が"}, {"gi", "ぎ"}, {"gu", "ぐ"}, {"ge", "げ"}, {"go", "ご"},
      {"za", "ざ"}, {"zi", "じ"}, {"ji", "じ"}, {"zu", "ず"}, {"ze", "ぜ"},
      {"zo", "ぞ"},
      {"da", "だ"}, {"di", "ぢ"}, {"du", "づ"}, {"de", "で"}, {"do", "ど"},
      {"ba", "ば"}, {"bi", "び"}, {"bu", "ぶ"}, {"be", "べ"}, {"bo", "ぼ"},
      {"pa", "ぱ"}, {"pi", "ぴ"}, {"pu", "ぷ"}, {"pe", "ぺ"}, {"po", "ぽ"},
      {"a", "あ"}, {"i", "い"}, {"u", "う"}, {"e", "え"}, {"o", "お"},
      {"nn", "ん"}, {"n", "ん"}, {"-", "ー"},
  };
  const std::string lowered = lowerAscii(input);
  std::string out;
  std::size_t i = 0;
  while (i < lowered.size()) {
    // 📌 「nn」の後に母音・y が続く場合は「ん」＋な行として読む
    if (lowered[i] == 'n' && i + 2 < lowered.size() &&
        lowered[i + 1] == 'n' &&
        std::string("aiueoy").find(lowered[i + 2]) != std::string::npos) {
      out += "ん";
      ++i;
      continue;
    }
    // 📌 促音（同じ子音の重なり）は「っ」にする（n は除く）
    if (i + 1 < lowered.size() && lowered[i] == lowered[i + 1] &&
        std::string("bcdfghjklmpqrstvwxz").find(lowered[i]) !=
            std::string::npos) {
      out += "っ";
      ++i;
      continue;
    }
    bool matched = false;
    for (std::size_t length = 3; length >= 1; --length) {
      if (i + length > lowered.size()) {
        continue;
      }
      const auto it = kTable.find(lowered.substr(i, length));
      if (it != kTable.end()) {
        // 📌 単独の n は後続が母音・y のとき音節として扱うため後回しにする
        if (it->first == "n" && i + 1 < lowered.size() &&
            std::string("aiueoy").find(lowered[i + 1]) != std::string::npos) {
          continue;
        }
        out += it->second;
        i += length;
        matched = true;
        break;
      }
    }
    if (!matched) {
      out.push_back(lowered[i]);
      ++i;
    }
  }
  return out;
}

// 📌 読みの正規化（空白除去→カタカナ統一→ASCII ならローマ字変換）
std::string normalizeReading(const std::string& input) {
  std::size_t begin = 0;
  std::size_t end = input.size();
  while (begin < end &&
         std::isspace(static_cast<unsigned char>(input[begin]))) {
    ++begin;
  }
  while (end > begin &&
         std::isspace(static_cast<unsigned char>(input[end - 1]))) {
    --end;
  }
  std::string trimmed = input.substr(begin, end - begin);
  trimmed = katakanaToHiragana(trimmed);
  if (!trimmed.empty() && isAsciiOnly(trimmed)) {
    trimmed = romajiToHiragana(trimmed);
  }
  return trimmed;
}

// 📌 辞書へ候補を追加する（空の読み・候補は無視）
void Dictionary::add(std::string reading, std::string text,
                     CandidateKind kind, int score) {
  std::string normalized = normalizeReading(reading);
  if (normalized.empty() || text.empty()) {
    return;
  }
  entries_.push_back(
      Candidate{std::move(text), kind, std::move(normalized), score});
}

// 📌 完全一致の候補をスコア降順（同点は登録順）で返す
std::vector<Candidate> Dictionary::lookup(const std::string& reading) const {
  const std::string normalized = normalizeReading(reading);
  std::vector<Candidate> result;
  for (const Candidate& entry : entries_) {
    if (entry.reading == normalized) {
      result.push_back(entry);
    }
  }
  std::stable_sort(result.begin(), result.end(),
                   [](const Candidate& a, const Candidate& b) {
                     return a.score > b.score;
                   });
  return result;
}

// 📌 前方一致の候補をスコア降順で上限件数まで返す
std::vector<Candidate> Dictionary::prefixLookup(const std::string& prefix,
                                                std::size_t limit) const {
  const std::string normalized = normalizeReading(prefix);
  std::vector<Candidate> result;
  if (normalized.empty()) {
    return result;
  }
  for (const Candidate& entry : entries_) {
    if (entry.reading.rfind(normalized, 0) == 0) {
      result.push_back(entry);
    }
  }
  std::stable_sort(result.begin(), result.end(),
                   [](const Candidate& a, const Candidate& b) {
                     return a.score > b.score;
                   });
  if (result.size() > limit) {
    result.resize(limit);
  }
  return result;
}

// 📌 読み一覧を重複なしで返す
std::vector<std::string> Dictionary::readings() const {
  std::vector<std::string> result;
  for (const Candidate& entry : entries_) {
    if (std::find(result.begin(), result.end(), entry.reading) ==
        result.end()) {
      result.push_back(entry.reading);
    }
  }
  return result;
}

// 📌 既定辞書の初期データ（漢字・顔文字・絵文字を混ぜる）
Dictionary makeDefaultDictionary() {
  Dictionary dict;
  const auto kanji = CandidateKind::Kanji;
  const auto kana = CandidateKind::Kana;
  const auto kao = CandidateKind::Kaomoji;
  const auto emoji = CandidateKind::Emoji;
  dict.add("かんじ", "漢字", kanji, 100);
  dict.add("かんじ", "感じ", kanji, 80);
  dict.add("かんじ", "幹事", kanji, 60);
  dict.add("かんじ", "カンジ", kana, 40);
  dict.add("ねこ", "猫", kanji, 100);
  dict.add("ねこ", "🐱", emoji, 90);
  dict.add("ねこ", "(=^・ω・^=)", kao, 70);
  dict.add("いぬ", "犬", kanji, 100);
  dict.add("いぬ", "🐶", emoji, 90);
  dict.add("えがお", "笑顔", kanji, 100);
  dict.add("えがお", "😊", emoji, 90);
  dict.add("えがお", "(´∀｀)", kao, 70);
  dict.add("ありがとう", "有難う", kanji, 60);
  dict.add("ありがとう", "ありがとう", kana, 100);
  dict.add("ありがとう", "🙏", emoji, 80);
  dict.add("さくら", "桜", kanji, 100);
  dict.add("さくら", "🌸", emoji, 90);
  dict.add("ゆき", "雪", kanji, 100);
  dict.add("ゆき", "❄️", emoji, 90);
  dict.add("ほし", "星", kanji, 100);
  dict.add("ほし", "⭐", emoji, 90);
  dict.add("つき", "月", kanji, 100);
  dict.add("つき", "🌙", emoji, 90);
  dict.add("にほん", "日本", kanji, 100);
  dict.add("にほんご", "日本語", kanji, 100);
  dict.add("おはよう", "おはよう", kana, 100);
  dict.add("おはよう", "☀️", emoji, 80);
  dict.add("こんにちは", "こんにちは", kana, 100);
  dict.add("こんばんは", "こんばんは", kana, 100);
  dict.add("こんばんは", "🌃", emoji, 80);
  dict.add("おやすみ", "おやすみ", kana, 100);
  dict.add("おやすみ", "💤", emoji, 80);
  dict.add("かわいい", "可愛い", kanji, 100);
  dict.add("かわいい", "💕", emoji, 80);
  dict.add("かわいい", "(≧▽≦)", kao, 70);
  dict.add("うれしい", "嬉しい", kanji, 100);
  dict.add("うれしい", "🎉", emoji, 80);
  dict.add("かなしい", "悲しい", kanji, 100);
  dict.add("かなしい", "😢", emoji, 80);
  dict.add("かなしい", "(´；ω；｀)", kao, 70);
  dict.add("おんがく", "音楽", kanji, 100);
  dict.add("おんがく", "🎵", emoji, 90);
  dict.add("げーむ", "ゲーム", kana, 100);
  dict.add("げーむ", "🎮", emoji, 90);
  dict.add("でんしゃ", "電車", kanji, 100);
  dict.add("でんしゃ", "🚃", emoji, 90);
  dict.add("あめ", "雨", kanji, 100);
  dict.add("あめ", "飴", kanji, 70);
  dict.add("あめ", "🌧️", emoji, 80);
  dict.add("はな", "花", kanji, 100);
  dict.add("はな", "鼻", kanji, 70);
  dict.add("はな", "🌼", emoji, 80);
  dict.add("そら", "空", kanji, 100);
  dict.add("うみ", "海", kanji, 100);
  dict.add("うみ", "🌊", emoji, 90);
  dict.add("やま", "山", kanji, 100);
  dict.add("やま", "⛰️", emoji, 80);
  return dict;
}

// 📌 変換器の構築
Converter::Converter(Dictionary dictionary)
    : dictionary_(std::move(dictionary)) {}

// 📌 読みを変換し、無ければ読み自体をかな候補として返す
std::vector<Candidate> Converter::convert(const std::string& reading) const {
  const std::string normalized = normalizeReading(reading);
  if (normalized.empty()) {
    return {};
  }
  std::vector<Candidate> result = dictionary_.lookup(normalized);
  if (result.empty()) {
    result.push_back(
        Candidate{normalized, CandidateKind::Kana, normalized, 0});
  }
  return result;
}

// 📌 前方一致の補完候補
std::vector<Candidate> Converter::complete(const std::string& prefix,
                                           std::size_t limit) const {
  return dictionary_.prefixLookup(prefix, limit);
}

// 📌 セッションの構築（初期状態は Idle）
CandidateSession::CandidateSession(const Converter& converter)
    : converter_(converter) {}

// 📌 入力開始（候補を用意して Composing へ）
void CandidateSession::start(const std::string& reading) {
  reading_ = normalizeReading(reading);
  candidates_ = converter_.convert(reading_);
  selected_ = 0;
  state_ = reading_.empty() ? SessionState::Idle : SessionState::Composing;
}

// 📌 次候補へ進む（Composing から Selecting へ移る）
bool CandidateSession::next() {
  if (candidates_.empty() || state_ == SessionState::Committed ||
      state_ == SessionState::Cancelled || state_ == SessionState::Idle) {
    return false;
  }
  selected_ = (selected_ + 1) % candidates_.size();
  state_ = SessionState::Selecting;
  return true;
}

// 📌 前候補へ戻る
bool CandidateSession::prev() {
  if (candidates_.empty() || state_ == SessionState::Committed ||
      state_ == SessionState::Cancelled || state_ == SessionState::Idle) {
    return false;
  }
  selected_ = (selected_ + candidates_.size() - 1) % candidates_.size();
  state_ = SessionState::Selecting;
  return true;
}

// 📌 番号指定で候補を選ぶ
bool CandidateSession::select(std::size_t index) {
  if (index >= candidates_.size() || state_ == SessionState::Committed ||
      state_ == SessionState::Cancelled || state_ == SessionState::Idle) {
    return false;
  }
  selected_ = index;
  state_ = SessionState::Selecting;
  return true;
}

// 📌 現在候補で確定する
std::string CandidateSession::commit() {
  const Candidate* chosen = current();
  if (chosen == nullptr || state_ == SessionState::Committed ||
      state_ == SessionState::Cancelled) {
    return "";
  }
  state_ = SessionState::Committed;
  return chosen->text;
}

// 📌 入力を取り消して元の読みを返す
std::string CandidateSession::cancel() {
  if (state_ == SessionState::Idle || state_ == SessionState::Committed ||
      state_ == SessionState::Cancelled) {
    return "";
  }
  state_ = SessionState::Cancelled;
  return reading_;
}

// 📌 現在選択中の候補
const Candidate* CandidateSession::current() const {
  if (selected_ >= candidates_.size()) {
    return nullptr;
  }
  return &candidates_[selected_];
}

}  // namespace sofia
