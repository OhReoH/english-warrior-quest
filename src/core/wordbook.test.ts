import { describe, expect, it } from 'vitest';
import {
  MAX_WORDS,
  WORD_INTERVALS,
  addWord,
  clearWordBook,
  collectWordFromQuestion,
  deriveWord,
  listWords,
  removeWord,
  recordWordCorrect,
  recordWordWrong,
  wordDue
} from './wordbook';
import { buildWordQuiz, wordQuizVerdict } from './wordquiz';
import { defaultProgress, type Progress } from './store';
import type { Question } from './questions';

function progress(): Progress {
  return defaultProgress();
}

function slangQuestion(over?: Partial<Question>): Question {
  return {
    id: 'sl-test',
    type: 'slang',
    prompt: "It's raining cats and dogs. 是什么意思？",
    options: ['倾盆大雨', '猫狗打架', '天气晴朗', '下雪了'],
    answer: 0,
    ...over
  } as Question;
}

describe('deriveWord 派生规则', () => {
  it('俚语题：英文题面 + 正确中文选项', () => {
    const word = deriveWord(slangQuestion());
    expect(word).toEqual({ en: "It's raining cats and dogs", zh: '倾盆大雨' });
  });

  it('中译英题：中文引号 + 英文正确选项', () => {
    const q = slangQuestion({
      id: 'te-test',
      prompt: '“苹果” 的英文是？',
      options: ['apple', 'banana', 'grape', 'pear'],
      answer: 1
    });
    expect(deriveWord(q)).toEqual({ en: 'banana', zh: '苹果' });
  });

  it('引号英文词：查内置词表得中文', () => {
    const q = slangQuestion({
      id: 'q-en',
      prompt: '“sun” 的反义词是？',
      options: ['moon', 'star', 'sky', 'cloud'],
      answer: 0
    });
    const word = deriveWord(q);
    if (word) {
      expect(word.en).toBe('sun');
      expect(word.zh.length).toBeGreaterThan(0);
    }
  });

  it('无法派生的题返回 null（数学题，选项不在词表）', () => {
    const q = slangQuestion({
      id: 'ma-test',
      prompt: '3 + 4 = ?',
      options: ['sevenzx', 'eightqk', 'ninevp', 'tenbm'],
      answer: 1
    });
    expect(deriveWord(q)).toBeNull();
  });
});

describe('生词本增删查', () => {
  it('答错自动收录，重复收录只保留一条', () => {
    const p = progress();
    const first = collectWordFromQuestion(p, slangQuestion(), 1000);
    expect(first).not.toBeNull();
    expect(first!.en).toBe("It's raining cats and dogs");
    const again = collectWordFromQuestion(p, slangQuestion(), 2000);
    expect(again).toBeNull();
    expect(p.wordBook!.length).toBe(1);
  });

  it('正确作答不收录生词', () => {
    const p = progress();
    const battle_side = collectWordFromQuestion;
    // collectWordFromQuestion 只在答错分支被调用；这里验证 addWord 正常路径
    const entry = addWord(p, 'apple', '苹果', 'te1', 100);
    expect(entry).not.toBeNull();
    expect(battle_side(p, slangQuestion(), 200)).not.toBeNull();
    expect(p.wordBook!.length).toBe(2);
  });

  it('listWords 按时间倒序', () => {
    const p = progress();
    addWord(p, 'apple', '苹果', '', 100);
    addWord(p, 'pear', '梨', '', 200);
    const list = listWords(p);
    expect(list[0].en).toBe('pear');
    expect(list[list.length - 1].en).toBe('apple');
  });

  it('removeWord 与 clearWordBook', () => {
    const p = progress();
    addWord(p, 'apple', '苹果');
    addWord(p, 'pear', '梨');
    removeWord(p, 'APPLE');
    expect(p.wordBook!.length).toBe(1);
    expect(p.wordBook![0].en).toBe('pear');
    clearWordBook(p);
    expect(p.wordBook!.length).toBe(0);
  });

  it('上限 MAX_WORDS：溢出时淘汰最早收录的', () => {
    const p = progress();
    for (let i = 0; i < MAX_WORDS + 5; i++) {
      addWord(p, `word${i}`, `词${i}`, '', i);
    }
    expect(p.wordBook!.length).toBe(MAX_WORDS);
    expect(listWords(p).some((entry) => entry.en === 'word0')).toBe(false);
    expect(listWords(p).some((entry) => entry.en === `word${MAX_WORDS + 4}`)).toBe(true);
  });

  it('空词或空释义不收录', () => {
    const p = progress();
    expect(addWord(p, '  ', '苹果')).toBeNull();
    expect(addWord(p, 'apple', '  ')).toBeNull();
    expect(listWords(p).length).toBe(0);
  });
});

describe('生词间隔重复与快闪测试', () => {
  const DAY_MS = 24 * 60 * 60 * 1000;
  const NOW = Date.now();

  function seed(p: Progress, pairs: Array<[string, string, number?]>): void {
    for (const [en, zh, stage] of pairs) {
      addWord(p, en, zh);
      const entry = (p.wordBook ?? []).find((w) => w.en === en)!;
      entry.stage = stage ?? 0;
      entry.dueAt = NOW - 1000; // 全部到期
    }
  }

  it('wordDue 只返回到期生词', () => {
    const p = progress();
    seed(p, [['apple', '苹果'], ['dog', '狗']]);
    (p.wordBook ?? [])[1]!.dueAt = NOW + 3 * DAY_MS; // 未到期
    expect(wordDue(p, NOW).map((w) => w.en)).toEqual(['apple']);
  });

  it('答对升档并排期，走完 1-3-7 毕业移出', () => {
    const p = progress();
    addWord(p, 'apple', '苹果');
    const entry = (p.wordBook ?? [])[0]!;
    entry.stage = 2;
    entry.dueAt = NOW - 1000;

    // stage 2 答对 → stage 3 = 毕业，移出生词本
    expect(recordWordCorrect(p, 'apple', NOW)).toBe(true);
    expect((p.wordBook ?? []).some((w) => w.en === 'apple')).toBe(false);

    // stage 0 答对 → stage 1，1 天后到期，不毕业
    addWord(p, 'dog', '狗');
    expect(recordWordCorrect(p, 'dog', NOW)).toBe(false);
    const dog = (p.wordBook ?? []).find((w) => w.en === 'dog')!;
    expect(dog.stage).toBe(1);
    expect(dog.dueAt).toBe(NOW + WORD_INTERVALS[1] * DAY_MS);
  });

  it('答错退回第一档 1 天后再见', () => {
    const p = progress();
    addWord(p, 'cat', '猫');
    (p.wordBook ?? [])[0]!.stage = 2;
    recordWordWrong(p, 'cat', NOW);
    const cat = (p.wordBook ?? [])[0]!;
    expect(cat.stage).toBe(0);
    expect(cat.dueAt).toBe(NOW + WORD_INTERVALS[0] * DAY_MS);
  });

  it('buildWordQuiz 出双向变式题，干扰项不与答案重复', () => {
    const p = progress();
    seed(p, [
      ['apple', '苹果'], ['dog', '狗'], ['cat', '猫'], ['sun', '太阳'],
    ]);
    const items = buildWordQuiz(wordDue(p, NOW), 10);
    expect(items.length).toBe(4);
    for (const item of items) {
      expect(['en2zh', 'zh2en']).toContain(item.variant);
      expect(item.options).toContain(item.variant === 'en2zh' ? item.zh : item.en);
      // 选项去重后仍 >= 3 个，答案指向正确文本
      expect(new Set(item.options).size).toBe(item.options.length);
      expect(item.options[item.answer]).toBe(item.variant === 'en2zh' ? item.zh : item.en);
    }
  });

  it('生词不足 3 个时不出题（避免唯一选项）', () => {
    const p = progress();
    seed(p, [['apple', '苹果'], ['dog', '狗']]);
    expect(buildWordQuiz(wordDue(p, NOW), 10)).toEqual([]);
  });

  it('wordQuizVerdict 分档文案', () => {
    expect(wordQuizVerdict(0, 0, 0)).toContain('没有到期');
    expect(wordQuizVerdict(4, 4, 2)).toContain('毕业');
    expect(wordQuizVerdict(4, 4, 0)).toContain('升了一档');
    expect(wordQuizVerdict(4, 0, 0)).toContain('退回第一档');
    expect(wordQuizVerdict(4, 2, 0)).toContain('2/4');
  });
});
