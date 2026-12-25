// 📌 sofia-ime-tsf の単体テスト（外部フレームワーク不要の最小構成）
#include <iostream>
#include <string>
#include <vector>

#include "converter.hpp"
#include "tsf_skeleton.hpp"

namespace {

// 📌 検査件数と失敗件数の集計
int g_checks = 0;
int g_failures = 0;

// 📌 真偽値の検査
void check(bool condition, const char* label) {
  ++g_checks;
  if (!condition) {
    ++g_failures;
    std::cerr << "FAIL: " << label << "\n";
  }
}

// 📌 文字列一致の検査
void checkEq(const std::string& actual, const std::string& expected,
             const char* label) {
  ++g_checks;
  if (actual != expected) {
    ++g_failures;
    std::cerr << "FAIL: " << label << " expected=[" << expected
              << "] actual=[" << actual << "]\n";
  }
}

// 📌 候補一覧に指定テキストが含まれるか調べる
bool containsText(const std::vector<sofia::Candidate>& candidates,
                  const std::string& text) {
  for (const sofia::Candidate& candidate : candidates) {
    if (candidate.text == text) {
      return true;
    }
  }
  return false;
}

// 📌 候補一覧に指定種別が含まれるか調べる
bool containsKind(const std::vector<sofia::Candidate>& candidates,
                  sofia::CandidateKind kind) {
  for (const sofia::Candidate& candidate : candidates) {
    if (candidate.kind == kind) {
      return true;
    }
  }
  return false;
}

}  // namespace

// 📌 テストの入口
int main() {
  using namespace sofia;

  // 📌 バージョンと種別ラベル
  checkEq(kVersion, "0.1.0", "version");
  checkEq(candidateKindLabel(CandidateKind::Kanji), "漢字", "label kanji");
  checkEq(candidateKindLabel(CandidateKind::Kaomoji), "顔文字", "label kao");
  checkEq(candidateKindLabel(CandidateKind::Emoji), "絵文字", "label emoji");

  // 📌 読みの正規化
  checkEq(normalizeReading("  ねこ  "), "ねこ", "trim");
  checkEq(normalizeReading("ネコ"), "ねこ", "katakana to hiragana");
  checkEq(normalizeReading("サクラ"), "さくら", "katakana sakura");
  checkEq(katakanaToHiragana("ゲーム"), "げーむ", "long vowel kept");
  checkEq(normalizeReading("neko"), "ねこ", "romaji neko");
  checkEq(normalizeReading("kanji"), "かんじ", "romaji kanji");
  checkEq(normalizeReading("sakura"), "さくら", "romaji sakura");
  checkEq(romajiToHiragana("gakkou"), "がっこう", "romaji sokuon");
  checkEq(romajiToHiragana("konnichiha"), "こんにちは", "romaji nn");
  checkEq(romajiToHiragana("kyou"), "きょう", "romaji kyou");
  checkEq(normalizeReading(""), "", "empty reading");

  // 📌 既定辞書と変換
  const Converter converter(makeDefaultDictionary());
  check(converter.dictionary().size() >= 40, "dictionary size");
  check(converter.dictionary().readings().size() >= 20, "dictionary readings");

  const auto neko = converter.convert("ねこ");
  check(neko.size() == 3, "neko candidate count");
  checkEq(neko.front().text, "猫", "neko top is kanji");
  check(containsKind(neko, CandidateKind::Emoji), "neko has emoji");
  check(containsKind(neko, CandidateKind::Kaomoji), "neko has kaomoji");

  const auto kanji = converter.convert("かんじ");
  checkEq(kanji.front().text, "漢字", "kanji top");
  check(containsText(kanji, "感じ"), "kanji has kanji2");
  check(kanji[0].score >= kanji[1].score, "score order");

  checkEq(converter.convert("ネコ").front().text, "猫", "katakana input");
  checkEq(converter.convert("neko").front().text, "猫", "romaji input");
  checkEq(converter.convert("さくら")[1].text, "🌸", "sakura emoji");

  // 📌 未知の読みはかな候補へフォールバックする
  const auto unknown = converter.convert("ぴよぴよ");
  check(unknown.size() == 1, "unknown fallback count");
  checkEq(unknown.front().text, "ぴよぴよ", "unknown fallback text");
  check(unknown.front().kind == CandidateKind::Kana, "unknown fallback kind");
  check(converter.convert("").empty(), "empty convert");

  // 📌 前方一致の補完
  const auto complete = converter.complete("か");
  check(!complete.empty(), "complete non-empty");
  check(containsText(complete, "漢字"), "complete has kanji");
  check(converter.complete("").empty(), "complete empty prefix");
  check(converter.complete("か", 2).size() <= 2, "complete limit");

  // 📌 自作辞書への追加（空は無視される）
  Dictionary custom;
  custom.add("てすと", "テスト", CandidateKind::Kana, 10);
  custom.add("", "無効", CandidateKind::Kanji, 10);
  custom.add("てすと", "", CandidateKind::Kanji, 10);
  check(custom.size() == 1, "custom dictionary size");
  checkEq(custom.lookup("テスト").front().text, "テスト", "custom lookup");

  // 📌 候補選択の状態機械（通常の流れ）
  CandidateSession session(converter);
  check(session.state() == SessionState::Idle, "session idle");
  check(session.current() == nullptr, "session no current");
  session.start("ねこ");
  check(session.state() == SessionState::Composing, "session composing");
  checkEq(session.current()->text, "猫", "session first candidate");
  check(session.next(), "session next ok");
  check(session.state() == SessionState::Selecting, "session selecting");
  checkEq(session.current()->text, "🐱", "session second candidate");
  check(session.next(), "session next again");
  check(session.next(), "session next wraps");
  checkEq(session.current()->text, "猫", "session wrapped to first");
  check(session.prev(), "session prev wraps");
  check(session.selectedIndex() == 2, "session prev index");
  check(session.select(1), "session select ok");
  check(!session.select(99), "session select out of range");
  checkEq(session.commit(), "🐱", "session commit text");
  check(session.state() == SessionState::Committed, "session committed");
  check(!session.next(), "session next after commit rejected");
  checkEq(session.commit(), "", "session double commit rejected");

  // 📌 候補選択の取消
  CandidateSession cancelled(converter);
  cancelled.start("さくら");
  checkEq(cancelled.cancel(), "さくら", "session cancel returns reading");
  check(cancelled.state() == SessionState::Cancelled, "session cancelled");
  checkEq(cancelled.commit(), "", "session commit after cancel rejected");

  // 📌 空入力のセッション
  CandidateSession emptySession(converter);
  emptySession.start("");
  check(emptySession.state() == SessionState::Idle, "empty session idle");
  check(!emptySession.next(), "empty session next rejected");

  // 📌 TSF 骨格（プラットフォーム判定と登録計画）
#ifndef _WIN32
  check(!tsf::isWindowsBuild(), "not windows build on linux");
  check(tsf::dllRegisterServer() ==
            tsf::TsfResult::NotSupportedOnThisPlatform,
        "register unsupported on linux");
  check(tsf::dllUnregisterServer() ==
            tsf::TsfResult::NotSupportedOnThisPlatform,
        "unregister unsupported on linux");
#endif
  check(tsf::dllCanUnloadNow(), "can unload now");
  check(tsf::isPlaceholderGuid(tsf::kClsidPlaceholder), "placeholder clsid");
  check(tsf::isPlaceholderGuid(""), "placeholder empty");
  check(tsf::isPlaceholderGuid("{00000000-0000-0000-0000-000000000000}"),
        "placeholder zeros");
  check(!tsf::isPlaceholderGuid("{12345678-1234-1234-1234-1234567890AB}"),
        "real guid not placeholder");

  const tsf::RegistrationPlan plan = tsf::makeRegistrationPlan();
  check(plan.usesPlaceholderGuid, "plan uses placeholder");
  check(plan.registryKeys.size() == 4, "plan registry keys");
  check(!plan.notes.empty(), "plan notes");
  checkEq(plan.serviceName, tsf::kServiceName, "plan service name");

  const tsf::RegistrationPlan realPlan = tsf::makeRegistrationPlan(
      "{12345678-1234-1234-1234-1234567890AB}",
      "{12345678-1234-1234-1234-1234567890AC}");
  check(!realPlan.usesPlaceholderGuid, "real plan not placeholder");

  const auto interfaces = tsf::plannedInterfaces();
  check(interfaces.size() >= 4, "planned interfaces count");
  checkEq(interfaces.front(), "ITfTextInputProcessorEx",
          "planned first interface");
  check(!tsf::tsfResultMessage(tsf::TsfResult::Ok).empty(), "result message");

  // 📌 集計を表示して終了コードへ反映する
  std::cout << "sofia-ime-tsf tests: " << g_checks << " checks, "
            << g_failures << " failures\n";
  return g_failures == 0 ? 0 : 1;
}
