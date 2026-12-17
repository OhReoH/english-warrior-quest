/**
 * 百宝箱数据与词汇量测试逻辑。
 * 数据在 toolbox.json：词汇分级表、单位对照、数字读法、不规则动词、常用口语。
 * 词汇量测试采用「阶梯抽样」：从低到高每级抽 5 词，答对 ≥4 进下一级；
 * 估算值 = 通过级数 × 每级词数 + 当前级答对数按比例折算，只作参考不作证书。
 */
import toolboxData from './toolbox.json';

export interface VocabLevel {
  name: string;
  words: [string, string][];
}

export interface UnitGroup {
  group: string;
  rows: [string, string, string][];
}

export const VOCAB_LEVELS = toolboxData.vocabLevels as VocabLevel[];
export const UNIT_GROUPS = toolboxData.units as UnitGroup[];
export const NUMBER_TABLE = toolboxData.numbers as [string, string][];
export const NUMBER_TIPS = toolboxData.numberTips as string[];
export const IRREGULAR_VERBS = toolboxData.verbs as [string, string, string, string][];
export const ORAL_PHRASES = toolboxData.phrases as [string, string, string][];

/** 每级抽样的题目数 */
export const VOCAB_QUESTIONS_PER_LEVEL = 5;
/** 进入下一级所需的最少答对数 */
export const VOCAB_PASS_MIN = 4;

export interface VocabQuestion {
  word: string;
  zh: string;
  options: string[];
  answer: number;
  levelIndex: number;
}

function shuffle<T>(list: readonly T[]): T[] {
  const arr = list.slice();
  for (let i = arr.length - 1; i > 0; i--) {
    const j = Math.floor(Math.random() * (i + 1));
    [arr[i], arr[j]] = [arr[j], arr[i]];
  }
  return arr;
}

/** 为某一级生成 5 道题；干扰项优先取同级别其它词的中文，不足时跨级补。 */
export function buildLevelQuestions(levelIndex: number): VocabQuestion[] {
  const level = VOCAB_LEVELS[levelIndex];
  const others = VOCAB_LEVELS.flatMap((lv, i) => (i === levelIndex ? [] : lv.words.map((w) => w[1])));
  const picked = shuffle(level.words).slice(0, VOCAB_QUESTIONS_PER_LEVEL);
  return picked.map(([word, zh]) => {
    const distractors = shuffle([...new Set(level.words.map((w) => w[1]).filter((z) => z !== zh))])
      .slice(0, 3);
    if (distractors.length < 3) {
      distractors.push(...shuffle(others).slice(0, 3 - distractors.length));
    }
    const options = shuffle([zh, ...distractors]);
    return { word, zh, options, answer: options.indexOf(zh), levelIndex };
  });
}

export interface VocabEstimate {
  /** 完全通过的级数 */
  passedLevels: number;
  /** 当前（未通过）级的答对数 */
  currentLevelCorrect: number;
  /** 估算词汇量（参考值） */
  estimate: number;
  /** 结论文案 */
  verdict: string;
}

/** 每级约有 20 词入库，估算按级均摊。 */
export function estimateVocab(passedLevels: number, currentLevelCorrect: number): VocabEstimate {
  const perLevel = VOCAB_LEVELS[0].words.length;
  const estimate = passedLevels * perLevel + Math.round((currentLevelCorrect / VOCAB_QUESTIONS_PER_LEVEL) * perLevel);
  const verdict = estimate >= perLevel * VOCAB_LEVELS.length
    ? `太棒了！你已通关全部 ${VOCAB_LEVELS.length} 级词汇，超过 ${estimate} 词的词汇量。`
    : estimate >= perLevel * 3
      ? '你的词汇量不错，继续保持每天阅读！'
      : '基础词汇已经站稳，多读短文能更快扩充词汇。';
  return { passedLevels, currentLevelCorrect, estimate, verdict };
}
