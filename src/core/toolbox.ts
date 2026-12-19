/**
 * 百宝箱数据与词汇量测试逻辑。
 * 数据在 toolbox.json：词汇分级表、单位对照、数字读法、不规则动词、常用口语。
 * 词汇量测试采用「阶梯抽样」：从低到高每级抽 5 词，答对 ≥4 进下一级；
 * 估算值 = 通过级数 × 每级词数 + 当前级答对数按比例折算，只作参考不作证书。
 */
import toolboxData from './toolbox.json';
import { BANK, type Question } from './questions';

export interface VocabLevel {
  name: string;
  words: [string, string][];
}

export interface UnitGroup {
  group: string;
  rows: [string, string, string][];
}

export interface TimeGroup {
  group: string;
  rows: [string, string, string][];
}

export const VOCAB_LEVELS = toolboxData.vocabLevels as VocabLevel[];
export const UNIT_GROUPS = toolboxData.units as UnitGroup[];
export const NUMBER_TABLE = toolboxData.numbers as [string, string][];
export const NUMBER_TIPS = toolboxData.numberTips as string[];
export const TIME_GROUPS = toolboxData.timeGroups as TimeGroup[];
export const TIME_TIPS = toolboxData.timeTips as string[];
export const IRREGULAR_VERBS = toolboxData.verbs as [string, string, string, string][];
export const ORAL_PHRASES = toolboxData.phrases as [string, string, string][];

export interface DialogueLine {
  /** 对方台词 */
  a: string;
  /** 孩子台词 */
  b: string;
  /** 孩子台词中文 */
  zh: string;
}
export interface Dialogue {
  id: string;
  title: string;
  icon: string;
  a: string;
  b: string;
  lines: DialogueLine[];
}
export const DIALOGUES = (toolboxData.dialogues as Array<{
  id: string; title: string; icon: string; a: string; b: string; lines: [string, string, string][];
}>).map((d) => ({ ...d, lines: d.lines.map(([a, b, zh]) => ({ a, b, zh })) }));

export interface ConversionUnit {
  id: string;
  name: string;
  factor: number;
}
export interface ConversionGroup {
  group: string;
  base: string;
  special?: string;
  units: ConversionUnit[];
}
export const CONVERSION_GROUPS = (toolboxData.conversions as Array<{
  group: string; base: string; special?: string; units: [string, string, number][];
}>).map((g) => ({ ...g, units: g.units.map(([id, name, factor]) => ({ id, name, factor })) }));

export interface AffixCard {
  affix: string;
  type: string;
  meaning: string;
  examples: [string, string][];
}
export const AFFIXES = toolboxData.affixes as AffixCard[];

const THEME_GLOSSARY = toolboxData.themeGlossary as Record<string, string>;

/** 每级抽样的题目数 */
export const VOCAB_QUESTIONS_PER_LEVEL = 5;
/** 进入下一级所需的最少答对数 */
export const VOCAB_PASS_MIN = 4;

export interface VocabQuestion {
  word: string;
  zh: string;
  options: string[];
  answer: number;
  levelIndex: number;
}

function shuffle<T>(list: readonly T[]): T[] {
  const arr = list.slice();
  for (let i = arr.length - 1; i > 0; i--) {
    const j = Math.floor(Math.random() * (i + 1));
    [arr[i], arr[j]] = [arr[j], arr[i]];
  }
  return arr;
}

/** 为某一级生成 5 道题；干扰项优先取同级别其它词的中文，不足时跨级补。 */
export function buildLevelQuestions(levelIndex: number): VocabQuestion[] {
  const level = VOCAB_LEVELS[levelIndex];
  const others = VOCAB_LEVELS.flatMap((lv, i) => (i === levelIndex ? [] : lv.words.map((w) => w[1])));
  const picked = shuffle(level.words).slice(0, VOCAB_QUESTIONS_PER_LEVEL);
  return picked.map(([word, zh]) => {
    const distractors = shuffle([...new Set(level.words.map((w) => w[1]).filter((z) => z !== zh))])
      .slice(0, 3);
    if (distractors.length < 3) {
      distractors.push(...shuffle(others).slice(0, 3 - distractors.length));
    }
    const options = shuffle([zh, ...distractors]);
    return { word, zh, options, answer: options.indexOf(zh), levelIndex };
  });
}

export interface VocabEstimate {
  /** 完全通过的级数 */
  passedLevels: number;
  /** 当前（未通过）级的答对数 */
  currentLevelCorrect: number;
  /** 估算词汇量（参考值） */
  estimate: number;
  /** 结论文案 */
  verdict: string;
}

/** 每级约有 20 词入库，估算按级均摊。 */
export function estimateVocab(passedLevels: number, currentLevelCorrect: number): VocabEstimate {
  const perLevel = VOCAB_LEVELS[0].words.length;
  const estimate = passedLevels * perLevel + Math.round((currentLevelCorrect / VOCAB_QUESTIONS_PER_LEVEL) * perLevel);
  const verdict = estimate >= perLevel * VOCAB_LEVELS.length
    ? `太棒了！你已通关全部 ${VOCAB_LEVELS.length} 级词汇，超过 ${estimate} 词的词汇量。`
    : estimate >= perLevel * 3
      ? '你的词汇量不错，继续保持每天阅读！'
      : '基础词汇已经站稳，多读短文能更快扩充词汇。';
  return { passedLevels, currentLevelCorrect, estimate, verdict };
}

/** 时态转换器：五类时态各抽 2 题，共 10 题，覆盖与闯关第 25 关起相同的题型。 */
export const TENSE_TYPES = [
  '现在进行时', '一般过去时', '一般将来时', '一般现在时', '现在完成时'
] as const;
export type TenseType = (typeof TENSE_TYPES)[number];

export interface TenseQuestion extends Question {
  tense: TenseType;
}

function tenseOf(q: Question): TenseType | null {
  const name = q.hint.split('：')[0] as TenseType;
  return TENSE_TYPES.includes(name) ? name : null;
}

/** 每类抽 perType 题，类间平衡；返回时整体打乱，避免固定顺序。 */
export function buildTenseQuiz(perType = 2): TenseQuestion[] {
  const pool = BANK.tense ?? [];
  const out: TenseQuestion[] = [];
  for (const tense of TENSE_TYPES) {
    const group = shuffle(pool.filter((q) => tenseOf(q) === tense)).slice(0, perType);
    out.push(...group.map((q) => ({ ...q, tense })));
  }
  return shuffle(out);
}

/**
 * 单位换算：先把输入换算到该组基准单位，再换算到目标单位。
 * 温度是仿射变换（有 32 与 5/9），单独走转换公式，不能套比例因子。
 * 无法解析时返回 null，由界面提示，不产生 NaN。
 */
export function convertUnit(value: number, group: ConversionGroup, fromId: string, toId: string): number | null {
  if (!Number.isFinite(value) || fromId === toId) return fromId === toId && Number.isFinite(value) ? value : null;
  const from = group.units.find((u) => u.id === fromId);
  const to = group.units.find((u) => u.id === toId);
  if (!from || !to) return null;
  if (group.special === 'temperature') {
    const celsius = from.id === 'f' ? (value - 32) * 5 / 9 : value;
    return to.id === 'f' ? celsius * 9 / 5 + 32 : celsius;
  }
  return (value * from.factor) / to.factor;
}

/** 换算结果保留 4 位有效小数并去掉末尾 0，避免浮点长尾。 */
export function formatConverted(value: number): string {
  if (!Number.isFinite(value)) return '—';
  const rounded = Math.round(value * 1e4) / 1e4;
  return String(rounded);
}

export interface ThemeGroup {
  /** 主题中文名，从题干「Which one is NOT a …?」提取 */
  name: string;
  words: Array<{ en: string; zh: string; odd: boolean }>;
  hint: string;
}

/** 主题名归一化：合并单复数与同义提问，作为图鉴分组键。 */
function themeNameOf(prompt: string): string {
  const lower = prompt.toLowerCase();
  if (lower.includes('does not belong') || lower.includes('not belong')) {
    const words = lower.match(/[a-z]+/g) ?? [];
    const tail = words.slice(-3).join(' ');
    return tail || '其他';
  }
  const match = lower.match(/not\s+(?:an?\s+|the\s+)?([a-z ]+?)\??$/);
  const raw = (match?.[1] ?? '其他').trim().replace(/\s+/g, ' ');
  const aliases: Record<string, string> = {
    'colour': '颜色', 'color': '颜色', 'animal': '动物', 'fruit': '水果', 'food': '食物',
    'body part': '身体部位', 'weather word': '天气', 'weather words': '天气', 'family member': '家人',
    'family words': '家人', 'school thing': '学习用品', 'school things': '学习用品', 'vehicle': '交通工具',
    'vehicles': '交通工具', 'sport': '运动', 'sports words': '运动', 'bird': '鸟', 'bird words': '鸟',
    'place': '地点', 'insect': '昆虫', 'number': '数字', 'number word': '数字', 'verb': '动作',
    'clothes word': '衣服', 'clothes': '衣服', 'room': '房间', 'rooms': '房间', 'season': '季节',
    'music word': '音乐', 'musical instrument': '乐器', 'musical instruments': '乐器', 'pet': '宠物',
    'shape': '形状', 'shapes': '形状', 'feeling': '情绪', 'feeling word': '感受', 'drink': '饮品',
    'drinks': '饮品', 'tree': '树木', 'tool': '工具', 'sea animal': '海洋动物', 'sea animals': '海洋动物',
    'toy': '玩具', 'toys': '玩具', 'vegetable': '蔬菜', 'vegetables': '蔬菜'
  };
  return aliases[raw] ?? raw;
}

/** 主题词图鉴：把 120 道分类题按主题聚合，正确答案所属词 = 同类词，答案项 = 异类词。 */
export function buildThemeAtlas(): ThemeGroup[] {
  const groups = new Map<string, ThemeGroup>();
  for (const q of BANK.category ?? []) {
    const name = themeNameOf(q.prompt);
    if (!groups.has(name)) groups.set(name, { name, words: [], hint: q.hint });
    const group = groups.get(name)!;
    const odd = q.options[q.answer];
    const seen = new Set(group.words.map((w) => w.en.toLowerCase()));
    for (const en of q.options) {
      const key = en.toLowerCase();
      if (seen.has(key)) continue;
      seen.add(key);
      group.words.push({ en, zh: THEME_GLOSSARY[en] ?? '', odd: en === odd });
    }
  }
  return [...groups.values()].sort((a, b) => b.words.length - a.words.length || a.name.localeCompare(b.name, 'zh-CN'));
}
