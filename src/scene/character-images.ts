import type { Monster, Role } from '../core/data';

/**
 * 角色贴图加载器：读取 /characters/*.png（透明底、已裁切），
 * 供 2.5D 战斗场景与界面头像共用，加载结果全局缓存。
 */

const imageCache = new Map<string, HTMLImageElement>();
const pending = new Map<string, Promise<HTMLImageElement | null>>();

export function heroImageName(role: Role): string {
  return `/characters/hero-${role.id}.png`;
}

export function monsterImageName(monster: Monster): string {
  return `/characters/monster-${monster.id}.png`;
}

/** 预热贴图，界面切换角色时可提前触发，避免进战斗时白等。 */
export function preloadCharacterImage(path: string): void {
  void loadCharacterImage(path);
}

export function loadCharacterImage(path: string): Promise<HTMLImageElement | null> {
  const cached = imageCache.get(path);
  if (cached) return Promise.resolve(cached);
  const inflight = pending.get(path);
  if (inflight) return inflight;

  const task = new Promise<HTMLImageElement | null>((resolve) => {
    const img = new Image();
    img.decoding = 'async';
    img.onload = () => {
      imageCache.set(path, img);
      pending.delete(path);
      resolve(img);
    };
    img.onerror = () => {
      pending.delete(path);
      resolve(null); // 缺图时由调用方回退到矢量绘制
    };
    img.src = path;
  });
  pending.set(path, task);
  return task;
}

/** 预计算贴图的不透明包围盒，绘制时按内容对齐，不受透明留白影响。 */
const bboxCache = new Map<string, { x: number; y: number; w: number; h: number }>();

export function characterBBox(img: HTMLImageElement): { x: number; y: number; w: number; h: number } {
  const key = img.src;
  const cached = bboxCache.get(key);
  if (cached) return cached;
  const fallback = { x: 0, y: 0, w: img.naturalWidth, h: img.naturalHeight };
  if (!img.naturalWidth || !img.naturalHeight) return fallback;

  try {
    const canvas = document.createElement('canvas');
    canvas.width = img.naturalWidth;
    canvas.height = img.naturalHeight;
    const ctx = canvas.getContext('2d');
    if (!ctx) return fallback;
    ctx.drawImage(img, 0, 0);
    const data = ctx.getImageData(0, 0, canvas.width, canvas.height).data;
    let minX = canvas.width;
    let minY = canvas.height;
    let maxX = -1;
    let maxY = -1;
    for (let y = 0; y < canvas.height; y++) {
      for (let x = 0; x < canvas.width; x++) {
        if (data[(y * canvas.width + x) * 4 + 3] > 16) {
          if (x < minX) minX = x;
          if (x > maxX) maxX = x;
          if (y < minY) minY = y;
          if (y > maxY) maxY = y;
        }
      }
    }
    if (maxX < 0 || maxY < 0) return fallback;
    const box = { x: minX, y: minY, w: maxX - minX + 1, h: maxY - minY + 1 };
    bboxCache.set(key, box);
    return box;
  } catch {
    // 跨域 tainted canvas 等情况下退回整图
    return fallback;
  }
}
