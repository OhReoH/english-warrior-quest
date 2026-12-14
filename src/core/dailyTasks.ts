/**
 * 每日任务：每天 3 个小目标，完成后可领取道具奖励（每个目标每天限领一次）。
 *
 * 完成值全部从 progress.daily[今天] 的 DailyStat 派生（correct / review / read），
 * 不新增独立计数；领取记录存 progress.dailyTasks[dayKey]，日期键切换即自动重置。
 */
import type { IconName } from '../icons';
import type { Progress } from './store';
import { grantItem, saveProgress } from './store';
import { dayKey, todayStat } from './review';

export interface DailyTaskDef {
  id: string;
  name: string;
  desc: string;
  icon: IconName;
  goal: number;
  /** 今天已完成的数量（封顶 goal） */
  value: (progress: Progress, now: number) => number;
  /** 领取奖励发放的道具 id 与数量 */
  rewardItem: string;
}

function clamp(value: number, max: number): number {
  return Math.max(0, Math.min(max, Math.floor(value || 0)));
}

export const DAILY_TASKS: DailyTaskDef[] = [
  {
    id: 'answer8',
    name: '答对 8 题',
    desc: '今天在闯关或复习中答对 8 道题',
    icon: 'sword',
    goal: 8,
    value: (p, now) => clamp(todayStat(p, now).correct, 8),
    rewardItem: 'heal'
  },
  {
    id: 'review5',
    name: '复习 5 道错题',
    desc: '在错题本或闯关回炉中完成 5 道复习题',
    icon: 'magnifier',
    goal: 5,
    value: (p, now) => clamp(todayStat(p, now).review, 5),
    rewardItem: 'shield'
  },
  {
    id: 'read1',
    name: '读 1 篇短文',
    desc: '今天读通一篇阅读短文（答对全部小题）',
    icon: 'book',
    goal: 1,
    value: (p, now) => clamp(todayStat(p, now).read ?? 0, 1),
    rewardItem: 'double'
  }
];

export interface DailyTaskState {
  def: DailyTaskDef;
  value: number;
  done: boolean;
  claimed: boolean;
}

function ensureClaims(progress: Progress, key: string): string[] {
  if (!progress.dailyTasks || typeof progress.dailyTasks !== 'object' || Array.isArray(progress.dailyTasks)) {
    progress.dailyTasks = {};
  }
  if (!Array.isArray(progress.dailyTasks[key])) progress.dailyTasks[key] = [];
  return progress.dailyTasks[key];
}

export function dailyTaskStates(progress: Progress, now = Date.now()): DailyTaskState[] {
  const claimed = new Set(ensureClaims(progress, dayKey(now)));
  return DAILY_TASKS.map((def) => {
    const value = def.value(progress, now);
    return { def, value, done: value >= def.goal, claimed: claimed.has(def.id) };
  });
}

/**
 * 领取某个每日任务的奖励。幂等：未完成不发放；同一任务同一天只能领一次。
 * 成功返回 true（已 saveProgress），否则 false。
 */
export function claimDailyTask(progress: Progress, taskId: string, now = Date.now()): boolean {
  const def = DAILY_TASKS.find((d) => d.id === taskId);
  if (!def) return false;
  const claims = ensureClaims(progress, dayKey(now));
  if (claims.includes(taskId)) return false;
  if (def.value(progress, now) < def.goal) return false;
  claims.push(taskId);
  grantItem(progress, def.rewardItem, 1);
  saveProgress(progress);
  return true;
}
