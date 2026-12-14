import { describe, expect, it } from 'vitest';
import {
  DAY_MS,
  MASTER_CHECK_DAYS,
  MASTER_STAGE,
  MAX_REVIEW_ENTRIES,
  REVIEW_INTERVALS,
  clearReview,
  daysLearnedTotal,
  pickReviewQuestion,
  recentDays,
  recordDailyAnswer,
  recordReviewCorrect,
  recordWrong,
  reviewDue,
  reviewInjectionChance,
  reviewMastered,
  reviewStats,
  streakDays,
  todayStat
} from './review';
import { BANK } from './questions';
import { browserStorage, defaultProgress, loadProgress } from './store';

const T0 = Date.parse('2026-12-10T09:00:00+08:00');
const ALL_QUESTIONS = Object.values(BANK).flat();

/** 取第 n 道真实题（错题本按 id 回查题库，必须用真实 id）。 */
function q(n: number) {
  const question = ALL_QUESTIONS[n % ALL_QUESTIONS.length];
  if (!question) throw new Error(`题库里没有第 ${n} 题`);
  return question;
}

describe('错题本间隔重复', () => {
  it('答错进错题本：stage 0，1 天后到期，到期前不可复习', () => {
    const p = defaultProgress();
    const question = q(0);
    recordWrong(p, question, T0);
    expect(p.review).toHaveLength(1);
    const entry = p.review[0];
    expect(entry.id).toBe(question.id);
    expect(entry.stage).toBe(0);
    expect(entry.dueAt).toBe(T0 + DAY_MS);
    expect(reviewDue(p, T0)).toHaveLength(0);
    expect(reviewDue(p, T0 + DAY_MS)).toHaveLength(1);
  });

  it('同一题再答错不新增条目，只降回 stage 0 并累计错误次数', () => {
    const p = defaultProgress();
    const question = q(1);
    recordWrong(p, question, T0);
    recordWrong(p, question, T0 + 2 * DAY_MS);
    expect(p.review).toHaveLength(1);
    expect(p.review[0].wrongCount).toBe(2);
    expect(p.review[0].stage).toBe(0);
    expect(p.review[0].dueAt).toBe(T0 + 3 * DAY_MS);
  });

  it('间隔按 1 → 3 → 7 天推进，第三次答对记为已掌握', () => {
    const p = defaultProgress();
    const question = q(2);
    recordWrong(p, question, T0);
    // 依次在到期时答对：T0+1 → T0+4 → T0+11 → 掌握
    expect(reviewDue(p, T0 + DAY_MS)[0]?.stage).toBe(0);
    recordReviewCorrect(p, question, T0 + DAY_MS);
    expect(p.review[0].stage).toBe(1);
    expect(p.review[0].dueAt).toBe(T0 + 4 * DAY_MS);

    recordReviewCorrect(p, question, T0 + 4 * DAY_MS);
    expect(p.review[0].stage).toBe(2);
    expect(p.review[0].dueAt).toBe(T0 + 11 * DAY_MS);

    recordReviewCorrect(p, question, T0 + 11 * DAY_MS);
    expect(p.review[0].stage).toBe(MASTER_STAGE);
    expect(p.review[0].correctCount).toBe(3);
    // 已掌握：到期改为长间隔抽查，且不再算「到期错题」
    expect(p.review[0].dueAt).toBe(T0 + 11 * DAY_MS + MASTER_CHECK_DAYS * DAY_MS);
    expect(reviewDue(p, T0 + 12 * DAY_MS)).toHaveLength(0);
    expect(reviewMastered(p)).toHaveLength(1);
    expect(REVIEW_INTERVALS).toEqual([1, 3, 7]);
  });

  it('已掌握的题再答错立即降回 stage 0', () => {
    const p = defaultProgress();
    const question = q(3);
    recordWrong(p, question, T0);
    recordReviewCorrect(p, question, T0 + DAY_MS);
    recordReviewCorrect(p, question, T0 + 4 * DAY_MS);
    recordReviewCorrect(p, question, T0 + 11 * DAY_MS);
    expect(p.review[0].stage).toBe(MASTER_STAGE);
    recordWrong(p, question, T0 + 20 * DAY_MS);
    expect(p.review[0].stage).toBe(0);
    expect(p.review[0].dueAt).toBe(T0 + 21 * DAY_MS);
  });

  it('没答错过的题答对不进错题本', () => {
    const p = defaultProgress();
    expect(recordReviewCorrect(p, q(4), T0)).toBe(false);
    expect(p.review).toHaveLength(0);
  });

  it('复习抽题只取已到期的，并排除刚出过的题', () => {
    const p = defaultProgress();
    const a = q(5);
    const b = q(6);
    expect(a.id).not.toBe(b.id);
    recordWrong(p, a, T0);
    recordWrong(p, b, T0);
    expect(pickReviewQuestion(p, T0)).toBeNull();
    const picked = pickReviewQuestion(p, T0 + 1.5 * DAY_MS, a.id);
    expect(picked).not.toBeNull();
    expect(picked!.id).toBe(b.id);
  });

  it('条目数量有上限，超额时淘汰而不是无限增长', () => {
    const p = defaultProgress();
    for (let i = 0; i < MAX_REVIEW_ENTRIES + 30; i++) recordWrong(p, q(i), T0 + i * 1000);
    expect(p.review.length).toBeLessThanOrEqual(MAX_REVIEW_ENTRIES);
  });

  it('复习概率随到期错题数上升，无到期题时为 0', () => {
    expect(reviewInjectionChance(0)).toBe(0);
    expect(reviewInjectionChance(2)).toBeGreaterThan(0);
    expect(reviewInjectionChance(3)).toBeGreaterThan(reviewInjectionChance(1));
    expect(reviewInjectionChance(30)).toBeLessThanOrEqual(1);
  });

  it('统计口径：到期 / 在练 / 已掌握 / 累计错误次数', () => {
    const p = defaultProgress();
    recordWrong(p, q(7), T0);
    recordWrong(p, q(8), T0 + 5 * DAY_MS);
    recordReviewCorrect(p, q(7), T0 + DAY_MS);
    const stats = reviewStats(p, T0 + 6 * DAY_MS);
    expect(stats.totalWrongAnswers).toBe(2);
    expect(stats.mastered).toBe(0);
    expect(stats.due + stats.learning).toBe(2);
    // q(7) 已到期（T0+4），q(8) 还在练（T0+6 到期，故 T0+6 也算到期）
    expect(stats.due).toBe(2);
  });
});

describe('每日打卡', () => {
  it('按本地日期累计作答、答对与复习数量', () => {
    const p = defaultProgress();
    recordDailyAnswer(p, { correct: true, review: false }, T0);
    recordDailyAnswer(p, { correct: false, review: true }, T0 + 1000);
    const stat = todayStat(p, T0);
    expect(stat.answered).toBe(2);
    expect(stat.correct).toBe(1);
    expect(stat.review).toBe(1);
  });

  it('连续天数：当天还没作答时 grace 仍在（不算断），作答后照常中断', () => {
    const p = defaultProgress();
    for (let d = 0; d < 3; d++) recordDailyAnswer(p, { correct: true, review: false }, T0 + d * DAY_MS);
    expect(streakDays(p, T0 + 2 * DAY_MS)).toBe(3);
    // 第 4 天（T0+3）还没答：当天仍有补救机会，不把打卡展示成已断
    expect(streakDays(p, T0 + 3 * DAY_MS)).toBe(3);
    expect(daysLearnedTotal(p)).toBe(3);
    // 空掉一天后再答：连断，只算当天
    recordDailyAnswer(p, { correct: true, review: false }, T0 + 4 * DAY_MS);
    expect(streakDays(p, T0 + 4 * DAY_MS)).toBe(1);
    expect(daysLearnedTotal(p)).toBe(4);
  });

  it('今天还没答时，连续天数从昨天往前数（不当面打断打卡）', () => {
    const p = defaultProgress();
    recordDailyAnswer(p, { correct: true, review: false }, T0);
    recordDailyAnswer(p, { correct: true, review: false }, T0 + DAY_MS);
    expect(streakDays(p, T0 + 2 * DAY_MS)).toBe(2);
  });

  it('最近 14 天日历序列完整，缺数据的天补零', () => {
    const p = defaultProgress();
    recordDailyAnswer(p, { correct: true, review: false }, T0);
    const days = recentDays(p, 14, T0 + 13 * DAY_MS);
    expect(days).toHaveLength(14);
    expect(days[0].stat.answered).toBe(1);
    expect(days[13].stat.answered).toBe(0);
    expect(days.every((d) => /^\d{4}-\d{2}-\d{2}$/.test(d.key))).toBe(true);
  });

  it('清空错题本只影响错题本，不动关卡与成绩', () => {
    const p = defaultProgress();
    p.level = 9;
    p.totalWrong = 4;
    recordWrong(p, q(9), T0);
    clearReview(p);
    expect(p.review).toHaveLength(0);
    expect(p.level).toBe(9);
    expect(p.totalWrong).toBe(4);
  });

  it('老存档（无 review/daily 字段）加载后补齐默认值，脏条目被过滤', () => {
    browserStorage.set('english_warrior_progress_v1', JSON.stringify({
      level: 7, bestLevel: 8, totalCorrect: 30, totalWrong: 5,
      unlocked: [], inventory: {}, readArticles: [], runs: []
    }));
    const p = loadProgress();
    expect(p.level).toBe(7);
    expect(Array.isArray(p.review)).toBe(true);
    expect(p.review).toHaveLength(0);
    expect(typeof p.daily).toBe('object');

    browserStorage.set('english_warrior_progress_v1', JSON.stringify({ review: [null, { id: 'nope' }], daily: [] }));
    const dirty = loadProgress();
    expect(dirty.review).toHaveLength(0);
    expect(Array.isArray(dirty.daily)).toBe(false);
    browserStorage.remove('english_warrior_progress_v1');
  });
});
