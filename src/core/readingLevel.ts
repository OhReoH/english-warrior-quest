/**
 * 阅读难度星级（1–5）：把现有的 easy/mid/hard 三档细分，
 * 结合词数、平均句长和生词数做微调，供界面展示与按关卡推荐。
 * 纯函数、不依赖 DOM，便于单测；不改动 readings.json 的原始数据。
 */
export interface ReadingLike {
  passage: string;
  words?: Array<{ en: string; zh: string }>;
  level?: string;
}

/** 三档基础星：easy→2、mid→3、hard→4、未知→3。 */
function baseStar(level?: string): number {
  if (level === 'easy') return 2;
  if (level === 'hard') return 4;
  return 3;
}

/** 计算 1–5 星难度。规则确定、可复现。 */
export function readingStars(article: ReadingLike): number {
  const words = article.passage.split(/\s+/).filter(Boolean);
  const sentences = article.passage.split(/[.!?]+/).filter((s) => s.trim().length > 0);
  const wordCount = words.length;
  const avgSentence = sentences.length ? wordCount / sentences.length : wordCount;
  const newWords = article.words?.length ?? 0;
  let score = baseStar(article.level);
  // 词数：>68 加 1 星，<45 减 1 星
  if (wordCount > 68) score += 1;
  else if (wordCount < 45) score -= 1;
  // 平均句长：>13 词加 1 星
  if (avgSentence > 13) score += 1;
  // 生词数：≥6 加 1 星，≤2 减 1 星
  if (newWords >= 6) score += 1;
  else if (newWords <= 2) score -= 1;
  return Math.max(1, Math.min(5, score));
}

/** 星级文案：一星到五星，读音友好。 */
export function starsLabel(stars: number): string {
  const cn = ['一', '二', '三', '四', '五'];
  return `${cn[stars - 1] ?? stars}星`;
}

/** 按当前关卡推荐星级：第 1–10 关 1–2 星，之后逐级放开到 5 星。 */
export function recommendedStars(level: number): number {
  if (level <= 6) return 2;
  if (level <= 12) return 3;
  if (level <= 18) return 4;
  return 5;
}
