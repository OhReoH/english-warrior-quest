import { beforeEach, describe, expect, it } from 'vitest';
import { DAILY_TASKS, claimDailyTask, dailyTaskStates } from './dailyTasks';
import { dayKey, recordDailyAnswer, recordDailyRead } from './review';
import {
  PROGRESS_KEY,
  browserStorage,
  defaultProgress,
  loadProgress,
  saveProgress
} from './store';

const NOW = Date.UTC(2026, 11, 13, 12, 0, 0); // 2026-12-13 中午（本地时区无关，dayKey 用同一 now）

function wipe(): void {
  browserStorage.remove(PROGRESS_KEY);
}

describe('每日任务', () => {
  beforeEach(wipe);

  it('定义完整：3 个任务、id 唯一、奖励是合法道具、图标齐全', () => {
    expect(DAILY_TASKS).toHaveLength(3);
    const ids = new Set(DAILY_TASKS.map((t) => t.id));
    expect(ids.size).toBe(3);
    const itemIds = new Set(['hint', 'shield', 'double', 'heal', 'translate']);
    for (const def of DAILY_TASKS) {
      expect(itemIds.has(def.rewardItem)).toBe(true);
      expect(def.goal).toBeGreaterThan(0);
      expect(typeof def.value).toBe('function');
    }
  });

  it('新存档三项都是 0/目标，未完成未领取', () => {
    const progress = defaultProgress();
    const states = dailyTaskStates(progress, NOW);
    expect(states.map((s) => s.value)).toEqual([0, 0, 0]);
    expect(states.every((s) => !s.done && !s.claimed)).toBe(true);
  });

  it('答题/复习/阅读自然驱动三项进度', () => {
    const progress = defaultProgress();
    for (let i = 0; i < 8; i += 1) recordDailyAnswer(progress, { correct: true, review: false }, NOW);
    for (let i = 0; i < 5; i += 1) recordDailyAnswer(progress, { correct: i % 2 === 0, review: true }, NOW);
    recordDailyRead(progress, NOW);
    const states = dailyTaskStates(progress, NOW);
    const byId = Object.fromEntries(states.map((s) => [s.def.id, s]));
    expect(byId.answer8.value).toBe(8);
    expect(byId.answer8.done).toBe(true);
    expect(byId.review5.value).toBe(5);
    expect(byId.review5.done).toBe(true);
    expect(byId.read1.value).toBe(1);
    expect(byId.read1.done).toBe(true);
  });

  it('值封顶：超额作答不会超过目标数', () => {
    const progress = defaultProgress();
    for (let i = 0; i < 30; i += 1) recordDailyAnswer(progress, { correct: true, review: true }, NOW);
    recordDailyRead(progress, NOW);
    recordDailyRead(progress, NOW);
    const states = dailyTaskStates(progress, NOW);
    expect(states.map((s) => s.value)).toEqual([8, 5, 1]);
  });

  it('未完成不能领取；完成后领取发放道具并写存档', () => {
    const progress = defaultProgress();
    expect(claimDailyTask(progress, 'answer8', NOW)).toBe(false);
    expect(progress.inventory.heal).toBe(0);

    for (let i = 0; i < 8; i += 1) recordDailyAnswer(progress, { correct: true, review: false }, NOW);
    saveProgress(progress);
    expect(claimDailyTask(progress, 'answer8', NOW)).toBe(true);
    expect(progress.inventory.heal).toBe(1);
    expect(progress.dailyTasks[dayKey(NOW)]).toEqual(['answer8']);

    // 重新读档确认已持久化
    const reloaded = loadProgress();
    expect(reloaded.inventory.heal).toBe(1);
    expect(reloaded.dailyTasks[dayKey(NOW)]).toEqual(['answer8']);
  });

  it('领取幂等：同一任务同一天只能领一次', () => {
    const progress = defaultProgress();
    for (let i = 0; i < 8; i += 1) recordDailyAnswer(progress, { correct: true, review: false }, NOW);
    expect(claimDailyTask(progress, 'answer8', NOW)).toBe(true);
    expect(claimDailyTask(progress, 'answer8', NOW)).toBe(false);
    expect(progress.inventory.heal).toBe(1);
    expect(progress.dailyTasks[dayKey(NOW)]).toEqual(['answer8']);
  });

  it('跨天自动重置：昨天领过不影响今天', () => {
    const yesterday = NOW - 24 * 60 * 60 * 1000;
    const progress = defaultProgress();
    for (let i = 0; i < 8; i += 1) recordDailyAnswer(progress, { correct: true, review: false }, yesterday);
    expect(claimDailyTask(progress, 'answer8', yesterday)).toBe(true);

    // 今天还没答题：未完成，也不能领
    const states = dailyTaskStates(progress, NOW);
    expect(states.find((s) => s.def.id === 'answer8')?.value).toBe(0);
    expect(claimDailyTask(progress, 'answer8', NOW)).toBe(false);

    // 今天重新答满 8 题后可以再领一次
    for (let i = 0; i < 8; i += 1) recordDailyAnswer(progress, { correct: true, review: false }, NOW);
    expect(claimDailyTask(progress, 'answer8', NOW)).toBe(true);
    expect(progress.inventory.heal).toBe(2);
    expect(progress.dailyTasks[dayKey(yesterday)]).toEqual(['answer8']);
    expect(progress.dailyTasks[dayKey(NOW)]).toEqual(['answer8']);
  });

  it('老存档没有 dailyTasks 字段：加载补默认、领取不报错', () => {
    // 模拟旧版本写下的存档：序列化时去掉 dailyTasks
    const raw = defaultProgress() as unknown as Record<string, unknown>;
    delete raw.dailyTasks;
    const legacy = JSON.stringify(raw);
    expect(legacy).not.toContain('dailyTasks');
    browserStorage.set(PROGRESS_KEY, legacy);
    const progress = loadProgress();
    expect(progress.dailyTasks).toEqual({});
    for (let i = 0; i < 8; i += 1) recordDailyAnswer(progress, { correct: true, review: false }, NOW);
    expect(claimDailyTask(progress, 'answer8', NOW)).toBe(true);
  });

  it('未知任务 id 领取返回 false，不改动任何数据', () => {
    const progress = defaultProgress();
    expect(claimDailyTask(progress, 'nope', NOW)).toBe(false);
    expect(progress.dailyTasks).toEqual({});
  });
});
