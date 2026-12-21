import { describe, expect, it } from 'vitest';
import { radarSvg } from './radar';
import type { AbilityStat } from './core/ability';

const STATS: AbilityStat[] = [
  { key: 'letters', name: '字母拼读', answered: 10, correct: 8, accuracy: 80 },
  { key: 'words', name: '单词拼写', answered: 5, correct: 2, accuracy: 40 },
  { key: 'listening', name: '听力理解', answered: 0, correct: 0, accuracy: 0 },
  { key: 'vocabulary', name: '词汇理解', answered: 20, correct: 19, accuracy: 95 },
  { key: 'grammar', name: '语法时态', answered: 4, correct: 3, accuracy: 75 },
  { key: 'logic', name: '趣味数学', answered: 8, correct: 6, accuracy: 75 }
];

describe('能力雷达图 SVG', () => {
  it('输出合法 SVG 与 6 个维度标签', () => {
    const svg = radarSvg(STATS);
    expect(svg).toContain('<svg');
    expect(svg).toContain('</svg>');
    for (const dim of STATS) expect(svg).toContain(dim.name);
  });

  it('网格 4 层 + 数据多边形 + 6 个数据点', () => {
    const svg = radarSvg(STATS);
    expect((svg.match(/radar-grid/g) ?? []).length).toBe(4);
    expect((svg.match(/class="radar-dot"/g) ?? []).length).toBe(6);
    expect(svg).toContain('radar-area');
  });

  it('数据点带答对率与作答数提示', () => {
    const svg = radarSvg(STATS);
    expect(svg).toContain('字母拼读：80%（作答 10 题）');
    expect(svg).toContain('词汇理解：95%（作答 20 题）');
  });

  it('答对率 0 的点落在中心，不越出画布', () => {
    const svg = radarSvg(STATS);
    expect(svg).toContain('132.0,116.0');
  });

  it('空数组不抛异常', () => {
    expect(() => radarSvg([])).not.toThrow();
  });
});
