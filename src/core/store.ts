import { ITEMS } from './data';
import { dayKey, type DailyStat, type ReviewEntry } from './review';

export interface StorageAdapter {
  get(key: string): string | null;
  set(key: string, value: string): void;
  remove(key: string): void;
}

const memory = new Map<string, string>();

export const browserStorage: StorageAdapter = {
  get(key) {
    try {
      return window.localStorage.getItem(key);
    } catch {
      return memory.get(key) ?? null;
    }
  },
  set(key, value) {
    try {
      window.localStorage.setItem(key, value);
    } catch {
      memory.set(key, value);
    }
  },
  remove(key) {
    try {
      window.localStorage.removeItem(key);
    } catch {
      memory.delete(key);
    }
  }
};

export interface RunRecord {
  level: number;
  correct: number;
  wrong: number;
  maxCombo: number;
  seconds: number;
  date: number;
}

/** 生词本条目：答错题目时收录题面里的主词（小写去重）。 */
export interface WordEntry {
  en: string;
  zh: string;
  /** 收录时间 */
  addedAt: number;
  /** 收录来源题目 id */
  sourceId: string;
  /** 间隔重复档位 0–3（缺省 0 = 新词） */
  stage?: number;
  /** 下次可复习时间（缺省 = 收录时间，即随时可复习） */
  dueAt?: number;
}

export interface Progress {
  level: number;
  bestLevel: number;
  totalCorrect: number;
  totalWrong: number;
  unlocked: string[];
  inventory: Record<string, number>;
  /** 道具发放日（YYYY-MM-DD）。道具当天有效，跨日加载时库存清零 */
  itemDay?: string;
  readArticles: string[];
  runs: RunRecord[];
  /** 错题本（间隔重复），见 core/review.ts */
  review: ReviewEntry[];
  /** 每日作答统计，键为 YYYY-MM-DD */
  daily: Record<string, DailyStat>;
  /** 已记录过的成就徽章 id，见 core/achievements.ts（状态可从进度重算，这里只记「哪些记录过」） */
  achievements: string[];
  /** 每日任务领取记录，键为 YYYY-MM-DD，值为当天已领取的任务 id，见 core/dailyTasks.ts */
  dailyTasks: Record<string, string[]>;
  /** 待完成的关卡阅读挑战：值为刚通过的关卡号，完成对应短文后清除（见 main.ts CHALLENGE_EVERY） */
  challengePending?: number;
  /** 已完成的关卡阅读挑战次数（徽章「挑战读者」用） */
  challengesDone?: number;
  /** 是否在百宝箱完成过一次词汇量测试（徽章「词汇新星」用） */
  vocabDone?: boolean;
  /** 战胜过的星座怪 id 集合（星座图鉴/成就用，数组去重存储） */
  constellationKills?: string[];
  /** 击败过的怪兽 id（全 48 只图鉴用；星座怪的判定也以此为准） */
  monsterKills?: string[];
  /** 生词本：战斗答错的题自动收录的生词（en 去重），见 core/store.ts WordEntry */
  wordBook?: WordEntry[];
  /** 按题型的作答/答对累计，见 core/ability.ts（能力雷达图数据源） */
  typeStats?: Record<string, { answered: number; correct: number }>;
  /** 错题举一反三待练队列：题目 id，答错时由 core/variants.ts 生成，见 core/battle.ts */
  variantQueue?: string[];
  /** 学习伙伴养成状态：答对喂养、升级解锁外观，见 core/pet.ts */
  pet?: { exp: number; level: number; skin: string };
  /** 存档结构版本，供 migrateProgress 按版本升级；老档缺失视为 1 */
  schemaVersion?: number;
}

/** 当前存档结构版本。新增字段/迁移逻辑时 +1。 */
export const PROGRESS_SCHEMA_VERSION = 2;

export type FontScale = 'normal' | 'large' | 'xlarge';

export interface User {
  nickName: string;
  role: string;
  sound: boolean;
  vibrate: boolean;
  /** 每日游戏时长上限（分钟）。0 = 不限制；老存档的 timeLimit 布尔在 loadUser 里迁移 */
  timeLimitMin: number;
  /** 界面字号档位；老存档缺字段时由 readJson 补默认 normal */
  fontScale: FontScale;
  /** 高对比度模式（加深文字与边框），老存档缺字段补 false */
  highContrast: boolean;
  /** 听力语速（0.8 慢 / 1 正常 / 1.2 快）；老存档缺字段补 1 */
  speechRate?: number;
  /** 背景音乐开关；老存档缺字段沿用旧 sound 总开关值 */
  soundMusic?: boolean;
  /** 答题音效开关；老存档缺字段沿用旧 sound 总开关值 */
  soundSfx?: boolean;
  /** 题目朗读开关；老存档缺字段默认开启（朗读是学习必需） */
  soundTts?: boolean;
}

/** 时长滑块范围：0（不限）到 60 分钟，步进 5。 */
export const TIME_LIMIT_MAX = 60;

/** 非法/越界的时长档位收敛到 0–60 之间的整数。 */
export function normalizeTimeLimit(value: unknown): number {
  const n = Number(value);
  if (!Number.isFinite(n)) return 30;
  return Math.min(TIME_LIMIT_MAX, Math.max(0, Math.round(n)));
}

export const PROGRESS_KEY = 'english_warrior_progress_v1';
export const USER_KEY = 'english_warrior_user_v1';
export const PROFILES_KEY = 'english_warrior_profiles_v1';
/** 玩家档案数量上限 */
export const MAX_PROFILES = 30;

/* ============ 多档案（一机多孩子） ============
 * 档案索引存在 PROFILES_KEY；id 为 'default' 的档案直接使用上面的旧 key，
 * 因此老玩家零迁移——第一次读到的旧存档就是 default 档案。
 * 其余档案的 key 加 `#档案id` 后缀，进度 / 设置 / 错题本 / 打卡完全隔离。
 */
export interface ProfileInfo {
  id: string;
  name: string;
  createdAt: number;
}

interface ProfileIndex {
  active: string;
  list: ProfileInfo[];
}

let cachedIndex: ProfileIndex | null = null;

function readProfileIndex(): ProfileIndex {
  if (cachedIndex) return cachedIndex;
  const raw = browserStorage.get(PROFILES_KEY);
  if (raw) {
    try {
      const parsed = JSON.parse(raw) as ProfileIndex;
      if (parsed && typeof parsed.active === 'string' && Array.isArray(parsed.list) && parsed.list.length) {
        cachedIndex = parsed;
        return cachedIndex;
      }
    } catch {
      // 落入下面重建逻辑
    }
  }
  cachedIndex = { active: 'default', list: [{ id: 'default', name: '玩家 1', createdAt: Date.now() }] };
  return cachedIndex;
}

function writeProfileIndex(index: ProfileIndex): void {
  cachedIndex = index;
  browserStorage.set(PROFILES_KEY, JSON.stringify(index));
}

/** 仅供单测：丢弃档案索引缓存，从存储重新读（不删任何数据）。 */
export function __resetProfileCacheForTest(): void {
  cachedIndex = null;
}

export function listProfiles(): ProfileInfo[] {
  return [...readProfileIndex().list];
}

export function activeProfileId(): string {
  return readProfileIndex().active;
}

export function activeProfileName(): string {
  const index = readProfileIndex();
  return index.list.find((p) => p.id === index.active)?.name ?? '玩家 1';
}

function profileKey(base: string, id: string): string {
  return id === 'default' ? base : `${base}#${id}`;
}

function newProfileId(): string {
  const list = readProfileIndex().list;
  let n = list.length + 1;
  while (list.some((p) => p.id === `p${n}`)) n += 1;
  return `p${n}`;
}

export function createProfile(name: string): ProfileInfo {
  const index = readProfileIndex();
  if (index.list.length >= MAX_PROFILES) throw new Error(`最多 ${MAX_PROFILES} 个档案`);
  const info: ProfileInfo = { id: newProfileId(), name: name.trim() || `玩家 ${index.list.length + 1}`, createdAt: Date.now() };
  index.list.push(info);
  index.active = info.id;
  writeProfileIndex(index);
  return info;
}

export function switchProfile(id: string): void {
  const index = readProfileIndex();
  if (!index.list.some((p) => p.id === id)) return;
  index.active = id;
  writeProfileIndex(index);
}

export function renameProfile(id: string, name: string): void {
  const index = readProfileIndex();
  const target = index.list.find((p) => p.id === id);
  if (!target) return;
  target.name = name.trim() || target.name;
  writeProfileIndex(index);
}

/** 删除档案及其全部数据；删除当前档案时自动切到第一个剩余档案。 */
export function deleteProfile(id: string): void {
  const index = readProfileIndex();
  if (index.list.length <= 1) return; // 至少保留一个档案
  const target = index.list.find((p) => p.id === id);
  if (!target) return;
  index.list = index.list.filter((p) => p.id !== id);
  if (index.active === id) index.active = index.list[0].id;
  writeProfileIndex(index);
  browserStorage.remove(profileKey(PROGRESS_KEY, id));
  browserStorage.remove(profileKey(USER_KEY, id));
}

export function defaultProgress(): Progress {
  return {
    level: 1,
    bestLevel: 1,
    totalCorrect: 0,
    totalWrong: 0,
    unlocked: [],
    inventory: { hint: 0, shield: 0, double: 0, heal: 0, translate: 0 },
    readArticles: [],
    runs: [],
    review: [],
    daily: {},
    achievements: [],
    dailyTasks: {}
  };
}

export function defaultUser(): User {
  return { nickName: '小玩家', role: 'wizard', sound: true, vibrate: true, timeLimitMin: 30, fontScale: 'normal', highContrast: false, soundMusic: true, soundSfx: true, soundTts: true };
}

/** 非法/旧存档里的字号档位回退到 normal，避免 CSS 变量被污染 */
export function normalizeFontScale(value: unknown): FontScale {
  return value === 'large' || value === 'xlarge' ? value : 'normal';
}

function readJson<T>(key: string, fallback: T): T {
  const raw = browserStorage.get(profileKey(key, activeProfileId()));
  if (!raw) return structuredClone(fallback);
  try {
    return { ...structuredClone(fallback), ...JSON.parse(raw) } as T;
  } catch {
    return structuredClone(fallback);
  }
}

/**
 * 存档结构迁移：把任意旧版/脏数据补成当前 Progress 结构。
 * 纯函数（除跨日道具清零用当前日期），可独立单测；新增字段时在此追加升级步骤并递增
 * PROGRESS_SCHEMA_VERSION。迁移是幂等的：已符合当前结构的存档不会被改动数据。
 */
export function migrateProgress(raw: unknown, today = dayKey()): Progress {
  const base = defaultProgress();
  const src = (raw && typeof raw === 'object' && !Array.isArray(raw)) ? raw as Partial<Progress> : {};
  const progress: Progress = { ...base, ...src };
  progress.level = Math.max(1, Number(progress.level) || 1);
  progress.bestLevel = Math.max(progress.level, Number(progress.bestLevel) || 1);
  progress.inventory = { ...base.inventory, ...progress.inventory };
  // 道具当天有效：跨日（过夜）加载时清空库存；unlocked 徽标保留
  if (progress.itemDay !== today) {
    const empty = base.inventory;
    progress.inventory = Object.fromEntries(
      Object.keys(progress.inventory).map((k) => [k, empty[k] ?? 0])
    );
    progress.itemDay = today;
  }
  if (!Array.isArray(progress.unlocked)) progress.unlocked = [];
  if (!Array.isArray(progress.readArticles)) progress.readArticles = [];
  if (!Array.isArray(progress.runs)) progress.runs = [];
  progress.runs = progress.runs.filter((run) => run && typeof run.level === 'number').slice(-30);
  // 老存档没有错题本/打卡记录，补默认值；已有则只做形状过滤
  if (!Array.isArray(progress.review)) progress.review = [];
  progress.review = progress.review.filter(
    (entry) => entry && typeof entry.id === 'string' && Number.isInteger(entry.stage) && Number.isFinite(entry.dueAt)
  );
  if (!progress.daily || typeof progress.daily !== 'object' || Array.isArray(progress.daily)) progress.daily = {};
  if (!Array.isArray(progress.achievements)) progress.achievements = [];
  if (!progress.dailyTasks || typeof progress.dailyTasks !== 'object' || Array.isArray(progress.dailyTasks)) {
    progress.dailyTasks = {};
  }
  if (!Array.isArray(progress.wordBook)) progress.wordBook = [];
  progress.wordBook = progress.wordBook.filter(
    (entry) => entry && typeof entry.en === 'string' && entry.en.trim() && typeof entry.zh === 'string'
  );
  if (!progress.typeStats || typeof progress.typeStats !== 'object' || Array.isArray(progress.typeStats)) {
    progress.typeStats = {};
  }
  for (const [key, stat] of Object.entries(progress.typeStats)) {
    if (!stat || !Number.isFinite(stat.answered) || !Number.isFinite(stat.correct)) delete progress.typeStats[key];
  }
  if (!Array.isArray(progress.variantQueue)) progress.variantQueue = [];
  progress.variantQueue = progress.variantQueue.filter((id) => typeof id === 'string').slice(-12);
  if (!progress.pet || typeof progress.pet !== 'object' || !Number.isFinite(progress.pet.exp)) {
    progress.pet = { exp: 0, level: 1, skin: 'chick' };
  }
  progress.schemaVersion = PROGRESS_SCHEMA_VERSION;
  return progress;
}

export function loadProgress(): Progress {
  const raw = browserStorage.get(profileKey(PROGRESS_KEY, activeProfileId()));
  let parsed: unknown = null;
  if (raw) {
    try { parsed = JSON.parse(raw); } catch { parsed = null; }
  }
  return migrateProgress(parsed);
}

export function saveProgress(progress: Progress): void {
  browserStorage.set(profileKey(PROGRESS_KEY, activeProfileId()), JSON.stringify(progress));
}

/** 只重置当前档案的进度（旧「重置进度」按钮语义）。 */
export function resetProgress(): Progress {
  browserStorage.remove(profileKey(PROGRESS_KEY, activeProfileId()));
  return defaultProgress();
}

export function loadUser(): User {
  const raw = browserStorage.get(profileKey(USER_KEY, activeProfileId()));
  const user = readJson<User>(USER_KEY, defaultUser());
  // 老存档只有 timeLimit 布尔：true → 30 分钟，false → 0（不限制）
  if (raw && user.timeLimitMin === defaultUser().timeLimitMin) {
    try {
      const legacy = JSON.parse(raw) as { timeLimit?: boolean };
      if (typeof legacy.timeLimit === 'boolean' && !('timeLimitMin' in legacy)) {
        user.timeLimitMin = legacy.timeLimit ? 30 : 0;
      }
    } catch {
      // 解析失败保持默认
    }
  }
  user.timeLimitMin = normalizeTimeLimit(user.timeLimitMin);
  const rate = Number(user.speechRate);
  user.speechRate = [0.8, 1, 1.2].includes(rate) ? rate : 1;
  // 音频三通道拆分：老存档缺字段时，音乐/音效沿用旧 sound 总开关，朗读默认开启
  if (typeof user.soundMusic !== 'boolean') user.soundMusic = user.sound;
  if (typeof user.soundSfx !== 'boolean') user.soundSfx = user.sound;
  if (typeof user.soundTts !== 'boolean') user.soundTts = true;
  return user;
}

export function saveUser(user: User): void {
  browserStorage.set(profileKey(USER_KEY, activeProfileId()), JSON.stringify(user));
}

export function updateUser(patch: Partial<User>): User {
  const user = { ...loadUser(), ...patch };
  saveUser(user);
  return user;
}

export function isUnlocked(progress: Progress, itemId: string): boolean {
  return progress.unlocked.includes(itemId);
}

/** 只发放道具（解锁徽标 + 库存封顶 9），不记「读过」。每日任务奖励走这里。 */
export function grantItem(progress: Progress, itemId: string, count = 1): void {
  if (!ITEMS.some((item) => item.id === itemId)) return;
  if (!progress.unlocked.includes(itemId)) progress.unlocked.push(itemId);
  progress.inventory[itemId] = Math.min(9, (progress.inventory[itemId] ?? 0) + count);
  progress.itemDay = dayKey(); // 记录发放日，供 loadProgress 跨日清零
}

export function unlockItem(progress: Progress, itemId: string, rewardCount = 3, articleId?: string): void {
  grantItem(progress, itemId, rewardCount);
  // 记录「读过哪一篇」用短文 id；老存档只有 itemId，界面会退回按道具判断
  const key = articleId ?? itemId;
  if (!progress.readArticles.includes(key)) progress.readArticles.push(key);
  saveProgress(progress);
}

export function consumeItem(progress: Progress, itemId: string): boolean {
  if (!isUnlocked(progress, itemId)) return false;
  const count = progress.inventory[itemId] ?? 0;
  if (count <= 0) return false;
  progress.inventory[itemId] = count - 1;
  saveProgress(progress);
  return true;
}

export function recordRun(progress: Progress, run: RunRecord): void {
  progress.runs = [...progress.runs, run].slice(-30);
  saveProgress(progress);
}

export interface ScoreBoard {
  bestLevel: number;
  bestCombo: number;
  totalAnswered: number;
  accuracy: number;
  totalPlaySeconds: number;
  runs: RunRecord[];
  fastests: RunRecord[];
}

export function buildScoreBoard(progress: Progress): ScoreBoard {
  const runs = [...progress.runs].sort((a, b) => b.level - a.level || a.seconds - b.seconds);
  const totalAnswered = progress.totalCorrect + progress.totalWrong;
  const fastests = [...progress.runs]
    .filter((run) => run.correct + run.wrong > 0)
    .sort((a, b) => a.seconds - b.seconds)
    .slice(0, 5);
  return {
    bestLevel: progress.bestLevel,
    bestCombo: progress.runs.reduce((max, run) => Math.max(max, run.maxCombo || 0), 0),
    totalAnswered,
    accuracy: totalAnswered ? Math.round((progress.totalCorrect / totalAnswered) * 100) : 0,
    totalPlaySeconds: progress.runs.reduce((sum, run) => sum + (run.seconds || 0), 0),
    runs: runs.slice(0, 10),
    fastests
  };
}

/* ============ 存档备份与恢复（换机/防误删） ============
 * 导出：把全部档案的进度 + 设置打包成一段 JSON 文本（用户自行保存成文件）。
 * 导入：校验结构后整包替换本机档案。导入会覆盖现有全部档案，界面上必须先确认。
 */
export const BACKUP_APP = 'english-warrior';
export const BACKUP_VERSION = 1;

export interface BackupProfile {
  id: string;
  name: string;
  createdAt: number;
  progress: unknown;
  user: unknown;
}

export interface BackupFile {
  app: typeof BACKUP_APP;
  version: number;
  exportedAt: number;
  profiles: BackupProfile[];
}

export function exportBackup(): string {
  const profiles: BackupProfile[] = listProfiles().map((p) => ({
    id: p.id,
    name: p.name,
    createdAt: p.createdAt,
    progress: JSON.parse(browserStorage.get(profileKey(PROGRESS_KEY, p.id)) ?? 'null'),
    user: JSON.parse(browserStorage.get(profileKey(USER_KEY, p.id)) ?? 'null')
  }));
  return JSON.stringify({ app: BACKUP_APP, version: BACKUP_VERSION, exportedAt: Date.now(), profiles });
}

/** 备份文件名建议：带日期，便于家长整理。 */
export function backupFileName(now = Date.now()): string {
  const d = new Date(now);
  const stamp = `${d.getFullYear()}${String(d.getMonth() + 1).padStart(2, '0')}${String(d.getDate()).padStart(2, '0')}`;
  return `english-warrior-backup-${stamp}.json`;
}

/** 把导出的 JSON 文本导回本机：整包替换现有档案。返回恢复的档案数；结构非法时抛错且不写任何数据。 */
export function importBackup(raw: string): number {
  let parsed: BackupFile;
  try {
    parsed = JSON.parse(raw) as BackupFile;
  } catch {
    throw new Error('文件不是有效的 JSON');
  }
  if (!parsed || parsed.app !== BACKUP_APP || !Array.isArray(parsed.profiles) || parsed.profiles.length === 0) {
    throw new Error('不是英语勇士的存档备份文件');
  }
  // 先全部校验并清洗，全部通过后才落盘，避免半套档案
  const cleaned: BackupProfile[] = [];
  const seen = new Set<string>();
  for (const entry of parsed.profiles) {
    if (!entry || typeof entry.id !== 'string') continue;
    const id = entry.id === 'default' ? 'default' : entry.id.replace(/[^A-Za-z0-9_-]/g, '');
    if (!id || seen.has(id)) continue;
    seen.add(id);
    cleaned.push({
      id,
      name: typeof entry.name === 'string' && entry.name.trim() ? entry.name.trim() : `玩家 ${cleaned.length + 1}`,
      createdAt: Number.isFinite(entry.createdAt) ? entry.createdAt : Date.now(),
      progress: entry.progress,
      user: entry.user
    });
  }
  if (cleaned.length === 0) throw new Error('备份里没有可恢复的档案');
  // 清掉本机现有档案数据，再写入备份内容
  for (const p of listProfiles()) {
    browserStorage.remove(profileKey(PROGRESS_KEY, p.id));
    browserStorage.remove(profileKey(USER_KEY, p.id));
  }
  for (const entry of cleaned) {
    if (entry.progress && typeof entry.progress === 'object') {
      browserStorage.set(profileKey(PROGRESS_KEY, entry.id), JSON.stringify(entry.progress));
    }
    if (entry.user && typeof entry.user === 'object') {
      browserStorage.set(profileKey(USER_KEY, entry.id), JSON.stringify(entry.user));
    }
  }
  cachedIndex = { active: cleaned[0].id, list: cleaned.map(({ id, name, createdAt }) => ({ id, name, createdAt })) };
  writeProfileIndex(cachedIndex);
  return cleaned.length;
}

/* ---------- 存档自动快照（每日 × 3 + 回滚） ---------- */

const SNAPSHOT_KEY = 'ew_progress_snapshots_v1';
const SNAPSHOT_COUNT = 3;

export interface ProgressSnapshot {
  /** 快照日期 YYYY-MM-DD */
  day: string;
  /** 保存时刻（ISO） */
  at: string;
  /** 所属档案 */
  pid: string;
  /** 档案名（便于辨认） */
  pname: string;
  progress: Progress;
}

/** 读快照列表（损坏时返回空数组）。 */
export function listSnapshots(): ProgressSnapshot[] {
  const raw = browserStorage.get(SNAPSHOT_KEY);
  if (!raw) return [];
  try {
    const parsed = JSON.parse(raw) as unknown;
    if (!Array.isArray(parsed)) return [];
    return parsed.filter((s): s is ProgressSnapshot =>
      Boolean(s) && typeof (s as ProgressSnapshot).day === 'string' &&
      typeof (s as ProgressSnapshot).pid === 'string' &&
      typeof (s as ProgressSnapshot).progress === 'object' && (s as ProgressSnapshot).progress !== null);
  } catch {
    return [];
  }
}

function writeSnapshots(list: ProgressSnapshot[]): void {
  browserStorage.set(SNAPSHOT_KEY, JSON.stringify(list.slice(0, SNAPSHOT_COUNT)));
}

/**
 * 每日自动快照：当天（按档案）还没有快照时，把当前进度推入队列，保留最近 3 份。
 * 返回是否真的新增了快照。每次启动调用一次即可。
 */
export function maybeSnapshotProgress(progress: Progress, profileName: string): boolean {
  const day = dayKey();
  const pid = activeProfileId();
  const list = listSnapshots();
  if (list.some((s) => s.day === day && s.pid === pid)) return false;
  list.unshift({ day, at: new Date().toISOString(), pid, pname: profileName, progress });
  writeSnapshots(list);
  return true;
}

/** 把第 index 份快照写回当前档案进度（回滚）。返回 false 表示快照缺失。 */
export function restoreSnapshot(index: number): boolean {
  const snap = listSnapshots()[index];
  if (!snap) return false;
  browserStorage.set(profileKey(PROGRESS_KEY, activeProfileId()), JSON.stringify(snap.progress));
  return true;
}
