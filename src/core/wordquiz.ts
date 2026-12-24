/**
 * 生词快闪测试：把生词本里的到期生词出成两种变式题，配合间隔重复形成「收录 → 复习 → 毕业」闭环。
 * - en2zh：看英文选中文意思（可朗读英文）
 * - zh2en：看中文选英文
 * 干扰项从同档案生词本里同向取，不足时从内置词表补；一题一答，答完即结算。
 */
import type { WordEntry } from './store';

export interface WordQuizItem {
  en: string;
  zh: string;
  variant: 'en2zh' | 'zh2en';
  prompt: string;
  options: string[];
  answer: number;
  /** 朗读文本（en2zh 朗读英文，zh2en 朗读正确英文） */
  speak: string;
}

function shuffle<T>(list: T[]): T[] {
  const out = [...list];
  for (let i = out.length - 1; i > 0; i -= 1) {
    const j = Math.floor(Math.random() * (i + 1));
    [out[i], out[j]] = [out[j], out[i]];
  }
  return out;
}

function pickVariant(): 'en2zh' | 'zh2en' {
  return Math.random() < 0.5 ? 'en2zh' : 'zh2en';
}

/** 从到期生词构建一组快闪题（最多 limit 题，每词最多出一题）。 */
export function buildWordQuiz(words: WordEntry[], limit = 10): WordQuizItem[] {
  const picked = shuffle(words).slice(0, Math.max(0, limit));
  const items: WordQuizItem[] = [];
  for (const word of picked) {
    const variant = pickVariant();
    const correctText = variant === 'en2zh' ? word.zh : word.en;
    const distractors = shuffle(words.filter((w) => w.en !== word.en))
      .slice(0, 3)
      .map((w) => (variant === 'en2zh' ? w.zh : w.en));
    // 去重防「同义干扰项」，不足 3 个选项时该词跳过（避免唯一选项）
    const options = shuffle([correctText, ...distractors.filter((text) => text !== correctText)]);
    if (options.length < 3) continue;
    const answer = options.indexOf(correctText);
    const prompt = variant === 'en2zh'
      ? `${word.en} 是什么意思？`
      : `「${word.zh}」的英文是？`;
    items.push({
      en: word.en, zh: word.zh, variant, prompt, options, answer, speak: word.en,
    });
  }
  return items;
}

/** 结算文案：毕业（答对升满）与留下（部分答对）分别给一句引导。 */
export function wordQuizVerdict(total: number, correct: number, graduated: number): string {
  if (total === 0) return '今天没有到期的生词。答错的单词会自动收录，到期后就能在这里快闪复习。';
  if (graduated > 0) return `${graduated} 个生词已完成 1→3→7 天三轮复习，从生词本毕业！`;
  if (correct === total) return '全对！每个生词都升了一档，下次间隔会更长。';
  if (correct === 0) return '答错的生词退回第一档，明天再来一轮。别灰心，生词就是靠反复见面记住的。';
  return `${correct}/${total} 答对：答对的升档，答错的退回第一档明天再见。`;
}
