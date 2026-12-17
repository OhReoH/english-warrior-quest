import { activeProfileId, browserStorage, loadUser } from './store';

const KEY = 'english_warrior_playtime_v1';

interface PlaytimeRecord {
  date: string;
  usedMs: number;
}

function todayKey(): string {
  const now = new Date();
  const month = `${now.getMonth() + 1}`.padStart(2, '0');
  const day = `${now.getDate()}`.padStart(2, '0');
  return `${now.getFullYear()}-${month}-${day}`;
}

/** 时长跟档案走：每个孩子一份额度（default 档案沿用基础键，其余带 #id 后缀）。
 *  记录按「档案 + 日期」持久化——切走再切回、来回切换都不会刷新已用完的额度。 */
function profileKey(): string {
  const id = activeProfileId();
  return id === 'default' ? KEY : `${KEY}#${id}`;
}

function load(): PlaytimeRecord {
  try {
    const raw = browserStorage.get(profileKey());
    if (raw) {
      const parsed = JSON.parse(raw) as PlaytimeRecord;
      if (parsed.date === todayKey()) {
        return { date: parsed.date, usedMs: Math.max(0, Number(parsed.usedMs) || 0) };
      }
    }
  } catch {
    // 数据损坏时按新的一天处理
  }
  return { date: todayKey(), usedMs: 0 };
}

export function addPlaytime(ms: number): void {
  if (ms <= 0) return;
  const record = load();
  record.usedMs += ms;
  browserStorage.set(profileKey(), JSON.stringify(record));
}

export interface PlaytimeStatus {
  usedMin: number;
  remainMin: number;
  /** 当前档案的每日上限（分钟），0 = 不限制 */
  limitMin: number;
  unlimited: boolean;
  expired: boolean;
}

export function getPlaytimeStatus(): PlaytimeStatus {
  const record = load();
  const limitMin = loadUser().timeLimitMin;
  if (limitMin <= 0) {
    return { usedMin: Math.floor(record.usedMs / 60000), remainMin: Infinity, limitMin, unlimited: true, expired: false };
  }
  const remainMs = Math.max(0, limitMin * 60_000 - record.usedMs);
  return {
    usedMin: Math.floor(record.usedMs / 60000),
    remainMin: Math.ceil(remainMs / 60000),
    limitMin,
    unlimited: false,
    expired: remainMs <= 0
  };
}
