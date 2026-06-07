const APP_URL = 'http://localhost:8501';
const MAX_TEXT_LENGTH = 3000;

const TOOL_LABELS = {
  'summary':   '📋 要約する',
  'translate': '🌐 翻訳する',
  'proofread': '✏️ 校正・改善する',
  'sns':       '📱 SNS 投稿文に変換',
  'blog':      '📝 ブログ記事のネタにする',
  'email':     '📧 メール返信文を作成',
  'title':     '🏷️ タイトル・見出しを生成',
  'idea':      '💡 アイデア出しのテーマにする',
};

chrome.runtime.onInstalled.addListener(() => {
  chrome.contextMenus.create({
    id: 'ai-writing-root',
    title: '✍️ AI ライティングツールで処理',
    contexts: ['selection'],
  });

  Object.entries(TOOL_LABELS).forEach(([id, title]) => {
    chrome.contextMenus.create({
      id,
      parentId: 'ai-writing-root',
      title,
      contexts: ['selection'],
    });
  });
});

chrome.contextMenus.onClicked.addListener((info) => {
  if (!(info.menuItemId in TOOL_LABELS)) return;

  let text = info.selectionText || '';
  if (text.length > MAX_TEXT_LENGTH) {
    text = text.substring(0, MAX_TEXT_LENGTH);
  }

  const url = `${APP_URL}/?tool=${info.menuItemId}&text=${encodeURIComponent(text)}`;
  chrome.tabs.create({ url });
});
