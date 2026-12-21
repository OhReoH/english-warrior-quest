import { beforeEach, describe, expect, it } from 'vitest';
import {
  PARENT_PIN_KEY, PIN_LENGTH, __resetParentSessionForTest,
  disableParentLock, hasParentLock, isParentUnlocked, isValidPin, lockParent,
  setParentPin, unlockParent, verifyPin
} from './parental';
import { browserStorage } from './store';

beforeEach(() => {
  browserStorage.remove(PARENT_PIN_KEY);
  __resetParentSessionForTest();
});

describe('家长 PIN 锁', () => {
  it('PIN 必须是 4 位数字', () => {
    expect(PIN_LENGTH).toBe(4);
    expect(isValidPin('1234')).toBe(true);
    expect(isValidPin('123')).toBe(false);
    expect(isValidPin('12a4')).toBe(false);
    expect(() => setParentPin('abc')).toThrow();
  });

  it('默认无锁，设置后启用', () => {
    expect(hasParentLock()).toBe(false);
    setParentPin('1234');
    expect(hasParentLock()).toBe(true);
    expect(verifyPin('1234')).toBe(true);
    expect(verifyPin('9999')).toBe(false);
  });

  it('PIN 不明文存储', () => {
    setParentPin('1234');
    expect(browserStorage.get(PARENT_PIN_KEY)).not.toContain('1234');
  });

  it('解锁需正确 PIN，错误 PIN 不解锁', () => {
    setParentPin('1234');
    expect(unlockParent('0000')).toBe(false);
    expect(isParentUnlocked()).toBe(false);
    expect(unlockParent('1234')).toBe(true);
    expect(isParentUnlocked()).toBe(true);
    lockParent();
    expect(isParentUnlocked()).toBe(false);
  });

  it('无锁时任意解锁都通过（敏感操作不拦）', () => {
    expect(unlockParent('xxxx')).toBe(true);
    expect(isParentUnlocked()).toBe(true);
  });

  it('关闭家长锁需正确 PIN', () => {
    setParentPin('1234');
    expect(disableParentLock('0000')).toBe(false);
    expect(hasParentLock()).toBe(true);
    expect(disableParentLock('1234')).toBe(true);
    expect(hasParentLock()).toBe(false);
  });
});
