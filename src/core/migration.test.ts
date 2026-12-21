import { describe, expect, it } from 'vitest';
import { migrateProgress, PROGRESS_SCHEMA_VERSION } from './store';

const TODAY = '2026-12-21';

describe('存档版本迁移', () => {
  it('空/脏数据补成完整默认结构', () => {
    const p = migrateProgress(null, TODAY);
    expect(p.level).toBe(1);
    expect(p.review).toEqual([]);
    expect(p.wordBook).toEqual([]);
    expect(p.pet).toEqual({ exp: 0, level: 1, skin: 'chick' });
    expect(p.schemaVersion).toBe(PROGRESS_SCHEMA_VERSION);
    expect(migrateProgress('garbage', TODAY).level).toBe(1);
  });

  it('v1 老档补齐新增字段，保留原有数据', () => {
    const legacy = {
      level: 8, bestLevel: 9, totalCorrect: 42, totalWrong: 3,
      unlocked: ['hint'], inventory: { hint: 2 }, itemDay: TODAY,
      review: [{ id: 'x', stage: 0, wrongCount: 1, correctCount: 0, lastWrongAt: 1, dueAt: 1 }],
      daily: {}, achievements: [], runs: [], dailyTasks: {}
      // 无 wordBook / typeStats / variantQueue / pet / schemaVersion
    };
    const p = migrateProgress(legacy, TODAY);
    expect(p.level).toBe(8);
    expect(p.totalCorrect).toBe(42);
    expect(p.wordBook).toEqual([]);
    expect(p.typeStats).toEqual({});
    expect(p.variantQueue).toEqual([]);
    expect(p.pet?.skin).toBe('chick');
    expect(p.schemaVersion).toBe(PROGRESS_SCHEMA_VERSION);
  });

  it('过滤脏字段：非法错题、非法统计、非数组', () => {
    const dirty = {
      level: 1, bestLevel: 1,
      review: [{ id: 'ok', stage: 0, dueAt: 1 }, { bad: true }, null],
      typeStats: { translate: { answered: 3, correct: 2 }, bad: { answered: NaN, correct: 1 } },
      wordBook: [{ en: 'cat', zh: '猫' }, { en: '', zh: '空' }],
      variantQueue: ['sy001', 42, null]
    };
    const p = migrateProgress(dirty, TODAY);
    expect(p.review.length).toBe(1);
    expect(p.typeStats).toEqual({ translate: { answered: 3, correct: 2 } });
    expect(p.wordBook?.length).toBe(1);
    expect(p.variantQueue).toEqual(['sy001']);
  });

  it('迁移幂等：已符合当前结构的档不被改动数据', () => {
    const full = migrateProgress({ level: 5, totalCorrect: 10, itemDay: TODAY }, TODAY);
    const again = migrateProgress(full, TODAY);
    expect(again).toEqual(full);
  });

  it('跨日道具清零（迁移保留此规则）', () => {
    const p = migrateProgress({ level: 1, inventory: { hint: 5 }, itemDay: '2026-12-01' }, TODAY);
    expect(p.inventory.hint).toBe(0);
    expect(p.itemDay).toBe(TODAY);
  });
});
