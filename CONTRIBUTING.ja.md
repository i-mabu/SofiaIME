[English](CONTRIBUTING.md) | [日本語](CONTRIBUTING.ja.md)

# コントリビューション

- イシューは小さい話題ごとに1つ作成し、節目でメモコメントを、完了時に結果コメントを追加してください。
- コミットはGPG署名付きで、英語のConventional Commits形式にしてください。
- コード内コメントは絵文字付き1行形式で、本文は日本語で書いてください（識別子・API名は原文のまま）。
- コミット前にテストを実行してください:

```bat
.venv\Scripts\python.exe -m pytest tests -q
```

- 同梱データは `tools/generate_data.py` で生成します。第三者の顔文字・絵文字データベースを丸ごと複製しないでください。
- `CHANGELOG.md` とバージョン表記はまとめて更新してください。
