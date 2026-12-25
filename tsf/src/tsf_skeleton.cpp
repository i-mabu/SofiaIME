// 📌 Windows TSF COM 実装の骨格（登録スタブと宣言方針）
#include "tsf_skeleton.hpp"

#include <algorithm>
#include <cctype>

namespace sofia::tsf {

// 📌 登録結果の日本語メッセージ
std::string tsfResultMessage(TsfResult result) {
  switch (result) {
    case TsfResult::Ok:
      return "成功";
    case TsfResult::NotSupportedOnThisPlatform:
      return "このプラットフォームでは未対応（Windows 専用）";
    case TsfResult::PlaceholderGuid:
      return "GUID がプレースホルダのため登録を中止";
    case TsfResult::InvalidArgument:
      return "引数が不正";
  }
  return "不明";
}

// 📌 Windows ビルド判定
bool isWindowsBuild() {
#ifdef _WIN32
  return true;
#else
  return false;
#endif
}

// 📌 全ゼロに近い GUID をプレースホルダとみなす
bool isPlaceholderGuid(const std::string& guid) {
  if (guid.empty()) {
    return true;
  }
  if (guid == kClsidPlaceholder || guid == kProfileGuidPlaceholder) {
    return true;
  }
  // 📌 16進数字がすべて 0 の GUID もプレースホルダ扱いにする
  bool sawHexDigit = false;
  for (char ch : guid) {
    if (std::isxdigit(static_cast<unsigned char>(ch))) {
      sawHexDigit = true;
      if (ch != '0') {
        return false;
      }
    }
  }
  return sawHexDigit;
}

// 📌 実装予定インターフェースの一覧（段階計画は INTEGRATION.md）
std::vector<std::string> plannedInterfaces() {
  return {
      "ITfTextInputProcessorEx",
      "ITfKeyEventSink",
      "ITfCompositionSink",
      "ITfThreadMgrEventSink",
      "ITfDisplayAttributeProvider",
      "ITfCandidateListUIElement",
  };
}

// 📌 登録計画の組み立て（実登録前に差し替え漏れを検出できる形）
RegistrationPlan makeRegistrationPlan(const std::string& clsid,
                                      const std::string& profileGuid) {
  RegistrationPlan plan;
  plan.clsid = clsid;
  plan.profileGuid = profileGuid;
  plan.serviceName = kServiceName;
  plan.usesPlaceholderGuid =
      isPlaceholderGuid(clsid) || isPlaceholderGuid(profileGuid);
  plan.registryKeys = {
      "HKCR\\CLSID\\" + clsid,
      "HKCR\\CLSID\\" + clsid + "\\InprocServer32",
      "HKLM\\SOFTWARE\\Microsoft\\CTF\\TIP\\" + clsid,
      "HKLM\\SOFTWARE\\Microsoft\\CTF\\TIP\\" + clsid + "\\LanguageProfile\\0x0411\\" +
          profileGuid,
  };
  plan.notes = {
      "GUID はプレースホルダであり、実機登録前に新規生成して差し替える",
      "登録には管理者権限と regsvr32（またはインストーラー）が必要",
      "DLL はコード署名してから配布する",
      "日本語（0x0411）プロファイルとして登録する想定",
  };
  return plan;
}

// 📌 登録スタブ（骨格段階では実登録せず、理由を返す）
TsfResult dllRegisterServer() {
#ifndef _WIN32
  return TsfResult::NotSupportedOnThisPlatform;
#else
  // 💡 実装方針: CLSID とプロファイル GUID を実値へ差し替えた後、
  // 💡 ITfInputProcessorProfiles::Register / AddLanguageProfile と
  // 💡 ITfCategoryMgr::RegisterCategory でカテゴリ登録を行う
  if (makeRegistrationPlan().usesPlaceholderGuid) {
    return TsfResult::PlaceholderGuid;
  }
  return TsfResult::Ok;
#endif
}

// 📌 登録解除スタブ
TsfResult dllUnregisterServer() {
#ifndef _WIN32
  return TsfResult::NotSupportedOnThisPlatform;
#else
  if (makeRegistrationPlan().usesPlaceholderGuid) {
    return TsfResult::PlaceholderGuid;
  }
  return TsfResult::Ok;
#endif
}

// 📌 アンロード可否（骨格段階では常に可）
bool dllCanUnloadNow() { return true; }

}  // namespace sofia::tsf

// 📌 ここから Windows 専用実装（Linux では除外）
#ifdef _WIN32

namespace sofia::tsf {

// 📌 テキストサービスの構築
SofiaTextService::SofiaTextService() = default;

// 📌 テキストサービスの破棄
SofiaTextService::~SofiaTextService() = default;

// 📌 IUnknown::QueryInterface（対応インターフェースのみ返す）
STDMETHODIMP SofiaTextService::QueryInterface(REFIID riid, void** ppvObject) {
  if (ppvObject == nullptr) {
    return E_POINTER;
  }
  *ppvObject = nullptr;
  if (IsEqualIID(riid, IID_IUnknown) ||
      IsEqualIID(riid, IID_ITfTextInputProcessor) ||
      IsEqualIID(riid, IID_ITfTextInputProcessorEx)) {
    *ppvObject = static_cast<ITfTextInputProcessorEx*>(this);
    AddRef();
    return S_OK;
  }
  return E_NOINTERFACE;
}

// 📌 IUnknown::AddRef
STDMETHODIMP_(ULONG) SofiaTextService::AddRef() {
  return static_cast<ULONG>(InterlockedIncrement(&refCount_));
}

// 📌 IUnknown::Release（0 になったら自らを破棄）
STDMETHODIMP_(ULONG) SofiaTextService::Release() {
  const LONG remaining = InterlockedDecrement(&refCount_);
  if (remaining == 0) {
    delete this;
  }
  return static_cast<ULONG>(remaining);
}

// 📌 有効化（骨格段階では参照だけ保持する）
STDMETHODIMP SofiaTextService::Activate(ITfThreadMgr* threadMgr,
                                        TfClientId clientId) {
  return ActivateEx(threadMgr, clientId, 0);
}

// 📌 拡張有効化（キーシンク登録等は次段階で追加する）
STDMETHODIMP SofiaTextService::ActivateEx(ITfThreadMgr* threadMgr,
                                          TfClientId clientId, DWORD flags) {
  (void)flags;
  threadMgr_ = threadMgr;
  clientId_ = clientId;
  return S_OK;
}

// 📌 無効化（保持した参照を手放す）
STDMETHODIMP SofiaTextService::Deactivate() {
  threadMgr_ = nullptr;
  clientId_ = TF_CLIENTID_NULL;
  return S_OK;
}

}  // namespace sofia::tsf

// 📌 COM DLL エクスポート群（骨格スタブ）
extern "C" {

// 📌 regsvr32 から呼ばれる登録入口
STDAPI DllRegisterServer() {
  return sofia::tsf::dllRegisterServer() == sofia::tsf::TsfResult::Ok
             ? S_OK
             : E_FAIL;
}

// 📌 regsvr32 /u から呼ばれる登録解除入口
STDAPI DllUnregisterServer() {
  return sofia::tsf::dllUnregisterServer() == sofia::tsf::TsfResult::Ok
             ? S_OK
             : E_FAIL;
}

// 📌 クラスファクトリ取得（次段階で IClassFactory を実装する）
STDAPI DllGetClassObject(REFCLSID rclsid, REFIID riid, void** ppvObject) {
  (void)rclsid;
  (void)riid;
  if (ppvObject == nullptr) {
    return E_POINTER;
  }
  *ppvObject = nullptr;
  return CLASS_E_CLASSNOTAVAILABLE;
}

// 📌 アンロード可否の応答
STDAPI DllCanUnloadNow() {
  return sofia::tsf::dllCanUnloadNow() ? S_OK : S_FALSE;
}

}  // 📌 extern "C" の終わり

#endif  // 📌 _WIN32 専用実装の終わり
