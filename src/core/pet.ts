/**
 * 学习伙伴养成：答对题获得经验，升级解锁新外观。
 * 纯逻辑 + 存档字段 Progress.pet，界面在首页展示并允许切换已解锁外观。
 *
 * 经验规则：每答对 1 题 +1 经验；升级所需经验 = 10 × 当前等级。
 * 等级 1→2 需 10，2→3 需 20，3→4 需 30……上限 10 级。
 * 外观（宠物）按等级解锁：1 雏鸟、3 小猫、5 小狐、7 龙、9 独角兽。
 */
export interface PetState {
  /** 累计经验 */
  exp: number;
  /** 当前等级（由 exp 派生，存档缓存以便界面显示） */
  level: number;
  /** 当前选中的外观 id */
  skin: string;
}

export interface PetSkin {
  id: string;
  name: string;
  /** 解锁等级 */
  unlockLevel: number;
  /** 复用的勇士角色贴图 id（见 core/data.ts ROLES），零新增美术 */
  roleId: string;
}

export const PET_SKINS: PetSkin[] = [
  { id: 'chick', name: '小鸡雏', unlockLevel: 1, roleId: 'bunny' },
  { id: 'kitten', name: '猫咪伙伴', unlockLevel: 3, roleId: 'cat' },
  { id: 'fox', name: '小狐狸', unlockLevel: 5, roleId: 'fox' },
  { id: 'dragon', name: '小恐龙', unlockLevel: 7, roleId: 'zodiac-dragon' },
  { id: 'unicorn', name: '独角兽', unlockLevel: 9, roleId: 'zodiac-horse' }
];

export const PET_MAX_LEVEL = 10;

/** 升到下一级所需经验：10 × 当前等级。 */
export function expToNext(level: number): number {
  return 10 * level;
}

/** 由累计经验推算等级（从 1 级开始逐级扣经验）。 */
export function levelFromExp(exp: number): number {
  let level = 1;
  let rest = Math.max(0, Math.floor(exp));
  while (level < PET_MAX_LEVEL && rest >= expToNext(level)) {
    rest -= expToNext(level);
    level += 1;
  }
  return level;
}

/** 当前等级内已积累的经验（用于进度条）。 */
export function expInLevel(exp: number): { current: number; need: number } {
  const level = levelFromExp(exp);
  if (level >= PET_MAX_LEVEL) return { current: 0, need: 0 };
  let rest = Math.max(0, Math.floor(exp));
  for (let l = 1; l < level; l++) rest -= expToNext(l);
  return { current: rest, need: expToNext(level) };
}

export function defaultPet(): PetState {
  return { exp: 0, level: 1, skin: 'chick' };
}

/** 答对题喂养：加经验并返回升级数（0 或更多）。 */
export function feedPet(pet: PetState, count = 1): number {
  const oldLevel = levelFromExp(pet.exp);
  pet.exp = Math.max(0, pet.exp + count);
  pet.level = levelFromExp(pet.exp);
  return pet.level - oldLevel;
}

/** 该等级已解锁的外观。 */
export function unlockedSkins(level: number): PetSkin[] {
  return PET_SKINS.filter((skin) => skin.unlockLevel <= level);
}

/** 切换外观：只有已解锁的才能选。返回是否成功。 */
export function selectSkin(pet: PetState, skinId: string): boolean {
  if (!unlockedSkins(pet.level).some((skin) => skin.id === skinId)) return false;
  pet.skin = skinId;
  return true;
}

/** 当前外观（存档里的 skin 若未解锁则回退到初始）。 */
export function currentSkin(pet: PetState): PetSkin {
  const found = PET_SKINS.find((skin) => skin.id === pet.skin);
  if (found && found.unlockLevel <= pet.level) return found;
  return PET_SKINS[0];
}
