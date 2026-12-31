# 📌 同梱データ（顔文字・絵文字・辞書）を生成する
# 💡 特定サイトのデータベースは複製せず、一般的な顔文字とUnicode絵文字を手作業で選んだもの

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


from data_dictionary import DICTIONARY
from data_emoji import EMOJI
from data_kaomoji import KAOMOJI


def main() -> None:
    # 📌 顔文字JSONを書き出す
    kaomoji = []
    for category, (reading, keywords, items) in KAOMOJI.items():
        for text in items:
            kaomoji.append({
                "text": text,
                "category": category,
                "reading": reading,
                "keywords": keywords,
            })
    # 📌 絵文字JSONを書き出す（重複はカテゴリ違いでも残す）
    emoji = []
    for category, items in EMOJI.items():
        for text, reading, name in items:
            emoji.append({
                "text": text,
                "category": category,
                "reading": reading,
                "keywords": name,
                "name": name,
            })
    (ROOT / "data" / "kaomoji.json").write_text(
        json.dumps({"version": 1, "items": kaomoji}, ensure_ascii=False, indent=1),
        encoding="utf-8",
    )
    (ROOT / "data" / "emoji.json").write_text(
        json.dumps({"version": 1, "items": emoji}, ensure_ascii=False, indent=1),
        encoding="utf-8",
    )
    (ROOT / "data" / "dictionary.json").write_text(
        json.dumps({"version": 1, "entries": DICTIONARY}, ensure_ascii=False, indent=1),
        encoding="utf-8",
    )
    print(f"kaomoji={len(kaomoji)} emoji={len(emoji)} dictionary={len(DICTIONARY)}")


if __name__ == "__main__":
    main()
