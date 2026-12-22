/**
 * 听力语速档位单测：0.8/1/1.2 三档，非法值收敛回 1。
 * 复用项目现成的 browserStorage（测试环境已注入 localStorage stub）。
 */
import { beforeEach, describe, expect, it } from 'vitest';
import {
  PROFILES_KEY,
  PROGRESS_KEY,
  USER_KEY,
  __resetProfileCacheForTest,
  browserStorage,
  loadUser,
  MAX_PROFILES,
  saveUser
} from './store';

function wipe(): void {
  browserStorage.remove(PROFILES_KEY);
  for (let n = 2; n <= MAX_PROFILES + 1; n += 1) {
    browserStorage.remove(PROGRESS_KEY + `#p${n}`);
    browserStorage.remove(USER_KEY + `#p${n}`);
  }
  browserStorage.remove(PROGRESS_KEY);
  browserStorage.remove(USER_KEY);
  __resetProfileCacheForTest();
}

describe('听力语速档位', () => {
  beforeEach(wipe);

  it('默认语速为 1（正常）', () => {
    expect(loadUser().speechRate).toBe(1);
  });

  it('设置 0.8 / 1.2 后读回原值', () => {
    saveUser({ ...loadUser(), speechRate: 0.8 });
    expect(loadUser().speechRate).toBe(0.8);
    saveUser({ ...loadUser(), speechRate: 1.2 });
    expect(loadUser().speechRate).toBe(1.2);
  });

  it('非法语速（2.5 / -1 / 非数）规范化回 1', () => {
    saveUser({ ...loadUser(), speechRate: 2.5 });
    expect(loadUser().speechRate).toBe(1);
    saveUser({ ...loadUser(), speechRate: -1 });
    expect(loadUser().speechRate).toBe(1);
    saveUser({ ...loadUser(), speechRate: Number.NaN });
    expect(loadUser().speechRate).toBe(1);
  });
});
