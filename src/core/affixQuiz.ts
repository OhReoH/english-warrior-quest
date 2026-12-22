/**
 * 词缀进阶练习：把百宝箱的「词根词缀卡」从查询工具变成可练习的题。
 * 题目从 AFFIXES 的例词派生，共 12 缀 × 5 题 = 60 道，三种题型轮换：
 *  1) 补全词缀：___happy（不、相反）→ un；
 *  2) 词缀含义：un- 表示什么意思 → 不、相反；
 *  3) 例词归属：careful 用的后缀是？ → -ful。
 * 纯函数 + 确定性题序（同一次构建内稳定），可单测。
 */
import { AFFIXES } from './toolbox';

export interface AffixQuizQuestion {
  id: string;
  prompt: string;
  options: string[];
  answer: number;
  /** 关联词缀，用于答错时展示讲解 */
  affix: string;
}

const AFFIX_ROOT = (affix: string): string => affix.replace(/^-|-$/g, '');

/** 例词是否真的含该词缀（避免派生出错误题目）。 */
function exampleHasAffix(word: string, affix: string): boolean {
  const root = AFFIX_ROOT(affix).toLowerCase();
  const w = word.toLowerCase();
  return affix.startsWith('-') ? w.endsWith(root) : w.startsWith(root);
}

function shuffle<T>(list: readonly T[], rand: () => number = Math.random): T[] {
  const arr = list.slice();
  for (let i = arr.length - 1; i > 0; i--) {
    const j = Math.floor(rand() * (i + 1));
    [arr[i], arr[j]] = [arr[j], arr[i]];
  }
  return arr;
}

/** 干扰项：从其他词缀里挑 3 个同类（前缀配前缀，后缀配后缀），含义互不重复。 */
function distractors(affix: string, excludeMeanings: string[] = []): string[] {
  const wantType = affix.startsWith('-') ? '后缀' : '前缀';
  const pool = shuffle(AFFIXES.filter((a) => a.affix !== affix && a.type === wantType));
  const picked: string[] = [];
  for (const candidate of pool) {
    if (excludeMeanings.includes(candidate.meaning)) continue;
    picked.push(candidate.affix);
    if (picked.length === 3) break;
  }
  // 同类不足时（理论不会发生，12 缀各 5/7 个）从全部词缀兜底
  if (picked.length < 3) {
    for (const candidate of pool) {
      if (!picked.includes(candidate.affix)) picked.push(candidate.affix);
      if (picked.length === 3) break;
    }
  }
  return picked;
}

/** 生成全部 60 道词缀练习题（12 缀 × 5 题）。 */
export function buildAffixQuiz(rand: () => number = Math.random): AffixQuizQuestion[] {
  const questions: AffixQuizQuestion[] = [];
  for (const card of AFFIXES) {
    const examples = card.examples.filter(([word]) => exampleHasAffix(word, card.affix));
    const fills = examples.slice(0, 3);
    fills.forEach(([word, zh], i) => {
      // 题型 1：补全词缀（前 3 例词轮一题）
      const root = AFFIX_ROOT(card.affix);
      const blank = card.affix.startsWith('-') ? `${word.slice(0, word.length - root.length)}___` : `___${word.slice(root.length)}`;
      const options = shuffle([card.affix, ...distractors(card.affix)], rand);
      questions.push({
        id: `af-${card.affix}-f${i}`,
        prompt: `${blank}（${zh}）缺的词缀是？`,
        options,
        answer: options.indexOf(card.affix),
        affix: card.affix
      });
    });
    // 题型 2：词缀含义（干扰项含义互不重复，不足时从全部词缀补）
    {
      const others = distractors(card.affix)
        .map((a) => AFFIXES.find((x) => x.affix === a)!.meaning);
      const uniqueMeanings = [...new Set(others)].filter((m) => m !== card.meaning);
      if (uniqueMeanings.length < 3) {
        for (const candidate of shuffle(AFFIXES)) {
          if (candidate.meaning === card.meaning || uniqueMeanings.includes(candidate.meaning)) continue;
          uniqueMeanings.push(candidate.meaning);
          if (uniqueMeanings.length === 3) break;
        }
      }
      const options = shuffle([card.meaning, ...uniqueMeanings.slice(0, 3)], rand);
      questions.push({
        id: `af-${card.affix}-m`,
        prompt: `词缀 ${card.affix} 表示什么意思？`,
        options,
        answer: options.indexOf(card.meaning),
        affix: card.affix
      });
    }
    // 题型 3：例词归属（1 题/缀）
    {
      const [word, zh] = examples[0] ?? card.examples[0];
      const others = shuffle(AFFIXES.filter((a) => a.affix !== card.affix), rand).slice(0, 3).map((a) => a.affix);
      const options = shuffle([card.affix, ...others], rand);
      questions.push({
        id: `af-${card.affix}-w`,
        prompt: `${word}（${zh}）用的是哪个词缀？`,
        options,
        answer: options.indexOf(card.affix),
        affix: card.affix
      });
    }
  }
  return questions;
}

/** 单题总数（单测与界面共用）。 */
export function affixQuizCount(): number {
  return AFFIXES.length * 5;
}
