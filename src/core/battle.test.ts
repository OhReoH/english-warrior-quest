import { describe, expect, it } from 'vitest';
import { Battle, CRIT_DAMAGE, PLAYER_MAX_HP, WRONG_DAMAGE } from './battle';
import { defaultProgress } from './store';
import { BANK, questionCount } from './questions';
import { DAY_MS, reviewDue } from './review';

describe('题库', () => {
  it('题量达到 950 以上，且每类不少于 100 题', () => {
    expect(questionCount()).toBeGreaterThanOrEqual(950);
    for (const [key, list] of Object.entries(BANK)) {
      expect(list.length, `题型 ${key} 题量不足`).toBeGreaterThanOrEqual(100);
    }
  });
});

describe('战斗规则', () => {
  it('第 25 关起能在战斗中抽到时态题', () => {
    const seen = new Set<string>();
    const battle = new Battle(25, defaultProgress());
    for (let i = 0; i < 120; i++) {
      battle.nextQuestion();
      if (battle.question && BANK.tense.some((q) => q.id === battle.question!.id)) {
        seen.add(battle.question.id);
      }
    }
    expect(seen.size).toBeGreaterThan(3);
  });

  it('连对三题触发暴击并清零连击', () => {
    const progress = defaultProgress();
    const battle = new Battle(5, progress);
    const maxHp = battle.monsterMaxHp;
    battle.nextQuestion();
    battle.answer(battle.question!.answer);
    battle.nextQuestion();
    battle.answer(battle.question!.answer);
    battle.nextQuestion();
    const result = battle.answer(battle.question!.answer);
    expect(result.crit).toBe(true);
    expect(result.combo).toBe(0);
    expect(result.damage).toBe(CRIT_DAMAGE);
    expect(battle.monsterHp).toBe(Math.max(0, maxHp - 20 - 20 - CRIT_DAMAGE));
  });

  it('答错扣 15 点生命并中断连击', () => {
    const progress = defaultProgress();
    const battle = new Battle(1, progress);
    const question = battle.nextQuestion();
    const wrong = (question.answer + 1) % question.options.length;
    const result = battle.answer(wrong);
    expect(result.correct).toBe(false);
    expect(result.playerHp).toBe(PLAYER_MAX_HP - WRONG_DAMAGE);
    expect(result.combo).toBe(0);
  });

  it('护盾抵消一次错误伤害', () => {
    const progress = defaultProgress();
    progress.unlocked.push('shield');
    progress.inventory.shield = 1;
    const battle = new Battle(1, progress);
    expect(battle.useItem('shield').ok).toBe(true);
    const question = battle.nextQuestion();
    const result = battle.answer((question.answer + 1) % question.options.length);
    expect(result.playerHp).toBe(PLAYER_MAX_HP);
    expect(battle.shieldActive).toBe(false);
  });

  it('怪物生命归零判定胜利', () => {
    const progress = defaultProgress();
    const battle = new Battle(1, progress);
    battle.monsterHp = 10;
    battle.nextQuestion();
    expect(battle.answer(battle.question!.answer).result).toBe('victory');
  });
});
