export type StageKey =
  | 'vowel'
  | 'listenLetter'
  | 'spelling'
  | 'listenWord'
  | 'translate'
  | 'sentence'
  | 'listenSentence'
  | 'antonym'
  | 'category'
  | 'math'
  | 'slang'
  | 'tense'
  | 'phonics'
  | 'synonym'
  | 'mixed';

export interface Stage {
  key: StageKey;
  name: string;
  range: string;
  desc: string;
}

export const STAGES: Record<StageKey, Stage> = {
  vowel: { key: 'vowel', name: '元音辅音', range: '第 1–2 关', desc: '找出元音字母和辅音字母' },
  listenLetter: { key: 'listenLetter', name: '听音辨字母', range: '第 3–4 关', desc: '听发音，选出听到的字母' },
  spelling: { key: 'spelling', name: '拼写单词', range: '第 5–6 关', desc: '补全字母，拼出完整单词' },
  listenWord: { key: 'listenWord', name: '听音辨单词', range: '第 7–8 关', desc: '听单词发音，选出正确单词' },
  translate: { key: 'translate', name: '中译英', range: '第 9–10 关', desc: '看中文，选出正确的英文表达' },
  sentence: { key: 'sentence', name: '连词成句', range: '第 11–12 关', desc: '选出正确的词语组成句子' },
  listenSentence: { key: 'listenSentence', name: '听句理解', range: '第 13–14 关', desc: '听英文句子，选出中文意思' },
  antonym: { key: 'antonym', name: '反义词挑战', range: '第 15–16 关', desc: '选出意思相反的那个词' },
  category: { key: 'category', name: '单词归类', range: '第 17–18 关', desc: '找出不属于同一类的那个词' },
  math: { key: 'math', name: '英文数字', range: '第 19–20 关', desc: '用英文做加减，说出得数' },
  slang: { key: 'slang', name: '俚语小达人', range: '第 21–22 关', desc: '看懂英语俚语，选出正确的中文意思' },
  // 时态题不作为独立关卡阶段，仅在第 25 关起的综合池里穿插出现
  tense: { key: 'tense', name: '时态语法', range: '第 25 关起穿插', desc: '看时间标记，选出正确的动词形式' },
  // 拼读题同样只在综合池出现（综合挑战从第 23 关开始，拼读随之登场）
  phonics: { key: 'phonics', name: '自然拼读', range: '第 23 关起穿插', desc: '拼字母音、认词族，把单词读出来' },
  // 近义词题只在综合池出现，与反义词题对应，第 23 关起穿插
  synonym: { key: 'synonym', name: '近义词挑战', range: '第 23 关起穿插', desc: '选出意思相近的那个词' },
  mixed: { key: 'mixed', name: '综合挑战', range: '第 23 关起', desc: '所有题型随机混合，第 23 关起穿插拼读与近义词题、第 25 关起穿插时态题' }
};

export const STAGE_ORDER: StageKey[] = [
  'vowel', 'listenLetter', 'spelling', 'listenWord',
  'translate', 'sentence', 'listenSentence',
  'antonym', 'category', 'math', 'slang', 'mixed'
];

const STAGE_RANGES: Array<{ max: number; key: StageKey }> = [
  { max: 2, key: 'vowel' },
  { max: 4, key: 'listenLetter' },
  { max: 6, key: 'spelling' },
  { max: 8, key: 'listenWord' },
  { max: 10, key: 'translate' },
  { max: 12, key: 'sentence' },
  { max: 14, key: 'listenSentence' },
  { max: 16, key: 'antonym' },
  { max: 18, key: 'category' },
  { max: 20, key: 'math' },
  { max: 22, key: 'slang' }
];

export function getStageKey(level: number): StageKey {
  for (const range of STAGE_RANGES) {
    if (level <= range.max) return range.key;
  }
  return 'mixed';
}

export function getStage(level: number): Stage {
  return STAGES[getStageKey(level)];
}

export type MonsterShape = 'blob' | 'spike' | 'tall' | 'winged' | 'horned' | 'unicorn';

export interface Monster {
  id: string;
  name: string;
  color: number;
  accent: number;
  shape: MonsterShape;
  scale: number;
  /** 是否有对应的 3D GLB 模型；false 时战斗强制走 2.5D 蜡笔立绘 */
  hasModel: boolean;
}

/**
 * 48 只怪物：第 1–16 只在早批版本已有（前 8 只另有 GLB），
 * 其后 20 只为历次扩容新增，末 12 只为星座主题怪（仅 2.5D 蜡笔立绘）。
 * 循环池中前 6 关为基础怪，第 7 关起每 3 关插入一只星座怪，
 * 让星座主题怪在第 7 关就能登场；getMonster 仍按 (level-1) % MONSTERS.length 轮换。
 */
const BASE_MONSTERS: Monster[] = [
  { id: 'letter', name: '字母小怪', color: 0x8b7cf6, accent: 0xf7c948, shape: 'blob', scale: 1, hasModel: true },
  { id: 'dino', name: '恐龙怪', color: 0x56b97a, accent: 0xf2e6c8, shape: 'horned', scale: 1.15, hasModel: true },
  { id: 'wolf', name: '单词狼', color: 0x7f8c9b, accent: 0xe8eef5, shape: 'tall', scale: 1.1, hasModel: true },
  { id: 'spider', name: '句子蜘蛛', color: 0x4f5b6e, accent: 0xf55f5f, shape: 'spike', scale: 0.95, hasModel: true },
  { id: 'dragon', name: '语法龙', color: 0xe05a4f, accent: 0xffd166, shape: 'winged', scale: 1.2, hasModel: true },
  { id: 'owl', name: '听力猫头鹰', color: 0xb57a4a, accent: 0xffe0a3, shape: 'blob', scale: 1.05, hasModel: true },
  { id: 'octopus', name: '翻译章鱼', color: 0xd2679b, accent: 0xffd1e5, shape: 'spike', scale: 1.1, hasModel: true },
  { id: 'unicorn', name: '综合独角兽', color: 0xf4f0ff, accent: 0xffc857, shape: 'unicorn', scale: 1.2, hasModel: true },
  { id: 'cactus', name: '仙人掌怪', color: 0x3f9e5f, accent: 0xf55f5f, shape: 'spike', scale: 1.05, hasModel: false },
  { id: 'ghost', name: '遗忘幽灵', color: 0xc3cee0, accent: 0x4f5b6e, shape: 'blob', scale: 1, hasModel: false },
  { id: 'crab', name: '拼写螃蟹', color: 0xe86a3a, accent: 0xffb347, shape: 'spike', scale: 1, hasModel: false },
  { id: 'bat', name: '夜读蝙蝠', color: 0x5d5a86, accent: 0xffd166, shape: 'winged', scale: 0.95, hasModel: false },
  { id: 'bear', name: '吞词棕熊', color: 0x9c6b3f, accent: 0xf5e3c0, shape: 'tall', scale: 1.25, hasModel: false },
  { id: 'snake', name: '忘词蛇', color: 0x4fb3a1, accent: 0xfff2b8, shape: 'blob', scale: 1.05, hasModel: false },
  { id: 'robotm', name: '错题机器人', color: 0x8a93a6, accent: 0xf55f5f, shape: 'tall', scale: 1.15, hasModel: false },
  { id: 'gargoyle', name: '石像鬼', color: 0x6f7683, accent: 0xffb347, shape: 'horned', scale: 1.2, hasModel: false },
  { id: 'snowman', name: '冷脸雪人', color: 0xeef4fb, accent: 0xe05a4f, shape: 'blob', scale: 1.15, hasModel: false },
  { id: 'penguin', name: '倒读企鹅', color: 0x2f3b57, accent: 0xf7a541, shape: 'tall', scale: 1.05, hasModel: false },
  { id: 'frog', name: '跳句青蛙', color: 0x7ab648, accent: 0xffe066, shape: 'blob', scale: 1, hasModel: false },
  { id: 'beetle', name: '语法甲虫', color: 0x2d5f8f, accent: 0xf2c94c, shape: 'spike', scale: 0.95, hasModel: false },
  { id: 'eagle', name: '阅读老鹰', color: 0x44506b, accent: 0xf3b23f, shape: 'winged', scale: 1.2, hasModel: false },
  { id: 'rhino', name: '硬背犀牛', color: 0x5f7a86, accent: 0xf55f5f, shape: 'horned', scale: 1.25, hasModel: false },
  { id: 'camel', name: '长句骆驼', color: 0xd9a066, accent: 0x8c5a2b, shape: 'tall', scale: 1.2, hasModel: false },
  { id: 'jelly', name: '走神水母', color: 0x7fd1e8, accent: 0xffd166, shape: 'blob', scale: 1.05, hasModel: false },
  { id: 'sloth', name: '慢半拍树懒', color: 0x8a9a7b, accent: 0xc3d1a6, shape: 'tall', scale: 1.1, hasModel: false },
  { id: 'mushroom', name: '耳背蘑菇', color: 0xcf6a4f, accent: 0xfdf8e9, shape: 'blob', scale: 1, hasModel: false },
  { id: 'scorpion', name: '拼写蝎子', color: 0xd9a441, accent: 0x8c5a2b, shape: 'spike', scale: 1.1, hasModel: false },
  { id: 'shark', name: '忘词鲨鱼', color: 0x5a7d9a, accent: 0xeef4fb, shape: 'winged', scale: 1.2, hasModel: false },
  { id: 'snail', name: '拖延蜗牛', color: 0xd98b5f, accent: 0xc9b98a, shape: 'blob', scale: 1, hasModel: false },
  { id: 'monkey', name: '粗心猴', color: 0xa86a3d, accent: 0xe6c091, shape: 'tall', scale: 1.05, hasModel: false },
  { id: 'parrot', name: '复读鹦鹉', color: 0x4caf6d, accent: 0xf2a00c, shape: 'winged', scale: 1.1, hasModel: false },
  { id: 'hippo', name: '吞页河马', color: 0x7a8899, accent: 0xc06577, shape: 'blob', scale: 1.25, hasModel: false },
  { id: 'puffer', name: '易怒河豚', color: 0x7fb0c9, accent: 0xeaf3f8, shape: 'blob', scale: 1.15, hasModel: false },
  { id: 'moth', name: '啃书飞蛾', color: 0xc99ad4, accent: 0x8a7a5c, shape: 'winged', scale: 1.1, hasModel: false },
  { id: 'walrus', name: '健忘海象', color: 0x8f97a8, accent: 0xf4f0e0, shape: 'blob', scale: 1.2, hasModel: false },
  { id: 'hedgehog', name: '乱序刺猬', color: 0xb0895a, accent: 0x6b4a2c, shape: 'spike', scale: 1.05, hasModel: false },
];

const CONSTELLATION_MONSTERS: Monster[] = [
  // 十二星座怪兽：动物化形态，穿插进循环池，第 7 关起每 3 关登场
  { id: 'm-aries', name: '莽撞白羊怪', color: 0xf3e2d0, accent: 0xd9662b, shape: 'horned', scale: 1.15, hasModel: false },
  { id: 'm-taurus', name: '顽固金牛怪', color: 0xb5824a, accent: 0xffd166, shape: 'horned', scale: 1.25, hasModel: false },
  { id: 'm-gemini', name: '双面双子怪', color: 0x8f9bf5, accent: 0xffd1e5, shape: 'blob', scale: 1.1, hasModel: false },
  { id: 'm-cancer', name: '夹人巨蟹怪', color: 0xe05565, accent: 0xffb3c0, shape: 'spike', scale: 1.05, hasModel: false },
  { id: 'm-leo', name: '咆哮狮子怪', color: 0xf59f00, accent: 0xe03131, shape: 'tall', scale: 1.25, hasModel: false },
  { id: 'm-virgo', name: '挑剔处女怪', color: 0x63c9a8, accent: 0xf2e6c8, shape: 'tall', scale: 1.05, hasModel: false },
  { id: 'm-libra', name: '摇摆天平怪', color: 0x66b8d9, accent: 0xfdf8e9, shape: 'blob', scale: 1.1, hasModel: false },
  { id: 'm-scorpio', name: '毒尾天蝎怪', color: 0x7048e8, accent: 0xffa94d, shape: 'spike', scale: 1.15, hasModel: false },
  { id: 'm-sagittarius', name: '乱箭射手怪', color: 0x66a80f, accent: 0xffe066, shape: 'tall', scale: 1.2, hasModel: false },
  { id: 'm-capricorn', name: '山顶摩羯怪', color: 0x5c636e, accent: 0xffd166, shape: 'horned', scale: 1.2, hasModel: false },
  { id: 'm-aquarius', name: '泼水瓶怪', color: 0x3b9dd9, accent: 0xa5d8ff, shape: 'blob', scale: 1.1, hasModel: false },
  { id: 'm-pisces', name: '幻影双鱼怪', color: 0x66c2e8, accent: 0xffc2d1, shape: 'winged', scale: 1.05, hasModel: false }
];

export const MONSTERS: Monster[] = (() => {
  const pool = BASE_MONSTERS.slice(0, 6);
  let bi = 6;
  let ci = 0;
  while (bi + 1 < BASE_MONSTERS.length && ci < CONSTELLATION_MONSTERS.length) {
    pool.push(CONSTELLATION_MONSTERS[ci++], BASE_MONSTERS[bi++], BASE_MONSTERS[bi++]);
  }
  while (bi < BASE_MONSTERS.length) pool.push(BASE_MONSTERS[bi++]);
  return pool;
})();

export function getMonster(level: number): Monster {
  return MONSTERS[(level - 1) % MONSTERS.length];
}

export interface ItemDef {
  id: string;
  name: string;
  desc: string;
  color: string;
}

export const ITEMS: ItemDef[] = [
  { id: 'hint', name: '智慧放大镜', desc: '去掉一个错误选项', color: '#5b8ff9' },
  { id: 'shield', name: '守护盾牌', desc: '答错一次不掉血', color: '#52c41a' },
  { id: 'double', name: '双倍能量', desc: '下次答对伤害翻倍', color: '#faad14' },
  { id: 'heal', name: '活力药水', desc: '恢复 30 点生命', color: '#ff85c0' },
  { id: 'translate', name: '翻译精灵', desc: '显示题目中文提示', color: '#9254de' }
];

export function getItem(id: string): ItemDef | undefined {
  return ITEMS.find((item) => item.id === id);
}

export interface Role {
  id: string;
  name: string;
  unlockLevel: number;
  color: number;
  accent: number;
  /** 是否有对应的 3D GLB 模型；false 时战斗强制走 2.5D 蜡笔立绘 */
  hasModel: boolean;
}

export const ROLES: Role[] = [
  { id: 'wizard', name: '小魔法师', unlockLevel: 1, color: 0x5b8ff9, accent: 0xffd166, hasModel: true },
  { id: 'hero', name: '超人小队', unlockLevel: 3, color: 0xe05a4f, accent: 0x4dabf7, hasModel: true },
  { id: 'astronaut', name: '太空探险家', unlockLevel: 5, color: 0x845ef7, accent: 0xdee2e6, hasModel: true },
  { id: 'detective', name: '聪明侦探', unlockLevel: 7, color: 0x495057, accent: 0xf4db6a, hasModel: true },
  { id: 'cat', name: '猫咪学士', unlockLevel: 9, color: 0xf59e0b, accent: 0xfff3bf, hasModel: true },
  { id: 'fox', name: '狐狸博士', unlockLevel: 11, color: 0xf76707, accent: 0xffffff, hasModel: true },
  { id: 'panda', name: '熊猫同学', unlockLevel: 13, color: 0x343a40, accent: 0xf8f9fa, hasModel: true },
  { id: 'tiger', name: '小虎队员', unlockLevel: 15, color: 0xffa94d, accent: 0x3b2a1a, hasModel: true },
  { id: 'knight', name: '勇气骑士', unlockLevel: 16, color: 0x9fb3c8, accent: 0xe05a4f, hasModel: false },
  { id: 'mermaid', name: '海洋歌者', unlockLevel: 18, color: 0x2f9e8f, accent: 0xf7c948, hasModel: false },
  { id: 'robot', name: '单词机器人', unlockLevel: 20, color: 0xc9cfd8, accent: 0xf55f5f, hasModel: false },
  { id: 'chef', name: '点心大师', unlockLevel: 22, color: 0x8ad4bc, accent: 0xf2cf83, hasModel: false },
  { id: 'ninja', name: '影子忍者', unlockLevel: 24, color: 0x37415c, accent: 0xf55f5f, hasModel: false },
  { id: 'bunny', name: '兔同学', unlockLevel: 26, color: 0xf8f9fa, accent: 0xffd1e5, hasModel: false },
  { id: 'miner', name: '探字矿工', unlockLevel: 28, color: 0x5b8ff9, accent: 0xf2cf83, hasModel: false },
  { id: 'pirate', name: '字母海盗', unlockLevel: 30, color: 0xe05a4f, accent: 0xf7c948, hasModel: false },
  { id: 'pilot', name: '飞行小队长', unlockLevel: 32, color: 0x4dabf7, accent: 0xffd166, hasModel: false },
  { id: 'artist', name: '涂色小画家', unlockLevel: 34, color: 0xf06595, accent: 0xffd8e8, hasModel: false },
  { id: 'gardener', name: '种词园丁', unlockLevel: 36, color: 0x4d7fc9, accent: 0x8ad4bc, hasModel: false },
  { id: 'firefighter', name: '灭火勇士', unlockLevel: 38, color: 0xd9480f, accent: 0xffd166, hasModel: false },
  { id: 'scientist', name: '科学小达人', unlockLevel: 40, color: 0x5fb8c9, accent: 0xf4f6f8, hasModel: false },
  { id: 'musician', name: '音符乐手', unlockLevel: 42, color: 0x5b8ff9, accent: 0xd9a441, hasModel: false },
  { id: 'postman', name: '送信邮差', unlockLevel: 44, color: 0x4f7c66, accent: 0xc99a5b, hasModel: false },
  { id: 'medic', name: '急救小熊', unlockLevel: 46, color: 0xb5834f, accent: 0xe05a4f, hasModel: false },
  { id: 'builder', name: '砌词建筑师', unlockLevel: 48, color: 0xf7c948, accent: 0xf28f2b, hasModel: false },
  { id: 'skater', name: '轮滑小队', unlockLevel: 50, color: 0xe8590c, accent: 0x4dabf7, hasModel: false },
  { id: 'diver', name: '深海潜水员', unlockLevel: 52, color: 0x3f7f8c, accent: 0xffd166, hasModel: false },
  { id: 'explorer', name: '探险队长', unlockLevel: 54, color: 0xb5924f, accent: 0x7a5c3e, hasModel: false },
  // 十二生肖勇士：穿插在低关卡解锁，让孩子在闯关途中陆续集齐一整套
  { id: 'zodiac-rat', name: '元音鼠王', unlockLevel: 2, color: 0x8b95a5, accent: 0xffd1e5, hasModel: false },
  { id: 'zodiac-ox', name: '闯关小牛', unlockLevel: 4, color: 0xa86a3d, accent: 0xf2e6c8, hasModel: false },
  { id: 'zodiac-tiger', name: '单词猛虎', unlockLevel: 6, color: 0xf28f2b, accent: 0xf7c948, hasModel: false },
  { id: 'zodiac-rabbit', name: '韵律兔', unlockLevel: 8, color: 0xf8f9fa, accent: 0xffd1e5, hasModel: false },
  { id: 'zodiac-dragon', name: '龙族勇士', unlockLevel: 10, color: 0x56b97a, accent: 0xffd166, hasModel: false },
  { id: 'zodiac-snake', name: '灵蛇学者', unlockLevel: 12, color: 0x4fb3a1, accent: 0xeef4fb, hasModel: false },
  { id: 'zodiac-horse', name: '骏马骑士', unlockLevel: 14, color: 0xb57a4a, accent: 0x6b4a2c, hasModel: false },
  { id: 'zodiac-goat', name: '羊角学士', unlockLevel: 17, color: 0xf2e6c8, accent: 0x9c6b3f, hasModel: false },
  { id: 'zodiac-monkey', name: '猴精译员', unlockLevel: 19, color: 0xa86a3d, accent: 0xe6c091, hasModel: false },
  { id: 'zodiac-rooster', name: '公鸡唱将', unlockLevel: 21, color: 0xe8590c, accent: 0xf7c948, hasModel: false },
  { id: 'zodiac-dog', name: '忠诚犬卫', unlockLevel: 23, color: 0xc99a5b, accent: 0x5b8ff9, hasModel: false },
  { id: 'zodiac-pig', name: '金猪博士', unlockLevel: 25, color: 0xf8a5c2, accent: 0xf7c948, hasModel: false },
  // 十二星座勇士：与十二生肖交错解锁（奇数关 3–25），低关卡即可陆续集齐第二个主题套系
  { id: 'const-aries', name: '冲锋白羊', unlockLevel: 3, color: 0xe8d8c3, accent: 0xd98b5f, hasModel: false },
  { id: 'const-taurus', name: '金牛学霸', unlockLevel: 5, color: 0xc99a5b, accent: 0xf7c948, hasModel: false },
  { id: 'const-gemini', name: '双子问答', unlockLevel: 7, color: 0xa5b4fc, accent: 0xffd1e5, hasModel: false },
  { id: 'const-cancer', name: '巨蟹守卫', unlockLevel: 9, color: 0xe86a7a, accent: 0xffd1e5, hasModel: false },
  { id: 'const-leo', name: '狮心勇士', unlockLevel: 11, color: 0xf2a00c, accent: 0xf55f5f, hasModel: false },
  { id: 'const-virgo', name: '细心理想', unlockLevel: 13, color: 0x8ad4bc, accent: 0xf2e6c8, hasModel: false },
  { id: 'const-libra', name: '天平裁判', unlockLevel: 15, color: 0x7ec8e3, accent: 0xfdf8e9, hasModel: false },
  { id: 'const-scorpio', name: '天蝎智将', unlockLevel: 17, color: 0x845ef7, accent: 0xf7a541, hasModel: false },
  { id: 'const-sagittarius', name: '射手神箭', unlockLevel: 19, color: 0x7ab648, accent: 0xffe066, hasModel: false },
  { id: 'const-capricorn', name: '摩羯登峰', unlockLevel: 21, color: 0x6f7683, accent: 0xffd166, hasModel: false },
  { id: 'const-aquarius', name: '水瓶灵感', unlockLevel: 23, color: 0x4fb3d9, accent: 0xeef4fb, hasModel: false },
  { id: 'const-pisces', name: '双鱼梦想', unlockLevel: 25, color: 0x7fd1e8, accent: 0xffc2d1, hasModel: false }
];

export function getRole(id: string): Role {
  return ROLES.find((role) => role.id === id) ?? ROLES[0];
}

export type RoleGroup = 'all' | 'career' | 'zodiac' | 'constellation';

export const ROLE_GROUPS: Array<{ id: RoleGroup; i18nKey: string }> = [
  { id: 'all', i18nKey: 'profile.group.all' },
  { id: 'career', i18nKey: 'profile.group.career' },
  { id: 'zodiac', i18nKey: 'profile.group.zodiac' },
  { id: 'constellation', i18nKey: 'profile.group.constellation' }
];

/** 角色主题分组：职业 / 十二生肖 / 十二星座。 */
export function roleGroupOf(id: string): Exclude<RoleGroup, 'all'> {
  if (id.startsWith('zodiac-')) return 'zodiac';
  if (id.startsWith('const-')) return 'constellation';
  return 'career';
}

export function getRolesWithUnlock(bestLevel: number): Array<Role & { unlocked: boolean; unlockText: string }> {
  const level = Math.max(1, bestLevel);
  return ROLES.map((role) => ({
    ...role,
    unlocked: level >= role.unlockLevel,
    unlockText: level >= role.unlockLevel ? '已解锁' : `第 ${role.unlockLevel} 关解锁`
  }));
}

export function cssColor(value: number): string {
  return `#${value.toString(16).padStart(6, '0')}`;
}
