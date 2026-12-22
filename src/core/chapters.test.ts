import { describe, expect, it } from 'vitest';
import { CHAPTERS, chapterCleared, chapterCurrent, chapterOfLevel, chapterProgress, newlyClearedChapter } from './chapters';

describe('章节地图', () => {
  it('章节覆盖连续关卡且无缝衔接', () => {
    expect(CHAPTERS.length).toBeGreaterThanOrEqual(12);
    for (let i = 0; i < CHAPTERS.length; i++) {
      expect(CHAPTERS[i].from).toBe(i * 5 + 1);
      expect(CHAPTERS[i].to).toBe(i * 5 + 5);
      if (i > 0) expect(CHAPTERS[i].from).toBe(CHAPTERS[i - 1].to + 1);
    }
  });

  it('关卡映射到正确章节', () => {
    expect(chapterOfLevel(1).name).toBe('字母森林');
    expect(chapterOfLevel(5).name).toBe('字母森林');
    expect(chapterOfLevel(6).name).toBe('拼写海湾');
    expect(chapterOfLevel(1000).index).toBe(CHAPTERS.length);
  });

  it('章节进度 0–1', () => {
    const ch = CHAPTERS[0];
    expect(chapterProgress(ch, 0)).toBe(0);
    expect(chapterProgress(ch, 3)).toBeCloseTo(0.6);
    expect(chapterProgress(ch, 5)).toBe(1);
    expect(chapterProgress(ch, 50)).toBe(1);
  });

  it('通关与当前章节判定', () => {
    const ch = CHAPTERS[0];
    expect(chapterCleared(ch, 5)).toBe(false);
    expect(chapterCleared(ch, 6)).toBe(true);
    expect(chapterCurrent(ch, 3)).toBe(true);
    expect(chapterCurrent(ch, 6)).toBe(false);
  });

  it('newlyClearedChapter：跨过章节最后一关时返回该章', () => {
    expect(newlyClearedChapter(4, 6)?.name).toBe('字母森林');
    expect(newlyClearedChapter(9, 11)?.name).toBe('拼写海湾');
    expect(newlyClearedChapter(3, 4)).toBeNull();
    expect(newlyClearedChapter(6, 7)).toBeNull();  // 已通第 1 章，再进步不算新仪式
    expect(newlyClearedChapter(59, 61)?.name).toBe('综合巅峰');
    expect(newlyClearedChapter(0, 5)).toBeNull();
  });
});
