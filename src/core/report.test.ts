import { describe, expect, it } from 'vitest';
import { monthCalendar, reportSummary, trendDays, weakTypes } from './report';
import { recordDailyAnswer } from './review';
import { defaultProgress } from './store';
import { BANK } from './questions';
import readingsData from './readings.json';

const NOW = new Date(2026, 11, 13, 12, 0, 0).getTime(); // 2026-12-13 本地中午

describe('学习报告', () => {
  it('趋势序列返回 n 天、含今天、label 为 M/D', () => {
    const progress = defaultProgress();
    recordDailyAnswer(progress, { correct: true, review: false }, NOW);
    const days = trendDays(progress, 14, NOW);
    expect(days).toHaveLength(14);
    expect(days[13].key).toBe('2026-12-13');
    expect(days[13].label).toBe('12/13');
    expect(days[13].stat.correct).toBe(1);
    expect(days[0].stat.answered).toBe(0);
  });

  it('月历：自然月补位、当月天数正确、打卡强度分档', () => {
    const progress = defaultProgress();
    // 12 月 3 日答 10 题对 9 题（高强度），12 月 5 日答 10 题对 6 题（中强度）
    const d3 = new Date(2026, 11, 3, 12).getTime();
    const d5 = new Date(2026, 11, 5, 12).getTime();
    for (let i = 0; i < 10; i += 1) {
      recordDailyAnswer(progress, { correct: i < 9, review: false }, d3);
      recordDailyAnswer(progress, { correct: i < 6, review: false }, d5);
    }
    const cells = monthCalendar(progress, NOW);
    const inMonth = cells.filter((c) => c.inMonth);
    expect(inMonth).toHaveLength(31); // 12 月 31 天
    expect(cells.find((c) => c.key === '2026-12-03')?.level).toBe(3);
    expect(cells.find((c) => c.key === '2026-12-05')?.level).toBe(2);
    expect(cells.find((c) => c.key === '2026-12-13')?.level).toBe(0);
    expect(cells.some((c) => !c.inMonth)).toBe(true); // 12/1 是周二，前面有补位
  });

  it('薄弱题型：按错题本题目回查题库分类，降序排列', () => {
    const progress = defaultProgress();
    const vowelId = BANK.vowel[0].id;
    const mathId = BANK.math[0].id;
    progress.review = [
      { id: vowelId, stage: 0, wrongCount: 2, correctCount: 0, lastWrongAt: NOW, dueAt: NOW },
      { id: vowelId, stage: 0, wrongCount: 1, correctCount: 0, lastWrongAt: NOW, dueAt: NOW },
      { id: mathId, stage: 0, wrongCount: 1, correctCount: 0, lastWrongAt: NOW, dueAt: NOW }
    ];
    const types = weakTypes(progress);
    expect(types[0].name).toBe('元音字母');
    expect(types[0].count).toBe(2);
    expect(types.find((t) => t.name === '趣味数学')?.count).toBe(1);
  });

  it('薄弱题型忽略题库里已不存在的旧题 id', () => {
    const progress = defaultProgress();
    progress.review = [{ id: 'deleted-question', stage: 0, wrongCount: 5, correctCount: 0, lastWrongAt: NOW, dueAt: NOW }];
    expect(weakTypes(progress)).toEqual([]);
  });

  it('概览汇总：作答/正确率/连续天数/阅读/徽章/道具种类', () => {
    const progress = defaultProgress();
    for (let i = 0; i < 8; i += 1) recordDailyAnswer(progress, { correct: i < 6, review: false }, NOW);
    progress.totalCorrect = 6;
    progress.totalWrong = 2;
    progress.readArticles = [readingsData[0].id, readingsData[1].id];
    progress.achievements = ['stage5', 'answer100'];
    progress.inventory.hint = 2;
    progress.inventory.heal = 1;
    progress.review = [{ id: BANK.vowel[0].id, stage: 3, wrongCount: 1, correctCount: 3, lastWrongAt: NOW, dueAt: NOW }];
    const summary = reportSummary(progress, NOW);
    expect(summary.totalAnswered).toBe(8);
    expect(summary.accuracy).toBe(75);
    expect(summary.streak).toBe(1);
    expect(summary.daysLearned).toBe(1);
    expect(summary.mastered).toBe(1);
    expect(summary.readCount).toBe(2);
    expect(summary.readTotal).toBe(readingsData.length);
    expect(summary.badgeCount).toBe(2);
    expect(summary.badgeTotal).toBeGreaterThanOrEqual(11);
    expect(summary.itemKinds).toBe(2);
  });

  it('阅读数兼容老存档：只记道具 id 时该道具下的短文全算读过', () => {
    const progress = defaultProgress();
    const itemId = readingsData[0].itemId;
    progress.readArticles = [itemId];
    const expected = readingsData.filter((a) => a.itemId === itemId).length;
    expect(reportSummary(progress, NOW).readCount).toBe(expected);
  });

  it('空存档全为 0，不抛异常', () => {
    const progress = defaultProgress();
    const summary = reportSummary(progress, NOW);
    expect(summary.totalAnswered).toBe(0);
    expect(summary.accuracy).toBe(0);
    expect(summary.streak).toBe(0);
    expect(summary.readCount).toBe(0);
    expect(weakTypes(progress)).toEqual([]);
    expect(monthCalendar(progress, NOW).filter((c) => c.inMonth)).toHaveLength(31);
  });
});
