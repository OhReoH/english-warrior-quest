import { describe, expect, it } from 'vitest';
import { ACHIEVEMENTS, achievementStates, recordNewAchievements } from './achievements';
import { DAY_MS, dayKey } from './review';
import { ROLES } from './data';
import { defaultProgress, type Progress } from './store';

const T0 = Date.parse('2026-12-10T09:00:00+08:00');

function daysAgo(n: number): number {
  return T0 - n * DAY_MS;
}

describe('成就徽章', () => {
  it('徽章定义完整：id 唯一、名称/说明非空、目标值为正', () => {
    const ids = ACHIEVEMENTS.map((a) => a.id);
    expect(new Set(ids).size).toBe(ids.length);
    for (const a of ACHIEVEMENTS) {
      expect(a.name.length).toBeGreaterThan(1);
      expect(a.desc.length).toBeGreaterThan(3);
      expect(a.goal).toBeGreaterThan(0);
    }
  });

  it('每枚徽章都有专属图案：图标名互不相同且都是 bg- 系列', () => {
    const icons = ACHIEVEMENTS.map((a) => a.icon);
    expect(new Set(icons).size).toBe(ACHIEVEMENTS.length);
    expect(icons.every((name) => name.startsWith('bg-'))).toBe(true);
  });

  it('新存档一个徽章都没解锁，但每项进度值都在 0..goal 之间', () => {
    const states = achievementStates(defaultProgress(), T0);
    expect(states).toHaveLength(ACHIEVEMENTS.length);
    for (const state of states) {
      expect(state.unlocked).toBe(false);
      expect(state.value).toBeGreaterThanOrEqual(0);
      expect(state.value).toBeLessThanOrEqual(state.def.goal);
    }
  });

  it('关卡/答题/连对类徽章按数据解锁', () => {
    const p: Progress = {
      ...defaultProgress(),
      bestLevel: 9,
      totalCorrect: 120,
      totalWrong: 40,
      runs: [{ level: 8, correct: 6, wrong: 1, maxCombo: 10, seconds: 50, date: T0 }]
    };
    const map = new Map(achievementStates(p, T0).map((s) => [s.def.id, s]));
    expect(map.get('stage5')?.unlocked).toBe(true);
    expect(map.get('stage5')?.value).toBe(9);
    expect(map.get('stage10')?.unlocked).toBe(false);
    expect(map.get('stage10')?.value).toBe(9);
    expect(map.get('answer100')?.unlocked).toBe(true);
    expect(map.get('answer500')?.unlocked).toBe(false);
    expect(map.get('answer500')?.value).toBe(160);
    expect(map.get('combo10')?.unlocked).toBe(true);
    expect(map.get('heroesAll')?.unlocked).toBe(false);
    expect(map.get('heroesAll')?.value).toBe(ROLES.filter((r) => r.unlockLevel <= 9).length);
  });

  it('阅读徽章兼容老存档（readArticles 里存的是道具 id，该道具下的短文全算读过）', () => {
    const p: Progress = { ...defaultProgress(), readArticles: ['hint', 'shield', 'double', 'heal', 'translate'] };
    const states = achievementStates(p, T0);
    const read10 = states.find((s) => s.def.id === 'read10')!;
    const readAll = states.find((s) => s.def.id === 'readAll')!;
    // 五个道具覆盖了全部短文，老存档按道具判定会一次算满
    expect(read10.value).toBe(10);
    expect(read10.unlocked).toBe(true);
    expect(readAll.value).toBe(readAll.def.goal);
    expect(readAll.unlocked).toBe(true);
  });

  it('连续打卡徽章：今天+过去 6 天都有作答才点亮', () => {
    const fixed: Record<string, { answered: number; correct: number; review: number }> = {};
    for (let i = 0; i < 7; i += 1) fixed[dayKey(daysAgo(i))] = { answered: 1, correct: 1, review: 0 };
    const p: Progress = { ...defaultProgress(), daily: fixed };
    const streak = achievementStates(p, T0).find((s) => s.def.id === 'streak7')!;
    expect(streak.value).toBe(7);
    expect(streak.unlocked).toBe(true);

    // 断一天就掉到 6
    delete fixed[dayKey(daysAgo(3))];
    const broken = achievementStates(p, T0).find((s) => s.def.id === 'streak7')!;
    expect(broken.value).toBe(3); // 最近连续段：今天、昨天、前天
    expect(broken.unlocked).toBe(false);
  });

  it('隐藏成就：连续 30 天与完美一周按派生数据解锁', () => {
    const days: Record<string, { answered: number; correct: number; review: number }> = {};
    for (let i = 0; i < 30; i += 1) {
      days[dayKey(daysAgo(i))] = { answered: 10, correct: 9, review: 0 };
    }
    const p: Progress = { ...defaultProgress(), daily: days };
    const map = new Map(achievementStates(p, T0).map((s) => [s.def.id, s]));
    const s30 = map.get('streak30')!;
    expect(s30.def.hidden).toBe(true);
    expect(s30.value).toBe(30);
    expect(s30.unlocked).toBe(true);
    const pw = map.get('perfectWeek')!;
    expect(pw.def.hidden).toBe(true);
    expect(pw.value).toBe(7);
    expect(pw.unlocked).toBe(true);
  });

  it('完美一周：答对率不足或作答太少都不算高质量日', () => {
    const days: Record<string, { answered: number; correct: number; review: number }> = {};
    // 最近 3 天质量达标，第 4 天答对率 70%，更早的都达标
    for (let i = 0; i < 10; i += 1) {
      days[dayKey(daysAgo(i))] = { answered: 10, correct: i === 3 ? 7 : 9, review: 0 };
    }
    const p: Progress = { ...defaultProgress(), daily: days };
    const pw = achievementStates(p, T0).find((s) => s.def.id === 'perfectWeek')!;
    expect(pw.value).toBe(3); // 断在第 4 天
    expect(pw.unlocked).toBe(false);

    // 作答少于 5 题不算
    const few: Record<string, { answered: number; correct: number; review: number }> = {};
    for (let i = 0; i < 7; i += 1) few[dayKey(daysAgo(i))] = { answered: 3, correct: 3, review: 0 };
    expect(achievementStates({ ...defaultProgress(), daily: few }, T0)
      .find((s) => s.def.id === 'perfectWeek')!.value).toBe(0);
  });

  it('recordNewAchievements 幂等：同一枚徽章不会二次返回', () => {
    const p: Progress = { ...defaultProgress(), bestLevel: 9, totalCorrect: 100 };
    const first = recordNewAchievements(p, T0);
    expect(first.map((a) => a.id).sort()).toEqual(['answer100', 'stage5']);
    expect(p.achievements.sort()).toEqual(['answer100', 'stage5']);

    const second = recordNewAchievements(p, T0);
    expect(second).toHaveLength(0);

    // 数据继续增长时只返回新增的那枚
    p.totalCorrect = 160;
    p.totalWrong = 340;
    const third = recordNewAchievements(p, T0);
    expect(third.map((a) => a.id)).toEqual(['answer500']);
    expect(p.achievements).toHaveLength(3);
  });

  it('老存档（没有 achievements 字段）也能直接记录', () => {
    const legacy = { ...defaultProgress(), bestLevel: 20 } as Omit<Progress, 'achievements'>;
    const fresh = recordNewAchievements(legacy as Progress, T0);
    expect(fresh.map((a) => a.id)).toEqual(['stage5', 'stage10']);
    expect((legacy as Progress).achievements).toEqual(['stage5', 'stage10']);
  });

  it('新增徽章按派生数据解锁：俚语大师 / 零失误 / 大满贯 / 挑战读者 / 词汇新星', () => {
    expect(ACHIEVEMENTS.length).toBeGreaterThanOrEqual(20);
    const p: Progress = {
      ...defaultProgress(),
      bestLevel: 23,
      runs: [{ level: 22, correct: 6, wrong: 0, maxCombo: 6, seconds: 40, date: T0 }],
      dailyTasks: { [dayKey(T0)]: ['answer8', 'review5', 'read1'] },
      challengesDone: 5,
      vocabDone: true
    };
    const map = new Map(achievementStates(p, T0).map((s) => [s.def.id, s]));
    expect(map.get('slangMaster')?.unlocked).toBe(true);
    expect(map.get('perfectRun')?.unlocked).toBe(true);
    expect(map.get('dailySlam')?.unlocked).toBe(true);
    expect(map.get('challengeAce')?.unlocked).toBe(true);
    expect(map.get('vocabChamp')?.unlocked).toBe(true);

    // 反例：wrong>0 的 run 不算零失误；只领 2 个任务不算大满贯
    const notP: Progress = {
      ...defaultProgress(),
      runs: [{ level: 3, correct: 8, wrong: 1, maxCombo: 8, seconds: 40, date: T0 }],
      dailyTasks: { [dayKey(T0)]: ['answer8', 'review5'] },
      challengesDone: 4,
      vocabDone: false
    };
    const nmap = new Map(achievementStates(notP, T0).map((s) => [s.def.id, s]));
    expect(nmap.get('perfectRun')?.unlocked).toBe(false);
    expect(nmap.get('dailySlam')?.unlocked).toBe(false);
    expect(nmap.get('challengeAce')?.value).toBe(4);
    expect(nmap.get('vocabChamp')?.unlocked).toBe(false);
  });
});
