# コントリビューション

[日本語](CONTRIBUTING.md) | [English](CONTRIBUTING.en.md)

- イシューは小さい話題ごとに1つ作成し、節目でメモコメントを、クローズ時に結果コメントを追加してください。
- コミットはGPG署名付きで、英語のConventional Commits形式にしてください。
- コードコメントは絵文字付き1行形式で、日本語で書いてください（識別子やAPI名はそのまま）。
- コミット前にテストを実行してください。

```bat
.venv\Scripts\python.exe -m pytest tests -q
```

- 同梱データは `tools/generate_data.py` で生成します。第三者の顔文字・絵文字データベースを丸ごとコピーしないでください。
- `CHANGELOG.md` とバージョン表記はすべて一緒に更新してください。
