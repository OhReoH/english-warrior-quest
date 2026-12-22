import { describe, expect, it } from 'vitest';
import {
  buildDictationRound, checkDictation, DICTATION_ROUND_SIZE, DICTATION_WORDS,
  dictationAudio, dictationVerdict
} from './dictation';

function makeRand(seed: number): () => number {
  let s = seed;
  return () => {
    s = (s * 9301 + 49297) % 233280;
    return s / 233280;
  };
}

describe('dictation', () => {
  it('词表不为空且英文唯一、带中文释义', () => {
    expect(DICTATION_WORDS.length).toBeGreaterThanOrEqual(80);
    const ens = DICTATION_WORDS.map((w) => w.en);
    expect(new Set(ens).size).toBe(ens.length);
    for (const w of DICTATION_WORDS) {
      expect(w.en.length).toBeGreaterThan(1);
      expect(w.zh.length).toBeGreaterThan(0);
    }
  });

  it('buildDictationRound 抽不重复的一轮词', () => {
    const round = buildDictationRound(makeRand(7));
    expect(round).toHaveLength(DICTATION_ROUND_SIZE);
    const ens = round.map((w) => w.en);
    expect(new Set(ens).size).toBe(ens.length);
    for (const w of round) {
      expect(DICTATION_WORDS.some((x) => x.en === w.en && x.zh === w.zh)).toBe(true);
    }
  });

  it('buildDictationRound size 超过词表时截断到词表长度', () => {
    const round = buildDictationRound(makeRand(3), 500);
    expect(round.length).toBeLessThanOrEqual(DICTATION_WORDS.length);
  });

  it('checkDictation 大小写与空格不敏感', () => {
    expect(checkDictation('  Apple ', 'apple')).toBe(true);
    expect(checkDictation('APPLE', 'apple')).toBe(true);
    expect(checkDictation('aple', 'apple')).toBe(false);
    expect(checkDictation('', 'apple')).toBe(false);
  });

  it('dictationAudio 返回与词表一致的音频路径', () => {
    expect(dictationAudio('apple')).toBe('/audios/w_apple.m4a');
  });

  it('dictationVerdict 按正确率分档', () => {
    expect(dictationVerdict(10, 10)).toContain('达人');
    expect(dictationVerdict(7, 10)).not.toContain('达人');
    expect(dictationVerdict(0, 10)).toContain('别灰心');
    expect(dictationVerdict(0, 0)).toBe('');
  });
});
