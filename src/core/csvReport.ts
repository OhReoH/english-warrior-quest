/**
 * 家长 CSV 报表：把学习报告的核心数据导出成 UTF-8 BOM 的 CSV（Excel 直接打开不乱码）。
 * 三张表合一：① 概览 ② 最近 30 天逐日记录 ③ 题型掌握度。纯函数，可单测。
 */
import type { Progress } from './store';
import { reportSummary, trendDays } from './report';

/** 题型中文名（与报告页/错题本保持一致）。 */
const TYPE_NAMES: Record<string, string> = {
  vowel: '元音字母', listenLetter: '字母听力', spelling: '单词拼写',
  listenWord: '单词听力', translate: '中英互译', sentence: '句子语法',
  listenSentence: '句子听力', antonym: '反义词', category: '分类归纳',
  math: '趣味数学', slang: '英语俚语', tense: '时态语法',
  phonics: '自然拼读', synonym: '近义词'
};

const BOM = '\ufeff';

/** CSV 单元格转义：含逗号/引号/换行时加引号并把内部引号翻倍。 */
export function csvCell(value: string | number): string {
  const s = String(value);
  if (/[",\n\r]/.test(s)) return `"${s.replace(/"/g, '""')}"`;
  return s;
}

function csvRow(cells: Array<string | number>): string {
  return cells.map(csvCell).join(',');
}

export interface CsvResult {
  filename: string;
  content: string;
}

/** 生成家长 CSV 报表（含 BOM）。 */
export function buildCsvReport(progress: Progress, now = Date.now()): CsvResult {
  const summary = reportSummary(progress, now);
  const rows: string[] = [];

  rows.push(csvRow(['英语勇士 · 家长报表']));
  rows.push(csvRow(['生成时间', new Date(now).toISOString().slice(0, 16).replace('T', ' ')]));
  rows.push('');

  rows.push(csvRow(['一、学习概览']));
  rows.push(csvRow(['指标', '数值']));
  rows.push(csvRow(['累计作答（题）', summary.totalAnswered]));
  rows.push(csvRow(['答对率（%）', summary.accuracy]));
  rows.push(csvRow(['连续打卡（天）', summary.streak]));
  rows.push(csvRow(['累计学习（天）', summary.daysLearned]));
  rows.push(csvRow(['已掌握错题（题）', summary.mastered]));
  rows.push(csvRow(['已读短文（篇）', `${summary.readCount}/${summary.readTotal}`]));
  rows.push(csvRow(['已获徽章（枚）', `${summary.badgeCount}/${summary.badgeTotal}`]));
  rows.push('');

  rows.push(csvRow(['二、最近 30 天逐日记录']));
  rows.push(csvRow(['日期', '作答（题）', '答对（题）', '答对率（%）', '复习（题）', '阅读（篇）']));
  for (const { key, stat } of trendDays(progress, 30, now)) {
    const answered = stat?.answered ?? 0;
    const correct = stat?.correct ?? 0;
    rows.push(csvRow([
      key, answered, correct,
      answered ? Math.round(correct / answered * 100) : 0,
      stat?.review ?? 0,
      stat?.read ?? 0
    ]));
  }
  rows.push('');

  rows.push(csvRow(['三、题型掌握度（按答对率升序，最薄弱在前）']));
  rows.push(csvRow(['题型', '作答（题）', '答对（题）', '答对率（%）']));
  const rows3 = Object.entries(progress.typeStats ?? {})
    .filter(([, stat]) => stat && stat.answered > 0)
    .map(([key, stat]) => ({
      name: TYPE_NAMES[key] ?? key,
      answered: stat.answered,
      correct: stat.correct,
      accuracy: Math.round(stat.correct / stat.answered * 100)
    }))
    .sort((a, b) => a.accuracy - b.accuracy);
  for (const row of rows3) {
    rows.push(csvRow([row.name, row.answered, row.correct, row.accuracy]));
  }

  return {
    filename: `英语勇士家长报表-${new Date(now).toISOString().slice(0, 10)}.csv`,
    content: BOM + rows.join('\r\n') + '\r\n'
  };
}
