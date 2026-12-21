import { getStageKey } from './data';
import {
  pickReviewQuestion,
  recordReviewCorrect,
  recordWrong,
  reviewDue,
  reviewInjectionChance
} from './review';
import { getQuestion, stageKeyForPick, type Question } from './questions';
import { collectWordFromQuestion } from './wordbook';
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
   * 抽下一题。有到期错题时按概率先回炉复习（错题越多越优先），
   * 其余情况照常抽新题，保证不会只刷同一批。
   */
  nextQuestion(): Question {
    const dueCount = reviewDue(this.progress).length;
    const review = dueCount > 0 && Math.random() < reviewInjectionChance(dueCount)
      ? pickReviewQuestion(this.progress, undefined, this.lastQuestionId)
      : null;
    const question = review ?? getQuestion(
      stageKeyForPick(this.stageKey, this.level),
      this.lastQuestionId
    );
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
    this.answeredCount += 1;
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
      newWord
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
