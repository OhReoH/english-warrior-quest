import { beforeEach, describe, expect, it } from 'vitest';
import {
  PROFILES_KEY,
  PROGRESS_KEY,
  USER_KEY,
  __resetProfileCacheForTest,
  activeProfileId,
  activeProfileName,
  backupFileName,
  browserStorage,
  createProfile,
  defaultProgress,
  deleteProfile,
  exportBackup,
  importBackup,
  listProfiles,
  loadProgress,
  loadUser,
  MAX_PROFILES,
  renameProfile,
  saveProgress,
  saveUser,
  switchProfile,
  maybeSnapshotProgress,
  listSnapshots,
  restoreSnapshot
} from './store';

/** 每个用例前清掉全部档案相关存储，保证互不干扰。 */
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

describe('多档案（一机多孩子）', () => {
  beforeEach(wipe);

  it('没有档案索引时自动建立 default 档案，且 active 就是它', () => {
    const list = listProfiles();
    expect(list).toHaveLength(1);
    expect(list[0].id).toBe('default');
    expect(activeProfileId()).toBe('default');
    expect(activeProfileName()).toBe('玩家 1');
  });

  it('老存档零迁移：default 档案直接读旧 key 的进度', () => {
    const legacy = { ...defaultProgress(), level: 7, totalCorrect: 120 };
    browserStorage.set(PROGRESS_KEY, JSON.stringify(legacy));
    const progress = loadProgress();
    expect(progress.level).toBe(7);
    expect(progress.totalCorrect).toBe(120);
  });

  it('新建档案会切为当前档案，各档案进度与设置完全隔离', () => {
    const base = { ...defaultProgress(), level: 3, totalCorrect: 42 };
    saveProgress(base);
    saveUser({ nickName: '大宝', role: 'wizard', sound: false, vibrate: true, timeLimitMin: 30, fontScale: 'normal', highContrast: false });

    const second = createProfile('二宝');
    expect(second.name).toBe('二宝');
    expect(activeProfileId()).toBe(second.id);
    expect(listProfiles().map((p) => p.id)).toEqual(['default', second.id]);

    // 新档案是干净的
    const fresh = loadProgress();
    expect(fresh.level).toBe(1);
    expect(fresh.totalCorrect).toBe(0);
    expect(loadUser().nickName).toBe('小玩家');

    // 旧档案数据仍在原 key 上
    expect(JSON.parse(browserStorage.get(PROGRESS_KEY) ?? '{}').level).toBe(3);
    expect(browserStorage.get(`${PROGRESS_KEY}#${second.id}`)).toBeNull();

    // 在新档案写入不会污染旧档案
    saveProgress({ ...defaultProgress(), level: 9 });
    switchProfile('default');
    expect(loadProgress().level).toBe(3);
    expect(loadUser().nickName).toBe('大宝');
  });

  it(`最多 ${MAX_PROFILES} 个档案，再多一个报错`, () => {
    for (let i = 0; i < MAX_PROFILES - 1; i += 1) createProfile(`玩家 ${i + 2}`);
    expect(listProfiles()).toHaveLength(MAX_PROFILES);
    expect(() => createProfile('溢出')).toThrow();
    expect(listProfiles()).toHaveLength(MAX_PROFILES);
  });

  it('重命名生效，空名保持原名；切换到不存在的档案 id 无副作用', () => {
    const second = createProfile('小明');
    renameProfile(second.id, '  小红  ');
    expect(activeProfileName()).toBe('小红');
    renameProfile(second.id, '   ');
    expect(activeProfileName()).toBe('小红');
    switchProfile('nope');
    expect(activeProfileId()).toBe(second.id);
  });

  it('删除档案连同其数据一起清除，删当前档案自动切到剩余第一个', () => {
    const second = createProfile('二宝');
    saveProgress({ ...defaultProgress(), level: 11 });
    browserStorage.remove(PROGRESS_KEY); // 保证不与 default 混淆
    browserStorage.set(`${PROGRESS_KEY}#${second.id}`, 'garbage-is-about-to-die');

    deleteProfile(second.id);
    expect(listProfiles().map((p) => p.id)).toEqual(['default']);
    expect(activeProfileId()).toBe('default');
    expect(browserStorage.get(`${PROGRESS_KEY}#${second.id}`)).toBeNull();
  });

  it('只剩一个档案时不允许删除', () => {
    deleteProfile('default');
    expect(listProfiles()).toHaveLength(1);
  });

  it('字号与高对比度：老用户存档缺字段时补默认，非法档位回退 normal', async () => {
    const { defaultUser, normalizeFontScale, normalizeTimeLimit, updateUser } = await import('./store');
    expect(defaultUser().fontScale).toBe('normal');
    expect(defaultUser().highContrast).toBe(false);
    // 模拟老存档：只写旧字段（timeLimit 布尔已废弃，应迁移成 timeLimitMin）
    browserStorage.set(USER_KEY, JSON.stringify({ nickName: '老玩家', role: 'wizard', sound: false, vibrate: true, timeLimit: true }));
    expect(loadUser().fontScale).toBe('normal');
    expect(loadUser().highContrast).toBe(false);
    expect(loadUser().timeLimitMin).toBe(30);
    browserStorage.set(USER_KEY, JSON.stringify({ nickName: '老玩家2', role: 'wizard', timeLimit: false }));
    expect(loadUser().timeLimitMin).toBe(0);
    expect(normalizeFontScale('large')).toBe('large');
    expect(normalizeFontScale('xlarge')).toBe('xlarge');
    expect(normalizeFontScale('huge')).toBe('normal');
    expect(normalizeFontScale(undefined)).toBe('normal');
    expect(normalizeTimeLimit(90)).toBe(60);
    expect(normalizeTimeLimit(-5)).toBe(0);
    expect(normalizeTimeLimit('abc')).toBe(30);
    expect(normalizeTimeLimit(45)).toBe(45);
    // 更新后持久化
    updateUser({ fontScale: 'xlarge', highContrast: true });
    const reloaded = loadUser();
    expect(reloaded.fontScale).toBe('xlarge');
    expect(reloaded.highContrast).toBe(true);
  });

  it('道具当天有效：跨日加载时库存清零，徽标保留', async () => {
    const { grantItem, saveProgress, loadProgress } = await import('./store');
    const progress = loadProgress();
    grantItem(progress, 'hint', 2);
    grantItem(progress, 'shield', 1);
    expect(progress.inventory.hint).toBe(2);
    expect(progress.inventory.shield).toBe(1);
    expect(progress.itemDay).toBeTruthy();
    saveProgress(progress);

    // 模拟过夜：把发放日改写成昨天
    const raw = JSON.parse(browserStorage.get(PROGRESS_KEY)!);
    raw.itemDay = '2000-01-01';
    browserStorage.set(PROGRESS_KEY, JSON.stringify(raw));
    const reloaded = loadProgress();
    expect(reloaded.inventory.hint).toBe(0);
    expect(reloaded.inventory.shield).toBe(0);
    expect(reloaded.itemDay).not.toBe('2000-01-01');
    // 解锁徽标不受跨日影响
    expect(reloaded.unlocked).toContain('hint');
    expect(reloaded.unlocked).toContain('shield');

    // 同日重新加载不清零
    saveProgress(reloaded);
    grantItem(reloaded, 'hint', 1);
    saveProgress(reloaded);
    expect(loadProgress().inventory.hint).toBe(1);
  });
});

describe('存档备份与恢复', () => {
  beforeEach(wipe);

  it('导出包含全部档案的进度与设置', () => {
    saveProgress({ ...defaultProgress(), level: 6, totalCorrect: 88 });
    const second = createProfile('二宝');
    saveProgress({ ...defaultProgress(), level: 2 });
    const text = exportBackup();
    const parsed = JSON.parse(text);
    expect(parsed.app).toBe('english-warrior');
    expect(parsed.version).toBe(1);
    expect(parsed.profiles.length).toBe(2);
    const first = parsed.profiles.find((p: { id: string }) => p.id === 'default');
    expect(first.progress.level).toBe(6);
    expect(parsed.profiles.find((p: { id: string }) => p.id === second.id).progress.level).toBe(2);
  });

  it('导入整包替换现有档案，进度与名字都回来', () => {
    saveProgress({ ...defaultProgress(), level: 6, totalCorrect: 88 });
    createProfile('二宝');
    saveProgress({ ...defaultProgress(), level: 2 });
    const text = exportBackup();

    // 本机清空并随便造数据
    wipe();
    saveProgress({ ...defaultProgress(), level: 99 });

    const count = importBackup(text);
    expect(count).toBe(2);
    expect(listProfiles().map((p) => p.name)).toEqual(['玩家 1', '二宝']);
    expect(activeProfileId()).toBe('default');
    expect(loadProgress().level).toBe(6);
    switchProfile('p2');
    expect(loadProgress().level).toBe(2);
  });

  it('非法文件抛错且不写任何数据', () => {
    saveProgress({ ...defaultProgress(), level: 5 });
    expect(() => importBackup('not json')).toThrow();
    expect(() => importBackup(JSON.stringify({ hello: 1 }))).toThrow();
    expect(() => importBackup(JSON.stringify({ app: 'other', profiles: [] }))).toThrow();
    expect(loadProgress().level).toBe(5);
  });

  it('文件名带日期且合法', () => {
    const name = backupFileName(new Date('2026-01-05T10:00:00').getTime());
    expect(name).toBe('english-warrior-backup-20260105.json');
  });
});

describe('存档自动快照', () => {
  beforeEach(wipe);

  const SNAPSHOT_KEY = 'ew_progress_snapshots_v1';
  const readSnapshotsRaw = (): unknown => {
    const raw = browserStorage.get(SNAPSHOT_KEY);
    return raw ? JSON.parse(raw) : null;
  };

  it('同一天同档案只快照一次，最多保留 3 份', () => {
    const p1 = { ...defaultProgress(), level: 3 };
    expect(maybeSnapshotProgress(p1, '大宝')).toBe(true);
    // 当天再快照：跳过
    expect(maybeSnapshotProgress({ ...defaultProgress(), level: 4 }, '大宝')).toBe(false);
    expect(listSnapshots()).toHaveLength(1);
    expect(listSnapshots()[0].progress.level).toBe(3);

    // 模拟次日：把已有快照的 day 改成旧日期，再触发即视为新的一天
    const raw = readSnapshotsRaw() as Array<{ day: string }>;
    raw[0].day = '2026-12-20';
    browserStorage.set(SNAPSHOT_KEY, JSON.stringify(raw));
    expect(maybeSnapshotProgress({ ...defaultProgress(), level: 9 }, '大宝')).toBe(true);
    // createProfile 会切到新档案，pid 不同 → 各自可快照
    createProfile('二宝');
    expect(maybeSnapshotProgress({ ...defaultProgress(), level: 10 }, '二宝')).toBe(true);
    expect(maybeSnapshotProgress({ ...defaultProgress(), level: 11 }, '二宝')).toBe(false);
    createProfile('三宝');
    expect(maybeSnapshotProgress({ ...defaultProgress(), level: 12 }, '三宝')).toBe(true);
    createProfile('四宝');
    // 第 4 份把最旧的挤掉
    expect(maybeSnapshotProgress({ ...defaultProgress(), level: 13 }, '四宝')).toBe(true);
    const list = listSnapshots();
    expect(list).toHaveLength(3);
    expect(list[0].pname).toBe('四宝');
  });

  it('restoreSnapshot 把进度写回当前档案', () => {
    saveProgress({ ...defaultProgress(), level: 7, totalCorrect: 100 });
    expect(maybeSnapshotProgress(loadProgress(), '大宝')).toBe(true);
    saveProgress({ ...defaultProgress(), level: 30, totalCorrect: 900 });

    // 不存在的快照：失败且不改动当前进度
    expect(restoreSnapshot(5)).toBe(false);
    expect(loadProgress().level).toBe(30);

    // 存在的快照：回滚成功
    expect(restoreSnapshot(0)).toBe(true);
    expect(loadProgress().level).toBe(7);
    expect(loadProgress().totalCorrect).toBe(100);
  });

  it('快照数据损坏时返回空列表不抛错', () => {
    browserStorage.set(SNAPSHOT_KEY, '{broken json');
    expect(listSnapshots()).toEqual([]);
    browserStorage.set(SNAPSHOT_KEY, JSON.stringify({ not: 'array' }));
    expect(listSnapshots()).toEqual([]);
    browserStorage.set(SNAPSHOT_KEY, JSON.stringify([{ day: 'x' }]));
    expect(listSnapshots()).toEqual([]); // 缺 pid/progress 的条目被过滤
  });
});
