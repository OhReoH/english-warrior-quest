/**
 * 生词本：战斗中答错的题，若能从题面派生出「英文词 + 中文意思」，自动收进生词本。
 *
 * 派生规则（按题库的题面格式）：
 * - 俚语题：`It's raining cats and dogs. 是什么意思？` → en = 英文部分，zh = 正确选项（中文）；
 * - 中译英题：`"苹果" 的英文是？` → zh = 引号里的中文，en = 正确选项（英文）；
 * - 反义词等英文选项题：引号里的英文词入本，中文意思查内置词表（主题词表 + 阅读生词表），查不到不收。
 *
 * 数据存在 Progress.wordBook（按档案隔离），en 小写去重，上限 MAX_WORDS。
 */
import type { Question } from './questions';
import type { Progress, WordEntry } from './store';
import toolboxData from './toolbox.json';
import readingsData from './readings.json';

export const MAX_WORDS = 200;

const CJK = /[\u3400-\u9fff]/;

/** 内置中英词表：百宝箱主题词 + 阅读短文生词，用于给英文选项配中文意思。 */
const glossary = new Map<string, string>();
for (const [en, zh] of Object.entries((toolboxData.themeGlossary ?? {}) as Record<string, string>)) {
  glossary.set(en.toLowerCase(), zh);
}
for (const article of readingsData as Array<{ words: Array<{ en: string; zh: string }> }>) {
  for (const word of article.words ?? []) glossary.set(word.en.toLowerCase(), word.zh);
}

function quotedTokens(prompt: string): string[] {
  const out: string[] = [];
  const re = /["“”『「]([^"“”』」]+)["“”』」]/g;
  let m: RegExpExecArray | null;
  while ((m = re.exec(prompt)) !== null) out.push(m[1].trim());
  return out;
}

/** 从题面派生一个生词；无法可靠派生时返回 null。 */
export function deriveWord(question: Question): { en: string; zh: string } | null {
  const prompt = question.prompt;
  const answerText = question.options[question.answer] ?? '';
  const quotes = quotedTokens(prompt);

  // 俚语题：英文题面 + 「是什么意思」
  const slang = prompt.match(/^(.+?)\s*(?:是什么意思|什么意思)\s*[？?]/);
  if (slang && !CJK.test(slang[1]) && CJK.test(answerText)) {
    return { en: slang[1].trim().replace(/[.]$/, ''), zh: answerText.trim() };
  }

  const enQuote = quotes.find((token) => !CJK.test(token));
  const zhQuote = quotes.find((token) => CJK.test(token));

  // 中译英题：中文引号 + 英文正确选项
  if (zhQuote && !CJK.test(answerText)) {
    return { en: answerText.trim(), zh: zhQuote };
  }

  // 英文词题（反义词等）：引号里的英文词，中文从内置词表查
  if (enQuote) {
    const zh = glossary.get(enQuote.toLowerCase());
    if (zh) return { en: enQuote, zh };
  }

  // 纯英文题面（归类等）：正确选项若是英文词，查词表
  if (!CJK.test(prompt) && !CJK.test(answerText) && /^[a-zA-Z][a-zA-Z '-]*$/.test(answerText)) {
    const zh = glossary.get(answerText.toLowerCase());
    if (zh) return { en: answerText.trim(), zh };
  }
  return null;
}

/** 答错时调用：派生并收录，返回新收录的条目（已存在或无法派生则返回 null）。 */
export function collectWordFromQuestion(progress: Progress, question: Question, now = Date.now()): WordEntry | null {
  const derived = deriveWord(question);
  if (!derived) return null;
  return addWord(progress, derived.en, derived.zh, question.id, now);
}

/** 手动收录（阅读页/生词本内也可用）。已存在时不重复、不更新时间。 */
export function addWord(progress: Progress, en: string, zh: string, sourceId = '', now = Date.now()): WordEntry | null {
  const key = en.trim().toLowerCase();
  if (!key || !zh.trim()) return null;
  if (!Array.isArray(progress.wordBook)) progress.wordBook = [];
  if (progress.wordBook.some((entry) => entry.en.toLowerCase() === key)) return null;
  const entry: WordEntry = { en: en.trim(), zh: zh.trim(), addedAt: now, sourceId };
  progress.wordBook.push(entry);
  if (progress.wordBook.length > MAX_WORDS) {
    // 溢出时淘汰最早收录的
    progress.wordBook = progress.wordBook.slice(progress.wordBook.length - MAX_WORDS);
  }
  return entry;
}

export function removeWord(progress: Progress, en: string): void {
  const key = en.trim().toLowerCase();
  progress.wordBook = (progress.wordBook ?? []).filter((entry) => entry.en.toLowerCase() !== key);
}

export function clearWordBook(progress: Progress): void {
  progress.wordBook = [];
}

/** 按收录时间倒序返回。 */
export function listWords(progress: Progress): WordEntry[] {
  return [...(progress.wordBook ?? [])].sort((a, b) => b.addedAt - a.addedAt);
}

/* ---------- 生词间隔重复：答对升档，走完 1-3-7 天即毕业移出生词本 ---------- */

export const WORD_INTERVALS = [1, 3, 7];
export const WORD_MASTER_STAGE = WORD_INTERVALS.length;
const DAY_MS = 24 * 60 * 60 * 1000;

/** 到期可复习的生词（stage 缺省按 0、dueAt 缺省按收录时间即随时可复习）。 */
export function wordDue(progress: Progress, now = Date.now()): WordEntry[] {
  return (progress.wordBook ?? [])
    .filter((entry) => (entry.dueAt ?? entry.addedAt) <= now)
    .sort((a, b) => (a.dueAt ?? a.addedAt) - (b.dueAt ?? b.addedAt));
}

/** 快闪测试答对：升一档；毕业（走完 1-3-7 天）即移出生词本。返回是否毕业。 */
export function recordWordCorrect(progress: Progress, en: string, now = Date.now()): boolean {
  const entry = (progress.wordBook ?? []).find((w) => w.en.toLowerCase() === en.trim().toLowerCase());
  if (!entry) return false;
  entry.stage = Math.min(WORD_MASTER_STAGE, (entry.stage ?? 0) + 1);
  if (entry.stage >= WORD_MASTER_STAGE) {
    removeWord(progress, en);
    return true;
  }
  entry.dueAt = now + WORD_INTERVALS[entry.stage] * DAY_MS;
  return false;
}

/** 快闪测试答错：退回第一档，1 天后再见。 */
export function recordWordWrong(progress: Progress, en: string, now = Date.now()): void {
  const entry = (progress.wordBook ?? []).find((w) => w.en.toLowerCase() === en.trim().toLowerCase());
  if (!entry) return;
  entry.stage = 0;
  entry.dueAt = now + WORD_INTERVALS[0] * DAY_MS;
}
