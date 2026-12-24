/**
 * 每日热身：闯关前的 5 题小队列。
 * 组成（按优先级填满 5 题）：
 * 1. 到期错题（间隔重复 dueAt 已到，优先最久没见的）；
 * 2. 昨日答错的题（lastWrongAt 在昨天，即使还没到期也提前再见一面）；
 * 3. 生词快闪变式（到期生词的看词选义/看义选词）。
 * 全部答完给一句总结；答错的题照常进间隔重复队列（答错退回第一档）。
 */
import { reviewDue, findBankQuestion, type ReviewEntry } from './review';
import type { Progress, WordEntry } from './store';
import type { Question } from './questions';
import { wordDue } from './wordbook';
import { buildWordQuiz, type WordQuizItem } from './wordquiz';

/** 热身队列里的一道题：题库原题或生词变式题。 */
export type WarmupItem =
  | { kind: 'question'; entry: ReviewEntry; question: Question }
  | { kind: 'word'; item: WordQuizItem };

/** 昨天的 0 点时间戳。 */
function yesterdayStart(now: number): number {
  const d = new Date(now);
  d.setHours(0, 0, 0, 0);
  return d.getTime() - 24 * 60 * 60 * 1000;
}

/** 组热身队列：最多 limit 题（默认 5），去重（同一题只出现一次）。 */
export function buildWarmupQueue(progress: Progress, limit = 5, now = Date.now()): WarmupItem[] {
  const items: WarmupItem[] = [];
  const seen = new Set<string>();

  // 1. 到期错题：最久没见的优先
  const due = reviewDue(progress, now)
    .slice()
    .sort((a, b) => a.lastWrongAt - b.lastWrongAt);
  for (const entry of due) {
    if (items.length >= limit) break;
    const question = findBankQuestion(entry.id);
    if (!question || seen.has(entry.id)) continue;
    seen.add(entry.id);
    items.push({ kind: 'question', entry, question });
  }

  // 2. 昨日答错但尚未到期的题：提前再见一面
  if (items.length < limit) {
    const yStart = yesterdayStart(now);
    const yEnd = yStart + 24 * 60 * 60 * 1000;
    const dueIds = new Set(due.map((entry) => entry.id));
    const yesterdayWrong = (progress.review ?? [])
      .filter((entry) => entry.lastWrongAt >= yStart && entry.lastWrongAt < yEnd && !dueIds.has(entry.id))
      .sort((a, b) => a.lastWrongAt - b.lastWrongAt);
    for (const entry of yesterdayWrong) {
      if (items.length >= limit) break;
      const question = findBankQuestion(entry.id);
      if (!question || seen.has(entry.id)) continue;
      seen.add(entry.id);
      items.push({ kind: 'question', entry, question });
    }
  }

  // 3. 生词变式：补满剩余名额
  if (items.length < limit) {
    const words: WordEntry[] = wordDue(progress, now);
    const quizItems = buildWordQuiz(words, limit - items.length);
    for (const item of quizItems) {
      if (items.length >= limit) break;
      seen.add(`word:${item.en}`);
      items.push({ kind: 'word', item });
    }
  }
  return items;
}

/** 热身总结文案。 */
export function warmupVerdict(total: number, correct: number): string {
  if (total === 0) return '现在没有需要热身的内容，直接开闯吧！';
  if (correct === total) return `热身 ${total} 题全对，状态正好，开闯！`;
  if (correct === 0) return `热身 ${total} 题都没对也没关系——现在记住它们，闯关时再遇见就是复习。`;
  return `热身答对 ${correct}/${total}，错的记住了吗？开闯！`;
}
