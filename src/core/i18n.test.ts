import { describe, expect, it } from 'vitest';
import { getUiLang, loadUiLang, setUiLang, t, type UiLang } from './i18n';

const mem = (initial?: string) => {
  let v = initial ?? null;
  return { get: () => v, set: (s: string) => { v = s; } };
};

describe('界面语言', () => {
  it('中英文案切换', () => {
    setUiLang('zh');
    expect(t('nav.home')).toBe('主页');
    expect(t('home.start')).toBe('开始冒险');
    setUiLang('en');
    expect(t('nav.home')).toBe('Home');
    expect(t('home.start')).toBe('Start adventure');
    expect(getUiLang()).toBe('en');
  });

  it('未收录的 key 安全回退，不抛错', () => {
    setUiLang('en');
    expect(t('home.someUntranslated')).toBe('home.someUntranslated');
    expect(t('nonexistent')).toBe('nonexistent');
  });

  it('从存储读偏好，非法值回退 zh', () => {
    expect(loadUiLang(mem('en') as never)).toBe('en');
    expect(getUiLang()).toBe('en');
    expect(loadUiLang(mem('fr') as never)).toBe('zh');
    expect(loadUiLang(mem() as never)).toBe('zh');
  });

  it('非 zh/en 的 setUiLang 收敛到 zh', () => {
    setUiLang('fr' as UiLang);
    expect(getUiLang()).toBe('zh');
  });
});
