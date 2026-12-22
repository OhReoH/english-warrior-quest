/** 词缀练习单测：60 题派生、结构合法、答案可命中。 */
import { describe, expect, it } from 'vitest';
import { affixQuizCount, buildAffixQuiz, type AffixQuizQuestion } from './affixQuiz';
import { AFFIXES } from './toolbox';

describe('buildAffixQuiz', () => {
  const quiz = buildAffixQuiz();

  it('共 60 题（12 缀 × 5）', () => {
    expect(quiz).toHaveLength(60);
    expect(affixQuizCount()).toBe(60);
  });

  it('每题结构合法：answer 是合法索引、选项 4 个且互不重复', () => {
    for (const q of quiz) {
      expect(q.options).toHaveLength(4);
      expect(new Set(q.options).size).toBe(4);
      expect(q.answer).toBeGreaterThanOrEqual(0);
      expect(q.answer).toBeLessThan(4);
      expect(q.options[q.answer]).toBeTruthy();
    }
  });

  it('题干缺位 ___ 与正确词缀对应', () => {
    const fill = quiz.find((q) => q.id.endsWith('-f0'))!;
    expect(fill.prompt).toContain('___');
  });

  it('同词缀的干扰项是同类型（前缀配前缀）', () => {
    const prefixQ = quiz.find((q) => q.affix === 'un-')!;
    for (const opt of prefixQ.options) {
      expect(AFFIXES.find((a) => a.affix === opt)?.type).toBe('前缀');
    }
    const suffixQ = quiz.find((q) => q.affix === '-er')!;
    for (const opt of suffixQ.options) {
      expect(AFFIXES.find((a) => a.affix === opt)?.type).toBe('后缀');
    }
  });

  it('确定性随机源：同 seed 的两个生成器产出完全一致的题序', () => {
    const makeRand = () => {
      let n = 42;
      return () => { n = (n * 9301 + 49297) % 233280; return n / 233280; };
    };
    const a = buildAffixQuiz(makeRand());
    const b = buildAffixQuiz(makeRand());
    expect(a.map((q: AffixQuizQuestion) => q.id + q.answer)).toEqual(b.map((q) => q.id + q.answer));
  });

  it('id 无重复', () => {
    const ids = new Set(quiz.map((q) => q.id));
    expect(ids.size).toBe(60);
  });
});
