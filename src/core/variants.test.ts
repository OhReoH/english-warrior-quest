import { describe, expect, it } from 'vitest';
import { BANK } from './questions';
import { extractKeywords, findVariants, variantIndexSize } from './variants';

const all = Object.values(BANK).flat();
const byId = (id: string) => {
  const q = all.find((item) => item.id === id);
  if (!q) throw new Error(`题库缺少 ${id}`);
  return q;
};

describe('变式题索引', () => {
  it('索引覆盖词类题型，规模可观', () => {
    expect(variantIndexSize()).toBeGreaterThan(500);
  });

  it('能提取题面知识点词', () => {
    const keys = extractKeywords(byId('an01'));
    expect(keys).toContain('big');
    expect(keys).toContain('small');
  });

  it('反义词的变式题命中同词的近义词/拼读题，且题型不同', () => {
    const source = byId('an01');
    const variants = findVariants(source, 3);
    expect(variants.length).toBeGreaterThan(0);
    expect(variants.some((q) => q.id === 'sy001')).toBe(true);
    for (const q of variants) {
      expect(q.id).not.toBe(source.id);
      expect(q.prompt).not.toBe(source.prompt);
    }
  });

  it('变式题不返回同题型（避免连着两道反义词）', () => {
    const source = byId('an01');
    for (const q of findVariants(source, 8)) {
      expect(q.prompt.includes('反义词')).toBe(false);
    }
  });

  it('返回的变式题互不重复且数量不超过 limit', () => {
    const variants = findVariants(byId('sy001'), 5);
    expect(new Set(variants.map((q) => q.id)).size).toBe(variants.length);
    expect(variants.length).toBeLessThanOrEqual(5);
  });

  it('无知识点的题返回空数组，不抛错', () => {
    expect(findVariants({ id: 'x', prompt: '???', hint: '', options: ['a', 'b'], answer: 0 })).toEqual([]);
  });
});
