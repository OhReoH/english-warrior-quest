import './style.css';
import { GameAudio } from './audio';
import { Battle, isBossLevel, BOSS_HP_MULTIPLIER, PLAYER_MAX_HP, WRONG_DAMAGE } from './core/battle';
import { achievementStates, recordNewAchievements } from './core/achievements';
import { claimDailyTask, dailyTaskStates } from './core/dailyTasks';
import { pickSentence, scoreSpeech, wordHeatmap, SPEAKING_SENTENCES, type SpeakingSentence } from './core/speaking';
import { monthCalendar, reportSummary, trendDays, weakTypes } from './core/report';
import { weeklyReport } from './core/weekly';
import { buildImagePdf, jpegDataUrlToBytes, pdfBlob } from './core/pdf';
import { readingStars, recommendedStars, starsLabel } from './core/readingLevel';
import { currentSkin, defaultPet, expInLevel, PET_SKINS, selectSkin, unlockedSkins } from './core/pet';
import { CHAPTERS, chapterCleared, chapterCurrent, chapterOfLevel, chapterProgress, newlyClearedChapter } from './core/chapters';
import { t, setUiLang, getUiLang, loadUiLang, UI_LANG_KEY, type UiLang } from './core/i18n';
import {
  notificationsSupported,
  reminderEnabled,
  reminderHour,
  requestReminderPermission,
  setReminderEnabled,
  setReminderHour,
  startReminderTimer
} from './core/reminder';
import { abilityStats, hasAbilityData } from './core/ability';
import { radarSvg } from './radar';
import {
  getMonster, getRole, getRolesWithUnlock, getStage, getItem, ITEMS,
  MONSTERS, ROLE_GROUPS, roleGroupOf, cssColor, type Role, type Monster, type RoleGroup
} from './core/data';
import { icon, ITEM_ICON, type IconName } from './icons';
import { addPlaytime, getPlaytimeStatus } from './core/playtime';
import readingsData from './core/readings.json';
import {
  AFFIXES, buildLevelQuestions, buildTenseQuiz, buildThemeAtlas, CONVERSION_GROUPS,
  convertUnit, DIALOGUES, estimateVocab, formatConverted, IRREGULAR_VERBS, NUMBER_TABLE, NUMBER_TIPS,
  ORAL_PHRASES, TIME_GROUPS, TIME_TIPS, UNIT_GROUPS, VOCAB_LEVELS, VOCAB_PASS_MIN,
  VOCAB_QUESTIONS_PER_LEVEL, type TenseQuestion, type VocabQuestion
} from './core/toolbox';
import { buildAffixQuiz } from './core/affixQuiz';
import { buildCsvReport } from './core/csvReport';
import { buildDictationRound, checkDictation, dictationAudio, dictationVerdict, type DictationWord } from './core/dictation';
import { BANK, type Question } from './core/questions';
import { listWords, removeWord, clearWordBook, MAX_WORDS } from './core/wordbook';
import {
  loadProgress, loadUser, recordRun, resetProgress, saveProgress, unlockItem, updateUser,
  buildScoreBoard, browserStorage,
  listProfiles, activeProfileId, activeProfileName, createProfile, switchProfile,
  renameProfile, deleteProfile, normalizeFontScale, normalizeTimeLimit,
  exportBackup, importBackup, backupFileName,
  MAX_PROFILES, TIME_LIMIT_MAX, type FontScale
} from './core/store';
import {
  clearReview, daysLearnedTotal, findBankQuestion, MASTER_STAGE,
  recordReviewCorrect, recordWrong, recentDays, recordDailyAnswer, recordDailyRead, reviewDue,
  reviewLearning, reviewMastered, reviewStats,
  streakDays, todayStat, type ReviewEntry
} from './core/review';
import {
  hasParentLock, setParentPin, disableParentLock, verifyPin, unlockParent,
  isParentUnlocked, lockParent, isValidPin
} from './core/parental';
import { BattleScene, preloadModel, onModelProgress, offModelProgress, isWebGLAvailable } from './scene/battle-scene-bridge';
import { BattleScene2D } from './scene/battle-scene-2d';
import { heroImageName, monsterImageName, preloadCharacterImage } from './scene/character-images';

type RenderMode = '3d' | '2.5d';

/** 两种渲染器的公共契约，战斗流程无需关心当前是哪一版。 */
interface BattleRenderer {
  onModelReady?: (side: 'hero' | 'monster') => void;
  setHero(role: Role): void;
  setMonster(monster: Monster): void;
  heroAttack(): void;
  monsterAttack(): void;
  hit(side: 'hero' | 'monster', opts?: { crit?: boolean; damage?: number }): void;
  celebrate?(): void;
  dispose(): void;
}

const RENDER_MODE_KEY = 'english_warrior_render_mode_v1';

/** 界面语言：启动时读取偏好；学习题内容不随此切换。 */
loadUiLang({ get: (key) => browserStorage.get(key) });

/** 构建开关：VITE_NO_3D=1 时整作只保留 2.5D 蜡笔立绘，不加载任何 3D 模型（瘦包发布用）。 */
const NO_3D = import.meta.env.VITE_NO_3D === '1';

function loadRenderMode(): RenderMode {
  if (NO_3D) return '2.5d';
  return browserStorage.get(RENDER_MODE_KEY) === '2.5d' ? '2.5d' : '3d';
}

function saveRenderMode(mode: RenderMode): void {
  browserStorage.set(RENDER_MODE_KEY, mode);
}

interface ReadingQuestion {
  prompt: string;
  options: string[];
  answer: number;
  /** 判断题标记：tools/add_reading_tf.py 生成，v26 起 */
  tf?: boolean;
}

interface Reading {
  id: string;
  itemId: string;
  title: string;
  passage: string;
  translation: string;
  words: Array<{ en: string; zh: string }>;
  questions: ReadingQuestion[];
  level?: string;
}

const READINGS = readingsData as Reading[];

/** 每通过多少关设置一次阅读挑战（第 4、8、12…关胜利后须读完一篇短文才能进下一关）。 */
const CHALLENGE_EVERY = 4;

/** 第 n 次挑战（n = 通关数/4）对应的短文，按顺序循环全部短文。 */
function challengeArticle(clearedLevel: number): Reading {
  const index = (Math.floor(clearedLevel / CHALLENGE_EVERY) - 1) % READINGS.length;
  return READINGS[index];
}

/** 打开当前待完成的阅读挑战：进入阅读页并自动展开对应短文。 */
function openReadingChallenge(): void {
  const pending = progress.challengePending;
  if (pending == null) {
    renderReading();
    return;
  }
  renderReading();
  renderReadingDetail(challengeArticle(pending));
  document.querySelector('#reading-detail')?.scrollIntoView({ behavior: 'smooth', block: 'start' });
}
const app = document.querySelector<HTMLDivElement>('#app')!;

const audio = new GameAudio();
let progress = loadProgress();
let user = loadUser();

/** 把字号档位与高对比度设置写到 <html>，由 CSS 变量驱动全站样式。
 *  必须在首次 render 前调用；切换档案后也要重新调用（设置随档案隔离）。 */
function applyAccessibility(): void {
  const root = document.documentElement;
  root.dataset.fontScale = normalizeFontScale(user.fontScale);
  root.dataset.highContrast = String(Boolean(user.highContrast));
}
let battle: Battle | null = null;
let scene: BattleRenderer | null = null;
let renderMode: RenderMode = loadRenderMode();
/** 当前战斗已注册的模型进度回调，切场景时注销，避免闭包堆积。 */
let activeProgressHooks: Array<[string, (ratio: number) => void]> = [];
let locked = false;
let toastTimer = 0;
let playTimer = 0;
let lastTick = Date.now();
let battleStartedAt = Date.now();

function escapeHtml(value: string): string {
  return value.replace(/[&<>"']/g, (char) => ({
    '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;'
  })[char] ?? char);
}

function toast(message: string): void {
  const node = document.querySelector<HTMLElement>('#toast');
  if (!node) return;
  node.textContent = message;
  node.classList.add('visible');
  window.clearTimeout(toastTimer);
  toastTimer = window.setTimeout(() => node.classList.remove('visible'), 1800);
}

/**
 * 弹出 PIN 输入框，返回输入的 4 位数字（取消返回 null）。
 * validate 提供时按其结果决定能否提交，用于「验证旧密码」与「设置新密码」两种场景。
 */
function askPinValue(title: string, hint: string, validate?: (pin: string) => boolean): Promise<string | null> {
  return new Promise((resolve) => {
    const overlay = document.createElement('div');
    overlay.className = 'overlay parent-pin-overlay';
    overlay.innerHTML = `
      <div class="overlay-card parent-pin-card">
        <h2>${icon('shield', 22, 'h-ic')}${escapeHtml(title)}</h2>
        <p class="muted">${escapeHtml(hint)}</p>
        <input type="tel" inputmode="numeric" maxlength="4" class="parent-pin-input"
               placeholder="••••" aria-label="家长密码" autocomplete="off" />
        <p class="pin-error" aria-live="polite"></p>
        <div class="actions">
          <button class="btn" data-pin-cancel>取消</button>
          <button class="btn primary" data-pin-ok>确定</button>
        </div>
      </div>`;
    document.body.appendChild(overlay);
    const input = overlay.querySelector<HTMLInputElement>('.parent-pin-input')!;
    const error = overlay.querySelector<HTMLElement>('.pin-error')!;
    const close = (value: string | null) => {
      overlay.remove();
      resolve(value);
    };
    const submit = () => {
      const pin = input.value.trim();
      if (!isValidPin(pin)) {
        error.textContent = '请输入 4 位数字';
        return;
      }
      if (validate && !validate(pin)) {
        error.textContent = '密码不正确，请重试';
        input.value = '';
        input.focus();
        return;
      }
      close(pin);
    };
    overlay.querySelector('[data-pin-cancel]')?.addEventListener('click', () => close(null));
    overlay.querySelector('[data-pin-ok]')?.addEventListener('click', submit);
    input.addEventListener('input', () => {
      input.value = input.value.replace(/\D/g, '').slice(0, 4);
      error.textContent = '';
    });
    input.addEventListener('keydown', (event) => {
      if (event.key === 'Enter') submit();
      if (event.key === 'Escape') close(null);
    });
    input.focus();
  });
}

/** 验证家长 PIN：正确则解锁本次会话并返回 true。 */
function askParentPin(): Promise<boolean> {
  return askPinValue('家长验证', '此操作需要家长密码（4 位数字）', (pin) => unlockParent(pin))
    .then((pin) => pin !== null);
}

/** 设置新 PIN 的通用流程。 */
function askNewPin(title: string, onSet: (pin: string) => void): void {
  void askPinValue(title, '请输入 4 位数字，请记牢', (pin) => isValidPin(pin)).then((pin) => {
    if (pin) onSet(pin);
  });
}

/** 敏感操作守卫：无锁或已解锁直接执行；否则先验证 PIN。拒绝时可选回滚。 */
function guardParent(action: () => void, onDeny?: () => void): void {
  if (!hasParentLock() || isParentUnlocked()) {
    action();
    return;
  }
  void askParentPin().then((ok) => { if (ok) action(); else onDeny?.(); });
}

/**
 * 检查新达成的徽章：写入档案并逐个弹提示。
 * silent 用于启动时——老存档早已达标的徽章只记录、不弹提示。
 */
function syncAchievements(silent = false): void {
  const fresh = recordNewAchievements(progress);
  if (!fresh.length) return;
  saveProgress(progress);
  if (silent) return;
  fresh.forEach((def, i) => window.setTimeout(() => toast(`成就解锁：${def.name}`), 600 * (i + 1)));
}

function cleanupBattle(): void {
  window.clearInterval(playTimer);
  for (const [path, cb] of activeProgressHooks) offModelProgress(path, cb);
  activeProgressHooks = [];
  scene?.dispose();
  scene = null;
  battle = null;
  // 离开战斗页停止题目音频并恢复背景音量，避免听力音频残留、BGM 一直静音
  audio.stopQuestion();
  audio.setBattle(false);
  // 离开战斗页一并解除遮罩与滚动锁定，否则首页会滑不动
  document.body.classList.remove('modal-open');
}

function goHome(): void {
  cleanupBattle();
  renderHome();
}

type TabKey = 'profile' | 'shop' | 'home' | 'ranking' | 'settings';

/** 底部常驻菜单：顺序与小程序版一致，只显示图标，文字放进无障碍标签。 */
const TABS: Array<{ key: TabKey; nav: string; icon: IconName; label: string }> = [
  { key: 'profile', nav: 'roles', icon: 'profile', label: 'nav.profile' },
  { key: 'shop', nav: 'shop', icon: 'shop', label: 'nav.shop' },
  { key: 'home', nav: 'home', icon: 'home', label: 'nav.home' },
  { key: 'ranking', nav: 'scores', icon: 'ranking', label: 'nav.ranking' },
  { key: 'settings', nav: 'settings', icon: 'settings', label: 'nav.settings' }
];

/** 五个页面各自的轻松可爱风背景图（SVG，随页面切换）。 */
const PAGE_BG: Record<TabKey, string> = {
  profile: '/backgrounds/profile.svg',
  shop: '/backgrounds/shop.svg',
  home: '/backgrounds/home.svg',
  ranking: '/backgrounds/ranking.svg',
  settings: '/backgrounds/settings.svg'
};

/** PWA 安装引导：Chrome/Edge 走 beforeinstallprompt，iOS Safari 走手动说明。 */
interface InstallPromptEvent extends Event {
  prompt: () => Promise<void>;
  userChoice: Promise<{ outcome: 'accepted' | 'dismissed' }>;
}
let deferredInstallPrompt: InstallPromptEvent | null = null;
const INSTALL_DISMISS_KEY = 'ew-install-dismissed';

window.addEventListener('beforeinstallprompt', (event) => {
  event.preventDefault();
  deferredInstallPrompt = event as InstallPromptEvent;
});

function isStandaloneMode(): boolean {
  return window.matchMedia('(display-mode: standalone)').matches
    || (window.navigator as Navigator & { standalone?: boolean }).standalone === true;
}

function installHintHtml(): string {
  if (isStandaloneMode() || browserStorage.get(INSTALL_DISMISS_KEY) === '1') return '';
  const canInstall = deferredInstallPrompt !== null;
  const ua = navigator.userAgent;
  const isIOS = /iPad|iPhone|iPod/.test(ua)
    || (navigator.platform === 'MacIntel' && navigator.maxTouchPoints > 1);
  const tip = canInstall
    ? '点一下就能把英语勇士放到桌面，下次打开更方便。'
    : isIOS
      ? '在 Safari 点「分享」→「添加到主屏幕」，就能像 App 一样打开。'
      : '在浏览器菜单选择「安装应用」或「添加到主屏幕」，即可离线打开。';
  return `
    <section class="card install-card" id="install-card">
      <div>
        <h2>${icon('plus', 22, 'h-ic')}装到桌面</h2>
        <p class="muted">${tip}</p>
      </div>
      <div class="actions">
        ${canInstall ? '<button class="btn small primary" id="install-accept">立即安装</button>' : ''}
        <button class="btn small" id="install-dismiss">不再提示</button>
      </div>
    </section>`;
}

function bindInstallHint(): void {
  document.querySelector('#install-accept')?.addEventListener('click', async () => {
    const prompt = deferredInstallPrompt;
    if (!prompt) return;
    await prompt.prompt();
    await prompt.userChoice;
    deferredInstallPrompt = null;
    document.querySelector('#install-card')?.classList.add('hidden');
  });
  document.querySelector('#install-dismiss')?.addEventListener('click', () => {
    browserStorage.set(INSTALL_DISMISS_KEY, '1');
    document.querySelector('#install-card')?.classList.add('hidden');
  });
}

function shell(content: string, active: TabKey = 'home'): string {
  document.body.style.setProperty('--page-bg', `url('${PAGE_BG[active]}')`);
  return `
    <div class="app-shell">
      <header class="topbar">
        <button class="brand" data-nav="home">英语勇士</button>
        <span class="topbar-sub">轻 3D 英语闯关</span>
      </header>
      ${content}
      <nav class="tabbar" aria-label="底部菜单">
        ${TABS.map((tab) => `
          <button class="tabbar-item ${tab.key === active ? 'active' : ''}" data-nav="${tab.nav}"
            aria-label="${t(tab.label)}" title="${t(tab.label)}" ${tab.key === active ? 'aria-current="page"' : ''}>
            <span class="tabbar-icon" aria-hidden="true">${icon(tab.icon, 26)}</span>
          </button>`).join('')}
      </nav>
      <div id="toast" class="toast" role="status"></div>
    </div>`;
}

/**
 * 首页对峙展示区：左侧勇士团队、右侧怪兽团队，双方各自前后堆叠。
 * 每张立绘加白色弧光（仅首页 CSS 类 .showdown-figure），不改原角色贴图。
 * 当前使用的角色与本关怪兽居中最大，邻近角色/怪兽作为队友在两侧稍小堆叠。
 * 背景是蜡笔宇宙（/backgrounds/showdown-space.svg），不加 VS 圆牌，双方直接在星空中对峙。
 */
function renderHeroShowdown(role: Role): string {
  const monster = getMonster(progress.level);
  // 勇士队友：优先取已解锁、离当前角色较近的角色，排除当前角色本身
  const allies = getRolesWithUnlock(progress.bestLevel)
    .filter((r) => r.unlocked && r.id !== role.id)
    .sort((a, b) => Math.abs(a.unlockLevel - role.unlockLevel) - Math.abs(b.unlockLevel - role.unlockLevel))
    .slice(0, 2);
  // 怪兽队友：按索引取当前怪兽前后各一只，循环边界
  const mIdx = MONSTERS.findIndex((m) => m.id === monster.id);
  const mobs = [
    MONSTERS[(mIdx - 1 + MONSTERS.length) % MONSTERS.length],
    MONSTERS[(mIdx + 1) % MONSTERS.length]
  ];

  const figure = (src: string, alt: string, cls: string) =>
    `<img class="showdown-figure ${cls}" src="${src}" alt="${escapeHtml(alt)}" loading="lazy" />`;

  return `
    <div class="hero-visual showdown" style="--hero-color:${cssColor(role.color)};--hero-accent:${cssColor(role.accent)}">
      <div class="showdown-side showdown-heroes">
        ${allies[0] ? figure(heroImageName(allies[0]), allies[0].name, 'flank left') : ''}
        ${figure(heroImageName(role), role.name, 'lead')}
        ${allies[1] ? figure(heroImageName(allies[1]), allies[1].name, 'flank right') : ''}
      </div>
      <div class="showdown-side showdown-monsters">
        ${figure(monsterImageName(mobs[0]), mobs[0].name, 'flank left')}
        ${figure(monsterImageName(monster), monster.name, 'lead')}
        ${figure(monsterImageName(mobs[1]), mobs[1].name, 'flank right')}
      </div>
    </div>`;
}

/** 章节地图：当前章节进度 + 可展开的全部章节列表。 */
function renderChapterMap(): string {
  const current = chapterOfLevel(progress.level);
  const pct = Math.round(chapterProgress(current, progress.level) * 100);
  const cleared = CHAPTERS.filter((ch) => chapterCleared(ch, progress.bestLevel)).length;
  return `
    <section class="card chapter-card" id="chapter-card">
      <div class="chapter-head">
        <div class="chapter-now" style="--chapter-color:${current.color}">
          <span class="chapter-badge">${icon(current.iconName as IconName, 20, 'h-ic')}</span>
          <div>
            <p class="eyebrow">第 ${current.index} 章 · ${cleared}/${CHAPTERS.length} 已通关</p>
            <strong>${escapeHtml(current.name)}</strong>
            <p class="muted">${escapeHtml(current.subtitle)} · 第 ${current.from}–${current.to} 关</p>
          </div>
        </div>
        <button class="btn small" id="chapter-toggle">${icon('magnifier', 15, 'btn-ic')}${t('chapter.map')}</button>
      </div>
      <div class="chapter-progress"><span style="width:${pct}%"></span></div>
      <div class="chapter-grid" id="chapter-grid" hidden>
        ${CHAPTERS.map((ch) => {
          const done = chapterCleared(ch, progress.bestLevel);
          const now = chapterCurrent(ch, progress.level);
          const p = Math.round(chapterProgress(ch, progress.bestLevel) * 100);
          return `<div class="chapter-node ${done ? 'done' : ''} ${now ? 'current' : ''}" style="--chapter-color:${ch.color}">
            <span class="chapter-node-icon">${icon(ch.iconName as IconName, 18, 'h-ic')}</span>
            <div>
              <strong>第 ${ch.index} 章 · ${escapeHtml(ch.name)}</strong>
              <p class="muted">${escapeHtml(ch.subtitle)}</p>
              <div class="chapter-mini-bar"><span style="width:${p}%"></span></div>
            </div>
            <span class="chapter-state">${done ? '已通关' : now ? '进行中' : '未开始'}</span>
          </div>`;
        }).join('')}
      </div>
    </section>`;
}

function renderHome(): void {
  const status = getPlaytimeStatus();
  const role = getRole(user.role);
  const board = buildScoreBoard(progress);
  const rv = reviewStats(progress);
  const daily = todayStat(progress);
  const streak = streakDays(progress);
  const totalItems = ITEMS.reduce((sum, item) => sum + (progress.inventory[item.id] ?? 0), 0);
  const tasks = dailyTaskStates(progress);
  const pet = progress.pet ?? defaultPet();
  const petSkin = currentSkin(pet);
  const petExp = expInLevel(pet.exp);
  const petRole = getRole(petSkin.roleId);
  app.innerHTML = shell(`
    <main class="screen home-screen">
      ${renderChapterMap()}
      <section class="hero-card card">
        <div class="hero-copy">
          <p class="eyebrow">${t('home.progress')}</p>
          <h1>第 ${progress.level} 关 · ${escapeHtml(getStage(progress.level).name)}</h1>
          <p class="muted">${escapeHtml(getStage(progress.level).desc)}。答对英语题，击败怪物，解锁新角色。</p>
          <div class="stats">
            <div><strong>${progress.bestLevel}</strong><span>最高关卡</span></div>
            <div><strong>${progress.totalCorrect}</strong><span>答对题数</span></div>
            <div><strong>${progress.totalWrong}</strong><span>答错题数</span></div>
          </div>
          <div class="actions">
            <button class="btn primary" data-nav="battle">${icon('sword', 20, 'btn-ic')}${t('home.start')}</button>
            <button class="btn" data-nav="reading">${icon('book', 20, 'btn-ic')}${t('home.read')}</button>
          </div>
        </div>
        ${renderHeroShowdown(role)}
      </section>
      ${installHintHtml()}
      <section class="card info-card">
        <div>
          <h2>${icon('speaker', 22, 'h-ic')}${t('home.speaking')}</h2>
          <p class="muted">${t('home.speakingDesc')}</p>
        </div>
        <button class="btn small" data-nav="speaking">${icon('speaker', 16, 'btn-ic')}${t('home.go')}</button>
      </section>
      <section class="card pet-card" id="pet-card">
        <img class="pet-avatar" src="${heroImageName(petRole)}" alt="${escapeHtml(petSkin.name)}" />
        <div class="pet-info">
          <h2>${icon('star', 20, 'h-ic')}${t('home.pet')} · ${escapeHtml(petSkin.name)} <span class="pet-level">Lv.${pet.level}</span></h2>
          <p class="muted">每答对一题就长经验，升级解锁新伙伴</p>
          <div class="pet-exp"><span style="width:${petExp.need ? Math.round(petExp.current / petExp.need * 100) : 100}%"></span></div>
          <p class="muted">${petExp.need ? `${petExp.current} / ${petExp.need} 经验` : '已满级'}</p>
          <div class="pet-skins">
            ${PET_SKINS.map((skin) => {
              const unlocked = skin.unlockLevel <= pet.level;
              const active = skin.id === pet.skin;
              return `<button class="pet-skin ${active ? 'active' : ''} ${unlocked ? '' : 'locked'}"
                        data-pet-skin="${skin.id}" ${unlocked ? '' : 'disabled'}
                        title="${unlocked ? escapeHtml(skin.name) : `Lv.${skin.unlockLevel} 解锁`}">
                        ${escapeHtml(skin.name)}</button>`;
            }).join('')}
          </div>
        </div>
      </section>
      <section class="card daily-card">
        <h2>${icon('flag', 22, 'h-ic')}今日任务</h2>
        <div class="daily-list">
          ${tasks.map((task) => `
            <div class="daily-item ${task.claimed ? 'claimed' : task.done ? 'ready' : ''}">
              <span class="daily-ic">${icon(task.done || task.claimed ? 'check' : task.def.icon, 20)}</span>
              <div class="daily-info">
                <strong>${escapeHtml(task.def.name)}</strong>
                <span class="muted">${escapeHtml(task.def.desc)} · 奖励 ${escapeHtml(getItem(task.def.rewardItem)?.name ?? '')}</span>
              </div>
              ${task.claimed
                ? `<span class="daily-claimed">已领取</span>`
                : task.done
                  ? `<button class="btn small primary" data-claim="${task.def.id}">领 ${escapeHtml(getItem(task.def.rewardItem)?.name ?? '奖励')}</button>`
                  : `<span class="daily-progress">${task.value}/${task.def.goal}</span>`}
            </div>`).join('')}
        </div>
      </section>
      <section class="card info-card">
        <div>
          <h2>${icon('cube', 22, 'h-ic')}${t('home.toolbox')}</h2>
          <p class="muted">词汇量测试 · 单位对照 · 数字读法 · 动词表 · 常用口语</p>
        </div>
        <button class="btn small" data-nav="toolbox">${icon('cube', 16, 'btn-ic')}打开百宝箱</button>
      </section>
      <section class="card info-card">
        <div>
          <h2>${icon('profile', 22, 'h-ic')}我的勇士</h2>
          <p class="muted">${escapeHtml(role.name)} · 最高第 ${progress.bestLevel} 关可解锁更多形象</p>
        </div>
        <button class="btn small" data-nav="roles">${icon('back', 16, 'btn-ic')}切换角色</button>
      </section>
      <section class="card info-card">
        <div>
          <h2>${icon('shield', 22, 'h-ic')}道具背包</h2>
          <p class="muted">共持有 ${totalItems} 个道具 · 阅读短文解锁，战斗中可用</p>
        </div>
        <button class="btn small" data-nav="shop">${icon('shop', 16, 'btn-ic')}查看背包</button>
      </section>
      <section class="card info-card">
        <div>
          <h2>${icon('chart', 22, 'h-ic')}${t('home.scores')}</h2>
          <p class="muted">最高连对 ${board.bestCombo} · 答对率 ${board.accuracy}% · 数据只存本机</p>
        </div>
        <button class="btn small" data-nav="scores">${icon('chart', 16, 'btn-ic')}查看成绩</button>
      </section>
      <section class="card info-card">
        <div>
          <h2>${icon('chart', 22, 'h-ic')}${t('home.report')}</h2>
          <p class="muted">答题趋势 · 打卡日历 · 薄弱题型，一眼看懂进步</p>
        </div>
        <button class="btn small" data-nav="report">${icon('chart', 16, 'btn-ic')}查看报告</button>
      </section>
      <section class="card info-card review-card">
        <div>
          <h2>${icon('magnifier', 22, 'h-ic')}${t('home.review')}</h2>
          <p class="muted">今天作答 ${daily.answered} 题 · 连续打卡 ${streak} 天 · 已学 ${daysLearnedTotal(progress)} 天</p>
          <p class="review-due">${rv.due > 0
            ? `有 ${rv.due} 道错题到期待复习，闯关时会优先回炉`
            : rv.learning + rv.mastered > 0
              ? `错题都在练习中（在练 ${rv.learning} · 已掌握 ${rv.mastered}）`
              : '还没有错题，答错的题会自动记在这里，隔 1 天、3 天、7 天再考一次'}</p>
        </div>
        <button class="btn small" data-nav="review">${icon('book', 16, 'btn-ic')}${rv.due > 0 ? `复习 ${rv.due} 题` : '查看错题本'}</button>
      </section>
      <section class="card info-card">
        <div>
          <h2>${icon('clock', 22, 'h-ic')}${t('home.time')}</h2>
          <p class="muted">${status.unlimited ? `当前档案不限制时长（每日限时设在设置里）` : `当前档案剩余约 ${status.remainMin} 分钟（每日 ${status.limitMin} 分钟，每个档案独立计算）`}</p>
        </div>
        <button class="btn small" data-nav="settings">${icon('settings', 16, 'btn-ic')}设置</button>
      </section>
    </main>`);
  bindNav();
  bindInstallHint();
  app.querySelector<HTMLButtonElement>('#chapter-toggle')?.addEventListener('click', () => {
    const grid = document.querySelector<HTMLElement>('#chapter-grid');
    if (!grid) return;
    grid.hidden = !grid.hidden;
    const btn = document.querySelector<HTMLButtonElement>('#chapter-toggle');
    if (btn) btn.innerHTML = `${icon('magnifier', 15, 'btn-ic')}${grid.hidden ? t('chapter.map') : t('chapter.collapse')}`;
  });
  app.querySelectorAll<HTMLButtonElement>('[data-pet-skin]').forEach((button) => {
    button.addEventListener('click', () => {
      if (!progress.pet) progress.pet = defaultPet();
      const skinId = button.dataset.petSkin ?? '';
      if (selectSkin(progress.pet, skinId)) {
        saveProgress(progress);
        renderHome();
        toast(`伙伴换成「${PET_SKINS.find((s) => s.id === skinId)?.name ?? ''}」`);
      }
    });
  });
  app.querySelectorAll<HTMLButtonElement>('[data-claim]').forEach((button) => {
    button.addEventListener('click', () => {
      const id = button.dataset.claim ?? '';
      if (!claimDailyTask(progress, id)) return;
      const def = dailyTaskStates(progress).find((state) => state.def.id === id)?.def;
      renderHome();
      toast(`任务完成，获得${escapeHtml(getItem(def?.rewardItem ?? '')?.name ?? '奖励')}`);
    });
  });
}

/** 两行折叠（渲染截断方案）：网格默认只保留前两行，其余卡片隐藏；
 *  按当前实际列数计算容量，不足两行时按钮不出现。角色页与徽章页共用。 */
let collapseResizeHandler: (() => void) | null = null;
let roleGroup: RoleGroup = 'all';

function applyTwoRowCollapse(grid: HTMLElement, button: HTMLButtonElement | null): void {
  const measure = (): void => {
    const tracks = (window.getComputedStyle(grid).gridTemplateColumns.split(' ').filter(Boolean).length) || 1;
    const capacity = tracks * 2;
    const cards = Array.from(grid.children) as HTMLElement[];
    const overflow = cards.length - capacity;
    if (overflow <= 0) {
      cards.forEach((card) => card.classList.remove('collapsed-hidden'));
      if (button) button.hidden = true;
      grid.dataset.collapsed = 'fit';
      return;
    }
    const open = grid.dataset.collapsed === 'open';
    cards.forEach((card, i) => card.classList.toggle('collapsed-hidden', !open && i >= capacity));
    if (button) {
      button.hidden = false;
      button.textContent = open ? '收起' : `展开全部（还有 ${overflow} 个）`;
    }
    if (grid.dataset.collapsed !== 'open') grid.dataset.collapsed = 'yes';
  };
  measure();
  button?.addEventListener('click', () => {
    grid.dataset.collapsed = grid.dataset.collapsed === 'open' ? 'yes' : 'open';
    measure();
  });
  // 窗口变化时折叠态要按新列数重算；已展开的保持展开。旧监听先摘掉，避免页面切换累积。
  if (collapseResizeHandler) window.removeEventListener('resize', collapseResizeHandler);
  collapseResizeHandler = () => {
    if (grid.dataset.collapsed !== 'open') measure();
  };
  window.addEventListener('resize', collapseResizeHandler);
}

function renderRoles(): void {
  const allRoles = getRolesWithUnlock(progress.bestLevel).slice().sort((a, b) => {
    // 使用中排第一，已解锁其次，未解锁最后——保证折叠时常用的都在前两行
    const rank = (r: typeof a): number => (user.role === r.id ? 0 : r.unlocked ? 1 : 2);
    return rank(a) - rank(b);
  });
  const roles = roleGroup === 'all' ? allRoles : allRoles.filter((r) => roleGroupOf(r.id) === roleGroup);
  const currentRole = getRole(user.role);
  const total = progress.totalCorrect + progress.totalWrong;
  const accuracy = total > 0 ? Math.round(progress.totalCorrect / total * 100) : 0;
  const achievements = achievementStates(progress);
  const unlockedCount = achievements.filter((state) => state.unlocked).length;
  app.innerHTML = shell(`
    <main class="screen">
      <div class="page-head">
        <h1>用户信息</h1>
        <button class="btn small back-btn" data-nav="home">${icon('back', 15, 'btn-ic')}返回</button>
      </div>
      <section class="card profile-card">
        <div class="profile-avatar" style="--hero-color:${cssColor(currentRole.color)};--hero-accent:${cssColor(currentRole.accent)}">
          <img src="${heroImageName(currentRole)}" alt="${escapeHtml(currentRole.name)}" width="64" height="64" />
        </div>
        <div class="profile-main">
          <label class="muted" for="nick-input">昵称</label>
          <input id="nick-input" class="nick-input" value="${escapeHtml(user.nickName)}" maxlength="16" autocomplete="off" />
          <p class="muted">${escapeHtml(currentRole.name)} · 第 ${progress.level} 关</p>
        </div>
        <div class="profile-stats">
          <div><strong>${progress.bestLevel}</strong><span>最高关卡</span></div>
          <div><strong>${progress.totalCorrect}</strong><span>答对题目</span></div>
          <div><strong>${accuracy}%</strong><span>正确率</span></div>
        </div>
      </section>
      <section class="card">
        <h2>选择角色形象 <span class="badge-count">${roles.filter((r) => r.unlocked).length}/${roles.length} 已解锁</span></h2>
        <div class="role-tabs" role="tablist" aria-label="角色主题分组">
          ${ROLE_GROUPS.map((g) => {
            const list = g.id === 'all' ? allRoles : allRoles.filter((r) => roleGroupOf(r.id) === g.id);
            const unlocked = list.filter((r) => r.unlocked).length;
            return `<button type="button" role="tab" class="role-tab ${roleGroup === g.id ? 'active' : ''}"
              data-role-group="${g.id}" aria-selected="${roleGroup === g.id}">${t(g.i18nKey)}<span class="role-tab-count">${unlocked}/${list.length}</span></button>`;
          }).join('')}
        </div>
        <div class="role-grid" data-collapse="roles">
          ${roles.map((role) => `
            <button class="role-card card ${role.unlocked ? '' : 'locked'} ${user.role === role.id ? 'current' : ''}" data-role="${role.id}" ${role.unlocked ? '' : 'disabled'}>
              <span class="role-thumb" style="background:${cssColor(role.accent)}33;border-color:${cssColor(role.accent)}">
                <img src="${heroImageName(role)}" alt="${escapeHtml(role.name)}" width="84" height="84" loading="lazy" />
              </span>
              <strong>${escapeHtml(role.name)}</strong>
              <span class="role-state ${user.role === role.id ? 'on' : ''}">${
                user.role === role.id ? `${icon('check', 15, 'h-ic')}使用中`
                : role.unlocked ? `${icon('star', 15, 'h-ic')}可使用`
                : `${icon('lock', 15, 'h-ic')}${role.unlockText}`
              }</span>
            </button>`).join('')}
        </div>
        <div class="actions"><button class="btn small collapse-toggle" id="roles-collapse" hidden>展开全部</button></div>
      </section>
      <section class="card">
        <h2>${icon('star', 20, 'h-ic')}成就徽章 <span class="badge-count">${unlockedCount}/${achievements.length}</span></h2>
        <div class="badge-grid">
          ${achievements.map((state) => {
            const secret = state.def.hidden && !state.unlocked;
            return `
            <div class="badge ${state.unlocked ? 'unlocked' : ''} ${secret ? 'secret' : ''}" title="${secret ? '神秘成就 · 达成后揭晓' : escapeHtml(state.def.desc)}">
              <span class="medal">
                <span class="medal-ring"></span>
                <span class="medal-ic">${icon(secret || !state.unlocked ? 'lock' : state.def.icon, 24)}</span>
                <span class="medal-ribbon"></span>
              </span>
              <strong>${secret ? '???' : escapeHtml(state.def.name)}</strong>
              <span class="badge-progress">${secret ? '???' : `${state.value}/${state.def.goal}`}</span>
            </div>`;
          }).join('')}
        </div>
        <div class="actions"><button class="btn small collapse-toggle" id="badges-collapse" hidden>展开全部</button></div>
      </section>
    </main>`, 'profile');
  bindNav();
  applyTwoRowCollapse(
    app.querySelector<HTMLElement>('.role-grid')!,
    app.querySelector<HTMLButtonElement>('#roles-collapse')
  );
  applyTwoRowCollapse(
    app.querySelector<HTMLElement>('.badge-grid')!,
    app.querySelector<HTMLButtonElement>('#badges-collapse')
  );
  app.querySelector<HTMLInputElement>('#nick-input')?.addEventListener('change', (event) => {
    const value = (event.target as HTMLInputElement).value.trim();
    if (!value || value === user.nickName) return;
    user = updateUser({ nickName: value });
    toast('昵称已更新');
  });
  app.querySelectorAll<HTMLButtonElement>('[data-role-group]').forEach((button) => {
    button.addEventListener('click', () => {
      roleGroup = (button.dataset.roleGroup ?? 'all') as RoleGroup;
      renderRoles();
    });
  });
  app.querySelectorAll<HTMLButtonElement>('[data-role]').forEach((button) => {
    button.addEventListener('click', () => {
      const id = button.dataset.role ?? 'wizard';
      user = updateUser({ role: id });
      if (!NO_3D && getRole(id).hasModel) preloadModel(`/models/hero-${id}.glb`); // 切角色后立即取模型，进战斗不必等
      preloadCharacterImage(heroImageName(getRole(id))); // 2.5D 立绘与头像同步预热
      toast(`已切换为 ${getRole(id).name}`);
      renderRoles();
    });
  });
}

function renderSettings(): void {
  app.innerHTML = shell(`
    <main class="screen settings-screen">
      <div class="page-head">
        <h1>设置</h1>
        <button class="btn small back-btn" data-nav="home">${icon('back', 15, 'btn-ic')}返回</button>
      </div>
      <section class="card setting-row parent-lock-row">
        <div class="setting-title">${icon('shield', 24, 'h-ic')}<span><strong>家长锁</strong><p class="muted">${hasParentLock()
          ? '已开启：修改限时、重置进度、导入存档、删除档案需输入家长密码'
          : '开启后，修改限时等敏感操作需输入 4 位家长密码'}</p></span></div>
        <div class="actions">
          ${hasParentLock()
            ? `<button class="btn small" id="parent-change-pin">${icon('pen', 14, 'btn-ic')}修改密码</button>
               <button class="btn small" id="parent-disable">${icon('back', 14, 'btn-ic')}关闭</button>`
            : `<button class="btn small" id="parent-enable">${icon('shield', 14, 'btn-ic')}开启</button>`}
        </div>
      </section>
      <section class="card setting-row">
        <div class="setting-title">${icon('book', 24, 'h-ic')}<span><strong>界面语言</strong><p class="muted">只切换菜单与按钮文字，学习内容不变</p></span></div>
        <div class="lang-group" role="group" aria-label="界面语言">
          <button class="btn small ${getUiLang() === 'zh' ? 'active' : ''}" data-ui-lang="zh" aria-pressed="${getUiLang() === 'zh'}">中文</button>
          <button class="btn small ${getUiLang() === 'en' ? 'active' : ''}" data-ui-lang="en" aria-pressed="${getUiLang() === 'en'}">English</button>
        </div>
      </section>
      <section class="card setting-row">
        <div class="setting-title">${icon('speaker', 24, 'h-ic')}<span><strong>背景音乐与音效</strong><p class="muted">首次点击页面后浏览器才允许播放音频</p></span></div>
        <button class="toggle" data-toggle="sound" aria-pressed="${user.sound}">${user.sound ? '开启' : '关闭'}</button>
      </section>
      <section class="card setting-row">
        <div class="setting-title">${icon('speaker', 24, 'h-ic')}<span><strong>听力语速</strong><p class="muted">慢速适合刚启蒙的孩子，答对率上来了再调快</p></span></div>
        <div class="lang-group" role="group" aria-label="听力语速">
          ${[['0.8', '慢速'], ['1', '正常'], ['1.2', '快速']].map(([v, label]) => `
            <button class="btn small ${String(user.speechRate ?? 1) === v ? 'active' : ''}" data-speech-rate="${v}" aria-pressed="${String(user.speechRate ?? 1) === v}">${label}</button>`).join('')}
        </div>
      </section>
      <section class="card setting-row">
        <div class="setting-title">${icon('clock', 24, 'h-ic')}<span><strong>每日闯关提醒</strong><p class="muted">${notificationsSupported() ? `每天固定时间提醒打卡（当前设定 ${reminderHour()} 点），安装到桌面后效果最佳` : '当前浏览器不支持通知，可先安装到桌面再试'}</p></span></div>
        <div class="reminder-group">
          <button class="toggle" id="reminder-toggle" aria-pressed="${reminderEnabled()}">${reminderEnabled() ? '开启' : '关闭'}</button>
          ${reminderEnabled() ? `<select id="reminder-hour" aria-label="提醒时刻">${Array.from({ length: 24 }, (_, h) => `<option value="${h}" ${h === reminderHour() ? 'selected' : ''}>${h} 点</option>`).join('')}</select>` : ''}
        </div>
      </section>
      <section class="card setting-row">
        <div class="setting-title">${icon('vibrate', 24, 'h-ic')}<span><strong>受击震动</strong><p class="muted">仅在支持震动 API 的设备上生效</p></span></div>
        <button class="toggle" data-toggle="vibrate" aria-pressed="${user.vibrate}">${user.vibrate ? '开启' : '关闭'}</button>
      </section>
      <section class="card setting-row time-limit-row">
        <div class="setting-title">${icon('clock', 24, 'h-ic')}<span><strong>每日限时设置</strong><p class="muted">当前档案每天可游玩的上限：<strong id="time-limit-value">${user.timeLimitMin === 0 ? '不限' : `${user.timeLimitMin} 分钟`}</strong>（每个档案独立计算）</p></span></div>
        <div class="time-limit-slider">
          <input type="range" id="time-limit-range" min="0" max="${TIME_LIMIT_MAX}" step="5" value="${user.timeLimitMin}"
                 aria-label="每日限时分钟数，0 表示不限制" />
          <div class="slider-scale"><span>0（不限）</span><span>30</span><span>${TIME_LIMIT_MAX}</span></div>
        </div>
      </section>
      <section class="card profiles-card">
        <div class="setting-title">${icon('star', 24, 'h-ic')}<span><strong>玩家档案</strong><p class="muted">每个孩子的进度、错题本、打卡与每日限时各自独立（最多 ${MAX_PROFILES} 个）</p></span></div>
        <div class="profile-list">
          ${listProfiles().map((p) => `
            <div class="profile-item ${p.id === activeProfileId() ? 'active' : ''}" data-profile="${p.id}">
              <button class="profile-name" data-profile-switch="${p.id}" title="切换到此档案">${p.id === activeProfileId() ? icon('check', 14, 'btn-ic') : ''}${p.name}</button>
              <button class="profile-rename" data-profile-rename="${p.id}" title="重命名">${icon('pen', 13, 'btn-ic')}</button>
              ${listProfiles().length > 1 ? `<button class="profile-delete" data-profile-delete="${p.id}" title="删除档案">${icon('trash', 13, 'btn-ic')}</button>` : ''}
            </div>`).join('')}
        </div>
        ${listProfiles().length < MAX_PROFILES ? `<button class="btn small" id="profile-add">${icon('plus', 14, 'btn-ic')}新建档案</button>` : ''}
      </section>
      <section class="card setting-row accessibility-row">
        <div class="setting-title">${icon('book', 24, 'h-ic')}<span><strong>字体大小</strong><p class="muted">看不清题目时可调大，全站立即生效</p></span></div>
        <div class="font-scale-group" role="group" aria-label="字体大小">
          ${([['normal', '标准'], ['large', '大'], ['xlarge', '特大']] as Array<[FontScale, string]>).map(([key, label]) => `
            <button class="font-scale-btn ${normalizeFontScale(user.fontScale) === key ? 'active' : ''}" data-font-scale="${key}" aria-pressed="${normalizeFontScale(user.fontScale) === key}">${label}</button>`).join('')}
        </div>
      </section>
      <section class="card setting-row">
        <div class="setting-title">${icon('star', 24, 'h-ic')}<span><strong>高对比度</strong><p class="muted">加深文字与边框，光线不足时更清楚</p></span></div>
        <button class="toggle" data-toggle="highContrast" aria-pressed="${Boolean(user.highContrast)}">${user.highContrast ? '开启' : '关闭'}</button>
      </section>
      ${NO_3D ? '' : `<section class="card setting-row">
        <div class="setting-title">${icon('cube', 24, 'h-ic')}<span><strong>画面模式</strong><p class="muted">3D 为真实模型；2.5D 为 Canvas 手绘分层。战斗中也可随时切换对比</p></span></div>
        <button class="toggle" data-toggle-render aria-pressed="${renderMode === '2.5d'}">${renderMode === '2.5d' ? '2.5D' : '3D'}</button>
      </section>`}
      <section class="card setting-row backup-row">
        <div class="setting-title">${icon('shield', 24, 'h-ic')}<span><strong>存档备份与恢复</strong><p class="muted">换手机或担心误删时，先把全部档案导出保存；导入会覆盖本机现有档案</p></span></div>
        <div class="actions">
          <button class="btn small" id="backup-export">${icon('plus', 15, 'btn-ic')}导出存档</button>
          <button class="btn small" id="backup-import">${icon('back', 15, 'btn-ic')}导入存档</button>
        </div>
        <input type="file" id="backup-file" accept="application/json,.json" hidden />
        <p class="muted" id="backup-status" role="status"></p>
      </section>
      <section class="card setting-row">
        <div class="setting-title">${icon('trash', 24, 'h-ic')}<span><strong>重置进度</strong><p class="muted">清空关卡、道具与统计数据，不可恢复</p></span></div>
        <button class="btn danger" id="reset-progress">重置</button>
      </section>
      <p class="footnote">代码 MIT 授权；题库、音频与美术素材 CC BY-NC-SA 4.0。</p>
    </main>`, 'settings');
  bindNav();
  app.querySelectorAll<HTMLButtonElement>('[data-toggle]').forEach((button) => {
    button.addEventListener('click', () => {
      const key = button.dataset.toggle as 'sound' | 'vibrate' | 'highContrast';
      const next = !user[key];
      user = updateUser({ [key]: next });
      if (key === 'sound') audio.setEnabled(next);
      if (key === 'highContrast') applyAccessibility();
      renderSettings();
    });
  });
  app.querySelector<HTMLInputElement>('#time-limit-range')?.addEventListener('input', (event) => {
    const minutes = normalizeTimeLimit((event.target as HTMLInputElement).value);
    const label = document.querySelector<HTMLElement>('#time-limit-value');
    if (label) label.textContent = minutes === 0 ? '不限' : `${minutes} 分钟`;
  });
  app.querySelector<HTMLInputElement>('#time-limit-range')?.addEventListener('change', (event) => {
    const slider = event.target as HTMLInputElement;
    const minutes = normalizeTimeLimit(slider.value);
    const oldMinutes = user.timeLimitMin;
    guardParent(() => {
      user = updateUser({ timeLimitMin: minutes });
      toast(minutes === 0 ? '当前档案已取消时长限制' : `当前档案每日限时 ${minutes} 分钟`);
    }, () => { slider.value = String(oldMinutes); });
  });
  app.querySelectorAll<HTMLButtonElement>('[data-ui-lang]').forEach((button) => {
    button.addEventListener('click', () => {
      const lang = button.dataset.uiLang === 'en' ? 'en' : 'zh';
      setUiLang(lang);
      browserStorage.set(UI_LANG_KEY, lang);
      renderSettings();
      toast(lang === 'en' ? 'Interface language: English' : '界面语言：中文');
    });
  });
  app.querySelectorAll<HTMLButtonElement>('[data-speech-rate]').forEach((button) => {
    button.addEventListener('click', () => {
      const rate = Number(button.dataset.speechRate);
      user = updateUser({ speechRate: rate });
      audio.setRate(rate);
      renderSettings();
      toast(rate < 1 ? '听力语速：慢速' : rate > 1 ? '听力语速：快速' : '听力语速：正常');
    });
  });
  const reminderToggle = app.querySelector<HTMLButtonElement>('#reminder-toggle');
  reminderToggle?.addEventListener('click', async () => {
    if (!reminderEnabled()) {
      const granted = await requestReminderPermission();
      if (!granted) {
        toast(notificationsSupported() ? '通知权限被拒绝，请在浏览器设置里允许后再开' : '当前浏览器不支持通知');
        return;
      }
      setReminderEnabled(true);
      startReminderTimer();
      toast(`每日提醒已开启：${reminderHour()} 点`);
    } else {
      setReminderEnabled(false);
      toast('每日提醒已关闭');
    }
    renderSettings();
  });
  app.querySelector<HTMLSelectElement>('#reminder-hour')?.addEventListener('change', (event) => {
    setReminderHour(Number((event.target as HTMLSelectElement).value));
    renderSettings();
    toast(`提醒时刻改为 ${reminderHour()} 点`);
  });
  app.querySelectorAll<HTMLButtonElement>('[data-font-scale]').forEach((button) => {
    button.addEventListener('click', () => {
      const scale = normalizeFontScale(button.dataset.fontScale);
      user = updateUser({ fontScale: scale });
      applyAccessibility();
      renderSettings();
      toast(`字体：${scale === 'normal' ? '标准' : scale === 'large' ? '大' : '特大'}`);
    });
  });
  app.querySelector<HTMLButtonElement>('[data-toggle-render]')?.addEventListener('click', () => {
    renderMode = renderMode === '3d' ? '2.5d' : '3d';
    saveRenderMode(renderMode);
    renderSettings();
    toast(`默认画面：${renderMode === '3d' ? '真实 3D' : '2.5D 手绘'}`);
  });
  app.querySelector<HTMLButtonElement>('#reset-progress')?.addEventListener('click', () => {
    guardParent(() => {
      if (!window.confirm('确定重置全部进度吗？此操作不可恢复。')) return;
      progress = resetProgress();
      toast('进度已重置');
      renderSettings();
    });
  });

  /* 存档备份与恢复 */
  app.querySelector<HTMLButtonElement>('#backup-export')?.addEventListener('click', () => {
    try {
      const text = exportBackup();
      const link = document.createElement('a');
      link.href = `data:application/json;charset=utf-8,${encodeURIComponent(text)}`;
      link.download = backupFileName();
      document.body.appendChild(link);
      link.click();
      link.remove();
      const status = document.querySelector<HTMLElement>('#backup-status');
      if (status) status.textContent = `已导出 ${listProfiles().length} 个档案，请把文件收好（微信收藏/网盘都行）。`;
    } catch {
      const status = document.querySelector<HTMLElement>('#backup-status');
      if (status) status.textContent = '导出失败，请重试或换用浏览器打开。';
    }
  });
  app.querySelector<HTMLButtonElement>('#backup-import')?.addEventListener('click', () => {
    document.querySelector<HTMLInputElement>('#backup-file')?.click();
  });
  app.querySelector<HTMLInputElement>('#backup-file')?.addEventListener('change', (event) => {
    const input = event.target as HTMLInputElement;
    const file = input.files?.[0];
    input.value = '';
    if (!file) return;
    const status = document.querySelector<HTMLElement>('#backup-status');
    const reader = new FileReader();
    reader.onload = () => {
      guardParent(() => {
        if (!window.confirm('导入会用备份覆盖本机全部档案，确定继续吗？')) return;
        try {
          const count = importBackup(String(reader.result));
          progress = loadProgress();
          user = loadUser();
          audio.setEnabled(user.sound);
          applyAccessibility();
          renderSettings();
          toast(`已恢复 ${count} 个档案`);
          if (status) status.textContent = '';
        } catch (error) {
          if (status) status.textContent = `导入失败：${error instanceof Error ? error.message : '文件不可用'}`;
        }
      });
    };
    reader.onerror = () => {
      if (status) status.textContent = '读取文件失败，请重试。';
    };
    reader.readAsText(file);
  });

  /* 档案管理 */
  app.querySelectorAll<HTMLButtonElement>('[data-profile-switch]').forEach((button) => {
    button.addEventListener('click', () => {
      const id = button.dataset.profileSwitch!;
      if (id === activeProfileId()) return;
      switchProfile(id);
      progress = loadProgress();
      user = loadUser();
      audio.setEnabled(user.sound);
      audio.setRate(user.speechRate ?? 1);
      applyAccessibility(); // 字号/对比度随档案隔离，切换后重新套用
      renderSettings(); // 先重渲染：toast 节点在 shell 内，必须在重渲染后再弹
      toast(`已切换到 ${activeProfileName()}`);
    });
  });
  app.querySelector<HTMLButtonElement>('#profile-add')?.addEventListener('click', () => {
    const name = window.prompt('给新玩家起个名字：');
    if (name === null) return;
    try {
      const info = createProfile(name);
      progress = loadProgress();
      user = loadUser();
      applyAccessibility();
      renderSettings();
      toast(`已创建档案「${info.name}」并切换过去`);
    } catch {
      toast(`最多只能建 ${MAX_PROFILES} 个档案`);
    }
  });
  app.querySelectorAll<HTMLButtonElement>('[data-profile-rename]').forEach((button) => {
    button.addEventListener('click', () => {
      const id = button.dataset.profileRename!;
      const target = listProfiles().find((p) => p.id === id);
      if (!target) return;
      const name = window.prompt('新名字：', target.name);
      if (!name) return;
      renameProfile(id, name);
      if (id === activeProfileId()) user = loadUser();
      renderSettings();
    });
  });
  app.querySelectorAll<HTMLButtonElement>('[data-profile-delete]').forEach((button) => {
    button.addEventListener('click', () => {
      guardParent(() => {
        const id = button.dataset.profileDelete!;
        const target = listProfiles().find((p) => p.id === id);
        if (!target) return;
        if (!window.confirm(`删除档案「${target.name}」？该玩家的关卡、错题本和打卡将全部清除，不可恢复。`)) return;
        deleteProfile(id);
        progress = loadProgress();
        user = loadUser();
        applyAccessibility();
        renderSettings();
        toast('档案已删除');
      });
    });
  });

  /* 家长锁开关：首次设置不需验证；修改/关闭需先验证当前 PIN */
  app.querySelector<HTMLButtonElement>('#parent-enable')?.addEventListener('click', () => {
    askNewPin('设置家长密码', (pin) => {
      setParentPin(pin);
      lockParent();
      renderSettings();
      toast('家长锁已开启，请记住密码');
    });
  });
  app.querySelector<HTMLButtonElement>('#parent-change-pin')?.addEventListener('click', () => {
    void askPinValue('验证当前密码', '请输入当前家长密码', (pin) => verifyPin(pin)).then((oldPin) => {
      if (!oldPin) return;
      askNewPin('设置新密码', (pin) => {
        setParentPin(pin);
        lockParent();
        toast('家长密码已修改');
      });
    });
  });
  app.querySelector<HTMLButtonElement>('#parent-disable')?.addEventListener('click', () => {
    void askPinValue('关闭家长锁', '请输入当前家长密码', (pin) => verifyPin(pin)).then((pin) => {
      if (!pin) return;
      if (!disableParentLock(pin)) { toast('密码不正确'); return; }
      lockParent();
      renderSettings();
      toast('家长锁已关闭');
    });
  });
}

/** 百宝箱：主页入口的实用工具集合（词汇量测试 / 单位对照 / 数字表 / 动词表 / 时态转换器 / 时间表达 / 常用口语 / 俚语词典）。 */
const TOOLBOX_ENTRIES: Array<{ id: string; name: string; desc: string; icon: IconName }> = [
  { id: 'vocab', name: '词汇量测试', desc: '分级抽样测一测你的词汇量', icon: 'magnifier' },
  { id: 'units', name: '单位中英文对照', desc: '英尺、加仑、英里…和公制换算', icon: 'cube' },
  { id: 'numbers', name: '数字读法表', desc: '1–100 万英文怎么写、怎么读', icon: 'chart' },
  { id: 'verbs', name: '不规则动词表', desc: '原形、过去式、过去分词一表看清', icon: 'bolt' },
  { id: 'tense', name: '时态转换器', desc: '把原形句变成正确时态，五类各练 2 题', icon: 'bolt' },
  { id: 'time', name: '时间表达表', desc: '钟点、星期、月份、日期怎么读', icon: 'chart' },
  { id: 'phrases', name: '常用口语短句', desc: '老外每天挂嘴边的 20 句', icon: 'bubble' },
  { id: 'slangdict', name: '俚语小词典', desc: '闯关里学过的俚语随时查', icon: 'book' },
  { id: 'flashcards', name: '错题闪卡复习', desc: '把到期错题翻成卡片，答对才算过', icon: 'shield' },
  { id: 'dialogue', name: '情景对话角色扮演', desc: '购物、问路、课堂，你来说台词', icon: 'bubble' },
  { id: 'converter', name: '单位换算器', desc: '输入数字，英制公制即时互转', icon: 'cube' },
  { id: 'themes', name: '主题词图鉴', desc: '按动物、颜色、食物翻阅分类词', icon: 'star' },
  { id: 'affixes', name: '词根词缀卡', desc: 'un-、-ful 等前后缀一卡一讲', icon: 'book' },
  { id: 'affixquiz', name: '词缀练习赛', desc: '60 道词缀题，学了就练', icon: 'bolt' },
  { id: 'dictation', name: '听写挑战赛', desc: '听发音、拼单词，看你能连对几个', icon: 'speaker' },
  { id: 'milestones', name: '学习里程碑', desc: '看看你解锁了多少成长目标', icon: 'flag' },
  { id: 'wordbook', name: '我的生词本', desc: '闯关答错的单词自动收在这里', icon: 'book' }
];

function renderToolbox(): void {
  app.innerHTML = shell(`
    <main class="screen">
      <div class="page-head">
        <h1>${icon('cube', 24, 'h-ic')}百宝箱</h1>
        <button class="btn small back-btn" data-nav="home">${icon('back', 15, 'btn-ic')}返回</button>
      </div>
      <p class="muted">闯关之外的实用小工具，边玩边查。</p>
      <div class="item-grid">
        ${TOOLBOX_ENTRIES.map((entry) => `
          <button class="card item-card toolbox-card" data-toolbox="${entry.id}">
            <span class="item-emblem">${icon(entry.icon, 30)}</span>
            <strong>${escapeHtml(entry.name)}</strong>
            <span class="muted">${escapeHtml(entry.desc)}</span>
          </button>`).join('')}
      </div>
    </main>`, 'home');
  bindNav();
  app.querySelectorAll<HTMLButtonElement>('[data-toolbox]').forEach((button) => {
    button.addEventListener('click', () => renderToolboxEntry(button.dataset.toolbox ?? ''));
  });
}

function toolboxShell(title: string, body: string): void {
  app.innerHTML = shell(`
    <main class="screen">
      <div class="page-head">
        <h1>${escapeHtml(title)}</h1>
        <button class="btn small back-btn" data-nav="toolbox">${icon('back', 15, 'btn-ic')}百宝箱</button>
      </div>
      ${body}
    </main>`, 'home');
  bindNav();
}

function renderToolboxEntry(id: string): void {
  if (id === 'vocab') startVocabTest();
  else if (id === 'units') renderUnitsTool();
  else if (id === 'numbers') renderNumbersTool();
  else if (id === 'verbs') renderVerbsTool();
  else if (id === 'tense') startTenseTrainer();
  else if (id === 'time') renderTimeTool();
  else if (id === 'phrases') renderPhrasesTool();
  else if (id === 'slangdict') renderSlangDict();
  else if (id === 'flashcards') startFlashcards();
  else if (id === 'dialogue') renderDialogues();
  else if (id === 'converter') renderConverter();
  else if (id === 'themes') renderThemes();
  else if (id === 'affixes') renderAffixes();
  else if (id === 'affixquiz') startAffixQuiz();
  else if (id === 'dictation') startDictation();
  else if (id === 'milestones') renderMilestones();
  else if (id === 'wordbook') renderWordBook();
  else renderToolbox();
}

/** 词汇量测试：逐级抽样，答对 4/5 进下一级；中途可在任意一步结束拿到估算值。 */
function startVocabTest(): void {
  let levelIndex = 0;
  let questions: VocabQuestion[] = [];
  let index = 0;
  let correct = 0;
  let answered = 0;

  const renderQuestion = (): void => {
    if (index >= questions.length) {
      const passed = correct >= VOCAB_PASS_MIN;
      if (passed && levelIndex + 1 < VOCAB_LEVELS.length) {
        levelIndex += 1;
        questions = buildLevelQuestions(levelIndex);
        index = 0;
        correct = 0;
        toolboxShell('词汇量测试', `
          <div class="result-banner">「${escapeHtml(VOCAB_LEVELS[levelIndex - 1].name)}」通过！进入「${escapeHtml(VOCAB_LEVELS[levelIndex].name)}」</div>
          <div id="vocab-body"></div>`);
        renderQuestion();
        return;
      }
      const estimate = estimateVocab(passed ? levelIndex + 1 : levelIndex, passed ? 0 : correct);
      const totalAnswered = answered;
      // 走完测试阶梯即记录「词汇新星」成就候选
      progress.vocabDone = true;
      saveProgress(progress);
      syncAchievements();
      toolboxShell('词汇量测试 · 结果', `
        <div class="result-banner"><strong>${escapeHtml(estimate.verdict)}</strong><br>
          估算词汇量约 <strong>${estimate.estimate}</strong> 词（测试 ${totalAnswered} 题，走到「${escapeHtml(VOCAB_LEVELS[levelIndex].name)}」）<br>
          <span class="muted">估算仅供参考，不是证书；词汇量 = 认识 + 会用，闯关答题本身也在涨。</span></div>
        <div class="actions">
          <button class="btn primary" id="vocab-retry">${icon('magnifier', 20, 'btn-ic')}再测一次</button>
          <button class="btn" data-nav="toolbox">回百宝箱</button>
        </div>`);
      bindNav();
      document.querySelector('#vocab-retry')?.addEventListener('click', startVocabTest);
      return;
    }
    const q = questions[index];
    const body = document.querySelector<HTMLElement>('#vocab-body');
    if (!body) return;
    body.innerHTML = `
      <p class="muted">第 ${levelIndex + 1} 级「${escapeHtml(VOCAB_LEVELS[levelIndex].name)}」 · 第 ${index + 1}/${questions.length} 题 · 已答对 ${correct}</p>
      <p class="question-label"><strong>${escapeHtml(q.word)}</strong> 是什么意思？</p>
      <div class="options">
        ${q.options.map((option, i) => `<button class="option" data-vocab-answer="${i}">${escapeHtml(option)}</button>`).join('')}
      </div>
      <div class="actions"><button class="btn small" id="vocab-stop">结束测试</button></div>`;
    body.querySelectorAll<HTMLButtonElement>('[data-vocab-answer]').forEach((button) => {
      button.addEventListener('click', () => {
        if (Number(button.dataset.vocabAnswer) === q.answer) correct += 1;
        answered += 1;
        index += 1;
        renderQuestion();
      });
    });
    document.querySelector('#vocab-stop')?.addEventListener('click', () => {
      const estimate = estimateVocab(levelIndex, correct);
      // 提前结束：至少完整答完一级（5 题）才算完成过一次测试
      if (answered >= VOCAB_QUESTIONS_PER_LEVEL) {
        progress.vocabDone = true;
        saveProgress(progress);
        syncAchievements();
      }
      toolboxShell('词汇量测试 · 结果', `
        <div class="result-banner">测试提前结束。<br>
          估算词汇量约 <strong>${estimate.estimate}</strong> 词（测试 ${answered} 题，停在「${escapeHtml(VOCAB_LEVELS[levelIndex].name)}」）<br>
          <span class="muted">${escapeHtml(estimate.verdict)}</span></div>
        <div class="actions">
          <button class="btn primary" id="vocab-retry">${icon('magnifier', 20, 'btn-ic')}再测一次</button>
          <button class="btn" data-nav="toolbox">回百宝箱</button>
        </div>`);
      bindNav();
      document.querySelector('#vocab-retry')?.addEventListener('click', startVocabTest);
    });
  };

  questions = buildLevelQuestions(0);
  toolboxShell('词汇量测试', `
    <p class="muted">共 ${VOCAB_LEVELS.length} 级，每级 5 题：${VOCAB_LEVELS.map((lv) => lv.name).join(' → ')}。每级答对 ${VOCAB_PASS_MIN} 题就进入下一级。</p>
    <div id="vocab-body"></div>`);
  renderQuestion();
}

function renderUnitsTool(): void {
  toolboxShell('单位中英文对照', `
    <p class="muted">美国、英国日常用的单位和中国公制单位的对照与换算。</p>
    ${UNIT_GROUPS.map((group) => `
      <section class="card">
        <h2>${escapeHtml(group.group)}</h2>
        <table class="toolbox-table">
          <thead><tr><th>英文</th><th>中文</th><th>换算 / 说明</th></tr></thead>
          <tbody>
            ${group.rows.map((row) => `<tr><td><strong>${escapeHtml(row[0])}</strong></td><td>${escapeHtml(row[1])}</td><td>${escapeHtml(row[2])}</td></tr>`).join('')}
          </tbody>
        </table>
      </section>`).join('')}`);
}

function renderNumbersTool(): void {
  toolboxShell('数字读法表', `
    <section class="card">
      <div class="number-grid">
        ${NUMBER_TABLE.map((row) => `<span class="number-chip"><strong>${escapeHtml(row[0])}</strong> ${escapeHtml(row[1])}</span>`).join('')}
      </div>
    </section>
    <section class="card">
      <h2>读数小窍门</h2>
      <ul class="tip-list">${NUMBER_TIPS.map((tip) => `<li>${escapeHtml(tip)}</li>`).join('')}</ul>
    </section>`);
}

function renderVerbsTool(): void {
  toolboxShell('不规则动词表', `
    <p class="muted">一般过去时与现在完成时都要用到的动词三态表。</p>
    <section class="card">
      <table class="toolbox-table">
        <thead><tr><th>原形</th><th>过去式</th><th>过去分词</th><th>意思</th></tr></thead>
        <tbody>
          ${IRREGULAR_VERBS.map((row) => `<tr><td><strong>${escapeHtml(row[0])}</strong></td><td>${escapeHtml(row[1])}</td><td>${escapeHtml(row[2])}</td><td>${escapeHtml(row[3])}</td></tr>`).join('')}
        </tbody>
      </table>
    </section>`);
}

/** 用浏览器内置语音朗读英文词条，免费且无需音频文件；用户点击才触发。 */
function speakEnglish(text: string): void {
  if (!('speechSynthesis' in window)) return;
  window.speechSynthesis.cancel();
  const utterance = new SpeechSynthesisUtterance(text);
  utterance.lang = 'en-US';
  utterance.rate = 0.85;
  window.speechSynthesis.speak(utterance);
}

/** 时态转换器：五类时态各抽 2 题，选完立刻看提示，错题不影响闯关进度。 */
function startTenseTrainer(): void {
  const quiz: TenseQuestion[] = buildTenseQuiz();
  let index = 0;
  let correct = 0;

  const render = (): void => {
    if (index >= quiz.length) {
      toolboxShell('时态转换器 · 结果', `
        <div class="result-banner"><strong>完成 ${quiz.length} 题，答对 ${correct} 题。</strong><br>
          <span class="muted">${correct >= 8
            ? '时态掌握得很稳，去第 25 关后试试综合挑战。'
            : '错题看提示再练一轮，留意句尾的 now / yesterday / tomorrow / already。'}</span></div>
        <div class="actions">
          <button class="btn primary" id="tense-retry">${icon('bolt', 20, 'btn-ic')}再练一轮</button>
          <button class="btn" data-nav="toolbox">回百宝箱</button>
        </div>`);
      document.querySelector('#tense-retry')?.addEventListener('click', startTenseTrainer);
      return;
    }

    const q = quiz[index];
    toolboxShell('时态转换器', `
      <p class="muted">五类时态各抽 2 题，共 ${quiz.length} 题。先自己想，再点选项。</p>
      <p class="muted">第 ${index + 1}/${quiz.length} 题 · 答对 ${correct} · <span class="tense-chip">${escapeHtml(q.tense)}</span></p>
      <p class="question-label"><strong>${escapeHtml(q.prompt)}</strong></p>
      <div class="options">
        ${q.options.map((option, i) => `<button class="option" data-tense-answer="${i}">${escapeHtml(option)}</button>`).join('')}
      </div>
      <div id="tense-feedback"></div>`);

    app.querySelectorAll<HTMLButtonElement>('[data-tense-answer]').forEach((button) => {
      button.addEventListener('click', () => {
        const picked = Number(button.dataset.tenseAnswer);
        const ok = picked === q.answer;
        if (ok) correct += 1;
        const feedback = document.querySelector<HTMLElement>('#tense-feedback');
        if (!feedback) return;
        feedback.innerHTML = `
          <div class="tense-feedback ${ok ? 'ok' : 'bad'}">
            <strong>${ok ? '答对了！' : `答错了，正确答案是 ${escapeHtml(q.options[q.answer])}`}</strong>
            <span>${escapeHtml(q.hint)}</span>
          </div>
          <div class="actions"><button class="btn small" id="tense-next">${index + 1 >= quiz.length ? '看结果' : '下一题'}</button></div>`;
        app.querySelectorAll<HTMLButtonElement>('[data-tense-answer]').forEach((b) => { b.disabled = true; });
        document.querySelector('#tense-next')?.addEventListener('click', () => {
          index += 1;
          render();
        });
      });
    });
  };

  render();
}

/** 时间表达表：静态查询 + 点击朗读，数据来自 toolbox.json。 */
function renderTimeTool(): void {
  toolboxShell('时间表达表', `
    <p class="muted">钟点、星期、月份、季节和日期的英文说法。点小喇叭可以听发音。</p>
    ${TIME_GROUPS.map((group) => `
      <section class="card">
        <h2>${escapeHtml(group.group)}</h2>
        <table class="toolbox-table">
          <thead><tr><th>英文</th><th>中文</th><th>读法 / 用法</th><th>听</th></tr></thead>
          <tbody>
            ${group.rows.map((row) => `
              <tr>
                <td><strong>${escapeHtml(row[0])}</strong></td>
                <td>${escapeHtml(row[1])}</td>
                <td>${escapeHtml(row[2])}</td>
                <td><button class="time-speak" data-speak="${escapeHtml(row[0])}" aria-label="朗读 ${escapeHtml(row[0])}">${icon('speaker', 15)}</button></td>
              </tr>`).join('')}
          </tbody>
        </table>
      </section>`).join('')}
    <section class="card">
      <h2>时间小窍门</h2>
      <ul class="tip-list">${TIME_TIPS.map((tip) => `<li>${escapeHtml(tip)}</li>`).join('')}</ul>
    </section>`);

  app.querySelectorAll<HTMLButtonElement>('[data-speak]').forEach((button) => {
    button.addEventListener('click', () => speakEnglish(button.dataset.speak ?? ''));
  });
}

function renderPhrasesTool(): void {
  toolboxShell('常用口语短句', `
    <p class="muted">母语者日常高频说法，学会立刻能用。</p>
    <div class="phrase-list">
      ${ORAL_PHRASES.map((row) => `
        <section class="card phrase-card">
          <strong>${escapeHtml(row[0])}</strong>
          <span>${escapeHtml(row[1])}</span>
          <span class="muted">${escapeHtml(row[2])}</span>
        </section>`).join('')}
    </div>`);
}

/** 俚语词典：直接读题库里的 slang 题，按学习顺序列原文 + 中文 + 提示。 */
function renderSlangDict(): void {
  const slang = BANK.slang ?? [];
  toolboxShell('俚语小词典', `
    <p class="muted">闯关「俚语小达人」和综合关卡出现过的俚语都在这里，共 ${slang.length} 条。</p>
    <div class="phrase-list">
      ${slang.map((q) => `
        <section class="card phrase-card">
          <strong>${escapeHtml(q.prompt.replace(' 是什么意思？', ''))}</strong>
          <span>${escapeHtml(q.options[q.answer])}</span>
          <span class="muted">${escapeHtml(q.hint)}</span>
        </section>`).join('')}
    </div>`);
}

/** 错题闪卡：到期错题逐张翻面，答对推进 1-3-7 天间隔，答错退回第一档。 */
function startFlashcards(): void {
  const due = reviewDue(progress);
  if (!due.length) {
    toolboxShell('错题闪卡复习', `
      <div class="result-banner">现在没有到期的错题卡。<br>
        <span class="muted">闯关答错的题会按 1 天 → 3 天 → 7 天的间隔排期，到期后就能在这里翻卡复习。</span></div>
      <div class="actions"><button class="btn" data-nav="toolbox">回百宝箱</button></div>`);
    return;
  }
  let index = 0;
  let passed = 0;
  const cards = due
    .map((entry) => ({ entry, question: findBankQuestion(entry.id) }))
    .filter((item): item is { entry: ReviewEntry; question: Question } => Boolean(item.question));

  const render = (): void => {
    if (!cards.length) {
      toolboxShell('错题闪卡复习', '<div class="result-banner">错题记录已失效，请回错题本刷新。</div>');
      return;
    }
    if (index >= cards.length) {
      toolboxShell('错题闪卡复习 · 完成', `
        <div class="result-banner"><strong>翻完 ${cards.length} 张卡，答对 ${passed} 张。</strong><br>
          <span class="muted">答对的卡会进入下一档间隔，答错的明天再见。和错题本共用同一份排期。</span></div>
        <div class="actions">
          <button class="btn primary" id="flashcard-retry">${icon('shield', 20, 'btn-ic')}再翻一轮</button>
          <button class="btn" data-nav="toolbox">回百宝箱</button>
        </div>`);
      document.querySelector('#flashcard-retry')?.addEventListener('click', startFlashcards);
      return;
    }
    const { entry, question } = cards[index];
    toolboxShell('错题闪卡复习', `
      <p class="muted">第 ${index + 1}/${cards.length} 张 · 当前第 ${entry.stage + 1} 档 · 已答对 ${passed}</p>
      <section class="card flashcard" id="flashcard">
        <div class="flashcard-face" id="flashcard-face">
          <p class="question-label"><strong>${escapeHtml(question.prompt)}</strong></p>
          ${question.type === 'audio' ? `<p class="muted">${escapeHtml(question.hint.split('：')[0])}</p>` : ''}
          <p class="muted">先在心里想答案，再点下面的按钮翻面。</p>
        </div>
        <div class="actions">
          <button class="btn primary" id="flashcard-flip">${icon('back', 18, 'btn-ic')}翻面看答案</button>
          ${question.type === 'audio' ? `<button class="btn" id="flashcard-play">${icon('speaker', 18, 'btn-ic')}听一遍</button>` : ''}
        </div>
      </section>`);
    document.querySelector('#flashcard-play')?.addEventListener('click', () => audio.playQuestion(question.audio ?? ''));
    document.querySelector('#flashcard-flip')?.addEventListener('click', () => {
      const face = document.querySelector<HTMLElement>('#flashcard-face');
      if (!face) return;
      face.innerHTML = `
        <p class="flashcard-answer">${escapeHtml(question.options[question.answer])}</p>
        <p class="muted">${escapeHtml(question.hint)}</p>
        <div class="actions">
          <button class="btn primary" id="flashcard-ok">${icon('check', 18, 'btn-ic')}我答对了</button>
          <button class="btn" id="flashcard-no">还没记住</button>
        </div>`;
      document.querySelector('#flashcard-ok')?.addEventListener('click', () => {
        if (recordReviewCorrect(progress, question)) passed += 1;
        recordDailyAnswer(progress, { correct: true, review: true });
        saveProgress(progress);
        index += 1;
        render();
      });
      document.querySelector('#flashcard-no')?.addEventListener('click', () => {
        recordWrong(progress, question);
        recordDailyAnswer(progress, { correct: false, review: true });
        saveProgress(progress);
        index += 1;
        render();
      });
    });
  };

  render();
}

/** 情景对话角色扮演：对方台词朗读，孩子台词跟读并用词级评分，支持录音自评降级。 */
function renderDialogues(): void {
  let sceneIndex = 0;
  const dialogue = DIALOGUES[sceneIndex];
  let lineIndex = 0;
  let recognized = 0;
  let recorder: MediaRecorder | null = null;
  let lastAudioUrl: string | null = null;

  const stopAll = (): void => {
    window.speechSynthesis?.cancel();
    if (recorder && recorder.state !== 'inactive') { try { recorder.stop(); } catch { /* ignore */ } }
    if (lastAudioUrl) { URL.revokeObjectURL(lastAudioUrl); lastAudioUrl = null; }
  };

  const renderScene = (): void => {
    const dialogue = DIALOGUES[sceneIndex];
    lineIndex = 0;
    recognized = 0;
    const draw = (): void => {
      const line = dialogue.lines[lineIndex];
      toolboxShell('情景对话 · ' + dialogue.title, `
        <p class="muted">场景 ${sceneIndex + 1}/${DIALOGUES.length} · 第 ${lineIndex + 1}/${dialogue.lines.length} 轮 · ${escapeHtml(dialogue.a)}说一句，你来接 ${escapeHtml(dialogue.b)} 的台词。</p>
        <section class="card dialogue-card">
          <div class="dialogue-line other"><span>${escapeHtml(dialogue.a)}</span><strong>${escapeHtml(line.a)}</strong>
            <button class="time-speak" data-speak="${escapeHtml(line.a)}" aria-label="朗读对方台词">${icon('speaker', 15)}</button></div>
          <div class="dialogue-line mine"><span>${escapeHtml(dialogue.b)}（你）</span>
            <strong>${escapeHtml(line.zh)}<br><em class="dialogue-en">${escapeHtml(line.b)}</em></strong>
            <button class="time-speak" data-speak="${escapeHtml(line.b)}" aria-label="朗读参考台词">${icon('speaker', 15)}</button></div>
          <p class="muted" id="dialogue-status">先听对方说什么，再大声把英文台词说出来。</p>
          <div class="speak-result" id="dialogue-result" hidden></div>
          <div class="speak-actions">
            <button class="btn primary" id="dialogue-start">${icon('bubble', 18, 'btn-ic')}开始跟读</button>
            <button class="btn" id="dialogue-record">${icon('speaker', 16, 'btn-ic')}录音自评</button>
          </div>
          <div class="actions">
            <button class="btn small" id="dialogue-next">${lineIndex + 1 >= dialogue.lines.length ? '看结果' : '下一轮'}</button>
          </div>
        </section>`);
      app.querySelectorAll<HTMLButtonElement>('[data-speak]').forEach((button) => {
        button.addEventListener('click', () => speakEnglish(button.dataset.speak ?? ''));
      });
      const status = document.querySelector<HTMLElement>('#dialogue-status')!;
      const resultEl = document.querySelector<HTMLElement>('#dialogue-result')!;
      const startBtn = document.querySelector<HTMLButtonElement>('#dialogue-start')!;

      const showScore = (heard: string): void => {
        const score = scoreSpeech(line.b, heard);
        recognized += score.stars;
        resultEl.hidden = false;
        resultEl.innerHTML = `<div class="speak-stars">${'★'.repeat(score.stars)}${'☆'.repeat(3 - score.stars)}</div>
          <strong>${score.score} 分</strong>
          <p class="muted">参考台词：${escapeHtml(line.b)}</p>
          ${score.missed.length ? `<span class="speak-miss">漏读：${score.missed.map(escapeHtml).join(' · ')}</span>` : ''}`;
        status.textContent = score.stars >= 3 ? '说得非常像！' : '再听一遍，下一轮会更好。';
        startBtn.innerHTML = `${icon('bubble', 18, 'btn-ic')}再读一次`;
      };

      startBtn.addEventListener('click', () => {
        const SR = (window as unknown as {
          SpeechRecognition?: new () => SpeechRecognitionLike;
          webkitSpeechRecognition?: new () => SpeechRecognitionLike;
        }).SpeechRecognition ?? (window as unknown as {
          webkitSpeechRecognition?: new () => SpeechRecognitionLike;
        }).webkitSpeechRecognition;
        if (!SR) { status.textContent = '这个浏览器不支持语音识别，请用「录音自评」或大声跟读几遍。'; return; }
        try {
          const r = new SR();
          r.lang = 'en-US';
          r.interimResults = false;
          r.onresult = (e) => showScore(e.results[0]?.[0]?.transcript ?? '');
          r.onerror = () => { status.textContent = '没听清或连不上识别服务，可以点「录音自评」。'; };
          r.start();
          status.textContent = '在听你读…读完停一下。';
        } catch { status.textContent = '无法启动识别，请用「录音自评」。'; }
      });

      document.querySelector('#dialogue-record')?.addEventListener('click', () => {
        if (!navigator.mediaDevices?.getUserMedia || typeof MediaRecorder === 'undefined') {
          status.textContent = '这个浏览器不支持录音，大声跟读几遍也可以。';
          return;
        }
        void navigator.mediaDevices.getUserMedia({ audio: true }).then((stream) => {
          const chunks: Blob[] = [];
          recorder = new MediaRecorder(stream);
          recorder.ondataavailable = (e) => { if (e.data.size) chunks.push(e.data); };
          recorder.onstop = () => {
            stream.getTracks().forEach((t) => t.stop());
            if (chunks.length) {
              lastAudioUrl = URL.createObjectURL(new Blob(chunks, { type: recorder?.mimeType || 'audio/webm' }));
              resultEl.hidden = false;
              resultEl.innerHTML = `<strong>录音自评</strong>
                <p class="muted">先听参考台词，再听自己的录音，看看像不像。</p>
                <div class="speak-actions">
                  <button class="btn small" id="dialogue-play-mine">${icon('speaker', 15, 'btn-ic')}播放我的录音</button>
                  <button class="btn small primary" data-self-grade="3">读得很像</button>
                  <button class="btn small" data-self-grade="2">还可以</button>
                </div>`;
              document.querySelector('#dialogue-play-mine')?.addEventListener('click', () => {
                if (lastAudioUrl) new Audio(lastAudioUrl).play().catch(() => undefined);
              });
              resultEl.querySelectorAll<HTMLButtonElement>('[data-self-grade]').forEach((b) => {
                b.addEventListener('click', () => {
                  recognized += Number(b.dataset.selfGrade);
                  status.textContent = '自评完成，继续下一轮吧。';
                });
              });
            }
          };
          recorder.start();
          status.textContent = '录音中，大声读出来！再点一次「录音自评」结束。';
          const recordBtn = document.querySelector<HTMLButtonElement>('#dialogue-record')!;
          recordBtn.textContent = '停止录音';
          recordBtn.onclick = () => {
            if (recorder && recorder.state === 'recording') recorder.stop();
            recordBtn.textContent = '录音自评';
            recordBtn.onclick = null;
          };
        }).catch(() => { status.textContent = '无法使用麦克风，可大声跟读几遍。'; });
      });

      document.querySelector('#dialogue-next')?.addEventListener('click', () => {
        stopAll();
        lineIndex += 1;
        if (lineIndex >= dialogue.lines.length) {
          toolboxShell('情景对话 · 完成', `
            <div class="result-banner"><strong>${escapeHtml(dialogue.title)} 完成，共 ${dialogue.lines.length} 轮。</strong><br>
              <span class="muted">累计星星 ${recognized} 颗。换个场景继续练吧！</span></div>
            <div class="actions">
              <button class="btn primary" id="dialogue-again">${icon('back', 18, 'btn-ic')}再练这个场景</button>
              <button class="btn" id="dialogue-other">换一个场景</button>
              <button class="btn" data-nav="toolbox">回百宝箱</button>
            </div>`);
          document.querySelector('#dialogue-again')?.addEventListener('click', () => renderScene());
          document.querySelector('#dialogue-other')?.addEventListener('click', () => {
            stopAll();
            sceneIndex = (sceneIndex + 1) % DIALOGUES.length;
            renderScene();
          });
          return;
        }
        draw();
      });
    };
    draw();
  };

  renderScene();
}

/** 单位换算器：输入数值，选择来源与目标单位，即时换算（温度走仿射公式）。 */
function renderConverter(): void {
  let groupIndex = 0;
  /** 默认从基准单位（factor=1）换算到同组第二个单位，例如 1 米 = 100 厘米。 */
  const defaultsOf = (g: typeof CONVERSION_GROUPS[number]): [string, string] => {
    const baseIndex = Math.max(0, g.units.findIndex((u) => u.factor === 1));
    return [g.units[baseIndex].id, g.units[(baseIndex + 1) % g.units.length].id];
  };
  let [fromId, toId] = defaultsOf(CONVERSION_GROUPS[0]);
  const draw = (): void => {
    const group = CONVERSION_GROUPS[groupIndex];
    toolboxShell('单位换算器', `
      <p class="muted">选一组单位，输入数字就能换算。长度、重量、容积、面积、速度按倍率，温度用公式。</p>
      <section class="card converter-card">
        <div class="converter-row">
          <label>单位类别
            <select id="conv-group">${CONVERSION_GROUPS.map((g, i) => `<option value="${i}" ${i === groupIndex ? 'selected' : ''}>${escapeHtml(g.group)}</option>`).join('')}</select>
          </label>
        </div>
        <div class="converter-row">
          <label>输入数值<input type="number" id="conv-value" value="1" step="any" inputmode="decimal"></label>
          <label>从<select id="conv-from">${group.units.map((u) => `<option value="${u.id}" ${u.id === fromId ? 'selected' : ''}>${escapeHtml(u.name)}</option>`).join('')}</select></label>
          <label>换算到<select id="conv-to">${group.units.map((u) => `<option value="${u.id}" ${u.id === toId ? 'selected' : ''}>${escapeHtml(u.name)}</option>`).join('')}</select></label>
        </div>
        <div class="result-banner" id="conv-result" role="status"></div>
      </section>`);
    const result = document.querySelector<HTMLElement>('#conv-result')!;
    const update = (): void => {
      const value = Number(document.querySelector<HTMLInputElement>('#conv-value')?.value);
      const out = convertUnit(value, group, fromId, toId);
      result.innerHTML = out === null
        ? '<span class="muted">请输入有效数字并选择两个不同单位。</span>'
        : `<strong>${escapeHtml(formatConverted(value))} ${escapeHtml(group.units.find((u) => u.id === fromId)?.name ?? '')}</strong>
           = <strong>${escapeHtml(formatConverted(out))} ${escapeHtml(group.units.find((u) => u.id === toId)?.name ?? '')}</strong>`;
    };
    document.querySelector('#conv-group')?.addEventListener('change', (e) => {
      stopAllAudio();
      groupIndex = Number((e.target as HTMLSelectElement).value);
      [fromId, toId] = defaultsOf(CONVERSION_GROUPS[groupIndex]);
      draw();
    });
    document.querySelector('#conv-from')?.addEventListener('change', (e) => {
      fromId = (e.target as HTMLSelectElement).value;
      update();
    });
    document.querySelector('#conv-to')?.addEventListener('change', (e) => {
      toId = (e.target as HTMLSelectElement).value;
      update();
    });
    document.querySelector('#conv-value')?.addEventListener('input', update);
    update();
  };
  draw();
}

/** 停止百宝箱内残留的语音朗读，避免换页后继续发声。 */
function stopAllAudio(): void {
  window.speechSynthesis?.cancel();
  audio.stopQuestion();
}

/** 主题词图鉴：按主题翻阅 120 道分类题里的词，异类词单独标记。 */
function renderThemes(): void {
  const atlas = buildThemeAtlas();
  let themeIndex = 0;
  const draw = (): void => {
    const group = atlas[themeIndex];
    toolboxShell('主题词图鉴', `
      <p class="muted">共 ${atlas.length} 个主题，来自闯关里的分类题。点小喇叭听发音；带「×」的是这个主题的异类词。</p>
      <div class="theme-tabs">
        ${atlas.map((g, i) => `<button class="theme-tab ${i === themeIndex ? 'active' : ''}" data-theme="${i}">${escapeHtml(g.name)} <span>${g.words.length}</span></button>`).join('')}
      </div>
      <section class="card">
        <h2>${escapeHtml(group.name)} · ${group.words.length} 词</h2>
        <p class="muted">${escapeHtml(group.hint)}</p>
        <div class="word-list">
          ${group.words.map((w) => `<span class="theme-word ${w.odd ? 'odd' : ''}">
            <strong>${escapeHtml(w.en)}</strong>${w.zh ? ` ${escapeHtml(w.zh)}` : ''}
            <button class="time-speak" data-speak="${escapeHtml(w.en)}" aria-label="朗读 ${escapeHtml(w.en)}">${icon('speaker', 14)}</button>
            ${w.odd ? '<em>× 异类</em>' : ''}</span>`).join('')}
        </div>
      </section>`);
    app.querySelectorAll<HTMLButtonElement>('[data-theme]').forEach((button) => {
      button.addEventListener('click', () => { themeIndex = Number(button.dataset.theme); draw(); });
    });
    app.querySelectorAll<HTMLButtonElement>('[data-speak]').forEach((button) => {
      button.addEventListener('click', () => speakEnglish(button.dataset.speak ?? ''));
    });
  };
  draw();
}

/** 词根词缀卡：前后缀逐个展示，点击翻面看例词。 */
function renderAffixes(): void {
  toolboxShell('词根词缀卡', `
    <p class="muted">${AFFIXES.length} 张卡：先猜意思，再点卡片翻面看例词。认识词缀，新单词就能猜个大概。</p>
    <div class="affix-grid">
      ${AFFIXES.map((card, i) => `
        <section class="card affix-card" data-affix="${i}">
          <span class="affix-badge ${card.type === '前缀' ? 'prefix' : 'suffix'}">${escapeHtml(card.type)}</span>
          <strong>${escapeHtml(card.affix)}</strong>
          <span class="muted">${escapeHtml(card.meaning)}</span>
          <div class="affix-examples" hidden>
            ${card.examples.map(([word, zh]) => `<span><strong>${escapeHtml(word)}</strong> ${escapeHtml(zh)}</span>`).join('')}
          </div>
        </section>`).join('')}
    </div>`);
  app.querySelectorAll<HTMLButtonElement>('[data-affix]').forEach((button) => {
    button.addEventListener('click', () => {
      const examples = button.querySelector<HTMLElement>('.affix-examples');
      if (examples) examples.hidden = !examples.hidden;
    });
  });
}

/** 词缀练习赛：60 道派生题逐题作答，答错时回看词缀卡讲解。 */
function startAffixQuiz(): void {
  const quiz = buildAffixQuiz();
  let index = 0;
  let correct = 0;

  const render = (): void => {
    if (index >= quiz.length) {
      toolboxShell('词缀练习赛 · 结果', `
        <div class="result-banner"><strong>完成 ${quiz.length} 题，答对 ${correct} 题。</strong><br>
          <span class="muted">${correct >= 48
            ? '词缀掌握得非常扎实！读到生词先拆一拆，很多词的意思能猜出来。'
            : '答错的题都会给出词缀卡讲解，再来一轮，正确率会更高。'}</span></div>
        <div class="actions">
          <button class="btn primary" id="affixquiz-retry">${icon('bolt', 20, 'btn-ic')}再练一轮</button>
          <button class="btn" data-nav="toolbox">回百宝箱</button>
        </div>`);
      document.querySelector('#affixquiz-retry')?.addEventListener('click', startAffixQuiz);
      return;
    }

    const q = quiz[index];
    toolboxShell('词缀练习赛', `
      <p class="muted">12 个词缀 × 5 题 = ${quiz.length} 题。先自己想，再点选项。</p>
      <p class="muted">第 ${index + 1}/${quiz.length} 题 · 答对 ${correct}</p>
      <p class="question-label"><strong>${escapeHtml(q.prompt)}</strong></p>
      <div class="options">
        ${q.options.map((option, i) => `<button class="option" data-affixquiz-answer="${i}">${escapeHtml(option)}</button>`).join('')}
      </div>
      <div id="affixquiz-feedback"></div>`);

    app.querySelectorAll<HTMLButtonElement>('[data-affixquiz-answer]').forEach((button) => {
      button.addEventListener('click', () => {
        const picked = Number(button.dataset.affixquizAnswer);
        const ok = picked === q.answer;
        if (ok) correct += 1;
        const card = AFFIXES.find((a) => a.affix === q.affix);
        const hint = card
          ? `${card.affix}（${card.type}）= ${card.meaning}，如 ${card.examples.slice(0, 2).map(([w, zh]) => `${w}（${zh}）`).join('、')}`
          : '';
        const feedback = document.querySelector<HTMLElement>('#affixquiz-feedback');
        if (!feedback) return;
        feedback.innerHTML = `
          <div class="tense-feedback ${ok ? 'ok' : 'bad'}">
            <strong>${ok ? '答对了！' : `答错了，正确答案是 ${escapeHtml(q.options[q.answer])}`}</strong>
            <span>${escapeHtml(hint)}</span>
          </div>
          <div class="actions"><button class="btn small" id="affixquiz-next">${index + 1 >= quiz.length ? '看结果' : '下一题'}</button></div>`;
        app.querySelectorAll<HTMLButtonElement>('[data-affixquiz-answer]').forEach((b) => { b.disabled = true; });
        document.querySelector('#affixquiz-next')?.addEventListener('click', () => {
          index += 1;
          render();
        });
      });
    });
  };

  render();
}

/** 听写挑战赛：听发音、手写拼写，每轮 10 词，答完出结果。 */
function startDictation(): void {
  const round: DictationWord[] = buildDictationRound();
  let index = 0;
  let correct = 0;
  let wrong: DictationWord[] = [];

  const render = (): void => {
    if (index >= round.length) {
      toolboxShell('听写挑战赛 · 结果', `
        <div class="result-banner"><strong>听写 ${round.length} 词，写对 ${correct} 个。</strong><br>
          <span class="muted">${escapeHtml(dictationVerdict(correct, round.length))}</span></div>
        ${wrong.length ? `
          <section class="card">
            <h2>写错的词，再听一遍</h2>
            ${wrong.map((w) => `
              <p class="dictation-review">
                <button class="time-speak" data-dicta-speak="${escapeHtml(w.en)}" aria-label="朗读 ${escapeHtml(w.en)}">${icon('speaker', 15)}</button>
                <strong>${escapeHtml(w.en)}</strong> <span class="muted">${escapeHtml(w.zh)}</span>
              </p>`).join('')}
          </section>` : ''}
        <div class="actions">
          <button class="btn primary" id="dictation-retry">${icon('bolt', 20, 'btn-ic')}再来一轮</button>
          <button class="btn" data-nav="toolbox">回百宝箱</button>
        </div>`);
      document.querySelector('#dictation-retry')?.addEventListener('click', startDictation);
      app.querySelectorAll<HTMLButtonElement>('[data-dicta-speak]').forEach((button) => {
        button.addEventListener('click', () => audio.playQuestion(dictationAudio(button.dataset.dictaSpeak ?? '')));
      });
      return;
    }

    const word = round[index];
    toolboxShell('听写挑战赛', `
      <p class="muted">听发音，把单词拼出来。可以先多听几遍，写完再提交。</p>
      <p class="muted">第 ${index + 1}/${round.length} 词 · 写对 ${correct}</p>
      <div class="dictation-play">
        <button class="btn primary" id="dictation-speak">${icon('speaker', 22, 'btn-ic')}再听一遍</button>
        <span class="muted">中文意思：${escapeHtml(word.zh)}</span>
      </div>
      <input class="dictation-input" id="dictation-answer" type="text" autocomplete="off"
        autocapitalize="off" autocorrect="off" spellcheck="false"
        placeholder="在这里拼写单词" aria-label="拼写听到的单词" maxlength="20">
      <div id="dictation-feedback"></div>`);

    const replay = (): void => audio.playQuestion(dictationAudio(word.en));
    document.querySelector('#dictation-speak')?.addEventListener('click', replay);
    replay();

    const input = document.querySelector<HTMLInputElement>('#dictation-answer');
    const submit = (): void => {
      if (!input) return;
      const value = input.value;
      const ok = checkDictation(value, word.en);
      if (ok) correct += 1; else wrong.push(word);
      const feedback = document.querySelector<HTMLElement>('#dictation-feedback');
      if (!feedback) return;
      feedback.innerHTML = `
        <div class="tense-feedback ${ok ? 'ok' : 'bad'}">
          <strong>${ok ? '写对了！' : `正确拼写：${escapeHtml(word.en)}`}</strong>
          <span>${escapeHtml(word.en)} = ${escapeHtml(word.zh)}</span>
        </div>
        <div class="actions"><button class="btn small" id="dictation-next">${index + 1 >= round.length ? '看结果' : '下一个词'}</button></div>`;
      if (input) input.disabled = true;
      document.querySelector('#dictation-next')?.addEventListener('click', () => {
        index += 1;
        render();
      });
    };
    document.querySelector('#dictation-next')?.remove();
    input?.addEventListener('keydown', (event) => {
      if (event.key === 'Enter') {
        event.preventDefault();
        if (!document.querySelector('#dictation-next')) submit();
        else (document.querySelector('#dictation-next') as HTMLButtonElement)?.click();
      }
    });
    input?.insertAdjacentHTML('afterend', '<div class="actions"><button class="btn primary small" id="dictation-submit">提交</button></div>');
    document.querySelector('#dictation-submit')?.addEventListener('click', () => {
      if (!document.querySelector('#dictation-next')) submit();
      else (document.querySelector('#dictation-next') as HTMLButtonElement)?.click();
    });
    input?.focus();
  };

  render();
}

/** 学习里程碑：全部从现有 Progress 派生，不新增存档字段。 */
function renderMilestones(): void {
  const summary = reportSummary(progress);
  const review = reviewStats(progress);
  const streak = streakDays(progress);
  const milestones = [
    { name: '初次闯关', desc: '累计答对 10 题', now: progress.totalCorrect, target: 10, icon: 'sword' as IconName },
    { name: '小有成就', desc: '累计答对 100 题', now: progress.totalCorrect, target: 100, icon: 'star' as IconName },
    { name: '答题高手', desc: '累计答对 500 题', now: progress.totalCorrect, target: 500, icon: 'bolt' as IconName },
    { name: '坚持一周', desc: '连续打卡 7 天', now: streak, target: 7, icon: 'flame' as IconName },
    { name: '月度达人', desc: '连续打卡 30 天', now: streak, target: 30, icon: 'flag' as IconName },
    { name: '阅读起步', desc: '读通 5 篇短文', now: summary.readCount, target: 5, icon: 'book' as IconName },
    { name: '阅读之星', desc: '读通 20 篇短文', now: summary.readCount, target: 20, icon: 'book' as IconName },
    { name: '错题克星', desc: '掌握 10 道错题', now: review.mastered, target: 10, icon: 'shield' as IconName },
    { name: '徽章收藏家', desc: '解锁 10 枚徽章', now: summary.badgeCount, target: 10, icon: 'check' as IconName },
    { name: '词汇新星', desc: '完成一次词汇量测试', now: progress.vocabDone ? 1 : 0, target: 1, icon: 'magnifier' as IconName }
  ];
  const done = milestones.filter((m) => m.now >= m.target).length;
  toolboxShell('学习里程碑', `
    <div class="result-banner"><strong>已解锁 ${done}/${milestones.length} 个成长目标</strong><br>
      <span class="muted">进度来自你的闯关、阅读、错题本和徽章记录，每天自动更新。</span></div>
    <div class="milestone-grid">
      ${milestones.map((m) => {
        const reached = m.now >= m.target;
        const pct = Math.min(100, Math.round(m.now / m.target * 100));
        return `<section class="card milestone ${reached ? 'reached' : ''}">
          <span class="milestone-icon">${icon(m.icon, 26)}</span>
          <strong>${escapeHtml(m.name)}</strong>
          <span class="muted">${escapeHtml(m.desc)}</span>
          <div class="weak-track"><div class="weak-fill ${reached ? 'mint' : ''}" style="width:${pct}%"></div></div>
          <span class="milestone-count">${Math.min(m.now, m.target)}/${m.target}</span>
        </section>`;
      }).join('')}
    </div>`);
}

/** 生词本：闯关答错时自动收录的单词，按收录时间倒序翻阅，可逐条删除或一键清空。 */
function renderWordBook(): void {
  const words = listWords(progress);
  toolboxShell('我的生词本', `
    <div class="result-banner"><strong>共收录 ${words.length}/${MAX_WORDS} 个生词</strong><br>
      <span class="muted">闯关答错的题里能认出「英文词 + 中文意思」的，会自动收进这里（每个档案各记各的）。</span></div>
    ${words.length ? `
      <div class="wordbook-grid">
        ${words.map((entry) => `
          <section class="card word-card">
            <strong>${escapeHtml(entry.en)}</strong>
            <span class="muted">${escapeHtml(entry.zh)}</span>
            <button class="btn tiny word-remove" data-word-remove="${escapeHtml(entry.en)}" title="删除这个生词">${icon('trash', 13, 'btn-ic')}</button>
          </section>`).join('')}
      </div>
      <div class="actions">
        <button class="btn small danger" id="wordbook-clear">${icon('trash', 15, 'btn-ic')}清空生词本</button>
      </div>` : '<p class="muted">生词本还是空的。答错题别灰心，认识的词越答越多，生词本就越丰富。</p>'}`);
  app.querySelectorAll<HTMLButtonElement>('[data-word-remove]').forEach((button) => {
    button.addEventListener('click', () => {
      removeWord(progress, button.dataset.wordRemove ?? '');
      saveProgress(progress);
      renderWordBook();
    });
  });
  app.querySelector<HTMLButtonElement>('#wordbook-clear')?.addEventListener('click', () => {
    if (!window.confirm('确定清空生词本吗？')) return;
    clearWordBook(progress);
    saveProgress(progress);
    renderWordBook();
    toast('生词本已清空');
  });
}

function renderShop(): void {
  // 道具全部由阅读理解解锁，没有金币系统：商店页只做持有量与获取来源的说明
  const sourceByItem = new Map<string, string>();
  READINGS.forEach((article) => {
    if (!sourceByItem.has(article.itemId)) sourceByItem.set(article.itemId, article.title);
  });

  app.innerHTML = shell(`
    <main class="screen">
      <div class="page-head">
        <h1>道具背包</h1>
        <button class="btn small back-btn" data-nav="home">${icon('back', 15, 'btn-ic')}返回</button>
      </div>
      <p class="muted">本作没有金币与付费。所有道具通过阅读短文并答对全部问题解锁，每次解锁获得 3 个，战斗中点击使用。</p>
      <p class="muted">⏳ 道具当天有效：每天开始冒险时背包会清空，记得当天用掉，第二天再来解锁。</p>
      <div class="item-grid">
        ${ITEMS.map((item) => {
          const count = progress.inventory[item.id] ?? 0;
          const unlocked = progress.unlocked.includes(item.id);
          const source = sourceByItem.get(item.id);
          return `
            <section class="card item-card" style="--item-color:${item.color}">
              <span class="item-emblem">${icon(ITEM_ICON[item.id] ?? 'star', 30)}</span>
              <strong>${escapeHtml(item.name)}</strong>
              <span class="item-count">×${count}</span>
              <span class="muted">${escapeHtml(item.desc)}</span>
              <span class="badge ${unlocked ? '' : 'locked'}">${unlocked ? '已解锁' : '未解锁'}</span>
              <span class="item-source">来源：${escapeHtml(source ?? '阅读短文')}</span>
            </section>`;
        }).join('')}
      </div>
      <div class="actions">
        <button class="btn primary" data-nav="reading">${icon('book', 20, 'btn-ic')}去阅读解锁道具</button>
      </div>
    </main>`, 'shop');
  bindNav();
}

/** 学习报告：从已有进度派生的可视化看板，不新增任何存档字段。 */
/** 浏览器语音识别的最小接口声明（TS lib 未覆盖 webkit 前缀） */
interface SpeechRecognitionLike {
  lang: string;
  interimResults: boolean;
  maxAlternatives: number;
  start(): void;
  stop(): void;
  onresult: ((e: { results: ArrayLike<ArrayLike<{ transcript: string }>> }) => void) | null;
  onerror: ((e: { error: string }) => void) | null;
  onend: (() => void) | null;
}

function renderSpeaking(): void {
  let current: SpeakingSentence = pickSentence();
  let recognition: SpeechRecognitionLike | null = null;
  let recorder: MediaRecorder | null = null;
  let chunks: Blob[] = [];
  let lastAudioUrl: string | null = null;
  /** 识别失败后切换到录音自评；换句时保留用户已选的通路 */
  let mode: 'recognize' | 'record' = 'recognize';
  let busy = false;
  let recording = false;

  const SR = (window as unknown as {
    SpeechRecognition?: new () => SpeechRecognitionLike;
    webkitSpeechRecognition?: new () => SpeechRecognitionLike;
  }).SpeechRecognition ?? (window as unknown as {
    webkitSpeechRecognition?: new () => SpeechRecognitionLike;
  }).webkitSpeechRecognition;

  app.innerHTML = shell(`
    <main class="screen speaking-screen">
      <div class="page-head">
        <h1>${icon('speaker', 22, 'h-ic')}口语跟读</h1>
        <button class="btn small back-btn" data-nav="home">${icon('back', 15, 'btn-ic')}返回</button>
      </div>
      <p class="muted">先听标准发音，再自己读一遍。读得越像，星星越多！</p>
      <section class="card speaking-card" id="speak-card">
        <div class="speak-sentence" id="speak-text" lang="en">${escapeHtml(current.text)}</div>
        <div class="speak-actions">
          <button class="btn" id="speak-play">${icon('speaker', 18, 'btn-ic')}听标准音</button>
          <button class="btn primary" id="speak-start">${icon('bubble', 18, 'btn-ic')}开始跟读</button>
        </div>
        <p class="speak-status muted" id="speak-status" role="status">准备好了吗？点「听标准音」先听一遍。</p>
        <div class="speak-result" id="speak-result" hidden></div>
        <div class="speak-foot">
          <button class="btn small" id="speak-next">${icon('back', 15, 'btn-ic')}换一句</button>
          <span class="muted" id="speak-count">第 1 / ${SPEAKING_SENTENCES.length} 句</span>
        </div>
      </section>
      <p class="muted speak-tip">听不清或没有网络时会自动切到「录音自评」：录下自己的声音，和标准音对比。</p>
    </main>`, 'home');
  bindNav();

  const textEl = document.querySelector<HTMLElement>('#speak-text')!;
  const statusEl = document.querySelector<HTMLElement>('#speak-status')!;
  const resultEl = document.querySelector<HTMLElement>('#speak-result')!;
  const startBtn = document.querySelector<HTMLButtonElement>('#speak-start')!;
  const countEl = document.querySelector<HTMLElement>('#speak-count')!;
  let shownIndex = SPEAKING_SENTENCES.findIndex((s) => s.id === current.id) + 1;

  function setStatus(msg: string): void { statusEl.textContent = msg; }
  function setStartLabel(label: string): void {
    startBtn.innerHTML = `${icon('bubble', 18, 'btn-ic')}${label}`;
  }
  function resetResult(): void { resultEl.hidden = true; resultEl.innerHTML = ''; }
  function setBusy(value: boolean): void { busy = value; startBtn.disabled = value; }

  function showResult(heard: string): void {
    const r = scoreSpeech(current.text, heard);
    const stars = '★'.repeat(r.stars) + '☆'.repeat(3 - r.stars);
    const missed = r.missed.length ? `<span class="speak-miss">漏读：${r.missed.map(escapeHtml).join(' · ')}</span>` : '';
    const extra = r.extra.length ? `<span class="speak-extra">多读：${r.extra.map(escapeHtml).join(' · ')}</span>` : '';
    // 逐词热力图：绿=读对、红=漏读，一眼看清哪个词没读准
    const heat = wordHeatmap(current.text, heard);
    const rawWords = current.text.trim().split(/\s+/);
    const heatmap = rawWords.map((word, i) =>
      `<span class="heat-word ${heat[i] ? 'hit' : 'miss'}" title="${heat[i] ? '读对了' : '没读准'}">${escapeHtml(word)}</span>`
    ).join(' ');
    const replay = lastAudioUrl
      ? `<button class="btn small" id="speak-play-mine">${icon('speaker', 15, 'btn-ic')}播放我的录音</button>`
      : '';
    resultEl.hidden = false;
    resultEl.innerHTML = `
      <div class="speak-stars" aria-label="${r.stars} 星">${stars}</div>
      <strong>${r.score} 分</strong>
      <div class="speak-heatmap" aria-label="逐词发音热力图">${heatmap}</div>
      <div class="speak-words">${missed}${extra}</div>
      <p class="muted">识别到：${escapeHtml(heard || '（没听清）')}</p>
      ${replay ? `<div class="speak-actions">${replay}</div>` : ''}`;
    document.querySelector('#speak-play-mine')?.addEventListener('click', () => {
      if (lastAudioUrl) new Audio(lastAudioUrl).play().catch(() => undefined);
    });
    setStatus(r.stars >= 3 ? '太棒了，读得非常像！' : r.stars >= 2 ? '不错，再试一次会更像！' : '别灰心，多听几遍再来！');
  }

  function stopAll(): void {
    if (recognition) { try { recognition.stop(); } catch { /* ignore */ } recognition = null; }
    if (recorder && recorder.state !== 'inactive') { try { recorder.stop(); } catch { /* ignore */ } }
    recording = false;
    audio.stopQuestion();
    if (lastAudioUrl) { URL.revokeObjectURL(lastAudioUrl); lastAudioUrl = null; }
  }

  function loadNext(): void {
    stopAll();
    setBusy(false);
    current = pickSentence(current.id);
    shownIndex = SPEAKING_SENTENCES.findIndex((s) => s.id === current.id) + 1;
    textEl.textContent = current.text;
    countEl.textContent = `第 ${shownIndex} / ${SPEAKING_SENTENCES.length} 句`;
    setStartLabel('开始跟读');
    resetResult();
    setStatus('新句子来啦，先听一遍标准发音吧。');
  }

  function switchToRecord(msg: string): void {
    mode = 'record';
    recognition = null;
    setBusy(false);
    setStartLabel('录音自评');
    setStatus(msg);
  }

  /** 录音自评降级通路：完全本地，不依赖网络识别 */
  async function startRecording(): Promise<void> {
    if (!navigator.mediaDevices?.getUserMedia || typeof MediaRecorder === 'undefined') {
      setStatus('这个浏览器不支持录音。可以大声跟读几遍，再点「换一句」继续。');
      return;
    }
    try {
      const stream = await navigator.mediaDevices.getUserMedia({ audio: true });
      chunks = [];
      recorder = new MediaRecorder(stream);
      recorder.ondataavailable = (e) => { if (e.data.size) chunks.push(e.data); };
      recorder.onstop = () => {
        stream.getTracks().forEach((t) => t.stop());
        recording = false;
        setBusy(false);
        setStartLabel('录完了，再录一次');
        if (chunks.length) {
          lastAudioUrl = URL.createObjectURL(new Blob(chunks, { type: recorder?.mimeType || 'audio/webm' }));
          setStatus('录好了！点「播放我的录音」和标准音比一比。');
          resultEl.hidden = false;
          resultEl.innerHTML = `
            <strong>录音自评</strong>
            <p class="muted">先听标准音，再听自己的录音，看看像不像。</p>
            <div class="speak-actions">
              <button class="btn small" id="speak-play-mine">${icon('speaker', 15, 'btn-ic')}播放我的录音</button>
              <button class="btn small primary" data-self-grade="3">读得很像</button>
              <button class="btn small" data-self-grade="2">还可以</button>
            </div>`;
          document.querySelector('#speak-play-mine')?.addEventListener('click', () => {
            if (lastAudioUrl) new Audio(lastAudioUrl).play().catch(() => undefined);
          });
          resultEl.querySelectorAll<HTMLButtonElement>('[data-self-grade]').forEach((b) => {
            b.addEventListener('click', () => {
              const g = Number(b.dataset.selfGrade);
              resultEl.innerHTML = `<div class="speak-stars">${'★'.repeat(g)}${'☆'.repeat(3 - g)}</div><strong>继续加油！</strong>`;
              setStatus('自评完成，换一句再试试吧。');
            });
          });
        } else {
          setStatus('没录到声音，再试一次。');
        }
      };
      recorder.start();
      recording = true;
      setBusy(false); // 录音时要允许再次点击停止
      setStartLabel('停止录音');
      setStatus('录音中，大声读出上面的句子！读完点「停止录音」。');
    } catch {
      setBusy(false);
      setStatus('无法使用麦克风。可以大声跟读几遍，再点「换一句」继续。');
    }
  }

  function startRecognition(): void {
    setStatus('在听你读… 读完停顿一下。');
    setBusy(true);
    setStartLabel('正在听…');
    try {
      const r = new SR!();
      recognition = r;
      r.lang = 'en-US';
      r.interimResults = false;
      r.maxAlternatives = 1;
      r.onresult = (e) => {
        const heard = e.results[0]?.[0]?.transcript ?? '';
        showResult(heard);
      };
      r.onerror = (e) => {
        const msg = e.error === 'not-allowed' ? '麦克风权限被拒绝' :
                    e.error === 'network' ? '语音识别服务连不上' :
                    e.error === 'no-speech' ? '没有听到声音' : '识别失败';
        switchToRecord(`${msg}，已切换到「录音自评」方式。`);
      };
      r.onend = () => {
        recognition = null;
        // 识别失败时 onerror 已切到录音模式，onend 随后触发，不能覆盖降级后的标签
        if (mode === 'recognize') {
          setBusy(false);
          setStartLabel('再读一次');
        }
      };
      r.start();
    } catch {
      switchToRecord('无法启动语音识别，已切换到「录音自评」。');
    }
  }

  /** 单一入口处理器：根据当前状态分派，避免 onclick 与 addEventListener 双重触发 */
  function onStartClick(): void {
    if (recording) {
      if (recorder && recorder.state === 'recording') recorder.stop();
      return;
    }
    if (busy) return;
    if (mode === 'record') void startRecording();
    else if (SR) startRecognition();
    else { switchToRecord('这个浏览器不支持在线语音识别，已切换到「录音自评」。'); void startRecording(); }
  }

  document.querySelector('#speak-play')?.addEventListener('click', () => {
    audio.playQuestion(current.audio);
    setStatus('仔细听，注意每个单词的发音。');
  });
  startBtn.addEventListener('click', onStartClick);
  document.querySelector('#speak-next')?.addEventListener('click', loadNext);
  // 离开页面时停止录音/识别，避免后台占用麦克风
  app.querySelectorAll<HTMLButtonElement>('[data-nav]').forEach((b) => {
    b.addEventListener('click', stopAll);
  });
}
function renderReport(): void {
  const summary = reportSummary(progress);
  const trend = trendDays(progress, 14);
  const weekly = weeklyReport(progress);
  const calendar = monthCalendar(progress);
  const weak = weakTypes(progress);
  const maxAnswered = Math.max(1, ...trend.map((d) => d.stat.answered));
  const maxWeeklyAnswered = Math.max(1, ...weekly.days.map((d) => d.stat.answered));
  const weakMax = Math.max(1, ...weak.map((t) => t.count));
  const abilities = abilityStats(progress);
  const radarReady = hasAbilityData(progress);
  const d = new Date();
  const monthLabel = `${d.getFullYear()} 年 ${d.getMonth() + 1} 月`;
  const readPct = summary.readTotal ? Math.round(summary.readCount / summary.readTotal * 100) : 0;
  const badgePct = summary.badgeTotal ? Math.round(summary.badgeCount / summary.badgeTotal * 100) : 0;

  app.innerHTML = shell(`
    <main class="screen report-screen">
      <div class="page-head">
        <h1>学习报告</h1>
        <button class="btn small back-btn" data-nav="home">${icon('back', 15, 'btn-ic')}返回</button>
      </div>
      <p class="muted">数据来自本机学习记录，每天自动更新；没有答题的日子显示为空。</p>

      <div class="score-grid">
        <div class="score-tile"><strong>${summary.totalAnswered}</strong><span>累计作答</span></div>
        <div class="score-tile"><strong>${summary.accuracy}%</strong><span>答对率</span></div>
        <div class="score-tile"><strong>${summary.streak}</strong><span>连续打卡天</span></div>
        <div class="score-tile"><strong>${summary.daysLearned}</strong><span>累计学习天</span></div>
        <div class="score-tile"><strong>${summary.mastered}</strong><span>已掌握错题</span></div>
        <div class="score-tile"><strong>${summary.itemKinds}</strong><span>道具种类</span></div>
      </div>

      <section class="card">
        <h2>${icon('chart', 20, 'h-ic')}最近 14 天答题</h2>
        <div class="trend-chart">
          ${trend.map((day) => {
            const answered = day.stat.answered;
            const height = answered ? Math.max(6, Math.round(answered / maxAnswered * 100)) : 0;
            const rate = answered ? Math.round(day.stat.correct / answered * 100) : 0;
            return `<div class="trend-col" title="${day.key} · 作答 ${answered} 题${answered ? ` · 答对 ${day.stat.correct} 题（${rate}%）` : ''}">
              <div class="trend-bar-wrap">
                <div class="trend-bar ${answered === 0 ? 'empty' : rate >= 80 ? 'high' : rate >= 55 ? 'mid' : 'low'}" style="height:${height}%"></div>
              </div>
              <span class="trend-label">${day.label}</span>
            </div>`;
          }).join('')}
        </div>
        <p class="muted">柱子越高表示当天作答越多；绿色越深表示答对率越高。</p>
      </section>

      <section class="card radar-card">
        <h2>${icon('chart', 20, 'h-ic')}能力雷达图</h2>
        ${radarReady ? `
          <div class="radar-wrap">${radarSvg(abilities)}</div>
          <div class="radar-legend">
            ${abilities.map((dim) => `
              <div class="radar-legend-row">
                <span class="radar-legend-name">${dim.name}</span>
                <div class="weak-track"><div class="weak-fill" style="width:${dim.accuracy}%"></div></div>
                <span class="radar-legend-val">${dim.accuracy}%</span>
                <span class="radar-legend-cnt">${dim.answered} 题</span>
              </div>`).join('')}
          </div>
          <p class="muted">六个方向覆盖全部题型；越靠外表示答对率越高。想补哪一块，就去对应关卡多练几题。</p>` : `
          <p class="muted">还没有足够的答题数据。累计作答几题后，这里会显示你在字母、单词、听力、词汇、语法和数学六个方向的能力分布。</p>`}
      </section>

      <section class="card">
        <h2>${icon('clock', 20, 'h-ic')}${monthLabel}打卡日历</h2>
        <div class="report-calendar">
          <div class="cal-weekdays"><span>日</span><span>一</span><span>二</span><span>三</span><span>四</span><span>五</span><span>六</span></div>
          <div class="cal-grid">
            ${calendar.map((cell) => `
              <div class="cal-cell ${cell.inMonth ? `level-${cell.level}` : 'pad'}"
                ${cell.inMonth && cell.stat ? `title="${cell.key} · 作答 ${cell.stat.answered} 题 · 答对 ${cell.stat.correct} 题"` : ''}>
                ${cell.inMonth ? cell.day : ''}
              </div>`).join('')}
          </div>
        </div>
        <p class="muted">颜色越深表示当天答对率越高；空白为未学习。</p>
      </section>

      <section class="card">
        <h2>${icon('magnifier', 20, 'h-ic')}错题分布</h2>
        ${weak.length ? `
          <div class="weak-list">
            ${weak.slice(0, 6).map((type) => `
              <div class="weak-row">
                <span class="weak-name">${escapeHtml(type.name)}</span>
                <div class="weak-track"><div class="weak-fill" style="width:${Math.round(type.count / weakMax * 100)}%"></div></div>
                <span class="weak-count">${type.count} 题</span>
              </div>`).join('')}
          </div>` : '<p class="muted">错题本是空的，继续保持！答错的题会按 1/3/7 天间隔自动安排复习。</p>'}
      </section>

      <section class="card">
        <h2>${icon('book', 20, 'h-ic')}成长进度</h2>
        <div class="growth-row">
          <span>阅读短文</span>
          <div class="weak-track"><div class="weak-fill mint" style="width:${readPct}%"></div></div>
          <span class="weak-count">${summary.readCount}/${summary.readTotal}</span>
        </div>
        <div class="growth-row">
          <span>成就徽章</span>
          <div class="weak-track"><div class="weak-fill mustard" style="width:${badgePct}%"></div></div>
          <span class="weak-count">${summary.badgeCount}/${summary.badgeTotal}</span>
        </div>
      </section>

      <section class="card weekly-card">
        <h2>${icon('flag', 20, 'h-ic')}家长周报</h2>
        <p class="muted">最近 7 天的小结：既有进度，也有给家长的建议。</p>
        <div class="score-grid weekly-grid">
          <div class="score-tile"><strong>${weekly.answered}</strong><span>本周作答</span></div>
          <div class="score-tile"><strong>${weekly.accuracy}%</strong><span>本周答对率</span></div>
          <div class="score-tile"><strong>${weekly.daysLearned}</strong><span>学习天数</span></div>
          <div class="score-tile"><strong>${weekly.newWords}</strong><span>新增生词</span></div>
        </div>
        <div class="trend-chart weekly-trend">
          ${weekly.days.map((day) => {
            const answered = day.stat.answered;
            const height = answered ? Math.max(6, Math.round(answered / maxWeeklyAnswered * 100)) : 0;
            const rate = answered ? Math.round(day.stat.correct / answered * 100) : 0;
            return `<div class="weekly-col" title="${day.key} · 作答 ${answered} 题${answered ? ` · 答对 ${day.stat.correct} 题（${rate}%）` : ''}">
              <div class="trend-bar-wrap">
                <div class="trend-bar ${answered === 0 ? 'empty' : rate >= 80 ? 'high' : rate >= 55 ? 'mid' : 'low'}" style="height:${height}%"></div>
              </div>
              <span class="trend-label">${day.label}</span>
            </div>`;
          }).join('')}
        </div>
        <p class="weekly-comment">${escapeHtml(weekly.comment)}</p>
        <p class="muted">复习 ${weekly.reviewCount} 题 · 阅读 ${weekly.readCount} 篇 · 比上个 7 天${weekly.answeredDelta >= 0 ? '多' : '少'} ${Math.abs(weekly.answeredDelta)} 题</p>
        <div class="speak-actions">
          <button class="btn primary" id="export-weekly">${icon('plus', 17, 'btn-ic')}保存周报图片</button>
        </div>
      </section>

      <section class="card export-card">
        <h2>${icon('star', 20, 'h-ic')}分享进步</h2>
        <p class="muted">把这份学习报告保存成图片，发给家人朋友看看吧</p>
        <div class="speak-actions">
          <button class="btn primary" id="export-image">${icon('plus', 17, 'btn-ic')}保存为图片</button>
          <button class="btn" id="export-pdf">${icon('book', 17, 'btn-ic')}下载 PDF</button>
          <button class="btn" id="export-csv">${icon('chart', 17, 'btn-ic')}导出 CSV 报表</button>
          <button class="btn" id="export-print">${icon('book', 17, 'btn-ic')}打印</button>
        </div>
        <p class="muted" id="export-status" role="status"></p>
      </section>
    </main>`, 'ranking');
  bindNav();
  document.querySelector('#export-image')?.addEventListener('click', async () => {
    const status = document.querySelector<HTMLElement>('#export-status');
    if (status) status.textContent = '正在生成图片…';
    try {
      const { drawReportCard } = await import('./shareCard');
      const dataUrl = drawReportCard(summary, trend);
      const link = document.createElement('a');
      link.href = dataUrl;
      link.download = `英语勇士学习报告-${new Date().toISOString().slice(0, 10)}.png`;
      document.body.appendChild(link);
      link.click();
      link.remove();
      if (status) status.textContent = '图片已保存，可以分享啦！';
    } catch {
      if (status) status.textContent = '生成图片失败，请换用「打印 / 存 PDF」。';
    }
  });
  document.querySelector('#export-pdf')?.addEventListener('click', async () => {
    const status = document.querySelector<HTMLElement>('#export-status');
    if (status) status.textContent = '正在生成 PDF…';
    try {
      const { drawReportCard } = await import('./shareCard');
      const jpegUrl = drawReportCard(summary, trend, new Date(), 'jpeg');
      const jpeg = jpegDataUrlToBytes(jpegUrl);
      const pdf = buildImagePdf(jpeg, 750, 1200);
      const url = URL.createObjectURL(pdfBlob(pdf));
      const link = document.createElement('a');
      link.href = url;
      link.download = `英语勇士学习报告-${new Date().toISOString().slice(0, 10)}.pdf`;
      document.body.appendChild(link);
      link.click();
      link.remove();
      window.setTimeout(() => URL.revokeObjectURL(url), 15000);
      if (status) status.textContent = 'PDF 已下载，可直接发给家人。';
    } catch {
      if (status) status.textContent = '生成 PDF 失败，请改用「保存为图片」。';
    }
  });
  document.querySelector('#export-print')?.addEventListener('click', () => window.print());
  document.querySelector('#export-csv')?.addEventListener('click', () => {
    const status = document.querySelector<HTMLElement>('#export-status');
    try {
      const { filename, content } = buildCsvReport(progress);
      const blob = new Blob([content], { type: 'text/csv;charset=utf-8' });
      const url = URL.createObjectURL(blob);
      const link = document.createElement('a');
      link.href = url;
      link.download = filename;
      document.body.appendChild(link);
      link.click();
      link.remove();
      window.setTimeout(() => URL.revokeObjectURL(url), 15000);
      if (status) status.textContent = 'CSV 报表已下载，Excel / WPS 可直接打开。';
    } catch {
      if (status) status.textContent = '导出 CSV 失败，请稍后再试。';
    }
  });
  document.querySelector('#export-weekly')?.addEventListener('click', async () => {
    const status = document.querySelector<HTMLElement>('#export-status');
    if (status) status.textContent = '正在生成周报图片…';
    try {
      const { drawWeeklyCard } = await import('./shareCard');
      const dataUrl = drawWeeklyCard(weekly);
      const link = document.createElement('a');
      link.href = dataUrl;
      link.download = `英语勇士家长周报-${new Date().toISOString().slice(0, 10)}.png`;
      document.body.appendChild(link);
      link.click();
      link.remove();
      if (status) status.textContent = '周报图片已保存，可以发给家人啦！';
    } catch {
      if (status) status.textContent = '生成周报图片失败，请换用「打印 / 存 PDF」。';
    }
  });
}

function renderScores(): void {
  const board = buildScoreBoard(progress);
  const minutes = Math.round(board.totalPlaySeconds / 60);
  app.innerHTML = shell(`
    <main class="screen">
      <div class="page-head">
        <h1>我的成绩</h1>
        <div class="actions">
          <button class="btn small" data-nav="report">${icon('chart', 15, 'btn-ic')}学习报告</button>
          <button class="btn small back-btn" data-nav="home">${icon('back', 15, 'btn-ic')}返回</button>
        </div>
      </div>
      <p class="muted">成绩仅保存在本机浏览器，不上传服务器。开源版本便于自行审计。</p>
      <div class="score-grid">
        <div class="score-tile"><strong>${board.bestLevel}</strong><span>最高关卡</span></div>
        <div class="score-tile"><strong>${board.bestCombo}</strong><span>最长连对</span></div>
        <div class="score-tile"><strong>${board.accuracy}%</strong><span>答对率</span></div>
        <div class="score-tile"><strong>${board.totalAnswered}</strong><span>累计作答</span></div>
        <div class="score-tile"><strong>${minutes}</strong><span>累计分钟</span></div>
      </div>
      <section class="card">
        <h2>最佳单次通关</h2>
        ${board.fastests.length ? `
          <table class="run-table">
            <thead><tr><th>关卡</th><th>答对</th><th>答错</th><th>最长连对</th><th>用时</th></tr></thead>
            <tbody>
              ${board.fastests.map((run) => `
                <tr>
                  <td>第 ${run.level} 关</td><td>${run.correct}</td><td>${run.wrong}</td>
                  <td>${run.maxCombo}</td><td>${run.seconds} 秒</td>
                </tr>`).join('')}
            </tbody>
          </table>` : '<p class="muted">还没有通关记录，打赢一关即可上榜。</p>'}
      </section>
      <section class="card">
        <h2>最近挑战</h2>
        ${board.runs.length ? `
          <table class="run-table">
            <thead><tr><th>关卡</th><th>结果</th><th>答对</th><th>答错</th><th>用时</th></tr></thead>
            <tbody>
              ${board.runs.map((run) => `
                <tr>
                  <td>第 ${run.level} 关</td>
                  <td>${run.correct > run.wrong ? '胜利' : '失败'}</td>
                  <td>${run.correct}</td><td>${run.wrong}</td><td>${run.seconds} 秒</td>
                </tr>`).join('')}
            </tbody>
          </table>` : '<p class="muted">暂无战斗记录。</p>'}
      </section>
    </main>`, 'ranking');
  bindNav();
}

/** 间隔标签：stage 0/1/2 = 下次隔 1/3/7 天，到 stage 3 记为已掌握。 */
function reviewStageLabel(stage: number): string {
  return stage >= MASTER_STAGE ? '已掌握' : ['下次 1 天后', '下次 3 天后', '下次 7 天后'][stage];
}

function reviewDueLabel(dueAt: number): string {
  const days = Math.ceil((dueAt - Date.now()) / (24 * 60 * 60 * 1000));
  if (days <= 0) return '今天可复习';
  if (days === 1) return '明天';
  return `${days} 天后`;
}

/** 到期错题连同题目本体（题库改版后偶尔查不到的条目直接跳过）。 */
function reviewDueEntries(): Array<{ entry: ReviewEntry; question: Question }> {
  return reviewDue(progress)
    .map((entry) => ({ entry, question: findBankQuestion(entry.id) }))
    .filter((item): item is { entry: ReviewEntry; question: Question } => item.question !== undefined);
}

/** 表格里题干只显示开头，长句子（听力题）截断，避免把整行撑爆。 */
function shortPrompt(prompt: string, max = 46): string {
  const text = prompt.replace(/^🔊\s*/, '');
  return text.length > max ? `${text.slice(0, max)}…` : text;
}

/** 单词本：读过（或已解锁道具）的短文里的重点词，按英文去重后收进来。 */
function buildWordBook(): Array<{ en: string; zh: string }> {
  const seen = new Map<string, { en: string; zh: string }>();
  for (const article of READINGS) {
    const read = progress.readArticles.includes(article.id) || progress.readArticles.includes(article.itemId);
    if (!read) continue;
    for (const word of article.words) {
      const key = word.en.trim().toLowerCase();
      if (key && !seen.has(key)) seen.set(key, { en: word.en.trim(), zh: word.zh });
    }
  }
  return [...seen.values()];
}

/**
 * 错题本页内的即时练习：复用战斗页的 .options/.option 样式，
 * 答完当前批次后回到统计视图（间隔已在 core 层推进）。
 */
function startReviewPractice(): void {
  const host = document.querySelector<HTMLElement>('#review-practice');
  if (!host) return;
  const queue = reviewDueEntries();
  if (!queue.length) {
    host.innerHTML = '<p class="muted">到期错题已经练完了。</p>';
    return;
  }
  let index = 0;
  let correct = 0;
  let locked2 = false;

  const ask = (): void => {
    if (index >= queue.length) {
      audio.stopQuestion();
      host.innerHTML = `<div class="result-banner ${correct === queue.length ? '' : 'muted'}">复习结束：答对 ${correct}/${queue.length} 题。</div>`;
      window.setTimeout(renderReview, 1600);
      return;
    }
    const { entry, question } = queue[index];
    locked2 = false;
    host.innerHTML = `
      <div class="review-practice-item">
        <div class="question-top">
          <p class="question-label">${escapeHtml(shortPrompt(question.prompt, 120))}</p>
          ${question.audio ? `<button class="btn small" id="review-replay">${icon('speaker', 15, 'btn-ic')}重听发音</button>` : ''}
        </div>
        <div class="options">
          ${question.options.map((option, i) => `<button class="option" data-review-option="${i}">${escapeHtml(option)}</button>`).join('')}
        </div>
        <p class="review-stage">${icon('clock', 15, 'h-ic')}第 ${index + 1}/${queue.length} 题 · ${reviewStageLabel(entry.stage)} · 错过 ${entry.wrongCount} 次</p>
        <p id="review-feedback" class="feedback"></p>
      </div>`;
    host.querySelector<HTMLButtonElement>('#review-replay')?.addEventListener('click', () => {
      if (question.audio) audio.playQuestion(question.audio);
    });
    host.querySelectorAll<HTMLButtonElement>('[data-review-option]').forEach((button) => {
      button.addEventListener('click', () => {
        if (locked2) return;
        locked2 = true;
        audio.stopQuestion();
        const picked = Number(button.dataset.reviewOption);
        const isCorrect = picked === question.answer;
        host.querySelectorAll<HTMLButtonElement>('[data-review-option]').forEach((opt) => {
          opt.disabled = true;
          const value = Number(opt.dataset.reviewOption);
          if (value === question.answer) opt.classList.add('correct');
          else if (value === picked) opt.classList.add('wrong');
        });
        const feedback = host.querySelector<HTMLElement>('#review-feedback');
        if (isCorrect) {
          correct += 1;
          recordReviewCorrect(progress, question);
          if (feedback) {
            feedback.textContent = entry.stage + 1 >= MASTER_STAGE
              ? '答对了，这道题已记为掌握！'
              : '答对了，下次复习间隔变长。';
            feedback.className = 'feedback good';
          }
        } else {
          recordWrong(progress, question);
          if (feedback) {
            feedback.textContent = '答错了，重新从 1 天后开始练。';
            feedback.className = 'feedback bad';
          }
        }
        recordDailyAnswer(progress, { correct: isCorrect, review: true });
        saveProgress(progress);
        syncAchievements();
        window.setTimeout(() => {
          index += 1;
          ask();
        }, 1100);
      });
    });
    if (question.audio) audio.playQuestion(question.audio);
  };
  ask();
}

function renderReview(): void {
  const stats = reviewStats(progress);
  const daily = todayStat(progress);
  const streak = streakDays(progress);
  const learning = reviewLearning(progress);
  const mastered = reviewMastered(progress);
  const days = recentDays(progress, 14);
  const due = reviewDueEntries();
  // 单词本：读过的短文词表 + 错过的题涉及的字词
  const wordBook = buildWordBook();

  app.innerHTML = shell(`
    <main class="screen">
      <div class="page-head">
        <h1>错题本 · 间隔复习</h1>
        <button class="btn small back-btn" data-nav="home">${icon('back', 15, 'btn-ic')}返回</button>
      </div>
      <p class="muted">答错的题会自动记在这里，按 1 天 → 3 天 → 7 天的间隔再考你三次，连着答对就算真正掌握。数据只存本机。</p>

      <div class="score-grid">
        <div class="score-tile"><strong>${stats.due}</strong><span>到期待复习</span></div>
        <div class="score-tile"><strong>${stats.learning}</strong><span>练习中</span></div>
        <div class="score-tile"><strong>${stats.mastered}</strong><span>已掌握</span></div>
        <div class="score-tile"><strong>${streak}</strong><span>连续打卡天</span></div>
        <div class="score-tile"><strong>${daily.answered}/${daily.correct}</strong><span>今日作答/答对</span></div>
      </div>

      <section class="card">
        <h2>${icon('clock', 20, 'h-ic')}最近两周打卡</h2>
        <div class="streak-grid">
          ${days.map((d) => {
            const answered = d.stat.answered;
            const rate = answered ? Math.round((d.stat.correct / answered) * 100) : 0;
            const level = answered === 0 ? 0 : rate >= 80 ? 3 : rate >= 55 ? 2 : 1;
            return `<span class="streak-dot level-${level}" title="${d.key} · 作答 ${answered} 题${answered ? ` · 答对率 ${rate}%` : ''}"></span>`;
          }).join('')}
        </div>
        <p class="muted">颜色越深表示当天答对率越高；共学习 ${daysLearnedTotal(progress)} 天。</p>
      </section>

      <section class="card review-practice-card">
        <h2>${icon('sword', 20, 'h-ic')}${due.length ? '到期错题练习' : '现在没有到期的错题'}</h2>
        ${due.length
          ? `<p class="muted">共 ${due.length} 道，答对就往上跳一档间隔。</p>
             <div class="actions"><button class="btn primary" id="review-start">${icon('sword', 20, 'btn-ic')}开始复习</button></div>`
          : '<p class="muted">闯关或阅读时答错的题会自动排期，到期后这里会出现练习入口。</p>'}
        <div id="review-practice"></div>
      </section>

      <section class="card">
        <h2>${icon('book', 20, 'h-ic')}练习中</h2>
        ${learning.length ? `
          <table class="run-table review-table">
            <thead><tr><th>题目</th><th>错过次数</th><th>当前档位</th><th>下次复习</th></tr></thead>
            <tbody>
              ${learning.map((entry) => {
                const question = findBankQuestion(entry.id);
                return `<tr>
                  <td class="review-prompt">${escapeHtml(shortPrompt(question?.prompt ?? entry.id))}</td>
                  <td>${entry.wrongCount}</td>
                  <td>${reviewStageLabel(entry.stage)}</td>
                  <td>${reviewDueLabel(entry.dueAt)}</td>
                </tr>`;
              }).join('')}
            </tbody>
          </table>` : '<p class="muted">练习列表是空的。</p>'}
      </section>

      <section class="card">
        <h2>${icon('check', 20, 'h-ic')}已掌握（偶尔抽查）</h2>
        ${mastered.length ? `
          <table class="run-table review-table">
            <thead><tr><th>题目</th><th>累计答对</th><th>最近一次答错</th></tr></thead>
            <tbody>
              ${mastered.map((entry) => {
                const question = findBankQuestion(entry.id);
                return `<tr>
                  <td class="review-prompt">${escapeHtml(shortPrompt(question?.prompt ?? entry.id))}</td>
                  <td>${entry.correctCount}</td>
                  <td>${new Date(entry.lastWrongAt).toLocaleDateString('zh-CN')}</td>
                </tr>`;
              }).join('')}
            </tbody>
          </table>` : '<p class="muted">连着答对三次就会搬到这里，暂时不用再练。</p>'}
      </section>

      <section class="card">
        <h2>${icon('star', 20, 'h-ic')}我的单词本</h2>
        ${wordBook.length ? `<div class="word-list">${wordBook.map((word) => `<span><strong>${escapeHtml(word.en)}</strong> ${escapeHtml(word.zh)}</span>`).join('')}</div>` : '<p class="muted">读完短文后，短文里的重点单词会收进这里。</p>'}
      </section>

      <section class="card">
        <h2>${icon('trash', 20, 'h-ic')}重新开始</h2>
        <p class="muted">只清空错题本与复习排期，关卡进度、道具和成绩不受影响。</p>
        <div class="actions"><button class="btn small danger" id="review-clear">${icon('trash', 15, 'btn-ic')}清空错题本</button></div>
      </section>
    </main>`, 'ranking');
  bindNav();

  document.querySelector('#review-start')?.addEventListener('click', () => startReviewPractice());
  document.querySelector('#review-clear')?.addEventListener('click', () => {
    clearReview(progress);
    saveProgress(progress);
    toast('错题本已清空');
    renderReview();
  });
}

function renderReading(): void {
  const readCount = READINGS.filter((article) => progress.readArticles.includes(article.id) || progress.readArticles.includes(article.itemId)).length;
  const recommend = recommendedStars(progress.level);
  // 按星级升序排，同星级把「已读完」的放后面，优先推荐当前关卡适合的难度
  const ordered = [...READINGS].sort((a, b) => {
    const sa = readingStars(a), sb = readingStars(b);
    if (sa !== sb) return sa - sb;
    const da = progress.readArticles.includes(a.id) ? 1 : 0;
    const db = progress.readArticles.includes(b.id) ? 1 : 0;
    return da - db;
  });
  app.innerHTML = shell(`
    <main class="screen">
      <div class="page-head">
        <h1>阅读短文 · 解锁道具</h1>
        <button class="btn small back-btn" data-nav="home">${icon('back', 15, 'btn-ic')}返回</button>
      </div>
      <p class="muted">读完短文并答对全部问题，即可获得对应道具各 3 个。共 ${READINGS.length} 篇，已读完 ${readCount} 篇。</p>
      <p class="reading-recommend">${icon('star', 15, 'h-ic')}第 ${progress.level} 关推荐：${starsLabel(recommend)}左右，从低星开始读更轻松</p>
      <div class="reading-grid">
        ${ordered.map((article) => {
          const done = progress.readArticles.includes(article.id) || progress.readArticles.includes(article.itemId);
          const unlocked = progress.unlocked.includes(article.itemId);
          const state = done ? '已读完 · 可重读' : unlocked ? '可重读' : '点击阅读并答题';
          const item = getItem(article.itemId);
          const stars = readingStars(article);
          const starIcons = Array.from({ length: 5 }, (_, i) => i < stars ? '★' : '☆').join('');
          return `
            <button class="card reading-card" data-reading="${article.id}" data-stars="${stars}">
              <span class="reading-stars" aria-label="${starsLabel(stars)}难度">${starIcons}</span>
              <span class="reading-emblem">${icon(ITEM_ICON[article.itemId] ?? 'book', 26)}</span>
              <strong>${escapeHtml(article.title)}</strong>
              <span class="muted">${escapeHtml(state)}</span>
              <span class="reading-item">${escapeHtml(item?.name ?? article.itemId)}</span>
            </button>`;
        }).join('')}
      </div>
      <div id="reading-detail"></div>
    </main>`, 'home');
  bindNav();
  app.querySelectorAll<HTMLButtonElement>('[data-reading]').forEach((button) => {
    button.addEventListener('click', () => {
      const article = READINGS.find((item) => item.id === button.dataset.reading);
      if (!article) return;
      renderReadingDetail(article);
      // 列表有 20 篇，点开后必须把详情带到眼前，否则点了没反应
      document.querySelector('#reading-detail')?.scrollIntoView({ behavior: 'smooth', block: 'start' });
    });
  });
}

function renderReadingDetail(article: Reading): void {
  const detail = document.querySelector<HTMLElement>('#reading-detail');
  if (!detail) return;
  const item = getItem(article.itemId);
  detail.innerHTML = `
    <section class="card reading-detail">
      <h2>${escapeHtml(article.title)} <span class="reading-stars" aria-label="${starsLabel(readingStars(article))}难度">${Array.from({ length: 5 }, (_, i) => i < readingStars(article) ? '★' : '☆').join('')}</span></h2>
      <p class="reading-target">${icon(ITEM_ICON[article.itemId] ?? 'book', 20, 'h-ic')}答对全部 ${article.questions.length} 题，获得「${escapeHtml(item?.name ?? article.itemId)}」×3</p>
      <p>${escapeHtml(article.passage)}</p>
      <p class="translation">${escapeHtml(article.translation)}</p>
      <div class="word-list">
        ${article.words.map((word) => `<span><strong>${escapeHtml(word.en)}</strong> ${escapeHtml(word.zh)}</span>`).join('')}
      </div>
      <div id="reading-questions"></div>
    </section>`;
  let index = 0;
  let correct = 0;
  const host = document.querySelector<HTMLElement>('#reading-questions');
  if (!host) return;

  const ask = (): void => {
    if (index >= article.questions.length) {
      if (correct === article.questions.length) {
        const firstRead = !progress.readArticles.includes(article.id);
        unlockItem(progress, article.itemId, 3, article.id);
        if (firstRead) {
          recordDailyRead(progress);
        }
        // 关卡阅读挑战：完成刚通关卡对应的短文后放行下一关
        let challengeCleared = '';
        if (progress.challengePending != null && article.id === challengeArticle(progress.challengePending).id) {
          const cleared = progress.challengePending;
          const next = cleared + 1;
          progress.challengePending = undefined;
          progress.level = next;
          progress.bestLevel = Math.max(progress.bestLevel, next);
          progress.challengesDone = (progress.challengesDone ?? 0) + 1;
          challengeCleared = `挑战完成，第 ${next} 关已解锁！`;
        }
        saveProgress(progress);
        host.innerHTML = `<div class="result-banner">全部答对，道具已解锁！${challengeCleared ? `<br><strong>${escapeHtml(challengeCleared)}</strong>` : ''}</div>`;
        if (challengeCleared) {
          host.innerHTML += `<div class="actions"><button class="btn primary" id="challenge-next">${icon('sword', 20, 'btn-ic')}继续第 ${progress.level} 关</button></div>`;
          document.querySelector('#challenge-next')?.addEventListener('click', () => renderBattle());
        }
        toast('道具已加入背包');
        syncAchievements();
      } else {
        host.innerHTML = `<div class="result-banner muted">答对 ${correct}/${article.questions.length}，再试一次吧。</div>`;
      }
      return;
    }
    const question = article.questions[index];
    host.innerHTML = `
      <p class="question-label">问题 ${index + 1}/${article.questions.length}：${escapeHtml(question.prompt)}</p>
      <div class="options">
        ${question.options.map((option, i) => `<button class="option" data-answer="${i}">${escapeHtml(option)}</button>`).join('')}
      </div>`;
    host.querySelectorAll<HTMLButtonElement>('[data-answer]').forEach((button) => {
      button.addEventListener('click', () => {
        if (Number(button.dataset.answer) === question.answer) correct += 1;
        index += 1;
        ask();
      });
    });
  };
  ask();
}

/** 实际生效的画面模式：瘦包（NO_3D）、WebGL 不可用、或角色/怪物没有 3D 模型时强制 2.5D。 */
function effectiveRenderMode(monster?: Monster): RenderMode {
  if (NO_3D || renderMode === '2.5d' || !isWebGLAvailable()) return '2.5d';
  const m = monster ?? getMonster(progress.level);
  return BattleScene.hasModels(getRole(user.role), m) ? '3d' : '2.5d';
}

/** 装载当前画面模式对应的场景；切换模式时复用，战斗状态不受影响。 */
function mountScene(container: HTMLElement, monster: Monster): void {
  scene?.dispose();
  scene = null;
  activeProgressHooks.forEach(([path, cb]) => offModelProgress(path, cb));
  activeProgressHooks = [];
  container.replaceChildren();

  const loadRow = document.querySelector<HTMLElement>('#load-row');
  const webglNote = document.querySelector<HTMLElement>('#webgl-note');
  const noModel = !BattleScene.hasModels(getRole(user.role), monster);
  const canvasFallback = NO_3D || renderMode === '2.5d' || !isWebGLAvailable() || noModel;
  if (canvasFallback) {
    const renderer = new BattleScene2D(container);
    renderer.setHero(getRole(user.role));
    renderer.setMonster(monster);
    scene = renderer;
    loadRow?.classList.add('hidden');
    // 瘦包（无 3D 资源）不打扰玩家；其余降级才需要提示
    if (NO_3D) {
      webglNote?.classList.add('hidden');
    } else if (noModel) {
      if (webglNote) {
        webglNote.textContent = '这个角色还没有 3D 模型，本关使用 2.5D 蜡笔立绘';
        webglNote.classList.remove('hidden');
      }
      app.querySelectorAll<HTMLButtonElement>('[data-render]').forEach((b) => {
        b.classList.toggle('active', b.dataset.render === '2.5d');
        if (b.dataset.render === '3d') b.disabled = true;
      });
    } else if (renderMode === '3d') {
      if (webglNote) {
        webglNote.textContent = '本设备不支持 3D，已自动切换为 2.5D 手绘画面';
        webglNote.classList.remove('hidden');
      }
      app.querySelectorAll<HTMLButtonElement>('[data-render]').forEach((b) => {
        b.classList.toggle('active', b.dataset.render === '2.5d');
      });
    } else if (webglNote) {
      webglNote.classList.add('hidden');
    }
    return;
  }
  webglNote?.classList.add('hidden');

  loadRow?.classList.remove('hidden');
  const loadFill = document.querySelector<HTMLElement>('#load-fill');
  if (loadFill) loadFill.style.width = '0%';

  const heroPath = `/models/hero-${user.role}.glb`;
  const monsterPath = `/models/monster-${monster.id}.glb`;
  const current = new BattleScene(container);
  scene = current;
  let heroReady = false;
  let monsterReady = false;
  let heroRatio = 0;
  let monsterRatio = 0;

  current.onModelReady = (side) => {
    if (side === 'hero') heroReady = true;
    else monsterReady = true;
    if (heroReady && monsterReady) loadRow?.classList.add('hidden');
  };

  (['hero', 'monster'] as const).forEach((side) => {
    const path = side === 'hero' ? heroPath : monsterPath;
    const cb = (ratio: number): void => {
      if (side === 'hero') heroRatio = Math.max(heroRatio, ratio);
      else monsterRatio = Math.max(monsterRatio, ratio);
      if (loadFill) loadFill.style.width = `${Math.round(Math.min(heroRatio, monsterRatio) * 100)}%`;
    };
    activeProgressHooks.push([path, cb]);
    onModelProgress(path, cb);
  });

  current.setHero(getRole(user.role));
  current.setMonster(monster);
}

function renderBattle(): void {
  // 阅读挑战未完成时拦截：须先读短文才能继续闯关
  if (progress.challengePending != null) {
    openReadingChallenge();
    return;
  }
  // 当前档案今日时长已用完：不允许再开新局（切换档案可继续）
  if (getPlaytimeStatus().expired) {
    goHome();
    showTimeUp();
    return;
  }
  cleanupBattle();
  audio.setBattle(true);
  const stage = getStage(progress.level);
  const monster = getMonster(progress.level);
  const boss = isBossLevel(progress.level);
  const monsterMaxHp = (30 + progress.level * 10) * (boss ? BOSS_HP_MULTIPLIER : 1);
  app.innerHTML = shell(`
    <main class="screen battle-screen">
      <div class="battle-head">
        <div>
          <p class="eyebrow">第 ${progress.level} 关 · ${escapeHtml(stage.name)}</p>
          <h1>${boss ? `<span class="boss-tag">${icon('shield', 18, 'h-ic')}BOSS</span>` : ''}${escapeHtml(monster.name)}</h1>
        </div>
        <button class="btn small" id="leave-battle">返回首页</button>
      </div>
      ${boss ? `<div class="boss-banner card">这是 BOSS 关！怪兽血量翻倍，答对更多题才能击败它。</div>` : ''}
      <div class="hp-row">
        <div class="hp-block">
          <span>勇士</span>
          <div class="hp-track"><div id="hero-hp" class="hp-fill hero"></div></div>
          <b id="hero-hp-text">100</b>
        </div>
        <div class="hp-block">
          <span>怪物</span>
          <div class="hp-track"><div id="monster-hp" class="hp-fill monster"></div></div>
          <b id="monster-hp-text">${monsterMaxHp}</b>
        </div>
      </div>
      <div class="scene-wrap">
        <div id="scene" class="scene" aria-label="战斗场景"></div>
        ${NO_3D ? '' : `<div class="render-switch" role="group" aria-label="画面模式">
          <span class="render-switch-label">画面</span>
          <button type="button" data-render="3d" class="${effectiveRenderMode(monster) === '3d' ? 'active' : ''}" ${BattleScene.hasModels(getRole(user.role), monster) ? 'title="Three.js 真实 3D 模型"' : 'disabled title="该角色或怪物暂无 3D 模型，本关使用蜡笔立绘"'}>3D</button>
          <button type="button" data-render="2.5d" class="${effectiveRenderMode(monster) === '2.5d' ? 'active' : ''}" title="Canvas 2D 分层视差，2.5D 手绘效果">2.5D</button>
        </div>`}
      </div>
      <div id="webgl-note" class="scene-fallback hidden"></div>
      <div id="load-row" class="load-row">
        <div class="load-bar"><div id="load-fill" class="load-fill"></div></div>
        <p id="model-loading" class="muted loading-hint">正在载入战斗模型…</p>
      </div>
      <div class="battle-panel card">
        <div id="question-area" class="question-area">
          <p class="muted">点击「出题」开始答题</p>
        </div>
        <div class="battle-controls">
          <button class="btn primary" id="attack-btn">${icon('sword', 20, 'btn-ic')}出题</button>
          <span id="combo-text" class="combo">连对 0 · 三连暴击</span>
        </div>
        <div class="item-bar" id="item-bar"></div>
      </div>
      <div id="battle-overlay" class="overlay hidden"></div>
    </main>`, 'home');

  bindNav();
  const container = document.querySelector<HTMLElement>('#scene');
  if (!container) return;
  battle = new Battle(progress.level, progress);
  battleStartedAt = Date.now();
  saveProgress(progress);
  locked = false;

  mountScene(container, monster);

  // 预取下一关的怪物与当前角色模型，切关时不必等待下载
  if (!NO_3D && getRole(user.role).hasModel) preloadModel(`/models/hero-${user.role}.glb`);
  const nextMonster = getMonster(progress.level + 1);
  if (!NO_3D && nextMonster.hasModel) preloadModel(`/models/monster-${nextMonster.id}.glb`);

  app.querySelectorAll<HTMLButtonElement>('[data-render]').forEach((button) => {
    button.addEventListener('click', () => {
      const next = button.dataset.render as RenderMode;
      if (next === renderMode) return;
      renderMode = next;
      saveRenderMode(next);
      app.querySelectorAll<HTMLButtonElement>('[data-render]').forEach((b) => {
        b.classList.toggle('active', b.dataset.render === next);
      });
      mountScene(container, monster);
      toast(next === '3d' ? '已切换：真实 3D 模型' : '已切换：2.5D 手绘分层');
    });
  });

  audio.setEnabled(user.sound);
  audio.setRate(user.speechRate ?? 1);
  app.querySelector<HTMLButtonElement>('#attack-btn')?.addEventListener('click', () => {
    if (locked || !battle || battle.question || battle.result !== 'none') return;
    showQuestion(battle.nextQuestion());
  });
  app.querySelector<HTMLButtonElement>('#leave-battle')?.addEventListener('click', goHome);
  renderItems();

  lastTick = Date.now();
  playTimer = window.setInterval(() => {
    const now = Date.now();
    addPlaytime(now - lastTick);
    lastTick = now;
    if (getPlaytimeStatus().expired) showTimeUp();
  }, 30000);
}

function showQuestion(question: Question): void {
  const area = document.querySelector<HTMLElement>('#question-area');
  if (!area || !battle) return;
  const disabled = battle.disabledOptions;
  // 题库用「🔊 」标记听力题；界面上换成手绘小喇叭，风格才统一（数据不动，测试仍按 🔊 判定）
  const label = question.prompt.startsWith('🔊')
    ? `${icon('speaker', 18, 'h-ic')}${escapeHtml(question.prompt.replace(/^🔊\s*/, ''))}`
    : escapeHtml(question.prompt);
  // 错题回炉 / 举一反三的题标一下，让孩子知道这是换方式再练而不是新内容
  const reviewTag = battle.currentIsReview ? `<span class="review-tag">${icon('magnifier', 14, 'h-ic')}复习</span>` : '';
  const variantTag = battle.currentIsVariant ? `<span class="review-tag variant-tag">${icon('star', 14, 'h-ic')}举一反三</span>` : '';
  area.innerHTML = `
    <div class="question-top">
      <p class="question-label">${variantTag}${reviewTag}${label}</p>
      ${question.audio ? `<button class="btn small" id="replay-audio">${icon('speaker', 15, 'btn-ic')}重听发音</button>` : ''}
    </div>
    ${battle.translateActive ? `<p class="translation">${escapeHtml(question.hint)}</p>` : ''}
    <div class="options">
      ${question.options.map((option, index) => `
        <button class="option ${disabled.includes(index) ? 'disabled' : ''}" data-option="${index}" ${disabled.includes(index) ? 'disabled' : ''}>
          ${escapeHtml(option)}
        </button>`).join('')}
    </div>
    <p id="feedback" class="feedback"></p>`;
  area.querySelector<HTMLButtonElement>('#replay-audio')?.addEventListener('click', () => {
    if (question.audio) audio.playQuestion(question.audio);
  });
  area.querySelectorAll<HTMLButtonElement>('[data-option]').forEach((button) => {
    button.addEventListener('click', () => selectOption(Number(button.dataset.option)));
  });
  if (question.audio) audio.playQuestion(question.audio);
}

function selectOption(index: number): void {
  if (locked || !battle || !battle.question) return;
  locked = true;
  audio.stopQuestion();
  const result = battle.answer(index);
  const question = battle.question;

  document.querySelectorAll<HTMLButtonElement>('[data-option]').forEach((button) => {
    const value = Number(button.dataset.option);
    button.disabled = true;
    if (value === question.answer) button.classList.add('correct');
    else if (value === index) button.classList.add('wrong');
  });

  const feedback = document.querySelector<HTMLElement>('#feedback');
  if (feedback) {
    const reviewNote = result.review
      ? result.reviewAdvanced
        ? ' · 复习成功，下次间隔更长'
        : ' · 这道错题重新排期'
      : '';
    const variantNote = result.correct && result.variant ? ' · 举一反三成功' : '';
    const queuedNote = result.variantsQueued ? ' · 稍后会换个方式再考你' : '';
    feedback.textContent = result.correct
      ? `答对了！造成 ${result.damage} 点伤害${result.crit ? '（三连暴击）' : ''}${reviewNote}${variantNote}`
      : `${result.result === 'defeat' ? '生命值归零，挑战失败' : `答错了，已记入错题本${reviewNote}${queuedNote}`}${result.newWord ? ` · 生词已收录：${result.newWord.en}（${result.newWord.zh}）` : ''}`;
    feedback.className = `feedback ${result.correct ? 'good' : 'bad'}`;
  }

  if (result.correct) {
    scene?.heroAttack();
    scene?.hit('monster', { crit: result.crit, damage: result.damage });
    if (result.crit) audio.playCrit();
    else audio.playCorrect();
  } else {
    scene?.monsterAttack();
    scene?.hit('hero', { damage: WRONG_DAMAGE });
    audio.playWrong();
  }
  audio.vibrate(user.vibrate);
  updateHud();
  recordDailyAnswer(progress, { correct: result.correct, review: result.review });
  saveProgress(progress);
  syncAchievements();

  window.setTimeout(() => {
    if (result.result === 'victory') return showVictory();
    if (result.result === 'defeat') return showDefeat();
    locked = false;
    if (battle) showQuestion(battle.nextQuestion());
  }, 950);
}

function updateHud(): void {
  if (!battle) return;
  const hero = document.querySelector<HTMLElement>('#hero-hp');
  const monster = document.querySelector<HTMLElement>('#monster-hp');
  const heroText = document.querySelector<HTMLElement>('#hero-hp-text');
  const monsterText = document.querySelector<HTMLElement>('#monster-hp-text');
  const combo = document.querySelector<HTMLElement>('#combo-text');
  if (hero) hero.style.width = `${(battle.playerHp / PLAYER_MAX_HP) * 100}%`;
  if (monster) monster.style.width = `${(battle.monsterHp / battle.monsterMaxHp) * 100}%`;
  if (heroText) heroText.textContent = `${battle.playerHp}`;
  if (monsterText) monsterText.textContent = `${battle.monsterHp}`;
  if (combo) combo.textContent = `连对 ${battle.combo} · 三连暴击`;
}

function renderItems(): void {
  const bar = document.querySelector<HTMLElement>('#item-bar');
  if (!bar) return;
  bar.innerHTML = ITEMS.map((item) => {
    const count = progress.inventory[item.id] ?? 0;
    return `<button class="item-chip" data-item="${item.id}" style="--item-color:${item.color}" ${count <= 0 ? 'disabled' : ''}>
      <span class="item-chip-ic">${icon(ITEM_ICON[item.id] ?? 'star', 22)}</span>
      <strong>${escapeHtml(item.name)}</strong><span>×${count}</span><em>${escapeHtml(item.desc)}</em>
    </button>`;
  }).join('');
  bar.querySelectorAll<HTMLButtonElement>('[data-item]').forEach((button) => {
    button.addEventListener('click', () => useItem(button.dataset.item ?? ''));
  });
}

function useItem(id: string): void {
  if (locked || !battle || !battle.question) {
    toast('出题后才能使用道具');
    return;
  }
  const result = battle.useItem(id);
  toast(result.message);
  if (!result.ok) return;
  if (result.disabledOption !== undefined) {
    const button = document.querySelector<HTMLButtonElement>(`[data-option="${result.disabledOption}"]`);
    if (button) { button.disabled = true; button.classList.add('disabled'); }
  }
  if (id === 'translate') {
    const area = document.querySelector<HTMLElement>('#question-area');
    area?.querySelector('.translation')?.remove();
    const label = area?.querySelector('.question-label');
    if (area && label) {
      const node = document.createElement('p');
      node.className = 'translation';
      node.textContent = battle.question?.hint ?? '';
      label.parentElement?.insertBefore(node, label.nextSibling);
    }
  }
  updateHud();
  renderItems();
}

/** 结算面板里的战绩图导出；数据来自当前 Battle 实例，失败时也可保存。 */
async function shareBattleCard(victory: boolean): Promise<void> {
  if (!battle) return;
  try {
    const { drawBattleCard } = await import('./shareCard');
    const dataUrl = drawBattleCard({
      level: battle.level,
      correct: battle.correctCount,
      wrong: Math.max(0, battle.answeredCount - battle.correctCount),
      maxCombo: battle.maxCombo,
      seconds: Math.max(1, Math.round((Date.now() - battleStartedAt) / 1000)),
      victory,
      isBoss: battle.isBoss,
      monsterName: getMonster(battle.level).name
    });
    const link = document.createElement('a');
    link.href = dataUrl;
    link.download = `英语勇士第${battle.level}关战绩-${new Date().toISOString().slice(0, 10)}.png`;
    document.body.appendChild(link);
    link.click();
    link.remove();
    toast('战绩图已保存');
  } catch {
    toast('战绩图生成失败，请稍后再试');
  }
}

function showOverlay(title: string, message: string, actions: Array<{ label: string; id: string; primary?: boolean; icon?: IconName }>): void {
  const overlay = document.querySelector<HTMLElement>('#battle-overlay');
  if (!overlay) return;
  overlay.innerHTML = `
    <div class="overlay-card card">
      <h2>${escapeHtml(title)}</h2>
      <p class="muted">${escapeHtml(message)}</p>
      <div class="actions">
        ${actions.map((action) => `<button class="btn ${action.primary ? 'primary' : ''}" id="${action.id}">${action.icon ? icon(action.icon, 20, 'btn-ic') : ''}${escapeHtml(action.label)}</button>`).join('')}
      </div>
    </div>`;
  overlay.classList.remove('hidden');
  // 遮罩出现时锁定背景滚动，手机上否则可以从遮罩旁边滑过去
  document.body.classList.add('modal-open');
}

function hideOverlay(): void {
  document.querySelector('#battle-overlay')?.classList.add('hidden');
  document.body.classList.remove('modal-open');
}

function finishRun(): void {
  if (!battle) return;
  const seconds = Math.max(1, Math.round((Date.now() - battleStartedAt) / 1000));
  recordRun(progress, {
    level: battle.level,
    correct: battle.correctCount,
    wrong: Math.max(0, battle.answeredCount - battle.correctCount),
    maxCombo: battle.maxCombo,
    seconds,
    date: Date.now()
  });
}

function showVictory(): void {
  audio.playVictory();
  scene?.celebrate?.();
  finishRun();
  const cleared = battle ? battle.level : progress.level;
  const next = cleared + 1;
  const prevBest = progress.bestLevel;
  progress.level = next;
  progress.bestLevel = Math.max(progress.bestLevel, next);
  syncAchievements();
  // 阅读挑战门：每通过 CHALLENGE_EVERY 的倍数关，须先完成一篇阅读短文才能继续战斗
  const needChallenge = cleared > 0 && cleared % CHALLENGE_EVERY === 0;
  if (needChallenge) progress.challengePending = cleared;
  saveProgress(progress);
  // 章节通关仪式：本次胜利恰好跨过某章最后一关时，用专属结算画面庆祝
  const ceremony = newlyClearedChapter(prevBest, progress.bestLevel);
  window.setTimeout(() => {
    if (ceremony) {
      showOverlay(`「${ceremony.name}」章节通关！`,
        `${cleared} 关全部拿下！你完成了「${ceremony.name} · ${ceremony.subtitle}」，这座章节勋章归你了。下一站：${ceremony.index < CHAPTERS.length ? `「${CHAPTERS[ceremony.index].name}」` : '更远的挑战'}。`, [
        { id: 'next-level', label: '进入新章节', primary: true, icon: 'star' },
        { id: 'share-run', label: '保存战绩图', icon: 'plus' },
        { id: 'overlay-home', label: '返回首页', icon: 'home' }
      ]);
      document.querySelector('#battle-overlay .overlay-card')?.classList.add('ceremony');
      const card = document.querySelector<HTMLElement>('#battle-overlay .overlay-card');
      if (card) {
        card.insertAdjacentHTML('afterbegin', `
          <div class="ceremony-medal" style="background:${ceremony.color}" aria-hidden="true">
            ${icon(ceremony.iconName as IconName, 40)}
          </div>`);
      }
      document.querySelector('#next-level')?.addEventListener('click', () => {
        hideOverlay();
        renderBattle();
      });
      document.querySelector('#share-run')?.addEventListener('click', () => shareBattleCard(true));
      document.querySelector('#overlay-home')?.addEventListener('click', goHome);
      return;
    }
    if (needChallenge) {
      showOverlay('阅读挑战', `第 ${cleared} 关通过！完成一篇阅读挑战，才能进入第 ${next} 关。`, [
        { id: 'go-challenge', label: '去完成挑战', primary: true, icon: 'book' },
        { id: 'share-run', label: '保存战绩图', icon: 'star' },
        { id: 'overlay-home', label: '返回首页', icon: 'home' }
      ]);
      document.querySelector('#go-challenge')?.addEventListener('click', () => {
        hideOverlay();
        openReadingChallenge();
      });
      document.querySelector('#share-run')?.addEventListener('click', () => shareBattleCard(true));
      document.querySelector('#overlay-home')?.addEventListener('click', goHome);
      return;
    }
    const bossVictory = battle?.isBoss;
    showOverlay(bossVictory ? 'BOSS 击败！' : '挑战成功',
      bossVictory ? `太强了！你打败了第 ${cleared} 关的 BOSS，进入第 ${next} 关。` : `进入第 ${next} 关，新怪物正在等你。`, [
      { id: 'next-level', label: '继续下一关', primary: true, icon: 'star' },
      { id: 'share-run', label: '保存战绩图', icon: 'plus' },
      { id: 'overlay-home', label: '返回首页', icon: 'home' }
    ]);
    document.querySelector('#next-level')?.addEventListener('click', () => {
      hideOverlay();
      renderBattle();
    });
    document.querySelector('#share-run')?.addEventListener('click', () => shareBattleCard(true));
    document.querySelector('#overlay-home')?.addEventListener('click', goHome);
  }, 900);
}

function showDefeat(): void {
  audio.playDefeat();
  finishRun();
  saveProgress(progress);
  syncAchievements();
  showOverlay('挑战失败', '答对更多题目就能击败怪物。', [
    { id: 'retry-level', label: '再试一次', primary: true, icon: 'sword' },
    { id: 'share-run', label: '保存战绩图', icon: 'plus' },
    { id: 'overlay-home', label: '返回首页', icon: 'home' }
  ]);
  document.querySelector('#retry-level')?.addEventListener('click', () => {
    hideOverlay();
    renderBattle();
  });
  document.querySelector('#share-run')?.addEventListener('click', () => shareBattleCard(false));
  document.querySelector('#overlay-home')?.addEventListener('click', goHome);
}

function showTimeUp(): void {
  window.clearInterval(playTimer);
  audio.setEnabled(false);
  const status = getPlaytimeStatus();
  showOverlay('今日时间到',
    `当前档案已完成每日 ${status.limitMin} 分钟的游戏时长。切换其他档案可以继续，或在设置中调整限时。`, [
    { id: 'overlay-home', label: '返回首页', primary: true }
  ]);
  document.querySelector('#overlay-home')?.addEventListener('click', goHome);
}

function bindNav(): void {
  app.querySelectorAll<HTMLButtonElement>('[data-nav]').forEach((button) => {
    button.addEventListener('click', () => {
      const target = button.dataset.nav;
      // 从战斗页跳转到其他页时释放 3D 场景与计时器，避免后台渲染和遮罩残留
      if (battle && target !== 'battle') cleanupBattle();
      if (target === 'battle') renderBattle();
      else if (target === 'roles') renderRoles();
      else if (target === 'settings') renderSettings();
      else if (target === 'reading') renderReading();
      else if (target === 'shop') renderShop();
      else if (target === 'scores') renderScores();
      else if (target === 'report') renderReport();
      else if (target === 'review') renderReview();
      else if (target === 'speaking') renderSpeaking();
      else if (target === 'toolbox') renderToolbox();
      else goHome();
    });
  });
}

/** 首页停留期间提前下载当前角色与本关/下一关怪物，进战斗时几乎无需等待。
 *  用户开启"省流量"（saveData）时不抢流量，改回进战斗时按需下载。 */
function prefetchAssets(): void {
  const conn = (navigator as Navigator & { connection?: { saveData?: boolean } }).connection;
  if (conn?.saveData) return;
  if (!NO_3D && getRole(user.role).hasModel) preloadModel(`/models/hero-${user.role}.glb`);
  const curMonster = getMonster(progress.level);
  const nextMonster = getMonster(progress.level + 1);
  if (!NO_3D && curMonster.hasModel) preloadModel(`/models/monster-${curMonster.id}.glb`);
  if (!NO_3D && nextMonster.hasModel) preloadModel(`/models/monster-${nextMonster.id}.glb`);
  // 2.5D 立绘与头像共用的贴图，预热后进战斗不必等待
  preloadCharacterImage(heroImageName(getRole(user.role)));
}

window.addEventListener('pointerdown', () => audio.unlock(), { once: true });
audio.setEnabled(user.sound);
audio.setRate(user.speechRate ?? 1);
// 每日闯关提醒：开启时启动分钟级检查定时器
if (reminderEnabled()) startReminderTimer();
// 老存档里早已达成的徽章先静默记录，避免一进游戏就弹一串提示
syncAchievements(true);
applyAccessibility();
renderHome();
prefetchAssets();

// 仅生产构建注册 SW：开发时 Vite 已缓存模块，注册会造成内容陈旧。
if (import.meta.env.PROD && 'serviceWorker' in navigator) {
  window.addEventListener('load', () => {
    navigator.serviceWorker.register('/sw.js').catch(() => {
      // 注册失败不影响游戏，只是失去离线缓存
    });
  });
}
