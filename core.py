# 📌 SofiaIME 変換コア（UIに依存しないロジック）
# 💡 ローマ字→かな変換、かな漢字変換、顔文字・絵文字候補、履歴・お気に入り、設定を扱う

from __future__ import annotations

import json
import os
import re
from dataclasses import dataclass, field
from pathlib import Path

VERSION = "0.1.0"
APP_NAME = "SofiaIME"

# 📌 ローマ字→ひらがな変換表（長い綴りを先に照合する）
ROMAJI = {
    "kya": "きゃ", "kyu": "きゅ", "kyo": "きょ",
    "sha": "しゃ", "shu": "しゅ", "sho": "しょ", "shi": "し",
    "cha": "ちゃ", "chu": "ちゅ", "cho": "ちょ", "chi": "ち", "tsu": "つ",
    "nya": "にゃ", "nyu": "にゅ", "nyo": "にょ",
    "hya": "ひゃ", "hyu": "ひゅ", "hyo": "ひょ",
    "mya": "みゃ", "myu": "みゅ", "myo": "みょ",
    "rya": "りゃ", "ryu": "りゅ", "ryo": "りょ",
    "gya": "ぎゃ", "gyu": "ぎゅ", "gyo": "ぎょ",
    "ja": "じゃ", "ju": "じゅ", "jo": "じょ", "ji": "じ",
    "jya": "じゃ", "jyu": "じゅ", "jyo": "じょ",
    "bya": "びゃ", "byu": "びゅ", "byo": "びょ",
    "pya": "ぴゃ", "pyu": "ぴゅ", "pyo": "ぴょ",
    "fa": "ふぁ", "fi": "ふぃ", "fe": "ふぇ", "fo": "ふぉ",
    "va": "ゔぁ", "vi": "ゔぃ", "vu": "ゔ", "ve": "ゔぇ", "vo": "ゔぉ",
    "wi": "うぃ", "we": "うぇ", "wo": "を",
    "xa": "ぁ", "xi": "ぃ", "xu": "ぅ", "xe": "ぇ", "xo": "ぉ",
    "xya": "ゃ", "xyu": "ゅ", "xyo": "ょ", "xtsu": "っ", "xtu": "っ",
    "la": "ぁ", "li": "ぃ", "lu": "ぅ", "le": "ぇ", "lo": "ぉ",
    "lya": "ゃ", "lyu": "ゅ", "lyo": "ょ", "ltsu": "っ", "ltu": "っ",
    "ka": "か", "ki": "き", "ku": "く", "ke": "け", "ko": "こ",
    "sa": "さ", "si": "し", "su": "す", "se": "せ", "so": "そ",
    "ta": "た", "ti": "ち", "tu": "つ", "te": "て", "to": "と",
    "na": "な", "ni": "に", "nu": "ぬ", "ne": "ね", "no": "の",
    "ha": "は", "hi": "ひ", "hu": "ふ", "fu": "ふ", "he": "へ", "ho": "ほ",
    "ma": "ま", "mi": "み", "mu": "む", "me": "め", "mo": "も",
    "ya": "や", "yu": "ゆ", "yo": "よ",
    "ra": "ら", "ri": "り", "ru": "る", "re": "れ", "ro": "ろ",
    "wa": "わ", "a": "あ", "i": "い", "u": "う", "e": "え", "o": "お",
    "ga": "が", "gi": "ぎ", "gu": "ぐ", "ge": "げ", "go": "ご",
    "za": "ざ", "zi": "じ", "zu": "ず", "ze": "ぜ", "zo": "ぞ",
    "da": "だ", "di": "ぢ", "du": "づ", "de": "で", "do": "ど",
    "ba": "ば", "bi": "び", "bu": "ぶ", "be": "べ", "bo": "ぼ",
    "pa": "ぱ", "pi": "ぴ", "pu": "ぷ", "pe": "ぺ", "po": "ぽ",
    "nn": "ん", "n'": "ん",
}
_ROMAJI_KEYS = sorted(ROMAJI, key=len, reverse=True)
_CONSONANTS = set("bcdfghjklmpqrstvwxz")


def romaji_to_hiragana(text: str) -> str:
    # 💡 ローマ字をひらがなへ変換する（未確定の子音はそのまま残す）
    s = text.lower()
    out: list[str] = []
    i = 0
    while i < len(s):
        ch = s[i]
        if ch == "-":
            out.append("ー")
            i += 1
            continue
        # 💡 促音: 同じ子音の重なり（kk, tt, ss 等）と tch
        if ch in _CONSONANTS and ch != "n" and i + 1 < len(s) and s[i + 1] == ch:
            out.append("っ")
            i += 1
            continue
        if s.startswith("tch", i):
            out.append("っ")
            i += 1
            continue
        # 💡 ん: n の次が子音・記号・末尾で、な行やにゃ行でない場合
        if ch == "n":
            if s[i:i + 2] == "nn" and (i + 2 == len(s) or s[i + 2] == "n"):
                out.append("ん")
                i += 2
                continue
            nxt = s[i + 1] if i + 1 < len(s) else ""
            if nxt == "" or (nxt not in "aiueoy" and nxt != "'"):
                # 💡 nn は「ん＋な行」の始まりとして1文字だけ消費する
                out.append("ん")
                i += 1
                continue
        matched = False
        for key in _ROMAJI_KEYS:
            if s.startswith(key, i):
                out.append(ROMAJI[key])
                i += len(key)
                matched = True
                break
        if not matched:
            out.append(ch)
            i += 1
    return "".join(out)


def katakana_to_hiragana(text: str) -> str:
    # 💡 カタカナをひらがなへ寄せる（読みの正規化用）
    out = []
    for ch in text:
        code = ord(ch)
        if 0x30A1 <= code <= 0x30F6:
            out.append(chr(code - 0x60))
        else:
            out.append(ch)
    return "".join(out)


def hiragana_to_katakana(text: str) -> str:
    # 💡 ひらがなをカタカナへ変換する（候補表示用）
    out = []
    for ch in text:
        code = ord(ch)
        if 0x3041 <= code <= 0x3096:
            out.append(chr(code + 0x60))
        else:
            out.append(ch)
    return "".join(out)


def normalize_reading(text: str) -> str:
    # 💡 入力を読み（ひらがな）へ正規化する
    s = text.strip()
    if re.fullmatch(r"[a-zA-Z'\-\s]+", s or ""):
        s = romaji_to_hiragana(s.replace(" ", ""))
    return katakana_to_hiragana(s)


@dataclass
class Candidate:
    # 📌 変換候補1件
    text: str
    kind: str  # kanji / kana / katakana / kaomoji / emoji / sentence / history / favorite
    reading: str = ""
    category: str = ""
    score: int = 0

    @property
    def kind_label(self) -> str:
        return {
            "kanji": "漢字", "kana": "かな", "katakana": "カナ",
            "kaomoji": "顔文字", "emoji": "絵文字", "sentence": "文",
            "history": "履歴", "favorite": "★",
        }.get(self.kind, self.kind)


@dataclass
class Item:
    # 📌 顔文字・絵文字データ1件
    text: str
    category: str
    reading: str
    keywords: str = ""
    name: str = ""


def _load_items(path: Path) -> list[Item]:
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return []
    items = []
    for raw in data.get("items", []):
        if not isinstance(raw, dict) or not raw.get("text"):
            continue
        items.append(Item(
            text=str(raw["text"]),
            category=str(raw.get("category", "")),
            reading=normalize_reading(str(raw.get("reading", ""))),
            keywords=str(raw.get("keywords", "")),
            name=str(raw.get("name", "")),
        ))
    return items


class Engine:
    # 📌 変換エンジン（辞書・顔文字・絵文字を読み込み候補を出す）

    def __init__(self, data_dir: Path, user_dir: Path | None = None):
        self.data_dir = Path(data_dir)
        self.user_dir = Path(user_dir) if user_dir else None
        self.dictionary: dict[str, list[str]] = {}
        self.kaomoji: list[Item] = []
        self.emoji: list[Item] = []
        self.reload()

    def reload(self) -> None:
        # 💡 同梱データとユーザー追加データを読み直す
        try:
            raw = json.loads(
                (self.data_dir / "dictionary.json").read_text(encoding="utf-8"))
            self.dictionary = {
                normalize_reading(k): [str(v) for v in vals]
                for k, vals in raw.get("entries", {}).items() if vals
            }
        except (OSError, json.JSONDecodeError):
            self.dictionary = {}
        self.kaomoji = _load_items(self.data_dir / "kaomoji.json")
        self.emoji = _load_items(self.data_dir / "emoji.json")
        if self.user_dir:
            # 💡 ユーザー辞書・顔文字・絵文字を上乗せする
            user_dict = self.user_dir / "user_dictionary.json"
            try:
                raw = json.loads(user_dict.read_text(encoding="utf-8"))
                for k, vals in raw.get("entries", {}).items():
                    key = normalize_reading(k)
                    merged = [str(v) for v in vals] + self.dictionary.get(key, [])
                    self.dictionary[key] = list(dict.fromkeys(merged))
            except (OSError, json.JSONDecodeError):
                pass
            self.kaomoji += _load_items(self.user_dir / "user_kaomoji.json")
            self.emoji += _load_items(self.user_dir / "user_emoji.json")

    # 📌 カテゴリ一覧
    def categories(self, kind: str) -> list[str]:
        items = self.kaomoji if kind == "kaomoji" else self.emoji
        seen: list[str] = []
        for item in items:
            if item.category and item.category not in seen:
                seen.append(item.category)
        return seen

    def items_in_category(self, kind: str, category: str) -> list[Item]:
        items = self.kaomoji if kind == "kaomoji" else self.emoji
        if not category or category == "すべて":
            return list(items)
        return [i for i in items if i.category == category]

    def _match_score(self, reading: str, item: Item) -> int:
        # 💡 読み・キーワードとの一致度（0は不一致）
        if not reading:
            return 0
        if item.reading == reading:
            return 100
        if item.reading.startswith(reading):
            return 80
        if reading in item.reading:
            return 60
        keywords = [normalize_reading(k) for k in item.keywords.split()]
        if reading in keywords:
            return 70
        if any(k.startswith(reading) for k in keywords):
            return 50
        if item.name and reading in normalize_reading(item.name):
            return 55
        if reading in item.category:
            return 40
        return 0

    def search_items(self, kind: str, query: str, limit: int = 200) -> list[Item]:
        # 💡 顔文字・絵文字を読み・キーワードで検索する
        reading = normalize_reading(query)
        items = self.kaomoji if kind == "kaomoji" else self.emoji
        if not reading:
            return list(items[:limit])
        scored = [(self._match_score(reading, i), idx, i)
                  for idx, i in enumerate(items)]
        scored = [s for s in scored if s[0] > 0]
        scored.sort(key=lambda s: (-s[0], s[1]))
        return [i for _, _, i in scored[:limit]]

    def convert_sentence(self, reading: str) -> str:
        # 💡 最長一致で文全体を変換する（簡易な文節変換）
        out: list[str] = []
        i = 0
        max_len = max((len(k) for k in self.dictionary), default=0)
        while i < len(reading):
            hit = None
            for length in range(min(max_len, len(reading) - i), 0, -1):
                part = reading[i:i + length]
                if part in self.dictionary:
                    hit = part
                    break
            if hit:
                out.append(self.dictionary[hit][0])
                i += len(hit)
            else:
                out.append(reading[i])
                i += 1
        return "".join(out)

    def candidates(self, query: str, mode: str = "convert",
                   history: list[str] | None = None,
                   favorites: list[str] | None = None,
                   limit: int = 60) -> list[Candidate]:
        # 💡 読みから候補一覧を作る（漢字・かな・顔文字・絵文字を混ぜる）
        reading = normalize_reading(query)
        if not reading:
            return []
        result: list[Candidate] = []
        seen: set[str] = set()

        def add(text: str, kind: str, score: int, category: str = "") -> None:
            if text and text not in seen:
                seen.add(text)
                result.append(Candidate(text, kind, reading, category, score))

        if mode in ("convert", "all"):
            # 💡 文全体の変換（辞書の最長一致）
            sentence = self.convert_sentence(reading)
            if sentence != reading:
                add(sentence, "sentence", 95)
            # 💡 辞書の完全一致
            for idx, text in enumerate(self.dictionary.get(reading, [])):
                add(text, "kanji", 100 - idx)
            # 💡 辞書の前方一致（読みの途中でも候補を出す）
            prefix: list[tuple[int, str, str]] = []
            for key, vals in self.dictionary.items():
                if key != reading and key.startswith(reading) and len(key) <= len(reading) + 3:
                    prefix.append((len(key), key, vals[0]))
            prefix.sort()
            for length, key, text in prefix[:10]:
                add(text, "kanji", 60 - length, key)
            # 💡 かな・カタカナそのもの
            add(reading, "kana", 90)
            add(hiragana_to_katakana(reading), "katakana", 85)

        if mode in ("convert", "all", "kaomoji"):
            for item in self.search_items("kaomoji", reading, limit=30):
                add(item.text, "kaomoji", self._match_score(reading, item),
                    item.category)
        if mode in ("convert", "all", "emoji"):
            for item in self.search_items("emoji", reading, limit=30):
                add(item.text, "emoji", self._match_score(reading, item),
                    item.category)

        if mode == "convert":
            # 💡 変換モードでは漢字・かなを先に、顔文字・絵文字を後ろに並べる
            order = {"sentence": 0, "kanji": 1, "kana": 2, "katakana": 3,
                     "kaomoji": 4, "emoji": 5}
            result.sort(key=lambda c: (order.get(c.kind, 9), -c.score))
        else:
            result.sort(key=lambda c: -c.score)
        return result[:limit]


# 📌 設定・履歴・お気に入りの保存
DEFAULT_SETTINGS = {
    "hotkey": "ctrl+alt+space",
    "autostart": False,
    "restore_clipboard": True,
    "paste_delay_ms": 120,
    "mode": "convert",
    "window_width": 560,
    "window_height": 480,
}


def user_data_dir() -> Path:
    # 💡 設定の置き場所（WindowsはAPPDATA、それ以外は~/.config）
    appdata = os.environ.get("APPDATA")
    if os.name == "nt" and appdata:
        return Path(appdata) / APP_NAME
    return Path.home() / ".config" / APP_NAME


class Store:
    # 📌 設定・履歴・お気に入りをJSONで保存する

    def __init__(self, directory: Path):
        self.directory = Path(directory)
        self.directory.mkdir(parents=True, exist_ok=True)
        self.settings = dict(DEFAULT_SETTINGS)
        self.history: list[str] = []
        self.favorites: list[str] = []
        self.load()

    def _path(self, name: str) -> Path:
        return self.directory / name

    def load(self) -> None:
        try:
            raw = json.loads(self._path("settings.json").read_text(encoding="utf-8"))
            if isinstance(raw, dict):
                self.settings.update({k: raw[k] for k in DEFAULT_SETTINGS if k in raw})
        except (OSError, json.JSONDecodeError):
            pass
        for attr, name in (("history", "history.json"),
                           ("favorites", "favorites.json")):
            try:
                raw = json.loads(self._path(name).read_text(encoding="utf-8"))
                if isinstance(raw, list):
                    setattr(self, attr, [str(v) for v in raw])
            except (OSError, json.JSONDecodeError):
                pass

    def save_settings(self) -> None:
        self._path("settings.json").write_text(
            json.dumps(self.settings, ensure_ascii=False, indent=1),
            encoding="utf-8")

    def _save_list(self, name: str, values: list[str]) -> None:
        self._path(name).write_text(
            json.dumps(values, ensure_ascii=False, indent=1), encoding="utf-8")

    def add_history(self, text: str, limit: int = 100) -> None:
        if not text:
            return
        self.history = [h for h in self.history if h != text]
        self.history.insert(0, text)
        self.history = self.history[:limit]
        self._save_list("history.json", self.history)

    def toggle_favorite(self, text: str) -> bool:
        if text in self.favorites:
            self.favorites.remove(text)
            added = False
        else:
            self.favorites.insert(0, text)
            added = True
        self._save_list("favorites.json", self.favorites)
        return added

    def is_favorite(self, text: str) -> bool:
        return text in self.favorites


# 📌 ホットキー表記の解析（WindowsのRegisterHotKey用）
MOD_ALT = 0x0001
MOD_CONTROL = 0x0002
MOD_SHIFT = 0x0004
MOD_WIN = 0x0008
MOD_NOREPEAT = 0x4000

_KEY_VK = {
    "space": 0x20, "enter": 0x0D, "tab": 0x09, "esc": 0x1B,
    "backspace": 0x08, "delete": 0x2E, "insert": 0x2D,
    "home": 0x24, "end": 0x23, "pageup": 0x21, "pagedown": 0x22,
    "left": 0x25, "up": 0x26, "right": 0x27, "down": 0x28,
    ";": 0xBA, ":": 0xBA, ",": 0xBC, ".": 0xBE, "/": 0xBF,
    "-": 0xBD, "=": 0xBB, "[": 0xDB, "]": 0xDD, "\\": 0xDC,
    "'": 0xDE, "`": 0xC0,
}
for _i in range(1, 25):
    _KEY_VK[f"f{_i}"] = 0x70 + _i - 1


def parse_hotkey(spec: str) -> tuple[int, int] | None:
    # 💡 "ctrl+alt+space" のような表記を (修飾キー, 仮想キー) へ変換する
    if not spec:
        return None
    parts = [p.strip().lower() for p in spec.split("+") if p.strip()]
    if not parts:
        return None
    mods = 0
    key = None
    for part in parts:
        if part in ("ctrl", "control"):
            mods |= MOD_CONTROL
        elif part == "alt":
            mods |= MOD_ALT
        elif part == "shift":
            mods |= MOD_SHIFT
        elif part in ("win", "windows", "meta", "super"):
            mods |= MOD_WIN
        else:
            key = part
    if key is None:
        return None
    if len(key) == 1 and key.isalnum():
        vk = ord(key.upper())
    elif key in _KEY_VK:
        vk = _KEY_VK[key]
    else:
        return None
    return (mods | MOD_NOREPEAT, vk)


HOTKEY_PRESETS = [
    "ctrl+alt+space",
    "ctrl+shift+space",
    "ctrl+shift+k",
    "ctrl+alt+k",
    "ctrl+;",
    "alt+space",
    "ctrl+shift+j",
    "win+;",
]
