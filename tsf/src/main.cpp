// 📌 sofia-ime-tsf の動作確認デモ（読みを引数で渡す）
#include <iostream>
#include <string>

#include "converter.hpp"
#include "tsf_skeleton.hpp"

// 📌 デモの入口（引数が無ければ既定の読みで変換例を表示）
int main(int argc, char* argv[]) {
  std::cout << "sofia-ime-tsf " << sofia::kVersion << "\n";
  std::cout << "Windows build: "
            << (sofia::tsf::isWindowsBuild() ? "yes" : "no") << "\n";
  const sofia::Converter converter(sofia::makeDefaultDictionary());
  const std::string reading = argc > 1 ? argv[1] : "ねこ";
  sofia::CandidateSession session(converter);
  session.start(reading);
  std::cout << "reading: " << session.reading() << "\n";
  std::size_t index = 0;
  for (const sofia::Candidate& candidate : session.candidates()) {
    std::cout << "  [" << index++ << "] " << candidate.text << " ("
              << sofia::candidateKindLabel(candidate.kind) << ")\n";
  }
  std::cout << "commit: " << session.commit() << "\n";
  const sofia::tsf::RegistrationPlan plan =
      sofia::tsf::makeRegistrationPlan();
  std::cout << "registration placeholder GUID: "
            << (plan.usesPlaceholderGuid ? "yes" : "no") << "\n";
  return 0;
}
