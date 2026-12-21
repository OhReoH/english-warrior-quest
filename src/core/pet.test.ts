import { describe, expect, it } from 'vitest';
import {
  currentSkin, defaultPet, expInLevel, expToNext, feedPet, levelFromExp,
  PET_MAX_LEVEL, PET_SKINS, selectSkin, unlockedSkins
} from './pet';

describe('学习伙伴养成', () => {
  it('升级经验随等级递增', () => {
    expect(expToNext(1)).toBe(10);
    expect(expToNext(2)).toBe(20);
    expect(expToNext(3)).toBe(30);
  });

  it('等级由经验派生，且有上限', () => {
    expect(levelFromExp(0)).toBe(1);
    expect(levelFromExp(9)).toBe(1);
    expect(levelFromExp(10)).toBe(2);
    expect(levelFromExp(30)).toBe(3); // 10+20
    expect(levelFromExp(60)).toBe(4); // 10+20+30
    expect(levelFromExp(100000)).toBe(PET_MAX_LEVEL);
  });

  it('当前等级内经验进度正确', () => {
    expect(expInLevel(5)).toEqual({ current: 5, need: 10 });
    expect(expInLevel(12)).toEqual({ current: 2, need: 20 });
    expect(expInLevel(60).need).toBe(40);
  });

  it('喂养加经验并在升级时返回升级数', () => {
    const pet = defaultPet();
    expect(feedPet(pet, 5)).toBe(0);
    expect(feedPet(pet, 5)).toBe(1);
    expect(pet.level).toBe(2);
    expect(feedPet(pet, 20)).toBe(1);
    expect(pet.level).toBe(3);
  });

  it('外观按等级解锁，未解锁不能选', () => {
    const pet = defaultPet();
    expect(unlockedSkins(1).map((s) => s.id)).toEqual(['chick']);
    expect(selectSkin(pet, 'fox')).toBe(false);
    pet.level = 5;
    expect(selectSkin(pet, 'fox')).toBe(true);
    expect(currentSkin(pet).id).toBe('fox');
  });

  it('存档 skin 未解锁时回退初始外观', () => {
    const pet = { exp: 0, level: 1, skin: 'dragon' };
    expect(currentSkin(pet).id).toBe('chick');
  });

  it('外观阶梯按解锁等级升序', () => {
    for (let i = 1; i < PET_SKINS.length; i++) {
      expect(PET_SKINS[i].unlockLevel).toBeGreaterThan(PET_SKINS[i - 1].unlockLevel);
    }
  });
});
