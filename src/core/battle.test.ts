import { describe, expect, it } from 'vitest';
import {
  Battle, BOSS_EVERY, BOSS_HP_MULTIPLIER, CRIT_DAMAGE, isBossLevel, PLAYER_MAX_HP, WRONG_DAMAGE
} from './battle';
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

describe('Boss 战', () => {
  it('每 7 关是 Boss 关，其余不是', () => {
    for (let level = 1; level <= 35; level++) {
      expect(isBossLevel(level)).toBe(level % BOSS_EVERY === 0);
    }
    expect(isBossLevel(0)).toBe(false);
  });

  it('Boss 关怪兽血量翻倍', () => {
    const normal = new Battle(8, defaultProgress());
    const boss = new Battle(14, defaultProgress());
    expect(boss.isBoss).toBe(true);
    expect(boss.monsterMaxHp).toBe((30 + 14 * 10) * BOSS_HP_MULTIPLIER);
    expect(normal.isBoss).toBe(false);
    expect(normal.monsterMaxHp).toBe(30 + 8 * 10);
  });

  it('第 23 关起能抽到拼读题', () => {
    const seen = new Set<string>();
    const battle = new Battle(23, defaultProgress());
    for (let i = 0; i < 160; i++) {
      battle.nextQuestion();
      if (battle.question && BANK.phonics.some((q) => q.id === battle.question!.id)) {
        seen.add(battle.question.id);
      }
    }
    expect(seen.size).toBeGreaterThan(2);
  });
});

describe('举一反三变式题', () => {
  it('答错反义词后把同知识点变式题压入队列', () => {
    const progress = defaultProgress();
    const battle = new Battle(15, progress);
    // 直接锁定一道反义词题作答错
    const source = BANK.antonym[0];
    battle.question = source;
    battle.currentIsVariant = false;
    const result = battle.answer((source.answer + 1) % source.options.length);
    expect(result.variantsQueued).toBeGreaterThan(0);
    expect((progress.variantQueue ?? []).length).toBeGreaterThan(0);
  });

  it('变式题在下一题优先出现且只出现一次', () => {
    const progress = defaultProgress();
    progress.variantQueue = ['sy001'];
    const battle = new Battle(1, progress);
    const q = battle.nextQuestion();
    expect(q.id).toBe('sy001');
    expect(battle.currentIsVariant).toBe(true);
    expect(progress.variantQueue).not.toContain('sy001');
    battle.nextQuestion();
    expect(battle.currentIsVariant).toBe(false);
  });

  it('队列上限 12，不无限膨胀', () => {
    const progress = defaultProgress();
    const battle = new Battle(15, progress);
    for (let i = 0; i < 30; i++) {
      battle.nextQuestion();
      battle.playerHp = 100; // 保持战斗不结束，专测队列
      battle.answer(-1); // 全部答错
      expect((progress.variantQueue ?? []).length).toBeLessThanOrEqual(12);
    }
  });
});
