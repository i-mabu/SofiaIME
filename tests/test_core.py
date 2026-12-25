# 🧪 変換コアのテスト

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from core import (  # noqa: E402
    Engine, Store, hiragana_to_katakana, katakana_to_hiragana,
    normalize_reading, parse_hotkey, romaji_to_hiragana,
)

DATA = Path(__file__).resolve().parent.parent / "data"


def engine() -> Engine:
    return Engine(DATA)


# 📌 ローマ字変換
def test_romaji_basic():
    assert romaji_to_hiragana("warai") == "わらい"
    assert romaji_to_hiragana("kyou") == "きょう"
    assert romaji_to_hiragana("neko") == "ねこ"
    assert romaji_to_hiragana("arigatou") == "ありがとう"


def test_romaji_sokuon_and_n():
    assert romaji_to_hiragana("gakkou") == "がっこう"
    assert romaji_to_hiragana("zasshi") == "ざっし"
    assert romaji_to_hiragana("kanji") == "かんじ"
    assert romaji_to_hiragana("konnichiha") == "こんにちは"
    assert romaji_to_hiragana("shinbun") == "しんぶん"
    assert romaji_to_hiragana("matcha") == "まっちゃ"


def test_romaji_long_vowel_and_small():
    assert romaji_to_hiragana("ra-men") == "らーめん"
    assert romaji_to_hiragana("fa") == "ふぁ"
    assert romaji_to_hiragana("xtsu") == "っ"


def test_normalize():
    assert normalize_reading("ワライ") == "わらい"
    assert normalize_reading("warai") == "わらい"
    assert normalize_reading(" わらい ") == "わらい"
    assert katakana_to_hiragana("カタカナ") == "かたかな"
    assert hiragana_to_katakana("かたかな") == "カタカナ"


# 📌 かな漢字変換
def test_dictionary_exact():
    cands = engine().candidates("きょう")
    texts = [c.text for c in cands]
    assert "今日" in texts
    assert "きょう" in texts
    assert "キョウ" in texts


def test_dictionary_romaji_input():
    cands = engine().candidates("kyou")
    assert "今日" in [c.text for c in cands]


def test_convert_sentence():
    eng = engine()
    assert eng.convert_sentence("きょうは") == "今日は"
    assert "ありがとう" in eng.convert_sentence("ありがとうございます")


def test_candidates_mix_kaomoji_emoji():
    cands = engine().candidates("わらい")
    kinds = {c.kind for c in cands}
    assert "kaomoji" in kinds
    assert "emoji" in kinds
    assert "kana" in kinds


def test_candidates_neko():
    cands = engine().candidates("ねこ")
    texts = [c.text for c in cands]
    assert "猫" in texts
    assert "🐱" in texts
    assert any(c.kind == "kaomoji" for c in cands)


def test_candidates_empty():
    assert engine().candidates("") == []
    assert engine().candidates("   ") == []


def test_candidates_no_duplicates():
    for query in ("わらい", "ねこ", "きょう", "ありがとう", "すき"):
        texts = [c.text for c in engine().candidates(query)]
        assert len(texts) == len(set(texts))


# 📌 顔文字・絵文字検索
def test_search_kaomoji():
    eng = engine()
    results = eng.search_items("kaomoji", "ないてる")
    assert results
    assert all(i.category == "泣く・悲しい" for i in results[:5])


def test_search_emoji_by_reading():
    eng = engine()
    results = eng.search_items("emoji", "ねこ")
    assert "🐱" in [i.text for i in results]


def test_search_emoji_keyword():
    eng = engine()
    results = eng.search_items("emoji", "ハート")
    assert results
    assert any("❤" in i.text or "💖" in i.text for i in results)


def test_categories_and_counts():
    eng = engine()
    assert len(eng.kaomoji) >= 300
    assert len(eng.emoji) >= 500
    assert len(eng.dictionary) >= 1000
    assert "笑顔" in eng.categories("kaomoji")
    assert "顔" in eng.categories("emoji")
    assert eng.items_in_category("kaomoji", "すべて") == eng.kaomoji


def test_data_files_valid():
    for name in ("kaomoji.json", "emoji.json", "dictionary.json"):
        data = json.loads((DATA / name).read_text(encoding="utf-8"))
        assert data["version"] == 1


# 📌 ユーザー追加データ
def test_user_data(tmp_path):
    (tmp_path / "user_kaomoji.json").write_text(json.dumps({
        "version": 1,
        "items": [{"text": "(・∀・)ﾃｽﾄ", "category": "ユーザー",
                   "reading": "てすと", "keywords": ""}],
    }, ensure_ascii=False), encoding="utf-8")
    (tmp_path / "user_dictionary.json").write_text(json.dumps({
        "version": 1, "entries": {"てすと": ["試験"]},
    }, ensure_ascii=False), encoding="utf-8")
    eng = Engine(DATA, tmp_path)
    assert "(・∀・)ﾃｽﾄ" in [i.text for i in eng.search_items("kaomoji", "てすと")]
    assert "試験" in [c.text for c in eng.candidates("てすと")]


def test_broken_user_data(tmp_path):
    (tmp_path / "user_kaomoji.json").write_text("{broken", encoding="utf-8")
    eng = Engine(DATA, tmp_path)
    assert len(eng.kaomoji) >= 300


# 📌 履歴・お気に入り・設定
def test_store_history_favorite(tmp_path):
    store = Store(tmp_path)
    store.add_history("(^^)")
    store.add_history("🐱")
    store.add_history("(^^)")
    assert store.history == ["(^^)", "🐱"]
    assert store.toggle_favorite("(^^)") is True
    assert store.is_favorite("(^^)")
    assert store.toggle_favorite("(^^)") is False
    # 💡 再読み込みしても残る
    store2 = Store(tmp_path)
    assert store2.history == ["(^^)", "🐱"]


def test_store_settings(tmp_path):
    store = Store(tmp_path)
    assert store.settings["hotkey"] == "ctrl+alt+space"
    store.settings["hotkey"] = "ctrl+shift+k"
    store.save_settings()
    assert Store(tmp_path).settings["hotkey"] == "ctrl+shift+k"


# 📌 ホットキー解析
def test_parse_hotkey():
    parsed = parse_hotkey("ctrl+alt+space")
    assert parsed is not None
    mods, vk = parsed
    assert vk == 0x20
    assert mods & 0x0002  # Ctrl
    assert mods & 0x0001  # Alt
    assert parse_hotkey("ctrl+shift+k")[1] == ord("K")
    assert parse_hotkey("ctrl+;")[1] == 0xBA
    assert parse_hotkey("") is None
    assert parse_hotkey("ctrl") is None
    assert parse_hotkey("ctrl+unknownkey") is None
