import { describe, expect, it } from 'vitest';
import readingsData from './readings.json';
import { ITEMS } from './data';

interface ReadingQuestion {
  prompt: string;
  options: string[];
  answer: number;
  /** 判断题标记（tools/add_reading_tf.py 生成） */
  tf?: boolean;
}
interface Reading {
  id: string;
  itemId: string;
  title: string;
  passage: string;
  translation: string;
  words: Array<{ en: string; zh: string }>;
  questions: ReadingQuestion[];
}

const READINGS = readingsData as Reading[];
const ITEM_IDS = new Set(ITEMS.map((item) => item.id));
const STOP = new Set(
  'the a an it is was were he she they we you your his her in on at to of and or but for with that this from as by are be not do does what which who'.split(' ')
);

describe('阅读短文', () => {
  it('至少 40 篇，且 id 不重复', () => {
    expect(READINGS.length).toBeGreaterThanOrEqual(40);
    const ids = READINGS.map((item) => item.id);
    expect(new Set(ids).size, '存在重复的短文 id').toBe(ids.length);
  });

  it('每篇的 itemId 必须是真实道具，否则商店来源与解锁会断', () => {
    const bad = READINGS.filter((item) => !ITEM_IDS.has(item.itemId)).map((item) => `${item.id} -> ${item.itemId}`);
    expect(bad, bad.join('\n')).toEqual([]);
  });

  it('每篇都要有正文、中文翻译、4 个生词和 2–4 道题', () => {
    const bad: string[] = [];
    for (const item of READINGS) {
      const words = item.passage.trim().split(/\s+/).length;
      if (words < 30 || words > 140) bad.push(`${item.id}: 正文 ${words} 词，超出 30–140`);
      if (!item.title.trim()) bad.push(`${item.id}: 缺标题`);
      if (!item.translation.trim()) bad.push(`${item.id}: 缺中文翻译`);
      if (item.words.length !== 4) bad.push(`${item.id}: 生词 ${item.words.length} 个，应为 4`);
      if (item.questions.length < 2 || item.questions.length > 4) bad.push(`${item.id}: 题目 ${item.questions.length} 道`);
      for (const word of item.words) {
        if (!word.en.trim() || !word.zh.trim()) bad.push(`${item.id}: 生词缺字段`);
      }
    }
    expect(bad, bad.join('\n')).toEqual([]);
  });

  it('每题选项不少于 2 个、互不重复，answer 是合法索引', () => {
    const bad: string[] = [];
    for (const item of READINGS) {
      item.questions.forEach((question, index) => {
        const options = question.options;
        if (options.length < 2) bad.push(`${item.id} 第 ${index + 1} 题：选项少于 2 个`);
        if (new Set(options).size !== options.length) bad.push(`${item.id} 第 ${index + 1} 题：选项重复 ${options.join(' | ')}`);
        if (!Number.isInteger(question.answer) || question.answer < 0 || question.answer >= options.length) {
          bad.push(`${item.id} 第 ${index + 1} 题：answer=${question.answer} 越界（共 ${options.length} 项）`);
        }
        // 选项之间不能互为子串，否则玩家要靠运气挑更长的那个
        for (let a = 0; a < options.length; a += 1) {
          for (let b = 0; b < options.length; b += 1) {
            if (a !== b && options[a].length >= 3 && options[b].includes(options[a])) {
              bad.push(`${item.id} 第 ${index + 1} 题：「${options[a]}」是「${options[b]}」的子串`);
            }
          }
        }
      });
    }
    expect(bad, bad.join('\n')).toEqual([]);
  });

  it('可见题面（题干 + 选项）不重复', () => {
    const seen = new Map<string, string>();
    const dup: string[] = [];
    for (const item of READINGS) {
      for (const question of item.questions) {
        const key = `${question.prompt}||${question.options.join('||')}`;
        const first = seen.get(key);
        if (first) dup.push(`${item.id} 与 ${first} 题面完全相同：${question.prompt}`);
        else seen.set(key, item.id);
      }
    }
    expect(dup, dup.join('\n')).toEqual([]);
  });

  it('正确答案内容确实出自短文（不是凭常识猜）', () => {
    const weak: string[] = [];
    for (const item of READINGS) {
      const text = `${item.passage} ${item.title}`.toLowerCase();
      // 生词表也算出处：课后词汇题允许直接用生词
      const vocab = item.words.map((word) => word.en.toLowerCase());
      item.questions.forEach((question, index) => {
        // 主旨/寓意题不要求字面命中
        if (/moral|lesson|learn from|mean/i.test(question.prompt)) return;
        // 中文题干的词汇题（如「苹果」的英文是哪一个）本身不依赖短文
        if (/[\u3400-\u9fff]/.test(question.prompt)) return;
        // 判断题（tf）的选项是 True/False，出处校验对象是题干里引用的句子
        if (question.tf) {
          const quoted = (question.prompt.match(/"([^"]+)"/) ?? [])[1] ?? '';
          const quotedWords = (quoted.toLowerCase().match(/[a-z']+/g) ?? [])
            .filter((word) => word.length >= 3 && !STOP.has(word) && word !== 'not' && word !== 'never' && word !== 'does');
          const hits = quotedWords.filter((word) => text.includes(word) || vocab.includes(word)).length;
          if (quotedWords.length > 0 && hits === 0) {
            weak.push(`${item.id} 第 ${index + 1} 题：判断句「${quoted}」与短文无共同关键词`);
          }
          return;
        }
        const answerWords = (question.options[question.answer].toLowerCase().match(/[a-z']+/g) ?? [])
          .filter((word) => word.length >= 3 && !STOP.has(word));
        const hits = answerWords.filter((word) => text.includes(word) || vocab.includes(word)).length;
        if (answerWords.length > 0 && hits === 0) {
          weak.push(`${item.id} 第 ${index + 1} 题：正确项「${question.options[question.answer]}」在短文中找不到任何关键词`);
        }
      });
    }
    expect(weak, weak.join('\n')).toEqual([]);
  });

  it('正确答案的位置分布不退化（不能集中在同一位）', () => {
    const dist: Record<number, number> = {};
    let total = 0;
    for (const item of READINGS) {
      for (const question of item.questions) {
        dist[question.answer] = (dist[question.answer] ?? 0) + 1;
        total += 1;
      }
    }
    const worst = Math.max(...Object.values(dist)) / total;
    expect(worst, `答案位置过于集中：${JSON.stringify(dist)}`).toBeLessThan(0.4);
  });

  it('五件道具都有短文可解锁', () => {
    const covered = new Set(READINGS.map((item) => item.itemId));
    const missing = ITEMS.filter((item) => !covered.has(item.id)).map((item) => item.id);
    expect(missing, `这些道具没有对应的阅读短文：${missing.join(', ')}`).toEqual([]);
  });
});
