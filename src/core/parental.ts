/**
 * 家长 PIN 锁：保护敏感设置（每日限时、重置进度、导入存档、删除档案），
 * 防止孩子自己放开游戏时长或清掉进度。字体、音效、高对比度等无害设置不锁。
 *
 * - PIN 全局存储（所有档案共享一个），存哈希而非明文，避免孩子从 localStorage 直接看到；
 * - 解锁状态只在内存里，刷新页面后重新上锁（本地应用无法做到真正安全，够用即可）；
 * - 首次设置不需验证；修改 PIN / 关闭家长锁需先验证当前 PIN。
 */
import { browserStorage } from './store';

export const PARENT_PIN_KEY = 'english_warrior_parent_pin_v1';
export const PIN_LENGTH = 4;

/** 简单字符串哈希（djb2），仅用于避免明文存储，不用于安全加密。 */
function hashPin(pin: string): string {
  let hash = 5381;
  for (let i = 0; i < pin.length; i++) {
    hash = ((hash << 5) + hash + pin.charCodeAt(i)) >>> 0;
  }
  return `h${hash.toString(36)}`;
}

export function isValidPin(pin: string): boolean {
  return /^\d{4}$/.test(pin);
}

/** 是否已启用家长锁。 */
export function hasParentLock(): boolean {
  return Boolean(browserStorage.get(PARENT_PIN_KEY));
}

/** 设置/更换 PIN（调用方需先验证旧 PIN，首次设置除外）。 */
export function setParentPin(pin: string): void {
  if (!isValidPin(pin)) throw new Error('PIN 必须是 4 位数字');
  browserStorage.set(PARENT_PIN_KEY, hashPin(pin));
}

/** 关闭家长锁。返回是否成功（PIN 错误时不关闭）。 */
export function disableParentLock(pin: string): boolean {
  if (!verifyPin(pin)) return false;
  browserStorage.remove(PARENT_PIN_KEY);
  return true;
}

/** 校验 PIN 是否正确。 */
export function verifyPin(pin: string): boolean {
  const stored = browserStorage.get(PARENT_PIN_KEY);
  return Boolean(stored && hashPin(pin) === stored);
}

let unlocked = false;

/** 当前会话是否已解锁。 */
export function isParentUnlocked(): boolean {
  return unlocked;
}

/** 用 PIN 解锁；无锁时直接视为已解锁。 */
export function unlockParent(pin: string): boolean {
  if (!hasParentLock()) {
    unlocked = true;
    return true;
  }
  if (verifyPin(pin)) {
    unlocked = true;
    return true;
  }
  return false;
}

/** 重新上锁（刷新页面会自然重新上锁）。 */
export function lockParent(): void {
  unlocked = false;
}

/** 仅供测试：重置会话解锁状态。 */
export function __resetParentSessionForTest(): void {
  unlocked = false;
}
