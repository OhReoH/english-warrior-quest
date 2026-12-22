/** 每日提醒纯逻辑单测。 */
import { describe, expect, it } from 'vitest';
import {
  nextCheckDelayMs,
  REMINDER_ENABLED_KEY,
  REMINDER_FIRED_KEY,
  REMINDER_HOUR_KEY,
  reminderEnabled,
  reminderHour,
  setReminderEnabled,
  setReminderHour,
  shouldFireToday
} from './reminder';

function stubStorage(): void {
  const m = new Map<string, string>();
  (globalThis as Record<string, unknown>).localStorage = {
    getItem: (k: string) => m.get(k) ?? null,
    setItem: (k: string, v: string) => void m.set(k, v),
    removeItem: (k: string) => void m.delete(k)
  };
}

const at = (h: number, m = 0) => new Date(2026, 11, 22, h, m);

describe('shouldFireToday', () => {
  it('未开启不弹', () => {
    expect(shouldFireToday(at(20), 19, false, null)).toBe(false);
  });

  it('未到设定时刻不弹，到达后弹', () => {
    expect(shouldFireToday(at(18, 59), 19, true, null)).toBe(false);
    expect(shouldFireToday(at(19, 0), 19, true, null)).toBe(true);
    expect(shouldFireToday(at(21, 30), 19, true, null)).toBe(true);
  });

  it('今天已弹过不重复弹，隔天再弹', () => {
    expect(shouldFireToday(at(20), 19, true, '2026-12-22')).toBe(false);
    expect(shouldFireToday(at(20), 19, true, '2026-12-21')).toBe(true);
  });
});

describe('localStorage 开关与时刻', () => {
  it('默认关闭、默认 19 点', () => {
    stubStorage();
    expect(reminderEnabled()).toBe(false);
    expect(reminderHour()).toBe(19);
  });

  it('开关与时刻存取、越界收敛', () => {
    stubStorage();
    setReminderEnabled(true);
    expect(localStorage.getItem(REMINDER_ENABLED_KEY)).toBe('1');
    setReminderHour(8);
    expect(reminderHour()).toBe(8);
    setReminderHour(30);
    expect(reminderHour()).toBe(23);
    setReminderHour(-3);
    expect(reminderHour()).toBe(0);
  });
});

describe('nextCheckDelayMs', () => {
  it('始终为正且不超过约 61 秒', () => {
    const delay = nextCheckDelayMs(at(10, 30));
    expect(delay).toBeGreaterThan(0);
    expect(delay).toBeLessThanOrEqual(61_000);
  });
});
