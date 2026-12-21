import { describe, expect, it } from 'vitest';
import { ABILITY_DIMENSIONS, abilityStats, hasAbilityData, recordTypeAnswer } from './ability';
import { BANK } from './questions';
import { defaultProgress } from './store';

describe('题型能力雷达图', () => {
  it('六个维度覆盖题库全部题型且不重复', () => {
    const all = ABILITY_DIMENSIONS.flatMap((dim) => dim.types);
    const bankKeys = Object.keys(BANK);
    expect(new Set(all).size).toBe(all.length);
    expect(all.slice().sort()).toEqual(bankKeys.slice().sort());
  });

  it('空存档六维全为 0，且判定为无数据', () => {
    const progress = defaultProgress();
    const stats = abilityStats(progress);
    expect(stats).toHaveLength(6);
    expect(stats.every((dim) => dim.answered === 0 && dim.accuracy === 0)).toBe(true);
    expect(hasAbilityData(progress)).toBe(false);
  });

  it('答题按题型累计，聚合到对应维度', () => {
    const progress = defaultProgress();
    const vowelId = BANK.vowel[0].id;
    const spellingId = BANK.spelling[0].id;
    recordTypeAnswer(progress, vowelId, true);
    recordTypeAnswer(progress, vowelId, true);
    recordTypeAnswer(progress, vowelId, false);
    recordTypeAnswer(progress, spellingId, true);

    const stats = new Map(abilityStats(progress).map((dim) => [dim.key, dim]));
    expect(stats.get('letters')?.answered).toBe(3);
    expect(stats.get('letters')?.correct).toBe(2);
    expect(stats.get('letters')?.accuracy).toBe(67);
    expect(stats.get('words')?.answered).toBe(1);
    expect(stats.get('words')?.accuracy).toBe(100);
    expect(hasAbilityData(progress)).toBe(true);
  });

  it('未知题目 id 静默忽略，不污染统计', () => {
    const progress = defaultProgress();
    recordTypeAnswer(progress, 'not-in-bank', true);
    expect(progress.typeStats ?? {}).toEqual({});
    expect(abilityStats(progress).every((dim) => dim.answered === 0)).toBe(true);
  });

  it('老存档 typeStats 形状异常时也能降级', () => {
    const progress = { ...defaultProgress(), typeStats: null } as unknown as ReturnType<typeof defaultProgress>;
    expect(() => abilityStats(progress)).not.toThrow();
    expect(abilityStats(progress).every((dim) => dim.answered === 0)).toBe(true);
  });
});
