/**
 * 章节地图：把线性关卡包装成主题章节，每 5 关一章，让孩子看到「走到哪了、
 * 下一章是什么」，提升连续闯关动力。纯定义 + 派生函数，不依赖 DOM。
 *
 * 章节只影响地图展示与文案，不改变关卡本身的出题规则（stageKey）与 Boss 规则。
 */
export interface Chapter {
  index: number;
  name: string;
  subtitle: string;
  /** 起始关（含） */
  from: number;
  /** 结束关（含） */
  to: number;
  /** 主题配色（CSS 颜色） */
  color: string;
  iconName: string;
}

const CHAPTER_NAMES: Array<{ name: string; subtitle: string; color: string; icon: string }> = [
  { name: '字母森林', subtitle: '认识元音与辅音', color: '#8ad4bc', icon: 'book' },
  { name: '拼写海湾', subtitle: '把字母拼成单词', color: '#7ec8e3', icon: 'pen' },
  { name: '听音山谷', subtitle: '用耳朵辨认单词', color: '#b39ddb', icon: 'speaker' },
  { name: '翻译城堡', subtitle: '中英互译小能手', color: '#f2cf83', icon: 'bubble' },
  { name: '句子花园', subtitle: '把词语连成句子', color: '#a5d6a7', icon: 'star' },
  { name: '反义峡谷', subtitle: '找出相反的词义', color: '#ef9a9a', icon: 'magnifier' },
  { name: '归类岛屿', subtitle: '给单词找同类', color: '#90caf9', icon: 'cube' },
  { name: '数字码头', subtitle: '用英文做算术', color: '#ffcc80', icon: 'chart' },
  { name: '俚语小镇', subtitle: '地道英语说法', color: '#ce93d8', icon: 'bubble' },
  { name: '拼读营地', subtitle: '见词能读、听词能拼', color: '#aed581', icon: 'flag' },
  { name: '时态长廊', subtitle: '时间标记与动词', color: '#f8bbd0', icon: 'clock' },
  { name: '综合巅峰', subtitle: '所有本领一起上', color: '#ffab91', icon: 'shield' }
];

export const CHAPTERS: Chapter[] = CHAPTER_NAMES.map((def, i) => ({
  index: i + 1,
  name: def.name,
  subtitle: def.subtitle,
  from: i * 5 + 1,
  to: i * 5 + 5,
  color: def.color,
  iconName: def.icon
}));

/** 关卡所属章节（超过预设章节时落在最后一章）。 */
export function chapterOfLevel(level: number): Chapter {
  const idx = Math.min(CHAPTERS.length - 1, Math.max(0, Math.floor((Math.max(1, level) - 1) / 5)));
  return CHAPTERS[idx];
}

/** 章节完成进度：0–1，按已通关数 / 本章关数。 */
export function chapterProgress(chapter: Chapter, bestLevel: number): number {
  const cleared = Math.min(chapter.to, Math.max(0, bestLevel)) - chapter.from + 1;
  return Math.max(0, Math.min(1, cleared / (chapter.to - chapter.from + 1)));
}

/** 章节是否已通关（最好关卡超过本章结束关）。 */
export function chapterCleared(chapter: Chapter, bestLevel: number): boolean {
  return bestLevel > chapter.to;
}

/** 章节是否当前所在。 */
export function chapterCurrent(chapter: Chapter, level: number): boolean {
  return level >= chapter.from && level <= chapter.to;
}

/**
 * 章节通关仪式：本次胜利是否跨过了某个章节的最后一关。
 * 传「胜前的 bestLevel」和「胜后的 bestLevel」，若跨章则返回刚通关的章节，否则 null。
 */
export function newlyClearedChapter(prevBest: number, newBest: number): Chapter | null {
  for (const chapter of CHAPTERS) {
    if (prevBest <= chapter.to && newBest > chapter.to) return chapter;
  }
  return null;
}
