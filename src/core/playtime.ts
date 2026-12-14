import { browserStorage } from './store';

const KEY = 'english_warrior_playtime_v1';
const DAILY_MS = 30 * 60 * 1000;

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

function load(): PlaytimeRecord {
  try {
    const raw = browserStorage.get(KEY);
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
  browserStorage.set(KEY, JSON.stringify(record));
}

export function getPlaytimeStatus(): { usedMin: number; remainMin: number; expired: boolean } {
  const record = load();
  const remainMs = Math.max(0, DAILY_MS - record.usedMs);
  return {
    usedMin: Math.floor(record.usedMs / 60000),
    remainMin: Math.ceil(remainMs / 60000),
    expired: remainMs <= 0
  };
}
