# requirements.txt を読み解こう — Pythonプロジェクトの「買い物リスト」

## requirements.txt とは？

Pythonプロジェクトには、**外部から借りてくるライブラリ（部品）** が必要なことがあります。`requirements.txt` は、そのプロジェクトに必要なライブラリを一覧にした **「買い物リスト」** です。

```
pip install -r requirements.txt
```

このコマンド1つで、リストに書かれたすべてのライブラリを自動でインストールできます。

---

## 中身を1行ずつ見てみよう

### 1. `streamlit>=1.35.0`

**Streamlit** は、PythonコードだけでWebアプリを作れるライブラリです。

- HTMLやJavaScriptを書かなくても、`st.text_input()` や `st.button()` を書くだけでUIが完成します
- `>=1.35.0` は「バージョン1.35.0以上なら何でもOK」という意味です

このプロジェクトでは **アプリの画面全体（サイドバー・入力フォーム・結果表示）** がStreamlitで動いています。

---

### 2. `google-generativeai>=0.8.0`

**Google Generative AI** は、GeminiというGoogleのAIモデルをPythonから呼び出すためのライブラリです。

- API Keyを設定して、テキストを送ると、AIが文章を生成して返してくれます
- このプロジェクトの「頭脳」にあたる部分です

```python
# 使い方のイメージ
import google.generativeai as genai
genai.configure(api_key="...")
model = genai.GenerativeModel("gemini-2.5-flash")
response = model.generate_content("ブログ記事を書いて")
```

---

### 3. `python-dotenv>=1.0.0`

**python-dotenv** は、`.env` ファイルに書いた設定値をプログラムに読み込むライブラリです。

- APIキーのような秘密情報をソースコードに直接書くのは危険です
- `.env` ファイルに `GEMINI_API_KEY=xxxxx` と書いておけば、コードには書かずに済みます
- `.env` はGitにコミットしないのが鉄則です

```
# .envファイルの例
GEMINI_API_KEY=your_api_key_here
```

---

## 全体像をまとめると

```
あなた
  ↓ ブラウザで操作
Streamlit（画面を作る）
  ↓ 入力されたテキストを送る
google-generativeai（GeminiにAPIで問い合わせる）
  ↓ 生成された文章が返ってくる
Streamlit（結果を画面に表示する）

python-dotenv → APIキーを安全に管理する（裏方）
```

たった3つのライブラリで、**AIを使ったWebアプリ** が完結しています。非常にシンプルな構成です。
