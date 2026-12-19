import { describe, expect, it } from 'vitest';
import {
  AFFIXES, buildLevelQuestions, buildTenseQuiz, buildThemeAtlas, CONVERSION_GROUPS,
  convertUnit, DIALOGUES, estimateVocab, formatConverted, IRREGULAR_VERBS, NUMBER_TABLE,
  ORAL_PHRASES, TIME_GROUPS, TIME_TIPS, TENSE_TYPES, UNIT_GROUPS,
  VOCAB_LEVELS, VOCAB_QUESTIONS_PER_LEVEL,
} from './toolbox';

describe('百宝箱数据', () => {
  it('词汇分级表结构完整，每级 20 词且中文不重复', () => {
    expect(VOCAB_LEVELS.length).toBe(5);
    for (const level of VOCAB_LEVELS) {
      expect(level.words.length).toBe(20);
      const zh = level.words.map((w) => w[1]);
      expect(new Set(zh).size).toBe(level.words.length);
      for (const [en, cn] of level.words) {
        expect(en).toMatch(/^[a-zA-Z]/);
        expect(cn.length).toBeGreaterThan(0);
      }
    }
  });

  it('单位对照表每组都有表头与数据行', () => {
    expect(UNIT_GROUPS.length).toBeGreaterThanOrEqual(4);
    for (const group of UNIT_GROUPS) {
      expect(group.rows.length).toBeGreaterThan(0);
      for (const row of group.rows) {
        expect(row).toHaveLength(3);
        expect(row[0]).toBeTruthy();
      }
    }
  });

  it('数字表、口语短句、动词表齐全', () => {
    expect(NUMBER_TABLE.length).toBeGreaterThanOrEqual(25);
    expect(IRREGULAR_VERBS.length).toBeGreaterThanOrEqual(20);
    for (const verb of IRREGULAR_VERBS) expect(verb).toHaveLength(4);
    expect(ORAL_PHRASES.length).toBeGreaterThanOrEqual(15);
  });

  it('时间表达表含钟点、星期、月份、日期与读数提示', () => {
    const names = TIME_GROUPS.map((g) => g.group);
    for (const name of ['钟点', '星期', '月份', '日期']) expect(names).toContain(name);
    expect(TIME_TIPS.length).toBeGreaterThanOrEqual(4);
    for (const group of TIME_GROUPS) {
      expect(group.rows.length).toBeGreaterThan(0);
      for (const row of group.rows) {
        expect(row).toHaveLength(3);
        expect(row[0]).toBeTruthy();
        expect(row[2]).toBeTruthy();
      }
    }
  });
});

describe('时态转换器', () => {
  it('五类时态各抽 2 题，选项与答案合法且覆盖全部时态', () => {
    const quiz = buildTenseQuiz();
    expect(quiz).toHaveLength(10);
    const seen = new Set<string>();
    for (const q of quiz) {
      expect(q.id).toMatch(/^te\d+$/);
      expect(q.prompt).toContain('___');
      expect(q.options).toHaveLength(4);
      expect(new Set(q.options).size).toBe(4);
      expect(q.answer).toBeGreaterThanOrEqual(0);
      expect(q.answer).toBeLessThan(4);
      expect(q.tense).toBeTruthy();
      seen.add(q.tense);
    }
    expect(seen.size).toBe(TENSE_TYPES.length);
  });
});

describe('单位换算器', () => {
  it('换算系数与基准单位自洽', () => {
    for (const group of CONVERSION_GROUPS) {
      expect(group.units.length).toBeGreaterThanOrEqual(2);
      expect(group.units.some((u) => u.factor === 1)).toBe(true);
    }
  });

  it('长度、重量、容积按倍率换算', () => {
    const length = CONVERSION_GROUPS.find((g) => g.group === '长度')!;
    expect(convertUnit(1, length, 'm', 'cm')).toBeCloseTo(100, 5);
    expect(convertUnit(1, length, 'mi', 'km')).toBeCloseTo(1.609344, 5);
    const weight = CONVERSION_GROUPS.find((g) => g.group === '重量')!;
    expect(convertUnit(1000, weight, 'g', 'kg')).toBeCloseTo(1, 5);
    const volume = CONVERSION_GROUPS.find((g) => g.group === '容积')!;
    expect(convertUnit(1, volume, 'l', 'ml')).toBeCloseTo(1000, 5);
  });

  it('温度使用仿射公式而非倍率，非法输入返回 null', () => {
    const temp = CONVERSION_GROUPS.find((g) => g.group === '温度')!;
    expect(convertUnit(100, temp, 'c', 'f')).toBeCloseTo(212, 5);
    expect(convertUnit(32, temp, 'f', 'c')).toBeCloseTo(0, 5);
    expect(convertUnit(10, temp, 'c', 'c')).toBe(10);
    expect(convertUnit(Number.NaN, temp, 'c', 'f')).toBeNull();
    expect(convertUnit(5, temp, 'c', 'nope')).toBeNull();
    expect(formatConverted(1 / 3)).toBe('0.3333');
  });
});

describe('情景对话与词缀卡', () => {
  it('六个情景对话每轮都有三方台词且中英不为空', () => {
    expect(DIALOGUES.length).toBeGreaterThanOrEqual(6);
    const ids = new Set<string>();
    for (const d of DIALOGUES) {
      expect(ids.has(d.id)).toBe(false);
      ids.add(d.id);
      expect(d.lines.length).toBeGreaterThanOrEqual(3);
      for (const line of d.lines) {
        expect(line.a.length).toBeGreaterThan(0);
        expect(line.b.length).toBeGreaterThan(0);
        expect(line.zh.length).toBeGreaterThan(0);
      }
    }
  });

  it('词缀卡覆盖常见前后缀并带例词', () => {
    expect(AFFIXES.length).toBeGreaterThanOrEqual(10);
    for (const card of AFFIXES) {
      expect(['前缀', '后缀']).toContain(card.type);
      expect(card.examples.length).toBeGreaterThanOrEqual(2);
      for (const [word, zh] of card.examples) {
        expect(word.length).toBeGreaterThan(0);
        expect(zh.length).toBeGreaterThan(0);
      }
    }
  });
});

describe('主题词图鉴', () => {
  it('分类题聚合成多个主题，每题的异类词被标出', () => {
    const atlas = buildThemeAtlas();
    expect(atlas.length).toBeGreaterThanOrEqual(10);
    const total = atlas.reduce((sum, g) => sum + g.words.length, 0);
    expect(total).toBeGreaterThanOrEqual(100);
    for (const group of atlas) {
      expect(group.name.length).toBeGreaterThan(0);
      expect(group.words.some((w) => w.odd)).toBe(true);
      expect(group.words.filter((w) => !w.odd).length).toBeGreaterThanOrEqual(2);
    }
    const animals = atlas.find((g) => g.name === '动物');
    expect(animals).toBeTruthy();
    expect(animals!.words.some((w) => w.en === 'apple' && w.odd)).toBe(true);
  });
});

describe('词汇量测试逻辑', () => {
  it('每级生成的题目数量、选项数与答案索引合法', () => {
    for (let level = 0; level < VOCAB_LEVELS.length; level++) {
      const qs = buildLevelQuestions(level);
      expect(qs.length).toBe(VOCAB_QUESTIONS_PER_LEVEL);
      for (const q of qs) {
        expect(q.options).toHaveLength(4);
        expect(new Set(q.options).size).toBe(4);
        expect(q.answer).toBeGreaterThanOrEqual(0);
        expect(q.answer).toBeLessThan(4);
        expect(q.options[q.answer]).toBe(q.zh);
        expect(q.levelIndex).toBe(level);
      }
    }
  });

  it('估算词汇量随通过级数递增', () => {
    const low = estimateVocab(1, 2);
    const high = estimateVocab(4, 4);
    expect(high.estimate).toBeGreaterThan(low.estimate);
    expect(low.estimate).toBeGreaterThan(0);
    expect(low.verdict).toBeTruthy();
  });
});
