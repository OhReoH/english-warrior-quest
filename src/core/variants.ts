/**
 * 错题举一反三：同一个知识点（英文词或中文义）换一种题型再练。
 *
 * 例如答错「"big" 的反义词是？」，变式题会命中「"big" 的近义词是？」
 * 以及以 big 为答案的相关题。关键词从题面派生（复用生词本的 deriveWord），
 * 并补上拼写题/拼读题的答案词，建立「知识点 → 题目」倒排索引。
 *
 * 变式题只在同一批词类题型之间匹配（翻译/反义/近义/拼写/拼读/听词/归类/连词成句），
 * 不把元音、数学、俚语混进来，避免「举一反三」变成无关题。
 */
import { BANK, type Question } from './questions';
import { deriveWord } from './wordbook';

const CJK = /[\u3400-\u9fff]/;
/** 允许参与变式匹配的题型（词类题） */
const VARIANT_TYPES = new Set([
  'translate', 'antonym', 'synonym', 'spelling', 'phonics', 'listenWord', 'category', 'sentence'
]);

/** 泛词，不作为知识点键（太短或跨题通用）。 */
const STOP_KEYS = new Set(['a', 'an', 'the', 'is', 'are', 'am', 'to', 'of', 'in', 'on', 'at']);

function quotedTokens(prompt: string): string[] {
  const out: string[] = [];
  const re = /["“”『「]([^"“”』」]+)["“”』」]/g;
  let m: RegExpExecArray | null;
  while ((m = re.exec(prompt)) !== null) out.push(m[1].trim());
  return out;
}

/** 从一道题提取知识点键（英文词小写 + 中文义）。 */
export function extractKeywords(question: Question): string[] {
  const keys = new Set<string>();
  const answerText = question.options[question.answer] ?? '';
  const derived = deriveWord(question);
  if (derived) {
    keys.add(derived.en.trim().toLowerCase());
    keys.add(derived.zh.trim());
  }
  for (const token of quotedTokens(question.prompt)) {
    if (/^[a-zA-Z][a-zA-Z '-]*$/.test(token) && token.length >= 2) keys.add(token.toLowerCase());
    else if (CJK.test(token)) keys.add(token);
  }
  // 拼写题：c _ t （猫）→ 拼回 cat，并取中文提示
  const spelling = question.prompt.match(/^([a-zA-Z])\s*_\s*([a-zA-Z])\s*（(.+?)）/);
  if (spelling) {
    keys.add(`${spelling[1]}${answerText}${spelling[2]}`.toLowerCase());
    keys.add(spelling[3].trim());
  }
  // 拼读题：r-e-d 拼起来 → 答案是 red
  if (/拼起来是哪个单词/.test(question.prompt)) keys.add(answerText.trim().toLowerCase());
  // 正确选项若是英文词，也作为知识点
  if (/^[a-zA-Z][a-zA-Z '-]*$/.test(answerText) && answerText.length >= 2) {
    keys.add(answerText.trim().toLowerCase());
  }
  return [...keys].filter((k) => k.length >= 2 && !STOP_KEYS.has(k));
}

interface IndexedQuestion {
  question: Question;
  type: string;
  keys: Set<string>;
}

/** 题型 → 题目，以及 知识点键 → 题目列表。模块加载时构建一次。 */
const byId = new Map<string, IndexedQuestion>();
const byKey = new Map<string, IndexedQuestion[]>();

for (const [type, list] of Object.entries(BANK)) {
  if (!VARIANT_TYPES.has(type)) continue;
  for (const question of list) {
    const keys = new Set(extractKeywords(question));
    if (!keys.size) continue;
    const indexed: IndexedQuestion = { question, type, keys };
    byId.set(question.id, indexed);
    for (const key of keys) {
      const bucket = byKey.get(key) ?? [];
      bucket.push(indexed);
      byKey.set(key, bucket);
    }
  }
}

/** 找同知识点的变式题：与源题共享关键词、题型不同、id 不同。按共享键数排序。 */
export function findVariants(source: Question, limit = 3): Question[] {
  const sourceKeys = new Set(extractKeywords(source));
  if (!sourceKeys.size) return [];
  const scored = new Map<string, { question: Question; score: number }>();
  for (const key of sourceKeys) {
    for (const candidate of byKey.get(key) ?? []) {
      if (candidate.question.id === source.id) continue;
      if (candidate.type === byId.get(source.id)?.type) continue;
      const prev = scored.get(candidate.question.id);
      scored.set(candidate.question.id, {
        question: candidate.question,
        score: (prev?.score ?? 0) + 1
      });
    }
  }
  return [...scored.values()]
    .sort((a, b) => b.score - a.score)
    .slice(0, limit)
    .map((entry) => entry.question);
}

/** 仅供测试/自检：索引覆盖的题目数。 */
export function variantIndexSize(): number {
  return byId.size;
}
