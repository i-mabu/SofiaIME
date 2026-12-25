// 📌 Windows TSF COM 実装の骨格宣言（_WIN32 ガード付き）
#pragma once

#include <string>
#include <vector>

namespace sofia::tsf {

// 📌 CLSID プレースホルダ（実機登録前に必ず新規 GUID へ差し替えること）
inline constexpr const char* kClsidPlaceholder =
    "{00000000-0000-0000-0000-000000000000}";

// 📌 プロファイル GUID プレースホルダ（同上、差し替え必須）
inline constexpr const char* kProfileGuidPlaceholder =
    "{00000000-0000-0000-0000-000000000001}";

// 📌 テキストサービスの表示名
inline constexpr const char* kServiceName = "SofiaIME (TSF)";

// 📌 登録処理の結果コード
enum class TsfResult {
  Ok,
  NotSupportedOnThisPlatform,
  PlaceholderGuid,
  InvalidArgument,
};

// 📌 登録結果を日本語メッセージへ変換する
std::string tsfResultMessage(TsfResult result);

// 📌 Windows ビルドかどうかを返す
bool isWindowsBuild();

// 📌 GUID 文字列がプレースホルダ（全ゼロ系）かどうか判定する
bool isPlaceholderGuid(const std::string& guid);

// 📌 実装予定の TSF インターフェース一覧（宣言方針の明示）
std::vector<std::string> plannedInterfaces();

// 📌 レジストリ登録計画（実登録前に内容を確認するための記述）
struct RegistrationPlan {
  std::string clsid;
  std::string profileGuid;
  std::string serviceName;
  bool usesPlaceholderGuid = true;
  std::vector<std::string> registryKeys;
  std::vector<std::string> notes;
};

// 📌 既定の登録計画を組み立てる
RegistrationPlan makeRegistrationPlan(const std::string& clsid = kClsidPlaceholder,
                                      const std::string& profileGuid =
                                          kProfileGuidPlaceholder);

// 📌 DllRegisterServer 相当のスタブ（非 Windows では未対応を返す）
TsfResult dllRegisterServer();

// 📌 DllUnregisterServer 相当のスタブ（非 Windows では未対応を返す）
TsfResult dllUnregisterServer();

// 📌 DllCanUnloadNow 相当（参照カウントが無ければ true）
bool dllCanUnloadNow();

}  // namespace sofia::tsf

// 📌 ここから Windows 専用部（Linux ビルドでは丸ごと除外される）
#ifdef _WIN32

// 📌 Windows ヘッダは最小限だけ取り込む
#ifndef WIN32_LEAN_AND_MEAN
#define WIN32_LEAN_AND_MEAN
#endif
#include <windows.h>
#include <msctf.h>

namespace sofia::tsf {

// 📌 テキストサービス本体の骨格（ITfTextInputProcessorEx 実装予定）
// 💡 宣言方針: まず ITfTextInputProcessorEx のみ実装し、キー入力は
// 💡 ITfKeyEventSink、組成は ITfCompositionSink、スレッド管理は
// 💡 ITfThreadMgrEventSink を段階的に追加する（INTEGRATION.md 参照）
class SofiaTextService final : public ITfTextInputProcessorEx {
 public:
  SofiaTextService();
  ~SofiaTextService();

  // 📌 IUnknown の3メソッド
  STDMETHODIMP QueryInterface(REFIID riid, void** ppvObject) override;
  STDMETHODIMP_(ULONG) AddRef() override;
  STDMETHODIMP_(ULONG) Release() override;

  // 📌 ITfTextInputProcessor の有効化・無効化
  STDMETHODIMP Activate(ITfThreadMgr* threadMgr, TfClientId clientId) override;
  STDMETHODIMP Deactivate() override;

  // 📌 ITfTextInputProcessorEx の拡張有効化
  STDMETHODIMP ActivateEx(ITfThreadMgr* threadMgr, TfClientId clientId,
                          DWORD flags) override;

 private:
  // 📌 COM 参照カウント
  LONG refCount_ = 1;
  // 📌 有効化時に受け取るスレッドマネージャ（所有しない）
  ITfThreadMgr* threadMgr_ = nullptr;
  // 📌 TSF クライアント ID
  TfClientId clientId_ = TF_CLIENTID_NULL;
};

}  // namespace sofia::tsf

// 📌 COM DLL の標準エクスポート（.def または dllexport で公開する）
extern "C" {
STDAPI DllRegisterServer();
STDAPI DllUnregisterServer();
STDAPI DllGetClassObject(REFCLSID rclsid, REFIID riid, void** ppvObject);
STDAPI DllCanUnloadNow();
}

#endif  // 📌 _WIN32 専用部の終わり
