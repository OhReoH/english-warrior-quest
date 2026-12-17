/**
 * 学习报告：全部从 Progress 派生，不新增任何存档字段。
 * - 趋势：最近 n 天作答/答对/复习/阅读，供条形图
 * - 月历：自然月打卡格（含首尾空格），供日历视图
 * - 题型分布：按题库分类统计错题本中的薄弱题型
 * - 概览：累计、连续天数、阅读与徽章进度等
 */
import type { Progress } from './store';
import { BANK } from './questions';
import readingsData from './readings.json';
import { dayKey, daysLearnedTotal, MASTER_STAGE, recentDays, streakDays, type DailyStat } from './review';
import { ACHIEVEMENTS } from './achievements';

interface ReadingLite { id: string; itemId: string }
const READINGS_LITE = readingsData as ReadingLite[];

export interface TrendDay {
  key: string;
  label: string;
  stat: DailyStat;
}

/** 最近 n 天的作答趋势（含今天），label 为「M/D」。 */
export function trendDays(progress: Progress, n = 14, now = Date.now()): TrendDay[] {
  return recentDays(progress, n, now).map(({ key, stat }) => {
    const [, month, day] = key.split('-');
    return { key, label: `${Number(month)}/${Number(day)}`, stat };
  });
}

export interface CalendarCell {
  key: string;
  day: number;
  /** 是否属于当前显示月份（false 则是补位空格） */
  inMonth: boolean;
  stat: DailyStat | null;
  /** 0 = 未学，1/2/3 = 低/中/高答对率强度 */
  level: number;
}

/** 自然月日历（周日起始），前面用 null 补位。level 按当天答对率分档。 */
export function monthCalendar(progress: Progress, now = Date.now()): CalendarCell[] {
  const daily = progress.daily ?? {};
  const d = new Date(now);
  const year = d.getFullYear();
  const month = d.getMonth();
  const firstWeekday = new Date(year, month, 1).getDay();
  const daysInMonth = new Date(year, month + 1, 0).getDate();
  const cells: CalendarCell[] = [];
  for (let i = 0; i < firstWeekday; i += 1) {
    cells.push({ key: `pad-${i}`, day: 0, inMonth: false, stat: null, level: 0 });
  }
  for (let day = 1; day <= daysInMonth; day += 1) {
    const date = new Date(year, month, day);
    const key = dayKey(date.getTime());
    const stat = daily[key] ?? null;
    const answered = stat?.answered ?? 0;
    const rate = answered ? (stat?.correct ?? 0) / answered : 0;
    const level = answered === 0 ? 0 : rate >= 0.8 ? 3 : rate >= 0.55 ? 2 : 1;
    cells.push({ key, day, inMonth: true, stat, level });
  }
  return cells;
}

export interface TypeDistribution {
  name: string;
  count: number;
}

const TYPE_NAMES: Record<string, string> = {
  vowel: '元音字母',
  listenLetter: '字母听力',
  spelling: '单词拼写',
  listenWord: '单词听力',
  translate: '中英互译',
  sentence: '句子语法',
  listenSentence: '句子听力',
  antonym: '反义词',
  category: '分类归纳',
  math: '趣味数学',
  slang: '英语俚语',
  tense: '时态语法'
};

/** 错题本按题型统计（只统计当前题库里还存在的题），按数量降序。 */
export function weakTypes(progress: Progress): TypeDistribution[] {
  const index = new Map<string, string>();
  for (const [key, list] of Object.entries(BANK)) {
    for (const question of list) index.set(question.id, TYPE_NAMES[key] ?? key);
  }
  const counts = new Map<string, number>();
  for (const entry of progress.review ?? []) {
    const name = index.get(entry.id);
    if (name) counts.set(name, (counts.get(name) ?? 0) + 1);
  }
  return [...counts.entries()]
    .map(([name, count]) => ({ name, count }))
    .sort((a, b) => b.count - a.count || a.name.localeCompare(b.name));
}

export interface ReportSummary {
  totalAnswered: number;
  accuracy: number;
  streak: number;
  daysLearned: number;
  mastered: number;
  readCount: number;
  readTotal: number;
  badgeCount: number;
  badgeTotal: number;
  itemKinds: number;
}

/** 一页看板顶部的核心数字。 */
export function reportSummary(progress: Progress, now = Date.now()): ReportSummary {
  const totalAnswered = progress.totalCorrect + progress.totalWrong;
  const readCount = READINGS_LITE.filter((article) =>
    progress.readArticles.includes(article.id) || progress.readArticles.includes(article.itemId)
  ).length;
  return {
    totalAnswered,
    accuracy: totalAnswered ? Math.round((progress.totalCorrect / totalAnswered) * 100) : 0,
    streak: streakDays(progress, now),
    daysLearned: daysLearnedTotal(progress),
    mastered: (progress.review ?? []).filter((entry) => entry.stage >= MASTER_STAGE).length,
    readCount,
    readTotal: READINGS_LITE.length,
    badgeCount: ACHIEVEMENTS.length ? new Set(progress.achievements ?? []).size : 0,
    badgeTotal: ACHIEVEMENTS.length,
    itemKinds: Object.values(progress.inventory ?? {}).filter((count) => (count ?? 0) > 0).length
  };
}
