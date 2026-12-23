import { describe, expect, it } from 'vitest';
import { MONSTERS, ROLE_GROUPS, ROLES, getMonster, getRolesWithUnlock, roleGroupOf } from './data';
import { setUiLang, t } from './i18n';

describe('角色主题分组与解锁节奏', () => {
  it('按 id 前缀正确分组', () => {
    expect(roleGroupOf('wizard')).toBe('career');
    expect(roleGroupOf('zodiac-rat')).toBe('zodiac');
    expect(roleGroupOf('const-aries')).toBe('constellation');
    expect(ROLE_GROUPS.map((g) => g.id)).toEqual(['all', 'career', 'zodiac', 'constellation']);
  });

  it('十二生肖与十二星座各 12 位，且在第 25 关前全部解锁', () => {
    expect(ROLES.filter((r) => roleGroupOf(r.id) === 'zodiac')).toHaveLength(12);
    expect(ROLES.filter((r) => roleGroupOf(r.id) === 'constellation')).toHaveLength(12);
    const unlocked = getRolesWithUnlock(25).filter((r) => r.unlocked);
    expect(unlocked.filter((r) => roleGroupOf(r.id) === 'zodiac')).toHaveLength(12);
    expect(unlocked.filter((r) => roleGroupOf(r.id) === 'constellation')).toHaveLength(12);
    expect(getRolesWithUnlock(2).filter((r) => r.unlocked && roleGroupOf(r.id) === 'constellation')).toHaveLength(0);
    expect(getRolesWithUnlock(3).filter((r) => r.unlocked && roleGroupOf(r.id) === 'constellation')).toHaveLength(1);
  });

  it('星座分组文案支持中英切换', () => {
    setUiLang('zh');
    expect(t('profile.group.constellation')).toBe('十二星座');
    setUiLang('en');
    expect(t('profile.group.constellation')).toBe('Stars');
    setUiLang('zh');
  });
});

describe('怪兽循环池中的星座怪插入节奏', () => {
  it('48 只怪兽 id 唯一，前 6 关为基础怪', () => {
    expect(MONSTERS).toHaveLength(48);
    expect(new Set(MONSTERS.map((m) => m.id)).size).toBe(48);
    for (let level = 1; level <= 6; level++) {
      expect(getMonster(level).id.startsWith('m-')).toBe(false);
    }
  });

  it('第 7 关起每 3 关出现一只星座动物怪', () => {
    const constellationLevels = [7, 10, 13, 16, 19, 22, 25, 28, 31, 34, 37, 40];
    for (const level of constellationLevels) {
      expect(getMonster(level).id.startsWith('m-')).toBe(true);
    }
    expect(getMonster(7).id).toBe('m-aries');
    expect(getMonster(40).id).toBe('m-pisces');
    expect(getMonster(8).id.startsWith('m-')).toBe(false);
    expect(getMonster(49).id).toBe(getMonster(1).id);
  });
});
