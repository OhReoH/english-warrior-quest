import { describe, expect, it } from 'vitest';
import { BANK, MIXED_KEYS, TENSE_START_LEVEL, getQuestion, questionCount, stageKeyForPick } from './questions';

/**
 * 题库结构校验。
 * 曾经出现过的真实故障：部分题目 options 写成了提示字符串、真正的选项数组
 * 落在 answer 字段里，导致运行到该题时 options.map 抛错、战斗页空白。
 * 这类错误只改数据就会发生，所以必须在测试里挡住。
 */
describe('题库数据校验', () => {
  const allKeys = Object.keys(BANK);

  it('每个题型都有题目，且题型键与关卡键一致', () => {
    expect(allKeys.length).toBeGreaterThanOrEqual(7);
    for (const key of MIXED_KEYS) {
      expect(BANK[key], `缺少题型 ${key}`).toBeDefined();
    }
  });

  it('每道题字段完整、答案索引有效、选项不重复', () => {
    const problems: string[] = [];
    for (const [key, list] of Object.entries(BANK)) {
      for (const q of list) {
        const tag = `${key}/${q.id}`;
        if (!q.id) problems.push(`${tag}: 缺少 id`);
        if (typeof q.prompt !== 'string' || !q.prompt.trim()) problems.push(`${tag}: prompt 为空`);
        if (!Array.isArray(q.options)) {
          problems.push(`${tag}: options 必须是数组，实际为 ${typeof q.options}`);
          continue;
        }
        if (q.options.length < 2) problems.push(`${tag}: 选项少于 2 个`);
        if (q.options.some((o) => typeof o !== 'string' || !o.trim())) {
          problems.push(`${tag}: 选项必须是非空字符串`);
        }
        if (new Set(q.options).size !== q.options.length) problems.push(`${tag}: 选项重复`);
        if (typeof q.answer !== 'number' || !Number.isInteger(q.answer)) {
          problems.push(`${tag}: answer 必须是整数索引，实际为 ${JSON.stringify(q.answer)}`);
          continue;
        }
        if (q.answer < 0 || q.answer >= q.options.length) {
          problems.push(`${tag}: answer 索引 ${q.answer} 越界（选项 ${q.options.length} 个）`);
        }
      }
    }
    expect(problems, `题库数据问题：\n${problems.join('\n')}`).toEqual([]);
  });

  it('音频题必须带可播放的音频路径', () => {
    const bad = [];
    for (const [key, list] of Object.entries(BANK)) {
      for (const q of list) {
        if (q.prompt.includes('🔊') || q.type === 'audio') {
          if (!q.audio || !q.audio.startsWith('/audios/')) {
            bad.push(`${key}/${q.id}: 音频题缺少 audio 路径 (${q.audio})`);
          }
        }
      }
    }
    expect(bad, bad.join('\n')).toEqual([]);
  });

  it('问「元音/辅音」的单选题，按题意可接受的答案必须唯一', () => {
    // 只约束题意明确、可机械判定的题：
    //   单个字母选项 → 该字母是否元音
    //   逗号分隔的字母组（如 "A, E, I, O, U"）→ 整组是否全元音
    //   单词选项 → 首字母是否元音
    // 数字选项（如「元音有几个」）与「听发音选字母」不在此列。
    const vowels = new Set(['A', 'E', 'I', 'O', 'U']);
    const ambiguous: string[] = [];
    let checked = 0;

    const isSingleLetters = (opts: string[]) =>
      opts.every((o) => /^[a-z]$/i.test(o));
    const isLetterGroup = (opts: string[]) =>
      opts.every((o) => /^[a-z](,\s*[a-z])+$/i.test(o));
    const isWord = (opts: string[]) =>
      opts.every((o) => /^[a-z]+$/i.test(o));

    for (const [key, list] of Object.entries(BANK)) {
      for (const q of list) {
        const prompt = q.prompt.toLowerCase();
        const wantsConsonant = prompt.includes('not a vowel') || prompt.includes('consonant');
        const asksVowelClass = prompt.includes('vowel') || prompt.includes('consonant');
        if (!asksVowelClass) continue;

        let correctCount: number | null = null;
        if (isSingleLetters(q.options)) {
          const vowelCount = q.options.filter((o) => vowels.has(o.toUpperCase())).length;
          correctCount = wantsConsonant ? q.options.length - vowelCount : vowelCount;
        } else if (isLetterGroup(q.options)) {
          correctCount = q.options.filter((group) =>
            group.split(/,\s*/).every((l) => vowels.has(l.toUpperCase()))
          ).length;
        } else if (isWord(q.options)) {
          const vowelInitials = q.options.filter((w) => vowels.has(w[0].toUpperCase())).length;
          correctCount = wantsConsonant ? q.options.length - vowelInitials : vowelInitials;
        }
        if (correctCount === null) continue; // 形态不可机械判定，跳过
        checked += 1;
        if (correctCount !== 1) {
          ambiguous.push(`${key}/${q.id}: 「${q.prompt}」有 ${correctCount} 个可接受答案 ${q.options}`);
        }
      }
    }
    expect(checked, '至少应覆盖若干道元音/辅音题').toBeGreaterThan(10);
    expect(ambiguous, ambiguous.join('\n')).toEqual([]);
  });

  it('音频题引用的音频文件必须真实存在', () => {
    const available = new Set(
      Object.keys(import.meta.glob('../../public/audios/*.m4a')).map((p) => p.slice(p.indexOf('/audios/'))),
    );
    // 仓库不提交二进制素材（见 ASSETS.md）：CI 环境 public/audios 为空，
    // 此时无法逐项核验，跳过；本地开发有素材时照常全量校验。
    if (available.size === 0) return;
    const missing: string[] = [];
    for (const [key, list] of Object.entries(BANK)) {
      for (const q of list) {
        if (!q.audio) continue;
        if (!available.has(q.audio)) missing.push(`${key}/${q.id}: 缺少 ${q.audio}`);
      }
    }
    expect(missing, missing.join('\n')).toEqual([]);
  });

  it('正确答案的位置分布不退化（不能集中在同一位）', () => {
    const dist: Record<number, number> = {};
    let total = 0;
    for (const list of Object.values(BANK)) {
      for (const q of list) {
        dist[q.answer] = (dist[q.answer] ?? 0) + 1;
        total += 1;
      }
    }
    const worst = Math.max(...Object.values(dist));
    expect(worst / total, `答案位置过于集中：${JSON.stringify(dist)}`).toBeLessThan(0.5);
  });

  it('抽题永远不会返回缺字段的题目', () => {
    for (let i = 0; i < 200; i++) {
      const q = getQuestion('mixed');
      expect(Array.isArray(q.options)).toBe(true);
      expect(q.options.length).toBeGreaterThanOrEqual(2);
      expect(q.answer).toBeGreaterThanOrEqual(0);
      expect(q.answer).toBeLessThan(q.options.length);
    }
  });

  it('时态题覆盖五种时态，题干含时态标记且选项为动词形式', () => {
    const tense = BANK.tense;
    expect(tense?.length).toBe(120);
    const markers = ['now', 'yesterday', 'will', 'every day', 'already'];
    for (const marker of markers) {
      expect(tense.some((q) => q.prompt.includes(marker)), `缺少 ${marker} 时态题`).toBe(true);
    }
    for (const q of tense) {
      expect(q.hint).toMatch(/现在进行时|一般过去时|一般将来时|一般现在时|现在完成时/);
      expect(q.options.every((o) => /^[a-z]+$/.test(o))).toBe(true);
    }
  });

  it('时态题只在第 25 关起穿插，且概率合理', () => {
    expect(TENSE_START_LEVEL).toBe(25);
    // 第 24 关及更早：综合池永不返回 tense
    for (const level of [1, 22, 23, 24]) {
      for (let i = 0; i < 100; i++) {
        expect(stageKeyForPick('mixed', level)).toBe('mixed');
      }
    }
    // 第 25 关：约 20% 命中，抽样应在 5%–40% 之间（避免 0 或全量）
    let hits = 0;
    for (let i = 0; i < 1000; i++) {
      if (stageKeyForPick('mixed', 25) === 'tense') hits += 1;
    }
    expect(hits).toBeGreaterThan(50);
    expect(hits).toBeLessThan(400);
    // 非综合阶段不受影响
    expect(stageKeyForPick('vowel', 30)).toBe('vowel');
  });

  it('题目总数与逐题型统计一致', () => {
    const perKey = Object.values(BANK).reduce((sum, list) => sum + list.length, 0);
    expect(questionCount()).toBe(perKey);
  });
});
