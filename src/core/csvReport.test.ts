import { describe, expect, it } from 'vitest';
import { buildCsvReport, csvCell } from './csvReport';
import { __resetProfileCacheForTest, type Progress } from './store';

function makeProgress(): Progress {
  return {
    schemaVersion: 2,
    level: 7,
    bestLevel: 8,
    totalCorrect: 120,
    totalWrong: 30,
    typeStats: {
      vowel: { answered: 40, correct: 36 },
      spelling: { answered: 30, correct: 18 }
    },
    review: [
      { id: 's01', stage: 1, wrongCount: 2, correctCount: 0, lastWrongAt: 0, dueAt: 0 },
      { id: 's02', stage: 1, wrongCount: 1, correctCount: 0, lastWrongAt: 0, dueAt: 0 },
      { id: 's03', stage: 1, wrongCount: 1, correctCount: 0, lastWrongAt: 0, dueAt: 0 }
    ],
    achievements: ['first-run'],
    inventory: {},
    readArticles: [],
    daily: {
      '2026-12-20': { answered: 20, correct: 16, review: 3, read: 1 },
      '2026-12-21': { answered: 10, correct: 5, review: 0 }
    }
  } as unknown as Progress;
}

describe('csvReport', () => {
  it('csvCell 转义逗号、引号与换行', () => {
    expect(csvCell('plain')).toBe('plain');
    expect(csvCell('a,b')).toBe('"a,b"');
    expect(csvCell('he said "hi"')).toBe('"he said ""hi"""');
    expect(csvCell('line\nbreak')).toBe('"line\nbreak"');
    expect(csvCell(42)).toBe('42');
  });

  it('buildCsvReport 含 BOM 与三大板块', () => {
    __resetProfileCacheForTest();
    const { content } = buildCsvReport(makeProgress());
    expect(content.charCodeAt(0)).toBe(0xfeff);
    expect(content).toContain('一、学习概览');
    expect(content).toContain('二、最近 30 天逐日记录');
    expect(content).toContain('三、题型掌握度');
    // 概览数字来自 progress
    expect(content).toContain('累计作答（题）,150');
    expect(content).toContain('答对率（%）,80');
    // 逐日记录行：日期,作答,答对,答对率,复习,阅读
    expect(content).toContain('2026-12-20,20,16,80,3,1');
    expect(content).toContain('2026-12-21,10,5,50,0,0');
    // 题型掌握度：spelling 30 题对 18 → 60%，排最前（最薄弱）
    expect(content).toContain('单词拼写,30,18,60');
    expect(content).toContain('元音字母,40,36,90');
  });

  it('buildCsvReport 行尾为 CRLF，文件名带日期', () => {
    const { filename, content } = buildCsvReport(makeProgress());
    expect(content).toContain('\r\n');
    expect(filename).toMatch(/^英语勇士家长报表-\d{4}-\d{2}-\d{2}\.csv$/);
  });
});
