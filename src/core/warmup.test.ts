import { describe, expect, it } from 'vitest';
import { buildWarmupQueue, warmupVerdict } from './warmup';
import { defaultProgress, type Progress } from './store';
import { addWord } from './wordbook';
import { recordWrong, REVIEW_INTERVALS } from './review';
import { BANK } from './questions';

const DAY = 24 * 60 * 60 * 1000;

function pickQuestion(): { id: string; options: string[]; answer: number } {
  const list = BANK.vowel;
  const q = list[0];
  return { id: q.id, options: q.options, answer: q.answer };
}

describe('每日热身队列', () => {
  it('到期错题优先、去重、上限 5 题', () => {
    const p: Progress = defaultProgress();
    const now = Date.now();
    // 6 道到期错题 → 只取 5 道
    for (let i = 0; i < 6; i += 1) {
      const q = BANK.vowel[i];
      recordWrong(p, q, now - (i + 1) * DAY);
    }
    const queue = buildWarmupQueue(p, 5, now);
    expect(queue).toHaveLength(5);
    expect(new Set(queue.map((item) => item.kind === 'question' ? item.entry.id : `word:${item.item.en}`)).size).toBe(5);
  });

  it('昨日答错未到期的题补进队列', () => {
    const p: Progress = defaultProgress();
    const now = Date.now();
    const q = BANK.vowel[0];
    // 昨天中午答错 → dueAt = 今天中午，未到期；lastWrongAt 在昨天
    const yesterdayNoon = new Date(now);
    yesterdayNoon.setHours(12, 0, 0, 0);
    yesterdayNoon.setDate(yesterdayNoon.getDate() - 1);
    recordWrong(p, q, yesterdayNoon.getTime());
    expect(buildWarmupQueue(p, 5, now)).toHaveLength(1);
  });

  it('没有错题时用生词变式补位', () => {
    const p: Progress = defaultProgress();
    const now = Date.now();
    addWord(p, 'apple', '苹果');
    addWord(p, 'dog', '狗');
    addWord(p, 'cat', '猫');
    (p.wordBook ?? []).forEach((w) => { w.dueAt = now - 1000; });
    const queue = buildWarmupQueue(p, 5, now);
    expect(queue.length).toBeGreaterThanOrEqual(3);
    expect(queue.every((item) => item.kind === 'word')).toBe(true);
  });

  it('warmupVerdict 分档文案', () => {
    expect(warmupVerdict(0, 0)).toContain('直接开闯');
    expect(warmupVerdict(5, 5)).toContain('全对');
    expect(warmupVerdict(5, 3)).toContain('3/5');
    expect(warmupVerdict(5, 0)).toContain('没关系');
  });
});
