/**
 * 自适应抽题单测：薄弱题型加权，让闯关自动补短板。
 * 样本不足 5 次时不干预，避免偶然波动带偏抽题。
 */
import { describe, expect, it } from 'vitest';
import { adaptiveWeight, pickMixedKey, MIXED_KEYS, ADAPTIVE_MIN_SAMPLES } from './questions';

describe('adaptiveWeight 权重函数', () => {
  it('无统计或样本不足时权重为 1', () => {
    expect(adaptiveWeight(undefined)).toBe(1);
    expect(adaptiveWeight({ answered: ADAPTIVE_MIN_SAMPLES - 1, correct: 0 })).toBe(1);
    expect(adaptiveWeight({ answered: 4, correct: 4 })).toBe(1);
  });

  it('答对率 <40% 权重 2，<60% 权重 1.5，≥60% 恢复 1', () => {
    expect(adaptiveWeight({ answered: 10, correct: 3 })).toBe(2);
    expect(adaptiveWeight({ answered: 10, correct: 5 })).toBe(1.5);
    expect(adaptiveWeight({ answered: 10, correct: 6 })).toBe(1);
    expect(adaptiveWeight({ answered: 10, correct: 10 })).toBe(1);
  });
});

describe('pickMixedKey 加权抽取', () => {
  const all = () => Object.fromEntries(MIXED_KEYS.map((k) => [k, { answered: 10, correct: 10 }]));

  it('无统计时退化均匀随机：多轮抽样覆盖多个题型', () => {
    const seen = new Set<string>();
    for (let i = 0; i < 200; i++) seen.add(pickMixedKey(undefined));
    expect(seen.size).toBeGreaterThan(6);
  });

  it('薄弱题型抽中频率显著更高', () => {
    const stats = all() as Record<string, { answered: number; correct: number }>;
    // spelling 极弱（权重2），math 正常（权重1）
    stats.spelling = { answered: 10, correct: 2 };
    const counts: Record<string, number> = { spelling: 0, math: 0 };
    for (let i = 0; i < 4000; i++) {
      const key = pickMixedKey(stats);
      if (key === 'spelling') counts.spelling += 1;
      if (key === 'math') counts.math += 1;
    }
    // 权重比 2:1，允许统计波动，薄弱题型应至少多 50%
    expect(counts.spelling).toBeGreaterThan(counts.math * 1.5);
  });

  it('全员答对率 100% 时各题型频率接近均衡', () => {
    const stats = all() as Record<string, { answered: number; correct: number }>;
    const counts = new Map<string, number>(MIXED_KEYS.map((k) => [k, 0]));
    for (let i = 0; i < 5200; i++) counts.set(pickMixedKey(stats), (counts.get(pickMixedKey(stats)) ?? 0) + 1);
    const values = [...counts.values()];
    const expected = 5200 / MIXED_KEYS.length;
    for (const v of values) {
      expect(v).toBeGreaterThan(expected * 0.7);
      expect(v).toBeLessThan(expected * 1.3);
    }
  });

  it('固定随机源可复现', () => {
    const stats = all() as Record<string, { answered: number; correct: number }>;
    stats.antonym = { answered: 10, correct: 1 };
    expect(pickMixedKey(stats, () => 0)).toBe(MIXED_KEYS[0]);
    expect(pickMixedKey(stats, () => 0.999999)).toBe(MIXED_KEYS[MIXED_KEYS.length - 1]);
  });
});
