import { describe, expect, it } from 'vitest';
import {
  buildLevelQuestions, estimateVocab, IRREGULAR_VERBS, NUMBER_TABLE,
  ORAL_PHRASES, UNIT_GROUPS, VOCAB_LEVELS, VOCAB_QUESTIONS_PER_LEVEL,
} from './toolbox';

describe('百宝箱数据', () => {
  it('词汇分级表结构完整，每级 20 词且中文不重复', () => {
    expect(VOCAB_LEVELS.length).toBe(5);
    for (const level of VOCAB_LEVELS) {
      expect(level.words.length).toBe(20);
      const zh = level.words.map((w) => w[1]);
      expect(new Set(zh).size).toBe(level.words.length);
      for (const [en, cn] of level.words) {
        expect(en).toMatch(/^[a-zA-Z]/);
        expect(cn.length).toBeGreaterThan(0);
      }
    }
  });

  it('单位对照表每组都有表头与数据行', () => {
    expect(UNIT_GROUPS.length).toBeGreaterThanOrEqual(4);
    for (const group of UNIT_GROUPS) {
      expect(group.rows.length).toBeGreaterThan(0);
      for (const row of group.rows) {
        expect(row).toHaveLength(3);
        expect(row[0]).toBeTruthy();
      }
    }
  });

  it('数字表、口语短句、动词表齐全', () => {
    expect(NUMBER_TABLE.length).toBeGreaterThanOrEqual(25);
    expect(IRREGULAR_VERBS.length).toBeGreaterThanOrEqual(20);
    for (const verb of IRREGULAR_VERBS) expect(verb).toHaveLength(4);
    expect(ORAL_PHRASES.length).toBeGreaterThanOrEqual(15);
  });
});

describe('词汇量测试逻辑', () => {
  it('每级生成的题目数量、选项数与答案索引合法', () => {
    for (let level = 0; level < VOCAB_LEVELS.length; level++) {
      const qs = buildLevelQuestions(level);
      expect(qs.length).toBe(VOCAB_QUESTIONS_PER_LEVEL);
      for (const q of qs) {
        expect(q.options).toHaveLength(4);
        expect(new Set(q.options).size).toBe(4);
        expect(q.answer).toBeGreaterThanOrEqual(0);
        expect(q.answer).toBeLessThan(4);
        expect(q.options[q.answer]).toBe(q.zh);
        expect(q.levelIndex).toBe(level);
      }
    }
  });

  it('估算词汇量随通过级数递增', () => {
    const low = estimateVocab(1, 2);
    const high = estimateVocab(4, 4);
    expect(high.estimate).toBeGreaterThan(low.estimate);
    expect(low.estimate).toBeGreaterThan(0);
    expect(low.verdict).toBeTruthy();
  });
});
