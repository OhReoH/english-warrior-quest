import { describe, expect, it } from 'vitest';
import readings from './readings.json';
import { readingStars, recommendedStars, starsLabel, type ReadingLike } from './readingLevel';

describe('阅读难度星级', () => {
  it('星级落在 1–5', () => {
    for (const article of readings as ReadingLike[]) {
      const stars = readingStars(article);
      expect(stars).toBeGreaterThanOrEqual(1);
      expect(stars).toBeLessThanOrEqual(5);
    }
  });

  it('80 篇覆盖至少 4 个星级档', () => {
    const dist = new Set((readings as ReadingLike[]).map(readingStars));
    expect(dist.size).toBeGreaterThanOrEqual(4);
  });

  it('同难度下长文/多生词更难', () => {
    const short = readingStars({ passage: 'I am a cat. I like a hat.', level: 'easy', words: [] });
    const long = readingStars({
      passage: 'The little detective carefully opened the mysterious wooden box and looked inside. ' +
        'He found many strange things that he could not understand at all. ' +
        'Then he asked his teacher for help because the puzzle was very difficult indeed.',
      level: 'easy',
      words: Array.from({ length: 8 }, (_, i) => ({ en: `w${i}`, zh: '词' }))
    });
    expect(long).toBeGreaterThan(short);
  });

  it('计算确定可复现', () => {
    const article = readings[0] as ReadingLike;
    expect(readingStars(article)).toBe(readingStars(article));
  });

  it('星级文案与关卡推荐', () => {
    expect(starsLabel(1)).toBe('一星');
    expect(starsLabel(5)).toBe('五星');
    expect(recommendedStars(1)).toBeLessThan(recommendedStars(25));
    expect(recommendedStars(25)).toBe(5);
  });
});
