import { describe, expect, it } from 'vitest';
import { weeklyReport } from './weekly';
import { defaultProgress } from './store';
import { recordDailyAnswer, recordDailyRead, dayKey } from './review';
import { addWord } from './wordbook';
import { DAY_MS } from './review';

describe('家长周报', () => {
  it('空白档案：7 天全 0，评论提示开始学习', () => {
    const report = weeklyReport(defaultProgress());
    expect(report.days.length).toBe(7);
    expect(report.answered).toBe(0);
    expect(report.accuracy).toBe(0);
    expect(report.daysLearned).toBe(0);
    expect(report.comment).toContain('还没有答题记录');
  });

  it('汇总近 7 天作答/答对率/复习/阅读/学习天数', () => {
    const progress = defaultProgress();
    const now = new Date('2026-12-20T15:00:00').getTime();
    // 今天与 2 天前作答
    recordDailyAnswer(progress, { correct: true, review: false }, now);
    recordDailyAnswer(progress, { correct: false, review: false }, now);
    recordDailyAnswer(progress, { correct: true, review: false }, now);
    recordDailyAnswer(progress, { correct: true, review: true }, now - 2 * DAY_MS);
    recordDailyRead(progress, now - 2 * DAY_MS);
    const report = weeklyReport(progress, now);
    expect(report.answered).toBe(4);
    expect(report.correct).toBe(3);
    expect(report.accuracy).toBe(75);
    expect(report.daysLearned).toBe(2);
    expect(report.readCount).toBe(1);
    expect(report.reviewCount).toBe(1);
    // 周报不落盘，不改 Progress
    expect(progress.daily[dayKey(now)].answered).toBe(3);
  });

  it('新生词只统计近 7 天收录的', () => {
    const progress = defaultProgress();
    const now = Date.now();
    addWord(progress, 'apple', '苹果', '', now - 1000);
    addWord(progress, 'old', '旧词', '', now - 30 * DAY_MS);
    const report = weeklyReport(progress, now);
    expect(report.newWords).toBe(1);
  });

  it('answeredDelta 与上一个 7 天对比', () => {
    const progress = defaultProgress();
    const now = new Date('2026-12-20T15:00:00').getTime();
    // 本周 1 题，上周 3 题 → delta = -2
    recordDailyAnswer(progress, { correct: true, review: false }, now);
    recordDailyAnswer(progress, { correct: true, review: false }, now - 9 * DAY_MS);
    recordDailyAnswer(progress, { correct: true, review: false }, now - 10 * DAY_MS);
    recordDailyAnswer(progress, { correct: true, review: false }, now - 11 * DAY_MS);
    const report = weeklyReport(progress, now);
    expect(report.answeredDelta).toBe(-2);
  });
});
