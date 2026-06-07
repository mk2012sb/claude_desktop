# CLAUDE.md

このリポジトリでコードを扱う際、Claude Code（claude.ai/code）向けのガイドです。

## アプリの起動

```bash
# Install dependencies
pip install -r requirements.txt

# Start the Streamlit app
streamlit run app.py
```

デフォルトでは `http://localhost:8501` で起動します。

## API キーの設定

Gemini API Key は次の優先順位で読み込まれます。

1. `st.session_state["api_key"]` — 実行時にサイドバー UI から入力
2. `GEMINI_API_KEY` 環境変数 / `.env` ファイル

再起動のたびに入力する手間を避けるには、`.env.example` を `.env` にコピーし、キーを記入してください。

## アーキテクチャ

`app.py` は単一ファイルの Streamlit アプリで、データベース・認証・マルチページルーティングはありません。状態はすべて `st.session_state` に保持されます。

**主要なグローバル変数:**
- `MODELS` — サイドバーのモデル選択で使える Gemini モデル ID の一覧
- `TOOLS` — サイドバーのナビゲーションを駆動するツール名文字列の順序付きリスト。ここのインデックスはメイン領域の `if/elif` チェーンと一致させる必要がある

**コアヘルパー（ファイル先頭付近）:**
- `_api_key()` — セッション状態または環境変数から API キーを解決する
- `generate(prompt)` — `google.generativeai` を設定し、`GenerativeModel.generate_content` を呼び出し、エラーは `st.error` で表示する。常に `st.spinner` でラップされる
- `show_result(title, content, filename)` — 生成テキストを Markdown で表示し、ダウンロードボタンを追加する

**ツールのルーティングパターン:**
各ツールは `tool == TOOLS[N]` をキーとした個別の `if/elif` ブロックです。各ブロックは同じパターンに従います。

1. Streamlit ウィジェットで入力を収集する（選択肢が多い場合は 2 列に分割）
2. ユーザー入力を f-string で埋め込んだ日本語プロンプト文字列を組み立てる
3. `generate(prompt)` を呼び出し、結果を `show_result()` に渡す

## 新しいツールの追加

1. サイドバー部分の `TOOLS` リストに新しいラベルを追加する
2. メイン領域に、既存パターンに従った `elif tool == TOOLS[N]:` ブロックを追加する
3. それ以外の配線は不要 — サイドバーのラジオとメインタイトルは自動で更新される
