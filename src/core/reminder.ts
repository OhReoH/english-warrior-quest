/**
 * 每日闯关提醒：Notification 权限申请 + 本地定时触发。
 * 设计（零后端）：
 * - 权限与开关存 localStorage（ew-reminder-enabled / ew-reminder-hour）。
 * - 页面打开期间用 setTimeout 在到达设定时刻时弹一条通知（当天已弹过则跳过）；
 * - PWA 安装到桌面后配合 SW 展示通知；iOS 主屏模式下通知能力受限，如实降级为仅前台提醒。
 * 纯逻辑（shouldFireToday / nextTriggerDelay）可单测。
 */

export const REMINDER_ENABLED_KEY = 'ew-reminder-enabled';
export const REMINDER_HOUR_KEY = 'ew-reminder-hour';
export const REMINDER_FIRED_KEY = 'ew-reminder-fired';
export const REMINDER_TITLE = '英语勇士等你来闯关';
export const REMINDER_BODY = '今天还没打卡，怪物正在关卡里等着你！';

export function notificationsSupported(): boolean {
  return typeof window !== 'undefined' && 'Notification' in window;
}

export function reminderEnabled(): boolean {
  return localStorage.getItem(REMINDER_ENABLED_KEY) === '1';
}

export function reminderHour(): number {
  const raw = localStorage.getItem(REMINDER_HOUR_KEY);
  if (raw === null) return 19;
  const n = Number(raw);
  return Number.isInteger(n) && n >= 0 && n <= 23 ? n : 19;
}

export function setReminderEnabled(enabled: boolean): void {
  if (enabled) localStorage.setItem(REMINDER_ENABLED_KEY, '1');
  else localStorage.removeItem(REMINDER_ENABLED_KEY);
}

export function setReminderHour(hour: number): void {
  const h = Math.min(23, Math.max(0, Math.round(hour)));
  localStorage.setItem(REMINDER_HOUR_KEY, String(h));
}

/**
 * 今天这个时刻是否应该弹提醒：
 * - 已开开关；
 * - 当前时刻 >= 设定时刻；
 * - 今天（按自然日）还没弹过。
 */
export function shouldFireToday(
  now: Date,
  hour: number,
  enabled: boolean,
  firedDay: string | null
): boolean {
  if (!enabled) return false;
  if (now.getHours() < hour) return false;
  const today = `${now.getFullYear()}-${now.getMonth() + 1}-${now.getDate()}`;
  return firedDay !== today;
}

/** 距下一次检查的毫秒数（每分钟检查一次足够）。 */
export function nextCheckDelayMs(now: Date): number {
  const next = new Date(now);
  next.setSeconds(0, 0);
  next.setMinutes(next.getMinutes() + 1);
  return Math.max(1000, next.getTime() - now.getTime());
}

export async function requestReminderPermission(): Promise<boolean> {
  if (!notificationsSupported()) return false;
  if (Notification.permission === 'granted') return true;
  if (Notification.permission === 'denied') return false;
  const result = await Notification.requestPermission();
  return result === 'granted';
}

export function fireReminder(): void {
  if (!notificationsSupported() || Notification.permission !== 'granted') return;
  const today = `${new Date().getFullYear()}-${new Date().getMonth() + 1}-${new Date().getDate()}`;
  localStorage.setItem(REMINDER_FIRED_KEY, today);
  try {
    new Notification(REMINDER_TITLE, { body: REMINDER_BODY, icon: '/icon.png' });
  } catch {
    // 部分环境（iOS 主屏）不允许构造 Notification，静默降级
  }
}

/** 启动定时器：页面存续期间每分钟检查一次是否到达提醒时刻。 */
export function startReminderTimer(): void {
  const check = (): void => {
    if (shouldFireToday(new Date(), reminderHour(), reminderEnabled(), localStorage.getItem(REMINDER_FIRED_KEY))) {
      fireReminder();
    }
    window.setTimeout(check, nextCheckDelayMs(new Date()));
  };
  window.setTimeout(check, nextCheckDelayMs(new Date()));
}
