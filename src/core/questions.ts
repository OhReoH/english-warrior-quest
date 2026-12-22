import bankData from './questions.json';
import type { StageKey } from './data';

export interface Question {
  id: string;
  prompt: string;
  hint: string;
  options: string[];
  answer: number;
  type?: 'audio';
  audio?: string;
}

export const BANK = bankData as unknown as Record<string, Question[]>;

export const MIXED_KEYS: StageKey[] = [
  'vowel', 'listenLetter', 'spelling', 'listenWord',
  'translate', 'sentence', 'listenSentence',
  'antonym', 'synonym', 'category', 'math', 'slang', 'phonics'
];

/**
 * 第 25 关起在综合挑战里穿插时态题：约每 5 题出现 1 道。
 * 第 23–24 关保持原混合池，不提前出现时态题。
 * 自然拼读（phonics）作为混合池的普通成员：综合挑战本身从第 23 关开始，
 * 所以拼读题也恰好从第 23 关起出现，不再额外注入，避免同一题型占比过高。
 */
export const TENSE_START_LEVEL = 25;
const TENSE_PICK_CHANCE = 0.2;

/** 拼读题进入题库轮换的最低关卡（= 综合挑战起始关）。 */
export const PHONICS_START_LEVEL = 23;

/** 按关卡决定本次抽题的题型：25 关起综合池有机会命中时态题。 */
export function stageKeyForPick(stageKey: StageKey | string, level?: number): StageKey | string {
  if (stageKey === 'mixed' && level !== undefined && level >= TENSE_START_LEVEL
      && Math.random() < TENSE_PICK_CHANCE) {
    return 'tense';
  }
  return stageKey;
}

export function shuffle<T>(list: readonly T[]): T[] {
  const arr = list.slice();
  for (let i = arr.length - 1; i > 0; i--) {
    const j = Math.floor(Math.random() * (i + 1));
    const tmp = arr[i];
    arr[i] = arr[j];
    arr[j] = tmp;
  }
  return arr;
}

export function getQuestion(stageKey: StageKey | string, excludeId?: string): Question {
  const key = stageKey === 'mixed'
    ? MIXED_KEYS[Math.floor(Math.random() * MIXED_KEYS.length)]
    : stageKey;
  const pool = shuffle(BANK[key] ?? BANK.vowel);
  return pool.find((question) => question.id !== excludeId) ?? pool[0];
}

/** 自适应抽题的最小样本量：不足时权重恒为 1，避免偶然波动带偏抽题。 */
export const ADAPTIVE_MIN_SAMPLES = 5;

export interface TypeStatLike {
  answered: number;
  correct: number;
}

/**
 * 自适应权重：把题型统计换成抽题权重。
 * 样本 < 5 → 1；答对率 < 40% → 2；< 60% → 1.5；其余 → 1。
 * 孩子把薄弱项练上来后权重自动回落到 1。
 */
export function adaptiveWeight(stat?: TypeStatLike): number {
  if (!stat || stat.answered < ADAPTIVE_MIN_SAMPLES) return 1;
  const accuracy = stat.correct / stat.answered;
  if (accuracy < 0.4) return 2;
  if (accuracy < 0.6) return 1.5;
  return 1;
}

/**
 * 综合池加权抽题型：按 adaptiveWeight 轮盘抽取。
 * 无统计或全员权重 1 时与均匀随机行为一致。
 */
export function pickMixedKey(
  typeStats?: Record<string, TypeStatLike>,
  rand: () => number = Math.random
): string {
  if (!typeStats || typeof typeStats !== 'object') {
    return MIXED_KEYS[Math.floor(rand() * MIXED_KEYS.length)];
  }
  const weights = MIXED_KEYS.map((key) => adaptiveWeight(typeStats[key]));
  const total = weights.reduce((sum, w) => sum + w, 0);
  if (total <= 0) return MIXED_KEYS[Math.floor(rand() * MIXED_KEYS.length)];
  let roll = rand() * total;
  for (let i = 0; i < MIXED_KEYS.length; i++) {
    roll -= weights[i];
    if (roll <= 0) return MIXED_KEYS[i];
  }
  return MIXED_KEYS[MIXED_KEYS.length - 1];
}

/** 自适应抽题：综合池按薄弱度加权选题型，单题型关卡照旧直抽。 */
export function getAdaptiveQuestion(
  stageKey: StageKey | string,
  excludeId: string | undefined,
  typeStats?: Record<string, TypeStatLike>,
  rand: () => number = Math.random
): Question {
  if (stageKey !== 'mixed') return getQuestion(stageKey, excludeId);
  const key = pickMixedKey(typeStats, rand);
  const pool = shuffle(BANK[key] ?? BANK.vowel);
  return pool.find((question) => question.id !== excludeId) ?? pool[0];
}


export function getAllAudioPaths(): string[] {
  const paths: string[] = [];
  for (const list of Object.values(BANK)) {
    for (const question of list) {
      if (question.type === 'audio' && question.audio && !paths.includes(question.audio)) {
        paths.push(question.audio);
      }
    }
  }
  return paths;
}

export function questionCount(): number {
  return Object.values(BANK).reduce((total, list) => total + list.length, 0);
}

const questionById = new Map<string, Question>();
for (const list of Object.values(BANK)) {
  for (const question of list) questionById.set(question.id, question);
}

/** 按题号回查题目（变式题队列、复习回炉用）；找不到返回 undefined。 */
export function findQuestionById(id: string): Question | undefined {
  return questionById.get(id);
}
