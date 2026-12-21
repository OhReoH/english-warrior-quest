/**
 * 题型能力雷达图：把题库的 14 类题型聚合为 6 个能力维度。
 * 数据来自 progress.typeStats（每次答题时写入），不新增独立存储。
 * 老存档没有 typeStats 时全部维度为 0，界面给出空态提示。
 */
import { BANK } from './questions';
import type { Progress } from './store';

export interface AbilityStat {
  key: string;
  name: string;
  /** 该维度累计作答数 */
  answered: number;
  /** 该维度累计答对数 */
  correct: number;
  /** 答对率（0–100），未作答时为 0 */
  accuracy: number;
}

export interface AbilityDimension {
  key: string;
  name: string;
  /** 归到本维度的题型 key */
  types: string[];
}

/** 6 维能力：覆盖题库全部题型，每类题型只归一处。 */
export const ABILITY_DIMENSIONS: AbilityDimension[] = [
  { key: 'letters', name: '字母拼读', types: ['vowel', 'phonics'] },
  { key: 'words', name: '单词拼写', types: ['spelling'] },
  { key: 'listening', name: '听力理解', types: ['listenLetter', 'listenWord', 'listenSentence'] },
  { key: 'vocabulary', name: '词汇理解', types: ['translate', 'antonym', 'synonym', 'category', 'slang'] },
  { key: 'grammar', name: '语法时态', types: ['sentence', 'tense'] },
  { key: 'logic', name: '趣味数学', types: ['math'] }
];

/** 题型 key → 维度 key 的反查表。 */
const TYPE_TO_DIMENSION = new Map<string, string>();
for (const dim of ABILITY_DIMENSIONS) {
  for (const type of dim.types) TYPE_TO_DIMENSION.set(type, dim.key);
}

/** 题目 id → 题型 key 的反查表（题库改版后自动跟随）。 */
const QUESTION_TO_TYPE = new Map<string, string>();
for (const [type, list] of Object.entries(BANK)) {
  for (const question of list) QUESTION_TO_TYPE.set(question.id, type);
}

/** 答题时写入题型统计。题目不在题库里（老存档/已删除题）时静默忽略。 */
export function recordTypeAnswer(progress: Progress, questionId: string, correct: boolean): void {
  const type = QUESTION_TO_TYPE.get(questionId);
  if (!type) return;
  if (!progress.typeStats || typeof progress.typeStats !== 'object' || Array.isArray(progress.typeStats)) {
    progress.typeStats = {};
  }
  const stat = progress.typeStats[type] ?? { answered: 0, correct: 0 };
  stat.answered += 1;
  if (correct) stat.correct += 1;
  progress.typeStats[type] = stat;
}

/** 派生 6 维能力统计；未作答的维度 accuracy 为 0。 */
export function abilityStats(progress: Progress): AbilityStat[] {
  const stats = progress.typeStats ?? {};
  return ABILITY_DIMENSIONS.map((dim) => {
    let answered = 0;
    let correct = 0;
    for (const type of dim.types) {
      const stat = stats[type];
      if (!stat) continue;
      answered += stat.answered;
      correct += stat.correct;
    }
    return {
      key: dim.key,
      name: dim.name,
      answered,
      correct,
      accuracy: answered ? Math.round(correct / answered * 100) : 0
    };
  });
}

/** 是否积累了足够数据画雷达图（至少一维有 3 次以上作答）。 */
export function hasAbilityData(progress: Progress): boolean {
  return abilityStats(progress).some((dim) => dim.answered >= 3);
}
