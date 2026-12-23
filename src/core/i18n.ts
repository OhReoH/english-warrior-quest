/**
 * 界面语言切换：中文 / English。只影响界面文案（导航、按钮、卡片标题），
 * 不改变学习题内容（题干、选项、阅读短文仍按原语言出题）。
 *
 * 采用轻量字典 + t(key) 函数；未收录的文案保持中文，不强行机翻，
 * 避免生硬翻译影响儿童理解。语言偏好存 localStorage，按整台设备共享。
 */
export type UiLang = 'zh' | 'en';

export const UI_LANG_KEY = 'english_warrior_ui_lang_v1';

const DICT: Record<UiLang, Record<string, string>> = {
  zh: {
    'nav.profile': '用户信息', 'nav.shop': '商店', 'nav.home': '主页', 'nav.ranking': '排行榜', 'nav.settings': '设置',
    'home.progress': '当前进度', 'home.level': '关', 'home.start': '开始冒险', 'home.read': '阅读解锁道具',
    'home.speaking': '口语跟读', 'home.speakingDesc': '听标准音，开口读一读，测测读得像不像', 'home.go': '去练习',
    'home.pet': '学习伙伴', 'home.toolbox': '百宝箱', 'home.scores': '我的成绩', 'home.report': '学习报告',
    'home.review': '错题本', 'home.time': '今日时长', 'home.back': '返回',
    'settings.title': '设置', 'settings.sound': '背景音乐与音效', 'settings.parent': '家长锁',
    'settings.font': '字体大小', 'settings.contrast': '高对比度', 'settings.backup': '存档备份与恢复',
    'settings.reset': '重置进度', 'settings.timeLimit': '每日限时设置', 'settings.profiles': '玩家档案',
    'common.cancel': '取消', 'common.ok': '确定', 'common.on': '开启', 'common.off': '关闭',
    'chapter.map': '查看地图', 'chapter.collapse': '收起地图',
    'profile.group.all': '全部', 'profile.group.career': '职业', 'profile.group.zodiac': '十二生肖', 'profile.group.constellation': '十二星座'
  },
  en: {
    'nav.profile': 'Profile', 'nav.shop': 'Shop', 'nav.home': 'Home', 'nav.ranking': 'Scores', 'nav.settings': 'Settings',
    'home.progress': 'Current progress', 'home.level': 'Level', 'home.start': 'Start adventure', 'home.read': 'Read to unlock items',
    'home.speaking': 'Speaking practice', 'home.speakingDesc': 'Listen and repeat, then see how close you sound', 'home.go': 'Practice',
    'home.pet': 'Study buddy', 'home.toolbox': 'Treasure box', 'home.scores': 'My scores', 'home.report': 'Learning report',
    'home.review': 'Mistake book', 'home.time': 'Today’s time', 'home.back': 'Back',
    'settings.title': 'Settings', 'settings.sound': 'Music & sound', 'settings.parent': 'Parent lock',
    'settings.font': 'Font size', 'settings.contrast': 'High contrast', 'settings.backup': 'Backup & restore',
    'settings.reset': 'Reset progress', 'settings.timeLimit': 'Daily time limit', 'settings.profiles': 'Players',
    'common.cancel': 'Cancel', 'common.ok': 'OK', 'common.on': 'On', 'common.off': 'Off',
    'chapter.map': 'View map', 'chapter.collapse': 'Hide map',
    'profile.group.all': 'All', 'profile.group.career': 'Careers', 'profile.group.zodiac': 'Zodiac', 'profile.group.constellation': 'Stars'
  }
};

let currentLang: UiLang = 'zh';

export function setUiLang(lang: UiLang): void {
  currentLang = lang === 'en' ? 'en' : 'zh';
}

export function getUiLang(): UiLang {
  return currentLang;
}

/** 取界面文案：未收录的 key 回退中文。 */
export function t(key: string): string {
  return DICT[currentLang][key] ?? DICT.zh[key] ?? key;
}

/** 从 localStorage 读取语言偏好（无效值回退 zh）。 */
export function loadUiLang(storage?: { get(key: string): string | null }): UiLang {
  const raw = storage?.get(UI_LANG_KEY);
  const lang = raw === 'en' || raw === 'zh' ? raw : 'zh';
  setUiLang(lang);
  return lang;
}
