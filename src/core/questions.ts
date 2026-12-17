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
  'antonym', 'category', 'math', 'slang'
];

/**
 * 第 25 关起在综合挑战里穿插时态题：约每 5 题出现 1 道。
 * 第 23–24 关保持原混合池，不提前出现时态题。
 */
export const TENSE_START_LEVEL = 25;
const TENSE_PICK_CHANCE = 0.2;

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
