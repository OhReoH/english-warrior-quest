import { beforeEach, describe, expect, it } from 'vitest';
import {
  __resetProfileCacheForTest,
  browserStorage,
  createProfile,
  PROFILES_KEY,
  switchProfile,
} from './store';
import { addPlaytime, getPlaytimeStatus } from './playtime';

const KEY = 'english_warrior_playtime_v1';

/** 清掉所有档案与时长记录，避免用例互相影响。 */
function wipe(): void {
  browserStorage.remove(PROFILES_KEY);
  browserStorage.remove(KEY);
  for (let n = 2; n <= 31; n += 1) browserStorage.remove(`${KEY}#p${n}`);
  __resetProfileCacheForTest();
}

describe('每日时长跟档案走', () => {
  beforeEach(() => wipe());

  it('默认档案累计 30 分钟后过期', () => {
    expect(getPlaytimeStatus().expired).toBe(false);
    addPlaytime(29 * 60_000);
    expect(getPlaytimeStatus().remainMin).toBe(1);
    addPlaytime(60_000);
    const status = getPlaytimeStatus();
    expect(status.expired).toBe(true);
    expect(status.usedMin).toBeGreaterThanOrEqual(30);
  });

  it('切到新档案立刻获得全新的 30 分钟额度', () => {
    addPlaytime(31 * 60_000); // 大宝用完
    expect(getPlaytimeStatus().expired).toBe(true);
    const second = createProfile('二宝');
    expect(getPlaytimeStatus().expired).toBe(false);
    expect(getPlaytimeStatus().remainMin).toBe(30);
    // 新档案自己也能用满
    addPlaytime(31 * 60_000);
    expect(getPlaytimeStatus().expired).toBe(true);
    switchProfile(second.id);
  });

  it('切回已用完的档案不会刷新时长（不能靠切换续命）', () => {
    addPlaytime(31 * 60_000);
    const second = createProfile('二宝');
    addPlaytime(10 * 60_000);
    // 切回 default：依然是过期状态，且已用时长按 default 的记录显示
    switchProfile('default');
    const status = getPlaytimeStatus();
    expect(status.expired).toBe(true);
    expect(status.usedMin).toBeGreaterThanOrEqual(31);
    // 来回切也不改变各自的用量
    switchProfile(second.id);
    expect(getPlaytimeStatus().usedMin).toBe(10);
    switchProfile('default');
    expect(getPlaytimeStatus().usedMin).toBeGreaterThanOrEqual(31);
  });

  it('时长记录按档案分别落盘，互不覆盖', () => {
    const second = createProfile('二宝');
    addPlaytime(5 * 60_000); // 写进 #pN
    switchProfile('default');
    addPlaytime(7 * 60_000); // 写进基础键
    const shared = JSON.parse(browserStorage.get(KEY)!);
    const child = JSON.parse(browserStorage.get(`${KEY}#${second.id}`)!);
    expect(shared.usedMs).toBe(7 * 60_000);
    expect(child.usedMs).toBe(5 * 60_000);
  });
});
