import { BANK, type Question } from './questions';
import type { Progress } from './store';

/**
 * 错题本 + 间隔重复（Leitner 简化版）。
 *
 * 规则：
 * - 答错的题进错题本，stage 0，1 天后到期；
 * - 到期后在战斗中再次出现，答对则升 stage（1 天 → 3 天 → 7 天）；
 * - 到 stage 3 记为「已掌握」，只保留少量复习痕迹，再答错立刻降回 stage 0；
 * - 未到期不会重复出现，避免无效刷题。
 *
 * 所有数据都在 Progress 里（本机 localStorage），与关卡进度同生命周期。
 */

export const DAY_MS = 24 * 60 * 60 * 1000;
/** 各 stage 到期间隔（天）：stage 0 = 1 天，1 = 3 天，2 = 7 天。 */
export const REVIEW_INTERVALS = [1, 3, 7];
/** stage 达到该值即「已掌握」。 */
export const MASTER_STAGE = REVIEW_INTERVALS.length;
/** 已掌握条目再复习的长间隔（天），用于偶尔抽查而不是完全消失。 */
export const MASTER_CHECK_DAYS = 30;
/** 存储上限，防止长期堆积。 */
export const MAX_REVIEW_ENTRIES = 80;
export const MASTERED_KEEP = 20;

export interface ReviewEntry {
  id: string;
  stage: number;
  wrongCount: number;
  correctCount: number;
  lastWrongAt: number;
  dueAt: number;
}

export interface DailyStat {
  answered: number;
  correct: number;
  review: number;
  /** 今天读通短文的篇数（老存档没有该字段，取用时按 0 处理） */
  read?: number;
}

/** 题目 id → 题目本体，错题本只存 id，出题时回查题库。 */
const questionIndex = new Map<string, Question>();
for (const list of Object.values(BANK)) {
  for (const question of list) questionIndex.set(question.id, question);
}

export function findBankQuestion(id: string): Question | undefined {
  return questionIndex.get(id);
}

function ensureReview(progress: Progress): ReviewEntry[] {
  if (!Array.isArray(progress.review)) progress.review = [];
  // 题库改版后可能残留已删除的题目，清掉以免复习时查不到题
  progress.review = progress.review.filter((entry) => entry && typeof entry.id === 'string' && questionIndex.has(entry.id));
  return progress.review;
}

function ensureDaily(progress: Progress): Record<string, DailyStat> {
  if (!progress.daily || typeof progress.daily !== 'object') progress.daily = {};
  return progress.daily;
}

/** 只保留有限条目：先淘汰「已掌握」里最久没碰的，再淘汰到期时间最远的在练条目。 */
function trimReview(progress: Progress): void {
  const list = progress.review;
  if (list.length <= MAX_REVIEW_ENTRIES) return;
  const mastered = list.filter((e) => e.stage >= MASTER_STAGE).sort((a, b) => a.dueAt - b.dueAt);
  const drop = new Set<string>();
  for (const entry of mastered) {
    if (list.length - drop.size <= MAX_REVIEW_ENTRIES) break;
    drop.add(entry.id);
  }
  if (list.length - drop.size > MAX_REVIEW_ENTRIES) {
    const learning = list.filter((e) => e.stage < MASTER_STAGE).sort((a, b) => b.dueAt - a.dueAt);
    for (const entry of learning) {
      if (list.length - drop.size <= MAX_REVIEW_ENTRIES) break;
      drop.add(entry.id);
    }
  }
  progress.review = list.filter((e) => !drop.has(e.id));
  // 已掌握条目另有软上限，避免「已掌握」列表无限膨胀
  const stillMastered = progress.review.filter((e) => e.stage >= MASTER_STAGE);
  if (stillMastered.length > MASTERED_KEEP) {
    const keep = new Set(stillMastered.sort((a, b) => b.dueAt - a.dueAt).slice(0, MASTERED_KEEP).map((e) => e.id));
    progress.review = progress.review.filter((e) => e.stage < MASTER_STAGE || keep.has(e.id));
  }
}

/** 答错：进/回 stage 0，1 天后再见。 */
export function recordWrong(progress: Progress, question: Question, now = Date.now()): void {
  const list = ensureReview(progress);
  const existing = list.find((entry) => entry.id === question.id);
  if (existing) {
    existing.stage = 0;
    existing.wrongCount += 1;
    existing.lastWrongAt = now;
    existing.dueAt = now + REVIEW_INTERVALS[0] * DAY_MS;
  } else {
    list.push({
      id: question.id,
      stage: 0,
      wrongCount: 1,
      correctCount: 0,
      lastWrongAt: now,
      dueAt: now + REVIEW_INTERVALS[0] * DAY_MS
    });
  }
  trimReview(progress);
}

/**
 * 答对：只有已经在错题本里的题才推进间隔（新题答对不进错题本）。
 * 返回是否真的推进了，界面可据此提示「复习成功」。
 */
export function recordReviewCorrect(progress: Progress, question: Question, now = Date.now()): boolean {
  const list = ensureReview(progress);
  const entry = list.find((item) => item.id === question.id);
  if (!entry) return false;
  entry.correctCount += 1;
  entry.stage = Math.min(MASTER_STAGE, entry.stage + 1);
  entry.dueAt = entry.stage >= MASTER_STAGE
    ? now + MASTER_CHECK_DAYS * DAY_MS
    : now + REVIEW_INTERVALS[entry.stage] * DAY_MS;
  trimReview(progress);
  return true;
}

/** 已到期、应当再次出现的错题（按最久未复习排前）。 */
export function reviewDue(progress: Progress, now = Date.now()): ReviewEntry[] {
  return ensureReview(progress)
    .filter((entry) => entry.stage < MASTER_STAGE && entry.dueAt <= now)
    .sort((a, b) => a.dueAt - b.dueAt);
}

/** 还在练习中、尚未到期的错题。 */
export function reviewLearning(progress: Progress, now = Date.now()): ReviewEntry[] {
  return ensureReview(progress)
    .filter((entry) => entry.stage < MASTER_STAGE && entry.dueAt > now)
    .sort((a, b) => a.dueAt - b.dueAt);
}

export function reviewMastered(progress: Progress): ReviewEntry[] {
  return ensureReview(progress)
    .filter((entry) => entry.stage >= MASTER_STAGE)
    .sort((a, b) => b.lastWrongAt - a.lastWrongAt);
}

export interface ReviewStats {
  due: number;
  learning: number;
  mastered: number;
  totalWrongAnswers: number;
}

export function reviewStats(progress: Progress, now = Date.now()): ReviewStats {
  const list = ensureReview(progress);
  return {
    due: reviewDue(progress, now).length,
    learning: reviewLearning(progress, now).length,
    mastered: reviewMastered(progress).length,
    totalWrongAnswers: list.reduce((sum, entry) => sum + entry.wrongCount, 0)
  };
}

/** 到期错题里挑一道回炉；没有可用的返回 null。 */
export function pickReviewQuestion(progress: Progress, now = Date.now(), excludeId?: string): Question | null {
  const due = reviewDue(progress, now);
  for (const entry of due) {
    if (entry.id === excludeId) continue;
    const question = questionIndex.get(entry.id);
    if (question) return question;
  }
  return null;
}

/**
 * 战斗中插入复习题的概率：错题越多越优先复习，但始终保留一定比例新题，
 * 否则玩家会觉得「又在考我同一批」。
 */
export function reviewInjectionChance(dueCount: number): number {
  if (dueCount <= 0) return 0;
  if (dueCount <= 2) return 0.45;
  if (dueCount <= 5) return 0.6;
  return 0.75;
}

/** 本地日期键（按设备时区，孩子过夜算新的一天）。 */
export function dayKey(now = Date.now()): string {
  const d = new Date(now);
  const m = `${d.getMonth() + 1}`.padStart(2, '0');
  const day = `${d.getDate()}`.padStart(2, '0');
  return `${d.getFullYear()}-${m}-${day}`;
}

export function recordDailyAnswer(
  progress: Progress,
  result: { correct: boolean; review: boolean },
  now = Date.now()
): DailyStat {
  const daily = ensureDaily(progress);
  const key = dayKey(now);
  const stat = daily[key] ?? { answered: 0, correct: 0, review: 0 };
  stat.answered += 1;
  if (result.correct) stat.correct += 1;
  if (result.review) stat.review += 1;
  daily[key] = stat;
  return stat;
}

export function todayStat(progress: Progress, now = Date.now()): DailyStat {
  const daily = ensureDaily(progress);
  return daily[dayKey(now)] ?? { answered: 0, correct: 0, review: 0 };
}

/** 读通一篇短文后调用：今天 read +1（每日任务的「读 1 篇」据此派生）。 */
export function recordDailyRead(progress: Progress, now = Date.now()): void {
  const daily = ensureDaily(progress);
  const key = dayKey(now);
  const stat = daily[key] ?? { answered: 0, correct: 0, review: 0 };
  stat.read = (stat.read ?? 0) + 1;
  daily[key] = stat;
}

/** 连续打卡天数：今天有作答从今天往前数；今天还没答则从昨天往前数。 */
export function streakDays(progress: Progress, now = Date.now()): number {
  const daily = ensureDaily(progress);
  const active = (key: string) => (daily[key]?.answered ?? 0) > 0;
  let cursor = now;
  if (!active(dayKey(cursor))) cursor -= DAY_MS;
  if (!active(dayKey(cursor))) return 0;
  let streak = 0;
  while (active(dayKey(cursor))) {
    streak += 1;
    cursor -= DAY_MS;
    if (streak > 3650) break;
  }
  return streak;
}

export function daysLearnedTotal(progress: Progress): number {
  const daily = ensureDaily(progress);
  return Object.values(daily).filter((stat) => stat.answered > 0).length;
}

/** 最近 n 天的打卡序列（含今天），用于日历点阵。 */
export function recentDays(progress: Progress, n = 14, now = Date.now()): Array<{ key: string; stat: DailyStat }> {
  const daily = ensureDaily(progress);
  const out: Array<{ key: string; stat: DailyStat }> = [];
  for (let i = n - 1; i >= 0; i--) {
    const key = dayKey(now - i * DAY_MS);
    out.push({ key, stat: daily[key] ?? { answered: 0, correct: 0, review: 0 } });
  }
  return out;
}

/** 清空错题本（家长「重新开始」用）。 */
export function clearReview(progress: Progress): void {
  progress.review = [];
}
