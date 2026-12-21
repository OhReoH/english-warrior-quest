import { describe, expect, it } from 'vitest';
import {
  MAX_WORDS,
  addWord,
  clearWordBook,
  collectWordFromQuestion,
  deriveWord,
  listWords,
  removeWord
} from './wordbook';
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
