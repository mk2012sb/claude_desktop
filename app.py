import os
import re
import time

import google.generativeai as genai
import streamlit as st
from dotenv import load_dotenv

load_dotenv()

# ---------------------------------------------------------------------------
# Page config
# ---------------------------------------------------------------------------
st.set_page_config(
    page_title="AI ライティングツール",
    page_icon="✍️",
    layout="wide",
    initial_sidebar_state="expanded",
)

st.markdown(
    """
    <style>
    /* サイドバーの radio ラベルを少し大きく */
    div[data-testid="stRadio"] label { font-size: 0.97rem; }
    /* ダウンロードボタンを目立たせる */
    div[data-testid="stDownloadButton"] button { background-color: #2e7d32; color: white; }
    </style>
    """,
    unsafe_allow_html=True,
)

# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------
MODELS = ["gemini-2.5-flash", "gemini-2.5-pro", "gemini-2.0-flash"]

TOOLS = [
    "📝  ブログ記事執筆",
    "📧  メール返信",
    "📋  文章要約",
    "📱  SNS 投稿文",
    "✏️  文章校正・改善",
    "🏷️  タイトル・見出し生成",
    "🌐  翻訳",
    "💡  アイデア出し",
]

TOOL_PARAM_MAP = {
    "blog":      TOOLS[0],
    "email":     TOOLS[1],
    "summary":   TOOLS[2],
    "sns":       TOOLS[3],
    "proofread": TOOLS[4],
    "title":     TOOLS[5],
    "translate": TOOLS[6],
    "idea":      TOOLS[7],
}

TOOL_TEXT_KEYS = {
    "summary":   "summary_text",
    "translate": "translate_text",
    "proofread": "proofread_text",
    "sns":       "sns_topic",
    "email":     "email_original",
    "idea":      "idea_theme",
}


def _api_key() -> str:
    return st.session_state.get("api_key") or os.getenv("GEMINI_API_KEY", "")


def generate(prompt: str) -> str:
    key = _api_key()
    if not key:
        st.error("🔑 サイドバーで Gemini API Key を入力してください。")
        return ""
    genai.configure(api_key=key)
    model = genai.GenerativeModel(st.session_state.get("model_name", MODELS[0]))
    try:
        with st.spinner("生成中..."):
            resp = model.generate_content(prompt)
        return resp.text
    except Exception as exc:
        err_str = str(exc)
        if "429" in err_str or "RESOURCE_EXHAUSTED" in err_str:
            if "PerDay" in err_str:
                current_model = st.session_state.get("model_name", MODELS[0])
                st.error(
                    f"**本日の無料利用枠の上限に達しました（{current_model}）**\n\n"
                    "**対処方法：**\n"
                    "- サイドバーの「モデル」を別のモデルに切り替えてください\n"
                    "- 翌日（UTC 0時 = 日本時間 9時）にリセットされます\n"
                    "- [Google AI Studio](https://aistudio.google.com) で有料プランに切り替えると制限が解除されます"
                )
                return ""
            m = re.search(r"seconds:\s*(\d+)", err_str)
            wait = int(m.group(1)) + 2 if m else 35
            with st.spinner(f"リクエスト制限中です。{wait} 秒後に自動再試行します..."):
                time.sleep(wait)
            try:
                with st.spinner("再試行中..."):
                    resp = model.generate_content(prompt)
                return resp.text
            except Exception as exc2:
                if "PerDay" in str(exc2):
                    current_model = st.session_state.get("model_name", MODELS[0])
                    st.error(
                        f"**本日の無料利用枠の上限に達しました（{current_model}）**\n\n"
                        "サイドバーで別のモデルに切り替えるか、翌日（日本時間 9時リセット）に再試行してください。"
                    )
                else:
                    st.error(f"再試行してもエラーが発生しました: {exc2}")
                return ""
        st.error(f"エラー: {exc}")
        return ""


def show_result(title: str, content: str, filename: str) -> None:
    if not content:
        return
    st.success("✅ 生成完了")
    st.divider()
    st.subheader(title)
    st.markdown(content)
    st.download_button(
        "⬇️ テキストをダウンロード",
        content,
        file_name=filename,
        mime="text/plain",
        use_container_width=True,
    )


# ---------------------------------------------------------------------------
# Chrome拡張機能からのクエリパラメータ処理（初回のみ）
# ---------------------------------------------------------------------------
if "initialized" not in st.session_state:
    params = st.query_params
    tool_key = params.get("tool", "")
    prefill_text = params.get("text", "")
    if tool_key in TOOL_PARAM_MAP:
        st.session_state["tool"] = TOOL_PARAM_MAP[tool_key]
    if prefill_text and tool_key in TOOL_TEXT_KEYS:
        st.session_state[TOOL_TEXT_KEYS[tool_key]] = prefill_text
    st.session_state.initialized = True

# ---------------------------------------------------------------------------
# Sidebar
# ---------------------------------------------------------------------------
with st.sidebar:
    st.title("✍️ AI Writing Tool")
    st.divider()

    # API key & model
    if "api_key" not in st.session_state:
        st.session_state.api_key = os.getenv("GEMINI_API_KEY", "")

    with st.expander("🔑 API 設定", expanded=not bool(_api_key())):
        st.session_state.api_key = st.text_input(
            "Gemini API Key",
            value=st.session_state.api_key,
            type="password",
            help="Google AI Studio (aistudio.google.com) で取得できます",
        )
        st.session_state.model_name = st.selectbox(
            "モデル",
            MODELS,
            help="Flash は高速・低コスト / Pro はより高精度",
        )
        if _api_key():
            st.success("API Key 設定済み")

    st.divider()
    st.subheader("🛠️ ツール")

    tool = st.radio("", TOOLS, label_visibility="collapsed", key="tool")

# ---------------------------------------------------------------------------
# Main area
# ---------------------------------------------------------------------------
st.title(tool.strip())

# ============================================================
# 1. ブログ記事執筆
# ============================================================
if tool == TOOLS[0]:
    st.caption("テーマ・キーワードを入力してブログ記事を自動生成します")

    c1, c2 = st.columns([3, 2])
    with c1:
        topic = st.text_input("📌 記事のテーマ", placeholder="例: 在宅ワークの生産性を上げる方法")
        keywords = st.text_input("🔑 キーワード（カンマ区切り）", placeholder="例: 集中力, 時間管理, ツール")
        audience = st.text_input("👥 ターゲット読者", placeholder="例: 30代フリーランス")
        extra = st.text_area("📎 追加の要望（任意）", height=80)
    with c2:
        tone = st.selectbox("文体・トーン", ["親しみやすい", "カジュアル", "フォーマル", "プロフェッショナル"])
        length = st.selectbox("目安の文字数", ["短め（約 500 字）", "標準（約 1000 字）", "長め（約 2000 字）"])
        use_headers = st.checkbox("見出し（H2 / H3）を使う", value=True)
        use_intro = st.checkbox("導入文・まとめを含める", value=True)

    if st.button("🚀 記事を生成", type="primary", use_container_width=True):
        if not topic:
            st.warning("テーマを入力してください")
        else:
            chars = {"短め（約 500 字）": 500, "標準（約 1000 字）": 1000, "長め（約 2000 字）": 2000}[length]
            header_inst = "H2・H3 の見出しを使った構成にしてください。" if use_headers else "見出しなしで書いてください。"
            intro_inst = "導入文と まとめを含めてください。" if use_intro else ""

            prompt = f"""あなたはSEOに精通したプロのブログライターです。以下の条件で、検索上位を狙える日本語のブログ記事を書いてください。

## 記事の基本情報
- テーマ: {topic}
- メインキーワード: {keywords or '指定なし'}
- ターゲット読者: {audience or '一般読者'}
- 文体・トーン: {tone}
- 目標文字数: 約{chars}字
- 追加要望: {extra or 'なし'}

## SEOルール（必ず守ること）
1. タイトル（H1）にメインキーワードを含め、32文字以内に収める
2. 導入文の冒頭100文字以内にメインキーワードを自然に盛り込む
3. 検索意図（知りたい・やりたい・行きたい）を冒頭で明確に満たす
4. メインキーワードの出現頻度を本文全体の2〜3%に保つ（詰め込みすぎない）
5. LSI（潜在的意味インデックス）キーワードを関連語として本文中に散りばめる
6. 各セクションの見出し（H2・H3）に関連キーワードを含める
7. 「この記事でわかること」を冒頭にリスト形式で提示する
8. 具体的な数字・事例・データを盛り込み、E-E-A-T（経験・専門性・権威性・信頼性）を高める
9. まとめセクションにCTA（次のアクションを促す一言）を入れる
10. メタディスクリプション用の要約文（120文字以内）を記事末尾に追記する

## 構成
{header_inst}
{intro_inst}

読者が最後まで読み、かつ検索エンジンに正しく評価される記事を作成してください。"""

            show_result("生成された記事", generate(prompt), "blog_article.md")

# ============================================================
# 2. メール返信
# ============================================================
elif tool == TOOLS[1]:
    st.caption("受信メールを貼り付けると、返信文案を作成します")

    original = st.text_area("📨 元のメール本文", height=200, placeholder="返信したいメールをここに貼り付けてください", key="email_original")
    c1, c2 = st.columns(2)
    with c1:
        intent = st.text_area("💬 返信の要点・意図", height=100, placeholder="例: 来週火曜の会議はOK、資料は金曜までに送る")
        tone = st.selectbox("文体", ["丁寧（ビジネス）", "カジュアル（社内）", "フォーマル（敬語）"])
    with c2:
        sender = st.text_input("差出人の名前（任意）", placeholder="例: 田中様")
        my_name = st.text_input("自分の名前（署名用）", placeholder="例: 山田 太郎")
        greeting = st.checkbox("書き出し・締め括りを含める", value=True)

    if st.button("📨 返信文を生成", type="primary", use_container_width=True):
        if not original:
            st.warning("元のメール本文を入力してください")
        else:
            g_inst = "適切な書き出しと締め括りを含めてください。" if greeting else "本文のみ出力してください（書き出し・締め括りなし）。"
            prompt = f"""あなたはビジネスメールのプロです。以下の情報をもとに適切な返信メールを作成してください。

【元のメール】
{original}

返信の要点: {intent or '適切に判断してください'}
差出人: {sender or '相手'}
署名（自分の名前）: {my_name or ''}
文体: {tone}
{g_inst}

自然で丁寧な日本語の返信メールを書いてください。"""

            show_result("返信メール文案", generate(prompt), "email_reply.txt")

# ============================================================
# 3. 文章要約
# ============================================================
elif tool == TOOLS[2]:
    st.caption("長い文章を入力すると、要点をまとめます")

    text = st.text_area("📄 要約したい文章", height=250, placeholder="要約したい文章を貼り付けてください", key="summary_text")
    c1, c2 = st.columns(2)
    with c1:
        summary_len = st.selectbox("要約の長さ", ["3 行以内（超短め）", "5〜7 行（標準）", "詳細（10 行程度）"])
        fmt = st.selectbox("出力形式", ["箇条書き", "段落（文章形式）", "箇条書き＋1文結論"])
    with c2:
        focus = st.text_input("注目したいポイント（任意）", placeholder="例: コストとリスクに絞って")
        out_lang = st.selectbox("出力言語", ["日本語", "英語", "元の言語のまま"])

    if st.button("📋 要約する", type="primary", use_container_width=True):
        if not text:
            st.warning("要約したい文章を入力してください")
        else:
            len_map = {"3 行以内（超短め）": "3行以内", "5〜7 行（標準）": "5〜7行", "詳細（10 行程度）": "10行程度"}
            fmt_map = {
                "箇条書き": "箇条書き（・）で出力してください",
                "段落（文章形式）": "段落形式の文章で出力してください",
                "箇条書き＋1文結論": "箇条書きで要点をまとめ、最後に1文で全体の結論を書いてください",
            }
            prompt = f"""以下の文章を要約してください。

【文章】
{text}

長さ: {len_map[summary_len]}
形式: {fmt_map[fmt]}
重点: {focus or '全体的な要点'}
出力言語: {out_lang}

重要な情報を漏らさず簡潔にまとめてください。"""

            show_result("要約結果", generate(prompt), "summary.txt")

# ============================================================
# 4. SNS 投稿文
# ============================================================
elif tool == TOOLS[3]:
    st.caption("投稿内容を入力すると、各 SNS に最適化した投稿文を作成します")

    topic = st.text_area("📌 投稿したい内容・テーマ", height=120, placeholder="例: 新しいカフェをオープンしました！こだわりのコーヒーと手作りスイーツを提供しています。", key="sns_topic")
    c1, c2 = st.columns(2)
    with c1:
        platform = st.selectbox(
            "プラットフォーム",
            ["X（Twitter）", "Instagram", "Facebook", "LinkedIn", "全プラットフォーム分（まとめて生成）"],
        )
        tone = st.selectbox("トーン", ["フレンドリー", "プロフェッショナル", "ユーモラス", "インスピレーション系"])
    with c2:
        use_hashtag = st.checkbox("ハッシュタグを自動追加", value=True)
        use_emoji = st.checkbox("絵文字を使用", value=True)
        cta = st.text_input("CTA（任意）", placeholder="例: ぜひフォローしてください")

    if st.button("📱 投稿文を生成", type="primary", use_container_width=True):
        if not topic:
            st.warning("投稿したい内容を入力してください")
        else:
            char_guides = {
                "X（Twitter）": "140字以内（日本語）",
                "Instagram": "300〜2200字、改行を多用",
                "Facebook": "500字前後",
                "LinkedIn": "ビジネス向け 300〜1000字",
                "全プラットフォーム分（まとめて生成）": "各プラットフォームごとに個別作成",
            }
            prompt = f"""あなたは SNS マーケティングの専門家です。以下の情報をもとに{platform}向けの投稿文を作成してください。

内容: {topic}
プラットフォーム: {platform}（{char_guides[platform]}）
トーン: {tone}
{'ハッシュタグを適切に追加してください（5〜10個）。' if use_hashtag else 'ハッシュタグなし。'}
{'絵文字を効果的に使用してください。' if use_emoji else '絵文字なし。'}
CTA: {cta or '自然な形で締めてください'}

エンゲージメントの高い投稿文を作成してください。"""

            show_result("生成された投稿文", generate(prompt), "sns_post.txt")

# ============================================================
# 5. 文章校正・改善
# ============================================================
elif tool == TOOLS[4]:
    st.caption("書いた文章をより良くします（文法・表現・読みやすさなど）")

    text = st.text_area("📝 改善したい文章", height=220, placeholder="校正・改善したい文章を貼り付けてください", key="proofread_text")
    c1, c2 = st.columns(2)
    with c1:
        improve_types = st.multiselect(
            "改善の種類",
            ["文法・誤字脱字の修正", "表現・語彙の改善", "読みやすさ・流れの改善", "より説得力のある文章に", "より簡潔に"],
            default=["文法・誤字脱字の修正", "読みやすさ・流れの改善"],
        )
    with c2:
        style = st.selectbox("目標とする文体", ["元の文体を維持", "ビジネス文書", "ブログ・Web 記事", "カジュアル"])
        show_diff = st.checkbox("変更箇所・理由を説明する", value=True)

    if st.button("✏️ 文章を改善", type="primary", use_container_width=True):
        if not text:
            st.warning("改善したい文章を入力してください")
        elif not improve_types:
            st.warning("改善の種類を選択してください")
        else:
            diff_inst = "改善後の文章を示したあと、主な変更点とその理由を箇条書きで説明してください。" if show_diff else "改善後の文章のみ出力してください。"
            prompt = f"""あなたはプロの校正者・ライターです。以下の文章を改善してください。

【元の文章】
{text}

改善の種類:
{chr(10).join(f'- {t}' for t in improve_types)}

目標とする文体: {style}
{diff_inst}

日本語として自然で正確な文章に仕上げてください。"""

            show_result("改善された文章", generate(prompt), "improved_text.txt")

# ============================================================
# 6. タイトル・見出し生成
# ============================================================
elif tool == TOOLS[5]:
    st.caption("コンテンツの概要からタイトルや見出しを複数提案します")

    c1, c2 = st.columns([3, 2])
    with c1:
        desc = st.text_area(
            "📄 コンテンツの概要・テーマ",
            height=150,
            placeholder="例: 初心者向けPythonプログラミング入門。基礎文法から実践的なWebスクレイピングまで解説するブログ記事。",
        )
        keywords = st.text_input("キーワード（任意）", placeholder="例: Python, 初心者, 独学")
    with c2:
        gen_targets = st.multiselect(
            "生成するもの",
            ["記事タイトル", "H2 見出し", "H3 見出し", "キャッチコピー"],
            default=["記事タイトル"],
        )
        count = st.slider("候補数", 3, 10, 5)
        style = st.selectbox("スタイル", ["バランス型", "疑問形（〜とは？）", "数字を使う（5つの〜）", "メリット訴求", "感情訴求"])

    if st.button("🏷️ タイトルを生成", type="primary", use_container_width=True):
        if not desc:
            st.warning("コンテンツの概要を入力してください")
        elif not gen_targets:
            st.warning("生成するものを選択してください")
        else:
            targets = "、".join(gen_targets)
            prompt = f"""あなたは SEO・コピーライティングの専門家です。以下の情報をもとに、クリックされやすい{targets}を{count}案作成してください。

コンテンツ概要: {desc}
キーワード: {keywords or '指定なし'}
スタイル: {style}
生成対象: {targets}

各案を番号付きリストで提示し、それぞれに一言コメント（なぜ効果的か）を添えてください。"""

            show_result("生成されたタイトル・見出し", generate(prompt), "titles.txt")

# ============================================================
# 7. 翻訳
# ============================================================
elif tool == TOOLS[6]:
    st.caption("文章を指定した言語に自然に翻訳します")

    text = st.text_area("📄 翻訳したい文章", height=200, placeholder="翻訳したい文章を入力してください", key="translate_text")
    c1, c2 = st.columns(2)
    with c1:
        src_lang = st.selectbox("翻訳元の言語", ["自動検出", "日本語", "英語", "中国語", "韓国語"])
        tgt_lang = st.selectbox("翻訳先の言語", ["英語", "日本語", "中国語（簡体字）", "韓国語", "フランス語", "スペイン語", "ドイツ語"])
    with c2:
        trans_style = st.selectbox("翻訳スタイル", ["自然な表現（意訳）", "直訳", "ビジネス文書向け", "カジュアル"])
        explain = st.checkbox("翻訳のポイントを解説する", value=False)

    if st.button("🌐 翻訳する", type="primary", use_container_width=True):
        if not text:
            st.warning("翻訳したい文章を入力してください")
        else:
            explain_inst = "翻訳後に、難しかった表現や翻訳上の工夫を簡潔に説明してください。" if explain else "翻訳文のみ出力してください。"
            prompt = f"""あなたはプロの翻訳者です。以下の文章を翻訳してください。

【原文】
{text}

翻訳元: {src_lang}
翻訳先: {tgt_lang}
スタイル: {trans_style}
{explain_inst}

文化的ニュアンスや慣用表現にも配慮した、自然な翻訳をしてください。"""

            show_result("翻訳結果", generate(prompt), "translation.txt")

# ============================================================
# 8. アイデア出し
# ============================================================
elif tool == TOOLS[7]:
    st.caption("テーマを入力するとアイデアをブレインストーミングします")

    theme = st.text_input("💡 テーマ・課題", placeholder="例: 副業のアイデア、ブログ記事のネタ、新商品のキャッチコピー", key="idea_theme")
    c1, c2 = st.columns(2)
    with c1:
        idea_count = st.slider("アイデアの数", 5, 20, 10)
        idea_format = st.selectbox("出力形式", ["箇条書き", "箇条書き＋概要説明", "マインドマップ形式（テキスト）"])
    with c2:
        context = st.text_area("背景・制約（任意）", height=100, placeholder="例: 予算は少ない、初心者向け、SNS での拡散を狙いたい")

    if st.button("💡 アイデアを出す", type="primary", use_container_width=True):
        if not theme:
            st.warning("テーマを入力してください")
        else:
            prompt = f"""あなたはクリエイティブなブレインストーミングの専門家です。以下のテーマについて、{idea_count}個のアイデアを出してください。

テーマ・課題: {theme}
背景・制約: {context or 'なし'}
出力形式: {idea_format}

既成概念にとらわれず、実用的なものから斬新なものまで幅広く提案してください。"""

            show_result("生成されたアイデア", generate(prompt), "ideas.txt")
