import { getStageKey } from './data';
import {
  pickReviewQuestion,
  recordReviewCorrect,
  recordWrong,
  reviewDue,
  reviewInjectionChance
} from './review';
import { findQuestionById, getAdaptiveQuestion, stageKeyForPick, type Question } from './questions';
import { collectWordFromQuestion } from './wordbook';
import { recordTypeAnswer } from './ability';
import { findVariants } from './variants';
import { feedPet, levelFromExp } from './pet';
import { consumeItem, type Progress } from './store';

export const PLAYER_MAX_HP = 100;
export const BASE_DAMAGE = 20;
export const DOUBLE_DAMAGE = 40;
export const CRIT_COMBO = 3;
export const CRIT_DAMAGE = 40;
export const WRONG_DAMAGE = 15;
export const HEAL_AMOUNT = 30;

/** Boss 关：每 7 关（7/14/21…）出现一次，怪兽血量翻倍。 */
export const BOSS_EVERY = 7;
export const BOSS_HP_MULTIPLIER = 2;

export function isBossLevel(level: number): boolean {
  return level > 0 && level % BOSS_EVERY === 0;
}

export type BattleResult = 'none' | 'victory' | 'defeat';

export interface AnswerResult {
  correct: boolean;
  damage: number;
  crit: boolean;
  playerHp: number;
  monsterHp: number;
  combo: number;
  result: BattleResult;
  correctIndex: number;
  /** 这题是否是错题本里的复习题 */
  review: boolean;
  /** 复习题答对且已升到下一间隔（掌握进度 +1） */
  reviewAdvanced: boolean;
  /** 答错时若从题面派生出英文生词，已自动收进生词本，这里回传词条供界面提示 */
  newWord?: { en: string; zh: string };
  /** 当前题是举一反三变式题（界面显示「换个方式再练」提示） */
  variant?: boolean;
  /** 本次答错新生成的变式题数量（界面提示「稍后会换个方式再考你」） */
  variantsQueued?: number;
  /** 伙伴本次答对升了几级（>0 时界面提示升级） */
  petLevelsGained?: number;
}

export interface ItemResult {
  ok: boolean;
  message: string;
  disabledOption?: number;
}

export class Battle {
  readonly level: number;
  readonly stageKey: ReturnType<typeof getStageKey>;
  readonly monsterMaxHp: number;
  /** 本关是否为 Boss 关（每 7 关一次，血量翻倍） */
  readonly isBoss: boolean;
  monsterHp: number;
  playerHp = PLAYER_MAX_HP;
  combo = 0;
  maxCombo = 0;
  correctCount = 0;
  answeredCount = 0;
  question: Question | null = null;
  /** 当前题目是否为错题本回炉的复习题 */
  currentIsReview = false;
  /** 当前题目是否为「举一反三」变式题（答错同知识点题后推送） */
  currentIsVariant = false;
  disabledOptions: number[] = [];
  shieldActive = false;
  doubleActive = false;
  translateActive = false;
  result: BattleResult = 'none';

  private lastQuestionId = '';

  constructor(level: number, private readonly progress: Progress) {
    this.level = Math.max(1, level);
    this.stageKey = getStageKey(this.level);
    this.isBoss = isBossLevel(this.level);
    this.monsterMaxHp = (30 + this.level * 10) * (this.isBoss ? BOSS_HP_MULTIPLIER : 1);
    this.monsterHp = this.monsterMaxHp;
  }

  /**
   * 从「举一反三」队列里取一道变式题（排除刚做过的题）。
   * 队列在答错同知识点题时填入，取到后从队列移除，只出现一次。
   */
  private takeVariant(): Question | null {
    const queue = this.progress.variantQueue;
    if (!Array.isArray(queue) || queue.length === 0) return null;
    for (let i = 0; i < queue.length; i++) {
      const id = queue[i];
      if (id === this.lastQuestionId) continue;
      const question = findQuestionById(id);
      if (question) {
        queue.splice(i, 1);
        return question;
      }
    }
    // 队列里全是刚做过的题：清掉，避免卡住
    this.progress.variantQueue = [];
    return null;
  }

  /**
   * 抽下一题。优先级：举一反三变式题 > 到期错题回炉 > 新题。
   * 变式题队列非空时必先消化一道，让「换个方式再练」真正发生；
   * 其余情况按错题量概率回炉，保证不会只刷同一批。
   */
  nextQuestion(): Question {
    const variant = this.takeVariant();
    const dueCount = reviewDue(this.progress).length;
    const review = !variant && dueCount > 0 && Math.random() < reviewInjectionChance(dueCount)
      ? pickReviewQuestion(this.progress, undefined, this.lastQuestionId)
      : null;
    const question = variant ?? review ?? getAdaptiveQuestion(
      stageKeyForPick(this.stageKey, this.level),
      this.lastQuestionId,
      this.progress.typeStats
    );
    this.currentIsVariant = variant !== null;
    this.currentIsReview = review !== null;
    this.lastQuestionId = question.id;
    this.question = question;
    this.disabledOptions = [];
    this.translateActive = false;
    return question;
  }

  answer(index: number): AnswerResult {
    const question = this.question;
    if (!question || this.result !== 'none') {
      throw new Error('当前没有可作答的题目');
    }

    const correct = index === question.answer;
    const isReview = this.currentIsReview;
    let reviewAdvanced = false;
    let newWord: { en: string; zh: string } | undefined;
    let variantsQueued = 0;
    let petLevelsGained = 0;
    this.answeredCount += 1;
    // 题型能力统计（雷达图数据源）；老题库 id 查不到时静默跳过
    recordTypeAnswer(this.progress, question.id, correct);
    let damage = 0;
    let crit = false;

    if (correct) {
      this.combo += 1;
      this.maxCombo = Math.max(this.maxCombo, this.combo);
      damage = this.doubleActive ? DOUBLE_DAMAGE : BASE_DAMAGE;
      if (this.combo >= CRIT_COMBO) {
        crit = true;
        this.combo = 0;
        damage = this.doubleActive ? CRIT_DAMAGE * 2 : CRIT_DAMAGE;
      }
      this.monsterHp = Math.max(0, this.monsterHp - damage);
      this.correctCount += 1;
      this.progress.totalCorrect += 1;
      this.doubleActive = false;
      reviewAdvanced = isReview && recordReviewCorrect(this.progress, question);
      // 学习伙伴：答对喂养，升级时回传提示
      if (!this.progress.pet) this.progress.pet = { exp: 0, level: 1, skin: 'chick' };
      petLevelsGained = feedPet(this.progress.pet, 1);
      this.progress.pet.level = levelFromExp(this.progress.pet.exp);
    } else {
      this.combo = 0;
      if (this.shieldActive) {
        this.shieldActive = false;
      } else {
        this.playerHp = Math.max(0, this.playerHp - WRONG_DAMAGE);
      }
      this.progress.totalWrong += 1;
      // 答错就进错题本：1 天后再见，不会在本局反复考同一题
      recordWrong(this.progress, question);
      // 答错的题若能派生出「英文词 + 中文」，自动收进生词本供翻阅
      const word = collectWordFromQuestion(this.progress, question);
      if (word) newWord = { en: word.en, zh: word.zh };
      // 举一反三：把同知识点的变式题压入队列，稍后换一种题型再练
      const variants = findVariants(question, 2);
      if (variants.length) {
        const queue = this.progress.variantQueue ?? (this.progress.variantQueue = []);
        const seen = new Set(queue);
        for (const variant of variants) {
          if (seen.has(variant.id) || variant.id === question.id) continue;
          queue.push(variant.id);
          seen.add(variant.id);
          variantsQueued += 1;
        }
        // 队列上限 12，溢出丢弃最早的
        if (queue.length > 12) this.progress.variantQueue = queue.slice(-12);
      }
    }

    if (this.monsterHp <= 0) this.result = 'victory';
    else if (this.playerHp <= 0) this.result = 'defeat';

    return {
      correct,
      damage,
      crit,
      playerHp: this.playerHp,
      monsterHp: this.monsterHp,
      combo: this.combo,
      result: this.result,
      correctIndex: question.answer,
      review: isReview,
      reviewAdvanced,
      newWord,
      variant: this.currentIsVariant,
      variantsQueued,
      petLevelsGained
    };
  }

  useItem(id: string): ItemResult {
    if (this.result !== 'none') return { ok: false, message: '战斗已结束' };
    if (!consumeItem(this.progress, id)) return { ok: false, message: '道具不足，先去阅读短文解锁' };

    switch (id) {
      case 'hint': {
        if (!this.question) return { ok: false, message: '出题后才能使用放大镜' };
        const target = this.question.options
          .map((_, index) => index)
          .find((index) => index !== this.question?.answer && !this.disabledOptions.includes(index));
        if (target === undefined) return { ok: false, message: '没有可排除的选项' };
        this.disabledOptions.push(target);
        return { ok: true, message: '已去掉一个错误选项', disabledOption: target };
      }
      case 'shield':
        if (this.shieldActive) return { ok: false, message: '护盾已经开启' };
        this.shieldActive = true;
        return { ok: true, message: '护盾已开启，答错一次不掉血' };
      case 'double':
        if (this.doubleActive) return { ok: false, message: '双倍能量已就绪' };
        this.doubleActive = true;
        return { ok: true, message: '下次答对伤害翻倍' };
      case 'heal':
        if (this.playerHp >= PLAYER_MAX_HP) return { ok: false, message: '生命值已满' };
        this.playerHp = Math.min(PLAYER_MAX_HP, this.playerHp + HEAL_AMOUNT);
        return { ok: true, message: `恢复 ${HEAL_AMOUNT} 点生命` };
      case 'translate':
        if (!this.question) return { ok: false, message: '出题后才能使用翻译精灵' };
        this.translateActive = true;
        return { ok: true, message: this.question.hint || '暂无翻译' };
      default:
        return { ok: false, message: '未知道具' };
    }
  }
}
