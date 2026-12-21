/**
 * 家长周报：近 7 天（含今天）的学习数据汇总，全部从 Progress 派生，不新增存档字段。
 * - 每日明细：作答 / 答对 / 复习 / 阅读
 - 周汇总：作答总数、答对率、学习天数、新增生词、新读短文
 * - 鼓励语：按数据给一句给家长看的总结
 */
import type { Progress } from './store';
import { dayKey, recentDays, type DailyStat } from './review';
import { listWords } from './wordbook';

export interface WeeklyDay {
  key: string;
  label: string;
  stat: DailyStat;
}

export interface WeeklyReport {
  days: WeeklyDay[];
  answered: number;
  correct: number;
  accuracy: number;
  daysLearned: number;
  reviewCount: number;
  readCount: number;
  newWords: number;
  /** 与上一个 7 天对比的作答变化（正数=更多） */
  answeredDelta: number;
  comment: string;
}

const WEEK = 7;

function windowSum(progress: Progress, startKey: string, endKey: string): { answered: number; correct: number; review: number; read: number } {
  let answered = 0, correct = 0, review = 0, read = 0;
  for (const [key, stat] of Object.entries(progress.daily ?? {})) {
    if (key < startKey || key > endKey) continue;
    answered += stat.answered ?? 0;
    correct += stat.correct ?? 0;
    review += stat.review ?? 0;
    read += stat.read ?? 0;
  }
  return { answered, correct, review, read };
}

/** 近 7 天周报。now 供测试注入时间。 */
export function weeklyReport(progress: Progress, now = Date.now()): WeeklyReport {
  const days: WeeklyDay[] = recentDays(progress, WEEK, now).map(({ key, stat }) => {
    const [, month, day] = key.split('-');
    return { key, label: `${Number(month)}/${Number(day)}`, stat };
  });
  const firstKey = days[0]?.key ?? dayKey(now);
  const lastKey = days[days.length - 1]?.key ?? dayKey(now);
  const sum = windowSum(progress, firstKey, lastKey);

  // 上一个 7 天：取今天往前推 14~8 天的窗口
  const prevEnd = now - 7 * 24 * 60 * 60 * 1000;
  const prevStart = now - 14 * 24 * 60 * 60 * 1000;
  const prev = windowSum(progress, dayKey(prevStart), dayKey(prevEnd));

  const accuracy = sum.answered ? Math.round((sum.correct / sum.answered) * 100) : 0;
  const daysLearned = days.filter((d) => d.stat.answered > 0).length;
  const cutoff = now - 7 * 24 * 60 * 60 * 1000;
  const newWords = listWords(progress).filter((entry) => entry.addedAt >= cutoff).length;
  const answeredDelta = sum.answered - prev.answered;

  let comment: string;
  if (sum.answered === 0) {
    comment = '这 7 天还没有答题记录。和孩子一起玩一局闯关，报告就会有内容啦。';
  } else if (daysLearned >= 6 && accuracy >= 80) {
    comment = '几乎天天练习，答对率也很高，学习习惯非常棒，可以适当加新挑战了。';
  } else if (accuracy >= 70) {
    comment = '这周状态不错，正确率稳定。继续保持每天一小局的节奏。';
  } else if (daysLearned >= 4) {
    comment = '出勤很好，正确率还有空间。可以去百宝箱翻翻错题闪卡，把错题变熟。';
  } else {
    comment = '这周练习不多。短小的每日一局比周末突击更有效，试试固定睡前 10 分钟。';
  }

  return {
    days,
    answered: sum.answered,
    correct: sum.correct,
    accuracy,
    daysLearned,
    reviewCount: sum.review,
    readCount: sum.read,
    newWords,
    answeredDelta,
    comment
  };
}
