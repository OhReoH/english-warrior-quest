/**
 * 听写挑战赛：听发音、手写拼写，把「选对」升级为「写对」。
 * 词表 = 题库里带真人发音（w_*.m4a）且有中文释义的 85 个词，每轮随机抽 DICTATION_ROUND_SIZE 个。
 * 判分前统一小写 + 去首尾空格；纯函数 + 可注入随机源，方便单测。
 */

export interface DictationWord {
  en: string;
  zh: string;
}

export const DICTATION_WORDS: readonly DictationWord[] = [
  { en: 'apple', zh: '苹果' }, { en: 'bag', zh: '包' }, { en: 'banana', zh: '香蕉' },
  { en: 'beach', zh: '海滩' }, { en: 'bed', zh: '床' }, { en: 'bike', zh: '自行车' },
  { en: 'bird', zh: '鸟' }, { en: 'blue', zh: '蓝色' }, { en: 'boat', zh: '小船' },
  { en: 'book', zh: '书' }, { en: 'bowl', zh: '碗' }, { en: 'bread', zh: '面包' },
  { en: 'bridge', zh: '桥' }, { en: 'bus', zh: '公交车' }, { en: 'cake', zh: '蛋糕' },
  { en: 'castle', zh: '城堡' }, { en: 'cat', zh: '猫' }, { en: 'chair', zh: '椅子' },
  { en: 'clock', zh: '时钟' }, { en: 'cloud', zh: '云' }, { en: 'crown', zh: '王冠' },
  { en: 'cup', zh: '杯子' }, { en: 'desk', zh: '书桌' }, { en: 'dog', zh: '狗' },
  { en: 'door', zh: '门' }, { en: 'drum', zh: '鼓' }, { en: 'duck', zh: '鸭子' },
  { en: 'egg', zh: '鸡蛋' }, { en: 'elephant', zh: '大象' }, { en: 'feather', zh: '羽毛' },
  { en: 'fish', zh: '鱼' }, { en: 'flower', zh: '花' }, { en: 'forest', zh: '森林' },
  { en: 'fork', zh: '叉子' }, { en: 'friend', zh: '朋友' }, { en: 'frog', zh: '青蛙' },
  { en: 'garden', zh: '花园' }, { en: 'giraffe', zh: '长颈鹿' }, { en: 'grass', zh: '草' },
  { en: 'green', zh: '绿色' }, { en: 'guitar', zh: '吉他' }, { en: 'hand', zh: '手' },
  { en: 'hat', zh: '帽子' }, { en: 'head', zh: '头' }, { en: 'horse', zh: '马' },
  { en: 'house', zh: '房子' }, { en: 'kitchen', zh: '厨房' }, { en: 'kite', zh: '风筝' },
  { en: 'knife', zh: '刀' }, { en: 'lamp', zh: '灯' }, { en: 'leaf', zh: '叶子' },
  { en: 'milk', zh: '牛奶' }, { en: 'monkey', zh: '猴子' }, { en: 'moon', zh: '月亮' },
  { en: 'mountain', zh: '山' }, { en: 'nest', zh: '鸟巢' }, { en: 'nose', zh: '鼻子' },
  { en: 'orange', zh: '橙子' }, { en: 'pen', zh: '钢笔' }, { en: 'piano', zh: '钢琴' },
  { en: 'plane', zh: '飞机' }, { en: 'plate', zh: '盘子' }, { en: 'rabbit', zh: '兔子' },
  { en: 'rain', zh: '雨' }, { en: 'red', zh: '红色' }, { en: 'rice', zh: '米饭' },
  { en: 'river', zh: '河' }, { en: 'school', zh: '学校' }, { en: 'shoes', zh: '鞋子' },
  { en: 'socks', zh: '袜子' }, { en: 'soup', zh: '汤' }, { en: 'spoon', zh: '勺子' },
  { en: 'spring', zh: '春天' }, { en: 'star', zh: '星星' }, { en: 'stone', zh: '石头' },
  { en: 'summer', zh: '夏天' }, { en: 'sun', zh: '太阳' }, { en: 'table', zh: '桌子' },
  { en: 'teacher', zh: '老师' }, { en: 'train', zh: '火车' }, { en: 'tree', zh: '树' },
  { en: 'water', zh: '水' }, { en: 'wheel', zh: '轮子' }, { en: 'window', zh: '窗户' },
  { en: 'winter', zh: '冬天' }
];

/** 每轮听写词数。 */
export const DICTATION_ROUND_SIZE = 10;

/** 判分：小写 + 去空格后比较。 */
export function checkDictation(input: string, word: string): boolean {
  return input.trim().toLowerCase() === word.trim().toLowerCase();
}

/** 单词对应音频路径（public/audios/w_<en>.m4a）。 */
export function dictationAudio(word: string): string {
  return `/audios/w_${word}.m4a`;
}

function shuffle<T>(list: readonly T[], rand: () => number): T[] {
  const arr = list.slice();
  for (let i = arr.length - 1; i > 0; i--) {
    const j = Math.floor(rand() * (i + 1));
    [arr[i], arr[j]] = [arr[j], arr[i]];
  }
  return arr;
}

/** 抽一轮听写词（不重复，最多 DICTATION_ROUND_SIZE 个）。 */
export function buildDictationRound(
  rand: () => number = Math.random,
  size: number = DICTATION_ROUND_SIZE,
  pool: readonly DictationWord[] = DICTATION_WORDS
): DictationWord[] {
  const count = Math.max(1, Math.min(size, pool.length));
  return shuffle(pool, rand).slice(0, count);
}

/** 结果评语。 */
export function dictationVerdict(correct: number, total: number): string {
  if (total <= 0) return '';
  const pct = correct / total;
  if (pct >= 0.9) return '听写小达人！耳朵和拼写都练到位了。';
  if (pct >= 0.6) return '不错！多听几遍发音，正确率还会往上走。';
  if (pct >= 0.3) return '有进步空间：先读对，再一个字母一个字母拼。';
  return '别灰心，点小喇叭多听几遍，慢下来拼准每个字母。';
}
