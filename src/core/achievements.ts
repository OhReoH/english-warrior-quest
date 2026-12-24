import type { IconName } from '../icons';
import { ROLES } from './data';
import readingsData from './readings.json';
import { DAY_MS, dayKey, daysLearnedTotal, reviewMastered, streakDays } from './review';
import type { Progress } from './store';

interface ReadingLite { id: string; itemId: string }
const READINGS = readingsData as ReadingLite[];

/**
 * 成就徽章：全部由 progress 里已有的数据派生（关卡、答题数、连对、阅读、
 * 错题掌握、打卡天数），不新增独立存储。解锁记录存在 progress.achievements，
 * 只用于「哪些是这次新解锁的」提示；徽章状态本身永远可从进度重算，幂等。
 */

export interface AchievementDef {
  id: string;
  name: string;
  desc: string;
  icon: IconName;
  /** 达成条件的目标值（展示用） */
  goal: number;
  /** 从进度计算当前值（封顶到 goal，避免进度条超界） */
  value: (progress: Progress, now: number) => number;
  /** 隐藏成就：未解锁时界面不暴露名称与条件，只显示「???」 */
  hidden?: boolean;
}

const clamp = (n: number, goal: number) => Math.max(0, Math.min(n, goal));

export const ACHIEVEMENTS: AchievementDef[] = [
  {
    id: 'stage5',
    name: '闯关达人',
    desc: '抵达第 9 关，闯过翻译关',
    icon: 'bg-stage5',
    goal: 9,
    value: (p) => clamp(p.bestLevel, 9)
  },
  {
    id: 'stage10',
    name: '勇士传说',
    desc: '抵达第 20 关，闯过全部单项关卡',
    icon: 'bg-stage10',
    goal: 20,
    value: (p) => clamp(p.bestLevel, 20)
  },
  {
    id: 'answer100',
    name: '百题斩',
    desc: '累计答对 100 道题',
    icon: 'bg-answer100',
    goal: 100,
    value: (p) => clamp(p.totalCorrect, 100)
  },
  {
    id: 'answer500',
    name: '题海泛舟',
    desc: '累计作答 500 道题',
    icon: 'bg-answer500',
    goal: 500,
    value: (p) => clamp(p.totalCorrect + p.totalWrong, 500)
  },
  {
    id: 'combo10',
    name: '连击大师',
    desc: '单局连对 10 题',
    icon: 'bg-combo10',
    goal: 10,
    value: (p) => clamp(p.runs.reduce((max, run) => Math.max(max, run.maxCombo || 0), 0), 10)
  },
  {
    id: 'read10',
    name: '小书虫',
    desc: '读完 10 篇短文',
    icon: 'bg-read10',
    goal: 10,
    value: (p) => clamp(countReadArticles(p), 10)
  },
  {
    id: 'readAll',
    name: '阅读家',
    desc: `读完全部 ${READINGS.length} 篇短文`,
    icon: 'bg-readAll',
    goal: READINGS.length,
    value: (p) => clamp(countReadArticles(p), READINGS.length)
  },
  {
    id: 'review10',
    name: '温故知新',
    desc: '错题本里 10 道题完全掌握',
    icon: 'bg-review10',
    goal: 10,
    value: (p) => clamp(reviewMastered(p).length, 10)
  },
  {
    id: 'streak7',
    name: '七日之火',
    desc: '连续打卡学习 7 天',
    icon: 'bg-streak7',
    goal: 7,
    value: (p, now) => clamp(streakDays(p, now), 7)
  },
  {
    id: 'days30',
    name: '月度坚持',
    desc: '累计 30 天学习打卡',
    icon: 'bg-days30',
    goal: 30,
    value: (p) => clamp(daysLearnedTotal(p), 30)
  },
  {
    id: 'heroesAll',
    name: '英雄全录',
    desc: `解锁全部 ${ROLES.length} 位英雄`,
    icon: 'bg-heroesAll',
    goal: ROLES.length,
    value: (p) => clamp(ROLES.filter((r) => p.bestLevel >= r.unlockLevel).length, ROLES.length)
  },
  {
    id: 'slangMaster',
    name: '俚语大师',
    desc: '闯过俚语关，抵达第 23 关',
    icon: 'bg-slang',
    goal: 23,
    value: (p) => clamp(p.bestLevel, 23)
  },
  {
    id: 'perfectRun',
    name: '零失误通关',
    desc: '一局答对 5 题以上且一道都不答错',
    icon: 'bg-perfect',
    goal: 1,
    value: (p) => (p.runs.some((run) => run.wrong === 0 && run.correct >= 5) ? 1 : 0)
  },
  {
    id: 'combo20',
    name: '连击宗师',
    desc: '单局连对 20 题',
    icon: 'bg-combo20',
    goal: 20,
    value: (p) => clamp(p.runs.reduce((max, run) => Math.max(max, run.maxCombo || 0), 0), 20)
  },
  {
    id: 'correct500',
    name: '五百斩',
    desc: '累计答对 500 道题',
    icon: 'bg-correct500',
    goal: 500,
    value: (p) => clamp(p.totalCorrect, 500)
  },
  {
    id: 'read20',
    name: '小小书迷',
    desc: '读完 20 篇短文',
    icon: 'bg-read20',
    goal: 20,
    value: (p) => clamp(countReadArticles(p), 20)
  },
  {
    id: 'review50',
    name: '错题克星',
    desc: '错题本里 50 道题完全掌握',
    icon: 'bg-review50',
    goal: 50,
    value: (p) => clamp(reviewMastered(p).length, 50)
  },
  {
    id: 'streak14',
    name: '两周之火',
    desc: '连续打卡学习 14 天',
    icon: 'bg-streak14',
    goal: 14,
    value: (p, now) => clamp(streakDays(p, now), 14)
  },
  {
    id: 'dailySlam',
    name: '每日大满贯',
    desc: '同一天领完全部 3 个每日任务奖励',
    icon: 'bg-dailySlam',
    goal: 1,
    value: (p) => (Object.values(p.dailyTasks ?? {}).some((claimed) => claimed.length >= 3) ? 1 : 0)
  },
  {
    id: 'challengeAce',
    name: '挑战读者',
    desc: '完成 5 次关卡阅读挑战',
    icon: 'bg-challenge',
    goal: 5,
    value: (p) => clamp(p.challengesDone ?? 0, 5)
  },
  {
    id: 'vocabChamp',
    name: '词汇新星',
    desc: '在百宝箱完成一次词汇量测试',
    icon: 'bg-vocab',
    goal: 1,
    value: (p) => (p.vocabDone ? 1 : 0)
  },
  {
    id: 'streak30',
    name: '一月不熄',
    desc: '连续打卡学习 30 天',
    icon: 'bg-streak30',
    goal: 30,
    hidden: true,
    value: (p, now) => clamp(streakDays(p, now), 30)
  },
  {
    id: 'perfectWeek',
    name: '完美一周',
    desc: '连续 7 天每天答对率都达到 80%',
    icon: 'bg-perfectWeek',
    goal: 7,
    hidden: true,
    value: (p, now) => clamp(perfectStreak(p, now), 7)
  },
  {
    id: 'constAll',
    name: '集齐十二星座',
    desc: '击败全部 12 只星座怪兽',
    icon: 'bg-constAll',
    goal: 12,
    value: (p) => clamp((p.constellationKills ?? []).length, 12)
  }
];

/**
 * 连续「高质量学习日」天数：当天作答≥5 题且答对率≥80%。
 * 今天若还不达标，从昨天往前数（与 streakDays 节奏一致，不因当天未学而清零）。
 */
function perfectStreak(progress: Progress, now: number): number {
  const daily = progress.daily ?? {};
  const good = (key: string) => {
    const stat = daily[key];
    return !!stat && stat.answered >= 5 && stat.correct / stat.answered >= 0.8;
  };
  let cursor = now;
  if (!good(dayKey(cursor))) cursor -= DAY_MS;
  if (!good(dayKey(cursor))) return 0;
  let streak = 0;
  while (good(dayKey(cursor))) {
    streak += 1;
    cursor -= DAY_MS;
    if (streak > 3650) break;
  }
  return streak;
}

/** 已读短文数：新存档记短文 id，老存档可能只有道具 id，两代 key 都要数。 */
function countReadArticles(progress: Progress): number {
  const readIds = new Set<string>();
  for (const article of READINGS) {
    if (progress.readArticles.includes(article.id) || progress.readArticles.includes(article.itemId)) {
      readIds.add(article.id);
    }
  }
  return readIds.size;
}

export interface AchievementState {
  def: AchievementDef;
  value: number;
  unlocked: boolean;
}

/** 徽章全集 + 当前进度值，顺序保持定义顺序（界面网格稳定不跳位）。 */
export function achievementStates(progress: Progress, now = Date.now()): AchievementState[] {
  return ACHIEVEMENTS.map((def) => {
    const value = def.value(progress, now);
    return { def, value, unlocked: value >= def.goal };
  });
}

/**
 * 把已达成但尚未记录的徽章写入 progress.achievements，返回本次新解锁的定义。
 * 幂等：重复调用不会再次返回同一枚徽章；调用方负责 saveProgress。
 */
export function recordNewAchievements(progress: Progress, now = Date.now()): AchievementDef[] {
  if (!Array.isArray(progress.achievements)) progress.achievements = [];
  const recorded = new Set(progress.achievements);
  const fresh = achievementStates(progress, now)
    .filter((state) => state.unlocked && !recorded.has(state.def.id))
    .map((state) => state.def);
  for (const def of fresh) progress.achievements.push(def.id);
  return fresh;
}
