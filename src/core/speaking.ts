/**
 * 口语跟读：纯逻辑层（不依赖 DOM / 浏览器 API）。
 * 打分采用「词级相似度 + 覆盖率」的复合算法，对儿童口语的容错更友好：
 * - 识别文本与目标文本都做归一化（小写、去标点、缩写展开）
 * - 覆盖率 = 目标词中能在识别结果里找到的比例（允许词序小偏差）
 * - 准确率 = 匹配词占识别词的比例（惩罚乱加词）
 * - 得分 = 覆盖率 * 0.7 + 准确率 * 0.3，再乘以 100 取整
 */
import sentenceData from './speakingSentences.json';

export interface SpeakingSentence {
  id: string;
  text: string;
  audio: string;
}

export const SPEAKING_SENTENCES: SpeakingSentence[] = sentenceData as SpeakingSentence[];

/** 归一化：小写、缩写展开、只保留字母数字与空格 */
export function normalizeSpeech(text: string): string {
  return text
    .toLowerCase()
    .replace(/\b(i'm|im)\b/g, 'i am')
    .replace(/\b(i've|ive)\b/g, 'i have')
    .replace(/\b(i'll|ill)\b/g, 'i will')
    .replace(/\b(don't|dont)\b/g, 'do not')
    .replace(/\b(can't|cant)\b/g, 'cannot')
    .replace(/\b(it's|its)\b/g, 'it is')
    .replace(/\b(let's|lets)\b/g, 'let us')
    .replace(/\b(what's|whats)\b/g, 'what is')
    .replace(/\b(there's|theres)\b/g, 'there is')
    .replace(/[^a-z0-9\s']/g, ' ')
    .replace(/\s+/g, ' ')
    .trim();
}

export function tokenize(text: string): string[] {
  const normalized = normalizeSpeech(text);
  return normalized ? normalized.split(' ') : [];
}

export interface SpeechScore {
  score: number;      // 0-100
  stars: number;      // 1-3
  matched: string[];  // 命中的目标词
  missed: string[];   // 未命中的目标词
  extra: string[];    // 识别里多出的词
}

/**
 * 词级相似度打分：对目标词逐个在识别词里找匹配（找到后消耗，避免重复匹配），
 * 覆盖率与准确率加权。空识别返回 0 分 0 星。
 */
export function scoreSpeech(target: string, recognized: string): SpeechScore {
  const targetTokens = tokenize(target);
  const heardTokens = tokenize(recognized);
  if (!targetTokens.length || !heardTokens.length) {
    return { score: 0, stars: 0, matched: [], missed: targetTokens, extra: heardTokens };
  }

  const pool = [...heardTokens];
  const matched: string[] = [];
  const missed: string[] = [];
  for (const word of targetTokens) {
    const at = pool.indexOf(word);
    if (at >= 0) {
      pool.splice(at, 1);
      matched.push(word);
    } else {
      missed.push(word);
    }
  }
  const extra = pool;
  const coverage = matched.length / targetTokens.length;
  const accuracy = matched.length / heardTokens.length;
  const score = Math.round((coverage * 0.7 + accuracy * 0.3) * 100);
  const stars = score >= 85 ? 3 : score >= 60 ? 2 : score >= 30 ? 1 : 0;
  return { score, stars, matched, missed, extra };
}

/**
 * 逐词命中热力图：按目标句的词序返回每个词是否读对。
 * 与 scoreSpeech 用同一套匹配规则（识别词逐个消耗），但保留原句位置，
 * 供界面给每个词上色（绿=读对、红=漏读），孩子能看清到底哪个词没读准。
 */
export function wordHeatmap(target: string, recognized: string): boolean[] {
  const targetTokens = tokenize(target);
  const pool = tokenize(recognized);
  return targetTokens.map((word) => {
    const at = pool.indexOf(word);
    if (at >= 0) {
      pool.splice(at, 1);
      return true;
    }
    return false;
  });
}

/** 从句子库随机挑一句（可排除上一句，避免连续重复） */
export function pickSentence(avoidId?: string, random: () => number = Math.random): SpeakingSentence {
  const pool = SPEAKING_SENTENCES.filter((s) => s.id !== avoidId);
  const list = pool.length ? pool : SPEAKING_SENTENCES;
  return list[Math.floor(random() * list.length) % list.length];
}
