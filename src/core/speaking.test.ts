import { describe, expect, it } from 'vitest';
import { normalizeSpeech, tokenize, scoreSpeech, pickSentence, wordHeatmap, SPEAKING_SENTENCES } from './speaking';

describe('口语跟读 core', () => {
  it('句子库：80 句、id 唯一、都有音频与文本', () => {
    expect(SPEAKING_SENTENCES.length).toBe(80);
    expect(new Set(SPEAKING_SENTENCES.map((s) => s.id)).size).toBe(80);
    for (const s of SPEAKING_SENTENCES) {
      expect(s.text.length).toBeGreaterThan(3);
      expect(s.audio).toMatch(/^\/audios\/s_ls\d+\.m4a$/);
    }
  });

  it('归一化：小写、去标点、缩写展开', () => {
    expect(normalizeSpeech("I'm happy!")).toBe('i am happy');
    expect(normalizeSpeech("Don't worry, it's OK.")).toBe('do not worry it is ok');
    expect(normalizeSpeech("  HELLO   world  ")).toBe('hello world');
    expect(normalizeSpeech("What's that? It's a cat.")).toBe('what is that it is a cat');
  });

  it('tokenize：空串返回空数组', () => {
    expect(tokenize('')).toEqual([]);
    expect(tokenize('!!!')).toEqual([]);
    expect(tokenize('I have a bike')).toEqual(['i', 'have', 'a', 'bike']);
  });

  it('完全正确：100 分 3 星、无遗漏无多余', () => {
    const r = scoreSpeech('I have a new bike.', 'I have a new bike');
    expect(r.score).toBe(100);
    expect(r.stars).toBe(3);
    expect(r.missed).toEqual([]);
    expect(r.extra).toEqual([]);
  });

  it('识别文本忽略大小写与标点差异', () => {
    const r = scoreSpeech('She is singing a song.', 'she is singing a song');
    expect(r.score).toBe(100);
    expect(r.stars).toBe(3);
  });

  it('部分命中：覆盖率与准确率共同决定分数', () => {
    // 5 个目标词命中 3 个，识别 4 词 → coverage 0.6 / accuracy 0.75 → 0.645 → 65
    const r = scoreSpeech('I have a new bike.', 'i have a dog');
    expect(r.matched).toEqual(['i', 'have', 'a']);
    expect(r.missed).toEqual(['new', 'bike']);
    expect(r.extra).toEqual(['dog']);
    expect(r.score).toBe(65);
    expect(r.stars).toBe(2);
  });

  it('空识别返回 0 分 0 星、目标词全部计入 missed', () => {
    const r = scoreSpeech('I have a new bike.', '');
    expect(r.score).toBe(0);
    expect(r.stars).toBe(0);
    expect(r.missed).toEqual(['i', 'have', 'a', 'new', 'bike']);
  });

  it('重复词不会被重复消耗（pool 消耗语义）', () => {
    // 目标有一个 new，识别有两个 new → 命中一个，另一个算多余
    const r = scoreSpeech('I have a new bike.', 'i have a new new bike');
    expect(r.matched.filter((w) => w === 'new')).toHaveLength(1);
    expect(r.extra).toEqual(['new']);
  });

  it('低分落在 1 星：命中 1/5 且无多余 → coverage .2 accuracy 1 → 44', () => {
    const r = scoreSpeech('I have a new bike.', 'i');
    expect(r.score).toBe(44);
    expect(r.stars).toBe(1);
  });

  it('缩写归一化后判定：i am 与 I\'m 等价', () => {
    const r = scoreSpeech("I'm jumping very high.", 'i am jumping very high');
    expect(r.score).toBe(100);
    expect(r.stars).toBe(3);
  });

  it('pickSentence 避开上一句；固定随机源可复现', () => {
    const prev = SPEAKING_SENTENCES[0].id;
    const picked = pickSentence(prev, () => 0);
    expect(picked.id).not.toBe(prev);
    expect(pickSentence(undefined, () => 0).id).toBe(SPEAKING_SENTENCES[0].id);
    expect(pickSentence(undefined, () => 0.999).id).toBe(SPEAKING_SENTENCES[SPEAKING_SENTENCES.length - 1].id);
  });

  it('逐词热力图按目标句位置标记命中', () => {
    expect(wordHeatmap('I have a new bike', 'i have a new bike')).toEqual([true, true, true, true, true]);
    expect(wordHeatmap('I have a new bike', 'i have a old bike')).toEqual([true, true, true, false, true]);
    expect(wordHeatmap('cat cat dog', 'cat dog')).toEqual([true, false, true]);
    expect(wordHeatmap('hello world', '')).toEqual([false, false]);
  });
});
